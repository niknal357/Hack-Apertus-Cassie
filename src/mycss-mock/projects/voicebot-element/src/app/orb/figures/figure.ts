/**
 * Figures: the things the orb can turn into.
 *
 * `buildFigure` takes a cue (see spec.ts) and lays it out: where the orb's
 * blobs go, how much of the solid shape each one stands for, which parts are
 * pointed out, in which order they appear, and where the few texts sit.
 *
 * Figures are kept plain on purpose: one pictogram, one number, a few bars,
 * one line, one ring. All positions are in body radii with the orb's centre
 * at 0, 0; a figure may use the box from -1.6 to 1.6 in both directions.
 */

import { SIGN_HEIGHT, textLines } from './glyphs';
import { ICON_SHAPES } from './icons.data';
import { type FigureDot, Ink, type Tone, drawDots } from './ink';
import { type Polygon, pathOutlines } from './path';
import type {
  AmountSpec,
  BarsSpec,
  DonutSpec,
  Emphasis,
  IconName,
  IconSpec,
  LineSpec,
  MeterSpec,
  OrbFigureSpec,
  RowSpec,
  SplitSpec,
} from './spec';

export interface FigureLabel {
  x: number;
  y: number;
  text: string;
  align: 'left' | 'center' | 'right';
  /** Which edge of the text sits on `y`. */
  edge: 'top' | 'middle' | 'bottom';
  look: 'normal' | 'strong' | 'faint' | 'large';
}

export interface OrbFigure {
  readonly kind: OrbFigureSpec['kind'];
  /** Where the orb's blobs go. */
  readonly dots: readonly FigureDot[];
  readonly labels: readonly FigureLabel[];
  /** One short line shown under the figure, or ''. */
  readonly caption: string;
  /** The figure in words, for people who cannot see it. */
  readonly alt: string;
}

/** How far a figure reaches from the orb's centre, in body radii. */
export const FIGURE_REACH = 1.7;
/** Dots a figure may use at most. The orb has a few more blobs, which then rest. */
export const FIGURE_BUDGET = 560;
/** Top edge of the caption. */
export const CAPTION_Y = 1.66;

const TAU = Math.PI * 2;
/** Half the width figures are laid out in. */
const HALF = 1.5;

type Labels = FigureLabel[];

function label(
  labels: Labels,
  text: string | undefined,
  x: number,
  y: number,
  options: Partial<Pick<FigureLabel, 'align' | 'edge' | 'look'>> = {},
): void {
  if (!text) return;
  labels.push({
    x,
    y,
    text,
    align: options.align ?? 'center',
    edge: options.edge ?? 'top',
    look: options.look ?? 'normal',
  });
}

/** The emphasis of entry `index`: its own, or what the figure's highlight makes of it. */
function emphasisOf(own: Emphasis | undefined, index: number, highlight: number | undefined) {
  if (own) return own;
  if (highlight === undefined) return 'normal';
  return index === highlight ? 'accent' : 'faint';
}

const toneOf = (emphasis: Emphasis): Tone =>
  emphasis === 'accent' ? 1 : emphasis === 'faint' ? 2 : 0;

const lookOf = (emphasis: Emphasis): FigureLabel['look'] =>
  emphasis === 'accent' ? 'strong' : emphasis === 'faint' ? 'faint' : 'normal';

// Pictograms and numbers

const outlineCache = new Map<IconName, Polygon[][]>();

/** The outlines of a pictogram in its own 512 x 512 box, one list per filled shape. */
function iconOutlines(name: IconName): Polygon[][] {
  let shapes = outlineCache.get(name);
  if (!shapes) {
    shapes = ICON_SHAPES[name].map((d) => pathOutlines(d, 5));
    outlineCache.set(name, shapes);
  }
  return shapes;
}

/** Draws a pictogram `size` wide and high around a centre. */
function drawIcon(ink: Ink, name: IconName, centreX: number, centreY: number, size: number) {
  const scale = size / 512;
  for (const shape of iconOutlines(name))
    ink.shape(
      shape.map((polygon) =>
        polygon.map((value, i) => (i % 2 ? centreY : centreX) + (value - 256) * scale),
      ),
    );
}

/**
 * Writes a text around a centre, `height` high unless it must shrink to fit
 * `width`. It appears from left to right, starting at `start` and taking `length`.
 */
function drawText(
  ink: Ink,
  text: string,
  centreX: number,
  centreY: number,
  width: number,
  height: number,
  start: number,
  length: number,
) {
  const written = textLines(text);
  if (!written.lines.length) return;
  const scale = Math.min(height / SIGN_HEIGHT, width / Math.max(written.width, 1));
  const left = centreX - (written.width * scale) / 2,
    top = centreY - (SIGN_HEIGHT * scale) / 2;
  const span = Math.max(written.width * scale, 0.001);
  const sweep = ink.sweep;
  ink.sweep = (x) => start + (length * (x - left)) / span;
  for (const line of written.lines)
    ink.stroke(
      line.map((value, i) => (i % 2 ? top : left) + value * scale),
      // Strokes of an eighth of the height: sturdy enough to read at phone size.
      scale * 0.9,
    );
  ink.sweep = sweep;
}

