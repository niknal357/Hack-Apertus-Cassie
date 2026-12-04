import { computed, inject, Injectable, OnDestroy, signal } from '@angular/core';
import type { MicVAD } from '@ricky0123/vad-web';
import {
  AssistantMode,
  CaptionStripState,
  CaptionWord,
  IntroPhase,
  ReadyMessage,
  ServerMessage,
  StageCard,
  VoiceOrbState,
} from '../models/protocol';
import { arrayBufferToBase64, encodeWav16kMono } from '../utils/audio-wav';
import { AudioPlaybackService } from './audio-playback.service';

const MODE_STORAGE_KEY = 'css_voice_demo_mode';
const MIN_UTTERANCE_SAMPLES = 4800; // 300 ms at 16 kHz
const FALLBACK_INTRO_TEXT =
  'Sie sprechen mit einem KI-Assistenten der CSS, nicht mit einem Menschen. Allgemeine Informationen, keine verbindliche Auskunft.';
const INTRO_FALLBACK_TIMEOUT_MS = 3000;
const INTRO_NO_AUDIO_DURATION_MS = 5000;
const RENDERABLE_CARD_TYPES = new Set([
  'cost_split',
  'progress',
  'key_facts',
  'flow',
  'sources',
]);

@Injectable({ providedIn: 'root' })
export class VoiceSessionService implements OnDestroy {
  private readonly playback = inject(AudioPlaybackService);

  readonly started = signal(false);
  readonly starting = signal(false);
  readonly connected = signal(false);
  readonly muted = signal(false);
  readonly micAvailable = signal(false);

  readonly mode = signal<AssistantMode>(this.loadSavedMode());
  readonly readyInfo = signal<ReadyMessage | null>(null);
  readonly lastError = signal<string | null>(null);

  readonly cards = signal<StageCard[]>([]);
  readonly visibleCards = computed(() =>
    this.cards().filter((c) => RENDERABLE_CARD_TYPES.has(c.type))
  );
  readonly statusText = signal<string | null>(null);
  readonly captionState = signal<CaptionStripState>({
    resetKey: 0,
    role: 'empty',
    userText: '',
    words: [],
    activeWordId: null,
  });

  readonly introPhase = signal<IntroPhase>('idle');
  readonly introText = signal<string>('');
  readonly isIntroActive = signal(false);

  readonly isUserSpeaking = signal(false);
  readonly isThinking = signal(false);

  readonly orbState = computed<VoiceOrbState>(() => {
    if (this.playback.isSpeaking()) {
      return 'speaking';
    }
    if (this.isUserSpeaking()) {
      return 'listening';
    }
    if (this.isThinking()) {
      return 'thinking';
    }
    return 'idle';
  });

  readonly hasCards = computed(() => this.visibleCards().length > 0);

  private ws: WebSocket | null = null;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private shouldReconnect = false;

  private vad: MicVAD | null = null;
  private micLevelSmoothed = 0;

  private helloSent = false;
  private introStarted = false;
  private introFallbackTimer: ReturnType<typeof setTimeout> | null = null;
  private pendingIntro: { text: string; audio: string | null } | null = null;
  private utteranceStartedDuringIntro = false;

  private turnCounter = 0;
  private activeTurn: number | null = null;
  private serverDoneForTurn = true;
  private cardsTurn: number | null = null;
  private typedCaptionTurn: number | null = null;

  private captionResetSeq = 0;
  private captionWordIdSeq = 0;
  private assistantCaptionTurn: number | null = null;
  private wordTimers: ReturnType<typeof setTimeout>[] = [];
  private pendingChunkWords: { word: CaptionWord; turn: number }[] = [];

  constructor() {
    this.playback.onQueueIdle(() => {
      if (this.serverDoneForTurn) {
        this.isThinking.set(false);
      }
    });
    this.playback.onStop(() => {
      this.clearWordTimers(false);
    });
  }

  getAudioLevel(): number {
    const state = this.orbState();
    if (state === 'speaking') {
      return this.playback.getOutputLevel();
    }
    if (state === 'listening' || (!this.muted() && this.micAvailable())) {
      return this.micLevelSmoothed;
    }
    return 0;
  }

