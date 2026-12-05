import { computed, inject, Injectable, OnDestroy, signal } from '@angular/core';
import type { MicVAD } from '@ricky0123/vad-web';
import {
  appendFrame,
  AssistantMode,
  CaptionStripState,
  configMessage,
  CaptionWord,
  Dialect,
  DIALECTS,
  EngineName,
  IntroPhase,
  MAX_UTTERANCE_FRAMES,
  mergeFrames,
  midAnswer,
  pickFiller,
  ReadyMessage,
  reconnectDelayMs,
  ServerMessage,
  StageCard,
  VoiceOrbState,
} from './protocol';
import { arrayBufferToBase64, encodeWav16kMono } from './audio-wav';
import { AudioPlaybackService } from './audio-playback.service';
import { EchoDetector } from './echo-detector';
import { looksLikeEcho } from './echo-text';
import { ECHO_PROCESSOR, loadEchoWorklet } from './echo-worklet';
import { serviceAddress } from './service-address';
import { findSpeech, wordTimes } from './word-times';

// Not the keys of demo-one/frontend, which can be served from the same address: a mode, engine, dialect or audio
// mode picked in that screen's DEV sheet must not follow the visitor into this one, which has no control to change it back.
const MODE_STORAGE_KEY = 'mycss_voice_mode';
const ENGINE_STORAGE_KEY = 'mycss_voice_engine';
const DIALECT_STORAGE_KEY = 'mycss_voice_dialect';
const AUDIO_STORAGE_KEY = 'mycss_voice_audio';
const MIN_UTTERANCE_SAMPLES = 4800; // 300 ms at 16 kHz
const VAD_FRAME_SAMPLES = 512; // one Silero v5 frame = 32 ms at 16 kHz
const ECHO_CLEAN_FRAMES = 3; // ~100 ms of clear speech in a pause counts as the user
const ECHO_PRE_ROLL_FRAMES = 6; // ~190 ms kept before that point
// Talking over the assistant in 'speaker' mode (see EchoDetector and trackTalkOver).
const TALK_OVER_MIN_BANDS = 8; // frequency bands that neither echo nor room noise explain
const TALK_OVER_FRAMES = 3; // ~100 ms of that before the output is muted
const DETECTOR_TICK_MS = 32;
const VERIFY_MIN_BANDS = 6; // bands above echo and noise that count as the caller's voice during the check
// Barge-in that feels human: on a suspicion the answer is turned down, not stopped. It is cut only after
// CUT_VOICE_MS of the caller's voice (about two words), so a "mhm" or "ja" never cuts it.
const DUCK_LEVEL = 0.3;
const CUT_VOICE_MS = 600;
const VERIFY_QUIET_MS = 400; // no voice this long during the check: echo or a backchannel, back to full volume
const ECHO_ONLY_VOICE_MS = 100; // less voice than this during a check: it was our own echo (detector gets stricter)
const REWIND_AFTER_DUCK_MS = 300; // ducked at least this long: repeat a little, the caller may have missed words
const RESUME_BACKOFF_MS = 250; // repeated after a wrong suspicion so no syllable is lost
const TALK_OVER_GAP_MS = 120; // pause between sentences once talking over works
// The answer is cut for good only when the caller's words are understood (see holdForCaller).
const HOLD_MAX_MS = 12000; // no verdict from speech recognition this long: the caller is talking, cut
const RECENT_SPOKEN_MS = 20000; // her words of the last 20 s are compared with the caller's (echo-text.ts)
const ECHO_STATS_MS = 10000;
// Turn-taking (protocol v2): think at the first pause, talk only once the turn is confirmed.
const VAD_REDEMPTION_MS = 1100; // the VAD's own end of speech; always after our commit (max 1000 ms)
const SNAPSHOT_SILENCE_MS = 300; // silence after which the utterance so far is sent as a snapshot (final: false)
const DEFAULT_HOLD_MS = 550; // commit after this much silence unless the server suggested a hold (`endpoint`)
const MIN_HOLD_MS = 300;
const MAX_HOLD_MS = 1000;
const RESUME_SPEECH_FRAMES = 3; // ~100 ms of speech after a snapshot: the caller goes on (`resume`)
const MIN_SPEECH_FRAMES = 9; // ~280 ms, as the VAD's minSpeechMs: shorter is a misfire
const PRE_ROLL_KEEP_FRAMES = 10; // ~300 ms kept before the first word (the VAD's preSpeechPadMs)
// At commit: one short dialect "mhm" unless a `say` is already there (first sound ~0.8 s: commit hold 550 ms + this).
// The answer comes >= 1 s after commit (STT of the last piece + harness), so waiting longer only adds silence. Not 0:
// a caller who only paused mid-sentence goes on right after the commit, and on a phone speech that starts while the
// "mhm" is audible must first pass the echo guard. In this short wait it is known at once as the caller's.
const ACK_WAIT_MS = 250;
const ACK_RETRY_MS = 64; // speech again right at that moment, not yet the ~100 ms of a new utterance: look again
const ACK_RETRIES = 4;
// The caller goes on after a commit and the answer's first `say` arrives before that speech is decided (on a phone
// the echo guard needs the "mhm" to be silent first): the answer waits, at most this long.
const HELD_ANSWER_MAX_MS = 1500;
const HELD_ANSWER_QUIET_MS = 300; // the caller has been silent this long: they are not going on, the answer plays
const FILLER_NO_REPEAT = 3; // a filler clip id is not used again within this many fillers

/** One utterance of the caller, from the first speech frame on (see trackTurnTaking). */
interface Utterance {
  frames: Float32Array[]; // 16 kHz, 512-sample frames, pre-roll included
  speechFrames: number;
  silentFrames: number;
  realStarted: boolean; // ~280 ms of speech: it counts (else a misfire)
  phase: 'speaking' | 'held' | 'committed';
  turn: number | null; // set at the first snapshot
  speechSinceSnap: number;
  ignored: boolean; // e.g. a backchannel ("mhm") during the answer
  capped: boolean; // reached the server's 60 s: later frames are dropped
  merged: boolean; // holds a committed turn that was taken back (see mergeCommitted): it must be sent
}

interface FillerClipBuffer {
  id: string;
  text: string;
  buffer: AudioBuffer;
}

/** What the user had heard of the assistant's answer when it was cut off. */
interface HeardSnapshot {
  turn: number | null;
  text: string;
  spokenMs: number;
}

/** 'speaker' = normal media playback on the loudspeaker; 'call' = phone call mode with echo cancellation. */
export type AudioMode = 'speaker' | 'call';
const FALLBACK_INTRO_TEXT =
  'Hey, ich bin Cassie, der KI-Assistent der CSS. Wie kann ich dir helfen?';
const INTRO_FALLBACK_TIMEOUT_MS = 3000;
const INTRO_NO_AUDIO_DURATION_MS = 5000;
const RENDERABLE_CARD_TYPES = new Set([
  'cost_split',
  'progress',
  'key_facts',
  'flow',
  'sources',
  'line_chart',
  'handover',
  'contact',
]);
/** Server error codes the element tells the caller about in a short line of its own (see `notice`). */
const NOTICE_CODES = new Set(['stt_failed', 'busy', 'engine_unavailable']);
/** The element's own notice when the caller spoke longer than the server's 60 s. */
const NOTICE_TOO_LONG = 'too_long';
/** Close code of the Java relay when it takes no more calls ("busy"). */
const CLOSE_BUSY = 1013;

@Injectable({ providedIn: 'root' })
export class VoiceSessionService implements OnDestroy {
  private readonly playback = inject(AudioPlaybackService);

  readonly started = signal(false);
  readonly starting = signal(false);
  readonly connected = signal(false);
  readonly muted = signal(false);
  readonly micAvailable = signal(false);

  readonly mode = signal<AssistantMode>(this.loadSavedMode());
  readonly engine = signal<EngineName>(this.loadEngine());
  readonly dialect = signal<Dialect>(this.loadDialect());
  /** Standard German of the sentence being spoken (harness engine sends it as `text_de`); captions show the dialect. */
  readonly captionTextDe = signal<string | null>(null);
  readonly audioMode = signal<AudioMode>(this.loadAudioMode());
  readonly readyInfo = signal<ReadyMessage | null>(null);
  readonly lastError = signal<string | null>(null);
  /**
   * A short line for the caller: `code` is a server error code ("stt_failed", "busy", "engine_unavailable"),
   * "restarted" (the link broke during a turn, the next one starts a new conversation) or "too_long" (the
   * caller spoke longer than 60 s; only the first 60 s are answered). `text` is the
   * server's own (localized) text, if it sent one; the element has its own texts for each code.
   */
  readonly notice = signal<{ code: string; text: string | null } | null>(null);

  readonly cards = signal<StageCard[]>([]);
  readonly visibleCards = computed(() =>
    this.cards().filter((c) => RENDERABLE_CARD_TYPES.has(c.type)),
  );
  readonly statusText = signal<string | null>(null);
  readonly captionState = signal<CaptionStripState>({
    resetKey: 0,
    role: 'empty',
    words: [],
    activeWordId: null,
  });

  readonly introPhase = signal<IntroPhase>('idle');
  readonly introText = signal<string>('');
  /** Length of the spoken intro, set when it starts playing (null before that). */
  readonly introAudioMs = signal<number | null>(null);
  /** When each word of the greeting is said, in milliseconds from the start of its sound. */
  readonly introWordTimes = signal<number[]>([]);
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

  /** Where the voice service is, if not on the page's own site (the element's `service-url`). */
  serviceUrl = '';
  private ws: WebSocket | null = null;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private shouldReconnect = false;
  /** Tries since the service last answered (`ready`): sets the wait before the next one. */
  private reconnectAttempt = 0;
  /** The count before the last `ready`: the server sends `ready` before its engine starts, so an engine
   *  that then fails ("engine_unavailable") must not set the wait back to 1 s. */
  private attemptBeforeReady = 0;

  private vad: MicVAD | null = null;
  /** The microphone being set up, so that only one is (see ensureVad). */
  private vadInit: Promise<void> | null = null;
  /** Counts sessions: work of a session that was stopped meanwhile is dropped (see stopSession). */
  private sessionGen = 0;
  /** `lastError` holds the error of a turn (not of the microphone or the link). */
  private turnError = false;
  private micLevelSmoothed = 0;

