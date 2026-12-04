/**
 * The conversation logic of the generative UI: which figure answers what the customer
 * said, which number is still missing, and what the assistant says and asks next.
 *
 * Two kinds of turn:
 * - A question goes to the language model, which answers twice in parallel: a short
 *   spoken answer, and a panel in UIDL that picks the graphic and passes on the
 *   customer's numbers. `fromModel` reads both.
 * - A short reply to the assistant's own question ("drühundert", "nein") is read here,
 *   without the model: `fromReply`.
 *
 * The model never calculates and never asks for numbers. Every amount comes from
 * maths.ts, every question for a number and every sentence that names a result is a fixed
 * one, and a number counts as the customer's only if the customer said it.
 *
 * Ported from the generative UI demo (gen-ui/demo/index.html on the branch gen-ui-demo).
 */
import { type Numbers, type Slot, num, splitBill, yearSoFar } from './maths';
import {
  type Mode,
  type Scene,
  type TimelineEvent,
  NEEDS,
  askStep,
  billScene,
  caseScene,
  factorsScene,
  handoverStep,
  timelineScene,
  yearScene,
} from './scenes';
import { digitize, numbersIn, saidNumbers } from './spoken-numbers';
import {
  type AskedSlot,
  type Lang,
  type Part,
  type Texts,
  SOURCES,
  TEXTS,
  guessLang,
} from './texts';
import { type UidlNode, collect, parseUidl } from './uidl';

/** One thing said in the conversation, by the customer or by the assistant. */
export type Said = ['user' | 'assistant', string];

/** What the assistant does in answer to one thing the customer said. */
export interface Turn {
  lang: Lang;
  /** What the assistant says. May be empty when it only asks. */
  say: string;
  /** The question it asks right after, for a number or for a choice. */
  question?: string;
  /** What the orb shows, step by step. `null`: what is on the screen stays. Empty: the orb itself. */
  scene: Scene | null;
  /** Answers offered for a question of the model's, to press instead of saying them. */
  chips?: { question: string; options: string[] };
  /**
   * Where in `say` each figure step is spoken of: the step's name and the place of its
   * sentence, counted in characters. None: the steps follow each other at an even pace.
   */
  marks?: { step: string; at: number }[];
  /** Names of the sources the answer rests on. */
  sources: string[];
  /** What the amounts shown rest on where the customer has not said it, in a few words. */
  note?: string;
  /** True if the turn was worked out without the language model. */
  local: boolean;
}

interface Conversation {
  lang: Lang;
  /** The graphic the case is heading for. */
  mode: Mode | null;
  /** The numbers the customer has said. The deductible and "already paid" carry over to the next bill. */
  numbers: Numbers;
  /** The number the assistant has just asked for. */
  asking: Slot | null;
  /** The soft question for "already paid this year" is asked once. */
  usedAsked: boolean;
}

type Reply = { got: Numbers } | { dunno: Slot } | { yes: true };

/** Words that name a number, next to which a number is taken for it. */
const KEYWORD: Record<Slot, RegExp> = {
  bill: /rechnung|rechnig|facture|fattura|bill|invoice|betrag|montant|importo/i,
  franchise: /fran ?[sc]h?ise|franchigia|deductible/i,
  used: /bezahlt|zahlt|payé|pagato|paid|schon|déjà|già|already/i,
  spent: /kosten|chöschte|frais|spese|costs|ausgaben/i,
};
const SAID_NO =
  /^(nein|nei|nö|nope|no|non|rien|niente|nothing|none|not yet|noch nichts|nichts|nüt|nonig|pas encore|ancora niente)(?![\p{L}\d])/iu;
const SAID_YES = /^(ja|jo|jä|oui|sì|si|yes|yeah)(?![\p{L}\d])/iu;
const DUNNO =
  /weiss? (es |ich )?nicht|weiß (es |ich )?nicht|keine ahnung|kei ahnig|weiss nöd|weis nöd|sais pas|sais plus|non (lo )?so|don'?t know|not sure|no idea/i;
/** The comparison of deductibles answers only the question which one to choose. */
const CHOICE =
  /empfehl|wähle|welche franchise|well?i franchise|höhere|tiefere|niedrigere|wechseln|ändern|lohnt|conviene|scegli|consigli|alta o bassa|choisir|recommand|quelle franchise|haute ou basse|which deductible|choose|recommend|should i|higher or lower/i;
