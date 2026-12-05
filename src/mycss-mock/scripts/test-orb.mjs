// Tests for the orb's figure library (projects/voicebot-element/src/app/orb) and for the
// timings and figures of Cassie's welcome (projects/voicebot-element/src/app/speech).
//
// The library is plain TypeScript without Angular, so it is bundled with esbuild (which the
// Angular build tools bring along) and tested with Node's own test runner:  npm test
import assert from 'node:assert/strict';
import { mkdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { build } from 'esbuild';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const orb = join(root, 'projects/voicebot-element/src/app/orb');
const bundle = join(root, 'dist', 'test', 'orb.mjs');
mkdirSync(dirname(bundle), { recursive: true });
await build({
  stdin: {
    contents: `
      export * from './figures/index';
      export * from './figures/faq/index';
      export const loadTopicFile = name => import('./figures/faq/' + name + '.ts');
      export * from './figures/path';
      export * from './figures/glyphs';
      export { thinDots } from './figures/ink';
      export * from './orb-field';
      export * from './glide';
      export * from './fluid';
      export * from '../speech/spoken-line';
      export * from '../speech/welcome';
      export * from '../speech/welcome-figures';
      export { timeOfProgress, progressAt, frontReach, frontPoint, frameLight } from '../../../../shared/bubble';
    `,
    resolveDir: orb,
    loader: 'ts',
  },
  bundle: true,
  format: 'esm',
  outfile: bundle,
  logLevel: 'warning',
});
const lib = await import(pathToFileURL(bundle).href);
const {
  FIGURE_BUDGET,
  Glide,
  MORPH_SECONDS,
  FIGURE_REACH,
  ICON_NAMES,
  LIMITS,
  ORB_GAP,
  STORY_NAMES,
  WELCOME,
  WELCOME_FIGURES,
  Fluid,
  Ink,
  OrbField,
  buildFigure,
  changeEase,
  cueAt,
  exampleStory,
  figureFromCue,
  keepTogether,
  insidePolygons,
  markAt,
  pathLines,
  pathOutlines,
  readFigureSpec,
  textLines,
  thinDots,
  welcomeFigure,
  writtenText,
} = lib;

/** Area enclosed by a flat list of points (shoelace formula), positive either way round. */
function areaOf(points) {
  let sum = 0;
  for (let i = 0; i < points.length; i += 2) {
    const j = (i + 2) % points.length;
    sum += points[i] * points[j + 1] - points[j] * points[i + 1];
  }
  return Math.abs(sum) / 2;
}

/** A stand-in for a canvas that records what was drawn. */
function recorder() {
  const fills = [];
  let pieces = [];
  let piece;
  const start = (x, y) => pieces.push((piece = [x, y]));
  return {
    fills,
    fillStyle: '',
    globalAlpha: 1,
    beginPath() {
      pieces = [];
    },
    moveTo: start,
    lineTo(x, y) {
      piece.push(x, y);
    },
    quadraticCurveTo(cx, cy, x, y) {
      piece.push(x, y);
    },
    arc(x, y, r) {
      start(x + r, y);
      piece.round = [x, y, r];
    },
    ellipse(x, y, rx) {
      start(x + rx, y);
      piece.round = [x, y, rx];
    },
    closePath() {},
    fill() {
      fills.push({ color: this.fillStyle, alpha: this.globalAlpha, pieces });
    },
  };
}

const SAMPLE_CUES = [
  { kind: 'icon', name: 'home' },
  { kind: 'icon', name: 'health', amount: 'CHF 300' },
  { kind: 'amount', text: 'CHF 1’000' },
  { kind: 'amount', text: '10 %', icon: 'wallet' },
  { kind: 'row', items: [{ icon: 'person' }, { icon: 'home' }, { icon: 'phone' }], highlight: 1 },
  { kind: 'row', arrows: true, items: [{ icon: 'chat' }, { icon: 'family' }] },
  { kind: 'bars', bars: [300, 500, 1000, 1500, 2000, 2500].map((value) => ({ value })) },
  { kind: 'line', values: [3, 4, 4, 6, 5, 8], labels: ['2020', '2026'], endLabel: 'CHF 402' },
  { kind: 'donut', parts: [{ value: 5 }, { value: 3 }, { value: 2 }], centre: 'CHF 420' },
  { kind: 'split', parts: [{ value: 300 }, { value: 70 }, { value: 630 }], highlight: 0 },
  { kind: 'meter', value: 180, max: 300, centre: 'CHF 180' },
];

test('path data: lines, relative commands, curves and arcs', () => {
  assert.deepEqual(pathOutlines('M0 0H10V10H0Z'), [[0, 0, 10, 0, 10, 10, 0, 10]]);
  assert.deepEqual(pathOutlines('m1 1l2 0 0 2-2 0z'), [[1, 1, 3, 1, 3, 3, 1, 3]]);
  // A circle from two arcs, with the flags written without separators as minifiers do.
  const [circle] = pathOutlines('M0 50a50 50 0 10100 0a50 50 0 10-100 0z', 2);
  assert.ok(Math.abs(areaOf(circle) - Math.PI * 2500) < 30);
  // A quarter circle as a cubic curve and as a smooth quadratic pair both stay inside their box.
  const [cubic] = pathOutlines('M0 0C0 55 45 100 100 100L0 100Z', 2);
  assert.ok(areaOf(cubic) > 1900 && areaOf(cubic) < 2300);
  const [smooth] = pathOutlines('M0 0Q50 0 50 50T100 100L0 100Z', 2);
  assert.ok(areaOf(smooth) > 4000 && areaOf(smooth) < 6000);
  // A lone line has no inside; as a stroke it is kept, and Z closes a stroke.
  assert.deepEqual(pathOutlines('M0 0L5 5'), []);
  assert.deepEqual(pathLines('M0 0L5 5'), [[0, 0, 5, 5]]);
  assert.deepEqual(pathLines('M0 0H4V4Z'), [[0, 0, 4, 0, 4, 4, 0, 0]]);
});

test('path data: faulty input is refused, not drawn', () => {
  for (const bad of ['10 10', 'M0 0L', 'M0 0X5 5', 'M0 0A5 5 0 2 0 9 9', 'M1e400 0L1 1'])
    assert.throws(() => pathOutlines(bad), /path/i, bad);
  assert.throws(() => pathOutlines('M0 0' + 'l1 1'.repeat(7000)), /too long/);
});

test('inside test follows the non-zero rule, so holes run the other way round', () => {
  const frame = [
    [0, 0, 10, 0, 10, 10, 0, 10],
    [3, 3, 3, 7, 7, 7, 7, 3],
  ];
  assert.equal(insidePolygons(frame, 1, 1), true);
  assert.equal(insidePolygons(frame, 5, 5), false);
  assert.equal(insidePolygons(frame, 11, 5), false);
});

test('ink: the mass of a drawing is its area', () => {
  const rect = new Ink(0.08);
  rect.rect(-1, -0.5, 2, 1);
  assert.ok(Math.abs(rect.dots.reduce((sum, dot) => sum + dot.mass, 0) - 2) < 1e-9);

  const disc = new Ink(0.06);
  const circle = [];
  for (let k = 0; k < 90; k++)
    circle.push(Math.cos((k / 90) * 2 * Math.PI), Math.sin((k / 90) * 2 * Math.PI));
  disc.shape([circle]);
  const mass = disc.dots.reduce((sum, dot) => sum + dot.mass, 0);
  assert.ok(Math.abs(mass - Math.PI) < 0.08, `disc mass ${mass}`);

  const ring = new Ink(0.07);
  ring.ringPart(0, 0, 0.7, 1.2, 0, 2 * Math.PI);
  const ringMass = ring.dots.reduce((sum, dot) => sum + dot.mass, 0);
  assert.ok(Math.abs(ringMass - Math.PI * (1.44 - 0.49)) < 0.01, `ring mass ${ringMass}`);

  const stroke = new Ink(0.07);
  stroke.stroke([0, 0, 1, 0, 1, 1], 0.1);
  const strokeMass = stroke.dots.reduce((sum, dot) => sum + dot.mass, 0);
  // Two units of line, 0.1 thick, plus two half-round ends.
  assert.ok(
    Math.abs(strokeMass - (0.2 + (Math.PI * 0.01) / 4)) < 1e-9,
    `stroke mass ${strokeMass}`,
  );
});

test('ink: thinning keeps the area', () => {
  const ink = new Ink(0.05);
  ink.rect(-1, -1, 2, 2);
  const thin = thinDots(ink.finish(), 100);
  assert.equal(thin.length, 100);
  assert.ok(Math.abs(thin.reduce((sum, dot) => sum + dot.mass, 0) - 4) < 1e-9);
  assert.ok(thin[0].spread > ink.spread);
});

test('texts: what the alphabet can write', () => {
  assert.equal(writtenText('chf 1’000.–'), "CHF 1'000.-");
  assert.equal(writtenText('  Prämie   élevée ☂ '), 'PRÄMIE ELEVEE');
  assert.equal(writtenText('3 × 2'), '3 x 2');
  assert.equal(writtenText('☂☂'), '');
  assert.equal(textLines('').lines.length, 0);
  assert.ok(textLines('CHF 300').width > textLines('CHF 30').width);
  // Every sign of the alphabet gives finite strokes.
  for (const char of "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÜ.,:'%+-=/!?<>()×") {
    const { lines, width } = textLines(char);
    assert.ok(lines.length > 0 && Number.isFinite(width), char);
    for (const line of lines) assert.ok(line.every(Number.isFinite) && line.length >= 4, char);
  }
});

test('cues: a clean copy of what is valid, null for what is not', () => {
  for (const bad of [
    null,
    undefined,
    42,
    '',
    'not json',
    '[]',
    {},
    { kind: 'pie' },
    { kind: 'icon', name: 'constructor' },
    { kind: 'icon', name: 'toString' },
    { kind: 'amount', text: '   ' },
    { kind: 'row', items: [{ icon: 'nope' }] },
    { kind: 'bars', bars: [{ value: 0 }] },
    { kind: 'bars', bars: [{ value: -5 }, { value: Infinity }, { value: 'x' }] },
    { kind: 'line', values: [1] },
    { kind: 'donut', parts: [] },
    { kind: 'split', parts: [{ value: 0 }] },
    { kind: 'meter', value: 5, max: 0 },
    { kind: 'meter', value: NaN, max: 10 },
    'x'.repeat(30000),
  ])
    assert.equal(readFigureSpec(bad), null, JSON.stringify(bad)?.slice(0, 60));

  assert.deepEqual(readFigureSpec('{"kind":"amount","text":"CHF 300","icon":"health","x":1}'), {
    kind: 'amount',
    text: 'CHF 300',
    icon: 'health',
  });
  // Texts are cut to length and cleaned of control characters; numbers count as texts.
  const long = readFigureSpec({
    kind: 'icon',
    name: 'home',
    amount: 300,
    caption: 'a\u0000b‮' + 'c'.repeat(500),
    alt: {},
  });
  assert.equal(long.amount, '300');
  assert.equal(long.caption.length, LIMITS.caption);
  assert.ok(long.caption.startsWith('abc'));
  assert.equal('alt' in long, false);
  // Lists are cut to length, faulty entries dropped, values limited.
  const bars = readFigureSpec({
    kind: 'bars',
    bars: [...Array.from({ length: 20 }, (_, i) => ({ value: i + 1, emphasis: 'loud' })), 7],
    highlight: 99,
  });
  assert.equal(bars.bars.length, LIMITS.bars);
  assert.deepEqual(bars.bars[0], { value: 1 });
  assert.equal('highlight' in bars, false);
  assert.equal(readFigureSpec({ kind: 'meter', value: 900, max: 300 }).value, 300);
  assert.equal(
    readFigureSpec({ kind: 'line', values: Array.from({ length: 500 }, (_, i) => i) }).values
      .length,
    LIMITS.linePoints,
  );
  // A highlight keeps pointing at the same part when parts before it are dropped as empty.
  assert.equal(figureFromCue({ kind: 'pie' }), null);
});

function assertFigureFits(figure, context) {
  assert.ok(figure.dots.length > 0 && figure.dots.length <= FIGURE_BUDGET, context);
  for (const dot of figure.dots) {
    for (const value of [dot.x, dot.y, dot.mass, dot.spread, dot.order])
      assert.ok(Number.isFinite(value), context);
    assert.ok(Math.hypot(dot.x, dot.y) < FIGURE_REACH * Math.SQRT2, context);
    assert.ok(Math.abs(dot.x) <= 1.62 && Math.abs(dot.y) <= 1.62, `${context} ${dot.x} ${dot.y}`);
    assert.ok(dot.mass > 0 && dot.spread > 0 && dot.order >= 0 && dot.order <= 1, context);
    assert.ok([0, 1, 2].includes(dot.tone), context);
  }
  assert.equal(typeof figure.alt, 'string');
  for (const label of figure.labels)
    assert.ok(Math.abs(label.x) <= 1.62 && Math.abs(label.y) <= 1.62, context);
}

test('figures: every kind stays within its dots and its box', () => {
  for (const cue of SAMPLE_CUES) {
    const spec = readFigureSpec(cue);
    assert.ok(spec, JSON.stringify(cue));
    const figure = buildFigure(spec);
    assertFigureFits(figure, cue.kind);
  }
  // A small budget is respected too.
  assert.ok(buildFigure(readFigureSpec(SAMPLE_CUES[0]), 80).dots.length <= 80);
});

test('figures: every pictogram can be drawn, alone and in the longest row', () => {
  for (const name of ICON_NAMES) {
    const figure = buildFigure({ kind: 'icon', name });
    assert.ok(figure.dots.length > 40 && figure.dots.length <= FIGURE_BUDGET, name);
  }
  const row = buildFigure({
    kind: 'row',
    arrows: true,
    items: ['money', 'clinic', 'abroad', 'calendar'].map((icon) => ({ icon, label: icon })),
  });
  assert.ok(row.dots.length <= FIGURE_BUDGET);
  assert.equal(row.labels.length, 4);
});

test('figures: the longest amount still fits', () => {
  const figure = buildFigure({
    kind: 'amount',
    text: 'CHF 99’999.95'.slice(0, LIMITS.amount),
    icon: 'money',
  });
  assert.ok(figure.dots.length <= FIGURE_BUDGET);
  assert.ok(figure.dots.every((dot) => Math.abs(dot.x) <= 1.62));
});

test('figures: a split bar keeps its dots when only the emphasis changes', () => {
  const parts = [{ value: 300 }, { value: 70 }, { value: 630 }];
  const first = buildFigure({ kind: 'split', parts, highlight: 0 });
  const second = buildFigure({ kind: 'split', parts, highlight: 1 });
  assert.equal(first.dots.length, second.dots.length);
  first.dots.forEach((dot, i) => {
    assert.equal(dot.x, second.dots[i].x);
    assert.equal(dot.y, second.dots[i].y);
  });
  assert.notDeepEqual(
    first.dots.map((dot) => dot.tone),
    second.dots.map((dot) => dot.tone),
  );
  // The smallest part is still there.
  const tiny = buildFigure({ kind: 'split', parts: [{ value: 1 }, { value: 100000 }] });
  assert.ok(tiny.dots.some((dot) => dot.x < -1.4));
});

test('figures: an amount is shown whole or not at all, never cut short', () => {
  const row = (amount) => ({ kind: 'row', items: [{ icon: 'home', amount }] });
  assert.equal(readFigureSpec(row('123' + ' '.repeat(157) + '4')), null);
  assert.equal(readFigureSpec(row(Number.NaN)), null);
  assert.equal(readFigureSpec(row(Number.POSITIVE_INFINITY)), null);
  assert.equal(readFigureSpec({ kind: 'amount', text: Number.NaN }), null);
  assert.equal(readFigureSpec(row('CHF 20')).items[0].amount, 'CHF 20');
});

test('figures: checklist entries, layers and points in time stay on one line', () => {
  const many = 'A\nB\nC\nD\nE\nF\nG\nH';
  const list = readFigureSpec({ kind: 'checklist', items: [{ mark: 'yes', label: many }] });
  assert.equal(list.items[0].label, 'A B C D E F G H');
  const layers = readFigureSpec({ kind: 'layers', layers: [many] });
  assert.equal(layers.layers[0], 'A B C D E F G H');
});

test('figures: an amount in a caption is never split over two lines', () => {
  assert.equal(
    keepTogether('Sie zahlen CHF 1’000 und 10 %.'),
    'Sie zahlen CHF\u00a01’000 und 10\u00a0%.',
  );
  assert.equal(keepTogether('CHF 15 par jour'), 'CHF\u00a015 par jour');
  assert.equal(keepTogether('Die CHF sind'), 'Die CHF sind');
  assert.equal(
    keepTogether('2’500 Franken, 300 francs, CHF –.50'),
    '2’500\u00a0Franken, 300\u00a0francs, CHF\u00a0–.50',
  );
  assert.equal(keepTogether('Die Frankenstein'), 'Die Frankenstein');
  assert.equal(
    keepTogether('la 36e séance, alla 13ª settimana'),
    'la 36e\u00a0séance, alla 13ª\u00a0settimana',
  );
  assert.equal(
    keepTogether('CHF −12.50 für 100 Tage, CHF 1’000 und'),
    'CHF\u00a0−12.50 für 100\u00a0Tage, CHF\u00a01’000 und',
  );
  assert.equal(
    keepTogether('bis 30. November, dès le 1er janvier, 3 Monate'),
    'bis 30.\u00a0November, dès le 1er\u00a0janvier, 3\u00a0Monate',
  );
  assert.equal(
    keepTogether('Rubrique « Documents » : ici ?'),
    'Rubrique «\u202fDocuments\u202f»\u202f: ici\u202f?',
  );
  assert.equal(
    figureFromCue({ kind: 'icon', name: 'home', caption: 'Beispiel: CHF 300' }).caption,
    'Beispiel: CHF\u00a0300',
  );
});

test('figures: the description names what is shown', () => {
  const figure = figureFromCue({
    kind: 'bars',
    bars: [
      { value: 370, label: 'You', valueLabel: 'CHF 370' },
      { value: 630, label: 'Insurer', valueLabel: 'CHF 630' },
    ],
    caption: 'Who pays',
  });
  assert.equal(figure.alt, 'Who pays, You CHF 370, Insurer CHF 630');
  assert.equal(figureFromCue({ kind: 'icon', name: 'home', alt: 'A house' }).alt, 'A house');
});

test('examples: every story in every language is a valid cue as written', () => {
  assert.ok(STORY_NAMES.length >= 6);
  assert.equal(exampleStory('nope', 'de'), null);
  assert.equal(exampleStory('constructor', 'de'), null);
  for (const name of STORY_NAMES)
    for (const locale of ['de', 'fr', 'it', 'en']) {
      const steps = exampleStory(name, locale);
      assert.ok(steps.length > 0);
      for (const step of steps) {
        assert.ok(step.seconds >= 2, `${name} ${locale}`);
        // Nothing is cut, dropped or changed by the checks: the example is within all limits.
        assert.deepEqual(readFigureSpec(step.cue), step.cue, `${name} ${locale}`);
        assert.ok(step.cue.caption, `${name} ${locale}`);
        buildFigure(step.cue);
      }
    }
});

test('gallery page lists exactly the pictograms and stories the library has', () => {
  const page = readFileSync(join(root, 'site/figures/index.html'), 'utf8');
  const icons = /const ICONS =\s*'([^']+)'/.exec(page)[1].split(' ');
  assert.deepEqual(icons, ICON_NAMES);
  const stories = /const STORIES = \{([^}]+)\}/.exec(page)[1];
  assert.deepEqual(
    [...stories.matchAll(/^\s*(\w+):/gm)].map((match) => match[1]),
    STORY_NAMES,
  );
});