  private helloSent = false;
  private introStarted = false;
  /**
   * The greeting's timing, set by the screen. `introNotBefore`: the earliest moment it may be
   * announced (a `performance.now()` time). `introLeadMs`: how long after that its sound starts.
   * In between the screen makes room for the words (the orb moves up).
   */
  introNotBefore = 0;
  introLeadMs = 0;
  private introTimer: ReturnType<typeof setTimeout> | null = null;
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
  private rawMic: MediaStream | null = null; // the microphone itself, in front of the echo canceller
  private talkOverStreak = 0;
  /** A talk-over check in progress: the answer is ducked; `heard` = what was played at full volume. */
  private verify: {
    startedAt: number;
    voiceMs: number;
    lastVoiceAt: number;
    heard: HeardSnapshot;
  } | null = null;
  private detectorTimer: ReturnType<typeof setInterval> | null = null;
  /**
   * The caller spoke over the answer (or over the pause before it): the answer is paused, not cut, until speech
   * recognition shows real words of the caller (`newTurn` is the caller's turn once its first snapshot is sent).
   * No words, or her own words (her echo), and the answer goes on. See holdForCaller.
   */
  private held: {
    heard: HeardSnapshot;
    newTurn: number | null;
    since: number;
    timer: ReturnType<typeof setTimeout>;
  } | null = null;
  /** What she said lately (dialect text, the Standard German behind it, fillers), for looksLikeEcho. */
  private recentSpoken: { text: string; at: number }[] = [];
  /** Turns with a non-empty transcript: their "mhm" may play (see scheduleAck). */
  private heardTurns = new Set<number>();
  private ackWaiting: number | null = null;
  // Echo canceller (echo-canceller.ts) between the microphone and everything that listens to it.
  private echoNode: AudioWorkletNode | null = null;
  private echoDest: MediaStreamAudioDestinationNode | null = null;
  private echoStatsTimer: ReturnType<typeof setInterval> | null = null;
  private echoStatLines = 0;
  private echoLogNext = false;
  private echoDelayMs = 0;
  private lastSpeechProb = 0;
  private gapReduced = false;
  private peakExcess = 0;

  // Turn-taking state (protocol v2), see trackTurnTaking.
  private utterance: Utterance | null = null;
  private preRoll: Float32Array[] = [];
  private holdMs = new Map<number, number>(); // turn -> hold suggested by the server (`endpoint`)
  private sayTurns = new Set<number>(); // turns for which a `say` has arrived
  private cancelledTurns = new Set<number>(); // `cancel` without reason: later `say`s of the turn are dropped
  private committedUtterance: { turn: number; frames: Float32Array[] } | null = null; // until its first `say`
  private fillers: Record<string, FillerClipBuffer[]> = {};
  private fillerPackSeq = 0; // packs decode asynchronously: only the newest one (the current dialect) is kept
  private recentFillerIds: string[] = [];
  private fillerTurn: number | null = null; // the turn that already got its one ack
  private ackTimer: ReturnType<typeof setTimeout> | null = null;
  /** The answer's messages, kept back while the caller goes on after the commit (see holdAnswer). */
  private heldAnswer: { turn: number; raws: string[]; timer: ReturnType<typeof setTimeout> } | null = null;

  private playingSay: { turn: number; seq: number } | null = null; // for `playback` reports to the engine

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
    // stopSession() during the start (permission prompt, model loading) ends this start.
    const session = this.sessionGen;
    this.starting.set(true);
    this.lastError.set(null);

    // 1. Synchronously create/resume AudioContext inside user gesture
    const ctx = this.playback.ensureContext();

    // 2. Open WebSocket
    this.shouldReconnect = true;
    this.connectWebSocket();

