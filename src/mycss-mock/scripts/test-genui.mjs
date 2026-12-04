// Tests for the generative UI of the voice assistant (projects/voicebot-element/src/app/genui):
// the sums, the spoken numbers, the UIDL reader, the conversation, the figures it shows,
// the paced captions (speech/paced.ts) and the client of the assistant backend.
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
const bundle = join(root, 'dist', 'test', 'genui.mjs');
mkdirSync(dirname(bundle), { recursive: true });
await build({
  stdin: {
    contents: `
      export * from './genui/index';
      export * from './speech/paced';
      export * from './speech/live-voice';
      export { readFigureSpec, figureFromCue, LIMITS } from './orb/figures/index';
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
  CAP,
  GenUi,
  LANGS,
  LIMITS,
  SOURCES,
  SOURCE_LINKS,
  STEP_SECONDS,
  TEXTS,
  askStep,
  billScene,
  caseScene,
  collect,
  digitize,
  factorsScene,
  figureFromCue,
  guessLang,
  handoverStep,
  httpAssistant,
  lastingStep,
  money,
  num,
  numbersIn,
  pacedLine,
  parseUidl,
  plain,
  readFigureSpec,
  splitBill,
  timelineScene,
  said,
  timedLine,
  readSpoken,
  fitting,
  twoSentences,
  wordNumber,
  yearScene,
  yearSoFar,
} = lib;

const showcase = join(root, 'site', 'showcase');
const RECORDED = JSON.parse(readFileSync(join(showcase, 'recorded.json'), 'utf8')).replies;
const REEL = JSON.parse(readFileSync(join(showcase, 'reel.json'), 'utf8'));

// ---------------------------------------------------------------- helpers

/** Every text in a cue, wherever it stands. */
function textsOf(value, out = []) {
  if (typeof value === 'string') out.push(value);
  else if (Array.isArray(value)) for (const entry of value) textsOf(entry, out);
  else if (value && typeof value === 'object')
    for (const [key, entry] of Object.entries(value)) if (key !== 'kind') textsOf(entry, out);
  return out;
}

/** Every step of a scene is a valid cue as written: nothing cut, dropped or changed, and it can be drawn. */
function assertDrawable(scene, where) {
  assert.ok(Array.isArray(scene), where);
  for (const step of scene) {
    const spec = readFigureSpec(step.cue);
    assert.ok(spec, `${where}: ${step.name} ${JSON.stringify(step.cue)}`);
    for (const text of textsOf(spec)) assert.ok(!text.endsWith('…'), `${where}: cut "${text}"`);
    assert.deepEqual(spec, step.cue, `${where}: ${step.name}`);
    assert.ok(figureFromCue(step.cue), `${where}: ${step.name} draws nothing`);
  }
}

const names = (scene) => (scene ?? []).map((step) => step.name);
/** The amounts a text names in francs: "CHF 1’000" is 1000. */
const francs = (text) =>
  numbersIn(text ?? '')
    .filter((found) => /CHF\s*$/.test(text.slice(0, found.at)))
    .map((found) => found.value);

/** Asks as the page does: a short reply is read here, anything else goes to the (recorded) model. */
function hear(genui, said, answer, panel) {
  const local = genui.fromReply(said);
  if (local) return local;
  return genui.fromModel(genui.request(said), answer ?? '', panel ?? '');
}

function recordedTurn(genui, said) {
  const local = genui.fromReply(said);
  if (local) return local;
  const reply = RECORDED[said];
  assert.ok(reply, `no recorded reply for "${said}"`);
  return genui.fromModel(genui.request(said), reply.answer, reply.panel);
}

/** A tree in short: only what is set. */
function brief(node) {
  const out = { name: node.name };
  if (node.label !== null) out.label = node.label;
  if (Object.keys(node.props).length) out.props = node.props;
  if (node.ids.length) out.ids = node.ids;
  if (node.words.length) out.words = node.words;
  if (node.children.length) out.children = node.children.map(brief);
  return out;
}
const tree = (text) => brief(parseUidl(text)).children ?? [];

// ---------------------------------------------------------------- maths

test('maths: one bill, the worked examples', () => {
  const check = (numbers, expected) => {
    const split = splitBill(numbers);
    for (const [key, value] of Object.entries(expected))
      assert.equal(split[key], value, `${JSON.stringify(numbers)} ${key}`);
    // The two sides always add up to the bill.
    assert.equal(split.you + split.insurer, split.bill);
    assert.equal(split.deductible + split.rest, split.bill);
  };
  check(
    { bill: 1000, franchise: 300 },
    { deductible: 300, rest: 700, copayment: 70, you: 370, insurer: 630, capped: false },
  );
  check({ bill: 650, franchise: 300 }, { you: 335, insurer: 315 });
  check({ bill: 850, franchise: 300 }, { you: 355, insurer: 495, copayment: 55 });
  check({ bill: 850, franchise: 300, used: 200 }, { deductible: 100, you: 175, insurer: 675 });
  // All in the deductible.
  check({ bill: 200, franchise: 300 }, { deductible: 200, rest: 0, you: 200, insurer: 0 });
  check({ bill: 300, franchise: 300 }, { you: 300, insurer: 0 });
  // The deductible already used up, or more said to be paid than it holds.
  check({ bill: 1000, franchise: 300, used: 300 }, { deductible: 0, you: 100, insurer: 900 });
  check({ bill: 1000, franchise: 300, used: 5000 }, { used: 300, deductible: 0, you: 100 });
  check({ bill: 1000, franchise: 300, used: -50 }, { used: 0, you: 370 });
  // The yearly limit of the co-payment.
  check(
    { bill: 12000, franchise: 2500 },
    { deductible: 2500, rest: 9500, copayment: CAP, you: 3200, insurer: 8800, capped: true },
  );
  check({ bill: 7300, franchise: 300 }, { copayment: 700, capped: false });
  check({ bill: 500, franchise: 0 }, { deductible: 0, copayment: 50, you: 50 });
  check({ bill: 12.5, franchise: 0 }, { copayment: 1.25, insurer: 11.25 });
  // Nothing to work out.
  for (const numbers of [
    {},
    { bill: 1000 },
    { franchise: 300 },
    { bill: 0, franchise: 300 },
    { bill: -100, franchise: 300 },
    { bill: 1000, franchise: -1 },
    { bill: NaN, franchise: 300 },
  ])
    assert.equal(splitBill(numbers), null, JSON.stringify(numbers));
});

test('maths: the year so far', () => {
  const year = yearSoFar({ franchise: 300, spent: 4200 });
  assert.deepEqual(year, {
    franchise: 300,
    spent: 4200,
    deductible: 300,
    copayment: 390,
    paid: 690,
    left: 310,
    freeFrom: 7300,
  });
  const small = yearSoFar({ franchise: 1500, spent: 400 });
  assert.equal(small.paid, 400);
  assert.equal(small.left, 1800);
  const full = yearSoFar({ franchise: 2500, spent: 20000 });
  assert.equal(full.copayment, 700);
  assert.equal(full.left, 0);
  assert.equal(yearSoFar({ franchise: 0, spent: 0 }).left, 700);
  for (const numbers of [
    {},
    { franchise: 300 },
    { spent: 100 },
    { franchise: -1, spent: 0 },
    { franchise: 300, spent: -1 },
  ])
    assert.equal(yearSoFar(numbers), null, JSON.stringify(numbers));
});

test('maths: amounts as people and models write them', () => {
  const cases = {
    1000: 1000,
    1000: 1000,
    "1'000": 1000,
    '1’000': 1000,
    '1 000': 1000,
    'CHF 1000': 1000,
    chf1000: 1000,
    'Fr. 300': 300,
    'fr 300': 300,
    'sFr. 300': 300,
    'SFr 300': 300,
    '1500.-': 1500,
    '1500.–': 1500,
    'CHF 1’500.–': 1500,
    '12,50': 12.5,
    '12.50': 12.5,
    '12,5': 12.5,
    '-5': -5,
    0: 0,
    0: 0,
    9999999: 9999999,
  };
  for (const [written, value] of Object.entries(cases)) assert.equal(num(written), value, written);
  for (const bad of [
    undefined,
    null,
    '',
    'abc',
    '1,500',
    '1.2.3',
    '1e3',
    'NaN',
    'Infinity',
    '10000000',
    '300 Franken',
    'x'.repeat(5000),
  ])
    assert.equal(num(bad), undefined, String(bad).slice(0, 20));
});

test('maths: amounts as they are written back', () => {
  assert.equal(plain(1000), '1’000');
  assert.equal(plain(12.5), '12.50');
  assert.equal(plain(0), '0');
  assert.equal(plain(999), '999');
  assert.equal(plain(1234567.891), '1’234’567.89');
  assert.equal(plain(0.004), '0');
  assert.equal(money(300), 'CHF 300');
  assert.equal(money(99999.95), 'CHF 99’999.95');
  assert.equal(money(9999999), 'CHF 9’999’999');
});

// ---------------------------------------------------------------- spoken numbers

test('spoken numbers: in German, Swiss German, French, Italian and English', () => {
  const cases = {
    // From the comments of the original demo and its prompt.
    drühundert: 300,
    'füfzäh hundert': 1500,
    'zwöituusig füfhundert': 2500,
    'deux mille': 2000,
    'mille due': 1002,
    zwöihundert: 200,
    füfhundert: 500,
    drüütuusig: 3000,
    // The voice of the showcase.
    achthundertfüfzg: 850,
    füfefüfzg: 55,
    vierhundertfüfenünzg: 495,
    drühundertfüfefüfzg: 355,
    drüütuusigzweihundert: 3200,
    sächshundertfüfesibezg: 675,
    drühundertnünzg: 390,
    drühundertzäh: 310,
    sibehundert: 700,
    tuusig: 1000,
    hundert: 100,
    // German.
    dreihundert: 300,
    'drei hundert': 300,
    dreihundertfünfzig: 350,
    'zweihundert und fünfzig': 250,
    zweiundzwanzig: 22,
    eintausendfünfhundert: 1500,
    'zwei tausend fünf hundert': 2500,
    zwanzig: 20,
    neunzig: 90,
    // French.
    'deux cents': 200,
    'trois cents cinquante': 350,
    'vingt et un': 21,
    'mille cinq cents': 1500,
    cinquante: 50,
    // Italian: "cento" is read before "cent".
    trecento: 300,
    duecento: 200,
    cinquecento: 500,
    milleduecento: 1200,
    'due mila': 2000,
    // English.
    'two hundred': 200,
    'one hundred and fifty': 150,
    'twenty one': 21,
    'three thousand': 3000,
    'fifteen hundred': 1500,
  };
  for (const [words, value] of Object.entries(cases)) assert.equal(wordNumber(words), value, words);
});

test('spoken numbers: words that are not numbers stay words', () => {
  // A lone small number word is too often an article or a pronoun.
  for (const word of [
    'ein',
    'eins',
    'eine',
    'une',
    'un',
    'uno',
    'one',
    'elf',
    'zwei',
    'zäh',
    'drei',
  ])
    assert.equal(wordNumber(word), null, word);
  // Words that only begin like a number word.
  for (const word of [
    'einfach',
    'dreieck',
    'achtung',
    'september',
    'center',
    'tender',
    'treno',
    'tree',
    'zwanzigste',
    'often',
    'anderi',
    'selbstbehalt',
    'zerscht',
    'termin',
    'cassie',
    'e',
    'und',
    'and',
    '',
  ])
    assert.equal(wordNumber(word), null, word);
});

test('spoken numbers: a text gets digits, the longest run of words at a time', () => {
  assert.equal(digitize('drühundert'), '300');
  assert.equal(
    digitize('mini fran schise isch drühundert franke und ich ha e arztrechnig vo tuusig franke'),
    'mini fran schise isch 300 franke und ich ha e arztrechnig vo 1000 franke',
  );
  assert.equal(digitize('zwöituusig füfhundert, gäll?'), '2500, gäll?');
  assert.equal(digitize('ja, zweihundert Franke'), 'ja, 200 Franke');
  assert.equal(digitize('Es sind drei hundert.'), 'Es sind 300.');
  assert.equal(digitize('ein Termin, eine Rechnung'), 'ein Termin, eine Rechnung');
  assert.equal(digitize('Rechnung 800, Franchise 300'), 'Rechnung 800, Franchise 300');
  assert.equal(digitize('  zwei  hundert  Franken'), '  200  Franken');
  assert.equal(digitize(''), '');
  // Very long text is cut, not slow.
  assert.ok(digitize('hundert '.repeat(10000)).length <= 4000);
});

test('spoken numbers: the numbers in a text, and where they stand', () => {
  assert.deepEqual(
    numbersIn('Rechnung 1’500, Franchise 300.').map((found) => found.value),
    [1500, 300],
  );
  assert.deepEqual(
    numbersIn("CHF 12.50 und 1'000 und 7,5").map((found) => found.value),
    [12.5, 1000, 7.5],
  );
  const [found] = numbersIn('Ich zahle 300 Franken');
  assert.deepEqual(found, { value: 300, at: 10, end: 13 });
  assert.deepEqual(numbersIn('keine Zahl'), []);
  // Too large to be an amount.
  assert.deepEqual(numbersIn('12345678901'), []);
});

// ---------------------------------------------------------------- UIDL

test('UIDL: every example of the panel prompt reads as meant', () => {
  assert.deepEqual(
    tree(`card "Ihre Rechnung"
split bill=2340 franchise=1500 used=410
year franchise=1500 spent=2710
need bill franchise used
timeline
  event "Arzttermin" date=2024-11 kind=treatment
  event "Rechnung" date=2025-02-03 kind=bill
factors
ask "Für Sie oder ein Kind?"
  chip "Für mich"
  chip "Für mein Kind"
handover "Kundendienst" channel=phone
source S1`),
    [
      { name: 'card', label: 'Ihre Rechnung' },
      { name: 'split', props: { bill: '2340', franchise: '1500', used: '410' } },
      { name: 'year', props: { franchise: '1500', spent: '2710' } },
      { name: 'need', words: ['bill', 'franchise', 'used'] },
      {
        name: 'timeline',
        children: [
          { name: 'event', label: 'Arzttermin', props: { date: '2024-11', kind: 'treatment' } },
          { name: 'event', label: 'Rechnung', props: { date: '2025-02-03', kind: 'bill' } },
        ],
      },
      { name: 'factors' },
      {
        name: 'ask',
        label: 'Für Sie oder ein Kind?',
        children: [
          { name: 'chip', label: 'Für mich' },
          { name: 'chip', label: 'Für mein Kind' },
        ],
      },
      { name: 'handover', label: 'Kundendienst', props: { channel: 'phone' } },
      { name: 'source', ids: ['S1'] },
    ],
  );
  const card = (label, ...children) => [{ name: 'card', label, children }];
  const s = (id) => ({ name: 'source', ids: [id] });
  const examples = [
    [
      'card "Ihre Rechnung"\n  split bill=2000 franchise=1500\n  source S1',
      card('Ihre Rechnung', { name: 'split', props: { bill: '2000', franchise: '1500' } }, s('S1')),
    ],
    [
      'card "Ihre Physiotherapie"\n  need bill franchise used\n  source S1',
      card('Ihre Physiotherapie', { name: 'need', words: ['bill', 'franchise', 'used'] }, s('S1')),
    ],
    [
      'card "Franchigia bassa o alta"\n  factors\n  handover "Consulenza personale" channel=advisor\n  source S3',
      card(
        'Franchigia bassa o alta',
        { name: 'factors' },
        { name: 'handover', label: 'Consulenza personale', props: { channel: 'advisor' } },
        s('S3'),
      ),
    ],
    [
      'card "Your bills"\n  handover "View in myCSS" channel=mycss\n  source S4',
      card(
        'Your bills',
        { name: 'handover', label: 'View in myCSS', props: { channel: 'mycss' } },
        s('S4'),
      ),
    ],
    [
      'card "Votre participation"\n  need bill franchise\n  source S1',
      card('Votre participation', { name: 'need', words: ['bill', 'franchise'] }, s('S1')),
    ],
    [
      'card "Ihre Rechnung"\n  need bill franchise\n  source S1',
      card('Ihre Rechnung', { name: 'need', words: ['bill', 'franchise'] }, s('S1')),
    ],
    [
      'card "Ihr Jahr"\n  year franchise=500 spent=3000\n  source S1',
      card('Ihr Jahr', { name: 'year', props: { franchise: '500', spent: '3000' } }, s('S1')),
    ],
    [
      'card "Ihre Rechnung"\n  need franchise bill=450\n  handover "Franchise in myCSS" channel=mycss\n  source S1',
      card(
        'Ihre Rechnung',
        { name: 'need', props: { bill: '450' }, words: ['franchise'] },
        { name: 'handover', label: 'Franchise in myCSS', props: { channel: 'mycss' } },
        s('S1'),
      ),
    ],
  ];
  for (const [text, expected] of examples) assert.deepEqual(tree(text), expected, text);
});

test('UIDL: forgiving of what models write', () => {
  // Other quotation marks, other names for the same element.
  assert.deepEqual(tree('card “Ihre Rechnung”'), [{ name: 'card', label: 'Ihre Rechnung' }]);
  assert.deepEqual(tree('card „Ihre Rechnung“'), [{ name: 'card', label: 'Ihre Rechnung' }]);
  assert.deepEqual(tree('panel «Votre facture»'), [{ name: 'card', label: 'Votre facture' }]);
  assert.deepEqual(tree('calc bill=1000 franchise=300'), [
    { name: 'split', props: { bill: '1000', franchise: '300' } },
  ]);
  assert.deepEqual(tree('form bill franchise'), [{ name: 'need', words: ['bill', 'franchise'] }]);
  assert.deepEqual(
    tree('chart franchise=300 spent=900').map((node) => node.name),
    ['year'],
  );
  assert.deepEqual(
    tree('contact "Hilfe" channel=phone').map((node) => node.name),
    ['handover'],
  );
  assert.deepEqual(tree('Split: bill=“1’000” franchise=[300]'), [
    { name: 'split', props: { bill: '1’000', franchise: '300' } },
  ]);
  assert.deepEqual(tree('<need> Bill Deductible'), [
    { name: 'need', words: ['bill', 'franchise'] },
  ]);
  assert.deepEqual(tree('source S1, s2 [S3] S9 S1'), [
    { name: 'source', ids: ['S1', 'S2', 'S3', 'S9', 'S1'] },
  ]);
  // Code fences, a "UIDL:" line, "end", empty lines and Windows line ends.
  assert.deepEqual(tree('UIDL:\n```uidl\r\ncard "A"\r\n\r\n  split bill=1\r\n```\nend'), [
    { name: 'card', label: 'A', children: [{ name: 'split', props: { bill: '1' } }] },
  ]);
  // A line of only settings belongs to the element above.
  assert.deepEqual(tree('card\n  split\n    bill=1000 franchise=300\n  source S1'), [
    {
      name: 'card',
      children: [
        { name: 'split', props: { bill: '1000', franchise: '300' } },
        { name: 'source', ids: ['S1'] },
      ],
    },
  ]);
  assert.deepEqual(tree('bill=5'), []);
  // Unknown elements are not shown, but what is indented below them is kept.
  const skipped = parseUidl('text "Hallo"\n  split bill=1 franchise=2\nheading "X"');
  assert.deepEqual(brief(skipped).children, [
    { name: '_skip', children: [{ name: 'split', props: { bill: '1', franchise: '2' } }] },
    { name: '_skip' },
  ]);
  assert.deepEqual(
    collect(skipped, ['split']).map((node) => node.props.bill),
    ['1'],
  );
  // Tabs count as indentation.
  assert.deepEqual(tree('card\n\tsplit bill=1\n\t\tsource S1'), [
    {
      name: 'card',
      children: [
        { name: 'split', props: { bill: '1' }, children: [{ name: 'source', ids: ['S1'] }] },
      ],
    },
  ]);
  // Names of the object prototype are no elements, settings or numbers.
  assert.deepEqual(tree('constructor\n__proto__ "x"\ntoString'), [
    { name: '_skip' },
    { name: '_skip' },
    { name: '_skip' },
  ]);
  const odd = parseUidl('need constructor toString bill\n  __proto__=5 polluted=1');
  assert.deepEqual(odd.children[0].words, ['bill']);
  assert.equal({}.polluted, undefined);
  assert.equal(Object.getPrototypeOf(odd.children[0].props), Object.prototype);
});

test('UIDL: long input is cut, not slow', () => {
  const many = 'source S1\n'.repeat(1000);
  const started = performance.now();
  const parsed = parseUidl(many);
  assert.ok(parsed.children.length > 0 && parsed.children.length <= 60);
  const wide = parseUidl(`card "${'x'.repeat(200000)}" ${'a=1 '.repeat(50000)}`);
  assert.equal(wide.children[0].name, 'card');
  assert.ok(wide.children[0].label.length < 400);
  parseUidl('"'.repeat(100000) + '\n' + ' '.repeat(100000) + 'card');
  parseUidl(`split ${'bill=1 '.repeat(100000)}`);
  assert.ok(performance.now() - started < 1000);
  assert.deepEqual(tree(''), []);
  assert.deepEqual(tree('\n\n   \n'), []);
});

// ---------------------------------------------------------------- texts

test('texts: the language of a question', () => {
  assert.equal(guessLang('Wie viel muss ich zahlen?'), 'de');
  assert.equal(guessLang('mini franchise isch drühundert'), 'de');
  assert.equal(guessLang('Combien dois-je payer pour la facture ?'), 'fr');
  assert.equal(guessLang('Quanto pago io con una franchigia di mille?'), 'it');
  assert.equal(guessLang('How much do I pay?'), 'en');
  assert.equal(guessLang('300'), 'de');
  assert.equal(guessLang('300', 'fr'), 'fr');
  for (const lang of LANGS) {
    const t = TEXTS[lang];
    for (const slot of ['bill', 'franchise', 'spent']) {
      assert.ok(t.askFor[slot].endsWith('?') || t.askFor[slot].endsWith('?'), `${lang} ${slot}`);
      assert.ok(t.help[slot], `${lang} ${slot}`);
    }
  }
  assert.deepEqual(Object.keys(SOURCES), ['S1', 'S2', 'S3', 'S4']);
  // Every source can be opened: its name leads to a page on the web.
  assert.deepEqual(Object.keys(SOURCE_LINKS).sort(), Object.values(SOURCES).sort());
  for (const link of Object.values(SOURCE_LINKS)) {
    assert.equal(new URL(link).protocol, 'https:');
    assert.match(new URL(link).hostname, /(^|\.)(admin\.ch|css\.ch)$/);
  }
});

// ---------------------------------------------------------------- the conversation

test('conversation: missing numbers are asked for one at a time, then the bill is shown', () => {
  const genui = new GenUi('de');
  const t = TEXTS.de;
  const said = 'Ich habe eine Arztrechnung bekommen. Was muss ich davon selber zahlen?';
  // Not an answer to anything yet: it goes to the model.
  assert.equal(genui.fromReply(said), null);
  const request = genui.request(said);
  assert.equal(request.lang, 'de');
  assert.deepEqual(request.history, []);
  const first = genui.fromModel(
    request,
    'Zuerst zahlen Sie die Franchise, danach 10 % vom Rest.',
    'card "Ihre Arztrechnung"\n  need bill franchise\n  source S1',
  );
  assert.equal(first.say, 'Zuerst zahlen Sie die Franchise, danach 10 % vom Rest.');
  assert.equal(first.question, t.askFor.bill);
  assert.deepEqual(names(first.scene), ['case']);
  assert.equal(first.scene[0].cue.highlight, 0);
  assert.deepEqual(first.sources, ['BAG']);
  assert.equal(first.local, false);
  assert.equal(first.chips, undefined);

  const second = genui.fromReply('achthundertfüfzg Franke');
  assert.equal(second.local, true);
  assert.equal(second.say, '');
  assert.equal(second.question, t.askFor.franchise);
  assert.deepEqual(names(second.scene), ['case']);
  assert.equal(second.scene[0].cue.highlight, 1);
  assert.equal(second.scene[0].cue.items[0].label, 'Rechnung\nCHF 850');
  assert.equal(second.scene[0].cue.items[1].label, 'Franchise\n?');

  const third = genui.fromReply('drühundert');
  assert.equal(
    third.say,
    'Ihre Rechnung beträgt CHF 850. Zuerst zahlen Sie Ihre Franchise, CHF 300. ' +
      'Vom Rest zahlen Sie 10 % Selbstbehalt, das sind CHF 55. ' +
      'CHF 495 übernimmt die CSS. Sie zahlen also CHF 355.',
  );
  // Each sentence names the figure step it speaks of, at the place where it starts.
  assert.deepEqual(
    third.marks.map((mark) => [mark.step, third.say.slice(mark.at, mark.at + 12)]),
    [
      ['bill', 'Ihre Rechnun'],
      ['first', 'Zuerst zahle'],
      ['second', 'Vom Rest zah'],
      ['third', 'CHF 495 über'],
      ['total', 'Sie zahlen a'],
    ],
  );
  assert.equal(third.question, t.usedSoft);
  assert.deepEqual(names(third.scene).slice(0, 5), ['bill', 'first', 'second', 'third', 'total']);
  assert.deepEqual(
    third.scene.filter((step) => step.extra).map((step) => step.name),
    ['franchise', 'share', 'limit'],
  );
  assert.deepEqual(third.sources, ['BAG']);
  const total = third.scene.find((step) => step.name === 'total').cue;
  assert.deepEqual(
    total.bars.map((bar) => [bar.value, bar.valueLabel]),
    [
      [355, 'CHF 355'],
      [495, 'CHF 495'],
    ],
  );

  const fourth = genui.fromReply('ja, zweihundert Franke');
  assert.match(fourth.say, /CHF 675 übernimmt die CSS\. Sie zahlen also CHF 175\./);
  assert.equal(fourth.question, undefined);
  const parts = fourth.scene.find((step) => step.name === 'third').cue.parts;
  assert.deepEqual(
    parts.map((part) => part.value),
    [100, 75, 675],
  );
  assert.equal(parts[0].label, 'Rest Franchise\nCHF 100');
  // Nothing more is asked: the next short message goes to the model.
  assert.equal(genui.fromReply('drühundert'), null);
  // What was said is the history of the next question.
  const next = genui.request('Und bei einer Rechnung über 2000?');
  assert.equal(next.history.length, 8);
  assert.deepEqual(next.history[2], ['user', 'achthundertfüfzg Franke']);
  assert.deepEqual(next.history[3], ['assistant', t.askFor.franchise]);
});

test('conversation: no, yes and "don’t know", in the four languages', () => {
  const start = (lang, question) => {
    const genui = new GenUi(lang);
    const turn = genui.fromModel(genui.request(question), '', 'need bill franchise');
    assert.equal(turn.lang, lang, question);
    assert.equal(turn.question, TEXTS[lang].askFor.bill);
    return genui;
  };
  const cases = {
    de: {
      question: 'Ich habe eine Rechnung, wie viel muss ich zahlen?',
      bill: 'tuusig',
      dunno: ['weiss nicht', 'Weiß ich nicht', 'keine Ahnung', 'kei Ahnig', 'weiss nöd'],
      franchise: 'drühundert Franke',
      no: ['nein', 'Nei', 'nö', 'noch nichts', 'nüt', 'nonig'],
      yes: ['ja', 'Jo', 'jä gell'],
      amount: 'füfzg',
    },
    fr: {
      question: 'J’ai une facture, combien dois-je payer ?',
      bill: 'mille',
      dunno: ['je ne sais pas', 'je ne sais plus'],
      franchise: 'trois cents',
      no: ['non', 'rien', 'pas encore'],
      yes: ['oui'],
      amount: 'cinquante',
    },
    it: {
      question: 'Ho una fattura, quanto pago io?',
      bill: 'mille',
      dunno: ['non lo so', 'non so'],
      franchise: 'trecento',
      no: ['no', 'niente', 'ancora niente'],
      yes: ['sì', 'si'],
      amount: 'cinquanta',
    },
    en: {
      question: 'I have a bill, how much do I pay?',
      bill: 'one thousand',
      dunno: ["I don't know", 'not sure', 'no idea'],
      franchise: 'three hundred',
      no: ['no', 'nothing', 'none', 'not yet', 'nope'],
      yes: ['yes', 'yeah'],
      amount: 'fifty',
    },
  };
  for (const [lang, said] of Object.entries(cases)) {
    const t = TEXTS[lang];
    for (const dunno of said.dunno) {
      const genui = start(lang, said.question);
      // Not knowing the bill: the hint, and the same question again.
      const again = genui.fromReply(dunno);
      assert.equal(again.question, t.help.bill, `${lang} ${dunno}`);
      assert.deepEqual(names(again.scene), ['case']);
      genui.fromReply(said.bill);
      // Not knowing the deductible: where to find it, and myCSS.
      const help = genui.fromReply(dunno);
      assert.equal(help.question, t.help.franchise, `${lang} ${dunno}`);
      assert.deepEqual(names(help.scene), ['case', 'handover']);
      assert.deepEqual(help.scene[1].cue, {
        kind: 'row',
        items: [{ icon: 'app', label: t.inMyCss }],
      });
      // It keeps asking: a number is still read as the deductible.
      const bill = genui.fromReply(said.franchise);
      assert.equal(bill.question, t.usedSoft, `${lang} ${said.franchise}`);
      assert.ok(bill.say.includes(money(1000)) && bill.say.includes(money(370)), bill.say);
      // Not knowing what was paid this year: the bill stays, and what it assumes is said.
      assert.equal(bill.note, t.assume);
      const done = genui.fromReply(dunno);
      assert.equal(done.question, undefined, `${lang} ${dunno}`);
      assert.equal(done.say, t.sayAssume);
      assert.equal(done.note, t.assume);
      assert.equal(done.scene, null);
    }
    for (const no of said.no) {
      const genui = start(lang, said.question);
      // "No" answers only the question about what was already paid.
      assert.equal(genui.fromReply(no), null, `${lang} ${no} for the bill`);
      genui.fromReply(said.bill);
      genui.fromReply(said.franchise);
      const turn = genui.fromReply(no);
      assert.ok(turn, `${lang} ${no}`);
      assert.equal(turn.question, undefined);
      assert.ok(turn.say.includes(money(370)), turn.say);
      assert.equal(genui.fromReply(no), null);
    }
    for (const yes of said.yes) {
      const genui = start(lang, said.question);
      genui.fromReply(said.bill);
      genui.fromReply(said.franchise);
      const how = genui.fromReply(yes);
      assert.ok(how, `${lang} ${yes}`);
      assert.equal(how.question, t.howMuch);
      assert.equal(how.scene, null);
      const paid = genui.fromReply(said.amount);
      // 50 of the 300 paid: 250 of this bill fall into the deductible, and 75 co-payment.
      assert.ok(paid.say.includes(money(325)), `${lang} ${paid.say}`);
      assert.equal(paid.question, undefined);
    }
  }
});

test('conversation: a reply with a word for each number, and a long reply goes to the model', () => {
  const genui = new GenUi('de');
  genui.fromModel(genui.request('Was zahle ich bei einer Rechnung?'), '', 'need bill franchise');
  const turn = genui.fromReply('Franchise 300, Rechnung 1000');
  assert.match(turn.say, /CHF 1’000\..*CHF 630 übernimmt die CSS\. Sie zahlen also CHF 370\./);
  // More than eight words is a new question.
  const other = new GenUi('de');
  other.fromModel(other.request('Was zahle ich bei einer Rechnung?'), '', 'need bill franchise');
  assert.equal(
    other.fromReply('Die Rechnung ist über achthundert Franken gekommen, glaube ich jedenfalls'),
    null,
  );
  assert.ok(other.fromReply('Die Rechnung ist über achthundert Franken gekommen'));
  // Something that is no answer at all.
  assert.equal(other.fromReply('Wie bitte?'), null);
});

test('conversation: a number the model invented is not used, the assistant asks', () => {
  const t = TEXTS.de;
  const question =
    'Meine Franchise habe ich dieses Jahr bereits erreicht. Muss ich die nächste Rechnung gar nicht mehr selber zahlen oder kommt noch ein Selbstbehalt dazu? Gibt es eine Grenze pro Jahr?';
  const { answer, panel } = RECORDED[question];
  // The model wrote a deductible and costs the customer never said.
  const [, franchise, spent] = /year franchise=(\d+) spent=(\d+)/.exec(panel);
  for (const number of [franchise, spent]) assert.ok(!question.includes(number), number);
  const genui = new GenUi('de');
  const turn = genui.fromModel(genui.request(question), answer, panel);
  assert.equal(turn.question, t.askFor.franchise);
  assert.deepEqual(names(turn.scene), ['case']);
  assert.deepEqual(
    turn.scene[0].cue.items.map((item) => item.label),
    ['Franchise\n?', 'Kosten im Jahr\n?'],
  );
  // The same in English, with a deductible of 0 that nobody said.
  const en = 'Is there a maximum I have to pay per year?';
  assert.match(RECORDED[en].panel, /year franchise=0 spent=\d+/);
  const english = new GenUi('de');
  const turnEn = english.fromModel(english.request(en), RECORDED[en].answer, RECORDED[en].panel);
  assert.equal(turnEn.lang, 'en');
  assert.equal(turnEn.question, TEXTS.en.askFor.franchise);
  assert.deepEqual(names(turnEn.scene), ['case']);

  // The numbers the customer did say are used, written in any way.
  const own = new GenUi('de');
  const said =
    'Ich hatte dieses Jahr schon 4’200 Franken Arztkosten und meine Franchise ist füfzäh hundert.';
  const year = own.fromModel(own.request(said), '', 'year franchise=1500 spent=4200');
  assert.deepEqual(names(year.scene), ['franchise', 'copay', 'total']);
  assert.equal(year.question, undefined);
  assert.deepEqual(
    year.scene[2].cue.bars.map((bar) => bar.valueLabel),
    ['CHF 1’770', 'CHF 430'],
  );
  // Part of another number is not the number: 500 is not in 1500, nor 50 or 12 in 12.50.
  for (const [words, panelLine] of [
    ['Meine Franchise ist 1500 und die Rechnung?', 'split bill=500 franchise=1500'],
    ['Die Rechnung war 12.50 Franken, Franchise 1500', 'split bill=50 franchise=1500'],
    ['Die Rechnung war 2,50 Franken, Franchise 1500', 'split bill=50 franchise=1500'],
    ['Die Rechnung war 12.50 Franken, Franchise 1500', 'split bill=12 franchise=1500'],
  ]) {
    const genui = new GenUi('de');
    const turn = genui.fromModel(genui.request(words), '', panelLine);
    assert.equal(turn.question, t.askFor.bill, `${words} ${panelLine}`);
  }
  // An amount with cents is the customer's, however it is written.
  for (const [words, panelLine] of [
    ['Die Rechnung war 12.50 Franken, Franchise 0', 'split bill=12.5 franchise=0'],
    ['Die Rechnung war 12,50 Franken, Franchise 0', 'split bill=12.50 franchise=0'],
    ['Die Rechnung war 12.5 Franken, Franchise 0.', 'split bill=12,50 franchise=0'],
    ['Die Rechnung war 300.00 Franken, Franchise 300.-', 'split bill=300 franchise=300'],
  ]) {
    const genui = new GenUi('de');
    const turn = genui.fromModel(genui.request(words), '', panelLine);
    assert.equal(names(turn.scene)[0], 'bill', `${words} ${panelLine}`);
  }
  // Nor is a negative amount.
  const negative = new GenUi('de');
  const turnNeg = negative.fromModel(
    negative.request('Rechnung -300, Franchise 300'),
    '',
    'split bill=-300 franchise=300',
  );
  assert.equal(turnNeg.question, t.askFor.bill);
});

test('conversation: the deductible and what was paid carry over to the next bill', () => {
  const genui = new GenUi('de');
  genui.fromModel(
    genui.request('Franchise 300, Rechnung 1000. Was zahle ich?'),
    '',
    'split bill=1000 franchise=300',
  );
  genui.fromReply('hundert');
  const next = genui.fromModel(
    genui.request('Und bei einer Rechnung über 2000?'),
    'Das rechne ich Ihnen aus.',
    'card "Ihre Rechnung"\n  split bill=2000 franchise=1500',
  );
  // 1500 was never said: the deductible of before is kept. The soft question is not asked twice.
  assert.equal(next.question, undefined);
  assert.deepEqual(names(next.scene).slice(0, 2), ['bill', 'first']);
  const first = next.scene.find((step) => step.name === 'first').cue;
  assert.equal(first.parts[0].value, 200);
  assert.equal(first.parts[0].label, 'Rest Franchise\nCHF 200');
  // A year keeps the deductible, but not what was paid on a bill.
  const year = genui.fromModel(
    genui.request('Ich hatte dieses Jahr schon 900 Franken Kosten.'),
    '',
    'year spent=900',
  );
  assert.deepEqual(names(year.scene), ['franchise', 'copay', 'total']);
  assert.equal(year.scene[0].cue.centre, 'Franchise\n300 von 300');
});

test('conversation: one main graphic, the comparison only for choosing a deductible', () => {
  const t = TEXTS.de;
  const turnFor = (said, panel) => {
    const genui = new GenUi('de');
    return genui.fromModel(genui.request(said), '', panel);
  };
  // Choosing a deductible: the neutral comparison.
  for (const said of [
    'Welche Franchise soll ich wählen?',
    'Weli Franchise söll ich wähle?',
    'Lohnt sich eine höhere Franchise?',
    'Which deductible should I choose?',
    'Mi conviene una franchigia alta o bassa?',
  ]) {
    const turn = turnFor(said, 'factors\nhandover "Beratung" channel=advisor\nsource S3');
    assert.deepEqual(names(turn.scene), ['premium', 'most', 'fits', 'handover'], said);
    assert.deepEqual(turn.sources, ['priminfo.admin.ch']);
    assert.equal(turn.question, undefined);
  }
  // Anything else: the customer's own bill.
  const other = turnFor('Was ist der Unterschied zwischen Franchise und Selbstbehalt?', 'factors');
  assert.deepEqual(names(other.scene), ['case']);
  assert.equal(other.question, t.askFor.bill);
  // Dates win over everything else, and only one graphic is drawn.
  const dates = turnFor(
    'Ich war im Dezember beim Arzt, Rechnung 300, Franchise 300.',
    'split bill=300 franchise=300\ntimeline\n  event "Arzt" date=2025-12 kind=treatment\nfactors\nyear spent=300',
  );
  assert.deepEqual(names(dates.scene), ['timeline']);
  assert.equal(dates.question, undefined);
  // A bill before a year before a question for numbers; the first of them.
  const bill = turnFor(
    'Rechnung 1000, Franchise 300',
    'need bill\nyear franchise=300\nsplit bill=1000 franchise=300',
  );
  assert.deepEqual(names(bill.scene), ['case']);
  assert.equal(bill.question, t.askFor.spent);
  const both = turnFor(
    'Rechnung 1000, Franchise 300',
    'split bill=1000 franchise=300\nyear franchise=300',
  );
  assert.equal(names(both.scene)[0], 'bill');
  // Only the first handover is shown.
  const handovers = turnFor(
    'Kann ich jemanden sprechen?',
    'handover "Anrufen" channel=phone\nhandover "Chat" channel=chat',
  );
  assert.deepEqual(handovers.scene, [
    {
      name: 'handover',
      cue: { kind: 'row', items: [{ icon: 'phone', label: 'Anrufen' }] },
      passing: true,
    },
  ]);
});

test('conversation: the comparison of deductibles never points out a side', () => {
  for (const lang of LANGS) {
    const scene = factorsScene(TEXTS[lang]);
    assert.deepEqual(names(scene), ['premium', 'most', 'fits']);
    const json = JSON.stringify(scene);
    assert.ok(!json.includes('highlight'), lang);
    assert.ok(!json.includes('accent'), lang);
    assertDrawable(scene, `factors ${lang}`);
    const most = scene[1].cue.bars.map((bar) => bar.value);
    assert.deepEqual(most, [300 + CAP, 2500 + CAP]);
  }
});

test('conversation: a question of the model’s own, with answers to press', () => {
  const genui = new GenUi('de');
  const turn = genui.fromModel(
    genui.request('Gilt das auch für mein Kind?'),
    'Das kommt darauf an.',
    'ask "Für Sie oder ein Kind?"\n  chip "Für mich"\n  chip "Für mein Kind"\n  chip ""',
  );
  assert.deepEqual(turn.chips, {
    question: 'Für Sie oder ein Kind?',
    options: ['Für mich', 'Für mein Kind'],
  });
  assert.equal(turn.question, 'Für Sie oder ein Kind?');
  assert.deepEqual(names(turn.scene), ['ask']);
  // A question for a number comes first; the model's own waits.
  const both = new GenUi('de');
  const first = both.fromModel(
    both.request('Was zahle ich?'),
    '',
    'need bill franchise\nask "Für wen?"\n  chip "Mich"',
  );
  assert.equal(first.chips, undefined);
  assert.equal(first.question, TEXTS.de.askFor.bill);
  assert.deepEqual(names(first.scene), ['case']);
});

test('conversation: dates in the order they were told, the later year pointed out', () => {
  const genui = new GenUi('de');
  const said =
    'Ich war im Dezember beim Arzt und die Rechnung kam erst im Januar. Zu welchem Jahr zählt das?';
  const turn = recordedTurn(genui, said);
  assert.deepEqual(names(turn.scene), ['timeline']);
  assert.deepEqual(turn.sources, ['KVG Art. 64']);
  const items = turn.scene[0].cue.items;
  assert.equal(turn.scene[0].cue.arrows, true);
  assert.deepEqual(
    items.map((item) => [item.icon, item.emphasis]),
    [
      ['doctor', 'normal'],
      ['bill', 'faint'],
    ],
  );
  // Only what the customer said: the month, not the day or the year the model filled in.
  assert.match(items[0].label, /^Arzttermin\nDez/);
  assert.match(items[1].label, /^Rechnung\nJan/);
  assert.ok(!/\d/.test(items[0].label + items[1].label), items.map((item) => item.label).join());
  const two = timelineScene(
    [
      { label: 'Arzt', kind: 'treatment', date: '2025-12-10' },
      { label: 'Arzt', kind: 'treatment', date: '2026-01' },
      { label: 'Rechnung', kind: 'bill', date: '2026-01-20' },
      { label: 'Notiz', kind: 'other', date: 'bald' },
      { label: 'Zu viel', kind: 'treatment', date: '2027-01' },
    ],
    'en',
  );
  assert.deepEqual(
    two[0].cue.items.map((item) => item.emphasis),
    ['normal', 'accent', 'faint', 'faint'],
  );
  assert.equal(two[0].cue.items[3].label, 'Notiz');
  // A day and a year the customer said are shown.
  const told = timelineScene(
    [{ label: 'Arzt', kind: 'treatment', date: '2025-12-10' }],
    'de',
    new Set([10, 2025]),
  );
  assert.equal(told[0].cue.items[0].label, 'Arzt\n10. Dez. 2025');
  assert.deepEqual(timelineScene([], 'de'), []);
  assertDrawable(two, 'timeline');
});

test('conversation: the spoken answer is short and never about the graphic', () => {
  assert.deepEqual(twoSentences('Eins. Zwei. Drei.'), { text: 'Eins. Zwei.', cut: true });
  assert.deepEqual(twoSentences('Eins. Zwei.'), { text: 'Eins. Zwei.', cut: false });
  assert.deepEqual(twoSentences('Wie viel? Gut! Mehr.'), { text: 'Wie viel? Gut!', cut: true });
  assert.deepEqual(twoSentences('CHF 12.50 sind es. Gut.'), {
    text: 'CHF 12.50 sind es. Gut.',
    cut: false,
  });
  const say = (answer) => {
    const genui = new GenUi('de');
    return genui.fromModel(genui.request('Frage zur Franchise?'), answer, '').say;
  };
  assert.equal(say('Eins.  Zwei.\n Drei. Vier.'), 'Eins. Zwei.');
  assert.equal(
    say('Die Grafik zeigt Ihre Rechnung. Sie zahlen zuerst die Franchise. Danach mehr.'),
    'Sie zahlen zuerst die Franchise.',
  );
  assert.equal(say('Le graphique montre tout.'), 'Le graphique montre tout.');
  assert.equal(say('<|assistant|>Gut.<|eot_id|>'), 'Gut.');
  assert.equal(say(''), '');
  assert.ok(say('x'.repeat(5000)).length <= 400);
});

test('conversation: when the model cannot be reached', () => {
  const genui = new GenUi('fr');
  const request = genui.request('Combien dois-je payer pour ma facture ?');
  const turn = genui.failed(request);
  assert.deepEqual(turn, {
    lang: 'fr',
    say: TEXTS.fr.sorry,
    scene: null,
    sources: [],
    local: true,
  });
  // A copy to try an answer on leaves the conversation as it was.
  genui.fromModel(request, '', 'need bill franchise');
  const twin = genui.copy();
  assert.ok(twin.fromReply('deux cents'));
  assert.equal(twin.fromReply('trois cents').question, TEXTS.fr.usedSoft);
  assert.equal(genui.request('x').history.length, 2);
  // Forgetting the conversation.
  assert.ok(genui.fromReply('deux cents'));
  genui.reset();
  assert.equal(genui.fromReply('deux cents'), null);
  assert.deepEqual(genui.request('x').history, []);
});

test('conversation: a panel cut off half way, or nonsense, never fails', () => {
  const pieces =
    'card "Ihre Rechnung"\n  split bill=1000 franchise=300\n  handover "Hilfe" channel=chat\n  source S1';
  for (let end = 0; end <= pieces.length; end++) {
    const genui = new GenUi('de');
    const turn = genui.fromModel(
      genui.request('Rechnung 1000, Franchise 300?'),
      'Gut.',
      pieces.slice(0, end),
    );
    assertDrawable(turn.scene, `cut at ${end}`);
  }
  for (const panel of [
    '```',
    'need',
    'split bill=abc',
    'year franchise=x spent=',
    'handover',
    'ask "?"',
    'timeline\n  event',
  ]) {
    const genui = new GenUi('de');
    const turn = genui.fromModel(genui.request('Hallo'), '', panel);
    assertDrawable(turn.scene, panel);
  }
});

