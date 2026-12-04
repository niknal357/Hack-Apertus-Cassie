/**
 * UIDL: the few lines in which the language model says what to show.
 *
 *   card "Ihre Rechnung"
 *     split bill=2000 franchise=1500
 *     source S1
 *
 * One element per line: its name, an optional label in quotes, settings as key=value,
 * children indented below their parent. The reader is forgiving on purpose: a model
 * writes other quotes, other names for the same thing, or text around the lines, and
 * whatever it cannot read is left out instead of failing.
 *
 * Ported from the generative UI demo (gen-ui/demo/index.html on the branch gen-ui-demo).
 */
import type { Slot } from './maths';

export type UidlName =
  | 'card'
  | 'split'
  | 'year'
  | 'need'
  | 'timeline'
  | 'event'
  | 'factors'
  | 'factor'
  | 'ask'
  | 'chip'
  | 'handover'
  | 'source';

export interface UidlNode {
  /** The element, `_root` for the whole panel, `_skip` for a line that is not shown. */
  name: UidlName | '_root' | '_skip';
  label: string | null;
  props: Record<string, string>;
  /** Source ids named on the line, such as S1. */
  ids: string[];
  /** Numbers named as bare words ("need bill franchise"). */
  words: Slot[];
  children: UidlNode[];
}

const KNOWN = new Set<string>([
  'card',
  'split',
  'year',
  'need',
  'timeline',
  'event',
  'factors',
  'factor',
  'ask',
  'chip',
  'handover',
  'source',
]);

/** Other names a model uses for the same element. */
const ALIAS: Record<string, UidlName> = {
  costsplit: 'split',
  calc: 'split',
  cost_split: 'split',
  calculation: 'split',
  bar: 'split',
  waterfall: 'split',
  bill: 'split',
  curve: 'year',
  chart: 'year',
  graph: 'year',
  progress: 'year',
  meter: 'year',
  gauge: 'year',
  cap: 'year',
  yearly: 'year',
  input: 'need',
  form: 'need',
  missing: 'need',
  request: 'need',
  calendar: 'timeline',
  date: 'event',
  comparison: 'factors',
  table: 'factors',
  question: 'ask',
  clarify: 'ask',
  chips: 'ask',
  options: 'ask',
  option: 'chip',
  reply: 'chip',
  button: 'chip',
  choice: 'chip',
  contact: 'handover',
  handoff: 'handover',
  referral: 'handover',
  escalate: 'handover',
  cite: 'source',
  citation: 'source',
  ref: 'source',
  src: 'source',
  panel: 'card',
  section: 'card',
  box: 'card',
  container: 'card',
};

/** Words for the numbers of a case. */
const FIELD: Record<string, Slot> = {
  bill: 'bill',
  amount: 'bill',
  rechnung: 'bill',
  invoice: 'bill',
  franchise: 'franchise',
  deductible: 'franchise',
  used: 'used',
  paid: 'used',
  spent: 'spent',
  costs: 'spent',
  total: 'spent',
};

/** A quoted label, a key=value setting, or a bare word. Any kind of quotation mark opens and closes. */
const TOKEN =
  /[“”«»„"]([^“”«»„"]*)[“”«»„"]?|([A-Za-z_][\w-]*)=(?:[“”«»„"]([^“”«»„"]*)[“”«»„"]?|(\S+))|(\S+)/g;

/** Longer panels than this are cut: a panel is a handful of lines. */
const MOST_LINES = 60;
const MOST_LINE_LENGTH = 400;

type Parsed =
  | { indent: number; kind: 'props'; props: Record<string, string> }
  | { indent: number; kind: 'node'; node: UidlNode };

const setting = (quoted: string | undefined, bare: string | undefined): string =>
  (quoted ?? bare ?? '').replace(/^\[|\]$/g, '');

function parseLine(raw: string): Parsed | null {
  const line = raw.slice(0, MOST_LINE_LENGTH).replace(/\t/g, '  ');
  const indent = line.length - line.trimStart().length;
  const body = line.trim();
  if (!body || body.startsWith('```') || /^(uidl|panel)\s*:?$/i.test(body) || body === 'end') {
    return null;
  }
  const tokens = [...body.matchAll(TOKEN)];
  if (!tokens.length) return null;
  // A line of settings only belongs to the element above it.
  if (tokens.every((token) => token[2])) {
    const props: Record<string, string> = {};
    for (const token of tokens) props[token[2].toLowerCase()] = setting(token[3], token[4]);
    return { indent, kind: 'props', props };
  }
  const written = (tokens[0][5] ?? '').toLowerCase().replace(/[[\]():<>-]/g, '');
  const name = Object.hasOwn(ALIAS, written) ? ALIAS[written] : written;
  const node: UidlNode = {
    // Text, lists, notes and headings are not shown, on purpose: the spoken answer explains.
    name: KNOWN.has(name) ? (name as UidlName) : '_skip',
    label: null,
    props: {},
    ids: [],
    words: [],
    children: [],
  };
  if (node.name === '_skip') return { indent, kind: 'node', node };
  for (const token of tokens.slice(1)) {
    if (token[1] !== undefined) {
      node.label ??= token[1];
    } else if (token[2]) {
      node.props[token[2].toLowerCase()] = setting(token[3], token[4]);
    } else if (token[5]) {
      const word = token[5].replace(/[[\],]/g, '');
      if (/^S\d+$/i.test(word)) node.ids.push(word.toUpperCase());
      else if (Object.hasOwn(FIELD, word.toLowerCase())) node.words.push(FIELD[word.toLowerCase()]);
    }
  }
  return { indent, kind: 'node', node };
}

/** Reads a panel. Never fails: what cannot be read is left out. */
export function parseUidl(text: string): UidlNode {
  const root: UidlNode = {
    name: '_root',
    label: null,
    props: {},
    ids: [],
    words: [],
    children: [],
  };
  const stack: { indent: number; node: UidlNode }[] = [{ indent: -1, node: root }];
  let last: UidlNode | null = null;
  for (const raw of text.split('\n').slice(0, MOST_LINES)) {
    const parsed = parseLine(raw);
    if (!parsed) continue;
    if (parsed.kind === 'props') {
      if (last) Object.assign(last.props, parsed.props);
      continue;
    }
    while (stack.length > 1 && stack[stack.length - 1].indent >= parsed.indent) stack.pop();
    stack[stack.length - 1].node.children.push(parsed.node);
    stack.push({ indent: parsed.indent, node: parsed.node });
    if (parsed.node.name !== '_skip') last = parsed.node;
  }
  return root;
}

/** All elements of this name in the panel, in the order they were written. */
export function collect(
  node: UidlNode,
  names: readonly string[],
  out: UidlNode[] = [],
): UidlNode[] {
  if (names.includes(node.name)) out.push(node);
  for (const child of node.children) collect(child, names, out);
  return out;
}
