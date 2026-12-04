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
import { EchoDetector } from './echo-detector';

const MODE_STORAGE_KEY = 'css_voice_demo_mode';
const AUDIO_STORAGE_KEY = 'css_voice_demo_audio';
const MIN_UTTERANCE_SAMPLES = 4800; // 300 ms at 16 kHz
const VAD_FRAME_SAMPLES = 512; // one Silero v5 frame = 32 ms at 16 kHz
const ECHO_CLEAN_FRAMES = 3; // ~100 ms of clear speech in a pause counts as the user
const ECHO_PRE_ROLL_FRAMES = 6; // ~190 ms kept before that point
// Talking over the assistant in 'speaker' mode (see EchoDetector and trackTalkOver).
const TALK_OVER_MIN_BANDS = 8; // frequency bands that neither echo nor room noise explain
const TALK_OVER_FRAMES = 3; // ~100 ms of that before the output is muted
const DETECTOR_TICK_MS = 32;
const VERIFY_MIN_BANDS = 6;
const VERIFY_HITS = 4; // ~130 ms of voice in the silence after muting confirms the user
const VERIFY_SETTLE_MS = 100; // extra wait on top of the echo margin before listening for the user
const VERIFY_WINDOW_MS = 700; // time to confirm after that, otherwise the answer resumes
const VERIFY_GIVE_UP_MS = 300; // no sign of a voice this long after settling: resume early
const RESUME_BACKOFF_MS = 250; // repeated after a wrong suspicion so no syllable is lost
const TALK_OVER_GAP_MS = 120; // pause between sentences once talking over works

/** What the user had heard of the assistant's answer when it was cut off. */
interface HeardSnapshot {
  turn: number | null;
  text: string;
  spokenMs: number;
}