/** A spoken answer does not talk about the picture next to it. */
const ABOUT_THE_FIGURE = /grafik|graphique|grafic|graphic|chart/i;
const MAIN = ['timeline', 'factors', 'split', 'year', 'need'];
/** A reply of more words than this is a new question, not an answer to ours. */
const REPLY_WORDS = 8;
const HISTORY = 8;

/** Special tokens some models leave in their text. */
const clean = (text: string): string => text.replace(/<\|[^|]*\|>/g, '');

/** The first two sentences of a text, and whether more followed. An answer is cut there. */
export function twoSentences(text: string): { text: string; cut: boolean } {
  let seen = 0;
  for (const match of text.matchAll(/[.!?](?=\s+\S)/g)) {
    if (++seen === 2) return { text: text.slice(0, match.index + 1), cut: true };
  }
  return { text, cut: false };
}

/** A label written by the model: a few words at most, on one line. */
function label(text: string | null, limit = 60): string | null {
  const tidy = (text ?? '').replace(/\s+/g, ' ').trim();
  return tidy ? Array.from(tidy).slice(0, limit).join('') : null;
}

const words = (text: string): number => text.trim().split(/\s+/).filter(Boolean).length;

/** A bill or a year as far as it is known. */
interface Case {
  mode: Mode;
  numbers: Numbers;
  missing: AskedSlot[];
}

const SLOTS: readonly Slot[] = ['bill', 'franchise', 'used', 'spent'];
const sameCase = (one: Case, other: Case): boolean =>
  one.mode === other.mode && SLOTS.every((slot) => one.numbers[slot] === other.numbers[slot]);

/**
 * The result of a complete case as the assistant says it: sentence by sentence, built from
 * the same sums as the figure, each sentence with the figure step it speaks of.
 */
function explained(mode: Mode, numbers: Numbers, t: Texts): { say: string; marks: Turn['marks'] } {
  const year = mode === 'year' ? yearSoFar(numbers) : null;
  const split = mode === 'split' ? splitBill(numbers) : null;
  const parts: Part[] = year ? t.explainYear(year) : split ? t.explainSplit(split) : [];
  const marks: NonNullable<Turn['marks']> = [];
  let say = '';
  for (const [step, text] of parts) {
    if (say) say += ' ';
    if (step) marks.push({ step, at: say.length });
    say += text;
  }
  return { say, marks };
}

/** A question for the language model. */
export interface ModelRequest {
  text: string;
  lang: Lang;
  /** The conversation so far, oldest first. */
  history: Said[];
}

export class GenUi {
  private conv: Conversation;
  private history: Said[] = [];

  constructor(lang: Lang = 'de') {
    this.conv = { lang, mode: null, numbers: {}, asking: null, usedAsked: false };
  }

  /** The language to answer in while what the customer says does not tell. */
  use(lang: Lang): void {
    this.conv.lang = lang;
  }

  /** The same conversation again, to try an answer on without changing this one. */
  copy(): GenUi {
    const twin = new GenUi(this.conv.lang);
    twin.conv = { ...this.conv, numbers: { ...this.conv.numbers } };
    twin.history = this.history.map((entry): Said => [...entry]);
    return twin;
  }

  /** Forgets the conversation. */
  reset(lang: Lang = this.conv.lang): void {
    this.conv = { lang, mode: null, numbers: {}, asking: null, usedAsked: false };
    this.history = [];
  }

