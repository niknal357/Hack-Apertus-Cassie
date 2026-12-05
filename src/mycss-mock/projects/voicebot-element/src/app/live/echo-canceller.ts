/**
 * Removes Cassie's own voice from the microphone when she plays on the loudspeaker ('speaker' mode).
 *
 * The browser's echo filter is off in that mode: on Android, asking for it switches the phone to call mode
 * (earpiece, call volume). But the page knows exactly what it plays, sample by sample, on the same AudioContext
 * as the microphone. This class gets both and returns the microphone without the echo:
 *
 *  1. Delay. The echo arrives some time after the sound was played (output and input buffers, the air: 20 ms to
 *     more than 300 ms with Bluetooth). The envelopes of microphone and output are cross-correlated every half
 *     second while she speaks; the output is delayed to match. Lags up to 600 ms.
 *  2. Linear echo canceller: a partitioned-block frequency-domain adaptive filter (overlap-save, normalized
 *     step) of 170 ms models the path from loudspeaker to microphone and subtracts its estimate. It learns only
 *     while the caller is not talking (the error jumps far above its usual level when they are).
 *  3. Residual echo suppressor: what the filter misses (a phone loudspeaker distorts, the delay jitters) is
 *     turned down per frequency bin. For each bin it keeps how loud the echo can still be relative to the
 *     loudest recent output ("coupling", learned while she speaks alone, 95th percentile). It starts high (+10 dB):
 *     her voice is assumed to come back from the first sentence on, and the greeting is the calibration.
 *     The caller's voice survives in the bins where it is louder than the echo can be.
 *
 * Plain arithmetic on Float32Arrays, nothing else: it runs in an AudioWorklet (echo-worklet.ts builds the
 * worklet's source from this class with toString(), so the class must not use anything outside itself:
 * no module constants, no static members, no imports) and in the Node tests (scripts/test-live.mjs).
 */
export class EchoCanceller {
  /** Samples per call of process(). */
  readonly blockSize: number;
  private readonly sampleRate: number;
  private readonly n: number; // FFT size (2 blocks)
  private readonly bins: number;
  private readonly parts: number; // filter partitions
  // FFT tables
  private readonly cos: Float64Array;
  private readonly sin: Float64Array;
  private readonly rev: Uint32Array;
  private readonly fre: Float64Array;
  private readonly fim: Float64Array;
  // output history (undelayed) and the delay applied to it
  private readonly ring: Float32Array;
  private ringPos: number;
  private delay: number; // samples, a multiple of blockSize
  private pendingDelay: number;
  // linear filter
  private readonly xre: Float64Array; // spectra of the last `parts` output frames, newest at xPos
  private readonly xim: Float64Array;
  private xPos: number;
  private readonly wre: Float64Array;
  private readonly wim: Float64Array;
  private readonly fgRe: Float64Array; // foreground filter (gives the output)
  private readonly fgIm: Float64Array;
  private readonly yr: Float64Array;
  private readonly yi: Float64Array;
  private readonly yb: Float64Array; // background echo estimate
  private readonly eb: Float64Array;
  private cmpFg: number;
  private cmpBg: number;
  private bgBetter: number;
  private bgWorse: number;
  private readonly px: Float64Array; // smoothed output power per bin
  private readonly prevX: Float64Array; // previous delayed output block
  private readonly xd: Float64Array; // current delayed output block
  private readonly y: Float64Array; // echo estimate
  private readonly e: Float64Array; // microphone minus echo estimate
  private constrainPart: number;
  private trained: number; // blocks adapted at full step
  private readonly initBlocks: number;
  private sPe: number;
  private sPy: number;
  private sPd: number;
  private usualRatio: number; // usual error/echo power while she speaks alone
  private divergent: number;
  private nearEnd: boolean;
  // residual suppressor (STFT, sqrt-Hann, 50 % overlap)
  private readonly win: Float64Array;
  private readonly prevE: Float64Array;
  private readonly prevXd: Float64Array;
  private readonly ola: Float64Array;
  private readonly env: Float64Array; // per bin: loudest delayed output of the last envFrames frames and nearby bins
  private readonly envTmp: Float64Array;
  private readonly spread: number; // bins
  private readonly envHist: Float64Array;
  private readonly envFrames: number;
  private envPos: number;
  private readonly coupling: Float64Array; // dB, residual echo power relative to env
  private readonly gain: Float64Array;
  private readonly learnedBin: Uint8Array;
  private resLearned: number; // blocks the suppressor learned from
  // delay estimation
  private readonly refEnv: Float64Array;
  private readonly micEnv: Float64Array;
  private envCount: number;
  private readonly maxLag: number; // blocks
  private readonly window: number; // blocks
  private sinceEstimate: number;
  private lastCandidate: number;
  private delayKnown: boolean;
  // stats
  private statIn: number;
  private statOut: number;
  private statBlocks: number;
  private lastCorr: number;

