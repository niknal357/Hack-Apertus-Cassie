/**
 * The cue format: how the answer pipeline tells the orb what to show.
 *
 * A cue is plain JSON, so any backend can write it. It only says what to draw;
 * every amount and every text in it comes from the pipeline, already worked
 * out and in the customer's language. The orb does no insurance maths.
 *
 *   { "kind": "amount", "text": "CHF 300", "icon": "health" }
 *   { "kind": "split", "parts": [{ "value": 300, "label": "Franchise" }, ...], "highlight": 0 }
 *
 * `readFigureSpec` checks a cue that arrives from outside and returns a clean
 * copy, or `null` if it cannot be shown. Sizes are limited, so a faulty or
 * oversized cue can never make the screen slow or unreadable.
 */

import { canWrite } from './glyphs';
import { ICON_SHAPES } from './icons.data';

export type IconName = keyof typeof ICON_SHAPES;
/** All pictogram names, for pickers and checks. */
export const ICON_NAMES = Object.keys(ICON_SHAPES) as IconName[];

/** How a part is shown: pointed out in dark blue, plain, or held back in a pale blue. */
export type Emphasis = 'accent' | 'normal' | 'faint';

interface Common {
  /** One short line under the figure. */
  caption?: string;
  /** The figure in words, for people who cannot see it. Made from the texts if left out. */
  alt?: string;
}

export interface FigurePart {
  /** Size of the part. Only the proportions matter. */
  value: number;
  label?: string;
  emphasis?: Emphasis;
}

export interface FigureBar extends FigurePart {
  /** Text above the bar, usually the amount. */
  valueLabel?: string;
}

export interface FigureItem {
  icon: IconName;
  label?: string;
  emphasis?: Emphasis;
}

/** A pictogram, optionally with an amount written below it. */
export interface IconSpec extends Common {
  kind: 'icon';
  name: IconName;
  amount?: string;
}
/** A number or short word written by the orb ("CHF 300"), optionally under a pictogram. */
export interface AmountSpec extends Common {
  kind: 'amount';
  text: string;
  icon?: IconName;
}
/** Up to four pictograms side by side, for choices ("which model?") or, with arrows, for a sequence. */
export interface RowSpec extends Common {
  kind: 'row';
  items: FigureItem[];
  arrows?: boolean;
  /** Index of the one item to point out; the others are held back. */
  highlight?: number;
}
/** Bars that grow from a common base line, to compare amounts. */
export interface BarsSpec extends Common {
  kind: 'bars';
  bars: FigureBar[];
  highlight?: number;
}
/** A line over time, for a development such as premiums over the years. */
export interface LineSpec extends Common {
  kind: 'line';
  values: number[];
  /** Texts under the line: one per value, or just the first and the last. */
  labels?: string[];
  /** Text at the end of the line. */
  endLabel?: string;
}
/** A ring cut into parts, for shares of a whole. */
export interface DonutSpec extends Common {
  kind: 'donut';
  parts: FigurePart[];
  centre?: string;
  highlight?: number;
}
/** One bar cut into parts, for "who pays what" of a bill. */
export interface SplitSpec extends Common {
  kind: 'split';
  parts: FigurePart[];
  highlight?: number;
}
/** A ring that fills up, for progress towards a limit ("CHF 180 of 300"). */
export interface MeterSpec extends Common {
  kind: 'meter';
  value: number;
  max: number;
  centre?: string;
}
export type OrbFigureSpec =
  IconSpec | AmountSpec | RowSpec | BarsSpec | LineSpec | DonutSpec | SplitSpec | MeterSpec;

export type FigureKind = OrbFigureSpec['kind'];

/** Limits that keep every figure readable at phone size. */
export const LIMITS = {
  /** Characters in one line of a label, and the lines a label may have. */
  label: 28,
  labelLines: 2,
  caption: 90,
  alt: 400,
  amount: 12,
  items: 4,
  bars: 8,
  parts: 6,
  splitParts: 4,
  linePoints: 48,
} as const;

type Json = Record<string, unknown>;

const isObject = (value: unknown): value is Json =>
  typeof value === 'object' && value !== null && !Array.isArray(value);