  async startSession(): Promise<void> {
    if (this.started() || this.starting()) {
      return;
    }
    this.starting.set(true);
    this.lastError.set(null);

    // 1. Synchronously create/resume AudioContext inside user gesture
    const ctx = this.playback.ensureContext();

    // 2. Open WebSocket
    this.shouldReconnect = true;
    this.connectWebSocket();

    // 3. Request mic & initialize VAD
    try {
      await this.initVad(ctx);
      this.micAvailable.set(true);
      this.muted.set(false);
    } catch (err) {
      this.reportMicError(err);
      this.micAvailable.set(false);
      this.muted.set(true);
    } finally {
      this.started.set(true);
      this.starting.set(false);
      this.flushPendingIntro();
    }
  }

  async toggleMute(): Promise<void> {
    if (!this.vad) {
      const ctx = this.playback.ensureContext();
      try {
        await this.initVad(ctx);
        this.micAvailable.set(true);
        this.muted.set(false);
        this.lastError.set(null);
      } catch (err) {
        this.reportMicError(err);
        this.muted.set(true);
      }
      return;
    }

    if (this.muted()) {
      try {
        await this.vad.start();
        this.muted.set(false);
      } catch (err) {
        this.reportMicError(err);
      }
    } else {
      try {
        await this.vad.pause();
      } catch {
        // Ignore pause errors
      }
      this.muted.set(true);
      this.isUserSpeaking.set(false);
      this.micLevelSmoothed = 0;
    }
  }

  setMode(newMode: AssistantMode): void {
    if (this.mode() === newMode) {
      return;
    }
    this.mode.set(newMode);
    try {
      localStorage.setItem(MODE_STORAGE_KEY, newMode);
    } catch {
      // Ignore storage errors
    }
    this.sendJson({ type: 'config', mode: newMode });
  }

  sendTypedMessage(rawText: string): void {
    const text = rawText.trim();
    if (!text) {
      return;
    }

    if (!this.started()) {
      this.playback.ensureContext();
      this.shouldReconnect = true;
      if (!this.ws) {
        this.connectWebSocket();
      }
      this.started.set(true);
    }

    if (this.isIntroActive()) {
      this.playback.stopAll();
      this.finishIntro();
    } else if (this.isTurnRunning()) {
      this.triggerBargeIn();
    }

    const turn = ++this.turnCounter;
    this.activeTurn = turn;
    this.serverDoneForTurn = false;
    this.typedCaptionTurn = turn;
    this.cards.set([]);
    this.cardsTurn = null;
    this.statusText.set(null);
    this.isThinking.set(true);

    this.setUserCaption(text);
    this.sendJson({ type: 'text', turn, text });
  }

  resetConversation(): void {
    this.playback.stopAll();
    if (this.isIntroActive()) {
      this.finishIntro();
    }
    this.activeTurn = null;
    this.serverDoneForTurn = true;
    this.cardsTurn = null;
    this.typedCaptionTurn = null;
    this.cards.set([]);
    this.clearCaptions();
    this.statusText.set(null);
    this.isThinking.set(false);
    this.lastError.set(null);
    this.sendJson({ type: 'reset' });
  }

  ngOnDestroy(): void {
    this.shouldReconnect = false;
    this.clearIntroFallbackTimer();
    this.clearWordTimers(false);
    if (this.reconnectTimer !== null) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    this.playback.stopAll();
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
    if (this.vad) {
      void this.vad.destroy();
      this.vad = null;
    }
  }

