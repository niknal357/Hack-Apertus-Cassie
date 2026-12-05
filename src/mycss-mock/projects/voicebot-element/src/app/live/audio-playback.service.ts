import { Injectable, signal } from '@angular/core';
import { base64ToArrayBuffer } from './audio-wav';

export interface QueuedSayItem {
  text: string;
  layer?: string;
  /** base64 WAV or MP3 (decodeAudioData reads both); null = captions only */
  audioBase64: string | null;
  /** an already decoded clip (fillers are decoded once when the pack arrives) */
  audioBuffer?: AudioBuffer;
  /** a filler: stopFiller() removes it without touching the answer queue */
  filler?: boolean;
  /** turn and seq of a `say`, so a server `cancel` can drop exactly its sentences */
  tag?: { turn: number; seq: number };
  noAudioDurationMs?: number;
  /** `sound`: the decoded clip, so that the captions can be timed by where the voice is in it. */
  onStart: (durationSec: number | null, sound?: AudioBuffer | null) => void;
  onEnd?: () => void;
}

interface InternalQueueEntry {
  generation: number;
  /** enqueue order; a late-guard cancel drops every entry of its turn enqueued before it */
  order: number;
  text: string;
  filler: boolean;
  tag?: { turn: number; seq: number };
  noAudioDurationMs?: number;
  onStart: (durationSec: number | null, sound?: AudioBuffer | null) => void;
  onEnd?: () => void;
  decodePromise: Promise<AudioBuffer | null>;
}

@Injectable({ providedIn: 'root' })
export class AudioPlaybackService {
  readonly isSpeaking = signal(false);

  private audioContext: AudioContext | null = null;
  private analyser: AnalyserNode | null = null;
  private refAnalyser: AnalyserNode | null = null;
  private gainNode: GainNode | null = null;
  /** Talk-over ducking. Sits before the reference tap, so the echo detector sees the level that is really played. */
  private duckNode: GainNode | null = null;
  private ducked = false;
  private fillerPlaying = false;
  private skipCurrent: (() => void) | null = null;
  private currentTag: { turn: number; seq: number } | undefined;
  private timeDomainBuf: Uint8Array<ArrayBuffer> | null = null;

  private queue: InternalQueueEntry[] = [];
  private processing = false;
  /** Counts the drains of the queue; only the newest one may act (see drainQueue). */
  private drainId = 0;
  private generation = 0;
  private enqueueOrder = 0;
  /** turn -> enqueue order at its late-guard cancel: entries of the turn enqueued before it never play */
  private cutBefore = new Map<number, number>();

  private currentSource: AudioBufferSourceNode | null = null;
  private currentBuffer: AudioBuffer | null = null;
  private currentGen = 0;
  private sourceStartedAt = 0; // AudioContext time at which the current source started
  private sourceOffset = 0; // position in the buffer it started from (s)
  private spokenSec = 0;
  private paused = false;
  private pausedPlayback: {
    buffer: AudioBuffer;
    offset: number;
    gen: number;
    resolve: () => void;
  } | null = null;
  private pauseWaiters: (() => void)[] = [];
  private currentFinishResolve: (() => void) | null = null;
  private currentDelayTimer: ReturnType<typeof setTimeout> | null = null;
  private chunkGapMs = 0;
  private lastOutputEndedAt = Number.NEGATIVE_INFINITY;
  private idleCallbacks: (() => void)[] = [];
  private stopCallbacks: (() => void)[] = [];

