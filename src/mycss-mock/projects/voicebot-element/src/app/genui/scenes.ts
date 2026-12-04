/**
 * What the orb turns into for each graphic of the generative UI: the same logic as the
 * panel of the gen-ui demo, drawn with the orb's figures instead of a panel of boxes.
 *
 * A scene is a short series of figures, shown one after the other while the answer is
 * spoken. Once it is said, its last figure stays if it is worth looking at (a graph, an
 * amount, the case so far); one that only goes with the words does not, and the orb is the
 * orb again (see `lastingStep`). Every amount in a scene comes from maths.ts.
 */
import type { Emphasis, IconName, OrbFigureSpec } from '../orb/figures';
import {
  CAP,
  type BillSplit,
  type Numbers,
  type YearSoFar,
  money,
  plain,
  splitBill,
  yearSoFar,
} from './maths';
import type { AskedSlot, Lang, Texts } from './texts';

export interface SceneStep {
  /** What the step is about. A recorded line names the step that is due with this word. */
  name: string;
  cue: OrbFigureSpec;
  /** Shown only where a recorded line names it; left out when the steps simply follow each other. */
  extra?: true;
  /** Only goes with the words, such as a pictogram for a question: it does not stay once they are said. */
  passing?: true;
}
export type Scene = SceneStep[];

/**
 * What stays on the screen once an answer is said: the last of the steps that were shown, in
 * their order, if it is worth looking at. `null`: it is not, and the orb returns.
 */
export function lastingStep(scene: Scene, shown: readonly string[]): string | null {
  const last = shown.at(-1);
  if (last === undefined) return null;
  return scene.some((step) => step.name === last && step.passing) ? null : last;
}

/** A line of text on a figure is short (see LIMITS.label in orb/figures/spec.ts). */
const LABEL = 28;
/** The longest amount the orb writes by itself (LIMITS.amount). */
const WRITTEN = 12;

/** Two lines: a name and below it an amount. Each line is short enough to be shown whole. */
function tag(name: string, value: string): string {
  return `${Array.from(name).slice(0, LABEL).join('').trim()}\n${value}`;
}

/** An amount under its pictogram. One that is too long for the orb's writing becomes a label. */
function amount(sum: number, icon: IconName): OrbFigureSpec {
  const text = money(sum);
  return text.length <= WRITTEN
    ? { kind: 'amount', text, icon }
    : { kind: 'row', items: [{ icon, label: text }] };
}

const SLOT_ICON: Record<AskedSlot, IconName> = {
  bill: 'bill',
  franchise: 'health',
  spent: 'money',
};

/** The numbers a graphic needs before it can be drawn. */
export const NEEDS = {
  split: ['bill', 'franchise'],
  year: ['franchise', 'spent'],
} as const satisfies Record<string, readonly AskedSlot[]>;
export type Mode = keyof typeof NEEDS;

/**
 * What the assistant knows of the case so far: one pictogram per number, with the amount
 * or a question mark. The number it is asking for is pointed out.
 */
export function caseScene(mode: Mode, numbers: Numbers, asking: AskedSlot | null, t: Texts): Scene {
  const slots: readonly AskedSlot[] = NEEDS[mode];
  const at = asking ? slots.indexOf(asking) : -1;
  return [
    {
      name: 'case',
      cue: {
        kind: 'row',
        items: slots.map((slot) => {
          const value = numbers[slot];
          return {
            icon: SLOT_ICON[slot],
            label: tag(t[slot], value === undefined ? '?' : money(value)),
          };
        }),
        ...(at >= 0 ? { highlight: at } : {}),
      },
    },
  ];
}

/**
 * One bill, step by step: the bill, then the bar with the deductible, the co-payment and
 * the insurer's part pointed out in turn, then what each side pays.
 *
 * Steps: `franchise`, `bill`, `first`, `share`, `second`, `third`, `total`, `limit`.
 * A step whose part of the bill is nothing is left out.
 */