// ---------------------------------------------------------------- the recorded answers

test('recorded answers: every one leads to figures the orb can draw', () => {
  let count = 0;
  for (const [said, { answer, panel }] of Object.entries(RECORDED)) {
    const genui = new GenUi('de');
    const turn = genui.fromModel(genui.request(said), answer, panel);
    assert.ok(Array.isArray(turn.scene), said);
    assertDrawable(turn.scene, said);
    assert.ok(turn.say.length > 0, said);
    for (const source of turn.sources) assert.ok(Object.values(SOURCES).includes(source));
    count++;
  }
  assert.ok(count >= 15);
});

test('recorded answers: the showcase conversation, in order', () => {
  const genui = new GenUi('de');
  for (const { customer } of REEL) {
    if (!customer) continue;
    const turn = recordedTurn(genui, customer);
    assertDrawable(turn.scene ?? [], customer);
  }
});

test('showcase: the recorded voice names steps that exist and the amounts the logic works out', () => {
  const genui = new GenUi('de');
  const gaps = [];
  for (const { customer, line } of REEL) {
    if (!customer) continue;
    const turn = recordedTurn(genui, customer);
    const steps = names(turn.scene);
    for (const mark of line.marks ?? [])
      assert.ok(steps.includes(mark.figure), `"${customer}": ${mark.figure} not in [${steps}]`);
    const spoken = numbersIn(digitize(line.text)).map((found) => found.value);
    // What the logic says in francs, the voice says too. A turn of the model speaks its own
    // words: there, what the figures end on (the total) counts.
    const named = turn.local
      ? francs(turn.say)
      : (turn.scene ?? [])
          .filter((step) => step.name === 'total' && !step.extra)
          .flatMap((step) => textsOf(step.cue).flatMap(francs));
    for (const amount of named) if (!spoken.includes(amount)) gaps.push(`${customer}: ${amount}`);
    // And every number the voice says is one the logic shows or says.
    const shown = new Set(
      [turn.say, turn.question, ...(turn.scene ?? []).flatMap((step) => textsOf(step.cue))]
        .filter(Boolean)
        .flatMap((text) => numbersIn(text).map((found) => found.value)),
    );
    for (const amount of spoken)
      assert.ok(shown.has(amount), `"${customer}": the voice says ${amount}, the logic does not`);
  }
  // Known: the voice does not repeat the bill of CHF 850 when it recalculates, nor the
  // CHF 690 paid this year (it says the deductible is full and CHF 390 of the co-payment).
  assert.deepEqual(gaps, [
    'ja, zweihundert Franke: 850',
    'Ich han das Jahr scho 4200 Franke Arztchöschte gha. Wie viel chan no dezue cho?: 690',
  ]);
});

