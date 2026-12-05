/**
 * The pictures the voice backend sends (`ui` cards, see demo-one/docs/protocol.md) as figures
 * of the orb. The backend works out every amount; this only picks the figure that shows it.
 * A card the orb has no figure for is left out: the screen shows pictures, never text.
 */
import { ICON_NAMES, type IconName, type OrbFigureSpec, readFigureSpec } from '../orb/figures';
import type {
  CostSplitCard,
  FlowCard,
  HandoverCard,
  KeyFactsCard,
  LineChartCard,
  ProgressCard,
  SourcesCard,
  StageCard,
} from './protocol';

/** "CHF 1'000": Swiss grouping, no decimals for whole francs. */
export function money(value: number, currency = 'CHF'): string {
  const whole = Math.round(value * 100) % 100 === 0;
  const text = value.toLocaleString('de-CH', {
    minimumFractionDigits: whole ? 0 : 2,
    maximumFractionDigits: 2,
  });
  return `${currency} ${text.replace(/[’’]/g, "'")}`;
}

const KIND_ICON: Record<string, IconName> = {
  franchise: 'wallet',
  copay: 'calculator',
  insurer: 'shield',
  other: 'bill',
};

/** The pictogram a card names, if the orb has it. */
function iconOf(name: unknown): IconName | undefined {
  return typeof name === 'string' && (ICON_NAMES as string[]).includes(name)
    ? (name as IconName)
    : undefined;
}

/** The figure for one card, or `null` where the orb has none for it. */
export function figureForCard(any: StageCard): OrbFigureSpec | null {
  // The union has a catch-all member, so each case names its own type.
  switch (any.type) {
    case 'cost_split': {
      const card = any as CostSplitCard;
      const parts = (Array.isArray(card.parts) ? card.parts : [])
        .filter((part) => Number.isFinite(part?.amount) && part.amount > 0)
        .slice(0, 4);
      if (!parts.length) return null;
      // Amounts only above and below the bar: with words they run into each other on a phone.
      // What the customer pays is dark, what the insurer pays pale; the caption says the total.
      return {
        kind: 'split',
        parts: parts.map((part) => ({
          value: part.amount,
          label: money(part.amount, card.currency),
          emphasis: part.kind === 'insurer' ? 'faint' : 'accent',
        })),
        caption: card.note ?? card.title,
      };
    }
    case 'progress': {
      const card = any as ProgressCard;
      const item = Array.isArray(card.items) ? card.items[0] : undefined;
      if (!item || !Number.isFinite(item.value) || !(item.max > 0)) return null;
      const unit = item.unit ?? 'CHF';
      return {
        kind: 'meter',
        value: Math.min(item.value, item.max),
        max: item.max,
        centre: unit === 'CHF' ? money(item.value) : `${item.value} ${unit}`,
        caption: `${item.label}: ${unit === 'CHF' ? money(item.max) : `${item.max} ${unit}`}`,
      };
    }
    case 'key_facts': {
      const card = any as KeyFactsCard;
      // The first fact the orb can write.
      for (const fact of Array.isArray(card.facts) ? card.facts : []) {
        const spec: OrbFigureSpec = {
          kind: 'amount',
          text: String(fact.value),
          icon: iconOf(card.icon),
          caption: fact.label,
        };
        if (readFigureSpec(spec)) return spec;
      }
      return null;
    }
    case 'flow': {
      const card = any as FlowCard;
      const nodes = (Array.isArray(card.nodes) ? card.nodes : []).slice(0, 4);
      if (nodes.length < 2) return null;
      const row = (amounts: boolean): OrbFigureSpec => ({
        kind: 'row',
        arrows: card.arrows !== false,
        items: nodes.map((node) => ({
          icon: iconOf(node.icon) ?? KIND_ICON[node.kind ?? 'other'] ?? 'bill',
          label: amounts ? node.label : [node.label, node.value].filter(Boolean).join(' '),
          amount: (amounts && node.value) || undefined,
        })),
        caption: card.title,
      });
      // The orb writes only short amounts under a row of pictograms; longer ones go into the labels.
      return readFigureSpec(row(true)) ? row(true) : row(false);
    }
    case 'line_chart': {
      const card = any as LineChartCard;
      // The orb draws one line at most. A comparison of franchises is told by where it tips.
      const marker = card.markers?.[0];
      if (marker && Number.isFinite(marker.x)) {
        const amount =
          card.unit && card.unit !== 'CHF' ? `${marker.x} ${card.unit}` : money(marker.x);
        const label =
          marker.label && readFigureSpec({ kind: 'amount', text: marker.label })
            ? marker.label
            : amount;
        return {
          kind: 'amount',
          text: label,
          icon: 'statistics',
          // The amount is a point on the x axis: say what it measures.
          caption: card.x_label
            ? `${card.x_label}: ${card.title ?? ''}`.replace(/: $/, '')
            : card.title,
        };
      }
      // Without a point where it tips, the orb's single line or bars would tell only part of the
      // comparison (and not which franchise): the orb stays the orb.
      return null;
    }
    case 'handover': {
      const card = any as HandoverCard;
      // An emergency: the number to call, large. It shows also when the sentence has no audio.
      if (card.reason === 'emergency') {
        return { kind: 'amount', text: '144', icon: 'phone' };
      }
      // Otherwise who takes over: a doctor for a medical question, else a person of the service.
      const caption =
        typeof card.title === 'string' && card.title.trim() ? card.title.trim() : undefined;
      return { kind: 'icon', name: card.reason === 'medical' ? 'doctor' : 'person', caption };
    }
    default:
      return null;
  }
}

