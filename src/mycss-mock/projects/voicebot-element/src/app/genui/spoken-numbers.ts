/**
 * Numbers as speech recognition delivers them: digits, or spelled out in German, Swiss
 * German, French, Italian or English ("drühundert", "zwöituusig füfhundert", "deux mille").
 *
 * Ported from the generative UI demo (gen-ui/demo/index.html on the branch gen-ui-demo).
 */
import { num } from './maths';

const UNITS: [string, number][] = (
  [
    ['ein eins eis ei one un une uno', 1],
    ['zwei zwöi zwoi zwo two deux due dui', 2],
    ['drei drü drüü three trois tre', 3],
    ['vier four quatre quattro', 4],
    ['fünf füf foif five cinq cinque', 5],
    ['sechs sächs six sei', 6],
    ['sieben siebe sibe seven sept sette', 7],
    ['acht eight huit otto', 8],
    ['neun nüün nün nine neuf nove', 9],
    ['zehn zäh zeh ten dix dieci', 10],
    ['elf eleven onze undici', 11],
    ['zwölf zwölfi twelve douze dodici', 12],
    ['thirteen treize tredici', 13],
    ['fourteen quatorze quattordici', 14],
    ['fünfzehn füfzäh fifteen quinze quindici', 15],
    ['sechzehn sächzäh sixteen seize sedici', 16],
    ['siebzehn sibezäh seventeen diciassette', 17],
    ['eighteen diciotto', 18],
    ['nineteen diciannove', 19],
    ['zwanzig zwänzg twenty vingt venti', 20],
    ['dreissig dreißig drissg driissg thirty trente trenta', 30],
    ['vierzig vierzg forty quarante quaranta', 40],
    ['fünfzig füfzg fifty cinquante cinquanta', 50],
    ['sechzig sächzg sixty soixante sessanta', 60],
    ['siebzig sibezg seventy septante settanta', 70],
    ['achtzig achzg eighty huitante octante ottanta', 80],
    ['neunzig nünzg ninety nonante novanta', 90],
  ] as [string, number][]
)
  .flatMap(([words, value]) => words.split(' ').map((word): [string, number] => [word, value]))
  // The longest word first, so that "fünfzehn" is not read as "fünf" and a rest.
  .sort((a, b) => b[0].length - a[0].length);

const MULTIPLIERS: [string, number][] = [
  ['hundert', 100],
  ['hundred', 100],
  ['cents', 100],
  ['cento', 100],
  ['cent', 100],
  ['tausend', 1000],
  ['tuusig', 1000],
  ['tuusend', 1000],
  ['thousand', 1000],
  ['mille', 1000],
  ['mila', 1000],
];
const JOINS = ['und', 'and', 'et', 'e'];

/** The number a run of letters spells if it is made of number words only, else null. */
export function wordNumber(written: string): number | null {
  // "quatre-vingt" is eighty, not four and twenty; "quatre-vingt-dix" is eighty and ten.
  const word = written.replace(/quatre[- ]?vingts?/g, 'huitante');
  let at = 0;
  let total = 0;
  let current = 0;
  let big = false;
  let any = false;
  // Below a hundred a number has one word for its tens and one for the rest ("fünfundzwanzig"),
  // or ten and a digit ("dix-neuf"). Anything else is two numbers, which are not added up.
  let tens = 0;
  let small: number[] = [];
  while (at < word.length) {
    if (word[at] === '-' || word[at] === ' ') {
      at++;
      continue;
    }
    const multiplier = MULTIPLIERS.find(([name]) => word.startsWith(name, at));
    if (multiplier) {
      if (multiplier[1] === 100) current = (current || 1) * 100;
      else {
        total += (current || 1) * 1000;
        current = 0;
      }
      big = any = true;
      tens = 0;
      small = [];
      at += multiplier[0].length;
      continue;
    }
    // "und", "and", "et" between two parts, before "e", which also begins "ein" and "elf".
    const join = JOINS.slice(0, 3).find(
      (name) => any && word.startsWith(name, at) && at + name.length < word.length,
    );
    if (join) {
      at += join.length;
      continue;
    }
    const unit = UNITS.find(([name]) => word.startsWith(name, at));
    if (unit) {
      if (unit[1] >= 20) {
        if (++tens > 1) return null;
      } else {
        small.push(unit[1]);
        // "dix-neuf", "dreizehn": ten and a digit, in either order.
        const teen = small.length === 2 && small.includes(10) && Math.min(...small) < 10;
        if (small.length > 2 || (small.length === 2 && !teen)) return null;
      }
      current += unit[1];
      any = true;
      at += unit[0].length;
      continue;
    }
    if (any && word.startsWith('e', at) && at + 1 < word.length) {
      at++;
      continue;
    }
    return null;
  }
  const value = total + current;
  // A lone small number word is too often an article ("ein", "un", "one").
  return any && (big || value >= 20) ? value : null;
}