// ---------------------------------------------------------------- figures

test('figures: every scene stays readable, for small and large amounts', () => {
  const bills = [0.05, 12.5, 200, 299.95, 1000, 7300, 12000, 99999.95, 9999999];
  const franchises = [0, 300, 1500, 2500];
  for (const lang of LANGS) {
    const t = TEXTS[lang];
    for (const bill of bills)
      for (const franchise of franchises)
        for (const used of [undefined, 100, franchise + 1]) {
          const numbers = { bill, franchise, used };
          const where = `${lang} ${JSON.stringify(numbers)}`;
          const scene = billScene(numbers, t);
          assertDrawable(scene, where);
          const steps = names(scene);
          assert.ok(steps.includes('bill') && steps.includes('total'), where);
          // A part that is nothing is not a step.
          const split = splitBill(numbers);
          assert.equal(steps.includes('first'), split.deductible > 0, where);
          assert.equal(steps.includes('second'), split.copayment > 0, where);
          assert.equal(steps.includes('third'), split.insurer > 0, where);
          assert.equal(steps.includes('limit'), split.copayment > 0, where);
          assertDrawable(caseScene('split', numbers, 'franchise', t), where);
        }
    for (const spent of [0, 1, 299.95, 4200, 99999.95, 9999999])
      for (const franchise of franchises) {
        const where = `${lang} year ${franchise} ${spent}`;
        const scene = yearScene({ franchise, spent }, t);
        assertDrawable(scene, where);
        assert.deepEqual(
          names(scene),
          franchise > 0 ? ['franchise', 'copay', 'total'] : ['copay', 'total'],
        );
        assertDrawable(caseScene('year', { franchise, spent }, 'spent', t), where);
        assertDrawable(caseScene('year', {}, null, t), where);
      }
    assertDrawable([handoverStep(t.inMyCss, 'mycss'), handoverStep(null, 'nope')], lang);
  }
  assert.deepEqual(billScene({ bill: 0, franchise: 300 }, TEXTS.de), []);
  assert.deepEqual(yearScene({ franchise: 300 }, TEXTS.de), []);
});