export function billSteps(split: BillSplit, t: Texts): Record<string, OrbFigureSpec> {
  const parts = [
    {
      key: 'first',
      value: split.deductible,
      label: tag(split.used > 0 ? t.franchiseRest : t.franchise, money(split.deductible)),
    },
    { key: 'second', value: split.copayment, label: tag(t.copayment, money(split.copayment)) },
    { key: 'third', value: split.insurer, label: tag(t.insurer, money(split.insurer)) },
  ].filter((part) => part.value > 0);

  /** The bar as it is while part `told` is spoken of: earlier parts named, later ones held back. */
  const bar = (told: number, label?: string): OrbFigureSpec => ({
    kind: 'split',
    parts: parts.map((part, i) => ({
      value: part.value,
      ...(i <= told ? { label: i === told && label ? label : part.label } : {}),
      emphasis: (i === told ? 'accent' : i < told ? 'normal' : 'faint') satisfies Emphasis,
    })),
  });

  const steps: Record<string, OrbFigureSpec> = {
    franchise: amount(split.franchise, 'health'),
    bill: amount(split.bill, 'bill'),
  };
  parts.forEach((part, i) => {
    steps[part.key] = bar(i);
    // Before the amount of the co-payment is named, its rate is.
    if (part.key === 'second') steps['share'] = bar(i, '10 %');
  });
  steps['total'] =
    split.insurer > 0
      ? {
          kind: 'bars',
          bars: [
            { value: split.you, label: t.you, valueLabel: money(split.you) },
            { value: split.insurer, label: t.insurer, valueLabel: money(split.insurer) },
          ],
          highlight: 0,
        }
      : amount(split.you, 'wallet');
  if (split.copayment > 0) {
    // The limit is for the year: what was paid of it before this bill counts too.
    const paid = split.copaymentBefore + split.copayment;
    steps['limit'] = {
      kind: 'meter',
      value: paid,
      max: CAP,
      centre: `${money(paid)}\n${t.of} ${plain(CAP)}`,
    };
  }
  return steps;
}

/** The steps of a bill in the order they are shown when nothing else decides it. */
const BILL_ORDER = ['bill', 'first', 'second', 'third', 'total'];

export function billScene(numbers: Numbers, t: Texts): Scene {
  const split = splitBill(numbers);
  if (!split) return [];
  const steps = billSteps(split, t);
  // A co-payment cut short by the yearly limit is shown with that limit, or it has no reason.
  const order = split.capped
    ? BILL_ORDER.flatMap((name) => (name === 'second' ? [name, 'limit'] : [name]))
    : BILL_ORDER;
  return [
    ...order.filter((name) => steps[name]).map((name) => ({ name, cue: steps[name] })),
    ...Object.keys(steps)
      .filter((name) => !order.includes(name))
      .map((name): SceneStep => ({ name, cue: steps[name], extra: true })),
  ];
}

/** The year so far: how full the deductible is, how full the co-payment limit, and what can still come. */
export function yearScene(numbers: Numbers, t: Texts): Scene {
  const year: YearSoFar | null = yearSoFar(numbers);
  if (!year) return [];
  const scene: Scene = [];
  if (year.franchise > 0) {
    scene.push({
      name: 'franchise',
      cue: {
        kind: 'meter',
        value: year.deductible,
        max: year.franchise,
        centre: `${t.franchise}\n${plain(year.deductible)} ${t.of} ${plain(year.franchise)}`,
      },
    });
  }
  scene.push({
    name: 'copay',
    cue: {
      kind: 'meter',
      value: year.copayment,
      max: CAP,
      centre: `${t.copayment}\n${plain(year.copayment)} ${t.of} ${plain(CAP)}`,
    },
  });
  scene.push({
    name: 'total',
    cue: {
      kind: 'bars',
      bars: [
        { value: year.paid, label: t.paidYear, valueLabel: money(year.paid) },
        { value: year.left, label: t.most, valueLabel: money(year.left) },
      ],
      // A year in which nothing more can come is shown by what was paid.
      highlight: year.left > 0 ? 1 : 0,
    },
  });
  return scene;
}

/** An event the customer told of, with the day or month it happened. */
export interface TimelineEvent {
  label: string;
  kind: string;
  /** YYYY-MM-DD or YYYY-MM as the model wrote it; anything else is shown without a date. */
  date: string;
}

const EVENT_ICON: Record<string, IconName> = { treatment: 'doctor', bill: 'bill' };

/**
 * Up to four events in the order they were told. Treatments are what counts for the
 * deductible: those of the later calendar year are pointed out, bills are held back.
 *
 * A date is written as exactly as the customer gave it. A model fills in a day and a
 * year for "im Januar"; only a day or a year among the numbers the customer `said` is shown.
 */