test('fluid: evenly spread mass gives a solid shape of that area', () => {
  const fluid = new Fluid(1.85, 3);
  const ink = new Ink(0.08);
  ink.rect(-1, -0.5, 2, 1);
  for (const dot of ink.dots) fluid.add(0, dot.x, dot.y, dot.mass, dot.spread);
  assert.equal(fluid.has(0), true);
  assert.equal(fluid.has(1), false);
  const ctx = recorder();
  ctx.beginPath();
  fluid.trace(0, ctx, 0, 0, 100);
  fluid.trace(1, ctx, 0, 0, 100);
  ctx.fill();
  const area = ctx.fills[0].pieces.reduce((sum, piece) => sum + areaOf(piece), 0) / 10000;
  assert.ok(Math.abs(area - 2) < 0.08, `area ${area}`);
  // All pieces run the same way round, so that they fill as one shape without seams.
  for (const piece of ctx.fills[0].pieces) {
    let signed = 0;
    for (let i = 0; i < piece.length; i += 2) {
      const j = (i + 2) % piece.length;
      signed += piece[i] * piece[j + 1] - piece[j] * piece[i + 1];
    }
    assert.ok(signed >= 0);
  }
  fluid.clear();
  assert.equal(fluid.has(0), false);
  // Mass outside the grid, or none at all, is simply ignored.
  fluid.add(0, 50, 50, 1, 0.1);
  fluid.add(0, 0, 0, 0, 0.1);
  fluid.add(0, 0, 0, NaN, 0.1);
  assert.equal(fluid.has(0), false);
});