  constructor(sampleRate: number) {
    this.sampleRate = sampleRate;
    const b = sampleRate > 24000 ? 256 : 128;
    this.blockSize = b;
    this.n = 2 * b;
    this.bins = b + 1;
    this.parts = Math.max(4, Math.min(48, Math.ceil((0.17 * sampleRate) / b)));
    const n = this.n;
    this.cos = new Float64Array(n / 2);
    this.sin = new Float64Array(n / 2);
    for (let i = 0; i < n / 2; i++) {
      this.cos[i] = Math.cos((2 * Math.PI * i) / n);
      this.sin[i] = Math.sin((2 * Math.PI * i) / n);
    }
    this.rev = new Uint32Array(n);
    const bitsN = Math.round(Math.log2(n));
    for (let i = 0; i < n; i++) {
      let r = 0;
      for (let k = 0; k < bitsN; k++) {
        r = (r << 1) | ((i >> k) & 1);
      }
      this.rev[i] = r;
    }
    this.fre = new Float64Array(n);
    this.fim = new Float64Array(n);

    this.maxLag = Math.ceil((0.6 * sampleRate) / b);
    this.ring = new Float32Array((this.maxLag + 4) * b);
    this.ringPos = 0;
    this.delay = 0;
    this.pendingDelay = -1;

    const pb = this.parts * this.bins;
    this.xre = new Float64Array(pb);
    this.xim = new Float64Array(pb);
    this.xPos = 0;
    this.wre = new Float64Array(pb);
    this.wim = new Float64Array(pb);
    this.fgRe = new Float64Array(pb);
    this.fgIm = new Float64Array(pb);
    this.yr = new Float64Array(this.bins);
    this.yi = new Float64Array(this.bins);
    this.yb = new Float64Array(b);
    this.eb = new Float64Array(b);
    this.cmpFg = 0;
    this.cmpBg = 0;
    this.bgBetter = 0;
    this.bgWorse = 0;
    this.px = new Float64Array(this.bins);
    this.prevX = new Float64Array(b);
    this.xd = new Float64Array(b);
    this.y = new Float64Array(b);
    this.e = new Float64Array(b);
    this.constrainPart = 0;
    this.trained = 0;
    this.initBlocks = Math.ceil((1.2 * sampleRate) / b);
    this.sPe = 0;
    this.sPy = 0;
    this.sPd = 0;
    this.usualRatio = 1;
    this.divergent = 0;
    this.nearEnd = false;

    this.win = new Float64Array(n);
    for (let i = 0; i < n; i++) {
      this.win[i] = Math.sqrt(0.5 - 0.5 * Math.cos((2 * Math.PI * i) / n));
    }
    this.prevE = new Float64Array(b);
    this.prevXd = new Float64Array(b);
    this.ola = new Float64Array(b);
    this.envFrames = Math.max(4, Math.ceil((0.12 * sampleRate) / b));
    this.env = new Float64Array(this.bins);
    this.envTmp = new Float64Array(this.bins);
    this.spread = Math.max(1, Math.round(600 / (sampleRate / n)));
    this.envHist = new Float64Array(this.envFrames * this.bins);
    this.envPos = 0;
    this.coupling = new Float64Array(this.bins).fill(10);
    this.gain = new Float64Array(this.bins).fill(1);
    this.learnedBin = new Uint8Array(this.bins);
    this.resLearned = 0;

    this.window = Math.ceil((2.5 * sampleRate) / b);
    this.refEnv = new Float64Array(this.window + this.maxLag);
    this.micEnv = new Float64Array(this.window + this.maxLag);
    this.envCount = 0;
    this.sinceEstimate = 0;
    this.lastCandidate = -1;
    this.delayKnown = false;

    this.statIn = 0;
    this.statOut = 0;
    this.statBlocks = 0;
    this.lastCorr = 0;
  }