/** The text with its spelled-out numbers written in digits. Always takes the longest run of words. */
export function digitize(text: string): string {
  const words = text.slice(0, 4000).split(/(\s+)/);
  const out: string[] = [];
  for (let i = 0; i < words.length;) {
    if (!words[i] || /\s/.test(words[i])) {
      out.push(words[i++]);
      continue;
    }
    let best: { end: number; value: number; tail: string } | null = null;
    // Up to eight words: "one thousand two hundred and thirty four".
    for (let end = i; end < Math.min(words.length, i + 15); end += 2) {
      const run = words
        .slice(i, end + 1)
        .join(' ')
        .toLowerCase()
        .replace(/[.,!?;:]+$/, '');
      const value = wordNumber(run);
      if (value !== null) {
        best = { end, value, tail: (words[end].match(/[.,!?;:]+$/) ?? [''])[0] };
      }
    }
    if (best) {
      out.push(best.value + best.tail);
      i = best.end + 1;
    } else {
      out.push(words[i++]);
    }
  }
  return out.join('');
}

/** A number in a text, and where it stands. */
export interface FoundNumber {
  value: number;
  at: number;
  end: number;
}

/** A number is not a part of a longer run of digits and signs, such as a date ("5.12.2025"). */
const ALONE = { before: String.raw`(?<![\d.,])`, after: String.raw`(?![.,]?\d)` };
const CENTS = String.raw`(?:[.,]\d{1,2})?`;
/** Groups of three digits: "1'500", "1 500", and "1.500" or "1,500" as speech recognition writes them. */
const GROUPED = new RegExp(
  `${ALONE.before}(?:\\d{1,3}(?:['’ .,]\\d{3})+${CENTS}|\\d+${CENTS})${ALONE.after}`,
  'g',
);
const UNGROUPED = new RegExp(`${ALONE.before}\\d+${CENTS}${ALONE.after}`, 'g');

/** The amount a run of digits and signs writes: all but the last one or two digits after a sign are francs. */
function written(text: string): number | undefined {
  const [, whole, cents] = /^(.*?)(?:[.,](\d{1,2}))?$/.exec(text) ?? [];
  return num(`${(whole ?? '').replace(/\D/g, '')}${cents ? `.${cents}` : ''}`);
}

/** The numbers written in digits in a text, in order: "1'500", "1.500", "12.50", "800". */
export function numbersIn(text: string): FoundNumber[] {
  const found: FoundNumber[] = [];
  for (const match of text.matchAll(GROUPED)) {
    const value = written(match[0]);
    if (value !== undefined) {
      found.push({ value, at: match.index, end: match.index + match[0].length });
    }
  }
  return found;
}

/**
 * Every number a text names, spelled out or in digits, in each way it can be read:
 * "12 300" is twelve thousand three hundred, and it is also 12 and 300.
 */
export function saidNumbers(text: string): Set<number> {
  const digits = digitize(text);
  const said = new Set(numbersIn(digits).map((found) => found.value));
  for (const match of digits.replace(/['’]/g, '').matchAll(UNGROUPED)) {
    const value = written(match[0]);
    if (value !== undefined) said.add(value);
  }
  return said;
}