/** The area of everything a layer of the fluid draws, in body radii squared, and the pieces themselves. */
function tracedArea(fluid, layer) {
  const ctx = recorder();
  ctx.beginPath();
  fluid.trace(layer, ctx, 0, 0, 100);
  ctx.fill();
  const pieces = ctx.fills[0].pieces;
  return { area: pieces.reduce((sum, piece) => sum + areaOf(piece), 0) / 10000, pieces };
}

test('ink: every drawing keeps the exact shape its dots stand for', () => {
  const ink = new Ink(0.07);
  ink.tone = 1;
  ink.stroke([0, 0, 1, 0], 0.1);
  ink.tone = 2;
  ink.rect(-1, -1, 0.5, 0.5);
  ink.ringPart(0, 0, 0.7, 1.2, 0, 1, 0.04);
  ink.shape([[0, 0, 1, 0, 0, 1]]);
  assert.deepEqual(
    ink.forms.map((form) => [form.kind, form.tone]),
    [
      ['line', 1],
      ['area', 2],
      ['area', 2],
      ['area', 2],
    ],
  );
  for (const dot of ink.dots) assert.equal(ink.forms[dot.form].tone, dot.tone);
  // A box has its corners rounded a little and keeps nearly all of its area.
  const box = areaOf(ink.forms[1].polygons[0]);
  assert.ok(box < 0.25 && box > 0.245, `box ${box}`);
  // A whole ring is two circles, the inner one a hole; a part of one is a single outline.
  const whole = new Ink(0.07);
  whole.ringPart(0, 0, 0.7, 1.2, 0, 2 * Math.PI);
  assert.equal(whole.forms[0].polygons.length, 2);
  assert.equal(insidePolygons(whole.forms[0].polygons, 0, -0.95), true);
  assert.equal(insidePolygons(whole.forms[0].polygons, 0, 0), false);
  const part = ink.forms[2].polygons;
  assert.equal(part.length, 1);
  assert.equal(insidePolygons(part, 0.95 * Math.sin(0.5), -0.95 * Math.cos(0.5)), true);
  assert.equal(insidePolygons(part, 0.95 * Math.sin(1.2), -0.95 * Math.cos(1.2)), false);

  // Dots laid out by hand have a form only if they are given one.
  const own = new Ink(0.07);
  own.dot(0, 0, 1);
  own.part(own.form({ kind: 'line', points: [0, 0], thickness: 0.3 })).dot(0, 0, 0.07);
  assert.equal(own.dots[0].form, undefined);
  assert.equal(own.dots[1].form, 0);

  // In the figures of the library, every dot is part of an exact shape of its own colour.
  for (const cue of SAMPLE_CUES) {
    const figure = figureFromCue(cue);
    assert.ok(figure.forms.length > 0, cue.kind);
    for (const dot of figure.dots) assert.equal(figure.forms[dot.form]?.tone, dot.tone, cue.kind);
  }
});

test('fluid: an exact shape is drawn as it is, and as far as its ink is there', () => {
  const fluid = new Fluid(1.85, 3);
  // A thick line with round ends, and a box with a hole in it.
  const forms = [
    { kind: 'line', tone: 0, points: [-1, -0.8, 0.5, -0.8], thickness: 0.2 },
    {
      kind: 'area',
      tone: 1,
      polygons: [
        [-1, 0, 1, 0, 1, 1, -1, 1],
        [-0.5, 0.25, -0.5, 0.75, 0.5, 0.75, 0.5, 0.25],
      ],
    },
  ];
  fluid.hold(fluid.cast(forms));
  fluid.blend(false);
  assert.equal(fluid.has(0) && fluid.has(1), true);
  assert.equal(fluid.has(2), false);
  const line = tracedArea(fluid, 0);
  assert.ok(Math.abs(line.area - (1.5 * 0.2 + Math.PI * 0.01)) < 0.002, `line ${line.area}`);
  // No point of what is drawn lies outside the line.
  for (const piece of line.pieces)
    for (let i = 0; i < piece.length; i += 2) {
      const x = Math.min(0.5, Math.max(-1, piece[i] / 100));
      const away = Math.hypot(piece[i] / 100 - x, piece[i + 1] / 100 + 0.8);
      assert.ok(away < 0.1 + 0.001, `${away} from the line`);
    }
  const box = tracedArea(fluid, 1);
  assert.ok(Math.abs(box.area - 1.5) < 0.004, `box ${box.area}`);
  // Nothing outside the box and nothing in the hole, but for a sharp corner cut a little short.
  const slack = 0.006;
  for (const piece of box.pieces)
    for (let i = 0; i < piece.length; i += 2) {
      const x = piece[i] / 100,
        y = piece[i + 1] / 100;
      assert.ok(x > -1 - slack && x < 1 + slack && y > -slack && y < 1 + slack);
      assert.ok(!(Math.abs(x) < 0.5 - slack && y > 0.25 + slack && y < 0.75 - slack));
    }
  // A shape can swell and shrink a little.
  fluid.clear();
  fluid.blend(false, () => 0.01, 0.01);
  const swollen = tracedArea(fluid, 0).area;
  assert.ok(Math.abs(swollen - (1.5 * 0.22 + Math.PI * 0.0121)) < 0.002, `swollen ${swollen}`);

  // While a figure forms, its shape is there as far as its ink is.
  const ink = new Ink(0.08);
  ink.rect(-1, -0.5, 2, 1);
  const whole = areaOf(ink.forms[0].polygons[0]);
  fluid.hold(fluid.cast(ink.forms));
  for (const dot of ink.dots) fluid.soak(0, dot.x, dot.y, dot.mass, dot.spread);
  const formed = (share, side = 1) => {
    fluid.clear();
    for (const dot of ink.dots)
      if (dot.x < -1 + 2 * share) fluid.wet(side, 0, dot.x, dot.y, dot.mass, dot.spread);
    fluid.blend(true);
    return tracedArea(fluid, 0).area;
  };
  assert.equal(formed(0), 0);
  assert.ok(Math.abs(formed(1) - whole) < 0.002, `all of it ${formed(1)} of ${whole}`);
  const half = formed(0.5);
  assert.ok(Math.abs(half - whole / 2) < 0.08, `half of it ${half}`);
  const quarter = formed(0.25);
  assert.ok(quarter > 0.3 && quarter < half - 0.3, `a quarter of it ${quarter}`);
  // Ink that is only partly there makes the shape thinner, not ragged: all of it at
  // three quarters is a box a little smaller.
  fluid.clear();
  for (const dot of ink.dots) fluid.wet(1, 0, dot.x, dot.y, dot.mass * 0.75, dot.spread);
  fluid.blend(true);
  const thin = tracedArea(fluid, 0).area;
  assert.ok(thin < whole - 0.05 && thin > whole * 0.8, `thinner ${thin}`);
  // Settled, it shows whole whatever ink is there.
  fluid.clear();
  fluid.blend(false);
  assert.ok(Math.abs(tracedArea(fluid, 0).area - whole) < 0.002);

  // Cut short: what shows is kept as a shape of its own, whole with the ink that is there.
  formed(0.5);
  fluid.freeze();
  assert.ok(Math.abs(formed(0.5, 0) - half) < 0.01, `kept ${formed(0.5, 0)} of ${half}`);
  assert.ok(formed(0.25, 0) < half - 0.3);
  // Once it is forgotten, nothing of it is left.
  fluid.forget();
  assert.equal(formed(0.5, 0), 0);
});

/**
 * Smallest clear space between any two drops that are showing on their own. A drop whose
 * ink is in the fluid, on its way to a shape or from one, may flow into its neighbours.
 */
function smallestGap(field) {
  const alone = (i) => field.radius[i] > 0 && field.mass[i] === 0;
  let smallest = Infinity;
  for (let i = 0; i < field.count; i++) {
    if (!alone(i)) continue;
    for (let j = i + 1; j < field.count; j++) {
      if (!alone(j)) continue;
      const gap =
        Math.hypot(field.x[i] - field.x[j], field.y[i] - field.y[j]) -
        field.radius[i] -
        field.radius[j];
      if (gap < smallest) smallest = gap;
    }
  }
  return smallest;
}

test('orb: turns into a figure and back, and drops on their own never touch on the way', () => {
  const field = new OrbField();
  const plain = new OrbField();
  const figure = figureFromCue(SAMPLE_CUES[1]);
  field.update(10);
  assert.equal(field.figure, null);
  field.show(figure, 10);
  assert.equal(field.figure, figure);
  for (let time = 10; time <= 11.4; time += 0.05) {
    field.update(time, Infinity, 0.6);
    assert.ok(smallestGap(field) >= ORB_GAP - 1e-4, `gap at ${time}`);
    for (let i = 0; i < field.count; i++) {
      assert.ok(Number.isFinite(field.x[i]) && Number.isFinite(field.y[i]));
      assert.ok(field.radius[i] >= 0 && field.radius[i] <= 0.0701 && field.mass[i] >= 0);
    }
  }
  // Formed: the blobs with a place are part of the shape, the others rest, and the area is the figure's.
  field.update(12);
  let placed = 0,
    mass = 0;
  for (let i = 0; i < field.count; i++) {
    assert.equal(field.radius[i], 0);
    if (field.mass[i] > 0) placed++;
    mass += field.mass[i];
  }
  assert.equal(placed, figure.dots.length);
  const figureMass = figure.dots.reduce((sum, dot) => sum + dot.mass, 0);
  assert.ok(Math.abs(mass - figureMass) < figureMass * 0.06);

  // And back: afterwards it is exactly the orb it would have been anyway.
  field.show(null, 14);
  field.update(14.6, Infinity, 0.3);
  assert.ok(smallestGap(field) >= ORB_GAP - 1e-4);
  field.update(16, Infinity, 0.3);
  plain.update(16, Infinity, 0.3);
  assert.deepEqual(Array.from(field.x), Array.from(plain.x));
  assert.deepEqual(Array.from(field.radius), Array.from(plain.radius));
  assert.ok(field.mass.every((value) => value === 0) && field.tone.every((value) => value === 0));
});