export function timelineScene(
  events: readonly TimelineEvent[],
  lang: Lang,
  said: ReadonlySet<number> = new Set(),
): Scene {
  const shown = events.slice(0, 4).map((event) => {
    const match = /^(\d{4})-(\d{2})(?:-(\d{2}))?/.exec(event.date);
    const year = match ? Number(match[1]) : undefined;
    const month = match ? Number(match[2]) : undefined;
    let when = '';
    if (year !== undefined && month !== undefined && month >= 1 && month <= 12) {
      const written = match?.[3] ? Number(match[3]) : undefined;
      // A day the month does not have (the 31st of February) is left out.
      const real =
        written !== undefined &&
        new Date(Date.UTC(year, month - 1, written, 12)).getUTCDate() === written;
      const day = written !== undefined && real && said.has(written) ? written : undefined;
      const date = new Date(Date.UTC(year, month - 1, day ?? 15, 12));
      when = new Intl.DateTimeFormat(lang === 'en' ? 'en-GB' : `${lang}-CH`, {
        timeZone: 'UTC',
        month: 'short',
        ...(said.has(year) ? { year: 'numeric' } : {}),
        ...(day ? { day: 'numeric' } : {}),
      }).format(date);
    }
    return { ...event, year, when };
  });
  if (!shown.length) return [];
  const years = shown
    .filter((event) => event.kind === 'treatment' && event.year !== undefined)
    .map((event) => event.year as number);
  const later = years.length ? Math.max(...years) : undefined;
  const twoYears = new Set(years).size > 1;
  return [
    {
      name: 'timeline',
      cue: {
        kind: 'row',
        arrows: true,
        items: shown.map((event) => ({
          icon: EVENT_ICON[event.kind] ?? 'calendar',
          // An event the model gave no name or no date is shown with what it has, not an empty line.
          ...(event.label || event.when
            ? { label: [event.label.trim(), event.when].filter(Boolean).join('\n') }
            : {}),
          emphasis: (event.kind !== 'treatment'
            ? 'faint'
            : twoYears && event.year === later
              ? 'accent'
              : 'normal') satisfies Emphasis,
        })),
      },
    },
  ];
}

/** The lowest and the highest deductible an adult can choose. */
const LOW = 300;
const HIGH = 2500;

/**
 * A fixed, neutral comparison of a low and a high deductible: the premium, the most one
 * pays per year, and whom each tends to suit. Neither side is pointed out, ever.
 */
export function factorsScene(t: Texts): Scene {
  const name = (franchise: number) => `${t.franchise} ${plain(franchise)}`;
  return [
    {
      name: 'premium',
      cue: {
        kind: 'row',
        items: [
          { icon: 'up', label: `${name(LOW)}\n${t.premiumHigher}` },
          { icon: 'down', label: `${name(HIGH)}\n${t.premiumLower}` },
        ],
      },
    },
    {
      name: 'most',
      cue: {
        kind: 'bars',
        bars: [LOW, HIGH].map((franchise) => ({
          value: franchise + CAP,
          label: name(franchise),
          valueLabel: `${money(franchise + CAP)} ${t.perYear}`,
        })),
      },
    },
    {
      name: 'fits',
      cue: {
        kind: 'row',
        items: [
          { icon: 'medical', label: `${name(LOW)}\n${t.manyVisits}` },
          { icon: 'fitness', label: `${name(HIGH)}\n${t.fewVisits}` },
        ],
      },
    },
  ];
}

const CHANNEL_ICON: Record<string, IconName> = {
  phone: 'phone',
  chat: 'chat',
  mycss: 'app',
  advisor: 'person',
  branch: 'place',
};

/** Handing over to a person or to myCSS: the channel as a pictogram, with its few words. */
export function handoverStep(label: string | null, channel: string | undefined): SceneStep {
  const icon = CHANNEL_ICON[(channel ?? '').toLowerCase()] ?? 'phone';
  return {
    name: 'handover',
    cue: label ? { kind: 'row', items: [{ icon, label }] } : { kind: 'icon', name: icon },
    passing: true,
  };
}

/** A question back to the customer, whose answers are offered as chips below. */
export function askStep(): SceneStep {
  return { name: 'ask', cue: { kind: 'icon', name: 'question' }, passing: true };
}