  /**
   * One block: `mic` and `ref` (what was sent to the loudspeaker in the same block of the AudioContext's time)
   * of blockSize samples; writes the microphone without the echo to `out`. Latency: one block.
   */
  process(mic: Float32Array, ref: Float32Array, out: Float32Array): void {
    const b = this.blockSize;
    const n = this.n;
    const bins = this.bins;
    const fre = this.fre;
    const fim = this.fim;

    // --- output history, envelopes for the delay estimate
    let refPow = 0;
    let micPow = 0;
    const len = this.ring.length;
    for (let i = 0; i < b; i++) {
      const r = ref[i] || 0;
      this.ring[(this.ringPos + i) % len] = r;
      refPow += r * r;
      micPow += mic[i] * mic[i];
    }
    this.ringPos = (this.ringPos + b) % len;
    const envLen = this.refEnv.length;
    this.refEnv[this.envCount % envLen] = Math.sqrt(refPow / b);
    this.micEnv[this.envCount % envLen] = Math.sqrt(micPow / b);
    this.envCount++;
    if (++this.sinceEstimate >= Math.ceil((0.5 * this.sampleRate) / b)) {
      this.sinceEstimate = 0;
      this.estimateDelay();
    }

    // --- the delayed output block (ends `delay` samples ago)
    let xPow = 0;
    const start = (this.ringPos - b - this.delay + 2 * len) % len;
    for (let i = 0; i < b; i++) {
      const v = this.ring[(start + i) % len];
      this.xd[i] = v;
      xPow += v * v;
    }
    xPow /= b;
    const active = xPow > 1e-7; // above -70 dBFS: she is audible

    // --- linear filter: spectrum of [previous block, this block]
    for (let i = 0; i < b; i++) {
      fre[i] = this.prevX[i];
      fre[b + i] = this.xd[i];
      fim[i] = 0;
      fim[b + i] = 0;
    }
    this.fft(fre, fim, false);
    this.xPos = (this.xPos + 1) % this.parts;
    const xo = this.xPos * bins;
    for (let k = 0; k < bins; k++) {
      this.xre[xo + k] = fre[k];
      this.xim[xo + k] = fim[k];
      const p = fre[k] * fre[k] + fim[k] * fim[k];
      this.px[k] = 0.9 * this.px[k] + 0.1 * p;
    }
    for (let i = 0; i < b; i++) {
      this.prevX[i] = this.xd[i];
    }
    // Two filters, as in Speex's MDF: the background one (w) adapts all the time, also while the caller talks
    // over her, and may go wrong then; the foreground one (f) gives the output and only takes the background's
    // coefficients when they have cancelled clearly better for a while. A double-talk detector would have to
    // tell a changed echo path (phone moved, Bluetooth) from the caller; this needs no such guess.
    this.estimate(this.wre, this.wim, this.yb);
    this.estimate(this.fgRe, this.fgIm, this.y);
    let pe = 0;
    let pb = 0;
    let py = 0;
    for (let i = 0; i < b; i++) {
      const ev = mic[i] - this.y[i];
      this.e[i] = ev;
      pe += ev * ev;
      const eb = mic[i] - this.yb[i];
      this.eb[i] = eb;
      pb += eb * eb;
      py += this.y[i] * this.y[i];
    }
    pe /= b;
    pb /= b;
    py /= b;
    micPow /= b;
    this.sPe = 0.7 * this.sPe + 0.3 * pe;
    this.sPy = 0.7 * this.sPy + 0.3 * py;
    this.sPd = 0.7 * this.sPd + 0.3 * micPow;
    if (active) {
      this.cmpFg = 0.9 * this.cmpFg + 0.1 * pe;
      this.cmpBg = 0.9 * this.cmpBg + 0.1 * pb;
      const hold = Math.ceil((0.15 * this.sampleRate) / b);
      if (this.cmpBg < 0.6 * this.cmpFg) {
        if (++this.bgBetter >= hold) {
          this.fgRe.set(this.wre);
          this.fgIm.set(this.wim);
          this.bgBetter = 0;
          this.cmpFg = this.cmpBg;
        }
      } else {
        this.bgBetter = 0;
      }
      if (this.cmpBg > 8 * this.cmpFg + 1e-10) {
        if (++this.bgWorse >= 4 * hold) {
          this.wre.set(this.fgRe); // the background ran off during double talk: start again from the foreground
          this.wim.set(this.fgIm);
          this.bgWorse = 0;
          this.cmpBg = this.cmpFg;
        }
      } else {
        this.bgWorse = 0;
      }
    }

    // --- double talk (for the suppressor's learning): the error far above its usual level next to the echo
    const ratio = this.sPe / (this.sPy + 1e-10);
    const initial = this.trained < this.initBlocks;
    this.nearEnd = !initial && active && ratio > 4 * this.usualRatio && this.sPe > 1e-8;
    if (active && !this.nearEnd && !initial) {
      this.usualRatio = Math.min(1, 0.98 * this.usualRatio + 0.02 * ratio);
    } else if (this.nearEnd) {
      this.usualRatio = Math.min(1, this.usualRatio * 1.002); // a changed echo path is not double talk forever
    }

    // --- divergence: the background estimate louder than the microphone itself for a while
    let pyb = 0;
    for (let i = 0; i < b; i++) {
      pyb += this.yb[i] * this.yb[i];
    }
    if (pyb / b > 4 * micPow + 1e-9) {
      if (++this.divergent > Math.ceil((0.3 * this.sampleRate) / b)) {
        this.wre.set(this.fgRe);
        this.wim.set(this.fgIm);
        this.divergent = 0;
      }
    } else {
      this.divergent = 0;
    }
    if (pe > 2 * micPow + 1e-12) {
      this.e.set(mic); // never worse than the microphone
    }

    // --- adaptation of the background filter (normalized, gradient-constrained one partition per block)
    if (active) {
      const step = initial ? 0.5 : 0.3;
      for (let i = 0; i < b; i++) {
        fre[i] = 0;
        fim[i] = 0;
        fre[b + i] = this.eb[i];
        fim[b + i] = 0;
      }
      this.fft(fre, fim, false);
      const reg = 1e-6 * n;
      for (let p = 0; p < this.parts; p++) {
        const xi = ((this.xPos - p + this.parts) % this.parts) * bins;
        const wi = p * bins;
        for (let k = 0; k < bins; k++) {
          const mu = step / (this.parts * this.px[k] + reg);
          const xr = this.xre[xi + k];
          const xim = this.xim[xi + k];
          // W += mu * conj(X) * E
          this.wre[wi + k] += mu * (xr * fre[k] + xim * fim[k]);
          this.wim[wi + k] += mu * (xr * fim[k] - xim * fre[k]);
        }
      }
      this.constrain(this.constrainPart);
      this.constrainPart = (this.constrainPart + 1) % this.parts;
      if (initial) {
        // while it learns her voice for the first time, the output follows it directly
        this.fgRe.set(this.wre);
        this.fgIm.set(this.wim);
      }
      if (!this.nearEnd) {
        this.trained++;
      }
    }

    // --- residual suppression on the STFT of the error
    for (let i = 0; i < b; i++) {
      fre[i] = this.prevXd[i] * this.win[i];
      fre[b + i] = this.xd[i] * this.win[b + i];
      fim[i] = 0;
      fim[b + i] = 0;
      this.prevXd[i] = this.xd[i];
    }
    this.fft(fre, fim, false);
    this.envPos = (this.envPos + 1) % this.envFrames;
    const ho = this.envPos * bins;
    for (let k = 0; k < bins; k++) {
      this.envHist[ho + k] = fre[k] * fre[k] + fim[k] * fim[k];
    }
    // loudest recent output per bin, then over neighbouring bins: a distorting loudspeaker spreads her voice
    // into bins next to the ones she uses, and the delay and reverberation smear it in time
    const tmp = this.envTmp;
    for (let k = 0; k < bins; k++) {
      let m = 0;
      for (let f = 0; f < this.envFrames; f++) {
        const v = this.envHist[f * bins + k];
        if (v > m) {
          m = v;
        }
      }
      tmp[k] = m;
    }
    const spread = this.spread;
    for (let k = 0; k < bins; k++) {
      let m = 0;
      const lo = k - spread < 0 ? 0 : k - spread;
      const hi = k + spread >= bins ? bins - 1 : k + spread;
      for (let j = lo; j <= hi; j++) {
        if (tmp[j] > m) {
          m = tmp[j];
        }
      }
      this.env[k] = m;
    }
    for (let i = 0; i < b; i++) {
      fre[i] = this.prevE[i] * this.win[i];
      fre[b + i] = this.e[i] * this.win[b + i];
      fim[i] = 0;
      fim[b + i] = 0;
      this.prevE[i] = this.e[i];
    }
    this.fft(fre, fim, false);
    // The suppressor learns once the linear filter has settled (its first second of her voice): first a fast
    // estimate of the residual in each bin (a calibration of ~1.2 s), then its 95th percentile. Until then the
    // prior (+10 dB) holds: her own voice is assumed to come back loud.
    const learn = active && !this.nearEnd && this.trained >= this.initBlocks;
    const calibrating = this.resLearned < this.initBlocks;
    const envFloor = 1e-9 * n;
    for (let k = 0; k < bins; k++) {
      const ep = fre[k] * fre[k] + fim[k] * fim[k];
      const ev = this.env[k];
      let g = 1;
      if (ev > envFloor) {
        if (learn) {
          const seen = Math.min(20, Math.max(-60, 10 * Math.log10((ep + 1e-20) / ev)));
          if (calibrating) {
            // fast at first (about the 80th percentile), from the first value seen
            this.coupling[k] = this.learnedBin[k] ? this.coupling[k] + (seen > this.coupling[k] ? 1 : -0.25) : seen;
            this.learnedBin[k] = 1;
          } else {
            this.coupling[k] += seen > this.coupling[k] ? 0.4 : -0.4 / 19;
          }
        }
        const echo = Math.pow(10, this.coupling[k] / 10) * ev;
        g = 1 - (1.5 * echo) / (ep + 1e-20);
        if (g < 0.02) {
          g = 0.02;
        }
      }
      // turn down at once, come back over a few blocks
      const prev = this.gain[k];
      g = g < prev ? g : 0.5 * prev + 0.5 * g;
      this.gain[k] = g;
      fre[k] *= g;
      fim[k] *= g;
    }
    if (learn && calibrating && ++this.resLearned === this.initBlocks) {
      // bins her voice never reached during the calibration: as loud as the loudest learned one
      let max = -60;
      for (let k = 0; k < bins; k++) {
        if (this.learnedBin[k] && this.coupling[k] > max) {
          max = this.coupling[k];
        }
      }
      for (let k = 0; k < bins; k++) {
        if (!this.learnedBin[k]) {
          this.coupling[k] = max;
        }
      }
    }
    this.fullSpectrum(fre.subarray(0, bins), fim.subarray(0, bins));
    this.fft(fre, fim, true);
    let outPow = 0;
    for (let i = 0; i < b; i++) {
      const v = this.ola[i] + fre[i] * this.win[i];
      out[i] = v;
      outPow += v * v;
      this.ola[i] = fre[b + i] * this.win[b + i];
    }

    if (active) {
      this.statIn += micPow;
      this.statOut += outPow / b;
      this.statBlocks++;
    }
  }

