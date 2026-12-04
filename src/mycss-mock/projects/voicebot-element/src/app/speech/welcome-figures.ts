import type { OrbFigureSpec } from '../orb/figures';

/**
 * What the orb turns into during Cassie's welcome (welcome.ts): the figure for each mark
 * of the spoken line, with its few words in the language of the screen.
 *
 * The example is test question 2 of the challenge: a deductible of CHF 300 and a
 * recognised doctor's bill of CHF 1'000. The customer pays CHF 300, then 10 % of the
 * remaining CHF 700, which is CHF 70, so CHF 370 in all; the insurer pays CHF 630. The
 * co-payment of adults is limited to CHF 700 a year. All numbers are part of the script.
 */
type Locale = 'de' | 'fr' | 'it' | 'en';

const WORDS: Record<Locale, { deductible: string; share: string; you: string; of: string }> = {
  de: { deductible: 'Franchise', share: 'Selbstbehalt', you: 'Sie', of: 'von' },
  fr: { deductible: 'Franchise', share: 'Quote-part', you: 'Vous', of: 'sur' },
  it: { deductible: 'Franchigia', share: 'Aliquota', you: 'Lei', of: 'di' },
  en: { deductible: 'Deductible', share: 'Co-payment', you: 'You', of: 'of' },
};

/** The bill as one bar in three parts. Only the labels and what is pointed out change. */
function bill(
  words: (typeof WORDS)[Locale],
  step: 'first' | 'share' | 'second' | 'third',
): OrbFigureSpec {
  const told = { first: 1, share: 2, second: 2, third: 3 }[step];
  const labels = [
    `${words.deductible}\nCHF 300`,
    step === 'share' ? '10 %' : `${words.share}\nCHF 70`,
    'CSS\nCHF 630',
  ];
  return {
    kind: 'split',
    parts: [300, 70, 630].map((value, i) => ({
      value,
      // A part gets its words when it is spoken of, and stands out while it is.
      ...(i < told ? { label: labels[i] } : {}),
      emphasis: i === told - 1 ? 'accent' : i < told ? 'normal' : 'faint',
    })),
  };
}

const FIGURES: Record<string, (words: (typeof WORDS)[Locale]) => OrbFigureSpec> = {
  deductible: () => ({ kind: 'amount', text: 'CHF 300', icon: 'health' }),
  bill: () => ({ kind: 'amount', text: 'CHF 1’000', icon: 'bill' }),
  first: (words) => bill(words, 'first'),
  share: (words) => bill(words, 'share'),
  second: (words) => bill(words, 'second'),
  third: (words) => bill(words, 'third'),
  total: (words) => ({
    kind: 'bars',
    bars: [
      { value: 370, label: words.you, valueLabel: 'CHF 370' },
      { value: 630, label: 'CSS', valueLabel: 'CHF 630' },
    ],
    highlight: 0,
  }),
  limit: (words) => ({
    kind: 'meter',
    value: 70,
    max: 700,
    centre: `CHF 70\n${words.of} 700`,
  }),
};

/** Names of the figures of the welcome. The mark `orb` is the orb itself. */
export const WELCOME_FIGURES: readonly string[] = Object.keys(FIGURES);

/** The figure for a mark of the welcome, or `null` for the orb itself and for unknown names. */
export function welcomeFigure(name: string | null, locale: Locale): OrbFigureSpec | null {
  if (!name || !Object.hasOwn(FIGURES, name)) return null;
  return FIGURES[name](WORDS[locale]);
}