test('figures: the steps of one bill keep the same parts, only the emphasis moves on', () => {
  const scene = billScene({ bill: 1000, franchise: 300 }, TEXTS.en);
  const bars = scene.filter((step) => step.cue.kind === 'split');
  assert.deepEqual(names(bars), ['first', 'second', 'third', 'share']);
  for (const step of bars)
    assert.deepEqual(
      step.cue.parts.map((part) => part.value),
      [300, 70, 630],
    );
  assert.deepEqual(
    bars.map((step) => step.cue.parts.map((part) => part.emphasis)),
    [
      ['accent', 'faint', 'faint'],
      ['normal', 'accent', 'faint'],
      ['normal', 'normal', 'accent'],
      ['normal', 'accent', 'faint'],
    ],
  );
  assert.equal(scene.find((step) => step.name === 'share').cue.parts[1].label, '10 %');
  assert.deepEqual(scene.find((step) => step.name === 'bill').cue, {
    kind: 'amount',
    text: 'CHF 1’000',
    icon: 'bill',
  });
  // An amount too long for the orb's writing becomes a label.
  assert.deepEqual(billScene({ bill: 99999.95, franchise: 300 }, TEXTS.en)[0].cue, {
    kind: 'row',
    items: [{ icon: 'bill', label: 'CHF 99’999.95' }],
  });
});

