// Tests for the live voice (projects/voicebot-element/src/app/live): the pictures the voice
// service sends (demo-one/docs/protocol.md, "Pictures") become figures the orb can show.
//
// Like test-orb.mjs: bundled with esbuild and tested with Node's own test runner:  npm test
import assert from 'node:assert/strict';
import { mkdirSync } from 'node:fs';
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
      export * from './live/service-address';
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
const {
  LIVE_CAPTION_WORDS,
  figureForCard,
  figureForCards,
  money,
  readFigureSpec,
  serviceAddress,
  sourcesOf,
  sourcesWord,
  spokenCaption,
  webLink,
} = await import(pathToFileURL(bundle).href);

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