  /** Echo estimate of the filter (wr, wi) for the newest block, into `out`. */
  private estimate(wr: Float64Array, wi: Float64Array, out: Float64Array): void {
    const b = this.blockSize;
    const bins = this.bins;
    const yr = this.yr;
    const yi = this.yi;
    yr.fill(0);
    yi.fill(0);
    for (let p = 0; p < this.parts; p++) {
      const xi = ((this.xPos - p + this.parts) % this.parts) * bins;
      const o = p * bins;
      for (let k = 0; k < bins; k++) {
        const ar = wr[o + k];
        const ai = wi[o + k];
        const br = this.xre[xi + k];
        const bi = this.xim[xi + k];
        yr[k] += ar * br - ai * bi;
        yi[k] += ar * bi + ai * br;
      }
    }
    this.fullSpectrum(yr, yi);
    this.fft(this.fre, this.fim, true);
    for (let i = 0; i < b; i++) {
      out[i] = this.fre[b + i];
    }
  }

  /** What the canceller does, for the log (since the last call). */
  stats(): { delayMs: number; corr: number; reductionDb: number; trained: boolean; nearEnd: boolean } {
    const red =
      this.statBlocks > 0 ? 10 * Math.log10((this.statIn + 1e-12) / (this.statOut + 1e-12)) : 0;
    this.statIn = 0;
    this.statOut = 0;
    this.statBlocks = 0;
    return {
      delayMs: Math.round((this.delay / this.sampleRate) * 1000),
      corr: Math.round(this.lastCorr * 100) / 100,
      reductionDb: Math.round(red),
      trained: this.trained >= this.initBlocks,
      nearEnd: this.nearEnd,
    };
  }