/** A text of limited length without control characters, or undefined. Line breaks stay. */
function text(value: unknown, limit: number): string | undefined {
  if (typeof value !== 'string' && typeof value !== 'number') return undefined;
  // Far more than the limit is never looked at, however long the text that was sent.
  const clean = String(value)
    .slice(0, 8 * limit + 64)
    // eslint-disable-next-line no-control-regex
    .replace(
      /[\u0000-\u0009\u000b-\u001f\u007f-\u009f\u200b-\u200f\u2028-\u202e\u2066-\u2069]/g,
      '',
    )
    .trim();
  if (!clean) return undefined;
  // Cut by whole characters, so that a letter with an accent or an emoji is never cut in half.
  const chars = Array.from(clean);
  // A text that had to be cut says so, so that a cut number is not taken for the whole one.
  return chars.length > limit
    ? chars
        .slice(0, limit - 1)
        .join('')
        .trim() + '…'
    : clean;
}

/**
 * A text on a figure: one or two lines, each of limited length, or undefined. The limit
 * is per line, because it is the width of a line that has to fit.
 */
function label(value: unknown): string | undefined {
  if (typeof value !== 'string' && typeof value !== 'number') return undefined;
  const lines = String(value)
    .slice(0, 8 * LIMITS.labelLines * LIMITS.label + 64)
    .split('\n')
    .map((line) => text(line, LIMITS.label))
    .filter((line): line is string => line !== undefined)
    .slice(0, LIMITS.labelLines);
  return lines.length ? lines.join('\n') : undefined;
}

/**
 * A number or short text for the orb to write, or undefined. An amount is shown as it is
 * or not at all: one that is too long, or has a sign the orb's alphabet lacks, is refused,
 * because a part of an amount is a different amount.
 */
function written(value: unknown): string | undefined {
  if (typeof value !== 'string' && typeof value !== 'number') return undefined;
  const whole = String(value)
    .slice(0, 8 * LIMITS.amount + 64)
    .trim();
  const clean = text(whole, LIMITS.amount);
  return clean && clean === whole && canWrite(clean) ? clean : undefined;
}

/**
 * Where the pointed-out entry of a list is once faulty entries have been left out.
 * `kept` holds, for every entry that stayed, its place in the list as it was sent.
 */
function pointed(value: unknown, kept: readonly number[]): number | undefined {
  const at = typeof value === 'number' && Number.isInteger(value) ? kept.indexOf(value) : -1;
  return at < 0 ? undefined : at;
}

/** A finite number that is not negative, or undefined. */
function amount(value: unknown): number | undefined {
  return typeof value === 'number' && Number.isFinite(value) && value >= 0 && value < 1e12
    ? value
    : undefined;
}

function emphasis(value: unknown): Emphasis | undefined {
  return value === 'accent' || value === 'normal' || value === 'faint' ? value : undefined;
}

function icon(value: unknown): IconName | undefined {
  return typeof value === 'string' && Object.hasOwn(ICON_SHAPES, value)
    ? (value as IconName)
    : undefined;
}

function list(value: unknown, limit: number): unknown[] {
  return Array.isArray(value) ? value.slice(0, limit) : [];
}

/** Leaves out the entries that are undefined, so the clean copy holds only what was given. */
function tidy<const T extends object>(value: T): T {
  for (const key of Object.keys(value) as (keyof T)[])
    if (value[key] === undefined) delete value[key];
  return value;
}

/** The parts with a size above nothing, and where each was in the list as sent. */
function parts(value: unknown, limit: number): { shown: FigurePart[]; kept: number[] } {
  const result: FigurePart[] = [];
  const kept: number[] = [];
  for (const [at, entry] of list(value, limit).entries()) {
    if (!isObject(entry)) continue;
    const size = amount(entry['value']);
    if (size === undefined || !(size > 0)) continue;
    kept.push(at);
    result.push(
      tidy({
        value: size,
        label: label(entry['label']),
        emphasis: emphasis(entry['emphasis']),
      }),
    );
  }
  return { shown: result, kept };
}

