/**
 * Tells the user's voice apart from the assistant's own voice coming back through the loudspeaker.
 *
 * In normal loudspeaker (media) mode the phone does not remove the assistant's voice from the
 * microphone. For every microphone frame this detector compares the microphone spectrum with the
 * loudest the app has played in each frequency band during the last 0.8 s:
 *  - while the assistant speaks alone it learns how loud its own voice arrives at the microphone
 *    (coupling per band; the spoken intro is the first calibration);
 *  - a band in which the microphone is clearly louder than that echo can be, and louder than the
 *    room noise, can only come from someone talking in the room.
 *
 * It deliberately does not try to measure the exact echo delay: on a phone the delay varies and
 * the frames do not arrive evenly, so a prediction that depends on it drifts. Taking the loudest
 * recent output instead is coarser but stays correct whatever the delay is.
 *
 * In front of it the echo canceller (echo-canceller.ts) has already removed most of the echo; this detector
 * judges what is left. Two rules keep it from taking her voice for the caller's from the first sentence on:
 * after the calibration (the greeting), a band her voice did not reach yet counts as loud as the loudest learned
 * one, not as silent; and it keeps learning while the speech detector hears no voice, however many bands are
 * unexplained (otherwise a coupling learned too low could only be corrected by false alarms).
 *
 * It only raises a suspicion. The caller mutes the output and checks whether the voice goes on
 * (see VoiceSessionService); a wrong suspicion costs a short pause and makes the detector stricter.
 */

const BAND_LO_HZ = 300;
const BAND_HI_HZ = 4000;
const WINDOW_MS = 800; // any echo arrives within this time after it was played
const RING = 64;
const FLOOR_DB = -140;
const REF_ACTIVE_DB = -65; // a band of the outgoing speech counts as audible above this level
const BASE_MARGIN_DB = 8;
const NOISE_MARGIN_DB = 12;
const INIT_FRAMES = 60; // ~2 s of the assistant speaking alone before the coupling is trusted
const LEARN_MAX_EXCESS = 3; // frames with more unexplained bands than this are not learned from
const STALL_MS = 110; // a longer gap between frames means sound was missed: no verdicts for a while
// coupling follows the 95th percentile of (microphone - loudest recent output)
const STEP_UP_DB = 0.2;
const STEP_DOWN_DB = STEP_UP_DB / 19;

export class EchoDetector {
  private readonly refBins: Float32Array<ArrayBuffer>;
  private readonly micBins: Float32Array<ArrayBuffer>;
  private readonly firstBin: number;
  private readonly bands: number;

  private readonly refRing: Float32Array[] = [];
  private readonly refTimes = new Float64Array(RING).fill(-1e9);
  private ringPos = 0;

  private readonly mic: Float32Array;
  private readonly envelope: Float32Array; // loudest recent output per band (dB)
  private readonly coupling: Float32Array; // loudspeaker -> microphone gain per band (dB)
  private readonly noise: Float32Array; // room noise per band (dB)
  private readonly excessBands: number[] = [];
  private suspicion: { k: number; seen: number }[] = [];
  private noiseSeen = false;

  private learnFrames = 0;
  private penaltyDb = 0;
  private lastProcessAt = 0;
  private blindUntil = 0;
  private stalls = 0;
  private micLevelDb = FLOOR_DB;

  constructor(
    private readonly refAnalyser: AnalyserNode,
    private micAnalyser: AnalyserNode,
    sampleRate: number
  ) {
    this.refBins = new Float32Array(new ArrayBuffer(refAnalyser.frequencyBinCount * 4));
    this.micBins = new Float32Array(new ArrayBuffer(micAnalyser.frequencyBinCount * 4));
    const binHz = sampleRate / refAnalyser.fftSize;
    this.firstBin = Math.max(1, Math.ceil(BAND_LO_HZ / binHz));
    const lastBin = Math.min(refAnalyser.frequencyBinCount - 1, Math.floor(BAND_HI_HZ / binHz));
    this.bands = Math.max(1, Math.floor((lastBin - this.firstBin + 1) / 2));
    for (let i = 0; i < RING; i++) {
      this.refRing.push(new Float32Array(this.bands).fill(FLOOR_DB));
    }
    this.mic = new Float32Array(this.bands);
    this.envelope = new Float32Array(this.bands);
    this.coupling = new Float32Array(this.bands).fill(FLOOR_DB);
    this.noise = new Float32Array(this.bands).fill(-95);
  }

  /** A new microphone stream (after unmuting) keeps what was learned. */
  setMicAnalyser(analyser: AnalyserNode): void {
    this.micAnalyser = analyser;
  }

  /** True once the coupling is learned well enough to raise suspicions. */
  calibrated(): boolean {
    return this.learnFrames >= INIT_FRAMES;
  }

  /** Number of bands in which the microphone is clearly above the room noise (last frame). */
  aboveNoise(): number {
    let n = 0;
    for (let k = 0; k < this.bands; k++) {
      if (this.mic[k] > this.noise[k] + NOISE_MARGIN_DB) {
        n++;
      }
    }
    return n;
  }

  describe(): string {
    let sum = 0;
    let n = 0;
    for (let k = 0; k < this.bands; k++) {
      if (this.coupling[k] > FLOOR_DB) {
        sum += this.coupling[k];
        n++;
      }
    }
    const coupling = n > 0 ? `${Math.round(sum / n)}dB/${n} bands` : 'unknown';
    return `coupling=${coupling} strictness=+${this.penaltyDb.toFixed(0)}dB mic=${Math.round(this.micLevelDb)}dB stalls=${this.stalls}`;
  }

