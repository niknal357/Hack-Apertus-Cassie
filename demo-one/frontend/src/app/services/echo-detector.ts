/**
 * Tells the user's voice apart from the assistant's own voice coming back through the loudspeaker.
 *
 * In normal loudspeaker (media) mode the phone does not remove the assistant's voice from the
 * microphone. This detector compares, for every 32 ms microphone frame, the microphone spectrum
 * with the spectrum the app is playing:
 *  - it learns how long the sound needs from the app to the microphone (delay) and how loud it
 *    arrives in each frequency band (coupling), while the assistant speaks alone (the spoken intro
 *    is the first calibration);
 *  - from that it predicts the echo per band; bands in which the microphone is clearly louder than
 *    the predicted echo and the room noise can only come from someone talking in the room.
 *
 * It only raises a suspicion. The caller mutes the output and checks whether the voice goes on
 * (see VoiceSessionService); a wrong suspicion costs a short pause and makes the detector stricter.
 */

const BAND_LO_HZ = 300;
const BAND_HI_HZ = 4000;
const LAGS = 20; // history of 640 ms
const FLOOR_DB = -140;
const REF_ACTIVE_DB = -65; // a band of the outgoing speech counts as audible above this level
const TAIL_DB_PER_FRAME = 4; // assumed room decay after the direct echo
const BASE_MARGIN_DB = 8;
const NOISE_MARGIN_DB = 12;
const DELAY_MIN_FRAMES = 60; // ~2 s of the assistant speaking before the delay is trusted
const COUPLING_MIN_FRAMES = 45; // ~1.5 s more before the coupling is trusted

export class EchoDetector {
  private readonly refBins: Float32Array<ArrayBuffer>;
  private readonly micBins: Float32Array<ArrayBuffer>;
  private readonly firstBin: number;
  private readonly bands: number;

  private readonly refRing: Float32Array[] = [];
  private readonly refLevelRing = new Float32Array(LAGS).fill(FLOOR_DB);
  private ringPos = 0;

  private readonly mic: Float32Array;
  private readonly aligned: Float32Array; // outgoing speech as it should arrive now, per band (dB)
  private readonly coupling: Float32Array; // loudspeaker -> microphone gain per band (dB)
  private readonly noise: Float32Array; // room noise per band (dB)
  private readonly excessBands: number[] = [];
  private noiseSeen = false;