test('orb: a figure with the same dots moves nothing, only the colours change', () => {
  const field = new OrbField();
  const parts = [{ value: 300 }, { value: 70 }, { value: 630 }];
  const first = buildFigure({ kind: 'split', parts, highlight: 0 });
  const second = buildFigure({ kind: 'split', parts, highlight: 1 });
  field.update(5);
  field.show(first, 5, 0);
  field.update(5);
  const before = { x: Array.from(field.x), y: Array.from(field.y), tone: Array.from(field.tone) };
  field.show(second, 5, 0);
  field.update(5);
  assert.deepEqual(Array.from(field.x), before.x);
  assert.deepEqual(Array.from(field.y), before.y);
  assert.notDeepEqual(Array.from(field.tone), before.tone);
});

test('orb: a change can be cut short at any moment', () => {
  const field = new OrbField({ dots: 200 });
  const figures = SAMPLE_CUES.map((cue) => figureFromCue(cue));
  let time = 3;
  field.update(time, 0.4);
  for (let round = 0; round < 40; round++) {
    // A new figure, or the orb, long before the last change has finished.
    field.show(round % 5 === 4 ? null : figures[round % figures.length], time);
    for (let step = 0; step < 3; step++) {
      time += 0.11;
      field.update(time, Infinity, round % 2);
      assert.ok(smallestGap(field) >= ORB_GAP - 1e-4, `gap in round ${round}`);
      for (let i = 0; i < field.count; i++)
        assert.ok(Number.isFinite(field.x[i] + field.y[i] + field.radius[i] + field.mass[i]));
    }
  }
  // 200 blobs for a figure of more dots: thinned out, but the area stays.
  const figure = figures[0];
  field.show(figure, time, 0);
  field.update(time);
  const mass = field.mass.reduce((sum, value) => sum + value, 0);
  const figureMass = figure.dots.reduce((sum, dot) => sum + dot.mass, 0);
  assert.ok(Math.abs(mass - figureMass) < figureMass * 0.06);
});

test('orb: draws the plain orb in one colour and a figure in up to three', () => {
  const field = new OrbField({ color: '#111111', accent: '#222222' });
  const ctx = recorder();
  field.draw(ctx, 200, 200, 100, 8);
  assert.equal(ctx.fills.length, 1);
  assert.equal(ctx.fills[0].color, '#111111');
  assert.ok(ctx.fills[0].pieces.length > 100);

  field.show(buildFigure({ kind: 'meter', value: 1, max: 4 }), 8, 0);
  ctx.fills.length = 0;
  field.draw(ctx, 200, 200, 100, 8);
  assert.deepEqual(
    ctx.fills.map((fill) => [fill.color, fill.alpha < 1]),
    [
      ['#111111', true],
      ['#111111', false],
      ['#222222', false],
    ],
  );
  assert.ok(ctx.fills[0].pieces.length > 0 && ctx.fills[2].pieces.length > 0);
  assert.equal(ctx.globalAlpha, 1);
  // Nothing is drawn outside the canvas the component provides (1.7 radii from the centre).
  for (const fill of ctx.fills)
    for (const piece of fill.pieces)
      for (let i = 0; i < piece.length; i += 2)
        assert.ok(Math.abs(piece[i] - 200) <= 170 && Math.abs(piece[i + 1] - 200) <= 170);
});

test('welcome: captions and figure marks are in order and within the recording', () => {
  assert.ok(WELCOME.seconds >= 30 && WELCOME.seconds <= 60, `${WELCOME.seconds} s`);
  // The recording is there, and about as long as its timings say (40 kbit/s).
  const bytes = readFileSync(join(root, 'projects/voicebot-element/src/app/speech/welcome.mp3'));
  assert.ok(Math.abs(bytes.length / 5000 - WELCOME.seconds) < 1.5, `${bytes.length} bytes`);
  for (const list of [WELCOME.cues, WELCOME.marks]) {
    assert.ok(list.length > 0);
    list.forEach((item, i) => {
      assert.ok(item.at >= 0 && item.at < WELCOME.seconds);
      if (i) assert.ok(item.at > list[i - 1].at);
    });
  }
  // The captions are the spoken text, a few words at a time.
  assert.equal(WELCOME.cues.map((cue) => cue.text).join(' '), WELCOME.text);
  for (const cue of WELCOME.cues) assert.ok(cue.text.split(' ').length <= 3, cue.text);
  assert.match(WELCOME.text, /Cassie/);
  // It ends as the orb, before the last words are over.
  assert.equal(WELCOME.marks.at(-1).figure, 'orb');
});

test('welcome: every mark has its figure, in every language', () => {
  const marked = new Set(WELCOME.marks.map((mark) => mark.figure));
  assert.deepEqual(
    [...marked].filter((name) => name !== 'orb').sort(),
    [...WELCOME_FIGURES].sort(),
  );
  assert.equal(welcomeFigure('orb', 'de'), null);
  assert.equal(welcomeFigure(null, 'de'), null);
  assert.equal(welcomeFigure('constructor', 'de'), null);
  for (const locale of ['de', 'fr', 'it', 'en'])
    for (const name of WELCOME_FIGURES) {
      const cue = welcomeFigure(name, locale);
      // Within all limits of the cue format: the checks change nothing.
      assert.deepEqual(readFigureSpec(cue), cue, `${name} ${locale}`);
      assert.ok(buildFigure(cue).dots.length <= FIGURE_BUDGET);
    }
  // The steps of the bill keep their dots: only colours and words change between them.
  const steps = ['first', 'share', 'second', 'third'].map((name) =>
    buildFigure(welcomeFigure(name, 'de')),
  );
  for (const step of steps.slice(1)) {
    assert.equal(step.dots.length, steps[0].dots.length);
    step.dots.forEach((dot, i) => {
      assert.equal(dot.x, steps[0].dots[i].x);
      assert.equal(dot.y, steps[0].dots[i].y);
    });
  }
  // The example adds up: 300 + 10 % of 700 = 370, and 630 for the insurer.
  const [you, insurer] = welcomeFigure('total', 'en').bars.map((bar) => bar.value);
  assert.equal(you, 300 + (1000 - 300) / 10);
  assert.equal(you + insurer, 1000);
});

test('welcome: what is shown at a moment of the recording', () => {
  const line = {
    lang: 'de',
    text: 'a b c',
    seconds: 3,
    cues: [
      { at: 0.5, text: 'a b' },
      { at: 2, text: 'c' },
    ],
    marks: [
      { at: 1, figure: 'bill' },
      { at: 2.5, figure: 'orb' },
    ],
  };
  assert.equal(cueAt(line, -1), null);
  assert.equal(cueAt(line, 0.2), null);
  assert.equal(cueAt(line, 0.5).text, 'a b');
  assert.equal(cueAt(line, 3.5).text, 'c'); // lingers a moment after the last word
  assert.equal(cueAt(line, 9), null);
  assert.equal(cueAt(line, Infinity), null);
  assert.equal(markAt(line, 0.9), null);
  assert.equal(markAt(line, 1), 'bill');
  assert.equal(markAt(line, 2.6), 'orb');
  assert.equal(markAt(line, 3.1), null);
  assert.equal(markAt(line, NaN), null);
  assert.equal(markAt({ ...line, marks: undefined }, 1), null);
});

test('cues: an amount is written whole or not at all', () => {
  // Too long, or with a sign the orb cannot write: a part of an amount is a different amount.
  for (const text of ['CHF 123456789', '≤ CHF 300', 'CHF 300 🙂', 'a\u0000b'])
    assert.equal(readFigureSpec({ kind: 'amount', text }), null, text);
  assert.equal(readFigureSpec({ kind: 'icon', name: 'home', amount: 'CHF 123456789' }), null);
  assert.deepEqual(readFigureSpec({ kind: 'icon', name: 'home', amount: '' }), {
    kind: 'icon',
    name: 'home',
  });
  assert.equal(readFigureSpec({ kind: 'amount', text: ' CHF 1’000.50 ' }).text, 'CHF 1’000.50');
  assert.equal(readFigureSpec({ kind: 'amount', text: 'Prämie' }).text, 'Prämie');
  // Other texts may be cut, and then say so.
  const cut = readFigureSpec({ kind: 'icon', name: 'home', caption: 'CHF 1200 '.repeat(40) });
  assert.equal(cut.caption.length <= LIMITS.caption, true);
  assert.ok(cut.caption.endsWith('…'));
  // However long the text that was sent, only its beginning is looked at.
  const huge = readFigureSpec({ kind: 'icon', name: 'home', caption: 'x'.repeat(5_000_000) });
  assert.equal(huge.caption.length, LIMITS.caption);
});

test('cues: what is pointed out stays the same entry when others are left out', () => {
  const split = readFigureSpec({
    kind: 'split',
    parts: [{ value: 0 }, { value: 70, label: 'You' }, { value: 630, label: 'Insurer' }],
    highlight: 1,
  });
  assert.equal(split.parts[split.highlight].label, 'You');
  // The entry pointed at is gone: nothing is pointed out.
  const gone = readFigureSpec({
    kind: 'donut',
    parts: [{ value: 0 }, { value: 70 }, { value: 630 }],
    highlight: 0,
  });
  assert.equal('highlight' in gone, false);
  const row = readFigureSpec({
    kind: 'row',
    items: [{ icon: 'nope' }, { icon: 'home' }, { icon: 'phone' }],
    highlight: 2,
  });
  assert.equal(row.items[row.highlight].icon, 'phone');
  const bars = readFigureSpec({
    kind: 'bars',
    bars: ['x', { value: 5 }, { value: 9 }],
    highlight: 1,
  });
  assert.equal(bars.bars[bars.highlight].value, 5);
});