/** 'speaker' = normal media playback on the loudspeaker; 'call' = phone call mode with echo cancellation. */
export type AudioMode = 'speaker' | 'call';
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
  'line_chart',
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
  readonly audioMode = signal<AudioMode>(this.loadAudioMode());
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
  /** Length of the spoken intro, set when it starts playing (null before that). */
  readonly introAudioMs = signal<number | null>(null);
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
  private micDescription = '';
  private micStat = { frames: 0, maxProb: 0, maxRms: 0, speechFrames: 0 };
  private micStatLines = 0;

  // Echo guard state ('speaker' mode), see trackEchoGuard.
  private segmentSuspect = false;
  private cleanSpeechFrames = 0;
  private framesSinceClean: number | null = null;

  // Talk-over state ('speaker' mode), see trackTalkOver.
  private detector: EchoDetector | null = null;
  private micNodes: AudioNode[] = [];
  private talkOverStreak = 0;
  private verify: { startedAt: number; hits: number; heard: HeardSnapshot } | null = null;
  private detectorTimer: ReturnType<typeof setInterval> | null = null;
  private lastSpeechProb = 0;
  private gapReduced = false;
  private peakExcess = 0;

  private turnCounter = 0;
  private activeTurn: number | null = null;
  private serverDoneForTurn = true;
  private cardsTurn: number | null = null;
  private typedCaptionTurn: number | null = null;

  private captionResetSeq = 0;
  private captionWordIdSeq = 0;
  private assistantCaptionTurn: number | null = null;
  private wordTimers: ReturnType<typeof setTimeout>[] = [];
  private pendingChunkWords: { word: CaptionWord; turn: number; atMs: number }[] = [];
  private chunkStartedAt = 0;
  private karaokePausedElapsed: number | null = null;

  constructor() {
    this.playback.onQueueIdle(() => {
      if (this.serverDoneForTurn) {
        this.isThinking.set(false);
      }
    });
    this.playback.onStop(() => {
      this.clearWordTimers(false);
      this.verify = null;
      this.talkOverStreak = 0;
      this.karaokePausedElapsed = null;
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
    this.playback.resetSpoken();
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
    if (this.detectorTimer !== null) {
      clearInterval(this.detectorTimer);
      this.detectorTimer = null;
    }
  }

  private async initVad(ctx: AudioContext): Promise<void> {
    const callMode = this.audioMode() === 'call';
    const requestMic = async (): Promise<MediaStream> => {
      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error(
          'Dieser Browser gibt kein Mikrofon frei. Bitte die Seite über https in Chrome oder Samsung Internet öffnen (nicht in einer In-App-Ansicht).'
        );
      }
      // 'speaker' (default): ask for the raw microphone. With every voice-processing effect off,
      // Android keeps the phone in normal media mode: playback on the regular loudspeaker at media
      // volume. Asking for echo cancellation switches Android into call mode (earpiece, call volume).
      // The price is that the phone no longer removes the assistant's own voice from the microphone;
      // see the echo guard below.
      // 'call': the phone's echo cancellation, for comparison (DEV sheet).
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: callMode,
          noiseSuppression: callMode,
          autoGainControl: callMode,
        },
      });
      if (!callMode) {
        return stream;
      }
      // In call mode Chrome on Android offers the loudspeaker as the input device "Speakerphone".
      try {
        const devices = await navigator.mediaDevices.enumerateDevices();
        const speakerphone = devices.find(
          (d) => d.kind === 'audioinput' && /speakerphone|lautsprecher/i.test(d.label)
        );
        const current = stream.getAudioTracks()[0]?.getSettings().deviceId;
        if (speakerphone && speakerphone.deviceId !== current) {
          const routed = await navigator.mediaDevices.getUserMedia({
            audio: {
              deviceId: { exact: speakerphone.deviceId },
              echoCancellation: true,
              noiseSuppression: true,
              autoGainControl: true,
            },
          });
          stream.getTracks().forEach((track) => track.stop());
          return routed;
        }
      } catch {
        // Keep the default call-mode stream.
      }
      return stream;
    };

    // Pauses between spoken sentences are the listening windows of the echo guard.
    this.playback.setChunkGapMs(callMode ? 0 : this.echoMarginMs() + 200);

    // Ask for the microphone first, right after the tap, so the permission prompt
    // appears immediately and a refusal is not mistaken for a model loading problem.
    let pendingStream: MediaStream | null = await requestMic();
    try {
      const track = pendingStream.getAudioTracks()[0];
      const st = track?.getSettings();
      this.micDescription =
        `${track?.label ?? 'unknown'}; echoFilter=${st?.echoCancellation} noiseFilter=${st?.noiseSuppression} ` +
        `gain=${st?.autoGainControl} ${st?.sampleRate ?? '?'}Hz${track?.muted ? ' TRACK MUTED' : ''}`;
    } catch {
      // diagnosis only
    }
    const getMicStream = async (): Promise<MediaStream> => {
      const stream = pendingStream ?? (await requestMic());
      pendingStream = null;
      return callMode ? stream : this.attachEchoDetector(ctx, stream);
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
      onFrameProcessed: (probs, frame) => {
        this.lastSpeechProb = probs.isSpeech;
        let sumSq = 0;
        for (let i = 0; i < frame.length; i++) {
          sumSq += frame[i] * frame[i];
        }
        const rms = Math.sqrt(sumSq / Math.max(1, frame.length));
        this.noteMicFrame(probs.isSpeech, rms);
        if (this.muted() || this.isIntroActive()) {
          this.micLevelSmoothed = 0;
          return;
        }
        this.trackEchoGuard(probs.isSpeech);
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
        // Echo guard: speech that starts while the assistant is audible is most likely the
        // assistant itself coming back through the loudspeaker.
        this.cleanSpeechFrames = 0;
        this.framesSinceClean = null;
        this.segmentSuspect =
          this.audioMode() === 'speaker' && this.playback.quietForMs() < this.echoMarginMs();
        // Only show listening immediately when assistant isn't actively talking/working.
        // While assistant is speaking or running, wait for confirmed onSpeechRealStart
        // to avoid loudspeaker self-interruption.
        if (!this.segmentSuspect && !this.isTurnRunning()) {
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
        if (this.segmentSuspect) {
          return; // decided frame by frame in trackEchoGuard
        }
        this.isUserSpeaking.set(true);
        if (this.isTurnRunning()) {
          this.triggerBargeIn();
        }
      },
      onVADMisfire: () => {
        this.utteranceStartedDuringIntro = false;
        this.segmentSuspect = false;
        this.framesSinceClean = null;
        this.isUserSpeaking.set(false);
      },
      onSpeechEnd: (audio: Float32Array) => {
        this.isUserSpeaking.set(false);
        const startedDuringIntro = this.utteranceStartedDuringIntro;
        const suspect = this.segmentSuspect;
        const cleanFrames = this.framesSinceClean;
        this.utteranceStartedDuringIntro = false;
        this.segmentSuspect = false;
        this.framesSinceClean = null;
        this.cleanSpeechFrames = 0;
        const ms = Math.round(audio.length / 16);
        if (this.muted() || this.isIntroActive() || startedDuringIntro) {
          this.debugLog(
            `vad: ${ms} ms segment ignored (${this.muted() ? 'muted' : this.isIntroActive() ? 'intro still playing' : 'began during the intro'})`
          );
          return;
        }
        if (suspect) {
          // only the assistant's own voice: never send it as a user turn
          this.debugLog(`echo-guard: dropped own-voice segment (${Math.round(audio.length / 16)} ms)`);
          return;
        }
        if (cleanFrames !== null) {
          // The segment began as echo and the user took over in a pause: keep only the user's part.
          const keep = Math.min(audio.length, (cleanFrames + ECHO_PRE_ROLL_FRAMES) * VAD_FRAME_SAMPLES);
          audio = audio.subarray(audio.length - keep);
        }
        if (audio.length < MIN_UTTERANCE_SAMPLES) {
          this.debugLog(`vad: ${ms} ms segment too short, ignored`);
          return;
        }
        this.debugLog(`vad: ${Math.round(audio.length / 16)} ms segment sent`);
        this.sendAudioUtterance(audio);
      },
    });

    this.vad = vad;
    if (new URLSearchParams(location.search).has('debug')) {
      // test hook: lets an automated browser test trigger a talk-over check by hand
      (window as unknown as { __voice?: VoiceSessionService }).__voice = this;
    }
    this.debugLog(
      `audio: mode=${this.audioMode()} echoMargin=${Math.round(this.echoMarginMs())}ms ` +
        `outputLatency=${Math.round(this.playback.outputLatencySec() * 1000)}ms mic="${this.micDescription}"`
    );
  }

  /**
   * Diagnosis: for the first minute, one line every 10 s with what the microphone delivered and
   * what the speech detector made of it; later only when a speech segment does not end.
   */
  private noteMicFrame(speechProb: number, rms: number): void {
    this.micStat.frames++;
    this.micStat.maxProb = Math.max(this.micStat.maxProb, speechProb);
    this.micStat.maxRms = Math.max(this.micStat.maxRms, rms);
    this.micStat.speechFrames += speechProb >= 0.52 ? 1 : 0;
    if (this.micStat.frames < 312) {
      return; // ~10 s of 32 ms frames
    }
    const s = this.micStat;
    const stuck = s.speechFrames > 280; // speech almost the whole time: room noise or echo
    if (this.micStatLines < 6 || stuck) {
      this.micStatLines++;
      this.debugLog(
        `mic: 10 s peak level=${(20 * Math.log10(s.maxRms + 1e-9)).toFixed(0)}dBFS ` +
          `max speech=${s.maxProb.toFixed(2)} speech frames=${s.speechFrames}/${s.frames}` +
          `${stuck ? ' (speech never pauses)' : ''}${this.muted() ? ' muted' : ''}`
      );
    }
    this.micStat = { frames: 0, maxProb: 0, maxRms: 0, speechFrames: 0 };
  }

  /**
   * How long after the last sound left the app the microphone may still hear it:
   * output latency of the device plus input latency, VAD framing and room tail.
   */
  private echoMarginMs(): number {
    const latencySec = this.playback.outputLatencySec();
    const latencyMs = latencySec > 0 ? latencySec * 1000 : 120;
    return Math.min(400, Math.max(40, latencyMs)) + 300;
  }

  /**
   * Echo guard for 'speaker' mode, called for every 32 ms microphone frame.
   * A speech segment that began while the assistant was audible stays "suspect". It is accepted
   * as the user's voice only when clear speech continues after the assistant has been silent for
   * longer than the echo margin, i.e. in a pause between sentences or after the answer.
   */
  private trackEchoGuard(speechProb: number): void {
    if (this.framesSinceClean !== null) {
      this.framesSinceClean++;
    }
    if (!this.segmentSuspect) {
      return;
    }
    if (speechProb >= 0.6 && this.playback.quietForMs() > this.echoMarginMs()) {
      if (++this.cleanSpeechFrames >= ECHO_CLEAN_FRAMES) {
        this.segmentSuspect = false;
        this.cleanSpeechFrames = 0;
        this.framesSinceClean = ECHO_CLEAN_FRAMES;
        this.isUserSpeaking.set(true);
        this.debugLog(
          `echo-guard: user speech accepted ${Math.round(this.playback.quietForMs())} ms after output` +
            (this.isTurnRunning() ? ' -> barge-in' : '')
        );
        if (this.isTurnRunning()) {
          this.triggerBargeIn();
        }
      }
    } else if (speechProb < 0.35 || this.playback.quietForMs() === 0) {
      this.cleanSpeechFrames = 0;
    }
  }

  /**
   * Hooks the echo detector to the microphone. With ?echosim=<gain> in the address the assistant's
   * own output is mixed into the microphone (150 ms late), to test without a real loudspeaker.
   */
  private attachEchoDetector(ctx: AudioContext, stream: MediaStream): MediaStream {
    for (const node of this.micNodes) {
      try {
        node.disconnect();
      } catch {
        // Ignore
      }
    }
    this.micNodes = [];
    let micStream = stream;
    try {
      const simGain = Number(new URLSearchParams(location.search).get('echosim') ?? 0);
      const tap = this.playback.getOutputTap();
      if (simGain > 0 && tap) {
        const mix = ctx.createMediaStreamDestination();
        const rawMic = ctx.createMediaStreamSource(stream);
        const delay = ctx.createDelay(1);
        delay.delayTime.value = 0.15;
        const gain = ctx.createGain();
        gain.gain.value = simGain;
        rawMic.connect(mix);
        tap.connect(delay);
        delay.connect(gain);
        gain.connect(mix);
        this.micNodes.push(mix, rawMic, delay, gain);
        micStream = mix.stream;
      }
      const ref = this.playback.getReferenceAnalyser();
      if (ref) {
        const source = ctx.createMediaStreamSource(micStream);
        const analyser = ctx.createAnalyser();
        analyser.fftSize = ref.fftSize;
        analyser.smoothingTimeConstant = 0;
        source.connect(analyser);
        this.micNodes.push(source, analyser);
        if (this.detector) {
          this.detector.setMicAnalyser(analyser);
        } else {
          this.detector = new EchoDetector(ref, analyser, ctx.sampleRate);
        }
        // Own clock: microphone frames arrive in bursts on a busy phone, the comparison must not.
        if (this.detectorTimer === null) {
          this.detectorTimer = setInterval(() => this.detectorTick(), DETECTOR_TICK_MS);
        }
      }
    } catch (err) {
      console.warn('echo detector unavailable', err);
      this.detector = null;
    }
    return micStream;
  }

  private detectorTick(): void {
    const speechProb = this.muted() ? 0 : this.lastSpeechProb;
    const excess = this.runDetector(speechProb);
    if (this.muted() || this.isIntroActive()) {
      return;
    }
    this.trackTalkOver(speechProb, excess);
  }

  /** Runs the echo detector once; returns the bands only a voice in the room explains. */
  private runDetector(speechProb: number): number {
    if (!this.detector) {
      return 0;
    }
    const quiet = this.playback.quietForMs();
    const learn =
      quiet < 500 && !this.playback.isPaused() && this.verify === null && !this.isUserSpeaking();
    const roomQuiet = quiet > 800 && speechProb < 0.2 && !this.isUserSpeaking();
    const excess = this.detector.process(learn, roomQuiet);
    if (!this.gapReduced && this.detector.calibrated()) {
      this.gapReduced = true;
      this.playback.setChunkGapMs(TALK_OVER_GAP_MS);
      this.debugLog(`talk-over: ready (${this.detector.describe()})`);
    }
    return excess;
  }

  /**
   * Talking over the assistant in 'speaker' mode, called for every 32 ms microphone frame.
   * 1. While the assistant is audible, the echo detector reports sound that is neither our own
   *    echo nor room noise. After ~100 ms of that plus speech, the output is muted at once.
   * 2. In the silence that follows, the voice must go on. Then the answer is cut for good and the
   *    server is told what had been heard up to the mute. If the voice does not go on, it was our
   *    own echo: the answer resumes and the detector gets stricter.
   */
  private trackTalkOver(speechProb: number, excess: number): void {
    const detector = this.detector;
    if (!detector || !detector.calibrated()) {
      return;
    }
    const v = this.verify;
    if (v) {
      // Listen only once the assistant's own voice has certainly died away, whatever the device delay is.
      const waited = performance.now() - v.startedAt;
      const settle = this.echoMarginMs() + VERIFY_SETTLE_MS;
      if (waited < settle) {
        return;
      }
      if (speechProb >= 0.6 && detector.aboveNoise() >= VERIFY_MIN_BANDS) {
        v.hits++;
      }
      if (v.hits >= VERIFY_HITS) {
        if (this.segmentSuspect) {
          // keep the user's part of the running speech segment, from the mute onwards
          this.segmentSuspect = false;
          this.framesSinceClean = Math.round(waited / 32) + TALK_OVER_FRAMES;
        }
        this.cleanSpeechFrames = 0;
        this.debugLog(`talk-over: confirmed, answer cut after ${v.heard.spokenMs} ms`);
        this.triggerBargeIn(v.heard);
      } else if (waited > settle + VERIFY_WINDOW_MS || (v.hits === 0 && waited > settle + VERIFY_GIVE_UP_MS)) {
        this.verify = null;
        detector.falseAlarm();
        this.isUserSpeaking.set(false);
        this.playback.resume(RESUME_BACKOFF_MS / 1000);
        this.resumeKaraoke(RESUME_BACKOFF_MS);
        this.debugLog(`talk-over: own voice, resumed (${detector.describe()})`);
      }
      return;
    }
    const audible = this.playback.quietForMs() < this.echoMarginMs();
    if (!audible || this.playback.isPaused() || !this.isTurnRunning()) {
      this.talkOverStreak = 0;
      return;
    }
    this.peakExcess = Math.max(this.peakExcess, excess);
    if (excess >= TALK_OVER_MIN_BANDS && speechProb >= 0.5) {
      this.talkOverStreak++;
    } else {
      this.talkOverStreak = 0;
    }
    if (this.talkOverStreak >= TALK_OVER_FRAMES) {
      this.beginTalkOverCheck(excess);
    }
  }

  /** Step 1 of trackTalkOver: mute at once, remember what was heard, then wait for the verdict. */
  private beginTalkOverCheck(excess: number): void {
    if (!this.detector || this.verify) {
      return;
    }
    this.talkOverStreak = 0;
    const heard = this.heardSnapshot();
    this.playback.pause();
    this.pauseKaraoke();
    this.isUserSpeaking.set(true);
    this.detector.markSuspicion();
    this.verify = { startedAt: performance.now(), hits: 0, heard };
    this.debugLog(`talk-over: muted after ${heard.spokenMs} ms (${excess} bands), checking`);
  }

  /** The assistant's words the user has heard in the running turn (the word being spoken does not count). */
  private heardSnapshot(): HeardSnapshot {
    const state = this.captionState();
    const own = state.role === 'assistant' && this.assistantCaptionTurn === this.activeTurn;
    const words = own ? state.words.map((w) => w.text) : [];
    if (words.length > 0 && this.pendingChunkWords.length > 0) {
      words.pop();
    }
    return { turn: this.activeTurn, text: words.join(' '), spokenMs: this.playback.spokenMs() };
  }

  /** Console plus server log, so behaviour on a phone can be read in backend/server.log. */
  private debugLog(message: string): void {
    console.log(message);
    this.sendJson({ type: 'client_log', message });
  }

  /** Tapping the stage always interrupts the assistant (works in every audio mode). */
  interruptByTap(): void {
    if (this.isIntroActive() || !this.isTurnRunning()) {
      return;
    }
    this.triggerBargeIn();
  }

  /** DEV: switch between normal loudspeaker and call mode. Needs a fresh microphone, so reload. */
  setAudioMode(mode: AudioMode): void {
    if (this.audioMode() === mode) {
      return;
    }
    try {
      localStorage.setItem(AUDIO_STORAGE_KEY, mode);
    } catch {
      // Ignore storage errors
    }
    location.reload();
  }

  private loadAudioMode(): AudioMode {
    // The raw microphone ('speaker') exists only because phones switch to call routing when the
    // browser's echo filter is on. A laptop or PC has no call routing, and its far-field microphone
    // needs the browser's echo filter, noise suppression and gain control, so it starts in 'call'.
    const fallback: AudioMode = /Android|iPhone|iPad|iPod/i.test(navigator.userAgent) ? 'speaker' : 'call';
    try {
      const saved = localStorage.getItem(AUDIO_STORAGE_KEY);
      return saved === 'call' || saved === 'speaker' ? saved : fallback;
    } catch {
      return fallback;
    }
  }

  private isTurnRunning(): boolean {
    return (
      this.playback.hasActiveOrQueued() ||
      (this.activeTurn !== null && !this.serverDoneForTurn)
    );
  }

  /**
   * Stops the answer. The server gets the words heard so far and the time of the cut,
   * so the assistant knows that everything after that point was never heard.
   */
  private triggerBargeIn(heard?: HeardSnapshot): void {
    const snap = heard ?? this.heardSnapshot(); // before stopAll, which clears the captions' timers
    this.playback.stopAll();
    this.activeTurn = null;
    this.serverDoneForTurn = true;
    this.statusText.set(null);
    this.isThinking.set(false);
    this.sendJson({ type: 'interrupt', turn: snap.turn, heard: snap.text, spoken_ms: snap.spokenMs });
  }

  private sendAudioUtterance(samples: Float32Array): void {
    if (this.isTurnRunning()) {
      this.triggerBargeIn();
    }

    const wavBuffer = encodeWav16kMono(samples, 16000);
    const data = arrayBufferToBase64(wavBuffer);
    const turn = ++this.turnCounter;
    this.playback.resetSpoken();
    if (this.detector && this.audioMode() === 'speaker') {
      this.debugLog(`talk-over: last answer peak ${this.peakExcess} bands (${this.detector.describe()})`);
      this.peakExcess = 0;
    }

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
    if (/dynamically imported module|module script failed/i.test(detail)) {
      // The page is older than the server's build (a file it wants no longer exists): load the new build once.
      try {
        if (!sessionStorage.getItem('css_voice_demo_reloaded')) {
          sessionStorage.setItem('css_voice_demo_reloaded', '1');
          location.reload();
          return;
        }
      } catch {
        // Fall through to the visible error
      }
    }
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
      onStart: (durationSec) => {
        // Caption strip stays empty during the intro; the UI times the intro text with this
        this.introAudioMs.set(durationSec ? durationSec * 1000 : INTRO_NO_AUDIO_DURATION_MS);
      },
      onEnd: () => {
        this.finishIntro();
      },
    });
  }

  private finishIntro(): void {
    this.isIntroActive.set(false);
    if (this.utteranceStartedDuringIntro) {
      // A speech segment is running: usually the intro's own echo, but the user may be answering
      // already. Do not throw the whole segment away; let the echo guard keep the part in which
      // clear speech goes on after the intro has died away.
      this.utteranceStartedDuringIntro = false;
      this.segmentSuspect = true;
      this.cleanSpeechFrames = 0;
      this.framesSinceClean = null;
    }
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
    this.chunkStartedAt = performance.now();
    this.karaokePausedElapsed = null;

    let cumWeight = weights[0];
    for (let i = 1; i < wordObjs.length; i++) {
      const pending = {
        word: wordObjs[i],
        turn,
        atMs: Math.round((cumWeight / totalWeight) * totalMs),
      };
      cumWeight += weights[i];
      this.pendingChunkWords.push(pending);
      this.scheduleWord(pending, pending.atMs);
    }
  }

  private scheduleWord(pending: { word: CaptionWord; turn: number; atMs: number }, delayMs: number): void {
    const { word, turn } = pending;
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

  /** Freeze the word highlight together with the muted audio. */
  private pauseKaraoke(): void {
    for (const t of this.wordTimers) {
      clearTimeout(t);
    }
    this.wordTimers = [];
    this.karaokePausedElapsed = performance.now() - this.chunkStartedAt;
  }

  private resumeKaraoke(backoffMs: number): void {
    if (this.karaokePausedElapsed === null) {
      return;
    }
    const elapsed = Math.max(0, this.karaokePausedElapsed - backoffMs);
    this.karaokePausedElapsed = null;
    this.chunkStartedAt = performance.now() - elapsed;
    for (const pending of [...this.pendingChunkWords]) {
      this.scheduleWord(pending, Math.max(0, pending.atMs - elapsed));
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