  /**
   * Call once per microphone frame.
   * @param learn the assistant is audible and nobody else is believed to be talking
   * @param roomQuiet nothing is being played and no speech is detected (room noise can be measured)
   * @param speechLikely the speech detector hears a voice now (if not, unexplained bands are echo: learn them)
   * @returns number of frequency bands in which the microphone is louder than echo and noise explain
   */
  process(learn: boolean, roomQuiet: boolean, speechLikely = true): number {
    const now = performance.now();
    if (this.lastProcessAt > 0 && now - this.lastProcessAt > STALL_MS) {
      // The page was busy: output played meanwhile is missing from the history, so its echo
      // would look like a voice. No verdicts and no learning until that echo has passed.
      this.blindUntil = now + WINDOW_MS;
      this.stalls++;
    }
    this.lastProcessAt = now;

    this.refAnalyser.getFloatFrequencyData(this.refBins);
    this.micAnalyser.getFloatFrequencyData(this.micBins);

    this.ringPos = (this.ringPos + 1) % RING;
    const ref = this.refRing[this.ringPos];
    this.refTimes[this.ringPos] = now;
    let micPower = 0;
    for (let k = 0; k < this.bands; k++) {
      const b = this.firstBin + 2 * k;
      const r = Math.max(this.refBins[b], this.refBins[b + 1]);
      const m = Math.max(this.micBins[b], this.micBins[b + 1]);
      ref[k] = Number.isFinite(r) ? Math.max(FLOOR_DB, r) : FLOOR_DB;
      this.mic[k] = Number.isFinite(m) ? Math.max(FLOOR_DB, m) : FLOOR_DB;
      micPower += Math.pow(10, this.mic[k] / 10);
    }
    this.micLevelDb = 10 * Math.log10(micPower + 1e-14);

    // Loudest output per band within the echo window.
    this.envelope.fill(FLOOR_DB);
    for (let i = 0; i < RING; i++) {
      if (now - this.refTimes[i] > WINDOW_MS) {
        continue;
      }
      const frame = this.refRing[i];
      for (let k = 0; k < this.bands; k++) {
        if (frame[k] > this.envelope[k]) {
          this.envelope[k] = frame[k];
        }
      }
    }

    if (roomQuiet) {
      for (let k = 0; k < this.bands; k++) {
        this.noise[k] = this.noiseSeen ? this.noise[k] + 0.05 * (this.mic[k] - this.noise[k]) : this.mic[k];
      }
      this.noiseSeen = true;
    }

    const blind = now < this.blindUntil;
    const margin = BASE_MARGIN_DB + this.penaltyDb;
    this.excessBands.length = 0;
    let anyActive = false;
    for (let k = 0; k < this.bands; k++) {
      anyActive = anyActive || this.envelope[k] > REF_ACTIVE_DB;
      const echo = this.coupling[k] > FLOOR_DB ? this.envelope[k] + this.coupling[k] : FLOOR_DB;
      if (this.mic[k] > echo + margin && this.mic[k] > this.noise[k] + NOISE_MARGIN_DB) {
        this.excessBands.push(k);
      }
    }

    const initial = this.learnFrames < INIT_FRAMES;
    if (
      learn &&
      !blind &&
      anyActive &&
      (initial || this.excessBands.length <= LEARN_MAX_EXCESS || !speechLikely)
    ) {
      for (let k = 0; k < this.bands; k++) {
        if (this.envelope[k] <= REF_ACTIVE_DB) {
          continue;
        }
        const seen = this.mic[k] - this.envelope[k];
        if (this.coupling[k] <= FLOOR_DB || (initial && seen > this.coupling[k])) {
          this.coupling[k] = seen; // first calibration: take the loudest seen
        } else if (!initial) {
          this.coupling[k] += seen > this.coupling[k] ? STEP_UP_DB : -STEP_DOWN_DB;
        }
      }
      this.learnFrames++;
      if (this.learnFrames === INIT_FRAMES) {
        this.fillUnlearned();
      }
    }
    if (this.penaltyDb > 0) {
      this.penaltyDb = Math.max(0, this.penaltyDb - 0.002);
    }
    return blind ? 0 : this.excessBands.length;
  }

  /** After the calibration: a band her voice has not reached yet counts as loud as the loudest learned one. */
  private fillUnlearned(): void {
    let max = FLOOR_DB;
    for (let k = 0; k < this.bands; k++) {
      max = Math.max(max, this.coupling[k]);
    }
    for (let k = 0; k < this.bands; k++) {
      if (this.coupling[k] <= FLOOR_DB) {
        this.coupling[k] = max;
      }
    }
  }

  /** Forget the coupling and calibrate again (the echo in front of it has changed, see echoCancellerCalibrated). */
  restartCalibration(): void {
    this.learnFrames = 0;
    this.coupling.fill(FLOOR_DB);
    this.suspicion = [];
    this.penaltyDb = 0; // false alarms on the echo before the canceller settled say nothing about the echo now
  }

  /** Remember what the microphone showed at the moment of a suspicion (see falseAlarm). */
  markSuspicion(): void {
    this.suspicion = this.excessBands.map((k) => ({ k, seen: this.mic[k] - this.envelope[k] }));
  }

  /** The last suspicion turned out to be the assistant's own voice: stop repeating that mistake. */
  falseAlarm(): void {
    this.penaltyDb = Math.min(18, this.penaltyDb + 3);
    for (const { k, seen } of this.suspicion) {
      if (seen > this.coupling[k]) {
        this.coupling[k] = seen; // the echo can be this loud in this band
      }
    }
    this.suspicion = [];
  }
}
