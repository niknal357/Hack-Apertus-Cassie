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
  level = 1;
  stopHandlers = [];
  onQueueIdle() {}
  onStop(fn) {
    this.stopHandlers.push(fn);
  }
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
    for (const fn of this.stopHandlers) fn(); // as the real one: the session ends its talk-over check
  }
  spokenMs() {
    return 0;
  }
  resetSpoken() {}
  duck(level) {
    this.level = level;
  }
  pause() {}
  resume() {}
  setChunkGapMs() {}
}

/** A session in `mode` ('speaker' = phone, 'call' = desktop) with one "Mhm" clip, as after `ready` + `fillers`. */
function session(mode) {
  // (see `speechStart` for the VAD's own start of a segment)
  now += 10_000;
  const playback = new FakePlayback();
  const injector = Injector.create({
    providers: [{ provide: AudioPlaybackService, useValue: playback }, VoiceSessionService],
  });
  const svc = injector.get(VoiceSessionService);
  svc.audioMode.set(mode);
  const sent = [];
  svc.ws = { readyState: 1, send: (raw) => sent.push(JSON.parse(raw)), close() {} };
  svc.fillers = {
    ack: [{ id: 'ack_mhm', text: 'Mhm.', buffer: {} }],
    think: [{ id: 'think_1', text: 'Momänt …', buffer: {} }],
  };
  // The echo detector, calibrated: the test says how many bands only a voice in the room explains.
  svc.detector = { calibrated: () => true, markSuspicion() {}, falseAlarm() {}, describe: () => '' };
  /** The detector's own clock (32 ms), which runs apart from the microphone frames. */
  const detect = (ms, prob, excess) => {
    for (let t = 0; t < ms; t += FRAME_MS) {
      now += FRAME_MS;
      playback.tick();
      svc.trackTalkOver(prob, excess);
    }
  };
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
  /** A message of the server, as it arrives on the socket. */
  const server = (msg) => svc.handleServerRawMessage(JSON.stringify(msg));
  /** The VAD's onSpeechStart of a new segment, as in ensureVad: suspect on a phone while Cassie is audible. */
  const speechStart = () => {
    svc.beginUtterance();
    svc.cleanSpeechFrames = 0;
    svc.framesSinceClean = null;
    svc.segmentSuspect = mode === 'speaker' && playback.quietForMs() < svc.echoMarginMs();
  };
  return { svc, playback, sent, run, of, server, speechStart, detect, frameCount: () => n };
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
  // the server has understood words of it (from the snapshot): the "Mhm" may come (see scheduleAck)
  s.server({ type: 'transcript', turn: 1, text: 'Mini Franchise isch 300' });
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
  assert.deepEqual(s.of('interrupt'), [{ type: 'interrupt', turn: 1, heard: '', spoken_ms: 0, reason: 'merge' }]);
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
  assert.deepEqual(s.of('interrupt'), [{ type: 'interrupt', turn: 1, heard: '', spoken_ms: 0, reason: 'merge' }]);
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
  assert.deepEqual(s.of('interrupt'), [{ type: 'interrupt', turn: 1, heard: '', spoken_ms: 0, reason: 'merge' }]);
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
  assert.deepEqual(s.of('interrupt'), [{ type: 'interrupt', turn: 1, heard: '', spoken_ms: 0, reason: 'merge' }]);
  assert.equal(s.playback.isFillerPlaying(), false, 'the filler stopped');
  s.run(400, SILENCE);
  const merged = s.of('audio').at(-1);
  assert.equal(merged.turn, 2);
  assert.ok(wavFrames(merged.data) > firstFrames + 30);
  assert.ok(wavFrames(merged.data) <= s.frameCount(), 'no frame twice at the seam');
});

// ---- found in review of the first fix

