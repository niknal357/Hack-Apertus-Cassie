// Tests for the live voice (projects/voicebot-element/src/app/live): the pictures the voice
// service sends (demo-one/docs/protocol.md, "Pictures") become figures the orb can show.
//
// Like test-orb.mjs: bundled with esbuild and tested with Node's own test runner:  npm test
import assert from 'node:assert/strict';
import { mkdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { build } from 'esbuild';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const app = join(root, 'projects/voicebot-element/src/app');
const bundle = join(root, 'dist', 'test', 'live.mjs');
mkdirSync(dirname(bundle), { recursive: true });
await build({
  stdin: {
    contents: `
      export * from './live/cards';
      export * from './live/captions';
      export * from './live/word-times';
      export * from './live/service-address';
      export { CONTACT } from './live/contact';
      export { EchoCanceller } from './live/echo-canceller';
      export { echoWords, looksLikeEcho } from './live/echo-text';
      export { echoWorkletSource, ECHO_PROCESSOR } from './live/echo-worklet';
      export {
        appendFrame,
        configMessage,
        MAX_UTTERANCE_FRAMES,
        mergeFrames,
        midAnswer,
        pickFiller,
        reconnectDelayMs,
      } from './live/protocol';
      export { readFigureSpec } from './orb/figures/index';
    `,
    resolveDir: app,
    loader: 'ts',
  },
  bundle: true,
  format: 'esm',
  outfile: bundle,
  logLevel: 'warning',
});
const lib = await import(pathToFileURL(bundle).href);
const {
  CONTACT,
  LIVE_CAPTION_WORDS,
  contactCards,
  owedContact,
  figureForCard,
  figureForCards,
  money,
  readFigureSpec,
  serviceAddress,
  sourcesOf,
  sourcesWord,
  spokenCaption,
  webLink,
  appendFrame,
  configMessage,
  MAX_UTTERANCE_FRAMES,
  mergeFrames,
  midAnswer,
  pickFiller,
  reconnectDelayMs,
} = lib;

// The examples of demo-one/docs/protocol.md.
const COST_SPLIT = {
  type: 'cost_split',
  title: 'Wer zahlt was?',
  total: 1000,
  currency: 'CHF',
  parts: [
    { label: 'Franchise', amount: 300, kind: 'franchise' },
    { label: 'Selbstbehalt 10 %', amount: 70, kind: 'copay' },
    { label: 'CSS übernimmt', amount: 630, kind: 'insurer' },
  ],
  note: 'Du zahlst: CHF 370.00',
};
const PROGRESS = {
  type: 'progress',
  title: 'Dein Stand im Jahr',
  items: [
    { label: 'Franchise', value: 300, max: 300, unit: 'CHF' },
    { label: 'Selbstbehalt (max.)', value: 70, max: 700, unit: 'CHF' },
  ],
};
const LINE_CHART = {
  type: 'line_chart',
  title: 'Welche Franchise lohnt sich?',
  unit: 'CHF',
  x: [0, 300, 2010, 5000],
  series: [
    { label: 'Franchise 300', values: [1540, 1840, 2011, 2310] },
    { label: 'Franchise 2500', values: [0, 300, 2010, 2750] },
  ],
  markers: [{ x: 2010, label: "CHF 2'010" }],
};
const FLOW = {
  type: 'flow',
  title: 'Wer zahlt wann?',
  nodes: [
    { label: 'Franchise', value: 'CHF 300', kind: 'franchise' },
    { label: 'Selbstbehalt', value: '10 %', kind: 'copay' },
    { label: 'CSS', value: '', kind: 'insurer' },
  ],
};
const KEY_FACTS = {
  type: 'key_facts',
  title: 'Selbstbehalt',
  facts: [
    { label: 'Anteil', value: '10 %' },
    { label: 'Maximum pro Jahr', value: 'CHF 700' },
  ],
};
const SOURCES = { type: 'sources', title: 'Quellen', items: [{ title: 'CSS' }, { title: 'BAG' }] };

test('every picture type of the protocol becomes a figure the orb accepts', () => {
  for (const card of [COST_SPLIT, PROGRESS, LINE_CHART, FLOW, KEY_FACTS]) {
    const spec = figureForCard(card);
    assert.ok(spec, `${card.type} has a figure`);
    assert.ok(readFigureSpec(spec), `${card.type}: the orb accepts ${JSON.stringify(spec)}`);
  }
});

test('the bill is split by the amounts of the backend, the insurer held back', () => {
  const spec = figureForCard(COST_SPLIT);
  assert.equal(spec.kind, 'split');
  assert.deepEqual(
    spec.parts.map((part) => [part.value, part.label, part.emphasis]),
    [
      [300, 'CHF 300', 'accent'],
      [70, 'CHF 70', 'accent'],
      [630, 'CHF 630', 'faint'],
    ],
  );
  assert.equal(spec.caption, 'Du zahlst: CHF 370.00');
});

test('a franchise comparison shows where it tips; without that point, no figure', () => {
  assert.deepEqual(figureForCard(LINE_CHART), {
    kind: 'amount',
    text: "CHF 2'010",
    icon: 'statistics',
    caption: 'Welche Franchise lohnt sich?',
  });
  assert.equal(
    figureForCard({ ...LINE_CHART, x_label: 'Gesundheitskosten pro Jahr' }).caption,
    'Gesundheitskosten pro Jahr: Welche Franchise lohnt sich?',
  );
  assert.equal(figureForCard({ ...LINE_CHART, markers: [] }), null);
});

test('the pictures of an explanation: the pictogram a card names, a row without arrows, a handover alone', () => {
  const { figuresForCards, figureSequence, staysAfterwards } = lib;
  const fact = {
    type: 'key_facts',
    icon: 'wallet',
    facts: [{ label: 'Ordinary deductible per year', value: 'CHF 300' }],
  };
  assert.deepEqual(figureForCard(fact), {
    kind: 'amount',
    text: 'CHF 300',
    icon: 'wallet',
    caption: 'Ordinary deductible per year',
  });
  // A pictogram the orb does not have is left out, not guessed.
  assert.equal(figureForCard({ ...fact, icon: 'no-such-picture' }).icon, undefined);
  const models = {
    type: 'flow',
    title: 'First point of contact by model',
    arrows: false,
    nodes: [
      { label: 'Family doctor', value: '', kind: 'other', icon: 'doctor' },
      { label: 'HMO', value: '', kind: 'other', icon: 'clinic' },
      { label: 'Telmed', value: '', kind: 'other', icon: 'phone' },
    ],
  };
  const row = figureForCard(models);
  assert.equal(row.arrows, false);
  assert.deepEqual(
    row.items.map((item) => item.icon),
    ['doctor', 'clinic', 'phone'],
  );
  assert.ok(readFigureSpec(row));

  // All pictures of an answer, in their order; text and sources are none.
  const all = figuresForCards([fact, models, SOURCES]);
  assert.deepEqual(
    all.map((figure) => figure.kind),
    ['amount', 'row'],
  );
  // While the answer is said they come one after the other, and the main picture once more
  // at the end if it is one that stays.
  assert.deepEqual(
    figureSequence(all).map((figure) => figure.kind),
    ['amount', 'row', 'amount'],
  );
  assert.deepEqual(
    figureSequence([all[1], all[0]]).map((figure) => figure.kind),
    ['row', 'amount'],
  );
  assert.deepEqual(figureSequence([all[0]]).length, 1);
  assert.deepEqual(figureSequence([]), []);
  // Afterwards a graph or an amount stays; a pictogram or a row of them gives way to the orb.
  assert.equal(staysAfterwards(all[0]), true);
  assert.equal(staysAfterwards(all[1]), false);
  assert.equal(staysAfterwards({ kind: 'icon', name: 'person' }), false);
  assert.equal(staysAfterwards(figureForCard(COST_SPLIT)), true);
  // Handed on: only who takes over, whatever the answer had shown before; an emergency first.
  const withdrawn = [fact, models, SOURCES, { type: 'handover', reason: 'medical' }];
  assert.deepEqual(
    figuresForCards(withdrawn).map((figure) => [figure.kind, figure.name ?? figure.text]),
    [['icon', 'doctor']],
  );
  assert.deepEqual(
    figuresForCards([...withdrawn, { type: 'handover', reason: 'emergency' }]).map(
      (figure) => figure.text,
    ),
    ['144'],
  );
});

test('the pictures of an answer: each is on for five seconds of speaking, and the main one stays afterwards', () => {
  const { figuresForCards, figureSequence, figureAfterwards, tickFigures } = lib;
  const flow = {
    type: 'flow',
    nodes: [
      { label: 'Franchise', value: '', kind: 'franchise' },
      { label: 'CSS', value: '', kind: 'insurer' },
    ],
  };
  const shown = figureSequence(figuresForCards([COST_SPLIT, PROGRESS, flow]));
  assert.deepEqual(
    shown.map((figure) => figure.kind),
    ['split', 'meter', 'row', 'split'],
  );
  // Speaking time moves it on; the last one stays however long she speaks.
  let clock = { step: 0, shown: 0, of: '' };
  const steps = [];
  for (let at = 0; at < 24000; at += 200) {
    clock = tickFigures(clock, shown, 200, 5000);
    if (steps.at(-1) !== clock.step) steps.push(clock.step);
  }
  assert.deepEqual(steps, [0, 1, 2, 3]);
  assert.equal(clock.step, 3);
  // Just short of five seconds it has not moved; no time passing (she is silent) moves nothing.
  clock = tickFigures({ step: 0, shown: 0, of: '' }, shown, 4900, 5000);
  assert.equal(clock.step, 0);
  assert.equal(tickFigures(clock, shown, 0, 5000).step, 0);
  assert.equal(tickFigures(clock, shown, 200, 5000).step, 1);
  // Wherever the showing had got to, afterwards the main picture is on: the bill's split stays.
  assert.equal(figureAfterwards(shown).kind, 'split');
  // A row or a pictogram as the main picture: the orb comes back.
  assert.equal(figureAfterwards(figuresForCards([flow, PROGRESS])), null);
  assert.equal(figureAfterwards([]), null);

  // Pictures that come later (with their sentences) are shown in their turn, none is left out.
  const [amount, row, cap] = [
    { kind: 'amount', text: '10 %' },
    figuresForCards([flow])[0],
    { kind: 'amount', text: 'CHF 700' },
  ];
  clock = tickFigures({ step: 0, shown: 0, of: '' }, [amount], 12000, 5000);
  assert.equal(clock.step, 0);
  clock = tickFigures(clock, figureSequence([amount, row]), 200, 5000);
  assert.equal(clock.step, 1); // the first one has had its time: the new one now
  clock = tickFigures(clock, figureSequence([amount, row]), 6000, 5000);
  assert.equal(clock.step, 2); // the main picture again
  clock = tickFigures(clock, figureSequence([amount, row, cap]), 200, 5000);
  assert.deepEqual([clock.step, clock.shown], [2, 200]); // the new third one, from the beginning
  assert.equal(tickFigures(clock, figureSequence([amount, row, cap]), 4800, 5000).step, 3);
  assert.deepEqual(tickFigures(clock, [], 200, 5000), { step: 0, shown: 0, of: '' });
});

test('a handover or a pointer to the screen opens CSS contact options; 144 does not', () => {
  const medical = { type: 'handover', reason: 'medical' };
  const person = { type: 'handover', reason: 'user_request' };
  const contact = { type: 'contact' };
  assert.deepEqual(contactCards([SOURCES, medical, person, contact]), [medical, person, contact]);
  assert.deepEqual(contactCards([{ type: 'handover', reason: 'emergency' }, PROGRESS, SOURCES]), []);
  // The same two entries as the myCSS help panel, in every language, each a link that calls.
  for (const texts of Object.values(CONTACT)) {
    assert.deepEqual(
      texts.options.map((option) => option.href),
      ['tel:0844277277', 'tel:+41582777777'],
    );
  }
});

test('a caller who cuts Cassie off still gets the contact options, 144 first after an emergency', () => {
  const person = { type: 'handover', reason: 'user_request' };
  const emergency = { type: 'handover', reason: 'emergency' };
  // A handover owes the sheet; the caller speaking over it does not settle that.
  const owed = owedContact(null, [person], [], false);
  assert.deepEqual(owed, { emergency: false });
  assert.equal(owedContact(owed, [], [person], true), owed);
  // Nothing new and nothing cut off: nothing owed.
  assert.equal(owedContact(null, [], [SOURCES, person], true), null);
  assert.equal(owedContact(null, [], [emergency], false), null);
  // An emergency cut off: its large 144 goes with the next answer, so the sheet shows it.
  assert.deepEqual(owedContact(null, [], [emergency], true), { emergency: true });
  assert.deepEqual(owedContact({ emergency: true }, [person], [], false), { emergency: true });
  for (const texts of Object.values(CONTACT)) assert.equal(texts.emergency.href, 'tel:144');
});

test('text and sources are no figure; the first card with one wins', () => {
  assert.equal(figureForCard(SOURCES), null);
  assert.equal(figureForCard({ type: 'info', body: 'Text' }), null);
  assert.equal(figureForCards([SOURCES, PROGRESS]).kind, 'meter');
  assert.equal(figureForCards([SOURCES]), null);
  assert.deepEqual(sourcesOf([PROGRESS, SOURCES]), [{ name: 'CSS' }, { name: 'BAG' }]);
});

test('an answer that sends its sources again shows the newest list', () => {
  const later = {
    type: 'sources',
    title: 'Quellen',
    items: [
      { title: 'CSS' },
      { title: 'BAG' },
      { title: 'KVG', url: 'https://www.fedlex.admin.ch/eli/cc/1995/1328_1328_1328/de' },
    ],
  };
  assert.deepEqual(
    sourcesOf([SOURCES, PROGRESS, later]).map((source) => source.name),
    ['CSS', 'BAG', 'KVG'],
  );
  assert.equal(sourcesWord([{ type: 'sources', title: 'Sources', items: [] }, later]), 'Quellen');
  // Named twice, first without a page: the page of the second mention is its link.
  const twice = {
    type: 'sources',
    items: [{ title: 'BAG' }, { title: 'BAG', url: 'https://www.bag.admin.ch/de' }],
  };
  assert.deepEqual(sourcesOf([twice]), [{ name: 'BAG', url: 'https://www.bag.admin.ch/de' }]);
});

test('a source is a link to its page where the card gives a web address, else only its name', () => {
  const card = {
    type: 'sources',
    items: [
      { title: 'KVG Art. 64', url: 'https://www.fedlex.admin.ch/eli/cc/1995/1328_1328_1328/de' },
      { title: ' BAG ', url: ' https://www.bag.admin.ch/de/krankenversicherung-wahlfranchisen ' },
      { title: 'BAG', url: 'https://www.bag.admin.ch/other' },
      { title: 'Rechnung', url: 'hackathon/partners/css/synthetic_leistungsabrechnung.pdf' },
      { title: 'Skript', url: 'javascript:alert(1)' },
      { title: '', url: 'https://www.css.ch' },
      { url: 'https://www.css.ch' },
      null,
    ],
  };
  assert.deepEqual(sourcesOf([card]), [
    { name: 'KVG Art. 64', url: 'https://www.fedlex.admin.ch/eli/cc/1995/1328_1328_1328/de' },
    { name: 'BAG', url: 'https://www.bag.admin.ch/de/krankenversicherung-wahlfranchisen' },
    { name: 'Rechnung' },
    { name: 'Skript' },
  ]);
  assert.deepEqual(sourcesOf([]), []);
  // The word before the sources is the card's own, in the language of the conversation.
  assert.equal(sourcesWord([PROGRESS, SOURCES]), 'Quellen');
  assert.equal(sourcesWord([card]), '');
  assert.equal(sourcesWord([{ type: 'sources', title: 'x'.repeat(40), items: [] }]), '');
  assert.equal(sourcesWord([{ type: 'sources', title: 7, items: [] }]), '');
  assert.deepEqual(sourcesOf([{ type: 'sources' }]), []);
  assert.deepEqual(sourcesOf([{ type: 'sources', items: 'BAG' }]), []);
  // Only a web page is a link: no script, no file, no other scheme, nothing that is no address.
  assert.equal(webLink('http://example.ch/a b'), 'http://example.ch/a%20b');
  for (const bad of [
    undefined,
    null,
    7,
    '',
    'www.css.ch',
    '//css.ch',
    '/de/kontakt.html',
    'javascript:alert(1)',
    ' JavaScript:alert(1)',
    'data:text/html,x',
    'file:///etc/hosts',
    'mailto:info@css.ch',
    'https://',
  ]) {
    assert.equal(webLink(bad), undefined, String(bad));
  }
});

test("captions carry the assistant's words only, never what the customer said", () => {
  const words = ['Von', 'Ihrer', 'Rechnung', 'zahlen', 'Sie', 'CHF', '355.'].map((text, at) => ({
    id: at + 1,
    text,
  }));
  const speakingOf = (activeWordId) => ({ resetKey: 4, role: 'assistant', words, activeWordId });
  assert.equal(LIVE_CAPTION_WORDS, 3);
  // Three words at a time, in step with the word being said.
  assert.deepEqual(spokenCaption(speakingOf(1), true), { at: 4000, text: 'Von Ihrer Rechnung' });
  assert.deepEqual(spokenCaption(speakingOf(3), true), { at: 4000, text: 'Von Ihrer Rechnung' });
  assert.deepEqual(spokenCaption(speakingOf(4), true), { at: 4001, text: 'zahlen Sie CHF' });
  assert.deepEqual(spokenCaption(speakingOf(7), true), { at: 4002, text: '355.' });
  // Nothing while the assistant is not speaking, or before its first word.
  assert.equal(spokenCaption(speakingOf(4), false), null);
  assert.equal(spokenCaption(speakingOf(null), true), null);
  assert.equal(
    spokenCaption({ resetKey: 5, role: 'empty', words: [], activeWordId: null }, true),
    null,
  );
  // A state that names the customer, as the service once sent it, shows nothing, whatever it holds.
  for (const speaking of [true, false]) {
    assert.equal(
      spokenCaption(
        {
          resetKey: 6,
          role: 'user',
          userText: 'Meine AHV-Nummer ist 756.9217.0769.85',
          words,
          activeWordId: 2,
        },
        speaking,
      ),
      null,
    );
  }
});

test('broken cards are left out instead of failing', () => {
  assert.equal(figureForCard({ type: 'cost_split', parts: [] }), null);
  assert.equal(
    figureForCard({ type: 'progress', items: [{ label: 'x', value: 1, max: 0 }] }),
    null,
  );
  assert.equal(figureForCard({ type: 'flow', nodes: [{ label: 'one', value: '' }] }), null);
  assert.equal(figureForCard({ type: 'line_chart', x: [], series: [] }), null);
});

test('cards with missing numbers give no figure instead of an error', () => {
  assert.equal(figureForCard({ type: 'progress', items: [{ label: 'x', max: 300 }] }), null);
  assert.equal(figureForCard({ type: 'cost_split', parts: [{ label: 'x' }] }), null);
  assert.equal(figureForCard({ type: 'key_facts', facts: [] }), null);
  assert.equal(figureForCard({ type: 'line_chart', markers: [{ label: 'x' }] }), null);
});

test('amounts are written the Swiss way', () => {
  assert.equal(money(1000), "CHF 1'000");
  assert.equal(money(70), 'CHF 70');
  assert.equal(money(12.5), 'CHF 12.50');
});

// Where the voice service is: the page's own site, or what the host names with `service-url`.
test("the voice service is on the page's own site unless the host names one", () => {
  const web = { protocol: 'https:', host: 'my.css.example', href: 'https://my.css.example/web/' };
  assert.deepEqual(serviceAddress('', web), {
    health: '/api/health',
    socket: 'wss://my.css.example/ws',
    vad: '/assets/vad/',
    onnx: '/assets/onnx/',
  });
  const local = {
    protocol: 'http:',
    host: '127.0.0.1:8787',
    href: 'http://127.0.0.1:8787/element/',
  };
  assert.deepEqual(serviceAddress('  ', local), {
    health: '/api/health',
    socket: 'ws://127.0.0.1:8787/ws',
    vad: '/assets/vad/',
    onnx: '/assets/onnx/',
  });
});

test("inside the app the page is the app's own, so the backend is named", () => {
  const app = {
    protocol: 'capacitor:',
    host: 'localhost',
    href: 'capacitor://localhost/index.html',
  };
  assert.deepEqual(serviceAddress('https://voicebot.css.example', app), {
    health: 'https://voicebot.css.example/api/health',
    socket: 'wss://voicebot.css.example/ws',
    vad: 'https://voicebot.css.example/assets/vad/',
    onnx: 'https://voicebot.css.example/assets/onnx/',
  });
  // behind a path of the gateway, with or without the closing slash
  for (const named of ['https://my.css.example/voicebot/', 'https://my.css.example/voicebot']) {
    assert.deepEqual(serviceAddress(named, app), {
      health: 'https://my.css.example/voicebot/api/health',
      socket: 'wss://my.css.example/voicebot/ws',
      vad: 'https://my.css.example/voicebot/assets/vad/',
      onnx: 'https://my.css.example/voicebot/assets/onnx/',
    });
  }
  assert.equal(serviceAddress('http://10.0.2.2:8787', app).socket, 'ws://10.0.2.2:8787/ws');
});

test("an address that is none falls back to the page's own site", () => {
  const web = { protocol: 'https:', host: 'my.css.example', href: 'https://my.css.example/web/' };
  for (const named of ['javascript:alert(1)', 'ftp://x.example', 'http://']) {
    assert.equal(serviceAddress(named, web).socket, 'wss://my.css.example/ws', named);
  }
  // a path on the page's own site is fine
  assert.deepEqual(serviceAddress('/voicebot', web), {
    health: 'https://my.css.example/voicebot/api/health',
    socket: 'wss://my.css.example/voicebot/ws',
    vad: 'https://my.css.example/voicebot/assets/vad/',
    onnx: 'https://my.css.example/voicebot/assets/onnx/',
  });
});

// A handover (demo-one/backend/bridge.py map_card "handover"): who takes over, as a figure.
const HANDOVER = (reason) => ({ type: 'handover', title: 'Weiter zu einer Person', reason });

test('an emergency shows 144 large, with a phone', () => {
  const spec = figureForCard(HANDOVER('emergency'));
  assert.deepEqual(spec, { kind: 'amount', text: '144', icon: 'phone' });
  assert.ok(readFigureSpec(spec), 'the orb accepts the 144 figure');
});

test("a medical handover shows a doctor, any other a person, with the card's title", () => {
  for (const [reason, icon] of [
    ['medical', 'doctor'],
    ['no_source', 'person'],
    ['account', 'person'],
    ['', 'person'],
    [undefined, 'person'],
  ]) {
    const spec = figureForCard(HANDOVER(reason));
    assert.equal(spec.kind, 'icon', String(reason));
    assert.equal(spec.name, icon, String(reason));
    assert.equal(spec.caption, 'Weiter zu einer Person');
    assert.ok(readFigureSpec(spec), `the orb accepts the ${reason} handover`);
  }
  assert.equal(figureForCard({ type: 'handover', reason: 'medical' }).caption, undefined);
});

test('a handover wins over the picture of the answer it replaces; an emergency over the rest', () => {
  assert.equal(figureForCards([COST_SPLIT, HANDOVER('medical')]).name, 'doctor');
  assert.equal(figureForCards([HANDOVER('medical'), HANDOVER('emergency')]).text, '144');
  assert.equal(figureForCards([PROGRESS, SOURCES]).kind, 'meter');
});

test('a sound between two sentences of an answer is checked, not an instant cut', () => {
  assert.equal(midAnswer(true, true, true), true); // a sentence plays
  assert.equal(midAnswer(false, true, true), true); // the gap: the next sentence is still coming
  assert.equal(midAnswer(false, true, false), false); // the answer is over
  assert.equal(midAnswer(false, false, true), false); // no sentence yet: the caller goes on, cut at once
});

// Reconnecting: 1 s, doubled each try, at most 15 s, spread by 30 % either way.
test('reconnect waits 1 s, 2 s, 4 s, 8 s, then 15 s at most', () => {
  const middle = () => 0.5;
  assert.deepEqual(
    [0, 1, 2, 3, 4, 5, 20].map((n) => reconnectDelayMs(n, middle)),
    [1000, 2000, 4000, 8000, 15000, 15000, 15000],
  );
  assert.equal(
    reconnectDelayMs(0, () => 0),
    700,
  );
  assert.equal(
    reconnectDelayMs(0, () => 1),
    1300,
  );
  assert.equal(
    reconnectDelayMs(3, () => 0),
    5600,
  );
  assert.equal(
    reconnectDelayMs(10, () => 0),
    10500,
  );
  for (let n = 0; n < 50; n++) {
    const ms = reconnectDelayMs(n);
    assert.ok(ms >= 700 && ms <= 15000, `${n}: ${ms}`);
  }
});

test("an utterance stops growing at the server's 60 s of audio", () => {
  assert.ok(MAX_UTTERANCE_FRAMES * 512 <= 60 * 16000, 'the cap fits into 60 s at 16 kHz');
  assert.ok(MAX_UTTERANCE_FRAMES * 512 > 59 * 16000, 'and is close to it');
  const frames = [];
  const frame = new Float32Array(512);
  let added = 0;
  for (let i = 0; i < MAX_UTTERANCE_FRAMES + 50; i++) added += appendFrame(frames, frame) ? 1 : 0;
  assert.equal(frames.length, MAX_UTTERANCE_FRAMES);
  assert.equal(added, MAX_UTTERANCE_FRAMES);
  assert.equal(appendFrame([1, 2, 3], frame, 3), false);
});

test('two utterances merged keep the first 60 s, not the last', () => {
  const merged = mergeFrames(['a1', 'a2', 'a3'], ['b1', 'b2'], 4);
  assert.deepEqual(merged, { frames: ['a1', 'a2', 'a3', 'b1'], full: true });
  assert.deepEqual(mergeFrames(['a1'], ['b1'], 4), { frames: ['a1', 'b1'], full: false });
  assert.deepEqual(mergeFrames(['a1', 'a2'], ['b1', 'b2'], 4), {
    frames: ['a1', 'a2', 'b1', 'b2'],
    full: false,
  });
  const long = Array.from({ length: MAX_UTTERANCE_FRAMES }, (_, i) => i);
  const all = mergeFrames(long, ['later']);
  assert.equal(all.frames.length, MAX_UTTERANCE_FRAMES);
  assert.equal(all.frames[0], 0, 'the beginning of the question stays');
  assert.ok(all.full);
});

test('two utterances merged: frames both hold (the pre-roll of the later one) are taken once', () => {
  const [a, b, c, d] = [0, 1, 2, 3].map(() => new Float32Array(512));
  const merged = mergeFrames([a, b, c], [b, c, d]);
  assert.deepEqual(merged.frames, [a, b, c, d]);
  assert.equal(merged.full, false);
  // equal sound in different frames is not the same frame: silence must not be cut out
  assert.equal(mergeFrames([a], [new Float32Array(512)]).frames.length, 2);
});

test('config sends the model only when chosen here', () => {
  assert.deepEqual(configMessage({}), { type: 'config', playback: true }); // it reports playback itself
  assert.deepEqual(configMessage({ engine: 'harness', dialect: 'zh' }), {
    type: 'config',
    playback: true,
    engine: 'harness',
    dialect: 'zh',
  });
  assert.deepEqual(configMessage({ mode: 'apertus', profile: 'lea' }), {
    type: 'config',
    playback: true,
    mode: 'apertus',
    profile_token: 'lea',
  });
});

test('a filler kind with one clip ("Mhm") gives that clip every time', () => {
  const mhm = { id: 'ack_mhm' };
  let recent = [];
  for (let i = 0; i < 5; i++) {
    const clip = pickFiller([mhm], recent);
    assert.equal(clip, mhm);
    recent = [...recent.filter((id) => id !== clip.id), clip.id].slice(-3);
  }
  assert.equal(pickFiller([], []), null);
  const two = [{ id: 'a' }, { id: 'b' }];
  assert.equal(pickFiller(two, ['a']).id, 'b');
  assert.equal(pickFiller(two, ['b', 'a']).id, 'b', 'all used: the one used longest ago');
});

// A clip at 16 kHz: silence, then a tone for each [from, to] in seconds.
function clip(seconds, voiced) {
  const rate = 16000;
  const samples = new Float32Array(Math.round(seconds * rate));
  for (const [from, to] of voiced) {
    for (let i = Math.round(from * rate); i < Math.round(to * rate); i++) {
      samples[i] = 0.4 * Math.sin((2 * Math.PI * 180 * i) / rate);
    }
  }
  return { samples, rate };
}

test('the voice is found in a clip: where it starts and stops, and where it pauses', () => {
  const { findSpeech } = lib;
  const { samples, rate } = clip(3, [
    [0.3, 1.2],
    [1.6, 2.5],
  ]);
  const speech = findSpeech(samples, rate);
  assert.ok(Math.abs(speech.from - 0.3) < 0.03 && Math.abs(speech.to - 2.5) < 0.03);
  assert.equal(speech.pauses.length, 1);
  assert.ok(
    Math.abs(speech.pauses[0].from - 1.2) < 0.03 && Math.abs(speech.pauses[0].to - 1.6) < 0.03,
  );
  // A short gap is part of speaking, not a pause; a clip without sound has no voice.
  assert.equal(
    findSpeech(
      clip(2, [
        [0.1, 0.9],
        [1.0, 1.8],
      ]).samples,
      rate,
    ).pauses.length,
    0,
  );
  assert.equal(findSpeech(new Float32Array(16000), rate), null);
});

test('captions keep step with the voice: no word during the silence, phrases at the pauses', () => {
  const { findSpeech, wordTimes, wordAt } = lib;
  const words = 'Der Selbstbehalt ist 10 Prozent, höchstens 700 Franken pro Jahr.'.split(' ');
  // The voice starts after 0.4 s, pauses at the comma from 1.6 to 2.1 s and ends at 3.6 s of 4 s.
  const { samples, rate } = clip(4, [
    [0.4, 1.6],
    [2.1, 3.6],
  ]);
  const times = wordTimes(words, 4, findSpeech(samples, rate));
  assert.equal(times.length, words.length);
  // The first word waits for the voice (shown a touch early), and the times only go forward.
  assert.ok(times[0] >= 300 && times[0] <= 420);
  for (let i = 1; i < times.length; i++) assert.ok(times[i] > times[i - 1]);
  // "höchstens" comes after the pause, the word before it before the pause.
  const after = words.indexOf('höchstens');
  assert.ok(times[after] >= 2000 && times[after] <= 2110);
  assert.ok(times[after - 1] < 1600);
  // The last word starts before the voice ends, not at the end of the clip.
  assert.ok(times.at(-1) < 3600);
  // A number takes longer to say than its two or three digits are wide.
  assert.ok(times[4] - times[3] > times[1] - times[0]);
  // Which word is being said at a moment.
  assert.equal(wordAt(times, 0), -1);
  assert.equal(wordAt(times, times[2] + 1), 2);
  assert.equal(wordAt(times, 99999), words.length - 1);
});

test('captions without a readable sound, or with pauses that do not fit the text, share the time', () => {
  const { wordTimes, spokenLength } = lib;
  const words = ['Guten', 'Tag,', 'wie', 'geht', 'es?'];
  const plain = wordTimes(words, 2);
  assert.equal(plain[0], 0);
  assert.ok(plain.at(-1) < 2000);
  // One long pause in the middle of the first phrase is not the comma's: the words share the voice's time.
  const odd = wordTimes(words, 3, { from: 0, to: 3, pauses: [{ from: 0.05, to: 0.4 }] });
  for (let i = 1; i < odd.length; i++) assert.ok(odd[i] > odd[i - 1]);
  assert.ok(odd[2] > 600);
  assert.deepEqual(wordTimes([], 2), []);
  // Letters count, digits and spelled-out capitals count for more.
  assert.ok(spokenLength('700') > spokenLength('Jahr'));
  assert.ok(spokenLength('CSS') > spokenLength('Css'));
});

// ------------------------------------------------------------------ echo canceller (live/echo-canceller.ts)
// Real voices: two recordings of the repository's question set (data/, 16 kHz PCM) play Cassie and the caller.
// The room is simulated (seeded), so the numbers repeat.

function seeded(seed) {
  let s = seed >>> 0;
  return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
}

/** A 16 kHz mono PCM WAV of data/ as floats, scaled to `level` peak. */
function recording(name, level = 0.3) {
  const buf = readFileSync(join(root, '..', '..', 'data', name));
  let pos = 12;
  while (buf.toString('ascii', pos, pos + 4) !== 'data') pos += 8 + buf.readUInt32LE(pos + 4);
  const n = buf.readUInt32LE(pos + 4) / 2;
  const out = new Float32Array(n);
  let peak = 1e-9;
  for (let i = 0; i < n; i++) {
    out[i] = buf.readInt16LE(pos + 8 + 2 * i) / 32768;
    peak = Math.max(peak, Math.abs(out[i]));
  }
  for (let i = 0; i < n; i++) out[i] *= level / peak;
  return out;
}

/** What the microphone hears of `ref`: delayed, through a small room, a distorting loudspeaker, plus noise. */
function room(ref, fs, { delayMs, gain = 2, drive = 3, seed = 7 }) {
  const r = seeded(seed);
  const taps = [[0, 1]];
  const tail = Math.round(0.25 * fs);
  for (let i = 1; i < tail; i += 1 + Math.floor(r() * 60)) {
    taps.push([i, (r() * 2 - 1) * 0.35 * Math.exp((-6.9 * i) / tail)]);
  }
  const d = Math.round((delayMs / 1000) * fs);
  const out = new Float32Array(ref.length);
  for (let n = 0; n < ref.length; n++) {
    let acc = 0;
    for (const [i, h] of taps) {
      const k = n - d - i;
      if (k >= 0) acc += h * (Math.tanh(drive * ref[k]) / drive);
    }
    out[n] = gain * acc + 1e-4 * (r() * 2 - 1);
  }
  return out;
}

function run(ec, mic, ref) {
  const b = ec.blockSize;
  const out = new Float32Array(mic.length);
  const o = new Float32Array(b);
  for (let s = 0; s + b <= mic.length; s += b) {
    ec.process(mic.subarray(s, s + b), ref.subarray(s, s + b), o);
    out.set(o, s);
  }
  return out;
}

const power = (a, from, to) => {
  let p = 0;
  for (let i = from; i < to; i++) p += a[i] * a[i];
  return p / (to - from);
};
const dB = (x) => 10 * Math.log10(x + 1e-20);

test('the echo canceller finds the delay and removes most of her voice from the microphone', () => {
  const { EchoCanceller } = lib;
  const fs = 16000; // the recordings' rate; the browser runs it at 44.1 or 48 kHz
  const ref = recording('01_basel_frage01.wav');
  for (const delayMs of [30, 60, 120, 250]) {
    const mic = room(ref, fs, { delayMs });
    const ec = new EchoCanceller(fs);
    assert.equal(ec.calibrated(), false);
    const out = run(ec, mic, ref);
    // the page re-learns the talk-over detector on this signal (echoCancellerCalibrated)
    assert.equal(ec.calibrated(), true, `${delayMs} ms: suppressor not calibrated`);
    const late = [Math.round(8 * fs), ref.length - ec.blockSize];
    const reduction = dB(power(mic, ...late)) - dB(power(out, ...late));
    assert.ok(reduction > 20, `${delayMs} ms: echo only ${reduction.toFixed(1)} dB down`);
    // the delay it applies is a little short of the real one, never longer (the filter covers the rest)
    const applied = (ec.delaySamples() / fs) * 1000;
    assert.ok(applied <= delayMs + 1 && applied >= delayMs - 60, `${delayMs} ms: applied ${applied} ms`);
    assert.equal(ec.stats().trained, true);
  }
});

test('the caller talking over her stays in the microphone', () => {
  const { EchoCanceller } = lib;
  const fs = 16000;
  const ref = recording('01_basel_frage01.wav');
  const echo = room(ref, fs, { delayMs: 120 });
  const caller = recording('05_bern_frage05.wav', 0.1).subarray(Math.round(2 * fs), Math.round(3.5 * fs));
  const at = Math.round(9 * fs);
  const mic = echo.slice();
  for (let i = 0; i < caller.length; i++) mic[at + i] += caller[i];
  const out = run(new EchoCanceller(fs), mic, ref);
  // how much of the caller is in the output (projection on the caller's signal, one block late)
  const lag = new EchoCanceller(fs).blockSize;
  let sxy = 0;
  let sxx = 0;
  for (let i = 0; i < caller.length; i++) {
    sxy += caller[i] * out[at + i + lag];
    sxx += caller[i] * caller[i];
  }
  const kept = dB((sxy / sxx) ** 2);
  assert.ok(kept > -8, `caller kept at ${kept.toFixed(1)} dB`);
  // and what is not the caller is far below the echo it replaces
  const echoLevel = dB(power(echo, at, at + caller.length));
  const residual = dB(power(out, at + lag, at + lag + caller.length) - (sxy / sxx) ** 2 * (sxx / caller.length));
  assert.ok(echoLevel - residual > 15, `residual ${residual.toFixed(1)} dB vs echo ${echoLevel.toFixed(1)} dB`);
});

test('before it has heard her, the canceller assumes her echo is loud (nothing gets through)', () => {
  const { EchoCanceller } = lib;
  const fs = 16000;
  const ref = recording('01_basel_frage01.wav').subarray(0, Math.round(1.5 * fs));
  const mic = room(ref, fs, { delayMs: 40 });
  const out = run(new EchoCanceller(fs), mic, ref);
  const span = [Math.round(0.3 * fs), Math.round(1.4 * fs)];
  assert.ok(dB(power(mic, ...span)) - dB(power(out, ...span)) > 10);
});

test('the echo canceller passes the microphone unchanged while she is silent', () => {
  const { EchoCanceller } = lib;
  const fs = 16000;
  const caller = recording('05_bern_frage05.wav', 0.1).slice(0, Math.round(3 * fs));
  const out = run(new EchoCanceller(fs), caller, new Float32Array(caller.length));
  const b = new EchoCanceller(fs).blockSize;
  const span = [b * 4, caller.length - 2 * b];
  let err = 0;
  for (let i = span[0]; i < span[1]; i++) err += (out[i + b] - caller[i]) ** 2;
  assert.ok(dB(err / (span[1] - span[0])) - dB(power(caller, ...span)) < -40);
});

test('the worklet source is self-contained and registers the processor', () => {
  const { echoWorkletSource, ECHO_PROCESSOR } = lib;
  const registered = {};
  class AudioWorkletProcessor {
    constructor() {
      this.port = { postMessage() {}, onmessage: null };
    }
  }
  const factory = new Function(
    'AudioWorkletProcessor',
    'registerProcessor',
    'sampleRate',
    echoWorkletSource(),
  );
  factory(AudioWorkletProcessor, (name, cls) => (registered[name] = cls), 48000);
  const Processor = registered[ECHO_PROCESSOR];
  assert.ok(Processor);
  const p = new Processor();
  const mic = new Float32Array(128).fill(0.01);
  const out = new Float32Array(128);
  for (let i = 0; i < 8; i++) assert.equal(p.process([[mic], [new Float32Array(128)]], [[out]]), true);
  assert.ok(out.some((v) => v !== 0), 'the microphone comes out, one block late');
  assert.equal(p.process([[], []], [[out]]), true, 'no input yet (not connected): no failure');
});

test('the caller\'s words are taken for her echo only when they are mostly her recent words', () => {
  const { looksLikeEcho } = lib;
  const said = [
    'Die Franchise ist der Betrag, den Sie jedes Jahr selbst bezahlen, bevor die Versicherung zahlt.',
    'D Franchise isch dr Betrag, wo Sie jedes Jahr sälber zahle.',
    'Okay.',
  ];
  assert.equal(looksLikeEcho('den Sie jedes Jahr selbst bezahlen bevor', said), true);
  assert.equal(looksLikeEcho('Franchise Betrag jedes Jahr', said), true);
  // the caller, even when they use her words
  assert.equal(looksLikeEcho('Nein, ich meine die Franchise für meine Tochter', said), false);
  assert.equal(looksLikeEcho('Stopp', said), false);
  assert.equal(looksLikeEcho('Franchise?', said), false, 'too short to be taken for echo');
  assert.equal(looksLikeEcho('Wie hoch ist der Selbstbehalt im Spital', said), false);
  assert.equal(looksLikeEcho('anything at all', []), false);
  // her words in another order: the caller asking back, not her echo
  const short = ['Die Franchise beträgt 300 Franken.'];
  assert.equal(looksLikeEcho('Franchise beträgt dreihundert Franken', short), false, 'a different word in the middle');
  assert.equal(looksLikeEcho('Die Franchise beträgt 300 Franken', short), true);
  assert.equal(looksLikeEcho('Beträgt die Franchise wirklich 300 Franken?', short), false);
});