function pictogram(spec: IconSpec | AmountSpec) {
  const name = spec.kind === 'icon' ? spec.name : spec.icon;
  const amount = spec.kind === 'icon' ? spec.amount : spec.text;
  return {
    step: 0.07,
    draw(ink: Ink) {
      if (name && amount) {
        // The pictogram forms from its middle, then the amount is written below it.
        ink.sweep = (x, y) => Math.hypot(x, y + 0.5) / 1.3;
        drawIcon(ink, name, 0, -0.5, 1.7);
        ink.sweep = undefined;
        ink.tone = 1;
        drawText(ink, amount, 0, 1.0, 2 * HALF, 0.6, 0.8, 0.9);
      } else if (name) {
        ink.sweep = (x, y) => Math.hypot(x, y + 0.1);
        drawIcon(ink, name, 0, -0.1, 2.5);
      } else if (amount) {
        ink.tone = 1;
        drawText(ink, amount, 0, -0.05, 2 * HALF, 0.95, 0, 1);
      }
    },
  };
}

function row(spec: RowSpec, labels: Labels) {
  const count = spec.items.length;
  const arrows = spec.arrows === true && count > 1;
  const slot = (2 * HALF + 0.2) / count;
  const size = Math.min(1.9, slot * (arrows ? 0.68 : 0.84));
  const centreY = -0.15;
  const xOf = (i: number) => -HALF - 0.1 + slot * (i + 0.5);
  spec.items.forEach((item, i) => {
    label(labels, item.label, xOf(i), centreY + size / 2 + 0.16, {
      look: lookOf(emphasisOf(item.emphasis, i, spec.highlight)),
    });
  });
  return {
    // Small pictograms need fine dots to stay readable.
    step: count > 2 ? 0.042 : count > 1 ? 0.052 : 0.07,
    draw(ink: Ink) {
      spec.items.forEach((item, i) => {
        const x = xOf(i);
        ink.tone = toneOf(emphasisOf(item.emphasis, i, spec.highlight));
        // One pictogram after the other, each from its middle.
        ink.sweep = (px, py) => i + (0.8 * Math.hypot(px - x, py - centreY)) / size;
        drawIcon(ink, item.icon, x, centreY, size);
        ink.sweep = undefined;
        if (arrows && i < count - 1) {
          // A short arrow in the space before the next pictogram.
          const middle = x + slot / 2;
          const half = Math.min(0.2, (slot - size) / 2 - 0.05);
          if (half < 0.06) return;
          const head = half * 0.7;
          ink.tone = 0;
          ink.beat(i + 0.75, 0.2);
          ink.stroke([middle - half, centreY, middle + half, centreY], 0.055);
          ink.stroke(
            [
              middle + half - head,
              centreY - head,
              middle + half,
              centreY,
              middle + half - head,
              centreY + head,
            ],
            0.055,
          );
        }
      });
    },
  };
}

// Charts

function bars(spec: BarsSpec, labels: Labels) {
  const count = spec.bars.length;
  const largest = Math.max(...spec.bars.map((bar) => bar.value));
  const slot = (2 * HALF) / count;
  const width = Math.min(0.7, slot * 0.62);
  const base = 1.05,
    tallest = 2.2;
  // Even an empty bar leaves a low stub, so that its place can be seen.
  const heights = spec.bars.map((bar) => Math.max(0.09, (bar.value / largest) * tallest));
  spec.bars.forEach((bar, i) => {
    const x = -HALF + slot * (i + 0.5);
    const look = lookOf(emphasisOf(bar.emphasis, i, spec.highlight));
    label(labels, bar.label, x, base + 0.16, { look });
    label(labels, bar.valueLabel, x, base - heights[i] - 0.12, { edge: 'bottom', look });
  });
  return {
    step: 0.08,
    draw(ink: Ink) {
      spec.bars.forEach((bar, i) => {
        ink.tone = toneOf(emphasisOf(bar.emphasis, i, spec.highlight));
        // The bars grow one after the other, each starting before the last has finished.
        ink.beat(i * 0.45, 1);
        ink.rect(-HALF + slot * (i + 0.5) - width / 2, base - heights[i], width, heights[i]);
      });
    },
  };
}