  private readonly xcorr = new Float64Array(LAGS);
  private meanRef = FLOOR_DB;
  private meanMic = FLOOR_DB;
  private delayFrames: number | null = null;
  private delayLearnFrames = 0;
  private couplingLearnFrames = 0;
  private penaltyDb = 0;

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
    for (let i = 0; i < LAGS; i++) {
      this.refRing.push(new Float32Array(this.bands).fill(FLOOR_DB));
    }
    this.mic = new Float32Array(this.bands);
    this.aligned = new Float32Array(this.bands);
    this.coupling = new Float32Array(this.bands).fill(FLOOR_DB);
    this.noise = new Float32Array(this.bands).fill(-95);
  }

  /** A new microphone stream (after unmuting) keeps what was learned. */
  setMicAnalyser(analyser: AnalyserNode): void {
    this.micAnalyser = analyser;
  }

  /** True once delay and coupling are learned well enough to raise suspicions. */
  calibrated(): boolean {
    return this.delayFrames !== null && this.couplingLearnFrames >= COUPLING_MIN_FRAMES;
  }

  /** Echo delay in 32 ms frames (0 while unknown). */
  delay(): number {
    return this.delayFrames ?? 0;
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
    const coupling = n > 0 ? `${Math.round(sum / n)}dB over ${n}/${this.bands} bands` : 'unknown';
    return `delay=${this.delayFrames === null ? '?' : this.delayFrames * 32 + 'ms'} coupling=${coupling} strictness=+${this.penaltyDb.toFixed(0)}dB`;
  }

  /**
   * Call once per microphone frame.
   * @param learn the assistant is audible and nobody else is believed to be talking
   * @param roomQuiet nothing is being played and no speech is detected (room noise can be measured)
   * @returns number of frequency bands in which the microphone is louder than echo and noise explain
   */
  process(learn: boolean, roomQuiet: boolean): number {
    this.refAnalyser.getFloatFrequencyData(this.refBins);
    this.micAnalyser.getFloatFrequencyData(this.micBins);

    this.ringPos = (this.ringPos + 1) % LAGS;
    const ref = this.refRing[this.ringPos];
    let refPower = 0;
    let micPower = 0;
    for (let k = 0; k < this.bands; k++) {
      const b = this.firstBin + 2 * k;
      const r = Math.max(FLOOR_DB, this.refBins[b], this.refBins[b + 1]);
      const m = Math.max(FLOOR_DB, this.micBins[b], this.micBins[b + 1]);
      ref[k] = Number.isFinite(r) ? r : FLOOR_DB;
      this.mic[k] = Number.isFinite(m) ? m : FLOOR_DB;
      refPower += Math.pow(10, ref[k] / 10);
      micPower += Math.pow(10, this.mic[k] / 10);
    }
    const refLevel = 10 * Math.log10(refPower + 1e-14);
    const micLevel = 10 * Math.log10(micPower + 1e-14);
    this.refLevelRing[this.ringPos] = refLevel;

    if (learn) {
      this.learnDelay(micLevel);
    }

    // Outgoing speech as it should arrive at the microphone right now.
    const known = this.delayFrames !== null;
    const lagLo = known ? Math.max(0, this.delayFrames! - 1) : 0;
    const lagHi = known ? Math.min(LAGS - 1, this.delayFrames! + 1) : LAGS - 1;
    this.aligned.fill(FLOOR_DB);
    for (let lag = lagLo; lag < LAGS; lag++) {
      const frame = this.refRing[(this.ringPos - lag + LAGS) % LAGS];
      const decay = lag > lagHi ? (lag - lagHi) * TAIL_DB_PER_FRAME : 0;
      for (let k = 0; k < this.bands; k++) {
        const v = frame[k] - decay;
        if (v > this.aligned[k]) {
          this.aligned[k] = v;
        }
      }
    }

    if (roomQuiet) {
      for (let k = 0; k < this.bands; k++) {
        this.noise[k] = this.noiseSeen ? this.noise[k] + 0.05 * (this.mic[k] - this.noise[k]) : this.mic[k];
      }
      this.noiseSeen = true;
    }

    let anyActive = false;
    this.excessBands.length = 0;
    const margin = BASE_MARGIN_DB + this.penaltyDb;
    for (let k = 0; k < this.bands; k++) {
      const active = this.aligned[k] > REF_ACTIVE_DB;
      anyActive = anyActive || active;
      const echo = this.coupling[k] > FLOOR_DB ? this.aligned[k] + this.coupling[k] : FLOOR_DB;
      if (this.mic[k] > echo + margin && this.mic[k] > this.noise[k] + NOISE_MARGIN_DB && this.mic[k] > -100) {
        this.excessBands.push(k);
      }
      if (learn && known && active) {
        // coupling = upper edge of (microphone - outgoing speech): quick up, very slow down
        const seen = this.mic[k] - this.aligned[k];
        if (this.coupling[k] <= FLOOR_DB) {
          this.coupling[k] = seen;
        } else if (seen > this.coupling[k]) {
          this.coupling[k] += 0.5 * (seen - this.coupling[k]);
        } else {
          this.coupling[k] -= 0.003;
        }
      }
    }
    if (learn && known && anyActive) {
      this.couplingLearnFrames++;
    }
    if (this.penaltyDb > 0) {
      this.penaltyDb = Math.max(0, this.penaltyDb - 0.002);
    }
    return this.excessBands.length;
  }

  /** A suspicion turned out to be the assistant's own voice: stop repeating that mistake. */
  falseAlarm(): void {
    this.penaltyDb = Math.min(18, this.penaltyDb + 3);
    for (const k of this.excessBands) {
      const seen = this.mic[k] - this.aligned[k];
      if (this.aligned[k] > REF_ACTIVE_DB && seen > this.coupling[k]) {
        this.coupling[k] = seen;
      }
    }
  }

  /** Delay = the lag at which the loudness of the microphone follows the loudness of the output best. */
  private learnDelay(micLevel: number): void {
    const refNow = this.refLevelRing[this.ringPos];
    this.meanRef += 0.02 * (refNow - this.meanRef);
    this.meanMic += 0.02 * (micLevel - this.meanMic);
    const m = micLevel - this.meanMic;
    for (let lag = 0; lag < LAGS; lag++) {
      const r = this.refLevelRing[(this.ringPos - lag + LAGS) % LAGS] - this.meanRef;
      this.xcorr[lag] = 0.998 * this.xcorr[lag] + m * r;
    }
    this.delayLearnFrames++;
    if (this.delayLearnFrames < DELAY_MIN_FRAMES || this.delayLearnFrames % 15 !== 0) {
      return;
    }
    let best = 0;
    for (let lag = 1; lag < LAGS; lag++) {
      if (this.xcorr[lag] > this.xcorr[best]) {
        best = lag;
      }
    }
    if (this.xcorr[best] <= 0) {
      return; // the microphone does not follow the output at all (headphones, or muted loudspeaker)
    }
    if (this.delayFrames === null || Math.abs(best - this.delayFrames) > 1) {
      // New or changed delay: the coupling learned so far belongs to another alignment.
      this.delayFrames = best;
      this.coupling.fill(FLOOR_DB);
      this.couplingLearnFrames = 0;
    }
  }
}
