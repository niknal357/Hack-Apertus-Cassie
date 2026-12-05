import { EchoCanceller } from './echo-canceller';

/** Name the processor is registered under. */
export const ECHO_PROCESSOR = 'cassie-echo-canceller';

/**
 * The AudioWorklet module that runs EchoCanceller: input 0 = microphone, input 1 = what is sent to the
 * loudspeaker (the playback service's output tap), output = the microphone without the echo.
 * The worklet's source is built from the class itself, so the element stays one file (no worklet file to host).
 * A render quantum is 128 samples; the canceller works on blocks of blockSize, so the output is one block late.
 * Messages to the page: `{ calibrated: true }` once, when the canceller has learned her echo; stats on request.
 */
export function echoWorkletSource(): string {
  return `
const EchoCanceller = (${EchoCanceller.toString()});
class CassieEchoProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.ec = new EchoCanceller(sampleRate);
    const b = this.ec.blockSize;
    this.mic = new Float32Array(b);
    this.ref = new Float32Array(b);
    this.out = new Float32Array(b);
    this.ready = new Float32Array(b);
    this.fill = 0;
    this.busyMs = 0;
    this.toldCalibrated = false;
    this.port.onmessage = (e) => {
      if (e.data === 'stats') {
        this.port.postMessage(Object.assign(this.ec.stats(), { busyMs: Math.round(this.busyMs * 10) / 10 }));
        this.busyMs = 0;
      }
    };
  }
  process(inputs, outputs) {
    const micIn = inputs[0] && inputs[0][0];
    const refIn = inputs[1] && inputs[1][0];
    const out = outputs[0] && outputs[0][0];
    const q = out ? out.length : 128;
    const b = this.ec.blockSize;
    for (let i = 0; i < q; i++) {
      // a sample that is not a number (a broken driver) would spoil the filters for good: silence instead
      const m = micIn ? micIn[i] : 0;
      const r = refIn ? refIn[i] : 0;
      this.mic[this.fill] = Number.isFinite(m) ? m : 0;
      this.ref[this.fill] = Number.isFinite(r) ? r : 0;
      if (out) {
        out[i] = this.ready[this.fill];
      }
      if (++this.fill === b) {
        this.fill = 0;
        const t0 = Date.now();
        this.ec.process(this.mic, this.ref, this.out);
        this.busyMs += Date.now() - t0;
        this.ready.set(this.out);
        if (!this.toldCalibrated && this.ec.calibrated()) {
          this.toldCalibrated = true;
          this.port.postMessage({ calibrated: true });
        }
      }
    }
    return true;
  }
}
registerProcessor('${ECHO_PROCESSOR}', CassieEchoProcessor);
`;
}

const loaded = new WeakMap<BaseAudioContext, Promise<void>>();

/** Loads the worklet module into `ctx` once. */
export function loadEchoWorklet(ctx: BaseAudioContext): Promise<void> {
  let p = loaded.get(ctx);
  if (!p) {
    const url = URL.createObjectURL(new Blob([echoWorkletSource()], { type: 'text/javascript' }));
    p = ctx.audioWorklet.addModule(url).finally(() => URL.revokeObjectURL(url));
    loaded.set(ctx, p);
    p.catch(() => loaded.delete(ctx));
  }
  return p;
}