  /** True once the linear filter has trained and the residual suppressor has finished its calibration. */
  calibrated(): boolean {
    return this.resLearned >= this.initBlocks;
  }

  /** Delay applied to the output, in samples (for tests). */
  delaySamples(): number {
    return this.delay;
  }

  /** Cross-correlates the envelopes of microphone and output; moves the delay when two estimates agree. */
  private estimateDelay(): void {
    const len = this.refEnv.length;
    const w = this.window;
    if (this.envCount < Math.ceil(w / 2) + 1) {
      return;
    }
    // early in the call the window and the lags share the history there is: at least half a window to compare
    const lagRoom = Math.min(this.maxLag, this.envCount - Math.ceil(w / 2));
    const count = Math.min(w, this.envCount - lagRoom);
    const end = this.envCount - 1;
    // she must have been audible for a good part of the window
    let activeBlocks = 0;
    for (let i = 0; i < count; i++) {
      if (this.refEnv[(end - i) % len] > 3e-4) {
        activeBlocks++;
      }
    }
    if (activeBlocks < count * 0.3) {
      return;
    }
    let mMean = 0;
    for (let i = 0; i < count; i++) {
      mMean += this.micEnv[(end - i) % len];
    }
    mMean /= count;
    let sxx = 0;
    for (let i = 0; i < count; i++) {
      const m = this.micEnv[(end - i) % len] - mMean;
      sxx += m * m;
    }
    let best = -1;
    let bestLag = 0;
    const maxLag = lagRoom;
    for (let lag = 0; lag <= maxLag; lag++) {
      let rMean = 0;
      for (let i = 0; i < count; i++) {
        rMean += this.refEnv[(end - i - lag + 4 * len) % len];
      }
      rMean /= count;
      let sxy = 0;
      let syy = 0;
      for (let i = 0; i < count; i++) {
        const m = this.micEnv[(end - i) % len] - mMean;
        const r = this.refEnv[(end - i - lag + 4 * len) % len] - rMean;
        sxy += m * r;
        syy += r * r;
      }
      const c = sxy / Math.sqrt(sxx * syy + 1e-20);
      if (c > best) {
        best = c;
        bestLag = lag;
      }
    }
    this.lastCorr = best;
    if (best < 0.5) {
      return; // the caller talks, or the echo is too weak to tell
    }
    // ~20 ms early: the room's reverberation pulls the envelope's peak later than the direct sound, and the
    // filter covers what comes after (a delay too long would cut off the direct sound, which nothing recovers)
    const early = Math.max(2, Math.ceil((0.02 * this.sampleRate) / this.blockSize));
    const candidate = Math.max(0, bestLag - early) * this.blockSize;
    if (Math.abs(candidate - this.delay) < 2 * this.blockSize) {
      this.lastCandidate = -1;
      this.delayKnown = true;
      return;
    }
    if (this.delayKnown && candidate !== this.lastCandidate && this.pendingDelay !== candidate) {
      this.lastCandidate = candidate; // wait for a second estimate that agrees
      this.pendingDelay = candidate;
      return;
    }
    this.setDelay(candidate);
    this.delayKnown = true;
    this.lastCandidate = -1;
    this.pendingDelay = -1;
  }

