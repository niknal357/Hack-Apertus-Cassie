/**
 * Plays a spoken line through the Web Audio API and tells, while it plays, how loud
 * the voice is right now and how far the line has come. The orb moves to the first,
 * the captions follow the second.
 *
 * Browsers only let a page make sound after the visitor has pressed or typed
 * something. `unlockAudioOnGesture` gets that permission as early as possible; a
 * line that is asked for before then starts by itself with the first press or key.
 */

/** A line that is being said, or waiting to be. */
export interface Voice {
  /** Loudness right now: 0 is silence, 1 is loud speech. 0 before the start and after the end. */
  level(): number;
  /** Seconds since the line began to sound; negative while it waits. Keeps counting after the end. */
  position(): number;
  /** Silences the line at once, or calls it off if it has not begun. */
  stop(): void;
}

/** Events that count as the visitor acting on the page, in every current browser. */
const GESTURES = ['pointerdown', 'pointerup', 'touchend', 'click', 'keydown'] as const;
/** Slice of sound the loudness is measured over: 1024 samples, about 23 ms. */
const WINDOW = 1024;
/**
 * A line that had to wait for the visitor's first press begins this long after it, in
 * seconds: not in the middle of the press, and not at all if the press closed the page.
 */
const AFTER_UNLOCK_SECONDS = 0.3;
/** Turns the measured loudness (root mean square) into 0..1: speech vowels land near 1. */
const GAIN = 4;

/** Seconds the output stays switched on after a press or the last line, in case a line follows. */
const IDLE_SECONDS = 8;

let shared: AudioContext | undefined;
const decoded = new WeakMap<Uint8Array, Promise<AudioBuffer>>();
/** Lines that are waiting or sounding right now. */
let busy = 0;
let idle: ReturnType<typeof setTimeout> | undefined;

/**
 * Tells iOS what kind of sound this is (Safari 16.4 and later; ignored elsewhere).
 * 'playback' is heard even with the phone's ring switch on silent, like any voice assistant.
 */
function session(type: 'playback' | 'auto'): void {
  const holder = globalThis.navigator as { audioSession?: { type: string } } | undefined;
  try {
    if (holder?.audioSession) holder.audioSession.type = type;
  } catch {
    // Not supported after all: the sound then follows the ring switch.
  }
}

/**
 * Switches the output off again once nothing has been said for a while, so an open page
 * does not keep the device's sound hardware awake or hold other apps' music back.
 */
function rest(): void {
  clearTimeout(idle);
  idle = setTimeout(() => {
    if (busy === 0 && shared?.state === 'running') {
      shared.suspend().catch(() => {});
      session('auto');
    }
  }, IDLE_SECONDS * 1000);
}

/** One audio output for the whole page, made on first use. Undefined where there is none. */
function output(): AudioContext | undefined {
  // A closed output never plays again: make a new one.
  if (shared?.state === 'closed') shared = undefined;
  if (!shared) {
    const scope = globalThis as { webkitAudioContext?: typeof AudioContext };
    const Kind = globalThis.AudioContext ?? scope.webkitAudioContext;
    try {
      shared = Kind && new Kind();
    } catch {
      return undefined;
    }
  }
  return shared;
}

/**
 * Call once when the bundle loads. From then on every press or key anywhere on the page
 * switches the audio output on for a few seconds, so a line asked for right after it, as
 * when the assistant is opened, can sound without delay.
 */
export function unlockAudioOnGesture(target: EventTarget = globalThis): void {
  const unlock = () => {
    const audio = output();
    if (!audio) return;
    if (audio.state !== 'running') {
      audio.resume().catch(() => {});
    }
    rest();
  };
  for (const type of GESTURES) {
    target.addEventListener(type, unlock, { capture: true, passive: true });
  }
}

/**
 * Resolves once the output is switched on, which may take until the visitor's next press
 * or key. Also resolves when the line is called off or the output is closed for good.
 */
function running(audio: AudioContext, called: AbortSignal): Promise<void> {
  return new Promise((resolve) => {
    const check = () => {
      if (audio.state === 'running' || audio.state === 'closed' || called.aborted) {
        audio.removeEventListener('statechange', check);
        called.removeEventListener('abort', check);
        resolve();
      }
    };
    audio.addEventListener('statechange', check);
    called.addEventListener('abort', check);
    check();
    if (audio.state !== 'running') {
      audio.resume().catch(() => {});
    }
  });
}

/** The lead a caller asked for, in seconds, as it is at this moment. */
function leadOf(options: SayOptions): number {
  return (typeof options.lead === 'function' ? options.lead() : options.lead) ?? 0;
}