test('cues: numbers too large to draw are left out', () => {
  assert.equal(readFigureSpec({ kind: 'line', values: [-1e308, 1e308] }), null);
  const line = buildFigure(readFigureSpec({ kind: 'line', values: [-9e11, 0, 9e11] }));
  assert.ok(line.dots.every((dot) => Number.isFinite(dot.x) && Number.isFinite(dot.y)));
});

test('figures: one without words is still described', () => {
  assert.equal(figureFromCue({ kind: 'icon', name: 'home' }).alt, 'home');
  assert.equal(figureFromCue({ kind: 'meter', value: 70, max: 700 }).alt, '70 / 700');
  assert.equal(
    figureFromCue({ kind: 'row', items: [{ icon: 'home' }, { icon: 'phone', label: 'Call' }] }).alt,
    'home, Call',
  );
});

test('orb: back from a figure at once, it is the whole orb again', () => {
  // As with reduced motion: no flight, the new picture is simply there.
  const field = new OrbField({ color: '#111111' });
  const plain = new OrbField({ color: '#111111' });
  field.show(buildFigure({ kind: 'meter', value: 1, max: 4 }), 8, 0);
  field.settle();
  field.update(8);
  field.show(null, 8, 0);
  field.settle();
  assert.ok(field.tone.every((value) => value === 0) && field.mass.every((value) => value === 0));
  const ctx = recorder(),
    expected = recorder();
  field.draw(ctx, 200, 200, 100, 8);
  plain.draw(expected, 200, 200, 100, 8);
  assert.equal(ctx.fills.length, 1);
  assert.equal(ctx.fills[0].pieces.length, expected.fills[0].pieces.length);
});

/** How much a change of each colour is seen on white: the brand colour, the accent, the pale one. */
const SEEN = [1, 1.5, 0.35];

/**
 * The picture as it is drawn, as a grid of points per colour: 1 where there is shape or a
 * drop, 0 where there is none, in between on an edge. The shapes are read from the fluid
 * that `draw` has just filled, on its own grid.
 */
function pictureOf(field, time) {
  field.draw(recorder(), 0, 0, 1, time);
  const fluid = field.fluid;
  const points = Math.round(Math.sqrt(fluid.height[0].length));
  const cell = (2 * fluid.reach) / (points - 1);
  const layer = points * points;
  const grid = new Float32Array(layer * fluid.height.length);
  for (let tone = 0; tone < fluid.height.length; tone++) {
    if (!fluid.has(tone)) continue;
    const height = fluid.height[tone];
    for (let p = 0; p < layer; p++) {
      grid[tone * layer + p] = Math.min(1, Math.max(0, (height[p] - 1) * 4 + 0.5));
    }
  }
  for (let i = 0; i < field.count; i++) {
    const r = field.radius[i] / cell;
    if (!(r > 0)) continue;
    const cx = (field.x[i] + fluid.reach) / cell,
      cy = (field.y[i] + fluid.reach) / cell;
    for (let y = Math.max(0, Math.floor(cy - r - 1)); y <= Math.min(points - 1, cy + r + 1); y++) {
      for (
        let x = Math.max(0, Math.floor(cx - r - 1));
        x <= Math.min(points - 1, cx + r + 1);
        x++
      ) {
        const cover = Math.min(1, Math.max(0, r - Math.hypot(x - cx, y - cy) + 0.5));
        const at = field.tone[i] * layer + y * points + x;
        if (cover > grid[at]) grid[at] = cover;
      }
    }
  }
  return { grid, layer };
}

/**
 * How much of a change has been seen after each share of its time: how much of the picture
 * differs from one moment to the next, added up. The orb's own flowing is held still, so
 * that only the change is measured.
 */
function seenOf(from, to, steps = 50, flowing = false) {
  const field = new OrbField();
  const place = field.place.bind(field);
  if (!flowing) field.place = (time, ...rest) => place(10, ...rest);
  field.update(10);
  if (from) {
    field.show(from, 10, 0);
    field.update(10);
  }
  field.show(to, 10);
  const rate = [];
  let before = pictureOf(field, 10);
  for (let n = 1; n <= steps; n++) {
    // Not quite to the end: once a change to the orb is over, the fluid is no longer filled.
    const now = pictureOf(field, 10 + (n / steps) * MORPH_SECONDS * 0.99999);
    let change = 0;
    for (let p = 0; p < now.grid.length; p++) {
      change += Math.abs(now.grid[p] - before.grid[p]) * SEEN[Math.floor(p / now.layer)];
    }
    rate.push(change);
    before = now;
  }
  const all = rate.reduce((sum, value) => sum + value, 0);
  const seen = [0];
  for (const value of rate) seen.push(seen.at(-1) + value / all);
  return { rate, seen: (share) => seen[Math.round(share * steps)] };
}

test('orb: every change is slowest at its start and end and fastest in the middle', () => {
  const [home, health, thousand, ten, row, chat, bars, line, ring, split, meter] = SAMPLE_CUES.map(
    (cue) => figureFromCue(cue),
  );
  const changes = {
    'orb to bars': [null, bars],
    'orb to an icon with an amount': [null, health],
    'bars to a ring': [bars, ring],
    'ring to an amount': [ring, ten],
    'amount to an icon': [ten, home],
    'line to a split bar': [line, split],
    'a sequence to an amount': [chat, ten],
    'a row to a meter': [row, meter],
    'amount to a split bar': [thousand, split],
    'bars to the orb': [bars, null],
    'amount to the orb': [ten, null],
    'line to the orb': [line, null],
  };
  let offs = 0;
  for (const [name, [from, to]] of Object.entries(changes)) {
    const { rate, seen } = seenOf(from, to);
    // The share seen follows the curve, whatever the two pictures are.
    let worst = 0;
    for (const share of [0.1, 0.25, 0.4, 0.5, 0.6, 0.75, 0.9]) {
      const off = Math.abs(seen(share) - changeEase(share));
      assert.ok(off < 0.16, `${name}: ${seen(share).toFixed(3)} seen after ${share} of the time`);
      worst = Math.max(worst, off);
    }
    offs += worst;
    // Hardly anything in the first and the last tenth, most of it in the middle.
    assert.ok(seen(0.1) < 0.04 && 1 - seen(0.9) < 0.04, `${name}: slow at both ends`);
    assert.ok(seen(0.3) < 0.3 && seen(0.7) > 0.7, `${name}: most of it in the middle`);
    const fifths = [0, 1, 2, 3, 4].map((k) => seen((k + 1) / 5) - seen(k / 5));
    assert.ok(fifths[0] < fifths[1] && fifths[1] < fifths[2], `${name}: speeds up to the middle`);
    assert.ok(fifths[2] > fifths[3] && fifths[3] > fifths[4], `${name}: slows down from it`);
    // Fluid: in between, the change never falls to half of what it is before and after.
    // (Where next to nothing changes any more, a ripple in the last of it is no second wave.)
    const most = Math.max(...rate);
    for (let n = Math.round(rate.length * 0.2); n < rate.length * 0.8; n++) {
      const around = Math.min(Math.max(...rate.slice(0, n)), Math.max(...rate.slice(n + 1)));
      if (around < 0.15 * most) continue;
      assert.ok(rate[n] > 0.5 * around, `${name}: a lull after ${n / rate.length} of the time`);
    }
  }
  assert.ok(offs / Object.keys(changes).length < 0.08, 'close to the curve on the whole');
  // With the orb flowing as it does, the change still has its middle in the middle.
  const flowing = seenOf(null, bars, 50, true).seen;
  assert.ok(flowing(0.3) < 0.35 && flowing(0.7) > 0.65);
  // The curve itself: still at both ends, the same in both halves, steepest half-way.
  assert.equal(changeEase(0), 0);
  assert.equal(changeEase(1), 1);
  assert.equal(changeEase(0.5), 0.5);
  for (const p of [0.05, 0.2, 0.35]) {
    assert.ok(Math.abs(changeEase(p) + changeEase(1 - p) - 1) < 1e-12);
    assert.ok(changeEase(p + 0.01) - changeEase(p) < changeEase(0.51) - changeEase(0.5));
  }
});

test('orb: no single blob races, also where only a part of a figure changes', () => {
  const frames = 78;
  let steps = 0;
  for (const name of STORY_NAMES) {
    const figures = [
      null,
      ...exampleStory(name, 'en').map((step) => figureFromCue(step.cue)),
      null,
    ];
    for (let k = 1; k < figures.length; k++) {
      const field = new OrbField();
      const place = field.place.bind(field);
      field.place = (time, ...rest) => place(10, ...rest);
      field.update(10);
      if (figures[k - 1]) {
        field.show(figures[k - 1], 10, 0);
        field.update(10);
      }
      field.show(figures[k], 10);
      const title = `${name}, step ${k}`;
      // The course of the change: from 0 to 1, never back, and nowhere steep.
      const pace = Array.from(field.pace);
      assert.equal(pace[0], 0);
      assert.equal(pace.at(-1), 1);
      for (let n = 1; n < pace.length; n++) {
        const step = (pace[n] - pace[n - 1]) * (pace.length - 1);
        assert.ok(step >= 0 && step <= 1.5 + 1e-4, `${title}: the course at ${n}`);
      }
      // Blobs set off one after the other, so a shape is poured from one place to the next:
      // how much moves in all, in every tenth of the time, and how long each blob that is
      // to be seen takes for the middle nine tenths of its way.
      const moved = new Array(10).fill(0);
      const way = new Float32Array(field.count);
      const course = [];
      let x = Float32Array.from(field.x),
        y = Float32Array.from(field.y);
      for (let n = 1; n <= frames; n++) {
        field.update(10 + (n / frames) * MORPH_SECONDS * 0.99999);
        const tenth = Math.min(9, Math.floor(((n - 0.5) / frames) * 10));
        const seen = new Uint8Array(field.count);
        for (let i = 0; i < field.count; i++) {
          const step = Math.hypot(field.x[i] - x[i], field.y[i] - y[i]);
          way[i] += step;
          if (!(field.radius[i] > 0.004 || field.mass[i] > 0)) continue;
          seen[i] = 1;
          moved[tenth] += step;
        }
        course.push({ way: Float32Array.from(way), seen });
        x = Float32Array.from(field.x);
        y = Float32Array.from(field.y);
      }
      const middle = Math.max(...moved.slice(3, 7));
      if (middle < 3) continue; // nothing moves but the figure's own sway: only colours change
      steps++;
      const shown = moved.map((sum) => (sum / middle).toFixed(2)).join(' ');
      assert.ok(Math.max(moved[0], moved[9]) < 0.35 * middle, `${title}: ends ${shown}`);
      assert.ok(Math.max(moved[1], moved[8]) < 0.9 * middle, `${title}: near the ends ${shown}`);
      // Each on its own starts slowly, is fastest half-way and lands slowly, and none is in
      // a hurry: a flight of any length takes at least a quarter of the time of the change.
      for (let i = 0; i < field.count; i++) {
        if (way[i] < 0.3) continue;
        const sets = course.findIndex((at) => at.way[i] > 0.05 * way[i]);
        const lands = course.findIndex((at) => at.way[i] > 0.95 * way[i]);
        if (!course.slice(sets, lands + 1).some((at) => at.seen[i])) continue;
        assert.ok(
          lands - sets >= 0.25 * frames,
          `${title}: blob ${i} flies ${lands - sets} frames`,
        );
      }
    }
  }
  assert.ok(steps >= 15);
});