  ensureContext(): AudioContext {
    if (!this.audioContext) {
      const AudioCtx =
        window.AudioContext ||
        (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      this.audioContext = new AudioCtx();
      this.analyser = this.audioContext.createAnalyser();
      this.analyser.fftSize = 256;
      this.analyser.smoothingTimeConstant = 0.72;
      this.gainNode = this.audioContext.createGain();
      this.gainNode.gain.value = 1.0;
      this.duckNode = this.audioContext.createGain();
      this.duckNode.gain.value = 1.0;
      this.duckNode.connect(this.analyser);

      this.analyser.connect(this.gainNode);
      // Spectrum of what the app is saying: the reference for telling the user's voice from our own echo.
      this.refAnalyser = this.audioContext.createAnalyser();
      this.refAnalyser.fftSize = 2048;
      this.refAnalyser.smoothingTimeConstant = 0;
      this.analyser.connect(this.refAnalyser);
      this.gainNode.connect(this.audioContext.destination);
      this.timeDomainBuf = new Uint8Array(new ArrayBuffer(this.analyser.frequencyBinCount));
    }

    if (this.audioContext.state === 'suspended') {
      void this.audioContext.resume();
    }
    return this.audioContext;
  }

  onQueueIdle(cb: () => void): void {
    this.idleCallbacks.push(cb);
  }

  onStop(cb: () => void): void {
    this.stopCallbacks.push(cb);
  }

  /** Pause inserted after every spoken chunk (ms). Used as a listening window when there is no echo cancellation. */
  setChunkGapMs(ms: number): void {
    this.chunkGapMs = Math.max(0, ms);
  }

  /** Milliseconds since the app last sent sound to the loudspeaker; 0 while a chunk is playing. */
  quietForMs(): number {
    if (this.currentSource) {
      return 0;
    }
    return performance.now() - this.lastOutputEndedAt;
  }

  /** Output latency reported by the device, in seconds (0 if unknown). */
  outputLatencySec(): number {
    const ctx = this.audioContext as (AudioContext & { outputLatency?: number }) | null;
    return (ctx?.outputLatency ?? 0) + (ctx?.baseLatency ?? 0);
  }

  /** Spectrum analyser on the outgoing speech (reference signal for the echo detector). */
  getReferenceAnalyser(): AnalyserNode | null {
    return this.refAnalyser;
  }

  /** Node carrying the outgoing speech; test hook for simulating loudspeaker echo. */
  getOutputTap(): AudioNode | null {
    return this.gainNode;
  }

  /** Milliseconds of speech actually played since resetSpoken(). */
  spokenMs(): number {
    let sec = this.spokenSec;
    if (this.currentSource && this.audioContext && !this.fillerPlaying) {
      sec += Math.max(0, this.audioContext.currentTime - this.sourceStartedAt);
    }
    return Math.round(sec * 1000);
  }

  resetSpoken(): void {
    this.spokenSec = 0;
  }

  isPaused(): boolean {
    return this.paused;
  }

  /**
   * Mute at once but keep the place: used while checking whether the user really started talking.
   * resume() continues from the same spot, stopAll() discards the rest.
   */
  pause(): void {
    if (this.paused) {
      return;
    }
    this.paused = true;
    const src = this.currentSource;
    if (src && this.audioContext && this.currentBuffer && this.currentFinishResolve) {
      const played = Math.max(0, this.audioContext.currentTime - this.sourceStartedAt);
      if (!this.fillerPlaying) {
        this.spokenSec += played; // fillers are not the answer (as in onended and stopAll)
      }
      this.pausedPlayback = {
        buffer: this.currentBuffer,
        offset: Math.min(this.currentBuffer.duration, this.sourceOffset + played),
        gen: this.currentGen,
        resolve: this.currentFinishResolve,
      };
      this.currentSource = null;
      this.lastOutputEndedAt = performance.now();
      src.onended = null;
      try {
        src.stop(0);
      } catch {
        // Already stopped
      }
      try {
        src.disconnect();
      } catch {
        // Ignore
      }
    }
    this.isSpeaking.set(false);
  }

  /** Continue after pause(), repeating the last backoffSec seconds so no syllable is lost. */
  resume(backoffSec = 0): void {
    if (!this.paused) {
      return;
    }
    this.paused = false;
    const p = this.pausedPlayback;
    this.pausedPlayback = null;
    if (p && p.gen === this.generation && this.audioContext) {
      const offset = Math.max(0, p.offset - backoffSec);
      this.spokenSec = Math.max(0, this.spokenSec - (p.offset - offset));
      this.isSpeaking.set(true);
      this.startSource(this.audioContext, p.buffer, offset, p.gen, p.resolve);
    }
    this.releasePauseWaiters();
  }

  private releasePauseWaiters(): void {
    const waiters = this.pauseWaiters;
    this.pauseWaiters = [];
    for (const w of waiters) {
      w();
    }
  }

  private waitWhilePaused(): Promise<void> {
    if (!this.paused) {
      return Promise.resolve();
    }
    return new Promise<void>((resolve) => this.pauseWaiters.push(resolve));
  }

  /**
   * Turn the voice down (talk-over suspected) or back up. A short ramp avoids clicks.
   * level 1 = normal; the caller still hears the answer while they are checked.
   */
  duck(level: number): void {
    const ctx = this.audioContext;
    if (!ctx || !this.duckNode) {
      return;
    }
    this.ducked = level < 1;
    const g = this.duckNode.gain;
    g.cancelScheduledValues(ctx.currentTime);
    g.setValueAtTime(g.value, ctx.currentTime);
    g.linearRampToValueAtTime(level, ctx.currentTime + 0.04);
  }

  isDucked(): boolean {
    return this.ducked;
  }

  /** True while a filler clip ("mhm", "Momänt …") is playing. */
  isFillerPlaying(): boolean {
    return this.fillerPlaying;
  }

  /** Something (answer or filler) is playing or waiting to play. */
  isBusy(): boolean {
    return this.processing || this.queue.length > 0 || this.paused;
  }

  /** Stop a playing filler at once and drop queued fillers; the answer queue goes on (the caller spoke). */
  stopFiller(): void {
    this.queue = this.queue.filter((e) => !e.filler);
    if (this.fillerPlaying && this.skipCurrent) {
      this.skipCurrent();
    }
  }

  /**
   * Server `cancel` with reason "late_guard": stop what plays of `turn` (and any filler) now and drop every
   * sentence of the turn that arrived before the cancel, also one that is still being decoded (it has left the
   * queue already). `fromSeq` is the server's estimate and is not trusted. Sentences of the turn that arrive
   * after the cancel (the handover) still play.
   */
  cancelFrom(turn: number, _fromSeq: number): void {
    this.cutBefore.set(turn, this.enqueueOrder);
    this.queue = this.queue.filter((e) => !e.filler && !(e.tag && e.tag.turn === turn));
    if (!this.fillerPlaying && this.currentTag?.turn !== turn) {
      return;
    }
    this.duck(1);
    if (this.paused) {
      // paused for a talk-over check: the stopped sentence's promise is in pausedPlayback; end it, never resume it
      const p = this.pausedPlayback;
      this.paused = false;
      this.pausedPlayback = null;
      p?.resolve();
    } else if (this.currentDelayTimer !== null) {
      // a caption-only sentence (no audio) is being shown for its reading time
      clearTimeout(this.currentDelayTimer);
      this.currentDelayTimer = null;
      const resolve = this.currentFinishResolve;
      this.currentFinishResolve = null;
      resolve?.();
    } else {
      this.skipCurrent?.(); // the playing source: its onended ends the entry
    }
    this.releasePauseWaiters();
  }

  private isCut(entry: InternalQueueEntry): boolean {
    const cut = entry.tag ? this.cutBefore.get(entry.tag.turn) : undefined;
    return cut !== undefined && entry.order < cut;
  }

  hasActiveOrQueued(): boolean {
    return this.processing || this.queue.length > 0 || this.isSpeaking() || this.paused;
  }

  enqueue(item: QueuedSayItem): void {
    const ctx = this.ensureContext();
    const gen = this.generation;

    let decodePromise: Promise<AudioBuffer | null>;
    if (item.audioBuffer) {
      decodePromise = Promise.resolve(item.audioBuffer);
    } else if (item.audioBase64) {
      decodePromise = this.decodeBase64Audio(ctx, item.audioBase64, gen);
    } else {
      decodePromise = Promise.resolve(null);
    }

    this.queue.push({
      generation: gen,
      order: this.enqueueOrder++,
      text: item.text,
      filler: !!item.filler,
      tag: item.tag,
      noAudioDurationMs: item.noAudioDurationMs,
      onStart: item.onStart,
      onEnd: item.onEnd,
      decodePromise,
    });

    if (!this.processing) {
      void this.drainQueue();
    }
  }

  stopAll(): void {
    this.generation++;
    this.queue = [];
    this.paused = false;
    this.pausedPlayback = null;

    if (this.currentDelayTimer !== null) {
      clearTimeout(this.currentDelayTimer);
      this.currentDelayTimer = null;
    }

    if (this.currentSource) {
      const src = this.currentSource;
      if (this.audioContext && !this.fillerPlaying) {
        this.spokenSec += Math.max(0, this.audioContext.currentTime - this.sourceStartedAt);
      }
      this.currentSource = null;
      this.lastOutputEndedAt = performance.now();
      src.onended = null;
      try {
        src.stop(0);
      } catch {
        // Already stopped
      }
      try {
        src.disconnect();
      } catch {
        // Ignore
      }
    }

    if (this.currentFinishResolve) {
      const resolve = this.currentFinishResolve;
      this.currentFinishResolve = null;
      resolve();
    }

    this.isSpeaking.set(false);
    this.processing = false;
    this.fillerPlaying = false;
    this.skipCurrent = null;
    this.duck(1);
    this.releasePauseWaiters();

    for (const cb of this.stopCallbacks) {
      cb();
    }
  }

  getOutputLevel(): number {
    if (!this.analyser || !this.timeDomainBuf || !this.isSpeaking()) {
      return 0;
    }
    this.analyser.getByteTimeDomainData(this.timeDomainBuf);
    let sumSq = 0;
    const len = this.timeDomainBuf.length;
    for (let i = 0; i < len; i++) {
      const norm = (this.timeDomainBuf[i] - 128) / 128;
      sumSq += norm * norm;
    }
    const rms = Math.sqrt(sumSq / len);
    return Math.min(1, rms * 3.4);
  }

  /** Decode a clip once, outside the queue (filler packs). */
  async decodeClip(base64: string): Promise<AudioBuffer | null> {
    const ctx = this.ensureContext();
    try {
      return await ctx.decodeAudioData(base64ToArrayBuffer(base64));
    } catch (err) {
      console.warn('Failed to decode clip:', err);
      return null;
    }
  }

  private async decodeBase64Audio(
    ctx: AudioContext,
    base64: string,
    gen: number,
  ): Promise<AudioBuffer | null> {
    try {
      const buf = base64ToArrayBuffer(base64);
      if (gen !== this.generation) {
        return null;
      }
      return await ctx.decodeAudioData(buf);
    } catch (err) {
      console.warn('Failed to decode say audio chunk:', err);
      return null;
    }
  }

  private async drainQueue(): Promise<void> {
    if (this.processing) {
      return;
    }
    this.processing = true;
    // stopAll() lets a new drain start while this one may still wait on a decode: the newest
    // drain owns the queue, and an older one leaves at its next step without touching anything.
    const mine = ++this.drainId;
    const stale = () => mine !== this.drainId;

    try {
      while (this.queue.length > 0) {
        const entry = this.queue.shift()!;
        if (entry.generation !== this.generation) {
          continue;
        }

        const audioBuffer = await entry.decodePromise;
        if (stale()) {
          return;
        }
        if (entry.generation !== this.generation) {
          continue;
        }

        const ctx = this.ensureContext();
        if (ctx.state === 'suspended') {
          try {
            await ctx.resume();
          } catch {
            // Best effort
          }
          if (stale()) {
            return;
          }
        }
        if (entry.generation !== this.generation) {
          continue;
        }
        await this.waitWhilePaused();
        if (stale()) {
          return;
        }
        if (entry.generation !== this.generation || this.isCut(entry)) {
          continue; // stopped, or withdrawn by a late-guard cancel while it was decoding
        }

        this.isSpeaking.set(true);
        // Trigger caption appearance right as this chunk starts playing
        const durationSec = audioBuffer && audioBuffer.duration > 0 ? audioBuffer.duration : null;
        entry.onStart(durationSec, audioBuffer);
        this.fillerPlaying = entry.filler;
        this.currentTag = entry.tag;

        if (audioBuffer && this.analyser && entry.filler) {
          await this.playBuffer(ctx, audioBuffer, entry.generation);
          if (stale()) {
            return;
          }
          this.fillerPlaying = false;
          this.skipCurrent = null;
        } else if (audioBuffer && this.analyser) {
          await this.playBuffer(ctx, audioBuffer, entry.generation);
          if (stale()) {
            return;
          }
          if (this.chunkGapMs > 0 && entry.generation === this.generation && !this.isCut(entry)) {
            // Listening window: a short silence in which the user can cut in by voice.
            await this.waitReadingDelay(this.chunkGapMs, entry.generation);
          }
        } else {
          const readingMs = entry.noAudioDurationMs ?? Math.max(400, entry.text.length * 60);
          await this.waitReadingDelay(readingMs, entry.generation);
        }
        if (stale()) {
          return;
        }

        this.currentTag = undefined;
        this.skipCurrent = null; // the entry is over: a later cancel or stopFiller must not reach its source
        if (entry.generation === this.generation) {
          entry.onEnd?.();
        }
      }
    } finally {
      if (stale()) {
        // A newer drain runs: the state is its own.
        // eslint-disable-next-line no-unsafe-finally
        return;
      }
      this.processing = false;
      this.isSpeaking.set(false);
      for (const cb of this.idleCallbacks) {
        cb();
      }
    }
  }

  private playBuffer(ctx: AudioContext, buffer: AudioBuffer, gen: number): Promise<void> {
    return new Promise<void>((resolve) => {
      if (gen !== this.generation || !this.analyser) {
        resolve();
        return;
      }
      this.startSource(ctx, buffer, 0, gen, resolve);
    });
  }

  private startSource(
    ctx: AudioContext,
    buffer: AudioBuffer,
    offset: number,
    gen: number,
    resolve: () => void,
  ): void {
    if (!this.analyser) {
      resolve();
      return;
    }
    const source = ctx.createBufferSource();
    source.buffer = buffer;
    source.connect(this.duckNode ?? this.analyser);
    // stopFiller(): end this clip now and let the queue go on
    this.skipCurrent = () => {
      try {
        source.stop(0);
      } catch {
        // Already stopped
      }
    };

    this.currentSource = source;
    this.currentBuffer = buffer;
    this.currentGen = gen;
    this.currentFinishResolve = resolve;
    this.sourceStartedAt = ctx.currentTime;
    this.sourceOffset = offset;

    source.onended = () => {
      if (this.currentSource === source) {
        if (!this.fillerPlaying) {
          this.spokenSec += Math.max(0, ctx.currentTime - this.sourceStartedAt); // fillers are not the answer
        }
        this.currentSource = null;
        this.lastOutputEndedAt = performance.now();
      }
      try {
        source.disconnect();
      } catch {
        // Ignore
      }
      if (this.currentFinishResolve === resolve) {
        this.currentFinishResolve = null;
      }
      resolve();
    };

    try {
      source.start(0, Math.min(offset, Math.max(0, buffer.duration - 0.01)));
    } catch {
      this.currentSource = null;
      this.currentFinishResolve = null;
      resolve();
    }
  }

  private waitReadingDelay(ms: number, gen: number): Promise<void> {
    return new Promise<void>((resolve) => {
      if (gen !== this.generation) {
        resolve();
        return;
      }
      this.currentFinishResolve = resolve;
      this.currentDelayTimer = setTimeout(() => {
        this.currentDelayTimer = null;
        if (this.currentFinishResolve === resolve) {
          this.currentFinishResolve = null;
        }
        resolve();
      }, ms);
    });
  }
}