/** The figures for a set of cards: one for every card the orb can show, in their order. */
export function figuresForCards(cards: readonly StageCard[]): OrbFigureSpec[] {
  // Handed on: the answer's own pictures no longer hold. Only who takes over is shown (see
  // `figureForCards`), also after a picture of the withdrawn answer.
  if (cards.some((card) => card.type === 'handover')) {
    const handover = figureForCards(cards.filter((card) => card.type === 'handover'));
    return handover ? [handover] : [];
  }
  const figures: OrbFigureSpec[] = [];
  for (const card of cards) {
    const figure = figureForCard(card);
    if (figure && readFigureSpec(figure)) figures.push(figure);
  }
  return figures;
}

/**
 * The order in which an answer's figures are shown while it is said. With more than one, the
 * first (the answer's main picture) comes once more at the end, if it is one that stays.
 */
export function figureSequence(figures: readonly OrbFigureSpec[]): OrbFigureSpec[] {
  const [first] = figures;
  return figures.length > 1 && staysAfterwards(first) ? [...figures, first] : [...figures];
}

/**
 * Does a figure stay once the answer has been said? Graphs and amounts do; a pictogram or a
 * row of them only went with the words, and the orb comes back.
 */
export function staysAfterwards(figure: OrbFigureSpec): boolean {
  return figure.kind !== 'icon' && figure.kind !== 'row';
}

/**
 * The figure that is on once the answer has been said: its main (first) picture if that is one
 * that stays, else none (the orb comes back), wherever the showing had got to.
 */
export function figureAfterwards(figures: readonly OrbFigureSpec[]): OrbFigureSpec | null {
  const [first] = figures;
  return first && staysAfterwards(first) ? first : null;
}

/** Which of an answer's figures is on, and for how much of her speaking it has been on (ms). */
export interface FigureClock {
  step: number;
  shown: number;
  /** The figure that time was counted for: a different one at this step starts from nothing. */
  of: string;
}

/**
 * Time passes while Cassie speaks: each figure is on for `each` ms of her speaking, then the
 * next, and the last one stays. Only speaking time is counted, so a breath between sentences
 * or an answer cut off moves nothing on. Pictures that are added later are shown in their turn.
 */
export function tickFigures(
  clock: FigureClock,
  figures: readonly OrbFigureSpec[],
  passed: number,
  each: number,
): FigureClock {
  if (!figures.length) return { step: 0, shown: 0, of: '' };
  const step = Math.min(clock.step, figures.length - 1);
  const of = JSON.stringify(figures[step]);
  const shown = (of === clock.of ? clock.shown : 0) + Math.max(0, passed);
  if (shown < each || step === figures.length - 1) return { step, shown, of };
  return { step: step + 1, shown: 0, of: JSON.stringify(figures[step + 1]) };
}