test('phone: a sound too short to be an utterance does not take the committed turn back', async () => {
  const s = session('speaker');
  firstHalf(s);
  await timers(300);
  s.playback.play(300, true); // the "Mhm"
  s.run(1200, SILENCE);
  s.svc.endUtterance(); // the VAD's onSpeechEnd
  s.playback.play(200, true); // a filler the server asked for ("Momänt …") is audible when the caller makes a sound
  s.speechStart();
  assert.equal(s.svc.segmentSuspect, true);
  s.run(200 + 340, SILENCE); // the filler and its echo margin pass
  s.run(7 * FRAME_MS, SPEECH); // 7 frames of clear speech: accepted by the echo guard, but under ~280 ms
  s.run(1200, SILENCE);
  s.svc.endUtterance();
  assert.deepEqual(s.of('interrupt'), [], 'turn 1 is not interrupted: nothing would replace it');
  assert.equal(s.svc.activeTurn, 1, 'turn 1 still waits for its answer');
  s.server({ type: 'say', turn: 1, seq: 0, text: 'Grüezi', audio: null });
  assert.equal(s.playback.enqueued.at(-1).text, 'Grüezi', 'and its answer plays');
});

test('phone: the same sound, going on to ~280 ms and more, is merged then', async () => {
  const s = session('speaker');
  firstHalf(s);
  const firstFrames = wavFrames(s.of('audio')[0].data);
  await timers(300);
  s.playback.play(300, true);
  s.run(1200, SILENCE);
  s.svc.endUtterance();
  s.playback.play(200, true);
  s.speechStart();
  s.run(200 + 340, SILENCE);
  s.run(7 * FRAME_MS, SPEECH);
  assert.deepEqual(s.of('interrupt'), []);
  s.run(3 * FRAME_MS, SPEECH);
  assert.deepEqual(s.of('interrupt'), [{ type: 'interrupt', turn: 1, heard: '', spoken_ms: 0, reason: 'merge' }]);
  // the VAD may still call it a misfire: what was merged goes out all the same
  s.svc.vadMisfire();
  s.run(400, SILENCE);
  const merged = s.of('audio').at(-1);
  assert.equal(merged.turn, 2);
  assert.ok(wavFrames(merged.data) > firstFrames, 'the first half is in it');
});

test('phone: an answer that arrives while the caller goes on under the "Mhm" waits; the question stays whole', async () => {
  const s = session('speaker');
  firstHalf(s);
  const firstFrames = wavFrames(s.of('audio')[0].data);
  await timers(300);
  s.playback.play(500, true); // the "Mhm", 500 ms
  s.run(100, SILENCE);
  const resumedAt = s.frameCount();
  s.run(300, SPEECH); // the caller goes on under the "Mhm"
  const queued = s.playback.enqueued.length;
  s.server({ type: 'say', turn: 1, seq: 0, text: 'Bi 300 Franke Franchise', audio: null });
  s.server({ type: 'done', turn: 1 });
  assert.equal(s.playback.enqueued.length, queued, 'the answer does not start');
  s.run(1500, SPEECH);
  assert.deepEqual(s.of('interrupt'), [{ type: 'interrupt', turn: 1, heard: '', spoken_ms: 0, reason: 'merge' }]);
  assert.equal(s.playback.enqueued.length, queued, 'the answer to half the question is never played');
  s.run(400, SILENCE);
  const merged = s.of('audio').at(-1);
  assert.equal(merged.turn, 2);
  const secondHalf = s.frameCount() - resumedAt;
  assert.ok(wavFrames(merged.data) >= firstFrames + secondHalf, 'both halves are sent');
  await timers(50);
  assert.equal(s.playback.enqueued.length, queued);
});

test('phone: an answer held for a sound that was not the caller going on plays after a short silence', async () => {
  const s = session('speaker');
  firstHalf(s);
  await timers(300);
  s.playback.play(400, true);
  s.run(100, SILENCE);
  s.run(200, SPEECH); // e.g. the echo of the "Mhm": a new, suspect utterance
  const queued = s.playback.enqueued.length;
  s.server({ type: 'say', turn: 1, seq: 0, text: 'Bi 300 Franke Franchise', audio: null });
  assert.equal(s.playback.enqueued.length, queued, 'held at first');
  s.run(400, SILENCE);
  assert.equal(s.playback.enqueued.at(-1).text, 'Bi 300 Franke Franchise', 'then it plays');
  assert.deepEqual(s.of('interrupt'), []);
  assert.equal(s.svc.committedUtterance, null, 'and the answer has begun: no merge after it');
});

