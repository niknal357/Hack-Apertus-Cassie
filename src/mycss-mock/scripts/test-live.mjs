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
const { figureForCard, figureForCards, sourcesOf, money, readFigureSpec } = await import(
  pathToFileURL(bundle).href
);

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
  assert.deepEqual(sourcesOf([PROGRESS, SOURCES]), ['CSS', 'BAG']);
});

test('broken cards are left out instead of failing', () => {
  assert.equal(figureForCard({ type: 'cost_split', parts: [] }), null);
  assert.equal(figureForCard({ type: 'progress', items: [{ label: 'x', value: 1, max: 0 }] }), null);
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
