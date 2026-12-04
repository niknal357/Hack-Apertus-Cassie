import { type Lang, TEXTS, billSteps, splitBill } from '../genui';
import type { OrbFigureSpec } from '../orb/figures';

/**
 * What the orb turns into during Cassie's welcome (welcome.ts): the figure for each mark
 * of the spoken line, with its few words in the language of the screen.
 *
 * The example is test question 2 of the challenge: a deductible of CHF 300 and a
 * recognised doctor's bill of CHF 1'000. Only these two numbers are set here. What the
 * customer and the insurer pay is worked out by the same sums as every answer of the
 * assistant (genui/maths.ts), and drawn by the same figures (genui/scenes.ts): CHF 300,
 * then 10 % of the remaining CHF 700, so CHF 370 in all, and CHF 630 for the insurer.
 */
const EXAMPLE = { bill: 1000, franchise: 300 };

/** The marks of the spoken line, and the step of the bill each one shows. */
const STEPS: Record<string, string> = {
  deductible: 'franchise',
  bill: 'bill',
  first: 'first',
  share: 'share',
  second: 'second',
  third: 'third',
  total: 'total',
  limit: 'limit',
};

/** Names of the figures of the welcome. The mark `orb` is the orb itself. */
export const WELCOME_FIGURES: readonly string[] = Object.keys(STEPS);

/** The figure for a mark of the welcome, or `null` for the orb itself and for unknown names. */
export function welcomeFigure(name: string | null, locale: Lang): OrbFigureSpec | null {
  if (!name || !Object.hasOwn(STEPS, name)) return null;
  const split = splitBill(EXAMPLE);
  return split ? (billSteps(split, TEXTS[locale])[STEPS[name]] ?? null) : null;
}