// ---------------------------------------------------------------- paced captions

test('paced line: captions of a few words, in order, never across a comma or full stop', () => {
  const text =
    'Von Ihrer Rechnung über CHF 850 zahlen Sie CHF 355, die Versicherung CHF 495. Sie zahlen zuerst CHF 12.50, dann 10 % vom Rest. Haben Sie schon andere Rechnungen bezahlt?';
  const steps = ['bill', 'first', 'second', 'third', 'total'];
  const line = pacedLine(text, 'de-CH', steps, text.indexOf('Haben'));
  assert.equal(line.lang, 'de-CH');
  assert.equal(line.text, text);
  line.cues.forEach((cue, i) => {
    if (i) assert.ok(cue.at > line.cues[i - 1].at, cue.text);
    assert.ok(cue.text.split(' ').length <= 3, cue.text);
    assert.ok(!/[,.;:?!]\s/.test(cue.text), `across a sign: "${cue.text}"`);
    assert.ok(cue.at < line.seconds);
  });
  assert.equal(line.cues.map((cue) => cue.text).join(' '), text);
  // An amount with cents is one word, not the end of a sentence.
  assert.ok(line.cues.some((cue) => cue.text.includes('CHF 12.50') || cue.text.includes('12.50,')));
  assert.deepEqual(
    line.marks.map((mark) => mark.figure),
    steps,
  );
  line.marks.forEach((mark, i) => {
    if (i) assert.ok(mark.at - line.marks[i - 1].at >= STEP_SECONDS - 1e-9);
  });
  assert.equal(line.marks[0].at, 0);
  assert.ok(line.seconds >= line.marks.at(-1).at + STEP_SECONDS - 1e-9);
  // The question after the answer is spoken once the last figure is up.
  const question = line.cues.find((cue) => cue.text.startsWith('Haben'));
  assert.ok(question.at >= line.marks.at(-1).at - 1e-9);
});