function line(spec: LineSpec, labels: Labels) {
  const { values } = spec;
  const count = values.length;
  const lowest = Math.min(...values),
    highest = Math.max(...values);
  const span = highest - lowest;
  const top = -0.95,
    base = 0.95;
  const xOf = (i: number) => -HALF + 0.08 + ((2 * HALF - 0.16) * i) / (count - 1);
  // A flat line sits in the middle.
  const yOf = (value: number) =>
    span > 0 ? base - ((value - lowest) / span) * (base - top) : (top + base) / 2;
  const points: number[] = [];
  values.forEach((value, i) => points.push(xOf(i), yOf(value)));

  const texts = spec.labels ?? [];
  if (texts.length === count && count <= 6) {
    texts.forEach((text, i) =>
      label(labels, text, xOf(i), base + 0.3, {
        align: i === 0 ? 'left' : i === count - 1 ? 'right' : 'center',
      }),
    );
  } else if (texts.length) {
    label(labels, texts[0], -HALF, base + 0.3, { align: 'left' });
    if (texts.length > 1)
      label(labels, texts[texts.length - 1], HALF, base + 0.3, { align: 'right' });
  }
  const endY = yOf(values[count - 1]);
  // The text at the end goes where the line leaves room: above it if the line
  // comes up from below, and below it if the line comes down from above.
  const falling = values[count - 1] < values[count - 2];
  label(labels, spec.endLabel, HALF, falling ? endY + 0.28 : endY - 0.28, {
    align: 'right',
    edge: falling ? 'top' : 'bottom',
    look: 'strong',
  });
  return {
    step: 0.075,
    draw(ink: Ink) {
      // Drawn from left to right, ending in a dot that marks the latest value.
      ink.sweep = (x) => x;
      ink.stroke(points, 0.11);
      ink.tone = 1;
      ink.dot(points[count * 2 - 2], points[count * 2 - 1], Math.PI * 0.16 * 0.16, 1, 0.21);
    },
  };
}

function donut(spec: DonutSpec, labels: Labels) {
  const total = spec.parts.reduce((sum, part) => sum + part.value, 0);
  const centreY = -0.08,
    inner = 0.72,
    outer = 1.22;
  let from = 0;
  const angles = spec.parts.map((part) => {
    const to = from + (part.value / total) * TAU;
    const pair = [from, to] as const;
    from = to;
    return pair;
  });
  spec.parts.forEach((part, i) => {
    const middle = (angles[i][0] + angles[i][1]) / 2;
    const side = Math.sin(middle),
      up = Math.cos(middle);
    label(labels, part.label, 1.42 * side, centreY - 1.42 * up, {
      align: side > 0.35 ? 'left' : side < -0.35 ? 'right' : 'center',
      edge: up > 0.6 ? 'bottom' : up < -0.6 ? 'top' : 'middle',
      look: lookOf(emphasisOf(part.emphasis, i, spec.highlight)),
    });
  });
  label(labels, spec.centre, 0, centreY, { edge: 'middle', look: 'large' });
  return {
    step: 0.08,
    draw(ink: Ink) {
      spec.parts.forEach((part, i) => {
        ink.tone = toneOf(emphasisOf(part.emphasis, i, spec.highlight));
        // One sweep round the ring, starting at the top.
        ink.beat(angles[i][0], angles[i][1] - angles[i][0]);
        ink.ringPart(
          0,
          centreY,
          inner,
          outer,
          angles[i][0],
          angles[i][1],
          spec.parts.length > 1 ? 0.045 : 0,
        );
      });
    },
  };
}

/** Shares `total` whole columns among the values: at least one each, the rest by size. */
function shareColumns(values: readonly number[], total: number): number[] {
  const sum = values.reduce((a, b) => a + b, 0);
  const spare = total - values.length;
  const exact = values.map((value) => (value / sum) * spare);
  const columns = exact.map((value) => 1 + Math.floor(value));
  let left = total - columns.reduce((a, b) => a + b, 0);
  // Hand the remaining columns to the parts that were rounded down the most.
  const byRemainder = exact
    .map((value, i) => [value - Math.floor(value), i] as const)
    .sort((a, b) => b[0] - a[0] || a[1] - b[1]);
  for (let n = 0; left > 0; n++, left--) columns[byRemainder[n % values.length][1]]++;
  return columns;
}