/**
 * Checks a cue and returns a clean copy. Accepts the cue as an object or as
 * JSON text (an HTML attribute). Returns `null` for anything that cannot be
 * shown; unknown fields are ignored.
 */
export function readFigureSpec(input: unknown): OrbFigureSpec | null {
  let cue = input;
  if (typeof cue === 'string') {
    const trimmed = cue.trim();
    if (!trimmed || trimmed.length > 20000) return null;
    try {
      cue = JSON.parse(trimmed);
    } catch {
      return null;
    }
  }
  if (!isObject(cue)) return null;
  const common: Common = tidy({
    caption: text(cue['caption'], LIMITS.caption),
    alt: text(cue['alt'], LIMITS.alt),
  });

  switch (cue['kind']) {
    case 'icon': {
      const name = icon(cue['name']);
      if (!name) return null;
      const sum = cue['amount'];
      const shown = written(sum);
      // An amount that cannot be written is no reason to show the pictogram without it.
      if (sum !== undefined && sum !== null && sum !== '' && !shown) return null;
      return tidy({ kind: 'icon', name, amount: shown, ...common });
    }
    case 'amount': {
      const shown = written(cue['text']);
      if (!shown) return null;
      return tidy({ kind: 'amount', text: shown, icon: icon(cue['icon']), ...common });
    }
    case 'row': {
      const items: FigureItem[] = [];
      const kept: number[] = [];
      for (const [at, entry] of list(cue['items'], LIMITS.items).entries()) {
        if (!isObject(entry)) continue;
        const name = icon(entry['icon']);
        if (!name) continue;
        kept.push(at);
        items.push(
          tidy({
            icon: name,
            label: label(entry['label']),
            emphasis: emphasis(entry['emphasis']),
          }),
        );
      }
      if (!items.length) return null;
      return tidy({
        kind: 'row',
        items,
        arrows: cue['arrows'] === true ? true : undefined,
        highlight: pointed(cue['highlight'], kept),
        ...common,
      });
    }
    case 'bars': {
      const bars: FigureBar[] = [];
      const kept: number[] = [];
      for (const [at, entry] of list(cue['bars'], LIMITS.bars).entries()) {
        if (!isObject(entry)) continue;
        const size = amount(entry['value']);
        if (size === undefined) continue;
        kept.push(at);
        bars.push(
          tidy({
            value: size,
            label: label(entry['label']),
            valueLabel: label(entry['valueLabel']),
            emphasis: emphasis(entry['emphasis']),
          }),
        );
      }
      if (!bars.length || !bars.some((bar) => bar.value > 0)) return null;
      return tidy({
        kind: 'bars',
        bars,
        highlight: pointed(cue['highlight'], kept),
        ...common,
      });
    }
    case 'line': {
      const values = list(cue['values'], LIMITS.linePoints).filter(
        (value): value is number =>
          typeof value === 'number' && Number.isFinite(value) && Math.abs(value) < 1e12,
      );
      if (values.length < 2) return null;
      const labels = list(cue['labels'], values.length)
        .map((entry) => label(entry) ?? '')
        .slice(0, values.length);
      return tidy({
        kind: 'line',
        values,
        labels: labels.some(Boolean) ? labels : undefined,
        endLabel: label(cue['endLabel']),
        ...common,
      });
    }
    case 'donut':
    case 'split': {
      const kind = cue['kind'];
      const { shown, kept } = parts(
        cue['parts'],
        kind === 'donut' ? LIMITS.parts : LIMITS.splitParts,
      );
      if (!shown.length) return null;
      const highlight = pointed(cue['highlight'], kept);
      return kind === 'donut'
        ? tidy({
            kind,
            parts: shown,
            centre: label(cue['centre']),
            highlight,
            ...common,
          })
        : tidy({ kind, parts: shown, highlight, ...common });
    }
    case 'meter': {
      const max = amount(cue['max']);
      const value = amount(cue['value']);
      if (value === undefined || !max) return null;
      return tidy({
        kind: 'meter',
        value: Math.min(value, max),
        max,
        centre: label(cue['centre']),
        ...common,
      });
    }
    default:
      return null;
  }
}