/**
 * The figure for a set of cards: a handover wins (it comes last, after a withdrawn answer's picture),
 * else that of the first card the orb can show.
 */
export function figureForCards(cards: readonly StageCard[]): OrbFigureSpec | null {
  const handovers = cards.filter((card) => card.type === 'handover');
  // Among handovers, an emergency first.
  handovers.sort(
    (a, b) => Number(b['reason'] === 'emergency') - Number(a['reason'] === 'emergency'),
  );
  for (const card of [...handovers, ...cards]) {
    const figure = figureForCard(card);
    if (figure && readFigureSpec(figure)) return figure;
  }
  return null;
}

/**
 * The cards that open CSS's contact options (live/contact.ts): a handover to a person or a
 * doctor, and a `contact` card (Cassie pointed to the screen instead of saying a number). An
 * emergency is not one of them: its number, 144, is said and shown large.
 */
export function contactCards(cards: readonly StageCard[]): StageCard[] {
  return cards.filter(
    (card) =>
      card.type === 'contact' || (card.type === 'handover' && card['reason'] !== 'emergency'),
  );
}

/** Live: CSS's contact options the caller is still owed; `emergency`: with 144 on top. */
export interface OwedContact {
  emergency: boolean;
}

/**
 * Live: what the contact sheet owes the caller. A handover or a pointer to the screen the sheet
 * was not owed for yet (`fresh`) owes it. An emergency on the screen (`cards`) that the caller
 * cut off (`cutOff`) owes it too, with 144 on it: its large 144 goes with the next answer. Only
 * the sheet opening settles it, so an answer the caller talked over still opens the sheet once
 * Cassie is silent again.
 */
export function owedContact(
  owed: OwedContact | null,
  fresh: readonly StageCard[],
  cards: readonly StageCard[],
  cutOff: boolean,
): OwedContact | null {
  const emergency =
    cutOff && cards.some((card) => card.type === 'handover' && card['reason'] === 'emergency');
  if (!fresh.length && !emergency) return owed;
  return { emergency: Boolean(owed?.emergency) || emergency };
}

/** A source of an answer: its short name and, where there is one, the page it can be read on. */
export interface ShownSource {
  name: string;
  url?: string;
}

/** The address as a link may carry it: a web page (http or https), else none. */
export function webLink(address: unknown): string | undefined {
  if (typeof address !== 'string' || !/^https?:\/\//i.test(address.trim())) return undefined;
  try {
    const url = new URL(address.trim());
    return url.protocol === 'https:' || url.protocol === 'http:' ? url.href : undefined;
  } catch {
    return undefined;
  }
}

/** The newest `sources` card: an answer that comes sentence by sentence sends its sources again, each time complete. */
function sourcesCard(cards: readonly StageCard[]): SourcesCard | undefined {
  for (let at = cards.length - 1; at >= 0; at--) {
    if (cards[at].type === 'sources') return cards[at] as SourcesCard;
  }
  return undefined;
}

/** The word a `sources` card puts before its sources ("Quellen"), in the customer's language; none: ''. */
export function sourcesWord(cards: readonly StageCard[]): string {
  const card = sourcesCard(cards);
  const word = typeof card?.title === 'string' ? card.title.trim() : '';
  return word.length <= 24 ? word : '';
}

/** The sources named by a `sources` card, each once, with its page where the card gives one. */
export function sourcesOf(cards: readonly StageCard[]): ShownSource[] {
  const card = sourcesCard(cards);
  if (!card || !Array.isArray(card.items)) return [];
  const sources: ShownSource[] = [];
  for (const item of card.items) {
    const name = typeof item?.title === 'string' ? item.title.trim() : '';
    if (!name) continue;
    const url = webLink(item.url);
    const known = sources.find((source) => source.name === name);
    if (known) {
      // Named twice: the first page it gives is its link.
      if (url && !known.url) known.url = url;
      continue;
    }
    sources.push(url ? { name, url } : { name });
  }
  return sources;
}
