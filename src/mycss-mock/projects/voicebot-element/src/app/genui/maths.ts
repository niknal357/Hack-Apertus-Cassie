/**
 * The sums of the cost sharing in basic insurance, worked out here and nowhere else.
 *
 * The language model never calculates: it only passes on the numbers the customer said.
 * Ported from the generative UI demo (gen-ui/demo/index.html on the branch gen-ui-demo).
 */

/** Per cent of the costs above the deductible that the customer pays (the co-payment). */
export const RATE = 10;
/** The most an adult pays in co-payment per calendar year, in francs. */
export const CAP = 700;
/** Larger amounts than this are not taken for a bill or a deductible. */
const MOST = 9_999_999;

/** A number as people and models write it ("CHF 1'000", "1500.-", "12,50"), or undefined. */
export function num(value: unknown): number | undefined {
  if (value === null || value === undefined || value === '') return undefined;
  const text = String(value)
    .slice(0, 40)
    .replace(/chf|s?fr\.?/gi, '')
    .replace(/['’\s]/g, '')
    .replace(/\.[-–]$/, '')
    .replace(/,(\d{1,2})$/, '.$1');
  if (!/^-?\d+(\.\d+)?$/.test(text)) return undefined;
  const number = Number(text);
  return Math.abs(number) <= MOST ? number : undefined;
}

/** An amount without its currency: 1000 is "1’000", 12.5 is "12.50". */
export function plain(amount: number): string {
  const [whole, cents] = (Math.round(amount * 100) / 100).toFixed(2).split('.');
  const grouped = whole.replace(/\B(?=(\d{3})+$)/g, '’');
  return cents === '00' ? grouped : `${grouped}.${cents}`;
}

/** An amount in francs: "CHF 1’000". */
export const money = (amount: number): string => `CHF ${plain(amount)}`;

/** The numbers of a case, as far as the customer has said them. */
export interface Numbers {
  /** One bill. */
  bill?: number;
  /** The deductible the customer chose (Franchise). */
  franchise?: number;
  /** What the customer has already paid towards the deductible this calendar year. */
  used?: number;
  /** All medical costs of this calendar year so far. */
  spent?: number;
}
export type Slot = keyof Numbers;

/** How one bill is divided between the customer and the insurer. */
export interface BillSplit {
  bill: number;
  franchise: number;
  used: number;
  /** The part of the bill that falls into the deductible: the customer pays it. */
  deductible: number;
  /** What is left of the bill after the deductible. */
  rest: number;
  /** The customer's co-payment on the rest. */
  copayment: number;
  /** Co-payment already paid this year before this bill, as far as known. */
  copaymentBefore: number;
  /** What the insurer pays. */
  insurer: number;
  /** The yearly limit cut the co-payment short, or left none of it to pay. */
  capped: boolean;
  /** Deductible part and co-payment together. */
  you: number;
}

/** An amount in whole Rappen. */
const rappen = (francs: number): number => Math.round(francs * 100);

/** One bill: first the deductible, then 10 % of the rest, the insurer pays what remains. */
export function splitBill(numbers: Numbers): BillSplit | null {
  const { bill, franchise } = numbers;
  if (bill === undefined || franchise === undefined || !(bill > 0) || !(franchise >= 0)) {
    return null;
  }
  // In whole Rappen, so that the two shares always add up to the bill.
  const all = rappen(bill);
  const whole = rappen(franchise);
  // Where the costs of the year so far are known, they tell what is paid already:
  // of the deductible (unless the customer said that themselves) and of the co-payment.
  const year = numbers.spent === undefined ? null : yearSoFar({ franchise, spent: numbers.spent });
  const paid = numbers.used ?? year?.deductible ?? 0;
  const used = Math.min(Math.max(rappen(paid), 0), whole);
  const deductible = Math.min(all, whole - used);
  const rest = all - deductible;
  const raw = Math.round((rest * RATE) / 100);
  const open = rappen(CAP) - rappen(year?.copayment ?? 0);
  const copayment = Math.min(raw, open);
  return {
    bill: all / 100,
    franchise: whole / 100,
    used: used / 100,
    deductible: deductible / 100,
    rest: rest / 100,
    copayment: copayment / 100,
    copaymentBefore: year?.copayment ?? 0,
    insurer: (rest - copayment) / 100,
    capped: raw > open,
    you: (deductible + copayment) / 100,
  };
}

/** Where the customer stands in the calendar year. */
export interface YearSoFar {
  franchise: number;
  spent: number;
  /** Paid towards the deductible. */
  deductible: number;
  /** Paid in co-payment, of at most CAP. */
  copayment: number;
  paid: number;
  /** The most that can still come this year. */
  left: number;
  /** Yearly costs above which the customer pays nothing more. */
  freeFrom: number;
}

/** The whole year: how full the deductible and the co-payment limit are. */
export function yearSoFar(numbers: Numbers): YearSoFar | null {
  const { franchise, spent } = numbers;
  if (franchise === undefined || spent === undefined || !(franchise >= 0) || !(spent >= 0)) {
    return null;
  }
  const whole = rappen(franchise);
  const all = rappen(spent);
  const deductible = Math.min(all, whole);
  const copayment = Math.min(Math.round(((all - deductible) * RATE) / 100), rappen(CAP));
  return {
    franchise: whole / 100,
    spent: all / 100,
    deductible: deductible / 100,
    copayment: copayment / 100,
    paid: (deductible + copayment) / 100,
    left: (whole + rappen(CAP) - deductible - copayment) / 100,
    freeFrom: whole / 100 + (CAP * 100) / RATE,
  };
}