test('paced line: many steps on a short line, none, and no text', () => {
  const short = pacedLine('Gut.', 'de', ['a', 'b', 'c']);
  assert.deepEqual(
    short.marks.map((mark) => mark.at),
    [0, STEP_SECONDS, 2 * STEP_SECONDS],
  );
  assert.ok(short.seconds >= 3 * STEP_SECONDS - 1e-9);
  const plainLine = pacedLine('Grüezi, ich bin Cassie.', 'de');
  assert.deepEqual(plainLine.marks, []);
  assert.deepEqual(
    plainLine.cues.map((cue) => cue.text),
    ['Grüezi,', 'ich bin Cassie.'],
  );
  assert.ok(plainLine.seconds > 0);
  assert.deepEqual(pacedLine('', 'de'), { lang: 'de', text: '', seconds: 0, cues: [], marks: [] });
  const empty = pacedLine('', 'de', ['bill']);
  assert.deepEqual(empty.marks, [{ at: 0, figure: 'bill' }]);
  assert.equal(empty.seconds, STEP_SECONDS);
  assert.deepEqual(pacedLine(' … , . ', 'de').cues, []);
  // Long words take longer, numbers longer still.
  const a = pacedLine('ja', 'de');
  const b = pacedLine('Selbstbehalt', 'de');
  const c = pacedLine('1234567', 'de');
  assert.ok(a.seconds < b.seconds && b.seconds < c.seconds);
});

// ---------------------------------------------------------------- the backend

/**
 * A stand-in for fetch: answers with the given pieces (text or bytes), one at a time, and
 * records what was asked. `endless`: then it goes on sending text for ever.
 */
function stubFetch(chunks, { status = 200, endless = false } = {}) {
  const calls = [];
  globalThis.fetch = async (url, init) => {
    const call = { url, init, body: JSON.parse(init.body), cancelled: false };
    calls.push(call);
    if (init.signal.aborted) throw new DOMException('aborted', 'AbortError');
    const encoder = new TextEncoder();
    let at = 0;
    const body = new ReadableStream({
      start(controller) {
        init.signal.addEventListener('abort', () => {
          call.cancelled = true;
          try {
            controller.error(new DOMException('aborted', 'AbortError'));
          } catch {
            // Already closed.
          }
        });
      },
      async pull(controller) {
        await new Promise((resolve) => setTimeout(resolve, 1));
        if (at < chunks.length) {
          const chunk = chunks[at++];
          controller.enqueue(typeof chunk === 'string' ? encoder.encode(chunk) : chunk);
        } else if (endless) controller.enqueue(encoder.encode(event('x'.repeat(100))));
        else controller.close();
      },
      cancel() {
        call.cancelled = true;
      },
    });
    return new Response(body, { status });
  };
  return calls;
}

const event = (c) => JSON.stringify({ t: 'd', c }) + '\n';
const REQUEST = { text: 'Was zahle ich?', lang: 'de', history: [['user', 'x']] };

