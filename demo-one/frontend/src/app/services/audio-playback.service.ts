import { Injectable, signal } from '@angular/core';
import { base64ToArrayBuffer } from '../utils/audio-wav';

export interface QueuedSayItem {
  text: string;
  layer?: string;
  audioBase64: string | null;
  noAudioDurationMs?: number;
  onStart: (durationSec: number | null) => void;
  onEnd?: () => void;
}

interface InternalQueueEntry {
  generation: number;
  text: string;
  noAudioDurationMs?: number;
  onStart: (durationSec: number | null) => void;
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
  private timeDomainBuf: Uint8Array<ArrayBuffer> | null = null;

  private queue: InternalQueueEntry[] = [];
  private processing = false;
  private generation = 0;

  private currentSource: AudioBufferSourceNode | null = null;
  private currentBuffer: AudioBuffer | null = null;
  private currentGen = 0;
  private sourceStartedAt = 0; // AudioContext time at which the current source started
  private sourceOffset = 0; // position in the buffer it started from (s)
  private spokenSec = 0;
  private paused = false;
  private pausedPlayback: { buffer: AudioBuffer; offset: number; gen: number; resolve: () => void } | null = null;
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
    if (this.currentSource && this.audioContext) {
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
      this.spokenSec += played;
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

  hasActiveOrQueued(): boolean {
    return this.processing || this.queue.length > 0 || this.isSpeaking() || this.paused;
  }

  enqueue(item: QueuedSayItem): void {
    const ctx = this.ensureContext();
    const gen = this.generation;

    let decodePromise: Promise<AudioBuffer | null>;
    if (item.audioBase64) {
      decodePromise = this.decodeBase64Audio(ctx, item.audioBase64, gen);
    } else {
      decodePromise = Promise.resolve(null);
    }

    this.queue.push({
      generation: gen,
      text: item.text,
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
      if (this.audioContext) {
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

  private async decodeBase64Audio(
    ctx: AudioContext,
    base64: string,
    gen: number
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

    try {
      while (this.queue.length > 0) {
        const entry = this.queue.shift()!;
        if (entry.generation !== this.generation) {
          continue;
        }

        const audioBuffer = await entry.decodePromise;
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
        }
        if (entry.generation !== this.generation) {
          continue;
        }
        await this.waitWhilePaused();
        if (entry.generation !== this.generation) {
          continue;
        }

        this.isSpeaking.set(true);
        // Trigger caption appearance right as this chunk starts playing
        const durationSec = audioBuffer && audioBuffer.duration > 0 ? audioBuffer.duration : null;
        entry.onStart(durationSec);

        if (audioBuffer && this.analyser) {
          await this.playBuffer(ctx, audioBuffer, entry.generation);
          if (this.chunkGapMs > 0 && entry.generation === this.generation) {
            // Listening window: a short silence in which the user can cut in by voice.
            await this.waitReadingDelay(this.chunkGapMs, entry.generation);
          }
        } else {
          const readingMs = entry.noAudioDurationMs ?? Math.max(400, entry.text.length * 60);
          await this.waitReadingDelay(readingMs, entry.generation);
        }

        if (entry.generation === this.generation) {
          entry.onEnd?.();
        }
      }
    } finally {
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
    resolve: () => void
  ): void {
    if (!this.analyser) {
      resolve();
      return;
    }
    const source = ctx.createBufferSource();
    source.buffer = buffer;
    source.connect(this.analyser);

    this.currentSource = source;
    this.currentBuffer = buffer;
    this.currentGen = gen;
    this.currentFinishResolve = resolve;
    this.sourceStartedAt = ctx.currentTime;
    this.sourceOffset = offset;

    source.onended = () => {
      if (this.currentSource === source) {
        this.spokenSec += Math.max(0, ctx.currentTime - this.sourceStartedAt);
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