  /**
   * Reads a short reply to the question the assistant asked. Returns the turn, or `null`
   * if this is not such a reply: then the model has to answer (`request`, `fromModel`).
   */
  fromReply(said: string): Turn | null {
    const reply = this.readReply(said);
    if (!reply) return null;
    const conv = this.conv;
    const t = TEXTS[conv.lang];
    let turn: Turn;
    if ('got' in reply) {
      Object.assign(conv.numbers, reply.got);
      if (reply.got.used !== undefined) conv.usedAsked = true;
      turn = this.nextStep();
    } else if ('yes' in reply) {
      turn = this.turn({ question: t.howMuch, scene: null });
    } else if (reply.dunno === 'used') {
      // Not knowing what was paid so far is fine: the bill stays as it is, and what it assumes is said.
      conv.asking = null;
      conv.usedAsked = true;
      turn = this.turn({
        say: t.sayAssume,
        scene: null,
        sources: [SOURCES['S1']],
        note: this.assumed(conv.numbers, t),
      });
    } else {
      // The same number is asked for again, with a hint where to find it.
      const slot = reply.dunno as AskedSlot;
      const scene = caseScene(conv.mode ?? 'split', conv.numbers, slot, t);
      if (slot === 'franchise') scene.push(handoverStep(t.inMyCss, 'mycss'));
      turn = this.turn({ question: t.help[slot], scene });
    }
    this.remember(said, turn);
    return turn;
  }

  /** What to send to the model for a question: its language and the conversation so far. */
  request(said: string): ModelRequest {
    // A short message without clues stays in the language of the conversation.
    const lang =
      words(said) < 4 && this.conv.mode ? this.conv.lang : guessLang(said, this.conv.lang);
    return { text: said, lang, history: this.history.slice(-HISTORY) };
  }