/** What `say` tells its caller, and when. */
export interface SayOptions {
  /** Called once it is certain the line will sound, `lead` seconds before it does. */
  onSoon?: () => void;
  /** Called at the moment the line begins to sound. */
  onStart?: () => void;
  /**
   * Seconds between `onSoon` and the first sound: time for the screen to get ready. A
   * function is asked right before `onSoon`, which may be long after the call: the browser
   * holds a sound back until the first press on the page.
   */
  lead?: number | (() => number);
  /** Called if the line cannot be said after all, because its sound cannot be read. */
  onFail?: () => void;
}

/**
 * A line that is "said" without any sound, at the pace of the clock: for where the
 * browser has no audio output or cannot read the sound. Captions and figures follow it
 * as they would follow the voice.
 */
export function sayWithoutSound(options: SayOptions = {}): Voice {
  let startedAt = Number.NaN;
  const lead = leadOf(options);
  options.onSoon?.();
  const timer = setTimeout(() => {
    startedAt = performance.now();
    options.onStart?.();
  }, lead * 1000);
  return {
    level: () => 0,
    position: () => (Number.isNaN(startedAt) ? -1 : (performance.now() - startedAt) / 1000),
    stop: () => clearTimeout(timer),
  };
}

/**
 * Says the sound file `sound` (its bytes, in any format the browser plays).
 * Returns undefined where the browser has no audio output.
 */
export function say(sound: Uint8Array, options: SayOptions = {}): Voice | undefined {
  const audio = output();
  if (!audio) return undefined;

  const off = new AbortController();
  let source: AudioBufferSourceNode | undefined;
  let meter: AnalyserNode | undefined;
  let startedAt = Number.NaN;
  let over = false;
  /** Where the sound was when it ended by itself, and when that was by the page's clock. */
  let ended: { position: number; at: number } | undefined;
  const samples = new Float32Array(WINDOW);

  let buffer = decoded.get(sound);
  if (!buffer) {
    // Decoding empties the bytes it is given: hand it a copy.
    buffer = audio.decodeAudioData(sound.slice().buffer);
    decoded.set(sound, buffer);
  }

  // From here until the line is over or called off, the output must stay on.
  busy++;
  clearTimeout(idle);
  session('playback');
  const release = () => {
    if (over) return;
    over = true;
    source?.disconnect();
    meter?.disconnect();
    busy--;
    rest();
  };

  const waited = audio.state !== 'running';
  Promise.all([buffer, running(audio, off.signal)])
    .then(async ([sounds]) => {
      const pause = (seconds: number) =>
        new Promise((resolve) => setTimeout(resolve, seconds * 1000));
      if (waited && !off.signal.aborted) await pause(AFTER_UNLOCK_SECONDS);
      // The output may have been switched off again meanwhile, by a call or another app.
      await running(audio, off.signal);
      if (off.signal.aborted) return;
      if (audio.state !== 'running') return release();
      const lead = leadOf(options);
      options.onSoon?.();
      if (lead) {
        await pause(lead);
        // Once more: a call may have come in during the lead.
        await running(audio, off.signal);
      }
      if (off.signal.aborted) return;
      if (audio.state !== 'running') return release();
      meter = audio.createAnalyser();
      meter.fftSize = WINDOW;
      source = audio.createBufferSource();
      source.buffer = sounds;
      source.connect(meter).connect(audio.destination);
      source.onended = () => {
        // The output is switched off a while after the sound: from here the page's clock
        // counts on, so that a line that lasts longer than its sound still comes to its end.
        ended = { position: audio.currentTime - startedAt, at: performance.now() };
        release();
      };
      source.start();
      startedAt = audio.currentTime;
      options.onStart?.();
    })
    .catch(() => {
      // A sound that cannot be decoded is simply not said: stop waiting for the output too.
      decoded.delete(sound);
      const called = off.signal.aborted;
      off.abort();
      release();
      // Not if it was called off, and not if it had already begun to sound.
      if (!called && Number.isNaN(startedAt)) options.onFail?.();
    });

  return {
    level() {
      // A paused output keeps handing out the last sound it played: that is silence, not speech.
      if (!meter || over || audio.state !== 'running') return 0;
      meter.getFloatTimeDomainData(samples);
      let sum = 0;
      for (let i = 0; i < WINDOW; i++) sum += samples[i] * samples[i];
      return Math.min(1, Math.sqrt(sum / WINDOW) * GAIN);
    },
    position() {
      if (Number.isNaN(startedAt)) return -1;
      if (ended) return ended.position + (performance.now() - ended.at) / 1000;
      // What is heard lags what is played by the time the sound takes to reach the speaker.
      return audio.currentTime - startedAt - (audio.outputLatency || 0);
    },
    stop() {
      off.abort();
      try {
        source?.stop();
      } catch {
        // Already over.
      }
      release();
    },
  };
}