test('backend: the text of a stream is joined, in pieces of any size', async () => {
  const realFetch = globalThis.fetch;
  try {
    const stream =
      event('card "A"\n') +
      event('  split bill=1') +
      '\n' +
      'not json\n' +
      event('000') +
      '{"t":"done"}\n' +
      event('after');
    const calls = stubFetch([stream.slice(0, 7), stream.slice(7, 30), stream.slice(30)]);
    const assistant = httpAssistant('https://example.test/voicebot');
    const panel = await assistant.panel(REQUEST, new AbortController().signal);
    assert.equal(panel, 'card "A"\n  split bill=1000');
    assert.equal(calls[0].url, 'https://example.test/voicebot/api/panel');
    assert.equal(calls[0].init.method, 'POST');
    assert.deepEqual(calls[0].body, REQUEST);
    assert.ok(calls[0].cancelled, 'the stream is let go once done');

    // Pieces that end anywhere, even inside a letter of two bytes.
    const bytes = new TextEncoder().encode(event('Prämie ') + event('höher'));
    const cuts = [0, 3, 16, 17, 20, 31, 32, bytes.length];
    assert.equal(bytes[16], 0xc3, 'the cut at 17 is inside the "ä"');
    stubFetch(cuts.slice(1).map((end, i) => bytes.slice(cuts[i], end)));
    assert.equal(await assistant.answer(REQUEST, new AbortController().signal), 'Prämie höher');
    for (let size = 1; size <= 20; size += 3) {
      const pieces = [];
      for (let at = 0; at < stream.length; at += size) pieces.push(stream.slice(at, at + size));
      stubFetch(pieces);
      assert.equal(
        await assistant.panel(REQUEST, new AbortController().signal),
        'card "A"\n  split bill=1000',
        `pieces of ${size}`,
      );
    }
    // A stream that ends without "done" gives what came.
    stubFetch([event('Gut.')]);
    assert.equal(await httpAssistant('/').answer(REQUEST, new AbortController().signal), 'Gut.');
  } finally {
    globalThis.fetch = realFetch;
  }
});

test('backend: the answer stops after its second sentence', async () => {
  const realFetch = globalThis.fetch;
  try {
    const calls = stubFetch(
      [event('Zuerst die Franchise. '), event('Dann 10 %. '), event('Und dann')],
      {
        endless: true,
      },
    );
    const answer = await httpAssistant('/').answer(REQUEST, new AbortController().signal);
    assert.equal(calls[0].url, '/api/answer');
    assert.equal(twoSentences(answer).text, 'Zuerst die Franchise. Dann 10 %.');
    assert.ok(calls[0].cancelled);
    // A panel that never ends is not read without limit.
    stubFetch([], { endless: true });
    const long = await httpAssistant('/').panel(REQUEST, new AbortController().signal);
    assert.ok(long.length >= 19000 && long.length <= 20100, `${long.length}`);
    // Nor is a line without end.
    stubFetch(['{"t":"d","c":"' + 'x'.repeat(70000)], { endless: false });
    await assert.rejects(httpAssistant('/').panel(REQUEST, new AbortController().signal), /long/);
  } finally {
    globalThis.fetch = realFetch;
  }
});

test('backend: a failure, an answer other than success, and abort', async () => {
  const realFetch = globalThis.fetch;
  try {
    const assistant = httpAssistant('/');
    stubFetch([event('Hal'), '{"t":"err","msg":"Model overloaded"}\n', event('lo')]);
    await assert.rejects(
      assistant.answer(REQUEST, new AbortController().signal),
      /Model overloaded/,
    );
    stubFetch(['{"t":"err"}\n']);
    await assert.rejects(assistant.panel(REQUEST, new AbortController().signal), Error);
    stubFetch([event('x')], { status: 502 });
    await assert.rejects(assistant.panel(REQUEST, new AbortController().signal), /502/);
    stubFetch([event('x')], { status: 404 });
    await assert.rejects(assistant.answer(REQUEST, new AbortController().signal), /404/);
    // Aborted while reading: the stream is let go and the answer fails.
    const slow = stubFetchSlow();
    await assert.rejects(slow.assistant.answer(REQUEST, slow.stop.signal), /abort/i);
    assert.ok(slow.calls[0].aborted);
    // Aborted before it began.
    const before = new AbortController();
    before.abort();
    stubFetch([event('a')]);
    await assert.rejects(assistant.answer(REQUEST, before.signal), /abort/i);
  } finally {
    globalThis.fetch = realFetch;
  }
});

/** A stream that sends a little and then waits; the caller gives up half way. */
function stubFetchSlow() {
  const calls = [];
  const stop = new AbortController();
  globalThis.fetch = async (url, init) => {
    const call = { url, aborted: false };
    calls.push(call);
    let sent = false;
    const body = new ReadableStream({
      async pull(controller) {
        if (!sent) {
          sent = true;
          controller.enqueue(new TextEncoder().encode(event('Eins')));
          return;
        }
        // Nothing more comes, as with a model that hangs; as real fetch does, an abort fails the read.
        setTimeout(() => stop.abort(), 5);
        await new Promise((resolve) => init.signal.addEventListener('abort', resolve));
        call.aborted = true;
        controller.error(new DOMException('The operation was aborted.', 'AbortError'));
      },
    });
    return new Response(body, { status: 200 });
  };
  return { assistant: httpAssistant('/'), stop, calls };
}

test('review: what the reviewers found stays fixed', () => {
  const t = TEXTS.de;
  // A thousands dot or comma is not a decimal sign, and no part of a number is one of its own.
  assert.deepEqual(
    numbersIn('1.500 und 2,500 und 1.500,50 und 12.50').map((found) => found.value),
    [1500, 2500, 1500.5, 12.5],
  );
  assert.deepEqual(numbersIn('am 5.12.2025'), []);
  // French tens, and a longer English number.
  assert.equal(digitize('quatre-vingt-dix'), '90');
  assert.equal(digitize('trois cent quatre-vingt'), '380');
  assert.equal(digitize('nonante'), '90');
  assert.equal(digitize('one hundred and twenty three'), '123');
  assert.equal(wordNumber('vingt trente'), null);

  // What the model says is no evidence for the customer's numbers.
  const invented = new GenUi('de');
  const asked = invented.fromModel(
    invented.request('Ich habe eine Rechnung bekommen. Was muss ich zahlen?'),
    'Bei einer Franchise von 300 Franken und einer Rechnung von 1000 Franken zahlen Sie 370.',
    'split bill=1000 franchise=300',
  );
  assert.equal(asked.question, t.askFor.bill);
  assert.deepEqual(names(asked.scene), ['case']);

  // The two shares add up to the bill, to the Rappen.
  for (const [bill, franchise] of [
    [300.05, 300],
    [100.05, 0],
    [400.55, 300],
  ]) {
    const split = splitBill({ bill, franchise });
    assert.equal(Math.round((split.you + split.insurer) * 100), Math.round(bill * 100));
  }

  // A capped co-payment is explained and shown as capped.
  const capped = splitBill({ bill: 12000, franchise: 2500 });
  assert.equal(capped.you, 3200);
  for (const lang of LANGS) {
    const say = said(TEXTS[lang].explainSplit(capped));
    assert.ok(say.includes(money(CAP)) && !say.includes('10 %'), say);
  }
  assert.ok(names(billScene({ bill: 12000, franchise: 2500 }, t)).includes('limit'));
  assert.ok(
    !billScene({ bill: 850, franchise: 300 }, t).some((s) => s.name === 'limit' && !s.extra),
  );

  // No deductible at all: nothing was "used up", and nobody is asked what they paid towards it.
  const none = new GenUi('de');
  none.fromModel(none.request('Meine Rechnung ist 500 Franken.'), '', 'need franchise bill=500');
  const zero = none.fromReply('0');
  assert.ok(zero.say.includes('keine Franchise'), zero.say);
  assert.equal(zero.question, undefined);
  assert.equal(zero.note, undefined);

  // A bill of nothing is asked for again.
  const empty = new GenUi('de');
  empty.fromModel(empty.request('Was zahle ich von meiner Rechnung?'), '', 'need bill franchise');
  assert.equal(empty.fromReply('0').question, t.askFor.bill);

  // During the soft question, a new matter is not read as its answer.
  const bill = new GenUi('de');
  bill.fromModel(
    bill.request('Rechnung 850 Franken, Franchise 300'),
    '',
    'split bill=850 franchise=300',
  );
  assert.equal(bill.fromReply('Ich hatte dieses Jahr 4200 Franken Arztkosten.'), null);
  assert.equal(bill.fromReply('Und bei 2500 Franchise?'), null);

  // Costs of the year passed on in a `need` make it a question about the year.
  const year = new GenUi('de');
  const turn = year.fromModel(
    year.request('Ich hatte dieses Jahr schon 4200 Franken Kosten.'),
    '',
    'need franchise spent=4200',
  );
  assert.equal(turn.question, t.askFor.franchise);
  assert.equal(turn.scene[0].cue.items[1].label, 'Kosten im Jahr\nCHF 4’200');

  // The same answer is offered once.
  const twice = new GenUi('de');
  const chips = twice.fromModel(
    twice.request('Ich brauche Hilfe.'),
    '',
    'ask "Worum geht es?"\n  chip "Rechnung"\n  chip "Rechnung"\n  chip "Franchise"',
  );
  assert.deepEqual(chips.chips.options, ['Rechnung', 'Franchise']);

  // A day the month does not have is left out, also if the customer said the number.
  const feb = timelineScene(
    [{ label: 'Termin', kind: 'treatment', date: '2025-02-31' }],
    'de',
    new Set([31, 2025]),
  );
  assert.ok(!/31|März/.test(feb[0].cue.items[0].label), feb[0].cue.items[0].label);
});