    // 3. Request mic & initialize VAD
    let failure: unknown = null;
    try {
      await this.ensureVad(ctx);
    } catch (err) {
      failure = err;
    }
    if (session !== this.sessionGen) {
      return; // stopped meanwhile: stopSession() has reset everything
    }
    if (failure) {
      this.reportMicError(failure);
      this.micAvailable.set(false);
      this.muted.set(true);
    } else {
      this.micAvailable.set(true);
      this.muted.set(false);
    }
    this.started.set(true);
    this.starting.set(false);
    this.flushPendingIntro();
  }

  /** One microphone at a time: a second call while one is being set up waits for that one. */
  private ensureVad(ctx: AudioContext): Promise<void> {
    if (this.vad) {
      return Promise.resolve();
    }
    if (!this.vadInit) {
      this.vadInit = this.initVad(ctx).finally(() => {
        this.vadInit = null;
      });
    }
    return this.vadInit;
  }

  async toggleMute(): Promise<void> {
    if (!this.started()) {
      return; // before the session runs (start prompt, startup) the microphone is not touched
    }
    if (!this.vad) {
      const session = this.sessionGen;
      const ctx = this.playback.ensureContext();
      try {
        await this.ensureVad(ctx);
        if (session !== this.sessionGen) {
          return;
        }
        this.micAvailable.set(true);
        this.muted.set(false);
        this.lastError.set(null);
      } catch (err) {
        if (session !== this.sessionGen) {
          return;
        }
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
      if (this.verify) {
        // Muted during a talk-over check: nobody is listened to any more, so the check can never end by
        // itself. Without this the answer stayed turned down to 30 % and no utterance counted afterwards.
        this.verify = null;
        this.playback.duck(1);
      }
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
    this.sendConfig();
  }

  /** DEV / dialect chip: engine and caller dialect for this connection (protocol v2 `config`). */
  setEngine(engine: EngineName): void {
    if (this.engine() === engine) {
      return;
    }
    this.engine.set(engine);
    this.store(ENGINE_STORAGE_KEY, engine);
    this.sendConfig();
  }

  setDialect(dialect: Dialect): void {
    if (this.dialect() === dialect) {
      return;
    }
    this.dialect.set(dialect);
    this.store(DIALECT_STORAGE_KEY, dialect);
    this.sendConfig();
  }

  /**
   * Engine and dialect are sent only when chosen in this browser (address, saved choice or chip); otherwise the
   * server's ENGINE / DIALECT settings apply and `ready` tells us which (a fresh browser must not switch a
   * server started with ENGINE=harness back to legacy). `?profile=lea` in the address logs a synthetic myCSS
   * customer in for this page (for a demo of the logged-in case); without it the server's PROFILE setting applies.
   */
  private sendConfig(): void {
    // The model too is sent only when chosen here: by default the server picks it (never Claude unasked).
    const msg = configMessage({
      mode: this.chosen('mode', MODE_STORAGE_KEY) ? this.mode() : undefined,
      engine: this.chosen('engine', ENGINE_STORAGE_KEY) ? this.engine() : undefined,
      dialect: this.chosen('dialect', DIALECT_STORAGE_KEY) ? this.dialect() : undefined,
      profile: new URLSearchParams(location.search).get('profile')?.trim() || undefined,
    });
    this.sendJson(msg);
  }

  /** True if `?param=` is in the address or a choice is saved under `key`. */
  private chosen(param: string, key: string): boolean {
    if (new URLSearchParams(location.search).get(param)) {
      return true;
    }
    try {
      return localStorage.getItem(key) !== null;
    } catch {
      return false;
    }
  }

  private store(key: string, value: string): void {
    try {
      localStorage.setItem(key, value);
    } catch {
      // Ignore storage errors
    }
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

    this.clearHeld();
    if (this.isIntroActive()) {
      this.playback.stopAll();
      this.finishIntro();
    } else if (this.isTurnRunning()) {
      this.triggerBargeIn(undefined, 'text');
    }

    const turn = ++this.turnCounter;
    this.playback.resetSpoken();
    this.activeTurn = turn;
    this.serverDoneForTurn = false;
    this.typedCaptionTurn = turn;
    this.cards.set([]);
    this.cardsTurn = null;
    this.statusText.set(null);
    this.notice.set(null);
    this.isThinking.set(true);

    // What the customer wrote is not shown: the captions are the assistant's words only.
    this.clearCaptions();
    this.sendJson({ type: 'text', turn, text });
  }

  resetConversation(): void {
    this.playback.stopAll();
    this.forgetHold();
    if (this.isIntroActive()) {
      this.finishIntro();
    }
    // Nothing the caller said before may be sent after it, and nothing of the old turn may still play.
    this.clearAckTimer();
    this.dropHeldAnswer();
    this.utterance = null;
    this.preRoll = [];
    this.committedUtterance = null;
    this.segmentSuspect = false;
    this.cleanSpeechFrames = 0;
    this.framesSinceClean = null;
    this.utteranceStartedDuringIntro = false;
    this.isUserSpeaking.set(false);
    this.activeTurn = null;
    this.serverDoneForTurn = true;
    this.cardsTurn = null;
    this.typedCaptionTurn = null;
    this.cards.set([]);
    this.clearCaptions();
    this.statusText.set(null);
    this.isThinking.set(false);
    this.lastError.set(null);
    this.notice.set(null);
    this.sendJson({ type: 'reset' });
  }

  /**
   * Whether sound can start without a press on the page now. Safari keeps an AudioContext made
   * outside a press suspended even after earlier presses; then the element asks for one.
   */
  canStartWithoutTap(): boolean {
    return this.playback.ensureContext().state === 'running';
  }

  /**
   * Ends the session: the microphone, the link to the server and every sound stop, and the
   * next startSession() begins afresh (the element calls this when it is closed).
   */
  stopSession(): void {
    // A start still waiting for the microphone or the detector ends without taking them.
    this.sessionGen++;
    this.ngOnDestroy();
    // Nothing of this conversation may reach the next one (a reopened element sends anew).
    this.clearAckTimer();
    this.dropHeldAnswer();
    this.activeTurn = null;
    this.serverDoneForTurn = true;
    this.cardsTurn = null;
    this.typedCaptionTurn = null;
    this.committedUtterance = null;
    this.utterance = null;
    this.preRoll = [];
    this.holdMs.clear();
    this.sayTurns.clear();
    this.cancelledTurns.clear();
    this.fillerTurn = null;
    this.playingSay = null;
    this.verify = null;
    this.talkOverStreak = 0;
    this.utteranceStartedDuringIntro = false;
    this.segmentSuspect = false;
    this.lastError.set(null);
    this.notice.set(null);
    this.reconnectAttempt = 0;
    this.attemptBeforeReady = 0;
    this.turnError = false;
    for (const node of this.micNodes) {
      try {
        node.disconnect();
      } catch {
        // Ignore
      }
    }
    this.micNodes = [];
    this.detachEchoCanceller();
    this.stopRawMic();
    this.clearHeld();
    this.heardTurns.clear();
    this.ackWaiting = null;
    this.recentSpoken = [];
    this.detector = null;
    this.gapReduced = false;
    this.muted.set(false);
    this.introWordTimes.set([]);
    this.introAudioMs.set(null);
    this.micAvailable.set(false);
    this.isUserSpeaking.set(false);
    this.isThinking.set(false);
    this.connected.set(false);
    this.cards.set([]);
    this.clearCaptions();
    this.statusText.set(null);
    this.introPhase.set('idle');
    this.isIntroActive.set(false);
    this.helloSent = false;
    this.clearIntroTimer();
    this.introStarted = false;
    this.pendingIntro = null;
    this.micLevelSmoothed = 0;
    this.started.set(false);
    this.starting.set(false);
  }

  ngOnDestroy(): void {
    this.shouldReconnect = false;
    this.clearAckTimer(); // neither a "mhm" nor a waiting answer may start after this
    this.dropHeldAnswer();
    this.clearIntroFallbackTimer();
    this.clearIntroTimer();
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
    const session = this.sessionGen;
    const callMode = this.audioMode() === 'call';
    const requestMic = async (): Promise<MediaStream> => {
      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error(
          'Dieser Browser gibt kein Mikrofon frei. Bitte die Seite über https in Chrome oder Samsung Internet öffnen (nicht in einer In-App-Ansicht).',
        );
      }
      // 'speaker' (default on Android): ask for the raw microphone. With every voice-processing effect off,
      // Android keeps the phone in normal media mode: playback on the regular loudspeaker at media
      // volume. Asking for echo cancellation switches Android into call mode (call volume; Chrome then
      // routes to "Speakerphone"). The phone no longer removes the assistant's own voice from the
      // microphone; our own echo canceller does (attachAudioFront).
      // 'call' (default elsewhere): the browser's echo cancellation. Chrome on Windows, macOS and Linux
      // cancels everything the browser plays, Web Audio included ("Chrome-wide echo cancellation").
      // On an iPhone (WebKit bug 326286) a raw microphone moves the sound to the earpiece, so it is used there.
      // Our own canceller runs behind it in both modes and removes what is left.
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
          (d) => d.kind === 'audioinput' && /speakerphone|lautsprecher/i.test(d.label),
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
      this.rawMic = stream;
      return this.attachAudioFront(ctx, stream, !callMode);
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

    let vad: MicVAD;
    try {
      vad = await this.newVad(MicVADClass, ctx, getMicStream);
    } catch (err) {
      // The microphone was granted but the detector failed: let the microphone go.
      pendingStream?.getTracks().forEach((track) => track.stop());
      throw err;
    }
    if (session !== this.sessionGen) {
      // The session was stopped while the detector loaded: it must not keep the microphone.
      void vad.destroy();
      pendingStream?.getTracks().forEach((track) => track.stop());
      throw new Error('session stopped');
    }
    this.vad = vad;
    if (new URLSearchParams(location.search).has('debug')) {
      // test hook: lets an automated browser test trigger a talk-over check by hand
      (window as unknown as { __voice?: VoiceSessionService }).__voice = this;
    }
    this.debugLog(
      `audio: mode=${this.audioMode()} echoMargin=${Math.round(this.echoMarginMs())}ms ` +
        `outputLatency=${Math.round(this.playback.outputLatencySec() * 1000)}ms mic="${this.micDescription}"`,
    );
  }

  /** The speech detector on the microphone, with the settings of this session. */
  private newVad(
    MicVADClass: typeof MicVAD,
    ctx: AudioContext,
    getMicStream: () => Promise<MediaStream>,
  ): Promise<MicVAD> {
    const files = serviceAddress(this.serviceUrl, location);
    return MicVADClass.new({
      model: 'v5',
      // Absolute: the element is shown on pages at several depths (/element/, /web/voice-agent/, /mobile/).
      // With `service-url` they come from the voice service, which serves them with the site.
      baseAssetPath: files.vad,
      onnxWASMBasePath: files.onnx,
      audioContext: ctx,
      startOnLoad: true,
      positiveSpeechThreshold: 0.52,
      negativeSpeechThreshold: 0.35,
      minSpeechMs: 280,
      redemptionMs: VAD_REDEMPTION_MS, // our own end of turn (snapshot, commit) runs earlier, see trackTurnTaking
      preSpeechPadMs: 300,
      submitUserSpeechOnPause: false,
      ortConfig: (ort) => {
        ort.env.logLevel = 'error';
        ort.env.wasm.numThreads = 1;
      },
      getStream: getMicStream,
      resumeStream: getMicStream,
      // The stream it gets is the echo canceller's output, kept across mutes: stop the real microphone instead.
      pauseStream: async (stream: MediaStream) => this.stopRawMic(stream),
      onFrameProcessed: (probs, frame) => {
        this.lastSpeechProb = probs.isSpeech;
        let sumSq = 0;
        for (let i = 0; i < frame.length; i++) {
          sumSq += frame[i] * frame[i];
        }
        const rms = Math.sqrt(sumSq / Math.max(1, frame.length));
        this.noteMicFrame(probs.isSpeech, rms);
        const copy = frame.slice();
        this.preRoll.push(copy);
        if (this.preRoll.length > PRE_ROLL_KEEP_FRAMES) {
          this.preRoll.shift();
        }
        if (this.muted()) {
          this.micLevelSmoothed = 0;
          return;
        }
        if (this.utterance) {
          this.addUtteranceFrame(this.utterance, copy);
        }
        if (this.isIntroActive()) {
          this.micLevelSmoothed = 0;
          return;
        }
        this.trackEchoGuard(probs.isSpeech);
        if (this.verify && !this.detector) {
          this.updateVerify(probs.isSpeech >= 0.6); // call mode: the browser removes the echo, speech is the caller
        }
        this.trackTurnTaking(probs.isSpeech);
        const normalized = Math.min(1, rms * 5.2);
        this.micLevelSmoothed = this.micLevelSmoothed * 0.65 + normalized * 0.35;
      },
      onSpeechStart: () => {
        if (this.muted()) {
          return;
        }
        this.beginUtterance();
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
        if (!this.segmentSuspect && this.playback.isFillerPlaying()) {
          this.playback.stopFiller(); // the caller speaks: a filler stops at once
        }
      },
      onSpeechRealStart: () => {
        // Decided by the utterance itself (see trackTurnTaking -> realStart), also for an utterance that
        // begins inside a VAD segment after a commit.
      },
      onVADMisfire: () => this.vadMisfire(),
      onSpeechEnd: () => this.endUtterance(),
    });
  }

  /** The VAD found its speech segment too short to count (under ~280 ms). */
  private vadMisfire(): void {
    this.releaseUnsentHold('too short for speech');
    if (this.utterance?.phase === 'held') {
      // a snapshot of it was sent already: the server holds the turn open until a commit
      this.endUtterance();
      return;
    }
    if (this.utterance?.merged) {
      // it carries a committed turn that was taken back: short as the new part is, the question must go out
      this.endUtterance();
      return;
    }
    this.utterance = null;
    this.utteranceStartedDuringIntro = false;
    this.segmentSuspect = false;
    this.framesSinceClean = null;
    this.isUserSpeaking.set(false);
  }

  /** ~280 ms of speech in the current utterance (what the VAD's onSpeechRealStart used to signal). */
  private realStart(): void {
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
    this.mergeCommitted();
    this.bargeInOrCheck();
  }

  /**
   * A committed turn is still without an answer sentence (and the server has not ended it): speech that goes on
   * now belongs to it. It is taken back only once that speech counts as an utterance (~280 ms, `realStarted`),
   * because the server drops the turn at the empty `interrupt` and a shorter sound is never sent as a turn of its own.
   */
  private mergePending(): boolean {
    const pending = this.committedUtterance;
    return (
      !!pending &&
      pending.turn === this.activeTurn &&
      !this.sayTurns.has(pending.turn) &&
      !this.serverDoneForTurn
    );
  }

  /** `u` is a new utterance after a commit, nothing of it sent yet: what a committed turn can be merged into. */
  private openContinuation(u: Utterance | null): u is Utterance {
    return !!u && u.phase === 'speaking' && u.turn === null && !u.ignored;
  }

  /** The caller's new speech after the commit counts as an utterance (~280 ms): the merge may happen. */
  private continuationCounts(): boolean {
    const u = this.utterance;
    return this.openContinuation(u) && u.realStarted;
  }

  /**
   * The caller goes on after a commit, before any answer was spoken ("Mini Franchise isch 300 … und d Rächnig
   * 1000"): drop the early work and treat everything as one utterance (one new turn). True if that was the case.
   * Called wherever the caller's new speech is accepted: at once (realStart), or on a phone by the echo guard or a
   * talk-over check when the speech began while our own "mhm" was audible.
   */
  private mergeCommitted(): boolean {
    const pending = this.committedUtterance;
    if (!pending || !this.mergePending()) {
      this.committedUtterance = null; // answered, ended or of another turn: nothing to merge any more
      return false;
    }
    const u = this.utterance;
    if (!this.openContinuation(u)) {
      return false; // no new utterance to take it (the committed one itself, or a backchannel): it stays committed
    }
    this.committedUtterance = null;
    // The whole question is sent, also its part under the "mhm": only an answer's echo is cut off (utteranceAudio).
    this.framesSinceClean = null;
    u.merged = true;
    // at most the server's 60 s: the beginning is kept, as for one long utterance
    const merged = mergeFrames(pending.frames, u.frames);
    u.frames = merged.frames;
    if (merged.full && !u.capped) {
      this.markCapped(u);
    }
    this.debugLog(`turn: caller went on after the commit of turn ${pending.turn}, one utterance`);
    this.triggerBargeIn({ turn: pending.turn, text: '', spokenMs: 0 }, 'merge');
    return true;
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
          `${stuck ? ' (speech never pauses)' : ''}${this.muted() ? ' muted' : ''}`,
      );
    }
    this.micStat = { frames: 0, maxProb: 0, maxRms: 0, speechFrames: 0 };
  }

  /**
   * How long after the last sound left the app the microphone may still hear it:
   * output latency of the device (or the echo delay the canceller measured) plus input latency, VAD framing
   * and room tail.
   */
  private echoMarginMs(): number {
    const latencySec = this.playback.outputLatencySec();
    // the delay the echo canceller measured is the real one (phones under-report outputLatency, Bluetooth more)
    const latencyMs = Math.max(latencySec > 0 ? latencySec * 1000 : 120, this.echoDelayMs);
    return Math.min(600, Math.max(40, latencyMs)) + 300;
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
            (this.isTurnRunning() ? ' -> barge-in check' : ''),
        );
        if (!this.mergePending()) {
          this.bargeInOrCheck();
        } else if (this.continuationCounts()) {
          this.mergeCommitted(); // only a filler was audible and no answer yet: the caller went on after a pause
        }
        // else: the caller may be going on, but this is not yet ~280 ms of speech in a new utterance. realStart()
        // merges if it gets there; if not, the committed turn stands.
      }
    } else if (speechProb < 0.35 || this.playback.quietForMs() === 0) {
      this.cleanSpeechFrames = 0;
    }
  }

  /**
   * The microphone as everything else hears it: through the echo canceller (echo-canceller.ts, an AudioWorklet
   * fed with the microphone and with what the playback service sends to the loudspeaker), then to the speech
   * detector. In 'speaker' mode the echo detector (talk-over) listens to the canceller's output too.
   * The canceller is made once and kept when the microphone is opened again (unmute): what it learned stays.
   * With ?echosim=<gain> in the address the assistant's own output is mixed into the microphone (150 ms late),
   * to test without a real loudspeaker. Without AudioWorklet support the raw microphone is used, as before.
   */
  private async attachAudioFront(ctx: AudioContext, stream: MediaStream, detect: boolean): Promise<MediaStream> {
    for (const node of this.micNodes) {
      try {
        node.disconnect();
      } catch {
        // Ignore
      }
    }
    this.micNodes = [];
    const tap = this.playback.getOutputTap();
    let source: AudioNode;
    try {
      source = ctx.createMediaStreamSource(stream);
      this.micNodes.push(source);
      const simGain = Number(new URLSearchParams(location.search).get('echosim') ?? 0);
      if (simGain > 0 && tap) {
        const mix = ctx.createGain();
        const delay = ctx.createDelay(1);
        delay.delayTime.value = 0.15;
        const gain = ctx.createGain();
        gain.gain.value = simGain;
        source.connect(mix);
        tap.connect(delay);
        delay.connect(gain);
        gain.connect(mix);
        this.micNodes.push(mix, delay, gain);
        source = mix;
      }
    } catch (err) {
      console.warn('microphone graph unavailable', err);
      return stream;
    }

    let cleaned: AudioNode | null = null;
    let out: MediaStream | null = null;
    try {
      if (!this.echoNode && tap) {
        await loadEchoWorklet(ctx);
        const node = new AudioWorkletNode(ctx, ECHO_PROCESSOR, {
          numberOfInputs: 2,
          numberOfOutputs: 1,
          outputChannelCount: [1],
          channelCount: 1,
          channelCountMode: 'explicit',
          channelInterpretation: 'speakers',
        });
        tap.connect(node, 0, 1);
        const dest = ctx.createMediaStreamDestination();
        node.connect(dest);
        node.port.onmessage = (e: MessageEvent) =>
          (e.data as { calibrated?: boolean })?.calibrated ? this.echoCancellerCalibrated() : this.noteEchoStats(e.data);
        this.echoNode = node;
        this.echoDest = dest;
        this.echoStatLines = 0;
        this.echoStatsTimer = setInterval(() => this.echoNode?.port.postMessage('stats'), ECHO_STATS_MS);
        this.debugLog(`echo-canceller: on (${ctx.sampleRate} Hz)`);
      }
      if (this.echoNode && this.echoDest) {
        source.connect(this.echoNode, 0, 0);
        cleaned = this.echoNode;
        out = this.echoDest.stream;
      }
    } catch (err) {
      this.debugLog(`echo-canceller: unavailable (${err instanceof Error ? err.message : String(err)}), raw microphone`);
      this.detachEchoCanceller();
    }
    if (!cleaned || !out) {
      // no canceller: the raw microphone (through the echo simulation, if any)
      if (source instanceof MediaStreamAudioSourceNode) {
        out = stream;
      } else {
        const dest = ctx.createMediaStreamDestination();
        source.connect(dest);
        this.micNodes.push(dest);
        out = dest.stream;
      }
      cleaned = source;
    }

    if (!detect) {
      return out;
    }
    try {
      const ref = this.playback.getReferenceAnalyser();
      if (ref) {
        const analyser = ctx.createAnalyser();
        analyser.fftSize = ref.fftSize;
        analyser.smoothingTimeConstant = 0;
        cleaned.connect(analyser);
        this.micNodes.push(analyser);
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
    return out;
  }

  /**
   * The canceller has learned her echo: from now on far less of it reaches the talk-over detector. What the detector
   * learned before (on the raw echo, during the greeting) would leave it deaf to a caller for minutes, as its
   * coupling comes down only slowly; it learns again on her next ~2 s of speech.
   */
  private echoCancellerCalibrated(): void {
    if (this.detector) {
      this.detector.restartCalibration();
      this.gapReduced = false;
      this.debugLog('talk-over: echo canceller calibrated, learning her echo again');
    }
  }

  /** The canceller's numbers: the first minute every 10 s, later with each answer (see openTurn). */
  private noteEchoStats(data: unknown): void {
    const s = data as {
      delayMs: number;
      corr: number;
      reductionDb: number;
      trained: boolean;
      nearEnd: boolean;
      busyMs: number;
    };
    if (!s || typeof s.delayMs !== 'number') {
      return;
    }
    this.echoDelayMs = s.trained ? s.delayMs : 0;
    if (this.echoStatLines < 6 || this.echoLogNext) {
      this.echoStatLines++;
      this.echoLogNext = false;
      this.debugLog(
        `echo-canceller: delay=${s.delayMs}ms (corr ${s.corr}) echo -${s.reductionDb}dB while she spoke, ` +
          `${s.trained ? 'trained' : 'learning'}, worklet ${s.busyMs} ms per ${ECHO_STATS_MS / 1000} s`,
      );
    }
  }

  /** Mute or teardown: the microphone itself stops; the canceller's own output stream stays usable. */
  private stopRawMic(processed?: MediaStream): void {
    this.rawMic?.getTracks().forEach((track) => track.stop());
    this.rawMic = null;
    if (processed && processed !== this.echoDest?.stream) {
      processed.getTracks().forEach((track) => track.stop());
    }
  }

  private detachEchoCanceller(): void {
    if (this.echoStatsTimer !== null) {
      clearInterval(this.echoStatsTimer);
      this.echoStatsTimer = null;
    }
    for (const node of [this.echoNode, this.echoDest]) {
      try {
        node?.disconnect();
      } catch {
        // Ignore
      }
    }
    if (this.echoNode) {
      this.echoNode.port.onmessage = null;
      try {
        this.playback.getOutputTap()?.disconnect(this.echoNode);
      } catch {
        // Ignore
      }
    }
    this.echoNode = null;
    this.echoDest = null;
    this.echoDelayMs = 0;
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
    const excess = this.detector.process(learn, roomQuiet, speechProb >= 0.35);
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
    if (this.verify) {
      // The voice is still playing (ducked): count only bands that neither its echo nor the room explain.
      // Before calibration (no coupling learned yet) the check was started by speech that began in a pause, so
      // the speech detector alone decides.
      const calibrated = !!detector && detector.calibrated();
      this.updateVerify(speechProb >= 0.6 && (!calibrated || excess >= VERIFY_MIN_BANDS));
      return;
    }
    if (!detector || !detector.calibrated()) {
      return;
    }
    const audible = this.playback.quietForMs() < this.echoMarginMs();
    // A filler ("mhm", "einen Moment") is never talked over: the caller's speech in it is an ordinary utterance
    // (bargeInOrCheck stops the filler once the speech is accepted).
    if (!audible || this.playback.isPaused() || !this.isTurnRunning() || this.playback.isFillerPlaying() || this.held) {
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

  /**
   * Talk-over suspected: turn the answer down to DUCK_LEVEL (the caller still hears it), remember what was heard
   * at full volume, then let updateVerify decide. Speaker mode: raised by trackTalkOver from the echo detector.
   * Every mode: the caller's speech starts while the answer is playing (see bargeInOrCheck).
   */
  private beginTalkOverCheck(excess: number): void {
    if (this.verify) {
      return;
    }
    this.talkOverStreak = 0;
    const heard = this.heardSnapshot();
    this.playback.duck(DUCK_LEVEL);
    this.detector?.markSuspicion();
    const now = performance.now();
    this.verify = { startedAt: now, voiceMs: 0, lastVoiceAt: now, heard };
    this.debugLog(`talk-over: ducked after ${heard.spokenMs} ms (${excess} bands), checking`);
  }

  /** One ~32 ms step of a talk-over check. `voice`: this frame holds the caller's voice. */
  private updateVerify(voice: boolean): void {
    const v = this.verify;
    if (!v) {
      return;
    }
    const now = performance.now();
    if (!this.playback.isBusy() && !this.answerUnderway()) {
      // The answer ended during the check: nothing left to cut; the caller's speech is an ordinary utterance.
      this.verify = null;
      this.playback.duck(1);
      return;
    }
    if (voice) {
      v.voiceMs += DETECTOR_TICK_MS;
      v.lastVoiceAt = now;
    }
    // Over a filler, before any answer (see mergePending): there is nothing to cut until the caller's new utterance
    // counts. Until then the check runs on and ends like any other when the voice stops.
    if (v.voiceMs >= CUT_VOICE_MS && (!this.mergePending() || this.continuationCounts())) {
      // Real speech (about two words): pause the answer; it is cut once the caller's words are understood
      // (holdForCaller). The server then learns what had been heard before the duck.
      if (this.segmentSuspect) {
        // keep the caller's part of the running speech segment, from the suspicion onwards
        this.segmentSuspect = false;
        this.framesSinceClean = Math.round((now - v.startedAt) / 32) + TALK_OVER_FRAMES;
      }
      this.cleanSpeechFrames = 0;
      this.isUserSpeaking.set(true);
      this.verify = null;
      this.playback.duck(1);
      // merged: the caller went on over a filler before any answer, the turn is sent again as one utterance
      if (!this.mergeCommitted()) {
        this.holdForCaller(v.heard, `${v.voiceMs} ms of voice`);
      }
      return;
    }
    if (now - v.lastVoiceAt < VERIFY_QUIET_MS) {
      return;
    }
    // No more voice: our own echo (no voice at all) or a short "mhm" / "ja" (some voice). The answer goes on.
    this.verify = null;
    const echo = v.voiceMs < ECHO_ONLY_VOICE_MS;
    if (echo) {
      this.detector?.falseAlarm();
    } else if (this.utterance) {
      this.utterance.ignored = true; // a backchannel is not a turn
      // and nothing for the echo guard to accept later: speech after it starts a new utterance (trackTurnTaking)
      this.segmentSuspect = false;
      this.cleanSpeechFrames = 0;
    }
    this.isUserSpeaking.set(false);
    this.playback.duck(1);
    if (now - v.startedAt >= REWIND_AFTER_DUCK_MS && this.playback.isSpeaking()) {
      this.playback.pause();
      this.pauseKaraoke();
      this.playback.resume(RESUME_BACKOFF_MS / 1000); // repeat a little: words under the duck may be missed
      this.resumeKaraoke(RESUME_BACKOFF_MS);
    }
    this.debugLog(
      `talk-over: ${echo ? 'own voice' : `backchannel (${v.voiceMs} ms)`}, back to full volume` +
        (this.detector ? ` (${this.detector.describe()})` : ''),
    );
  }

  /**
   * The caller's speech counts (not echo). If the answer is playing, check first (duck; pause on real speech).
   * If the turn is running but no answer plays (a filler, or the server is still working), pause at once.
   * Either way the answer is cut only once the caller's words are understood (holdForCaller).
   */
  private bargeInOrCheck(): void {
    if (!this.isTurnRunning() || this.verify || this.held) {
      return;
    }
    if (this.answerUnderway()) {
      this.beginTalkOverCheck(0);
    } else {
      this.holdForCaller(this.heardSnapshot(), 'speech while she was silent or said a filler');
    }
  }

  /**
   * The caller seems to talk over the answer: pause it at once (and any filler), but cut it only when speech
   * recognition shows that they said real words, and words that are not her own coming back from the
   * loudspeaker (looksLikeEcho). A cough, a clap, music or her own echo never cut an answer: the server's
   * transcript of the caller's turn is empty, or her own, and the answer goes on (resumeHeld).
   * The verdict comes with the caller's turn (see heldMessage): its transcript, its answer, or its empty end.
   */
  private holdForCaller(heard: HeardSnapshot, why: string): void {
    if (this.held) {
      return;
    }
    this.clearAckTimer();
    this.playback.stopFiller();
    if (!this.playback.isPaused()) {
      this.playback.pause();
      this.pauseKaraoke();
    }
    this.isUserSpeaking.set(true);
    const timer = setTimeout(() => {
      if (this.held?.timer === timer) {
        if (this.held.newTurn === null) {
          this.resumeHeld('no turn from the caller'); // nothing was sent: no words to wait for
        } else {
          this.debugLog('talk-over: no verdict from speech recognition, the caller goes on: answer cut');
          this.confirmHeld('voice');
        }
      }
    }, HOLD_MAX_MS);
    this.held = { heard, newTurn: null, since: performance.now(), timer };
    this.debugLog(
      `talk-over: ${why}, answer paused after ${heard.spokenMs} ms of it` +
        `${this.playback.isFillerPlaying() ? ' (filler)' : ''}, waiting for the words`,
    );
  }

  /** The caller's words are understood (or tapped): cut the paused answer for good and start their turn. */
  private confirmHeld(reason: 'voice' | 'tap'): void {
    const h = this.held;
    if (!h) {
      return;
    }
    this.clearHeld();
    this.debugLog(
      `talk-over: confirmed (${reason === 'tap' ? 'tap' : 'words'}), answer cut after ${h.heard.spokenMs} ms`,
    );
    const ack = this.ackWaiting; // the caller's turn may wait for its "mhm" already (committed before this)
    this.triggerBargeIn(h.heard, reason);
    if (h.newTurn !== null) {
      this.startTurn(h.newTurn);
      if (ack === h.newTurn) {
        this.ackWaiting = ack;
      }
    }
  }

  /** No words of the caller after all (noise, a cough, her own echo): the answer goes on where it paused. */
  private resumeHeld(why: string): void {
    const h = this.held;
    if (!h) {
      return;
    }
    this.clearHeld();
    this.isUserSpeaking.set(false);
    if (this.playback.isPaused()) {
      this.playback.resume(RESUME_BACKOFF_MS / 1000); // repeat a little: the last words were under the caller
      this.resumeKaraoke(RESUME_BACKOFF_MS);
    }
    this.debugLog(`talk-over: ${why}, answer goes on (paused ${Math.round(performance.now() - h.since)} ms)`);
  }

  /** The conversation is gone (reset, lost link): a paused answer and the caller's pending turn go with it. */
  private forgetHold(): void {
    this.clearHeld();
    this.ackWaiting = null;
    this.heardTurns.clear();
  }

  private clearHeld(): void {
    if (this.held) {
      clearTimeout(this.held.timer);
      this.held = null;
    }
  }

  /**
   * A message of the caller's turn while the answer before it is paused (see holdForCaller). Returns true when
   * the message was dealt with here; otherwise it is handled as usual (after the cut, the turn is the active one).
   */
  private heldMessage(msg: ServerMessage): boolean {
    switch (msg.type) {
      case 'transcript': {
        const text = (msg.text || '').trim();
        if (!text) {
          return true;
        }
        if (looksLikeEcho(text, this.recentSpokenTexts())) {
          // Her own words came back: drop the caller's turn (the server forgets its snapshot) and go on.
          this.debugLog(`talk-over: the words were her own (${text.split(/\s+/).length} words), not a turn`);
          this.sendJson({ type: 'resume', turn: msg.turn });
          if (this.utterance?.turn === msg.turn) {
            this.utterance.ignored = true;
          }
          this.resumeHeld('own echo');
          return true;
        }
        this.confirmHeld('voice');
        return false;
      }
      case 'endpoint':
        this.holdMs.set(msg.turn, Number(msg.hold_ms) || DEFAULT_HOLD_MS);
        return true;
      case 'status':
        return true; // "listening" comes before speech recognition: no verdict yet
      case 'done':
        // the caller's turn ended without an answer: speech recognition found no words
        this.resumeHeld('no words');
        return true;
      default:
        // an answer to the caller's turn: they did say something
        this.confirmHeld('voice');
        return false;
    }
  }

  /** Her words of the last RECENT_SPOKEN_MS. */
  private recentSpokenTexts(): string[] {
    const since = performance.now() - RECENT_SPOKEN_MS;
    this.recentSpoken = this.recentSpoken.filter((r) => r.at >= since);
    return this.recentSpoken.map((r) => r.text);
  }

  private noteSpoken(...texts: (string | null | undefined)[]): void {
    const at = performance.now();
    for (const text of texts) {
      if (text && text.trim()) {
        this.recentSpoken.push({ text, at });
      }
    }
  }

  /** See midAnswer: also true in the silence between two sentences, so a cough there does not end the answer. */
  private answerUnderway(): boolean {
    const turn = this.activeTurn;
    return midAnswer(
      this.playback.isSpeaking() && !this.playback.isFillerPlaying(),
      turn !== null && this.sayTurns.has(turn),
      this.playback.isBusy() || !this.serverDoneForTurn,
    );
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
    if (this.held) {
      this.confirmHeld('tap');
    } else {
      this.triggerBargeIn(undefined, 'tap');
    }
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
    // The raw microphone ('speaker') exists only because Android switches to call routing (call volume) when
    // the browser's echo filter is on; our own echo canceller replaces it there. A laptop or PC has no call
    // routing, its far-field microphone needs the browser's echo filter, noise suppression and gain control,
    // and Chrome's filter cancels the page's own sound; an iPhone moves the sound to the earpiece without the
    // filter (WebKit bug 326286). Both start in 'call'. ?audio=speaker or ?audio=call in the address wins (tests).
    const fromUrl = new URLSearchParams(location.search).get('audio');
    if (fromUrl === 'speaker' || fromUrl === 'call') {
      return fromUrl;
    }
    const fallback: AudioMode = /Android/i.test(navigator.userAgent) ? 'speaker' : 'call';
    try {
      const saved = localStorage.getItem(AUDIO_STORAGE_KEY);
      return saved === 'call' || saved === 'speaker' ? saved : fallback;
    } catch {
      return fallback;
    }
  }

  private isTurnRunning(): boolean {
    return (
      this.playback.hasActiveOrQueued() || (this.activeTurn !== null && !this.serverDoneForTurn)
    );
  }

  /**
   * Stops the answer. The server gets the words heard so far and the time of the cut,
   * so the assistant knows that everything after that point was never heard. `reason`: what cut it, the
   * caller's understood words ('voice'), a tap, a typed question ('text'), or the caller going on with the
   * question before any answer ('merge'); the server counts only some of them as a sign that the caller wants
   * shorter answers (demo-one/backend/bridge.py, personal_cut).
   */
  private triggerBargeIn(heard?: HeardSnapshot, reason: 'voice' | 'tap' | 'text' | 'merge' = 'voice'): void {
    const snap = heard ?? this.heardSnapshot(); // before stopAll, which clears the captions' timers
    this.debugLog(`barge-in: turn ${snap.turn} cut after ${snap.spokenMs} ms of speech`);
    this.clearAckTimer();
    if (this.playingSay && this.playingSay.turn === snap.turn) {
      this.sendJson({
        type: 'playback',
        turn: snap.turn,
        seq: this.playingSay.seq,
        kind: 'interrupted',
        heard: snap.text,
      });
    }
    this.playingSay = null;
    this.dropHeldAnswer(); // an answer of this turn that was waiting is not played
    this.playback.stopAll();
    this.activeTurn = null;
    this.serverDoneForTurn = true;
    this.statusText.set(null);
    this.isThinking.set(false);
    this.sendJson({
      type: 'interrupt',
      turn: snap.turn,
      heard: snap.text,
      spoken_ms: snap.spokenMs,
      reason,
    });
  }

  // ------------------------------------------------------------------ turn-taking (protocol v2)
  //
  //   speech ──300 ms silence──▶ snapshot (audio final:false) ──hold──▶ commit
  //                                   │                                  (or audio final:true if the caller
  //                                   └─ caller goes on ─▶ resume          spoke a little after the snapshot)
  //
  // The server transcribes the snapshot and lets the engine start reading; nothing is spoken before the commit.
  // The hold is the server's `endpoint.hold_ms` if it has arrived, else 550 ms (at most 1000 ms).

  /** A new utterance starts (VAD speech start, or speech again inside a VAD segment after a commit). */
  private beginUtterance(): void {
    this.utterance = {
      frames: [...this.preRoll],
      speechFrames: 0,
      silentFrames: 0,
      realStarted: false,
      phase: 'speaking',
      turn: null,
      speechSinceSnap: 0,
      ignored: false,
      capped: false,
      merged: false,
    };
  }

  /**
   * Adds a microphone frame to the utterance, up to the server's 60 s: the first 60 s are kept and later frames
   * dropped, so the server never gets audio it refuses. The turn is not closed here: the caller may still be
   * speaking, and the turn ends as usual at their pause. The caller is asked for a shorter question.
   */
  private addUtteranceFrame(u: Utterance, frame: Float32Array): void {
    if (appendFrame(u.frames, frame) || u.capped) {
      return;
    }
    this.markCapped(u);
  }

  /** The utterance is full (60 s): say so once, in the caller's turn only. */
  private markCapped(u: Utterance): void {
    u.capped = true;
    if (u.phase === 'committed' || u.ignored) {
      return;
    }
    this.debugLog(`vad: utterance reached ${MAX_UTTERANCE_FRAMES} frames (60 s), later audio dropped`);
    if (this.utteranceEligible(u)) {
      this.notice.set({ code: NOTICE_TOO_LONG, text: null });
    }
  }

  /** Called for every microphone frame (after the echo guard). */
  private trackTurnTaking(prob: number): void {
    const u = this.utterance;
    if (!u) {
      this.checkHeldAnswer();
      return;
    }
    const speech = prob >= 0.52;
    const silence = prob < 0.35;
    this.checkHeldAnswer();
    if (u.phase === 'committed' || u.ignored) {
      // Speech again inside the same VAD segment: a new utterance (merged if nothing was answered yet).
      u.speechSinceSnap = speech ? u.speechSinceSnap + 1 : silence ? 0 : u.speechSinceSnap;
      if (u.speechSinceSnap >= RESUME_SPEECH_FRAMES) {
        const n = u.speechSinceSnap;
        this.beginUtterance();
        this.cleanSpeechFrames = 0;
        this.framesSinceClean = null;
        this.segmentSuspect =
          this.audioMode() === 'speaker' && this.playback.quietForMs() < this.echoMarginMs();
        this.utterance!.speechFrames = n;
      }
      return;
    }
    if (speech) {
      u.speechFrames++;
      u.silentFrames = 0;
      if (!u.realStarted && u.speechFrames >= MIN_SPEECH_FRAMES) {
        u.realStarted = true;
        this.realStart();
      }
      if (u.phase === 'held' && ++u.speechSinceSnap >= RESUME_SPEECH_FRAMES) {
        u.phase = 'speaking'; // the caller goes on: drop the early work, a new snapshot follows at the next pause
        this.sendJson({ type: 'resume', turn: u.turn });
      }
    } else if (silence) {
      u.silentFrames++;
      if (
        this.segmentSuspect &&
        this.openContinuation(u) &&
        this.mergePending() &&
        u.silentFrames * (VAD_FRAME_SAMPLES / 16) >= SNAPSHOT_SILENCE_MS
      ) {
        // Possible echo of our "mhm", then a pause: what comes after it starts anew (speech count and audio). The
        // echo must not be the ~280 ms that let a cough take the committed turn back. Speech that runs on through
        // the "mhm" without such a pause keeps its beginning.
        u.speechFrames = 0;
        u.realStarted = false;
        u.frames = [...this.preRoll];
      }
    }
    if (!this.utteranceEligible(u)) {
      return;
    }
    const silentMs = u.silentFrames * (VAD_FRAME_SAMPLES / 16);
    if (u.phase === 'speaking' && silentMs >= SNAPSHOT_SILENCE_MS) {
      this.sendSnapshot(u);
    } else if (u.phase === 'held' && silentMs >= this.commitHoldMs(u.turn)) {
      this.commitUtterance(u);
    }
  }

  /** The utterance is the caller's (not echo, not intro, not muted, not a talk-over check in progress). */
  private utteranceEligible(u: Utterance): boolean {
    return (
      u.realStarted &&
      !u.ignored &&
      !this.segmentSuspect &&
      !this.utteranceStartedDuringIntro &&
      !this.isIntroActive() &&
      !this.muted() &&
      this.verify === null
    );
  }

  private commitHoldMs(turn: number | null): number {
    const hint = turn !== null ? this.holdMs.get(turn) : undefined;
    return Math.min(MAX_HOLD_MS, Math.max(MIN_HOLD_MS, hint ?? DEFAULT_HOLD_MS));
  }

  /** The utterance's frames; with the echo guard, only the part after the caller took over. */
  private acceptedFrames(u: Utterance): Float32Array[] {
    if (this.framesSinceClean === null) {
      return u.frames;
    }
    return u.frames.slice(-Math.min(u.frames.length, this.framesSinceClean + ECHO_PRE_ROLL_FRAMES));
  }

  /** The caller's audio of the utterance; with the echo guard, only the part after the caller took over. */
  private utteranceAudio(u: Utterance): Float32Array {
    const frames = this.acceptedFrames(u);
    const out = new Float32Array(frames.reduce((n, f) => n + f.length, 0));
    let i = 0;
    for (const f of frames) {
      out.set(f, i);
      i += f.length;
    }
    return out;
  }

  private sendSnapshot(u: Utterance): void {
    const audio = this.utteranceAudio(u);
    if (audio.length < MIN_UTTERANCE_SAMPLES) {
      return;
    }
    if (u.turn === null) {
      u.turn = this.openTurn();
    }
    if (u.capped) {
      this.notice.set({ code: NOTICE_TOO_LONG, text: null }); // a new turn clears the notices
    }
    u.phase = 'held';
    u.speechSinceSnap = 0;
    this.sendJson({
      type: 'audio',
      turn: u.turn,
      mime: 'audio/wav',
      data: arrayBufferToBase64(encodeWav16kMono(audio, 16000)),
      final: false,
    });
  }

  private commitUtterance(u: Utterance): void {
    const turn = u.turn!;
    // The caller said a little more after the snapshot (too short for `resume`): send the whole utterance instead.
    const spokeAfterSnapshot = u.speechSinceSnap > 0;
    u.phase = 'committed';
    u.speechSinceSnap = 0;
    this.isUserSpeaking.set(false);
    this.isThinking.set(true); // the orb thinks the moment the turn is confirmed
    // what was sent, not the echo of the answer before it that the echo guard cut off: a merge sends this again
    this.committedUtterance = { turn, frames: [...this.acceptedFrames(u)] };
    this.debugLog(
      `vad: ${Math.round(this.utteranceAudio(u).length / 16)} ms turn ${turn} committed after ${this.commitHoldMs(turn)} ms`,
    );
    if (spokeAfterSnapshot) {
      const data = arrayBufferToBase64(encodeWav16kMono(this.utteranceAudio(u), 16000));
      this.sendJson({ type: 'audio', turn, mime: 'audio/wav', data, final: true });
    } else {
      this.sendJson({ type: 'commit', turn });
    }
    this.scheduleAck(turn);
  }

  /** The answer is paused for a caller whose utterance ends before anything was sent: it goes on. */
  private releaseUnsentHold(why: string): void {
    if (this.held && this.held.newTurn === null) {
      this.resumeHeld(why);
    }
  }

  /** The VAD ended the segment (silence for VAD_REDEMPTION_MS). */
  private endUtterance(): void {
    this.endUtteranceInner();
    this.releaseUnsentHold('no utterance sent');
  }

  private endUtteranceInner(): void {
    const u = this.utterance;
    this.utterance = null;
    this.isUserSpeaking.set(false);
    const startedDuringIntro = this.utteranceStartedDuringIntro;
    const suspect = this.segmentSuspect;
    this.utteranceStartedDuringIntro = false;
    this.segmentSuspect = false;
    this.cleanSpeechFrames = 0;
    if (!u || u.ignored || u.phase === 'committed') {
      this.framesSinceClean = null;
      return;
    }
    const ms = Math.round((u.frames.length * VAD_FRAME_SAMPLES) / 16);
    if (this.muted() || this.isIntroActive() || startedDuringIntro) {
      this.framesSinceClean = null;
      if (u.phase === 'held') {
        // said before the mute, and the server has its snapshot: close the turn, the server answers or ends it
        this.commitUtterance(u);
        return;
      }
      this.debugLog(
        `vad: ${ms} ms segment ignored (${this.muted() ? 'muted' : this.isIntroActive() ? 'intro still playing' : 'began during the intro'})`,
      );
      return;
    }
    if (suspect) {
      this.framesSinceClean = null;
      this.debugLog(`echo-guard: dropped own-voice segment (${ms} ms)`); // only the assistant's own voice
      return;
    }
    if (u.phase === 'held') {
      this.framesSinceClean = null;
      this.commitUtterance(u); // silence went on long enough anyway
      return;
    }
    // Never snapshotted (e.g. decided by the echo guard only now): send it whole, as before protocol v2.
    const audio = this.utteranceAudio(u);
    this.framesSinceClean = null;
    if (!u.realStarted || audio.length < MIN_UTTERANCE_SAMPLES) {
      this.debugLog(`vad: ${ms} ms segment too short, ignored`);
      return;
    }
    this.debugLog(`vad: ${Math.round(audio.length / 16)} ms segment sent`);
    this.sendAudioUtterance(audio);
    if (u.capped) {
      this.notice.set({ code: NOTICE_TOO_LONG, text: null });
    }
  }

  /** A new turn number for the caller's utterance; an answer still running is cut first. */
  private openTurn(): number {
    if (this.held) {
      // The answer before is paused, not cut: the caller's turn becomes the active one only once their words
      // are understood (heldMessage).
      const turn = ++this.turnCounter;
      this.held.newTurn = turn;
      return turn;
    }
    if (this.isTurnRunning()) {
      this.triggerBargeIn();
    }
    const turn = ++this.turnCounter;
    this.startTurn(turn);
    return turn;
  }

  /** `turn` is now the caller's active turn: what was on the screen for the answer before goes. */
  private startTurn(turn: number): void {
    this.playback.resetSpoken();
    if (this.detector && this.audioMode() === 'speaker') {
      this.debugLog(
        `talk-over: last answer peak ${this.peakExcess} bands (${this.detector.describe()})`,
      );
      this.peakExcess = 0;
    }
    if (this.echoNode) {
      this.echoLogNext = true;
      this.echoNode.port.postMessage('stats');
    }
    this.activeTurn = turn;
    this.serverDoneForTurn = false;
    this.typedCaptionTurn = null;
    // The words of the answer before go now: a short "mhm" said first must not bring them back.
    this.clearCaptions();
    this.cards.set([]);
    this.cardsTurn = null;
    this.statusText.set(null);
    this.notice.set(null);
  }

  // ------------------------------------------------------------------ fillers
  /**
   * At commit: if no `say` arrives within ACK_WAIT_MS, one short dialect acknowledgement ("mhm", "jo"), but only
   * once the server has understood words of the turn (its `transcript`; usually there already, from the
   * snapshot). A turn of noise ends without an "mhm", so the caller is never acknowledged and then left waiting.
   */
  private scheduleAck(turn: number, waitMs = ACK_WAIT_MS, tries = 0): void {
    this.clearAckTimer();
    if (!this.heardTurns.has(turn)) {
      this.ackWaiting = turn;
      return;
    }
    this.ackTimer = setTimeout(() => {
      this.ackTimer = null;
      // Speech again in the committed utterance, not yet the ~100 ms that make it a new one: no "mhm" yet. A
      // "mhm" now would make that speech possible echo on a phone. Silence brings the count back to 0.
      const u = this.utterance;
      if (u && u.phase === 'committed' && u.turn === turn && u.speechSinceSnap > 0 && tries < ACK_RETRIES) {
        this.scheduleAck(turn, ACK_RETRY_MS, tries + 1);
        return;
      }
      this.playFiller('ack', turn);
    }, waitMs);
  }

  // ------------------------------------------------------------------ the answer waits for the caller
  /**
   * The caller is going on after the commit of `turn` and no answer sentence has arrived: a new utterance is
   * open (inside the same speech segment or a new one) and its last speech is less than HELD_ANSWER_QUIET_MS ago,
   * or the first one or two frames of speech are there (not yet the ~100 ms of a new utterance).
   */
  private callerGoesOn(turn: number): boolean {
    const u = this.utterance;
    if (
      !u ||
      this.committedUtterance?.turn !== turn ||
      !this.mergePending() ||
      this.muted() ||
      this.isIntroActive()
    ) {
      return false;
    }
    if (u.phase === 'committed') {
      return u.turn === turn && u.speechSinceSnap > 0; // silence brings the count back to 0
    }
    return this.openContinuation(u) && u.silentFrames * (VAD_FRAME_SAMPLES / 16) < HELD_ANSWER_QUIET_MS;
  }

  /**
   * The first `say` (or picture, `ui`) of a committed turn arrived while the caller goes on. Playing it now would split the question:
   * the committed half would be answered and the rest would count as talking over the answer. So the turn's
   * messages wait, in order, until the caller's speech is decided: merged (the turn is taken back, they are
   * dropped), or not the caller's or over (they play), at the latest after HELD_ANSWER_MAX_MS.
   */
  private holdAnswer(turn: number, raw: string): void {
    this.debugLog(`turn: caller goes on after the commit of turn ${turn}, the answer waits`);
    this.heldAnswer = { turn, raws: [raw], timer: setTimeout(() => this.releaseHeldAnswer(), HELD_ANSWER_MAX_MS) };
  }

  /** Called for every microphone frame: the held answer goes on as soon as the caller is not going on. */
  private checkHeldAnswer(): void {
    if (this.heldAnswer && !this.callerGoesOn(this.heldAnswer.turn)) {
      this.releaseHeldAnswer();
    }
  }

  /** Handle the held messages now, in order. Those of a turn that was taken back meanwhile are dropped there. */
  private releaseHeldAnswer(): void {
    const held = this.heldAnswer;
    if (!held) {
      return;
    }
    clearTimeout(held.timer);
    this.heldAnswer = null;
    for (const raw of held.raws) {
      this.handleServerRawMessage(raw, true);
    }
  }

  private dropHeldAnswer(): void {
    if (this.heldAnswer) {
      clearTimeout(this.heldAnswer.timer);
      this.heldAnswer = null;
    }
  }

  private clearAckTimer(): void {
    this.ackWaiting = null;
    if (this.ackTimer !== null) {
      clearTimeout(this.ackTimer);
      this.ackTimer = null;
    }
  }

  /** Play one clip of `kind` if the turn is current, nothing is playing and no `say` of the turn has arrived. */
  private playFiller(kind: string, turn: number): void {
    // never the same clip within FILLER_NO_REPEAT fillers; if all were used, the one used longest ago
    const clip = pickFiller(this.fillers[kind] ?? [], this.recentFillerIds);
    if (!clip || turn !== this.activeTurn || this.sayTurns.has(turn) || this.playback.isBusy() || this.isUserSpeaking()) {
      return;
    }
    // The server has ended the turn (e.g. nothing was understood), or the caller is going on after the commit,
    // also as possible echo in the moment after the "mhm": no filler into that.
    if (this.serverDoneForTurn || this.callerGoesOn(turn)) {
      return;
    }
    // The caller is already speaking again after the commit (not yet ~280 ms, so isUserSpeaking is still off):
    // no "mhm" into their sentence. The turn is merged with what they say now (see mergeCommitted).
    const u = this.utterance;
    if (u && u.phase !== 'committed' && !u.ignored && u.turn !== turn && !this.segmentSuspect) {
      return;
    }
    // One acknowledgement per turn, whether the element or the server asked for it.
    if (kind === 'ack' && this.fillerTurn === turn) {
      return;
    }
    this.recentFillerIds = [...this.recentFillerIds.filter((id) => id !== clip.id), clip.id].slice(-FILLER_NO_REPEAT);
    this.fillerTurn = turn;
    this.noteSpoken(clip.text);
    this.debugLog(`filler: ${kind} ${clip.id} for turn ${turn}`);
    this.playback.enqueue({
      text: clip.text,
      audioBase64: null,
      audioBuffer: clip.buffer,
      filler: true,
      onStart: () => undefined,
    });
  }

  /** The server's filler pack: decoded once, kept until the next pack (dialect change). */
  private async loadFillers(
    clips: Record<string, { id: string; text: string; audio: string }[]>,
  ): Promise<void> {
    const seq = ++this.fillerPackSeq;
    const decoded: Record<string, FillerClipBuffer[]> = {};
    for (const [kind, list] of Object.entries(clips ?? {})) {
      for (const c of list ?? []) {
        const buffer = c.audio ? await this.playback.decodeClip(c.audio) : null;
        if (buffer) {
          (decoded[kind] ??= []).push({ id: c.id, text: c.text, buffer });
        }
      }
    }
    if (seq !== this.fillerPackSeq) {
      return; // a newer pack (another dialect) arrived while this one was decoding
    }
    this.fillers = decoded;
    this.debugLog(
      `fillers: ${
        Object.entries(decoded)
          .map(([k, v]) => `${k}=${v.length}`)
          .join(' ') || 'none'
      }`,
    );
  }

  /** One whole utterance as a final `audio` (no snapshot was taken). */
  private sendAudioUtterance(samples: Float32Array): void {
    const data = arrayBufferToBase64(encodeWav16kMono(samples, 16000));
    const turn = this.openTurn();
    this.isThinking.set(true);
    this.sendJson({ type: 'audio', turn, mime: 'audio/wav', data, final: true });
    this.scheduleAck(turn);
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

    const url = serviceAddress(this.serviceUrl, location).socket;

    try {
      const socket = new WebSocket(url);
      this.ws = socket;

      socket.onopen = () => {
        if (this.ws !== socket) {
          return;
        }
        this.connected.set(true);
        this.sendConfig();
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

      socket.onclose = (event) => {
        if (this.ws !== socket) {
          return;
        }
        this.ws = null;
        this.connected.set(false);
        if (event?.code === CLOSE_BUSY && !this.notice()) {
          this.notice.set({ code: 'busy', text: null });
        }
        this.abandonTurn();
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
    // 1 s, 2 s, 4 s ... 15 s, spread by 30 %; back to 1 s once the service answers (`ready`).
    const delay = reconnectDelayMs(this.reconnectAttempt++);
    this.reconnectTimer = setTimeout(() => {
      this.reconnectTimer = null;
      this.connectWebSocket();
    }, delay);
  }

  /**
   * The link broke: whatever turn was running is gone with it (the new connection is a new conversation
   * on the server). Nothing of it may play or wait any longer; the caller is told if a turn was running.
   */
  private abandonTurn(): void {
    const inFlight =
      (this.activeTurn !== null && (!this.serverDoneForTurn || this.playback.hasActiveOrQueued())) ||
      this.committedUtterance !== null ||
      this.utterance?.turn != null;
    this.clearAckTimer();
    this.dropHeldAnswer();
    if (!this.isIntroActive()) {
      this.playback.stopAll(); // the greeting, already here, may finish
    }
    this.forgetHold();
    this.activeTurn = null;
    this.serverDoneForTurn = true;
    this.committedUtterance = null;
    if (this.utterance && this.utterance.turn !== null) {
      this.utterance = null; // its snapshot went to the old connection
      this.isUserSpeaking.set(false);
    }
    this.holdMs.clear();
    this.sayTurns.clear();
    this.cancelledTurns.clear();
    this.fillerTurn = null;
    this.playingSay = null;
    this.verify = null;
    this.cardsTurn = null;
    this.typedCaptionTurn = null;
    this.statusText.set(null);
    this.isThinking.set(false);
    if (inFlight && !this.notice()) {
      this.notice.set({ code: 'restarted', text: null });
    }
  }

  private reportMicError(err: unknown): void {
    const name = err instanceof Error ? err.name : '';
    const detail = err instanceof Error ? err.message : String(err);
    if (/dynamically imported module|module script failed/i.test(detail)) {
      // The page is older than the server's build (a file it wants no longer exists): load the new build once.
      try {
        if (!sessionStorage.getItem('mycss_voice_reloaded')) {
          sessionStorage.setItem('mycss_voice_reloaded', '1');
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

  private handleServerRawMessage(raw: string, released = false): void {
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
      if (this.reconnectAttempt > 0) {
        this.attemptBeforeReady = this.reconnectAttempt;
      }
      this.reconnectAttempt = 0; // the service answers: the next break starts again at 1 s
      if (this.notice()?.code === 'busy' || this.notice()?.code === 'engine_unavailable') {
        this.notice.set(null);
      }
      this.readyInfo.set(msg);
      // nothing chosen here: show what the server runs
      if (
        !this.chosen('engine', ENGINE_STORAGE_KEY) &&
        (msg.engine === 'harness' || msg.engine === 'legacy')
      ) {
        this.engine.set(msg.engine);
      }
      const serverDialect = msg.dialect;
      if (
        !this.chosen('dialect', DIALECT_STORAGE_KEY) &&
        serverDialect &&
        DIALECTS.includes(serverDialect)
      ) {
        this.dialect.set(serverDialect);
      }
      return;
    }

    // The voice switched to the dialect heard most (DIALECT_ID=1). Not saved in the browser; a later `config` (where
    // the dialect is chosen in the address or saved) carries it, so it does not switch the voice back.
    if (msg.type === 'dialect_heard') {
      if (DIALECTS.includes(msg.dialect)) {
        this.dialect.set(msg.dialect);
      }
      return;
    }

    if (msg.type === 'fillers') {
      void this.loadFillers(msg.clips);
      return;
    }

    if (msg.type === 'intro') {
      // The captions follow the voice: every sentence it says, where the service sends them.
      const said = typeof msg.spoken === 'string' && msg.spoken.trim() ? msg.spoken : msg.text;
      this.handleIntroMessage(said, msg.audio ?? null);
      return;
    }

    // The caller's turn while the answer before it is paused: its first messages decide whether it cuts.
    if (this.held && this.held.newTurn !== null && 'turn' in msg && msg.turn === this.held.newTurn) {
      if (msg.type === 'error') {
        this.resumeHeld(`no words (${typeof msg.code === 'string' ? msg.code : 'error'})`);
        return;
      }
      if (this.heldMessage(msg)) {
        return;
      }
    }

    if (msg.type === 'error') {
      const turn = typeof msg.turn === 'number' ? msg.turn : null;
      if (turn !== null && turn !== this.activeTurn) {
        return;
      }
      if (!released && this.heldAnswer) {
        if (turn === this.heldAnswer.turn) {
          this.heldAnswer.raws.push(raw); // after the sentences that wait: they must not wipe its notice
          return;
        }
        this.dropHeldAnswer(); // trouble with the service itself: nothing of the turn plays after that
      }
      const code = typeof msg.code === 'string' ? msg.code : '';
      if (NOTICE_CODES.has(code)) {
        // Known trouble: a short line for the caller (asked to repeat, or to try again later).
        const text = typeof msg.message === 'string' && msg.message.trim() ? msg.message.trim() : null;
        this.notice.set({ code, text: code === 'stt_failed' ? text : null });
        if (code !== 'stt_failed' && turn === null) {
          this.reconnectAttempt = Math.max(this.reconnectAttempt, this.attemptBeforeReady); // keep backing off
        }
      } else {
        this.lastError.set(msg.message || 'Unbekannter Fehler');
        this.turnError = turn !== null;
      }
      if (turn !== null || NOTICE_CODES.has(code)) {
        this.clearAckTimer();
        this.committedUtterance = null;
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
    // The caller goes on after the commit: the answer waits until that speech is decided (see holdAnswer).
    if (!released && this.heldAnswer?.turn === msg.turn) {
      this.heldAnswer.raws.push(raw);
      return;
    }
    if (!released && (msg.type === 'say' || msg.type === 'ui') && this.callerGoesOn(msg.turn)) {
      this.holdAnswer(msg.turn, raw);
      return;
    }
    // The error of an earlier turn is over once a later one is understood or answered.
    if (msg.type === 'transcript' || msg.type === 'say') {
      if (this.turnError) {
        this.turnError = false;
        this.lastError.set(null);
      }
      if (this.notice()) {
        this.notice.set(null);
      }
    }

    switch (msg.type) {
      case 'transcript': {
        const text = (msg.text || '').trim();
        if (!text) {
          break;
        }
        this.heardTurns.add(msg.turn);
        if (this.ackWaiting === msg.turn) {
          // the caller's words are there: now the "mhm", with the same short wait and check that the caller is not
          // going on (see scheduleAck)
          this.ackWaiting = null;
          this.scheduleAck(msg.turn);
        }
        // What the customer said is not shown: the captions are the assistant's words only.
        // The words of the answer before go, unless this turn's answer is being said already.
        if (this.typedCaptionTurn === msg.turn) {
          this.typedCaptionTurn = null; // cleared when the text was sent
        } else if (this.assistantCaptionTurn !== msg.turn) {
          this.clearCaptions();
        }
        break;
      }

      case 'status': {
        const statusLine = (msg.text || '').trim();
        this.statusText.set(statusLine || null);
        break;
      }

      case 'endpoint': {
        this.holdMs.set(msg.turn, Number(msg.hold_ms) || DEFAULT_HOLD_MS);
        break;
      }

      case 'filler': {
        this.playFiller(msg.kind, msg.turn); // only if nothing plays and no `say` of the turn has arrived
        break;
      }

      case 'cancel': {
        // The server withdrew the turn's audio (harness Cancel).
        //   reason "late_guard": a late safety flag. Stop now, drop queued sentences with seq >= from_seq; the
        //                        handover sentences that follow still play.
        //   no reason:           drop everything of the turn, also what arrives later.
        this.clearAckTimer();
        if (this.committedUtterance?.turn === msg.turn) {
          this.committedUtterance = null; // withdrawn: the caller going on is a new turn
        }
        this.playingSay = null;
        if (msg.reason === 'late_guard') {
          this.playback.cancelFrom(msg.turn, msg.from_seq ?? 0);
          // the withdrawn answer leaves the screen; the handover sentences that follow start a fresh caption
          this.clearCaptions();
          this.captionTextDe.set(null);
        } else {
          this.cancelledTurns.add(msg.turn);
          this.playback.stopAll();
        }
        break;
      }

      case 'say': {
        const turnAtEnqueue = msg.turn;
        // `text` is what is spoken (dialect with the harness engine); `text_de` the Standard German behind it.
        const text = (msg.text || '').trim();
        const textDe = (msg.text_de || '').trim() || null;
        const layer = msg.layer;
        const seq = msg.seq ?? 0;
        // caption-only sentence (no dialect text and no audio, e.g. the translator failed twice): show text_de
        if ((!text && !msg.audio && !textDe) || this.cancelledTurns.has(turnAtEnqueue)) {
          break;
        }
        this.sayTurns.add(turnAtEnqueue);
        this.clearAckTimer();
        if (this.committedUtterance?.turn === turnAtEnqueue) {
          this.committedUtterance = null; // the answer has begun: the caller going on is a new turn
        }
        this.playback.enqueue({
          text,
          layer,
          audioBase64: msg.audio ?? null, // WAV (dialect voice) or MP3; queued behind a playing filler
          // no audio: keep the caption up for a reading time of the text shown
          noAudioDurationMs: msg.audio
            ? undefined
            : Math.max(1500, (text || textDe || '').length * 60),
          tag: { turn: turnAtEnqueue, seq },
          onStart: (durationSec, sound) => {
            if (this.activeTurn !== turnAtEnqueue) {
              return;
            }
            this.playingSay = { turn: turnAtEnqueue, seq };
            this.noteSpoken(text, textDe);
            this.sendJson({ type: 'playback', turn: turnAtEnqueue, seq, kind: 'started' });
            this.captionTextDe.set(textDe);
            // Without a dialect text (its translation failed) the Standard German is shown.
            const shown = text || textDe;
            if (shown) {
              this.startAssistantChunkKaraoke(turnAtEnqueue, shown, layer, durationSec, sound);
            }
          },
          onEnd: () => {
            const playing = this.playingSay;
            if (
              this.activeTurn === turnAtEnqueue &&
              playing?.turn === turnAtEnqueue &&
              playing.seq === seq
            ) {
              this.playingSay = null; // (null after a cancel: a cut sentence is not reported as finished)
              this.sendJson({ type: 'playback', turn: turnAtEnqueue, seq, kind: 'finished' });
            }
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
        // A turn that ends without a sentence (nothing was understood): no "mhm" for it (also not one that waited
        // for words), and what the caller says next is a question of its own, not the rest of this one.
        this.clearAckTimer();
        if (this.fillerTurn === msg.turn && !this.sayTurns.has(msg.turn)) {
          // A filler was said, then nothing was understood: say so instead of leaving the caller waiting.
          this.debugLog(`turn ${msg.turn}: ended without an answer after a filler, asking to repeat`);
          this.notice.set({ code: 'stt_failed', text: null });
        }
        if (this.committedUtterance?.turn === msg.turn) {
          this.committedUtterance = null;
        }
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
    this.introWordTimes.set([]);
    this.introAudioMs.set(null); // set again when its sound starts, which anchors the captions
    this.introText.set(text);
    this.isIntroActive.set(true);
    if (this.isUserSpeaking()) {
      this.utteranceStartedDuringIntro = true;
      this.isUserSpeaking.set(false);
    }

    const play = () => {
      this.introTimer = null;
      this.playback.enqueue({
        text,
        audioBase64,
        noAudioDurationMs: INTRO_NO_AUDIO_DURATION_MS,
        onStart: (durationSec, sound) => {
          // Caption strip stays empty during the intro; the UI times the intro text with this
          const ms = durationSec ? durationSec * 1000 : INTRO_NO_AUDIO_DURATION_MS;
          this.introWordTimes.set(
            this.timesOf(text.split(/\s+/).filter(Boolean), ms / 1000, sound),
          );
          this.introAudioMs.set(ms);
          this.noteSpoken(text);
        },
        onEnd: () => {
          this.finishIntro();
        },
      });
    };
    // Announced first, said a moment later: the screen has that moment to make room for the words.
    const announce = () => {
      this.introPhase.set('centered');
      if (this.introLeadMs > 0) {
        this.introTimer = setTimeout(play, this.introLeadMs);
      } else {
        play();
      }
    };
    const wait = this.introNotBefore - performance.now();
    if (wait > 0) {
      this.introTimer = setTimeout(announce, wait);
    } else {
      announce();
    }
  }

  private clearIntroTimer(): void {
    if (this.introTimer !== null) {
      clearTimeout(this.introTimer);
      this.introTimer = null;
    }
  }

  private finishIntro(): void {
    this.clearIntroTimer(); // a greeting that was cut off before its sound started is not said later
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

  private clearCaptions(): void {
    this.clearWordTimers(false);
    this.assistantCaptionTurn = null;
    this.captionState.set({
      resetKey: ++this.captionResetSeq,
      role: 'empty',
      words: [],
      activeWordId: null,
    });
  }

  private startAssistantChunkKaraoke(
    turn: number,
    text: string,
    layer: string | undefined,
    durationSec: number | null,
    sound?: AudioBuffer | null,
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

    // Each word appears when it is said: by where the voice is in the clip, not by the clip's length.
    const times = this.timesOf(rawWords, totalMs / 1000, sound);
    this.chunkStartedAt = performance.now();
    this.karaokePausedElapsed = null;
    wordObjs.forEach((word, i) => {
      if (i === 0 && times[0] <= 80) {
        this.revealAssistantWord(word); // said at once
        return;
      }
      const pending = { word, turn, atMs: times[i] };
      this.pendingChunkWords.push(pending);
      this.scheduleWord(pending, pending.atMs);
    });
  }

  /** When each word of a clip is said (see word-times.ts). Without the sound: shared over its length. */
  private timesOf(words: string[], seconds: number, sound?: AudioBuffer | null): number[] {
    let speech = null;
    try {
      speech = sound ? findSpeech(sound.getChannelData(0), sound.sampleRate) : null;
    } catch {
      speech = null; // a clip that cannot be read is timed by its length
    }
    return wordTimes(words, seconds, speech);
  }

  private scheduleWord(
    pending: { word: CaptionWord; turn: number; atMs: number },
    delayMs: number,
  ): void {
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
        (p) => p.turn === this.activeTurn && p.turn === this.assistantCaptionTurn,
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

  /** ?engine=harness in the address wins over the saved choice (handy for a demo link). */
  private loadEngine(): EngineName {
    const fromUrl = new URLSearchParams(location.search).get('engine');
    let saved: string | null = null;
    try {
      saved = localStorage.getItem(ENGINE_STORAGE_KEY);
    } catch {
      // Ignore storage errors
    }
    const v = fromUrl ?? saved;
    return v === 'harness' || v === 'legacy' ? v : 'legacy';
  }

  /** ?dialect=zh in the address wins over the saved choice. */
  private loadDialect(): Dialect {
    const fromUrl = new URLSearchParams(location.search).get('dialect');
    let saved: string | null = null;
    try {
      saved = localStorage.getItem(DIALECT_STORAGE_KEY);
    } catch {
      // Ignore storage errors
    }
    const v = (fromUrl ?? saved ?? '') as Dialect;
    return DIALECTS.includes(v) ? v : 'be';
  }

  private loadSavedMode(): AssistantMode {
    const fromUrl = new URLSearchParams(location.search).get('mode');
    if (fromUrl === 'claude' || fromUrl === 'apertus') {
      return fromUrl;
    }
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