/** How much of the picture is filled, in body radii squared (see pictureOf). */
function inkOf(field, time) {
  const { grid, layer } = pictureOf(field, time);
  const cell = (2 * field.fluid.reach) / (Math.round(Math.sqrt(layer)) - 1);
  let filled = 0;
  for (let p = 0; p < layer; p++) {
    filled += Math.max(grid[p], grid[layer + p], grid[2 * layer + p]);
  }
  return filled * cell * cell;
}

test('orb: a picture never thins out while it changes', () => {
  const [, health, thousand, , , , bars, line, ring, split, meter] = SAMPLE_CUES.map((cue) =>
    figureFromCue(cue),
  );
  const changes = {
    'orb to bars': [null, bars],
    'orb to an icon with an amount': [null, health],
    'bars to a split bar': [bars, split],
    'split bar to a meter': [split, meter],
    'ring to bars': [ring, bars],
    'line to an amount': [line, thousand],
    'bars to the orb': [bars, null],
    'amount to the orb': [thousand, null],
  };
  for (const [name, [from, to]] of Object.entries(changes)) {
    const field = new OrbField();
    const place = field.place.bind(field);
    field.place = (time, ...rest) => place(10, ...rest);
    field.update(10);
    if (from) {
      field.show(from, 10, 0);
      field.update(10);
    }
    const before = inkOf(field, 10);
    field.show(to, 10);
    const inks = [];
    for (let n = 1; n <= 40; n++) inks.push(inkOf(field, 10 + (n / 40) * MORPH_SECONDS * 0.99999));
    field.update(10 + MORPH_SECONDS + 0.1);
    const after = inkOf(field, 10 + MORPH_SECONDS + 0.1);
    // As much as the smaller of the two pictures all the way, give or take a little where
    // drops lie on one another or stand apart; never the cloud of specks it once was.
    const least = Math.min(...inks);
    assert.ok(
      least > 0.72 * Math.min(before, after),
      `${name}: ${least.toFixed(2)} of ${before.toFixed(2)} and ${after.toFixed(2)}`,
    );
    assert.ok(Math.max(...inks) < 1.25 * Math.max(before, after), `${name}: never swollen`);
  }
});

test('orb: what is already where the next figure needs it stays there', () => {
  const values = [300, 500, 1000, 1500, 2000, 2500];
  const first = buildFigure({ kind: 'bars', bars: values.map((value) => ({ value })) });
  // One bar in the middle changes; the largest stays, and so does the scale.
  const second = buildFigure({
    kind: 'bars',
    bars: values.map((value, n) => ({ value: n === 3 ? 700 : value })),
  });
  const field = new OrbField();
  field.update(5);
  field.show(first, 5, 0);
  field.update(5);
  const before = { x: Array.from(field.x), y: Array.from(field.y), mass: Array.from(field.mass) };
  field.show(second, 5, 0);
  field.update(5);
  let placed = 0,
    stayed = 0;
  for (let i = 0; i < field.count; i++) {
    if (!(before.mass[i] > 0)) continue;
    placed++;
    if (Math.hypot(field.x[i] - before.x[i], field.y[i] - before.y[i]) < 1e-6) stayed++;
  }
  // Only the blobs of the bar that got shorter have anywhere to go.
  assert.ok(stayed > 0.8 * placed, `${stayed} of ${placed} stayed`);
  // A blob the new figure has no dot for goes into it all the same and adds nothing there.
  const mass = field.mass.reduce((sum, value) => sum + value, 0);
  const figureMass = second.dots.reduce((sum, dot) => sum + dot.mass, 0);
  assert.ok(Math.abs(mass - figureMass) < figureMass * 0.06);
  assert.ok(field.radius.every((value) => value === 0));
});

test('orb: a change cut short carries on without a stop and ends as the new picture', () => {
  const frame = 1 / 60;
  for (const cut of [0.3, 0.6, 0.9]) {
    const field = new OrbField();
    const still = new OrbField();
    field.update(10);
    field.show(figureFromCue(SAMPLE_CUES[1]), 10);
    // How far the blobs that are to be seen move in one frame, on average.
    let x = Float32Array.from(field.x),
      y = Float32Array.from(field.y);
    const moved = () => {
      let sum = 0,
        blobs = 0;
      for (let i = 0; i < field.count; i++) {
        if (!(field.radius[i] > 0.004 || field.mass[i] > 0)) continue;
        sum += Math.hypot(field.x[i] - x[i], field.y[i] - y[i]);
        blobs++;
      }
      x = Float32Array.from(field.x);
      y = Float32Array.from(field.y);
      return sum / blobs;
    };
    let time = 10;
    let before = 0;
    while (time < 10 + cut - 1e-9) {
      time += frame;
      field.update(time);
      before = moved();
    }
    const [atX, atRadius, atMass] = [field.x, field.radius, field.mass].map((a) => Array.from(a));
    field.show(null, time);
    // Nothing jumps at the moment of turning round.
    const same = (now, then) => now.every((value, i) => Math.abs(value - then[i]) < 1e-6);
    assert.ok(same(field.x, atX) && same(field.radius, atRadius) && same(field.mass, atMass));
    // The next frames move about as much as the last one did, and then less and less.
    field.update((time += frame));
    const after = moved();
    assert.ok(after > 0.75 * before && after < 1.25 * before, `cut at ${cut}: ${before} ${after}`);
    field.update((time += frame));
    const later = moved();
    assert.ok(later > 0.6 * after && later < 1.15 * after, `cut at ${cut}: ${after} ${later}`);
    // And it ends exactly as the orb it would have been anyway.
    field.update(time + MORPH_SECONDS + 0.1);
    still.update(time + MORPH_SECONDS + 0.1);
    assert.deepEqual(Array.from(field.x), Array.from(still.x));
    assert.deepEqual(Array.from(field.y), Array.from(still.y));
    assert.deepEqual(Array.from(field.radius), Array.from(still.radius));
    assert.ok(field.mass.every((value) => value === 0) && field.tone.every((value) => value === 0));
  }
});

test('orb: cut short by another figure, the blobs do not halt before they are on their new way', () => {
  const frame = 1 / 60;
  const [, health, thousand, , , , bars] = SAMPLE_CUES.map((cue) => figureFromCue(cue));
  for (const [first, second] of [
    [health, thousand],
    [bars, health],
    [thousand, bars],
  ]) {
    for (const cut of [0.4, 0.6, 0.8]) {
      const field = new OrbField();
      field.update(10);
      field.show(first, 10);
      let x = Float32Array.from(field.x),
        y = Float32Array.from(field.y);
      // How far the blobs that are to be seen move in a frame on average, and how many of them stand still.
      const moved = () => {
        let sum = 0,
          blobs = 0,
          halted = 0;
        for (let i = 0; i < field.count; i++) {
          if (!(field.radius[i] > 0.004 || field.mass[i] > 0)) continue;
          const step = Math.hypot(field.x[i] - x[i], field.y[i] - y[i]);
          sum += step;
          blobs++;
          if (step < 0.05 * frame) halted++;
        }
        x = Float32Array.from(field.x);
        y = Float32Array.from(field.y);
        return { mean: sum / blobs, halted: halted / blobs };
      };
      let time = 10;
      let before = moved();
      while (time < 10 + cut - 1e-9) {
        field.update((time += frame));
        before = moved();
      }
      field.show(second, time);
      // Turning costs a blob some of its speed, but for the next half second the blobs as
      // a whole keep well under way, and none that was moving waits where it was caught.
      for (let n = 1; n <= 30; n++) {
        field.update((time += frame));
        const now = moved();
        const at = `cut at ${cut}, ${n} frames on`;
        assert.ok(now.mean > 0.4 * before.mean, `${at}: ${now.mean} of ${before.mean}`);
        assert.ok(now.halted < before.halted + 0.05, `${at}: ${now.halted} halted`);
      }
    }
  }
});