test('phone: two frames of speech at the moment the "Mhm" is due: no "Mhm", and the short rest is kept', async () => {
  const s = session('speaker');
  firstHalf(s);
  const firstFrames = wavFrames(s.of('audio')[0].data);
  await timers(200);
  s.run(2 * FRAME_MS, SPEECH); // not yet the ~100 ms of a new utterance
  await timers(80); // ACK_WAIT_MS is over
  assert.equal(s.playback.enqueued.length, 0, 'no acknowledgement into the first syllable');
  s.run(480 - 2 * FRAME_MS, SPEECH); // "… und d Rächnig"
  await timers(150);
  assert.equal(s.playback.enqueued.length, 0);
  assert.deepEqual(s.of('interrupt'), [{ type: 'interrupt', turn: 1, heard: '', spoken_ms: 0, reason: 'merge' }]);
  s.run(400, SILENCE);
  const merged = s.of('audio').at(-1);
  assert.equal(merged.turn, 2);
  assert.ok(wavFrames(merged.data) >= firstFrames + 15, 'both halves are sent');
});

test('phone: silence at the moment the "Mhm" is due after one stray frame: the "Mhm" still plays', async () => {
  const s = session('speaker');
  firstHalf(s);
  await timers(200);
  s.run(FRAME_MS, SPEECH);
  await timers(80);
  s.run(FRAME_MS, SILENCE);
  await timers(120);
  assert.equal(s.playback.enqueued.length, 1, 'the acknowledgement plays a little later');
});

test("phone: a merge does not bring back the echo of the answer before, which the first half's snapshot had cut", async () => {
  const s = session('speaker');
  // the first half begins while the answer before is still audible: 600 ms under it, then the caller alone
  s.playback.play(600, false);
  s.speechStart();
  assert.equal(s.svc.segmentSuspect, true);
  s.run(2500, SPEECH);
  let guard = 0;
  while (s.of('commit').length === 0 && guard++ < 40) s.run(FRAME_MS, SILENCE);
  const first = s.of('audio').at(-1);
  const firstFrames = wavFrames(first.data);
  assert.ok(firstFrames < Math.round(2500 / FRAME_MS) - 3, `the part under the answer was cut off (${firstFrames})`);
  const turn = first.turn;
  const committedAt = s.frameCount();
  s.run(160, SPEECH); // the caller goes on right after the commit
  s.run(1000, SPEECH);
  assert.deepEqual(s.of('interrupt').at(-1), { type: 'interrupt', turn, heard: '', spoken_ms: 0, reason: 'merge' });
  s.run(400, SILENCE);
  const merged = s.of('audio').at(-1);
  assert.equal(merged.turn, turn + 1);
  assert.ok(wavFrames(merged.data) > firstFrames + s.frameCount() - committedAt - 12, 'both halves');
  assert.ok(
    wavFrames(merged.data) <= s.frameCount() - 12,
    `the old answer's echo (~19 frames) stays out: ${wavFrames(merged.data)} of ${s.frameCount()} frames`,
  );
});

// ---- found in review of the second fix

for (const n of [1, 2]) {
  test(`phone: the answer arrives after ${n} frame(s) of the caller going on: it waits, one whole question`, async () => {
    const s = session('speaker');
    firstHalf(s);
    const firstFrames = wavFrames(s.of('audio')[0].data);
    s.run(n * FRAME_MS, SPEECH); // not yet the ~100 ms of a new utterance
    s.server({ type: 'say', turn: 1, seq: 0, text: 'Bi 300 Franke Franchise', audio: null });
    assert.equal(s.playback.enqueued.length, 0, 'the answer does not start');
    s.run(1500, SPEECH);
    assert.deepEqual(s.of('interrupt'), [{ type: 'interrupt', turn: 1, heard: '', spoken_ms: 0, reason: 'merge' }]);
    s.run(400, SILENCE);
    const merged = s.of('audio').at(-1);
    assert.equal(merged.turn, 2);
    assert.ok(wavFrames(merged.data) > firstFrames + 30, 'both halves are sent');
    assert.equal(s.playback.enqueued.length, 0, 'the answer to half the question is never played');
  });
}