  private async initVad(ctx: AudioContext): Promise<void> {
    const requestMic = async (): Promise<MediaStream> => {
      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error(
          'Dieser Browser gibt kein Mikrofon frei. Bitte die Seite über https in Chrome oder Samsung Internet öffnen (nicht in einer In-App-Ansicht).'
        );
      }
      return navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      });
    };

    // Ask for the microphone first, right after the tap, so the permission prompt
    // appears immediately and a refusal is not mistaken for a model loading problem.
    let pendingStream: MediaStream | null = await requestMic();
    const getMicStream = async (): Promise<MediaStream> => {
      const stream = pendingStream ?? (await requestMic());
      pendingStream = null;
      return stream;
    };

    // vad-web is a CommonJS package: depending on the bundler the class sits on the
    // module itself or on its default export.
    const vadModule = (await import('@ricky0123/vad-web')) as unknown as {
      MicVAD?: typeof MicVAD;
      default?: { MicVAD?: typeof MicVAD };
    };
    const MicVADClass = vadModule.MicVAD ?? vadModule.default?.MicVAD;
    if (!MicVADClass) {
      pendingStream?.getTracks().forEach((track) => track.stop());
      throw new Error('Spracherkennung (VAD) konnte nicht geladen werden.');
    }

    const vad = await MicVADClass.new({
      model: 'v5',
      baseAssetPath: './assets/vad/',
      onnxWASMBasePath: './assets/onnx/',
      audioContext: ctx,
      startOnLoad: true,
      positiveSpeechThreshold: 0.52,
      negativeSpeechThreshold: 0.35,
      minSpeechMs: 280,
      redemptionMs: 750,
      preSpeechPadMs: 300,
      submitUserSpeechOnPause: false,
      ortConfig: (ort) => {
        ort.env.logLevel = 'error';
        ort.env.wasm.numThreads = 1;
      },
      getStream: getMicStream,
      resumeStream: getMicStream,
      onFrameProcessed: (_probs, frame) => {
        if (this.muted() || this.isIntroActive()) {
          this.micLevelSmoothed = 0;
          return;
        }
        let sumSq = 0;
        for (let i = 0; i < frame.length; i++) {
          sumSq += frame[i] * frame[i];
        }
        const rms = Math.sqrt(sumSq / Math.max(1, frame.length));
        const normalized = Math.min(1, rms * 5.2);
        this.micLevelSmoothed = this.micLevelSmoothed * 0.65 + normalized * 0.35;
      },
      onSpeechStart: () => {
        if (this.muted()) {
          return;
        }
        if (this.isIntroActive()) {
          this.utteranceStartedDuringIntro = true;
          return;
        }
        this.utteranceStartedDuringIntro = false;
        // Only show listening immediately when assistant isn't actively talking/working.
        // While assistant is speaking or running, wait for confirmed onSpeechRealStart
        // to avoid loudspeaker self-interruption.
        if (!this.isTurnRunning()) {
          this.isUserSpeaking.set(true);
        }
      },
      onSpeechRealStart: () => {
        if (this.muted()) {
          return;
        }
        if (this.isIntroActive() || this.utteranceStartedDuringIntro) {
          this.utteranceStartedDuringIntro = true;
          return;
        }
        this.isUserSpeaking.set(true);
        if (this.isTurnRunning()) {
          this.triggerBargeIn();
        }
      },
      onVADMisfire: () => {
        this.utteranceStartedDuringIntro = false;
        this.isUserSpeaking.set(false);
      },
      onSpeechEnd: (audio: Float32Array) => {
        this.isUserSpeaking.set(false);
        const startedDuringIntro = this.utteranceStartedDuringIntro;
        this.utteranceStartedDuringIntro = false;
        if (this.muted() || this.isIntroActive() || startedDuringIntro) {
          return;
        }
        if (audio.length < MIN_UTTERANCE_SAMPLES) {
          return;
        }
        this.sendAudioUtterance(audio);
      },
    });

    this.vad = vad;
  }

  private isTurnRunning(): boolean {
    return (
      this.playback.hasActiveOrQueued() ||
      (this.activeTurn !== null && !this.serverDoneForTurn)
    );
  }

  private triggerBargeIn(): void {
    this.playback.stopAll();
    this.activeTurn = null;
    this.serverDoneForTurn = true;
    this.statusText.set(null);
    this.isThinking.set(false);
    this.sendJson({ type: 'interrupt' });
  }

  private sendAudioUtterance(samples: Float32Array): void {
    if (this.isTurnRunning()) {
      this.triggerBargeIn();
    }

    const wavBuffer = encodeWav16kMono(samples, 16000);
    const data = arrayBufferToBase64(wavBuffer);
    const turn = ++this.turnCounter;

    this.activeTurn = turn;
    this.serverDoneForTurn = false;
    this.typedCaptionTurn = null;
    this.cards.set([]);
    this.cardsTurn = null;
    this.statusText.set(null);
    this.isThinking.set(true);

    this.sendJson({
      type: 'audio',
      turn,
      mime: 'audio/wav',
      data,
    });
  }

  private connectWebSocket(): void {
    if (this.reconnectTimer !== null) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    if (
      this.ws &&
      (this.ws.readyState === WebSocket.OPEN || this.ws.readyState === WebSocket.CONNECTING)
    ) {
      return;
    }

    const protocol = location.protocol === 'https:' ? 'wss://' : 'ws://';
    const url = `${protocol}${location.host}/ws`;

    try {
      const socket = new WebSocket(url);
      this.ws = socket;

      socket.onopen = () => {
        if (this.ws !== socket) {
          return;
        }
        this.connected.set(true);
        this.sendJson({ type: 'config', mode: this.mode() });
        if (!this.helloSent) {
          this.helloSent = true;
          this.sendJson({ type: 'hello' });
          this.scheduleIntroFallback();
        }
        this.flushClientLog();
      };

      socket.onmessage = (event) => {
        if (this.ws !== socket || typeof event.data !== 'string') {
          return;
        }
        this.handleServerRawMessage(event.data);
      };

      socket.onerror = () => {
        // onclose handles reconnect
      };

      socket.onclose = () => {
        if (this.ws !== socket) {
          return;
        }
        this.ws = null;
        this.connected.set(false);
        this.scheduleReconnect();
      };
    } catch (err) {
      this.connected.set(false);
      this.lastError.set(err instanceof Error ? err.message : String(err));
      this.scheduleReconnect();
    }
  }

  private scheduleReconnect(): void {
    if (!this.shouldReconnect || this.reconnectTimer !== null) {
      return;
    }
    this.reconnectTimer = setTimeout(() => {
      this.reconnectTimer = null;
      this.connectWebSocket();
    }, 1000);
  }

  private reportMicError(err: unknown): void {
    const name = err instanceof Error ? err.name : '';
    const detail = err instanceof Error ? err.message : String(err);
    let hint = `Mikrofon nicht verfügbar: ${detail}`;
    if (name === 'NotAllowedError' || name === 'SecurityError') {
      hint =
        'Mikrofon blockiert. Bitte in den Website-Einstellungen des Browsers (Schloss-Symbol) und in den Android-App-Berechtigungen das Mikrofon erlauben, dann hier tippen.';
    } else if (name === 'NotFoundError' || name === 'NotReadableError') {
      hint = 'Kein Mikrofon gefunden oder es wird von einer anderen App benutzt. Dann hier tippen.';
    }
    console.error('mic error', err);
    this.lastError.set(hint);
    this.pendingClientLog = `mic error: ${name} ${detail} | ${navigator.userAgent}`;
    this.flushClientLog();
  }

  private pendingClientLog: string | null = null;

  private flushClientLog(): void {
    if (this.pendingClientLog && this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.sendJson({ type: 'client_log', message: this.pendingClientLog });
      this.pendingClientLog = null;
    }
  }

  private sendJson(payload: Record<string, unknown>): void {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      return;
    }
    try {
      this.ws.send(JSON.stringify(payload));
    } catch (err) {
      console.warn('WebSocket send failed:', err);
    }
  }

  private handleServerRawMessage(raw: string): void {
    let msg: ServerMessage;
    try {
      msg = JSON.parse(raw) as ServerMessage;
    } catch {
      return;
    }
    if (!msg || typeof msg.type !== 'string') {
      return;
    }

    if (msg.type === 'ready') {
      this.readyInfo.set(msg);
      return;
    }

    if (msg.type === 'intro') {
      this.handleIntroMessage(msg.text, msg.audio ?? null);
      return;
    }

    if (msg.type === 'error') {
      if (msg.turn !== null && msg.turn !== this.activeTurn) {
        return;
      }
      this.lastError.set(msg.message || 'Unbekannter Fehler');
      if (msg.turn !== null && msg.turn === this.activeTurn) {
        this.statusText.set(null);
        this.serverDoneForTurn = true;
        if (!this.playback.hasActiveOrQueued()) {
          this.isThinking.set(false);
        }
      }
      return;
    }

    // All remaining messages are turn-scoped: drop anything not matching activeTurn
    if (this.activeTurn === null || msg.turn !== this.activeTurn) {
      return;
    }

    switch (msg.type) {
      case 'transcript': {
        const text = (msg.text || '').trim();
        if (!text) {
          break;
        }
        if (this.typedCaptionTurn === msg.turn) {
          // Already displayed when user submitted typed text; avoid duplicate
          this.typedCaptionTurn = null;
        } else {
          this.setUserCaption(text);
        }
        break;
      }

      case 'status': {
        const statusLine = (msg.text || '').trim();
        this.statusText.set(statusLine || null);
        break;
      }

      case 'say': {
        const turnAtEnqueue = msg.turn;
        const text = (msg.text || '').trim();
        const layer = msg.layer;
        if (!text && !msg.audio) {
          break;
        }
        this.playback.enqueue({
          text,
          layer,
          audioBase64: msg.audio ?? null,
          onStart: (durationSec) => {
            if (this.activeTurn !== turnAtEnqueue) {
              return;
            }
            if (text) {
              this.startAssistantChunkKaraoke(turnAtEnqueue, text, layer, durationSec);
            }
          },
          onEnd: () => {
            if (this.activeTurn === turnAtEnqueue && this.assistantCaptionTurn === turnAtEnqueue) {
              this.clearWordTimers(true);
            }
          },
        });
        break;
      }

      case 'ui': {
        const incoming = Array.isArray(msg.cards) ? msg.cards : [];
        if (msg.replace === true || msg.turn !== this.cardsTurn) {
          this.cards.set(incoming);
        } else {
          this.cards.update((prev) => [...prev, ...incoming]);
        }
        this.cardsTurn = msg.turn;
        break;
      }

      case 'done': {
        this.statusText.set(null);
        this.serverDoneForTurn = true;
        if (!this.playback.hasActiveOrQueued()) {
          this.isThinking.set(false);
        }
        break;
      }
    }
  }

  private scheduleIntroFallback(): void {
    this.clearIntroFallbackTimer();
    this.introFallbackTimer = setTimeout(() => {
      this.introFallbackTimer = null;
      if (!this.introStarted && !this.pendingIntro) {
        this.handleIntroMessage(FALLBACK_INTRO_TEXT, null);
      }
    }, INTRO_FALLBACK_TIMEOUT_MS);
  }

  private clearIntroFallbackTimer(): void {
    if (this.introFallbackTimer !== null) {
      clearTimeout(this.introFallbackTimer);
      this.introFallbackTimer = null;
    }
  }

  private handleIntroMessage(rawText: string, audio: string | null): void {
    if (this.introStarted || this.pendingIntro !== null) {
      return;
    }
    this.clearIntroFallbackTimer();
    const text = (rawText || '').trim() || FALLBACK_INTRO_TEXT;
    if (!this.started()) {
      this.pendingIntro = { text, audio };
      return;
    }
    this.beginIntro(text, audio);
  }

  private flushPendingIntro(): void {
    if (!this.pendingIntro || this.introStarted) {
      return;
    }
    const { text, audio } = this.pendingIntro;
    this.pendingIntro = null;
    this.beginIntro(text, audio);
  }

  private beginIntro(text: string, audioBase64: string | null): void {
    if (this.introStarted) {
      return;
    }
    this.introStarted = true;
    this.clearIntroFallbackTimer();
    this.introText.set(text);
    this.introPhase.set('centered');
    this.isIntroActive.set(true);
    if (this.isUserSpeaking()) {
      this.utteranceStartedDuringIntro = true;
      this.isUserSpeaking.set(false);
    }

    this.playback.enqueue({
      text,
      audioBase64,
      noAudioDurationMs: INTRO_NO_AUDIO_DURATION_MS,
      onStart: () => {
        // Caption strip stays empty during the intro
      },
      onEnd: () => {
        this.finishIntro();
      },
    });
  }

  private finishIntro(): void {
    this.isIntroActive.set(false);
    if (this.introPhase() === 'centered') {
      this.introPhase.set('docked');
    }
  }

  private setUserCaption(text: string): void {
    this.clearWordTimers(false);
    this.assistantCaptionTurn = null;
    this.captionState.set({
      resetKey: ++this.captionResetSeq,
      role: 'user',
      userText: text,
      words: [],
      activeWordId: null,
    });
  }

  private clearCaptions(): void {
    this.clearWordTimers(false);
    this.assistantCaptionTurn = null;
    this.captionState.set({
      resetKey: ++this.captionResetSeq,
      role: 'empty',
      userText: '',
      words: [],
      activeWordId: null,
    });
  }

  private startAssistantChunkKaraoke(
    turn: number,
    text: string,
    layer: string | undefined,
    durationSec: number | null
  ): void {
    // Flush any remaining words from an earlier chunk of the same turn
    this.clearWordTimers(this.assistantCaptionTurn === turn);

    const rawWords = text.split(/\s+/).filter(Boolean);
    if (rawWords.length === 0) {
      return;
    }

    if (this.assistantCaptionTurn !== turn) {
      this.assistantCaptionTurn = turn;
      this.captionState.set({
        resetKey: ++this.captionResetSeq,
        role: 'assistant',
        userText: '',
        words: [],
        activeWordId: null,
      });
    }

    const wordObjs: CaptionWord[] = rawWords.map((w) => ({
      id: ++this.captionWordIdSeq,
      text: w,
      layer,
    }));

    const totalMs =
      durationSec !== null && durationSec > 0
        ? durationSec * 1000
        : Math.max(400, text.length * 60);

    const weights = wordObjs.map((w) => w.text.length + 1);
    const totalWeight = weights.reduce((acc, v) => acc + v, 0) || 1;

    // Show first word immediately
    this.revealAssistantWord(wordObjs[0]);

    let cumWeight = weights[0];
    for (let i = 1; i < wordObjs.length; i++) {
      const word = wordObjs[i];
      const delayMs = Math.round((cumWeight / totalWeight) * totalMs);
      cumWeight += weights[i];

      this.pendingChunkWords.push({ word, turn });
      const timer = setTimeout(() => {
        this.wordTimers = this.wordTimers.filter((t) => t !== timer);
        this.pendingChunkWords = this.pendingChunkWords.filter((p) => p.word.id !== word.id);
        if (this.activeTurn !== turn || this.assistantCaptionTurn !== turn) {
          return;
        }
        this.revealAssistantWord(word);
      }, delayMs);
      this.wordTimers.push(timer);
    }
  }

  private revealAssistantWord(word: CaptionWord): void {
    this.captionState.update((state) => ({
      ...state,
      role: 'assistant',
      words: [...state.words, word],
      activeWordId: word.id,
    }));
  }

  private clearWordTimers(flushRemaining: boolean): void {
    for (const t of this.wordTimers) {
      clearTimeout(t);
    }
    this.wordTimers = [];

    if (flushRemaining && this.pendingChunkWords.length > 0) {
      const toFlush = this.pendingChunkWords.filter(
        (p) => p.turn === this.activeTurn && p.turn === this.assistantCaptionTurn
      );
      if (toFlush.length > 0) {
        this.captionState.update((state) => ({
          ...state,
          role: 'assistant',
          words: [...state.words, ...toFlush.map((p) => p.word)],
          activeWordId: toFlush[toFlush.length - 1].word.id,
        }));
      }
    }
    this.pendingChunkWords = [];
  }

  private loadSavedMode(): AssistantMode {
    try {
      const stored = localStorage.getItem(MODE_STORAGE_KEY);
      if (stored === 'claude' || stored === 'apertus') {
        return stored;
      }
    } catch {
      // Ignore storage errors
    }
    return 'claude';
  }
}