test('orb: a settled figure is exactly the shapes that were drawn', () => {
  const values = [300, 500, 1000, 1500, 2000, 2500];
  const bars = buildFigure({ kind: 'bars', bars: values.map((value) => ({ value })) });
  const ring = buildFigure({ kind: 'donut', parts: [{ value: 5 }, { value: 3 }, { value: 2 }] });
  for (const [name, figure] of Object.entries({ bars, ring })) {
    const drawn = figure.forms.reduce((sum, form) => sum + areaOf(form.polygons[0]), 0);
    const field = new OrbField();
    field.show(figure, 8, 0);
    for (const time of [8, 9.3, 11.7]) {
      const ctx = recorder();
      field.draw(ctx, 0, 0, 100, time);
      const area =
        ctx.fills.reduce(
          (sum, fill) => sum + fill.pieces.reduce((all, piece) => all + areaOf(piece), 0),
          0,
        ) / 10000;
      // It breathes: its edge moves by a small part of a hundredth of the orb's radius.
      assert.ok(Math.abs(area - drawn) < 0.012 * drawn, `${name}: ${area} of ${drawn}`);
      // The blobs are all part of it: none is drawn as a drop, and none adds fluid of its own.
      assert.ok(field.radius.every((value) => value === 0));
      assert.ok(field.free.every((value) => value === 0));
    }
  }
  // A figure made by hand, without exact shapes, is still shaped by its blobs alone.
  const ink = new Ink(0.08);
  ink.rect(-1, -0.5, 2, 1);
  const plainDots = ink.dots.map(({ form, ...dot }) => dot);
  const field = new OrbField();
  field.show({ kind: 'bars', dots: plainDots, labels: [], caption: '', alt: '' }, 8, 0);
  const ctx = recorder();
  field.draw(ctx, 0, 0, 100, 8);
  const area = ctx.fills[1].pieces.reduce((all, piece) => all + areaOf(piece), 0) / 10000;
  assert.ok(Math.abs(area - 2) < 0.12, `by the blobs alone ${area}`);
});

/** How much two pictures differ, in body radii squared (see pictureOf). */
function differenceOf(field, a, b) {
  const cell = (2 * field.fluid.reach) / (Math.round(Math.sqrt(a.layer)) - 1);
  let sum = 0;
  for (let p = 0; p < a.grid.length; p++) sum += Math.abs(a.grid[p] - b.grid[p]);
  return sum * cell * cell;
}

test('orb: exact shapes come and go without a jump, also when a change is cut short', () => {
  const [home, health, , , , , bars, , ring, split, meter] = SAMPLE_CUES.map((cue) =>
    figureFromCue(cue),
  );
  const still = () => {
    const field = new OrbField();
    const place = field.place.bind(field);
    field.place = (time, ...rest) => place(10, ...rest);
    field.update(10);
    return field;
  };
  // The first moment of a change is the picture as it was, and its last the settled one.
  for (const [name, from, to] of [
    ['orb to an icon with an amount', null, health],
    ['bars to a split bar', bars, split],
    ['split bar to a meter', split, meter],
    ['ring to bars', ring, bars],
  ]) {
    const field = still();
    if (from) field.show(from, 10, 0);
    field.update(10);
    const was = pictureOf(field, 10);
    field.show(to, 10);
    const start = differenceOf(field, was, pictureOf(field, 10 + 1e-4));
    assert.ok(start < 0.012, `${name}: ${start} at the start`);
    const last = pictureOf(field, 10 + MORPH_SECONDS * 0.9999);
    const settled = pictureOf(field, 10 + MORPH_SECONDS * 1.0001);
    const end = differenceOf(field, last, settled);
    assert.ok(end < 0.004, `${name}: ${end} at the end`);
  }
  // Cut short at any moment, the picture is the same just before and just after.
  for (const [name, first, second, third] of [
    ['an icon cut short by bars', home, health, bars],
    ['bars cut short by the orb', bars, split, null],
    ['the orb cut short by a meter', null, ring, meter],
  ]) {
    for (const when of [0.25, 0.5, 0.75]) {
      const field = still();
      if (first) field.show(first, 10, 0);
      field.update(10);
      field.show(second, 10);
      const now = 10 + when * MORPH_SECONDS;
      const before = pictureOf(field, now);
      field.show(third, now);
      const after = pictureOf(field, now);
      // (A frame of a change differs from the one before by ten times this and more.)
      const jump = differenceOf(field, before, after);
      assert.ok(jump < 0.04, `${name} after ${when}: ${jump}`);
      // And it goes on from there as smoothly as it went.
      const next = differenceOf(field, after, pictureOf(field, now + 1 / 60));
      assert.ok(next < 0.7, `${name} after ${when}: ${next} in the next frame`);
    }
  }
});

test('glide: a move starts slowly, is fastest half-way and arrives slowly', () => {
  const glide = new Glide(0);
  assert.equal(glide.at(5), 0);
  glide.go(1, 10, 0.8);
  assert.equal(glide.goal, 1);
  let last = 0;
  let fastest = 0;
  let fastestAt = 0;
  for (let n = 1; n <= 80; n++) {
    const s = n / 80;
    const place = glide.at(10 + 0.8 * s);
    assert.ok(Math.abs(place - changeEase(s)) < 1e-9, `the curve at ${s}`);
    assert.ok(place >= last, 'never back');
    if (place - last > fastest) {
      fastest = place - last;
      fastestAt = s;
    }
    last = place;
  }
  assert.ok(Math.abs(fastestAt - 0.5) < 0.02);
  assert.equal(glide.at(10.8), 1);
  assert.equal(glide.speed, 0);
  assert.equal(glide.at(99), 1);
  // One that waits sets off later, and is where it began if asked about a moment before.
  const trail = new Glide(0);
  trail.go(1, 10, 0.8, 0.2);
  assert.equal(trail.at(10.19), 0);
  assert.ok(Math.abs(trail.at(10.3) - changeEase(0.125)) < 1e-9);
  assert.equal(trail.at(10.1), 0);
  assert.equal(trail.speed, 0);
  assert.equal(trail.at(11), 1);
  // No time at all, or none that can be counted: it is simply there.
  for (const seconds of [0, -1, Number.NaN, Number.POSITIVE_INFINITY]) {
    const now = new Glide(0);
    now.go(1, 2, seconds);
    assert.equal(now.at(2), 1);
  }
  const odd = new Glide(0);
  odd.go(1, 0, 1, Number.NaN);
  assert.equal(odd.at(1), 1);
});

test('glide: sent back at any moment, it turns without a jump and stays between its places', () => {
  // The two ends of the orb, as orb.ts moves them.
  const MOVE = 0.7,
    TRAIL = 0.15;
  const ends = (from) => [new Glide(from), new Glide(from)];
  const send = (pair, to, now) => pair.forEach((end, i) => end.go(to, now, MOVE, i ? TRAIL : 0));
  for (const [from, to] of [
    [0, 1],
    [1, 0],
  ]) {
    for (let turn = 0.05; turn < 0.86; turn += 0.02) {
      for (const again of [0, 0.05, 0.2, 0.5]) {
        const pair = ends(from);
        send(pair, to, 0);
        const turns = again ? [turn, turn + again] : [turn];
        let goal = to;
        for (const moment of turns) {
          goal = goal === to ? from : to;
          for (const end of pair) {
            const place = end.at(moment);
            const speed = end.speed;
            end.go(goal, moment, MOVE, end === pair[1] ? TRAIL : 0);
            // It is where it was, as fast as it was.
            assert.ok(Math.abs(end.at(moment + 1e-7) - place) < 1e-5);
            assert.ok(Math.abs(end.speed - speed) < 1e-3, `speed carries on at ${moment}`);
          }
        }
        const last = turns.at(-1);
        for (let time = turns[0]; time < last + 1; time += 0.004) {
          if (turns.some((moment) => moment > time)) continue;
          for (const end of pair) {
            const place = end.at(time);
            assert.ok(place > -1e-9 && place < 1 + 1e-9, `at ${place} after turning at ${turns}`);
          }
        }
        for (const end of pair) {
          assert.equal(end.at(last + MOVE + TRAIL + 0.001), goal);
          assert.equal(end.speed, 0);
        }
      }
    }
  }
});

test('FAQ cues: validate counts, clean lists and keep meanings after filtering', () => {
  for (const cue of [
    { kind: 'units', total: 11, active: 2, icon: 'person' },
    { kind: 'units', total: 2, active: 3, icon: 'person' },
    { kind: 'units', total: 0, active: 0, icon: 'person' },
    { kind: 'units', total: 2, active: 0.5, icon: 'person' },
    { kind: 'units', total: 2, active: 1, icon: 'missing' },
    { kind: 'timeline', points: ['', 'only'] },
    { kind: 'checklist', items: [{ mark: 'maybe', label: 'Missing' }, { mark: 'yes' }] },
    { kind: 'layers', layers: [null, ''] },
    { kind: 'row', items: [{ icon: 'bill', amount: 'CHF 🙂' }] },
  ])
    assert.equal(readFigureSpec(cue), null, JSON.stringify(cue));

  assert.deepEqual(readFigureSpec({ kind: 'icon', name: 'camera', mark: 'bad' }), {
    kind: 'icon',
    name: 'camera',
  });
  const timeline = { kind: 'timeline', points: ['A', 'B', 'C'] };
  assert.deepEqual(readFigureSpec({ ...timeline, span: [2, 0] }), timeline);
  assert.deepEqual(readFigureSpec({ ...timeline, points: ['A', null, 'B', 'C'], span: [2, 3] }), {
    ...timeline,
    span: [1, 2],
  });
  assert.deepEqual(
    readFigureSpec({
      kind: 'row',
      arrows: true,
      items: [{ icon: 'camera' }, {}, { icon: 'app' }, { icon: 'bill' }],
      arrowLabels: ['take', 'send', 'read'],
      highlight: 3,
    }),
    {
      kind: 'row',
      arrows: true,
      items: [{ icon: 'camera' }, { icon: 'app' }, { icon: 'bill' }],
      arrowLabels: ['', 'read'],
      highlight: 2,
    },
  );
  assert.deepEqual(readFigureSpec({ kind: 'layers', layers: ['A', {}, 'B'], highlight: 2 }), {
    kind: 'layers',
    layers: ['A', 'B'],
    highlight: 1,
  });
  for (const [kind, key, limit, entry] of [
    ['timeline', 'points', LIMITS.timelinePoints, 'November'],
    ['layers', 'layers', LIMITS.layers, 'Level'],
    ['checklist', 'items', LIMITS.items, { mark: 'yes', label: 'Done' }],
  ])
    assert.equal(readFigureSpec({ kind, [key]: Array(20).fill(entry) })[key].length, limit);
});