test('phone: a talk-over check over the "Mhm" never merges the committed turn with itself, and it ends', async () => {
  const s = session('speaker');
  firstHalf(s);
  await timers(300);
  s.playback.play(3000, true); // a long filler
  s.run(2 * FRAME_MS, SPEECH); // two frames: the utterance is still the committed one
  s.detect(25 * FRAME_MS, SPEECH, 10); // the detector hears a voice: check, then well over 600 ms of it
  assert.deepEqual(s.of('interrupt'), [], 'turn 1 is not taken back: there is no new utterance to carry it');
  assert.equal(s.svc.activeTurn, 1);
  assert.ok(s.svc.committedUtterance, 'and it can still be merged');
  s.detect(15 * FRAME_MS, SILENCE, 0); // the voice stops: the check ends as any other
  assert.equal(s.svc.verify, null, 'the check is over');
  assert.equal(s.playback.level, 1, 'full volume again');
  s.playback.stopAll();
  s.run(FRAME_MS, SILENCE);
  s.server({ type: 'say', turn: 1, seq: 0, text: 'Bi 300 Franke Franchise', audio: null });
  assert.equal(s.playback.enqueued.at(-1).text, 'Bi 300 Franke Franchise');
  s.detect(10 * FRAME_MS, SILENCE, 0);
  assert.deepEqual(s.of('interrupt'), [], 'and the answer is not cut by the old check');
  assert.ok(s.playback.isSpeaking());
});

test('phone: the echo of the "Mhm", a pause, then a cough: the echo does not make the cough an utterance', async () => {
  const s = session('speaker');
  firstHalf(s);
  await timers(300); // the "Mhm" plays (400 ms)
  s.run(384, SPEECH); // its echo, heard as speech: a new, suspect utterance of more than 280 ms
  s.run(480, SILENCE);
  s.run(96, SPEECH); // a cough, after the echo margin: accepted as the caller
  s.run(1200, SILENCE);
  s.svc.endUtterance();
  assert.deepEqual(s.of('interrupt'), [], 'turn 1 is not taken back');
  assert.equal(s.svc.activeTurn, 1);
  assert.equal(s.of('audio').length, 1, 'and nothing else is sent');
});

test('phone: an error of the turn that arrives while its answer waits comes after it; its notice stays', async () => {
  const s = session('speaker');
  firstHalf(s);
  await timers(300);
  s.run(100, SILENCE);
  s.run(200, SPEECH);
  const queued = s.playback.enqueued.length;
  s.server({ type: 'say', turn: 1, seq: 0, text: 'Bi 300 Franke Franchise', audio: null });
  s.server({ type: 'error', turn: 1, code: 'stt_failed', message: 'Bitte nochmal.' });
  assert.equal(s.playback.enqueued.length, queued, 'held');
  assert.equal(s.svc.notice(), null, 'the error waits behind it');
  s.run(400, SILENCE);
  assert.equal(s.playback.enqueued.at(-1).text, 'Bi 300 Franke Franchise', 'the sentence plays');
  assert.deepEqual(s.svc.notice(), { code: 'stt_failed', text: 'Bitte nochmal.' }, 'and the notice is there');
});

test('phone: trouble with the service itself drops an answer that waits', async () => {
  const s = session('speaker');
  firstHalf(s);
  await timers(300);
  s.run(100, SILENCE);
  s.run(200, SPEECH);
  const queued = s.playback.enqueued.length;
  s.server({ type: 'say', turn: 1, seq: 0, text: 'Bi 300 Franke Franchise', audio: null });
  s.server({ type: 'error', turn: null, code: 'busy', message: '' });
  s.run(400, SILENCE);
  assert.equal(s.playback.enqueued.length, queued, 'nothing plays after it');
  assert.equal(s.svc.notice()?.code, 'busy');
});

test('closing the element: no "Mhm" and no waiting answer afterwards', async () => {
  const s = session('speaker');
  firstHalf(s);
  s.svc.ngOnDestroy();
  await timers(300);
  assert.equal(s.playback.enqueued.length, 0, 'the acknowledgement that was due does not play');
  const h = session('speaker');
  firstHalf(h);
  h.run(64, SPEECH);
  h.server({ type: 'say', turn: 1, seq: 0, text: 'Bi 300 Franke Franchise', audio: null });
  assert.ok(h.svc.heldAnswer, 'an answer waits');
  h.svc.ngOnDestroy();
  assert.equal(h.svc.heldAnswer, null);
  assert.equal(h.playback.enqueued.length, 0);
});

