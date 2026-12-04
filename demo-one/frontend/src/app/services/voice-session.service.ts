import { computed, inject, Injectable, OnDestroy, signal } from '@angular/core';
import type { MicVAD } from '@ricky0123/vad-web';
import {
  AssistantMode,
  CaptionEntry,
  ReadyMessage,
  ServerMessage,
  StageCard,
  VoiceOrbState,
} from '../models/protocol';
import { arrayBufferToBase64, encodeWav16kMono } from '../utils/audio-wav';
import { AudioPlaybackService } from './audio-playback.service';

const MODE_STORAGE_KEY = 'css_voice_demo_mode';
const MAX_CAPTION_LINES = 20;
const MIN_UTTERANCE_SAMPLES = 4800; // 300 ms at 16 kHz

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
  readonly statusText = signal<string | null>(null);
  readonly captions = signal<CaptionEntry[]>([]);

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

  readonly hasCards = computed(() => this.cards().length > 0);

  private ws: WebSocket | null = null;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private shouldReconnect = false;

  private vad: MicVAD | null = null;
  private micLevelSmoothed = 0;

  private turnCounter = 0;
  private activeTurn: number | null = null;
  private serverDoneForTurn = true;
  private cardsTurn: number | null = null;
  private typedCaptionTurn: number | null = null;
  private captionIdSeq = 0;

  constructor() {
    this.playback.onQueueIdle(() => {
      if (this.serverDoneForTurn) {
        this.isThinking.set(false);
      }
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

    if (this.isTurnRunning()) {
      this.triggerBargeIn();
    }

    const turn = ++this.turnCounter;
    this.activeTurn = turn;
    this.serverDoneForTurn = false;
    this.typedCaptionTurn = turn;
    this.statusText.set(null);
    this.isThinking.set(true);

    this.appendCaption({ role: 'user', text });
    this.sendJson({ type: 'text', turn, text });
  }

  resetConversation(): void {
    this.playback.stopAll();
    this.activeTurn = null;
    this.serverDoneForTurn = true;
    this.cardsTurn = null;
    this.typedCaptionTurn = null;
    this.cards.set([]);
    this.captions.set([]);
    this.statusText.set(null);
    this.isThinking.set(false);
    this.lastError.set(null);
    this.sendJson({ type: 'reset' });
  }

  ngOnDestroy(): void {
    this.shouldReconnect = false;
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
        if (this.muted()) {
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
        this.isUserSpeaking.set(true);
        if (this.isTurnRunning()) {
          this.triggerBargeIn();
        }
      },
      onVADMisfire: () => {
        this.isUserSpeaking.set(false);
      },
      onSpeechEnd: (audio: Float32Array) => {
        this.isUserSpeaking.set(false);
        if (this.muted()) {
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
          this.appendCaption({ role: 'user', text });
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
        if (!text && !msg.audio) {
          break;
        }
        this.playback.enqueue({
          text,
          layer: msg.layer,
          audioBase64: msg.audio ?? null,
          onStart: () => {
            if (this.activeTurn !== turnAtEnqueue) {
              return;
            }
            if (text) {
              this.appendCaption({
                role: 'assistant',
                text,
                layer: msg.layer,
              });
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

  private appendCaption(entry: Omit<CaptionEntry, 'id'>): void {
    const next: CaptionEntry = {
      id: ++this.captionIdSeq,
      ...entry,
    };
    this.captions.update((list) => {
      const updated = [...list, next];
      if (updated.length > MAX_CAPTION_LINES) {
        return updated.slice(updated.length - MAX_CAPTION_LINES);
      }
      return updated;
    });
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