test('FAQ figures: smallest and largest layouts keep their dots and label anchors in the box, including every mark', () => {
  const cues = [];
  for (const mark of ['yes', 'no', 'partly', 'question']) {
    cues.push(
      { kind: 'icon', name: 'id-card', mark },
      { kind: 'icon', name: 'person', mark, amount: 'CHF 1’000' },
    );
  }
  for (let n = 1; n <= LIMITS.items; n++) {
    const marks = ['yes', 'no', 'partly', 'question'];
    const items = Array.from({ length: n }, (_, i) => ({
      mark: marks[i],
      label: 'L'.repeat(LIMITS.label),
    }));
    const maxAmount = '8'.repeat(LIMITS.rowAmount[n - 1]);
    const maxRow = {
      kind: 'row',
      items: items.map((i) => ({ ...i, icon: 'wallet', amount: maxAmount })),
    };
    cues.push(maxRow);
    assert.equal(
      readFigureSpec({
        ...maxRow,
        items: items.map((i) => ({ ...i, icon: 'wallet', amount: maxAmount + '8' })),
      }),
      null,
    );
    cues.push(
      { kind: 'checklist', items },
      { kind: 'layers', layers: items.map((i) => i.label), highlight: n - 1 },
      {
        kind: 'row',
        items: items.map((i) => ({ ...i, icon: 'person', amount: '300' })),
        arrows: true,
        ...(n > 1 ? { arrowLabels: Array(n - 1).fill('Pays') } : {}),
      },
    );
  }
  for (let n = 2; n <= LIMITS.timelinePoints; n++) {
    const points = Array(n).fill('30 November');
    cues.push(
      { kind: 'timeline', points, span: [0, n - 1] },
      { kind: 'timeline', points, highlight: n - 1 },
    );
  }
  for (let total = 1; total <= LIMITS.units; total++)
    for (const active of [0, total]) cues.push({ kind: 'units', total, active, icon: 'person' });
  for (const cue of cues) {
    assert.deepEqual(readFigureSpec(cue), cue);
    const figure = buildFigure(cue);
    assertFigureFits(figure, JSON.stringify(cue));
    assert.ok(figure.alt.trim());
  }
});

test('all 100 FAQ stories: exact topic ids, four languages and drawable cues as authored', async () => {
  const { FAQ_TOPICS, FAQ_IDS, findFaq } = lib;
  const expected = [
    'deductible',
    'costshare',
    'premiums',
    'switching',
    'models',
    'coverage',
    'supplementary',
    'bills',
    'life',
    'travel',
  ];
  assert.deepEqual(
    FAQ_TOPICS.map((t) => t.id),
    expected,
  );
  const ids = [];
  for (const topic of FAQ_TOPICS) {
    const topicFile = await lib.loadTopicFile(topic.id);
    assert.equal(topicFile[topic.id], topic.entries);
    assert.equal(topic.entries.length, 10);
    topic.entries.forEach((entry, i) => {
      assert.equal(entry.id, topic.id + '-' + String(i + 1).padStart(2, '0'));
      assert.equal(findFaq(entry.id), entry);
      ids.push(entry.id);
      for (const locale of ['de', 'fr', 'it', 'en']) {
        const context = entry.id + ' ' + locale;
        assert.ok(topic.title[locale]?.trim() && entry.question[locale]?.trim(), context);
        const steps = entry.steps(locale);
        assert.ok(steps.length >= 1 && steps.length <= 8, context);
        for (const { cue, seconds } of steps) {
          assert.ok(Number.isFinite(seconds) && seconds >= 2 && seconds <= 8, context);
          if (cue === null) continue;
          assert.deepEqual(readFigureSpec(cue), cue, context);
          assert.ok(
            cue.caption?.trim() && Array.from(cue.caption).length <= LIMITS.caption,
            context,
          );
          assertFigureFits(buildFigure(cue), context);
        }
      }
    });
  }
  assert.equal(new Set(ids).size, 100);
  assert.deepEqual(FAQ_IDS, ids);
  assert.equal(findFaq('constructor'), undefined);
});

test('the white that opens the voice agent: slow, fast, slow, and each place is reached in its turn', () => {
  const { timeOfProgress, progressAt } = lib;
  assert.ok(Math.abs(timeOfProgress(0)) < 1e-3);
  assert.ok(Math.abs(timeOfProgress(1) - 1) < 1e-3);
  // Half the way is done at half the time: the two halves mirror each other.
  assert.ok(Math.abs(timeOfProgress(0.5) - 0.5) < 1e-3);
  for (const share of [0.1, 0.25, 0.4]) {
    assert.ok(Math.abs(timeOfProgress(share) + timeOfProgress(1 - share) - 1) < 1e-3);
    // The way done after a time, and the time a way takes, are each other's reverse.
    assert.ok(Math.abs(progressAt(timeOfProgress(share)) - share) < 1e-3);
  }
  assert.equal(progressAt(-1), 0);
  assert.equal(progressAt(2), 1);
  // What is further from the press is reached later, and the middle of the way goes fastest.
  let before = -1;
  for (let share = 0; share <= 1.0001; share += 0.05) {
    const at = timeOfProgress(Math.min(1, share));
    assert.ok(at >= before);
    before = at;
  }
  assert.ok(timeOfProgress(0.6) - timeOfProgress(0.4) < timeOfProgress(0.2) - timeOfProgress(0));
});

test('the white flows like a liquid: it creeps ahead along an edge and never falls behind its front', () => {
  const { frontReach } = lib;
  // Pressed at the bottom of a phone screen; the front is a third of the way up.
  const front = {
    x: 195,
    y: 700,
    width: 390,
    height: 844,
    radius: 240,
    sway: 0,
    phase: 0,
    meniscus: 30,
  };
  // Straight up there is no edge near: the front is where it is.
  assert.ok(Math.abs(frontReach(front, -Math.PI / 2) - 240) < 1e-3);
  // Towards the right edge, a little above where the front meets it, the white is ahead
  // of the front and nearly at the edge: the meniscus.
  const touching = -Math.acos(195 / 240); // the direction in which the front meets the right edge
  const above = touching - 0.06;
  const edge = 195 / Math.cos(above);
  const reach = frontReach(front, above);
  assert.ok(reach > 240 + 3 && reach <= edge);
  // Further up the edge the white is back at its front.
  assert.ok(frontReach(front, touching - 0.6) - 240 < 2);
  // From straight up to where it meets the edge, the white is never behind its front and never jumps.
  let last = frontReach(front, -Math.PI / 2);
  // (also across the place where it meets the edge, and on along the edge that is white)
  for (let angle = -Math.PI / 2; angle < touching; angle += 0.002) {
    const now = frontReach(front, angle);
    assert.ok(now >= 240 - 1e-6);
    assert.ok(Math.abs(now - last) < 6);
    last = now;
  }
  // Where the front is past the edge, the white reaches the edge and no further.
  assert.ok(Math.abs(frontReach(front, 0) - 195) < 1e-9);
  assert.ok(Math.abs(frontReach(front, Math.PI / 2) - 144) < 1e-9);
  // Swaying, the front stays within its sway of the plain circle where no edge is near.
  const swaying = { ...front, sway: 12, phase: 2 };
  for (let angle = -2.0; angle < -1.1; angle += 0.05) {
    assert.ok(Math.abs(frontReach(swaying, angle) - 240) <= 12.5);
  }
});

test('the outline of the white: on the screen up to the edges, out past them, and never folded back', () => {
  const { frontPoint, frontReach } = lib;
  // As it is drawn: 420 points round the pressed point. A phone, and a wide screen pressed
  // near its corner, where the white meets the far edges at a flat angle.
  for (const [width, height, x, y] of [
    [390, 844, 195, 700],
    [390, 844, 60, 760],
    [1440, 900, 1250, 730],
  ]) {
    const whole = Math.hypot(Math.max(x, width - x), Math.max(y, height - y)) + 18;
    for (let step = 1; step <= 100; step++) {
      const progress = step / 100;
      const front = {
        x,
        y,
        width,
        height,
        radius: whole * progress,
        sway: 16 * Math.sin(Math.PI * progress),
        phase: 4 * progress,
        meniscus: 46,
      };
      const points = [];
      for (let n = 0; n < 420; n++) {
        const angle = (n / 420) * 2 * Math.PI;
        const point = frontPoint(front, angle);
        const reach = frontReach(front, angle);
        const plain = Math.hypot(point.x - x, point.y - y);
        // Never short of where the white is on the screen.
        assert.ok(plain >= reach - 1e-6);
        // Past where the white is: only off the screen, to cover its edge.
        if (plain > reach + 1e-6) {
          assert.ok(point.x <= 0 || point.x >= width || point.y <= 0 || point.y >= height);
        }
        points.push(point);
      }
      // No long stretch of the outline turns back on the one before it.
      for (let n = 0; n < points.length; n++) {
        const [a, b, c] = [0, 1, 2].map((k) => points[(n + k) % points.length]);
        const first = [b.x - a.x, b.y - a.y];
        const second = [c.x - b.x, c.y - b.y];
        const lengths = Math.hypot(...first) * Math.hypot(...second);
        if (Math.hypot(...first) < 24 || Math.hypot(...second) < 24) continue;
        assert.ok((first[0] * second[0] + first[1] * second[1]) / lengths > -0.2);
      }
    }
  }
  // At full size the whole screen is inside the outline: its corners too.
  const full = {
    x: 60,
    y: 760,
    width: 390,
    height: 844,
    radius: 900,
    sway: 0,
    phase: 0,
    meniscus: 46,
  };
  for (let n = 0; n < 420; n++) {
    const point = frontPoint(full, (n / 420) * 2 * Math.PI);
    assert.ok(point.x <= 0 || point.x >= 390 || point.y <= 0 || point.y >= 844);
  }
});

test('the frame lights up where the white touches it: dark before, a flare, a steady light, dark again', () => {
  const { frameLight } = lib;
  assert.equal(frameLight(-50), 0);
  assert.equal(frameLight(0), 0);
  // It comes up within a tenth of a second, brightest soon after, and settles lower.
  const flare = Math.max(...[60, 90, 110, 140, 180].map(frameLight));
  assert.ok(flare > 0.8 && flare <= 1);
  const steady = frameLight(650);
  assert.ok(steady > 0.5 && steady < flare - 0.15);
  // Each point goes dark in its own time after it was touched, so the frame clears in the
  // order in which it lit up.
  assert.ok(frameLight(900) < steady && frameLight(900) > 0);
  assert.equal(frameLight(1080), 0);
  assert.equal(frameLight(5000), 0);
  // No jumps on the way.
  for (let since = 0; since < 1500; since += 10) {
    assert.ok(Math.abs(frameLight(since + 10) - frameLight(since)) < 0.2);
  }
});