function split(spec: SplitSpec, labels: Labels) {
  const count = spec.parts.length;
  const half = 0.36;
  // The texts are placed by the true shares, so they do not depend on the dot spacing chosen later.
  const total = spec.parts.reduce((sum, part) => sum + part.value, 0);
  let from = -HALF;
  spec.parts.forEach((part, i) => {
    const to = from + (part.value / total) * 2 * HALF;
    const middle = (from + to) / 2;
    const above = i % 2 === 0;
    label(
      labels,
      part.label,
      middle < -1 ? Math.max(-HALF, from) : middle > 1 ? Math.min(HALF, to) : middle,
      above ? -half - 0.16 : half + 0.16,
      {
        align: middle < -1 ? 'left' : middle > 1 ? 'right' : 'center',
        edge: above ? 'bottom' : 'top',
        look: lookOf(emphasisOf(part.emphasis, i, spec.highlight)),
      },
    );
    from = to;
  });
  return {
    step: 0.07,
    draw(ink: Ink) {
      // One even grid for the whole bar. Each part takes whole columns, and one
      // column stays empty between two parts. Because the grid does not depend on
      // what is pointed out, nothing moves when only the emphasis changes.
      const columns = Math.max(2 * count - 1, Math.round((2 * HALF) / ink.step));
      const rows = Math.max(1, Math.round((2 * half) / ink.step));
      const dx = (2 * HALF) / columns,
        dy = (2 * half) / rows;
      const taken = shareColumns(
        spec.parts.map((part) => part.value),
        columns - (count - 1),
      );
      let column = 0;
      spec.parts.forEach((part, i) => {
        ink.tone = toneOf(emphasisOf(part.emphasis, i, spec.highlight));
        for (let n = 0; n < taken[i]; n++, column++)
          for (let r = 0; r < rows; r++)
            ink.dot(-HALF + (column + 0.5) * dx, -half + (r + 0.5) * dy, dx * dy, column / columns);
        column++; // the empty column
      });
    },
  };
}

function meter(spec: MeterSpec, labels: Labels) {
  const share = spec.value / spec.max;
  const centreY = -0.08;
  label(labels, spec.centre, 0, centreY, { edge: 'middle', look: 'large' });
  return {
    step: 0.08,
    draw(ink: Ink) {
      // A full ring on a fixed grid: up to the value it is pointed out, the rest is
      // held back. A new value only changes which part is which.
      const inner = 0.98,
        outer = 1.3;
      const rows = Math.max(1, Math.round((outer - inner) / ink.step));
      const thickness = (outer - inner) / rows;
      for (let r = 0; r < rows; r++) {
        const radius = inner + (r + 0.5) * thickness;
        const n = Math.max(8, Math.round((TAU * radius) / ink.step));
        for (let i = 0; i < n; i++) {
          const along = (i + 0.5) / n;
          ink.tone = along <= share ? 1 : 2;
          ink.dot(
            radius * Math.sin(along * TAU),
            centreY - radius * Math.cos(along * TAU),
            ((TAU * radius) / n) * thickness,
            along,
          );
        }
      }
    },
  };
}

/** The texts of a cue in reading order, as a description for people who cannot see the figure. */
function describe(spec: OrbFigureSpec): string {
  const texts: (string | undefined)[] = [spec.caption];
  switch (spec.kind) {
    case 'icon':
      // With no words at all, the pictogram's name says at least what it is.
      texts.push(spec.amount ?? (spec.caption ? undefined : spec.name));
      break;
    case 'amount':
      texts.push(spec.text);
      break;
    case 'row':
      texts.push(...spec.items.map((item) => item.label ?? item.icon));
      break;
    case 'bars':
      texts.push(...spec.bars.map((bar) => [bar.label, bar.valueLabel].filter(Boolean).join(' ')));
      break;
    case 'line':
      texts.push(...(spec.labels ?? []), spec.endLabel);
      break;
    case 'donut':
      texts.push(spec.centre, ...spec.parts.map((part) => part.label));
      break;
    case 'split':
      texts.push(...spec.parts.map((part) => part.label));
      break;
    case 'meter':
      texts.push(spec.centre ?? `${spec.value} / ${spec.max}`);
      break;
  }
  return texts
    .filter((text): text is string => !!text)
    .map((text) => text.replace(/\s+/g, ' '))
    .join(', ');
}

/**
 * Lays out a cue as a figure. `budget` is the number of dots it may use; the
 * drawing gets coarser until it fits.
 */
export function buildFigure(spec: OrbFigureSpec, budget = FIGURE_BUDGET): OrbFigure {
  const labels: Labels = [];
  const plan =
    spec.kind === 'icon' || spec.kind === 'amount'
      ? pictogram(spec)
      : spec.kind === 'row'
        ? row(spec, labels)
        : spec.kind === 'bars'
          ? bars(spec, labels)
          : spec.kind === 'line'
            ? line(spec, labels)
            : spec.kind === 'donut'
              ? donut(spec, labels)
              : spec.kind === 'split'
                ? split(spec, labels)
                : meter(spec, labels);
  const dots = drawDots(plan.draw, Math.max(1, Math.floor(budget)), plan.step);
  return {
    kind: spec.kind,
    dots,
    labels,
    caption: spec.caption ?? '',
    alt: spec.alt ?? describe(spec),
  };
}