  /**
   * The turn for a question the model has answered: `answer` is its spoken answer,
   * `panel` its UIDL lines. Both are taken as they come, complete or not.
   */
  fromModel(request: ModelRequest, answer: string, panel: string): Turn {
    const { text: said, lang } = request;
    const t = TEXTS[lang];
    const spoken = this.spoken(answer);
    // A number is the customer's own only if the customer said it in this conversation, or
    // it was taken up before. What the model says itself is no evidence: its answer often
    // names an example amount, and its panel then passes that on as the customer's.
    const mine = new Set<number>();
    for (const [who, text] of [['user', said] as Said, ...request.history]) {
      if (who === 'user') for (const value of saidNumbers(text)) mine.add(value);
    }
    for (const value of Object.values(this.conv.numbers)) {
      if (value !== undefined) mine.add(value);
    }
    const own = (value: string): number | undefined => {
      const number = num(value);
      return number !== undefined && number >= 0 && mine.has(number) ? number : undefined;
    };

    const tree = parseUidl(clean(panel));
    // One main graphic per panel: dates before the comparison, before a bill or year, before a question for numbers.
    const main = collect(tree, MAIN);
    const keep =
      main.find((node) => node.name === 'timeline') ??
      main.find((node) => node.name === 'factors') ??
      main.find((node) => node.name === 'split' || node.name === 'year') ??
      main[0];

    let scene: Scene = [];
    let found: Case | null = null;
    /** A bill or a year: drawn when its numbers are complete, else shown as far as known. */
    const caseOf = (mode: Mode, node: UidlNode | null, slots: readonly Slot[]): Scene => {
      const earlier: Numbers = {};
      if (this.conv.numbers.franchise !== undefined)
        earlier.franchise = this.conv.numbers.franchise;
      if (mode === 'split' && this.conv.numbers.used !== undefined) {
        earlier.used = this.conv.numbers.used;
      }
      // The costs of the year tell what is paid already, also for the bill that comes next.
      if (this.conv.numbers.spent !== undefined) earlier.spent = this.conv.numbers.spent;
      const numbers: Numbers = { ...earlier };
      for (const slot of slots) {
        const value = node && Object.hasOwn(node.props, slot) ? own(node.props[slot]) : undefined;
        // A bill of nothing is no bill: it is asked for.
        if (value !== undefined && (slot !== 'bill' || value > 0)) numbers[slot] = value;
      }
      const missing = NEEDS[mode].filter((slot) => numbers[slot] === undefined);
      found = { mode, numbers, missing };
      if (missing.length) return caseScene(mode, numbers, missing[0], t);
      return mode === 'year' ? yearScene(numbers, t) : billScene(numbers, t);
    };
    if (keep) {
      switch (keep.name) {
        case 'split':
          scene = caseOf('split', keep, ['bill', 'franchise', 'used']);
          break;
        case 'year':
          scene = caseOf('year', keep, ['franchise', 'spent']);
          break;
        case 'need':
          // The costs of the year, asked for or passed on, make it a question about the year.
          scene =
            keep.words.includes('spent') || Object.hasOwn(keep.props, 'spent')
              ? caseOf('year', keep, ['franchise', 'spent'])
              : caseOf('split', keep, ['bill', 'franchise', 'used']);
          break;
        case 'factors':
          scene = CHOICE.test(said) ? factorsScene(t) : caseOf('split', null, []);
          break;
        case 'timeline':
          scene = timelineScene(
            keep.children
              .filter((child) => child.name === 'event')
              .map((child): TimelineEvent => ({
                label: label(child.label, 24) ?? '',
                kind: (child.props['kind'] ?? 'other').toLowerCase(),
                date: child.props['date'] ?? '',
              })),
            lang,
            mine,
          );
          break;
      }
    }

    // A question of the model's own, with answers to press.
    let chips: Turn['chips'];
    const ask = collect(tree, ['ask'])[0];
    if (ask) {
      const labels = ask.children
        .filter((child) => child.name === 'chip')
        .map((child) => label(child.label, 32))
        .filter((option): option is string => option !== null);
      // The same answer is offered once.
      const options = [...new Set(labels)].slice(0, 4);
      const question = label(ask.label);
      if (question && options.length) {
        chips = { question, options };
        if (!scene.length) scene.push(askStep());
      }
    }
    for (const node of collect(tree, ['handover']).slice(0, 1)) {
      scene.push(handoverStep(label(node.label, 28), node.props['channel']));
    }
    const sources = [...new Set(collect(tree, ['source']).flatMap((node) => node.ids))]
      .filter((id) => Object.hasOwn(SOURCES, id))
      .map((id) => SOURCES[id]);

    // The assistant asks for the first missing number; after a bill, once, whether more was paid this year.
    const conv = this.conv;
    conv.lang = lang;
    let question: string | undefined;
    const settled = found as Case | null;
    const before: Case = { mode: conv.mode ?? 'split', numbers: { ...conv.numbers }, missing: [] };
    /** The case was complete, and so was explained, before this turn. */
    const shownBefore =
      conv.mode !== null && NEEDS[conv.mode].every((slot) => conv.numbers[slot] !== undefined);
    if (settled) {
      conv.mode = settled.mode;
      conv.numbers = { ...settled.numbers };
      if (settled.missing.length) {
        conv.asking = settled.missing[0];
        question = t.askFor[settled.missing[0]];
      } else if (settled.mode === 'split' && !conv.usedAsked && this.assumed(settled.numbers, t)) {
        conv.usedAsked = true;
        conv.asking = 'used';
        question = t.usedSoft;
      } else {
        conv.asking = null;
      }
    } else {
      // A panel without numbers (a handover, dates, a comparison) ends the question for one.
      conv.asking = null;
    }
    // One question at a time: the one for a number comes before one of the model's own.
    if (question) chips = undefined;
    else if (chips) question = chips.question;

    const note =
      settled && settled.mode === 'split' && !settled.missing.length
        ? this.assumed(settled.numbers, t)
        : undefined;
    // Once the case is complete the assistant says its result, in a fixed sentence built from
    // the same sums as the figure. The model's own sentence stays general, or names amounts
    // of its own that the figure would contradict.
    // A question about the case already on the screen is answered by the model: the
    // explanation is not said a second time.
    const again = !!settled && shownBefore && sameCase(settled, before) && !!spoken;
    const result =
      settled && !settled.missing.length && !again
        ? explained(settled.mode, settled.numbers, t)
        : null;
    const turn: Turn = {
      lang,
      say: result?.say ?? spoken,
      ...(result ? { marks: result.marks } : {}),
      question,
      scene,
      chips,
      sources,
      note,
      local: false,
    };
    this.remember(said, turn);
    return turn;
  }

  /** The turn when the model could not be reached: an apology, and the figure stays. */
  failed(request: ModelRequest): Turn {
    return {
      lang: request.lang,
      say: TEXTS[request.lang].sorry,
      scene: null,
      sources: [],
      local: true,
    };
  }

  /** The model's spoken answer as it is said: two sentences at most, none about the figure. */
  private spoken(answer: string): string {
    const short = twoSentences(clean(answer).replace(/\s+/g, ' ').trim()).text;
    const kept = (short.match(/[^.!?]+[.!?]*/g) ?? []).filter(
      (sentence) => !ABOUT_THE_FIGURE.test(sentence),
    );
    const text = kept.join('').trim();
    return (text || short).slice(0, 400);
  }

