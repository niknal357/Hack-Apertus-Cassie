// Tests for the live voice's turn-taking on a phone (projects/voicebot-element/src/app/live/voice-session.service.ts):
// the real service, fed one 32 ms microphone frame after the other, with a playback and a socket that only record.
//
// Like test-live.mjs: bundled with esbuild and tested with Node's own test runner:  npm test
import assert from 'node:assert/strict';
import { mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { build } from 'esbuild';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const app = join(root, 'projects/voicebot-element/src/app');
const bundle = join(root, 'dist', 'test', 'turn-taking.mjs');
mkdirSync(dirname(bundle), { recursive: true });
await build({
  stdin: {
    contents: `
      import '@angular/compiler';
      export { Injector } from '@angular/core';
      export { VoiceSessionService } from './live/voice-session.service';
      export { AudioPlaybackService } from './live/audio-playback.service';
    `,
    resolveDir: app,
    loader: 'ts',
  },
  bundle: true,
  format: 'esm',
  platform: 'node',
  outfile: bundle,
  tsconfigRaw: { compilerOptions: { experimentalDecorators: true, useDefineForClassFields: false } },
  logLevel: 'error',
});

// The browser the service expects: a clock the test moves, a page address, an open socket.
let now = 100_000;
performance.now = () => now;
globalThis.location = { search: '', href: 'http://localhost/', reload() {} };
globalThis.WebSocket ??= class {
  static OPEN = 1;
};
console.log = () => undefined; // the service logs every decision

const { Injector, VoiceSessionService, AudioPlaybackService } = await import(pathToFileURL(bundle).href);

const FRAME_MS = 32;
const SPEECH = 0.9;
const SILENCE = 0.02;

/** What the loudspeaker does, as far as the service asks: a clip plays for `ms`, then it has been quiet since. */
class FakePlayback {
  playing = null; // { filler, until }
  endedAt = -1e9;
  stopped = 0;
  enqueued = [];
  onQueueIdle() {}
  onStop() {}
  tick() {
    if (this.playing && now >= this.playing.until) {
      this.endedAt = this.playing.until;
      this.playing = null;
    }
  }
  play(ms, filler) {
    this.playing = { filler, until: now + ms };
  }
  enqueue(item) {
    this.enqueued.push(item);
    this.play(item.ms ?? 400, !!item.filler);
  }
  quietForMs() {
    return this.playing ? 0 : now - this.endedAt;
  }
  outputLatencySec() {
    return 0.04; // echo margin 340 ms
  }
  isFillerPlaying() {
    return !!this.playing?.filler;
  }
  stopFiller() {
    if (this.playing?.filler) this.stopAll();
  }
  isBusy() {
    return !!this.playing;
  }
  isSpeaking() {
    return !!this.playing;
  }
  isPaused() {
    return false;
  }
  hasActiveOrQueued() {
    return !!this.playing;
  }
  stopAll() {
    if (this.playing) this.endedAt = now;
    this.playing = null;
    this.stopped++;
  }
  spokenMs() {
    return 0;
  }
  resetSpoken() {}
  duck() {}
  setChunkGapMs() {}
}

/** A session in `mode` ('speaker' = phone, 'call' = desktop) with one "Mhm" clip, as after `ready` + `fillers`. */
function session(mode) {
  now += 10_000;
  const playback = new FakePlayback();
  const injector = Injector.create({
    providers: [{ provide: AudioPlaybackService, useValue: playback }, VoiceSessionService],
  });
  const svc = injector.get(VoiceSessionService);
  svc.audioMode.set(mode);
  const sent = [];
  svc.ws = { readyState: 1, send: (raw) => sent.push(JSON.parse(raw)) };
  svc.fillers = { ack: [{ id: 'ack_mhm', text: 'Mhm.', buffer: {} }] };
  let n = 0;
  /** One microphone frame, as MicVAD's onFrameProcessed handles it. */
  const frame = (prob) => {
    now += FRAME_MS;
    playback.tick();
    const f = new Float32Array(512).fill(0.01);
    n++;
    svc.preRoll.push(f);
    if (svc.preRoll.length > 10) svc.preRoll.shift();
    if (svc.utterance) svc.addUtteranceFrame(svc.utterance, f);
    svc.trackEchoGuard(prob);
    svc.trackTurnTaking(prob);
  };
  const run = (ms, prob) => {
    for (let t = 0; t < ms; t += FRAME_MS) frame(prob);
  };
  const of = (type) => sent.filter((m) => m.type === type);
  return { svc, playback, sent, run, of, frameCount: () => n };
}

/** How many 32 ms microphone frames a base64 WAV (16 bit, 44 byte header) holds. */
function wavFrames(b64) {
  return (Buffer.from(b64, 'base64').length - 44) / 2 / 512;
}

/** "Mini Franchise isch 300" + the commit after the 550 ms hold. Returns when the commit went out. */
function firstHalf(s) {
  s.svc.beginUtterance(); // the VAD's onSpeechStart, nothing audible
  s.run(1500, SPEECH);
  let guard = 0;
  while (s.of('commit').length === 0 && guard++ < 40) s.run(FRAME_MS, SILENCE);
  assert.equal(s.of('commit').length, 1, 'the pause committed turn 1');
  assert.equal(s.of('commit')[0].turn, 1);
}

async function timers(ms) {
  await new Promise((r) => setTimeout(r, ms));
}

test('phone: the caller goes on while the "Mhm" plays: one utterance with both halves, nothing clipped', async () => {
  const s = session('speaker');
  firstHalf(s);
  const firstFrames = wavFrames(s.of('audio')[0].data);
  await timers(300); // the "Mhm" starts (ACK_WAIT_MS after the commit)
  assert.equal(s.playback.enqueued.length, 1, 'the acknowledgement plays');
  assert.ok(s.playback.isFillerPlaying());
  // 200 ms later, inside the same VAD segment, the caller goes on: "und d Rächnig 1000"
  s.run(200, SILENCE);
  const resumedAt = s.frameCount();
  s.run(1800, SPEECH);
  // the committed turn is taken back with nothing heard: the server then expects it again inside the next turn
  assert.deepEqual(s.of('interrupt'), [{ type: 'interrupt', turn: 1, heard: '', spoken_ms: 0 }]);
  s.run(400, SILENCE); // the next pause: snapshot of the merged utterance
  const merged = s.of('audio').at(-1);
  assert.equal(merged.turn, 2);
  const mergedFrames = wavFrames(merged.data);
  const secondHalf = s.frameCount() - resumedAt;
  assert.ok(
    mergedFrames >= firstFrames + secondHalf,
    `both halves are sent: ${mergedFrames} frames >= ${firstFrames} + ${secondHalf}`,
  );
  assert.ok(mergedFrames <= s.frameCount(), 'and no frame twice');
});

test('phone: the caller goes on right after the commit: no "Mhm" into the sentence, one utterance', async () => {
  const s = session('speaker');
  firstHalf(s);
  const firstFrames = wavFrames(s.of('audio')[0].data);
  s.run(160, SPEECH); // ~100 ms of speech: a new utterance inside the segment, before the "Mhm" was due
  await timers(300);
  assert.equal(s.playback.enqueued.length, 0, 'no acknowledgement while the caller speaks');
  s.run(1000, SPEECH);
  assert.deepEqual(s.of('interrupt'), [{ type: 'interrupt', turn: 1, heard: '', spoken_ms: 0 }]);
  s.run(400, SILENCE);
  const merged = s.of('audio').at(-1);
  assert.equal(merged.turn, 2);
  assert.ok(wavFrames(merged.data) > firstFrames + 30, 'the first half is in it');
  assert.ok(wavFrames(merged.data) <= s.frameCount(), 'and no frame twice');
});

test('phone: a new speech segment that starts during the "Mhm" is merged as well', async () => {
  const s = session('speaker');
  firstHalf(s);
  const firstFrames = wavFrames(s.of('audio')[0].data);
  await timers(300);
  s.playback.play(900, true); // a long filler, still audible when the VAD's segment has ended
  s.run(700, SILENCE);
  s.svc.endUtterance(); // the VAD's onSpeechEnd (1100 ms of silence)
  // the VAD's onSpeechStart, as in ensureVad: suspect, because the filler is audible
  s.svc.beginUtterance();
  s.svc.segmentSuspect = s.playback.quietForMs() < s.svc.echoMarginMs();
  assert.equal(s.svc.segmentSuspect, true);
  s.run(1800, SPEECH);
  assert.deepEqual(s.of('interrupt'), [{ type: 'interrupt', turn: 1, heard: '', spoken_ms: 0 }]);
  s.run(400, SILENCE);
  const merged = s.of('audio').at(-1);
  assert.equal(merged.turn, 2);
  assert.ok(wavFrames(merged.data) > firstFrames + 40, 'the first half and all of the second');
});

test("phone: the echo of Cassie's answer is still rejected, and the answer goes on", async () => {
  const s = session('speaker');
  firstHalf(s);
  await timers(300);
  s.playback.stopAll();
  // the answer's first sentence arrives and plays for 5 s; the microphone hears it as speech
  s.svc.sayTurns.add(1);
  s.svc.committedUtterance = null; // as the `say` handler does
  s.playback.play(5000, false);
  s.run(1300, SILENCE);
  s.svc.endUtterance();
  const before = s.sent.length;
  const stops = s.playback.stopped;
  s.svc.beginUtterance();
  s.svc.segmentSuspect = s.playback.quietForMs() < s.svc.echoMarginMs();
  s.run(1500, SPEECH); // echo while the answer plays
  s.run(1200, SILENCE);
  s.svc.endUtterance();
  const after = s.sent.slice(before).filter((m) => m.type !== 'client_log');
  assert.deepEqual(after, [], 'nothing is sent for our own voice');
  assert.equal(s.playback.stopped, stops, 'the answer was not stopped');
  assert.ok(s.playback.isSpeaking());
});

test('phone: speech that goes on after the answer has ended is a new turn with only that speech', async () => {
  const s = session('speaker');
  firstHalf(s);
  await timers(300);
  s.playback.stopAll();
  s.svc.sayTurns.add(1);
  s.svc.committedUtterance = null;
  s.svc.serverDoneForTurn = true;
  s.playback.play(600, false); // the end of the answer
  s.run(1300, SILENCE);
  s.svc.endUtterance();
  s.playback.play(300, false);
  s.svc.beginUtterance();
  s.svc.segmentSuspect = true; // began while the answer was audible
  s.run(2000, SPEECH); // 300 ms under the answer, then the caller alone
  s.run(400, SILENCE);
  const next = s.of('audio').at(-1);
  assert.equal(next.turn, 2);
  // from where the caller was accepted (answer end + echo margin), with a short lead: not the part under the answer
  const n = wavFrames(next.data);
  assert.ok(n < Math.round(2400 / FRAME_MS) - 15, `the part under the answer is cut off (${n} frames)`);
});

test('desktop (call mode): the caller goes on after the commit, as before: one utterance', async () => {
  const s = session('call');
  firstHalf(s);
  const firstFrames = wavFrames(s.of('audio')[0].data);
  await timers(300);
  assert.ok(s.playback.isFillerPlaying());
  s.run(200, SILENCE);
  s.run(1200, SPEECH);
  assert.deepEqual(s.of('interrupt'), [{ type: 'interrupt', turn: 1, heard: '', spoken_ms: 0 }]);
  assert.equal(s.playback.isFillerPlaying(), false, 'the filler stopped');
  s.run(400, SILENCE);
  const merged = s.of('audio').at(-1);
  assert.equal(merged.turn, 2);
  assert.ok(wavFrames(merged.data) > firstFrames + 30);
  assert.ok(wavFrames(merged.data) <= s.frameCount(), 'no frame twice at the seam');
});