  /** Moves the delay; the filters' partitions move with it, so what they learned stays in place. */
  private setDelay(samples: number): void {
    const shift = (samples - this.delay) / this.blockSize; // whole blocks
    this.shiftFilter(this.wre, this.wim, shift);
    this.shiftFilter(this.fgRe, this.fgIm, shift);
    if (Math.abs(shift) >= this.parts) {
      this.trained = 0;
    }
    this.delay = samples;
  }

  private shiftFilter(wr: Float64Array, wi: Float64Array, shift: number): void {
    const parts = this.parts;
    const bins = this.bins;
    if (Math.abs(shift) >= parts) {
      wr.fill(0);
      wi.fill(0);
    } else if (shift > 0) {
      // more delay on the output: the echo comes earlier in the filter
      for (let p = 0; p < parts; p++) {
        const from = p + shift;
        for (let k = 0; k < bins; k++) {
          wr[p * bins + k] = from < parts ? wr[from * bins + k] : 0;
          wi[p * bins + k] = from < parts ? wi[from * bins + k] : 0;
        }
      }
    } else if (shift < 0) {
      for (let p = parts - 1; p >= 0; p--) {
        const from = p + shift;
        for (let k = 0; k < bins; k++) {
          wr[p * bins + k] = from >= 0 ? wr[from * bins + k] : 0;
          wi[p * bins + k] = from >= 0 ? wi[from * bins + k] : 0;
        }
      }
    }
  }