  /** Reads a short spoken reply to the question that was asked. Null: not an answer to it. */
  private readReply(said: string): Reply | null {
    const conv = this.conv;
    const text = digitize(said);
    if (!conv.asking || words(text) > REPLY_WORDS) return null;
    const slots: Slot[] =
      conv.mode === 'year' ? ['franchise', 'spent'] : ['bill', 'franchise', 'used'];
    // A question, or words about the other kind of case, are a new matter for the model.
    if (text.includes('?') || KEYWORD[conv.mode === 'year' ? 'bill' : 'spent'].test(text)) {
      return null;
    }
    const numbers = numbersIn(text);
    const got: Numbers = {};
    const free: number[] = [];
    numbers.forEach((number, i) => {
      // "Rechnung 800, Franchise 300": a word next to a number says which one it is.
      const before = text.slice(i ? numbers[i - 1].end : 0, number.at);
      const after = text.slice(number.end, numbers[i + 1]?.at ?? text.length);
      const slot =
        slots.find((name) => KEYWORD[name].test(before)) ??
        slots.find((name) => KEYWORD[name].test(after));
      if (slot && got[slot] === undefined) got[slot] = number.value;
      else free.push(number.value);
    });
    for (const value of free) {
      // A bare number answers the question that was asked, then fills what else is open.
      const slot = [conv.asking, ...slots].find(
        (name) =>
          got[name] === undefined && (name === conv.asking || conv.numbers[name] === undefined),
      );
      if (slot) got[slot] = value;
    }
    if (got.bill !== undefined && !(got.bill > 0)) delete got.bill;
    if (numbers.length) return { got };
    const trimmed = text.trim();
    if (DUNNO.test(trimmed)) return { dunno: conv.asking };
    if (conv.asking === 'used' && SAID_NO.test(trimmed)) return { got: { used: 0 } };
    if (conv.asking === 'used' && SAID_YES.test(trimmed)) return { yes: true };
    return null;
  }

  /** Where the case stands now: what to show, what to say, and the next question. */
  private nextStep(): Turn {
    const conv = this.conv;
    const t = TEXTS[conv.lang];
    const mode = conv.mode ?? 'split';
    const missing = NEEDS[mode].filter((slot) => conv.numbers[slot] === undefined);
    if (missing.length) {
      conv.asking = missing[0];
      return this.turn({
        question: t.askFor[missing[0]],
        scene: caseScene(mode, conv.numbers, missing[0], t),
      });
    }
    if (mode === 'year') {
      conv.asking = null;
      return this.turn({
        ...explained('year', conv.numbers, t),
        scene: yearScene(conv.numbers, t),
        sources: [SOURCES['S1']],
      });
    }
    let question: string | undefined;
    // Asked only where it changes the bill: while part of it falls into the deductible.
    if (!conv.usedAsked && this.assumed(conv.numbers, t)) {
      conv.usedAsked = true;
      conv.asking = 'used';
      question = t.usedSoft;
    } else {
      conv.asking = null;
    }
    return this.turn({
      ...explained('split', conv.numbers, t),
      question,
      scene: billScene(conv.numbers, t),
      sources: [SOURCES['S1']],
      note: this.assumed(conv.numbers, t),
    });
  }

  /** The note for a bill whose deductible part rests on nothing having been paid before. */
  private assumed(numbers: Numbers, t: Texts): string | undefined {
    const split = splitBill(numbers);
    return split &&
      numbers.used === undefined &&
      numbers.spent === undefined &&
      split.deductible > 0
      ? t.assume
      : undefined;
  }

  private turn(part: Partial<Turn>): Turn {
    return { lang: this.conv.lang, say: '', scene: null, sources: [], local: true, ...part };
  }

  private remember(said: string, turn: Turn): void {
    const answer = [turn.say, turn.question].filter(Boolean).join(' ');
    this.history.push(['user', said.slice(0, 600)], ['assistant', answer]);
    this.history = this.history.slice(-2 * HISTORY);
  }
}