test('a new conversation: what the caller said before it is not sent after it', async () => {
  const s = session('speaker');
  firstHalf(s);
  s.run(600, SPEECH); // the caller goes on: turn 1 is taken back, the merged utterance is not sent yet
  assert.equal(s.of('interrupt').length, 1);
  const audio = s.of('audio').length;
  s.svc.resetConversation();
  s.run(1200, SILENCE);
  await timers(300);
  assert.equal(s.of('audio').length, audio, 'the question from before the reset is not sent');
  assert.equal(s.of('commit').length, 1);
  assert.equal(s.svc.committedUtterance, null);
  assert.equal(s.playback.enqueued.length, 0);
});

test('phone: a filler the server asks for does not play while the caller goes on in the moment after the "Mhm"', async () => {
  const s = session('speaker');
  firstHalf(s);
  await timers(300);
  s.playback.play(300, true); // the "Mhm"
  s.run(320, SILENCE); // it has just ended: still inside the echo margin
  s.run(160, SPEECH); // the caller goes on: possible echo for now
  assert.equal(s.svc.segmentSuspect, true);
  const queued = s.playback.enqueued.length;
  s.server({ type: 'filler', turn: 1, kind: 'think' });
  assert.equal(s.playback.enqueued.length, queued, 'no "Momänt …" into their sentence');
});

test('a picture that arrives while the caller goes on waits like the answer', async () => {
  const s = session('speaker');
  firstHalf(s);
  s.run(160, SPEECH);
  s.server({ type: 'ui', turn: 1, replace: true, cards: [{ type: 'info', title: 'Franchise', body: '300' }] });
  assert.deepEqual(s.svc.cards(), [], 'no picture for half the question');
  s.run(1000, SPEECH);
  assert.equal(s.of('interrupt').length, 1);
  s.run(400, SILENCE);
  assert.deepEqual(s.svc.cards(), []);
});

test('a turn the server ends without a sentence gets no "Mhm" and is not put in front of the next question', async () => {
  const s = session('speaker');
  firstHalf(s);
  const firstFrames = wavFrames(s.of('audio')[0].data);
  s.server({ type: 'done', turn: 1 }); // nothing was understood: the turn is over within the 250 ms
  await timers(300);
  assert.equal(s.playback.enqueued.length, 0, 'no acknowledgement for a finished turn');
  s.run(600, SPEECH); // the real question
  assert.deepEqual(s.of('interrupt'), [], 'the finished turn is not taken back');
  s.run(400, SILENCE);
  const next = s.of('audio').at(-1);
  assert.equal(next.turn, 2);
  assert.ok(wavFrames(next.data) < firstFrames, 'and its audio is not sent again');
});

test('phone: a sound taken for a backchannel does not swallow the committed turn when the caller then goes on', async () => {
  const s = session('speaker');
  firstHalf(s);
  const firstFrames = wavFrames(s.of('audio')[0].data);
  await timers(300);
  s.playback.play(1200, true); // a long filler
  s.run(100, SILENCE);
  s.run(400, SPEECH); // a new, suspect utterance of more than 280 ms
  // a talk-over check ends with "some voice, then quiet": a backchannel, the utterance is not a turn
  s.svc.verify = { startedAt: performance.now() - 900, voiceMs: 200, lastVoiceAt: performance.now() - 500, heard: { turn: 1, text: '', spokenMs: 0 } };
  s.svc.updateVerify(false);
  assert.equal(s.svc.utterance.ignored, true);
  s.run(1300, SILENCE); // the filler and its echo margin pass
  s.run(1500, SPEECH); // the caller goes on
  assert.deepEqual(s.of('interrupt'), [{ type: 'interrupt', turn: 1, heard: '', spoken_ms: 0, reason: 'merge' }]);
  s.run(400, SILENCE);
  const merged = s.of('audio').at(-1);
  assert.equal(merged.turn, 2);
  assert.ok(wavFrames(merged.data) > firstFrames + 30, 'the first half is in what is sent');
});