  /** Keeps partition p a causal filter of one block (zero the second half of its impulse response). */
  private constrain(p: number): void {
    const b = this.blockSize;
    const bins = this.bins;
    const o = p * bins;
    const fre = this.fre;
    const fim = this.fim;
    for (let k = 0; k < bins; k++) {
      fre[k] = this.wre[o + k];
      fim[k] = this.wim[o + k];
    }
    this.fullSpectrum(fre.subarray(0, bins), fim.subarray(0, bins));
    this.fft(fre, fim, true);
    for (let i = b; i < this.n; i++) {
      fre[i] = 0;
    }
    for (let i = 0; i < this.n; i++) {
      fim[i] = 0;
    }
    this.fft(fre, fim, false);
    for (let k = 0; k < bins; k++) {
      this.wre[o + k] = fre[k];
      this.wim[o + k] = fim[k];
    }
  }

  /** Fills fre/fim (size n) from bins 0..n/2 of a real signal's spectrum. */
  private fullSpectrum(re: Float64Array, im: Float64Array): void {
    const n = this.n;
    const fre = this.fre;
    const fim = this.fim;
    for (let k = 0; k <= n / 2; k++) {
      fre[k] = re[k];
      fim[k] = im[k];
    }
    fim[0] = 0;
    fim[n / 2] = 0;
    for (let k = 1; k < n / 2; k++) {
      fre[n - k] = fre[k];
      fim[n - k] = -fim[k];
    }
  }

  /** In-place radix-2 FFT of size n; the inverse is scaled by 1/n. */
  private fft(re: Float64Array, im: Float64Array, inverse: boolean): void {
    const n = this.n;
    const rev = this.rev;
    for (let i = 0; i < n; i++) {
      const j = rev[i];
      if (j > i) {
        let t = re[i];
        re[i] = re[j];
        re[j] = t;
        t = im[i];
        im[i] = im[j];
        im[j] = t;
      }
    }
    const sign = inverse ? 1 : -1;
    for (let size = 2; size <= n; size <<= 1) {
      const half = size >> 1;
      const step = n / size;
      for (let s = 0; s < n; s += size) {
        for (let j = 0; j < half; j++) {
          const wr = this.cos[j * step];
          const wi = sign * this.sin[j * step];
          const a = s + j;
          const c = a + half;
          const tr = re[c] * wr - im[c] * wi;
          const ti = re[c] * wi + im[c] * wr;
          re[c] = re[a] - tr;
          im[c] = im[a] - ti;
          re[a] += tr;
          im[a] += ti;
        }
      }
    }
    if (inverse) {
      for (let i = 0; i < n; i++) {
        re[i] /= n;
        im[i] /= n;
      }
    }
  }
}