test('voice: a result is said by the sums, and the figures follow its sentences', () => {
  // A complete case from the model is said in the fixed sentences, not in the model's own.
  const genui = new GenUi('de');
  const turn = genui.fromModel(
    genui.request('Meine Rechnung ist 1000 Franken, die Franchise 300.'),
    'Den Rest von CHF 700 übernimmt die Versicherung abzüglich 10 % Selbstbehalt.',
    'split bill=1000 franchise=300',
  );
  assert.ok(!turn.say.includes('abzüglich'), turn.say);
  assert.ok(turn.say.endsWith('Sie zahlen also CHF 370.'), turn.say);
  // Every step a sentence names is one the scene shows, in the same order.
  for (const [numbers, mode] of [
    [{ bill: 1000, franchise: 300 }, 'split'],
    [{ bill: 200, franchise: 300 }, 'split'],
    [{ bill: 500, franchise: 0 }, 'split'],
    [{ bill: 850, franchise: 300, used: 300 }, 'split'],
    [{ bill: 12000, franchise: 2500 }, 'split'],
    [{ franchise: 300, spent: 4200 }, 'year'],
    [{ franchise: 0, spent: 100 }, 'year'],
  ]) {
    for (const lang of LANGS) {
      const t = TEXTS[lang];
      const parts =
        mode === 'year' ? t.explainYear(yearSoFar(numbers)) : t.explainSplit(splitBill(numbers));
      const scene = mode === 'year' ? yearScene(numbers, t) : billScene(numbers, t);
      const shown = names(scene);
      const named = parts.map((part) => part[0]).filter(Boolean);
      assert.deepEqual(
        named,
        shown.filter((name) => named.includes(name)),
        `${lang} ${JSON.stringify(numbers)}`,
      );
      for (const name of named) assert.ok(shown.includes(name), `${lang} ${name}`);
    }
  }

  // Without a voice the figures come up just before their sentence, never two at once.
  const line = pacedLine(turn.say, 'de', [], turn.say.length, turn.marks);
  assert.deepEqual(
    line.marks.map((mark) => mark.figure),
    ['bill', 'first', 'second', 'third', 'total'],
  );
  for (let i = 1; i < line.marks.length; i++) {
    assert.ok(line.marks[i].at >= line.marks[i - 1].at + 1.2 - 0.001, JSON.stringify(line.marks));
  }
  assert.ok(line.seconds >= line.marks.at(-1).at + 1.2 - 0.001);

  // With a voice they follow the second its words are said.
  const text = 'Ihre Rechnung beträgt CHF 850. Sie zahlen also CHF 355.';
  const words = text.split(' ').map((_, i) => [i * 0.5, i * 0.5 + 0.4]);
  const spoken = { lang: 'de-CH', text, seconds: 5, words, sound: new Uint8Array(1) };
  const timed = timedLine(spoken, [], words.length, [
    { step: 'bill', at: 0 },
    { step: 'total', at: text.indexOf('Sie zahlen') },
  ]);
  assert.deepEqual(timed.marks, [
    { at: 0, figure: 'bill' },
    { at: 2.15, figure: 'total' },
  ]);
  assert.deepEqual(
    timed.cues.map((cue) => cue.text),
    ['Ihre Rechnung beträgt', 'CHF 850.', 'Sie zahlen also', 'CHF 355.'],
  );
  assert.equal(timed.cues[2].at, 2.5);

  // An answer of the speech service is played only if it fits the answer it was asked for.
  const audio = Buffer.from([1, 2, 3]).toString('base64');
  const answer = (over = {}) => ({
    lang: 'de-CH',
    text: 'Guten Tag.',
    seconds: 1,
    words: [
      [0, 0.4],
      [0.5, 0.9],
    ],
    audio,
    ...over,
  });
  assert.deepEqual([...readSpoken(answer()).sound], [1, 2, 3]);
  assert.equal(readSpoken(answer({ words: 'x' })), null);
  assert.equal(readSpoken(answer({ seconds: 0 })), null);
  assert.equal(readSpoken(null), null);
  const fits = (over, text = 'Guten Tag.', lang = 'de') =>
    fitting(readSpoken(answer(over)), text, lang);
  assert.equal(fits({}).text, 'Guten Tag.');
  // Other words, another language, a word without its time, or times that cannot be.
  assert.equal(fits({ text: 'Guten Abend.' }), null);
  assert.equal(fits({}, 'Guten Tag.', 'fr'), null);
  assert.equal(fits({ words: [[0, 0.4]] }), null);
  assert.equal(
    fits({
      words: [
        [0.5, 0.9],
        [0, 0.4],
      ],
    }),
    null,
  );
  assert.equal(
    fits({
      words: [
        [0, 0.4],
        [500, 501],
      ],
    }),
    null,
  );
  assert.equal(fitting(null, 'Guten Tag.', 'de'), null);
});

test('voice: what the second review found stays fixed', () => {
  const t = TEXTS.de;
  // A bill after the year was told: what is paid of the co-payment this year counts.
  const genui = new GenUi('de');
  genui.fromModel(
    genui.request('Ich hatte dieses Jahr schon 7300 Franken Arztkosten, meine Franchise ist 300.'),
    '',
    'year franchise=300 spent=7300',
  );
  const bill = genui.fromModel(
    genui.request('Jetzt kam noch eine Rechnung über 1000 Franken.'),
    '',
    'split bill=1000 franchise=300',
  );
  assert.ok(bill.say.endsWith('Sie zahlen also nichts.'), bill.say);
  assert.ok(bill.say.includes('schon erreicht'), bill.say);
  assert.equal(bill.note, undefined);
  assert.equal(bill.question, undefined);
  // Part of the limit left: only that part is paid, and the meter shows the year.
  const part = splitBill({ bill: 1000, franchise: 300, spent: 6300 });
  assert.deepEqual(
    [part.copaymentBefore, part.copayment, part.capped, part.you],
    [600, 100, false, 100],
  );
  const cut = splitBill({ bill: 3000, franchise: 300, spent: 6300 });
  assert.deepEqual([cut.copayment, cut.capped, cut.insurer], [100, true, 2900]);
  assert.equal(
    billScene({ bill: 3000, franchise: 300, spent: 6300 }, t).find((s) => s.name === 'limit').cue
      .value,
    700,
  );

  // No part of the bill in the deductible: the co-payment is on the whole bill, not "the rest".
  for (const lang of LANGS) {
    const none = said(TEXTS[lang].explainSplit(splitBill({ bill: 850, franchise: 0 })));
    assert.ok(!/Rest|reste|resto|the rest/.test(none), none);
  }
  // A co-payment rounded to nothing is not spoken of.
  const tiny = TEXTS.en.explainSplit(splitBill({ bill: 300.01, franchise: 300 }));
  assert.ok(!tiny.some((part) => part[0] === 'second'), JSON.stringify(tiny));
  assert.ok(!/CHF 0(?![.\d])|CHF 0\.(?!\d)/.test(said(tiny)), said(tiny));

  // A question about the case on the screen gets the model's answer, not the explanation again.
  const same = new GenUi('de');
  const first = same.fromModel(
    same.request('Rechnung 850 Franken, Franchise 300'),
    'Zuerst die Franchise.',
    'split bill=850 franchise=300',
  );
  assert.ok(first.say.startsWith('Ihre Rechnung beträgt CHF 850.'));
  const why = same.fromModel(
    same.request('Warum zahle ich überhaupt zehn Prozent davon? Das verstehe ich wirklich nicht.'),
    'Der Selbstbehalt ist gesetzlich vorgesehen.',
    'split bill=850 franchise=300',
  );
  assert.equal(why.say, 'Der Selbstbehalt ist gesetzlich vorgesehen.');
  assert.equal(why.marks, undefined);

  // A step no sentence speaks of comes up after the answer, not never.
  const text = 'Ihre Rechnung beträgt CHF 850. Sie zahlen also CHF 355.';
  const line = pacedLine(text, 'de', [], text.length, [
    { step: 'bill', at: 0 },
    { step: 'total', at: text.indexOf('Sie zahlen') },
    { step: 'handover', at: text.length },
  ]);
  assert.deepEqual(
    line.marks.map((mark) => mark.figure),
    ['bill', 'total', 'handover'],
  );
  assert.ok(line.marks[2].at >= line.marks[1].at + 1.2 - 0.001);
  assert.ok(line.seconds >= line.marks[2].at + 1.2 - 0.001);
});

test('scenes: once an answer is said, only a figure worth looking at stays', () => {
  const t = TEXTS.de;
  const bill = billScene({ bill: 850, franchise: 300 }, t);
  const shown = (scene) => scene.filter((step) => !step.extra).map((step) => step.name);
  // A graph stays: the last step of a bill. Where a handover came after it, the orb returns.
  const last = shown(bill).at(-1);
  assert.equal(lastingStep(bill, shown(bill)), last);
  const handed = [...bill, handoverStep(t.inMyCss, 'mycss')];
  assert.equal(shown(handed).at(-1), 'handover');
  assert.equal(lastingStep(handed, shown(handed)), null);
  // Cut short while the graph was still up, the graph stays.
  assert.equal(lastingStep(handed, shown(bill)), last);
  // The case so far stays while a number is asked for.
  const asking = caseScene('split', { bill: 850 }, 'franchise', t);
  assert.equal(lastingStep(asking, shown(asking)), 'case');
  // A pictogram alone only goes with the words: the orb returns.
  const alone = [handoverStep('Kundendienst', 'phone')];
  assert.equal(lastingStep(alone, shown(alone)), null);
  assert.equal(lastingStep([], []), null);
  // Cut short before the graph was up: nothing of it stays.
  assert.equal(lastingStep(handed, []), null);
  assert.equal(lastingStep(handed, shown(bill).slice(0, 1)), shown(bill)[0]);
  // Every scene of the generative UI names what does not stay, and nothing else does so.
  for (const scene of [bill, caseScene('year', {}, 'franchise', t), factorsScene(t)]) {
    assert.ok(scene.every((step) => !step.passing));
  }
  // A question back to the customer is such a pictogram.
  assert.equal(askStep().passing, true);
  assert.equal(lastingStep([askStep()], ['ask']), null);
});
