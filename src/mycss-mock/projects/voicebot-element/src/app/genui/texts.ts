/**
 * Everything the assistant writes and says by itself, in the four languages: the labels
 * of the figures, the questions for a missing number and the sentences built from the
 * computed amounts. Fixed texts, so that what is said and what is shown always agree.
 *
 * Ported from the generative UI demo (gen-ui/demo/index.html on the branch gen-ui-demo),
 * with labels shortened to fit the orb's figures.
 */
import { type BillSplit, type YearSoFar, CAP, money } from './maths';

export type Lang = 'de' | 'fr' | 'it' | 'en';
export const LANGS: readonly Lang[] = ['de', 'fr', 'it', 'en'];

/** The numbers the assistant asks for. `used` is only asked for softly, after a bill is shown. */
export type AskedSlot = 'bill' | 'franchise' | 'spent';

export interface Texts {
  you: string;
  insurer: string;
  /** Labels on the figures. */
  bill: string;
  franchise: string;
  franchiseRest: string;
  copayment: string;
  spent: string;
  paidYear: string;
  most: string;
  of: string;
  /** The question for each number, and the hint for someone who does not know it. */
  askFor: Record<AskedSlot, string>;
  help: Record<AskedSlot, string>;
  usedSoft: string;
  howMuch: string;
  /** The note under a bill worked out without knowing what was paid before, and the same as a sentence. */
  assume: string;
  sayAssume: string;
  inMyCss: string;
  saySplit: (split: BillSplit) => string;
  sayYear: (year: YearSoFar) => string;
  /** The neutral comparison of a low and a high deductible. */
  premiumHigher: string;
  premiumLower: string;
  perYear: string;
  manyVisits: string;
  fewVisits: string;
  /** Said when the answer could not be fetched. */
  sorry: string;
  source: string;
}

export const TEXTS: Record<Lang, Texts> = {
  de: {
    you: 'Sie',
    insurer: 'CSS',
    bill: 'Rechnung',
    franchise: 'Franchise',
    franchiseRest: 'Rest Franchise',
    copayment: 'Selbstbehalt',
    spent: 'Kosten im Jahr',
    paidYear: 'Bezahlt',
    most: 'Höchstens noch',
    of: 'von',
    askFor: {
      bill: 'Wie hoch ist die Rechnung?',
      franchise: 'Wie hoch ist Ihre Franchise?',
      spent: 'Wie viel Arztkosten hatten Sie dieses Jahr bisher?',
    },
    help: {
      bill: 'Der Betrag steht unten auf der Rechnung. Wie hoch ist er?',
      franchise:
        'Ihre Franchise steht auf Ihrer Police und in myCSS. Sagen Sie sie mir, sobald Sie sie haben.',
      spent: 'Eine Schätzung reicht. Wie viel ungefähr?',
    },
    usedSoft:
      'Haben Sie dieses Jahr schon andere Arztrechnungen bezahlt? Dann sagen Sie mir, wie viel.',
    howMuch: 'Wie viel ungefähr?',
    assume: 'Angenommen: dieses Jahr noch nichts an die Franchise bezahlt.',
    sayAssume:
      'Dann rechne ich so, als hätten Sie dieses Jahr noch nichts an die Franchise bezahlt.',
    inMyCss: 'Franchise in myCSS',
    saySplit: (s) =>
      s.rest === 0
        ? `Die ganze Rechnung über ${money(s.bill)} fällt in Ihre Franchise, Sie zahlen sie selbst.`
        : `Von Ihrer Rechnung über ${money(s.bill)} zahlen Sie ${money(s.you)}, die Versicherung ${money(s.insurer)}. ` +
          (s.capped
            ? s.deductible > 0
              ? `Zuerst kommt Ihre Franchise, danach der Selbstbehalt, der auf ${money(CAP)} pro Jahr begrenzt ist.`
              : `Ihre Franchise ist schon aufgebraucht, Sie zahlen nur noch den Selbstbehalt, der auf ${money(CAP)} pro Jahr begrenzt ist.`
            : s.deductible > 0
              ? 'Zuerst kommt Ihre Franchise, danach zahlen Sie 10 % vom Rest.'
              : s.franchise === 0
                ? 'Sie haben keine Franchise, Sie zahlen 10 %.'
                : 'Ihre Franchise ist schon aufgebraucht, Sie zahlen nur noch 10 %.'),
    sayYear: (y) =>
      `Dieses Jahr haben Sie ${money(y.paid)} selbst bezahlt. Höchstens kommen noch ${money(y.left)} dazu.`,
    premiumHigher: 'Prämie höher',
    premiumLower: 'Prämie tiefer',
    perYear: 'pro Jahr',
    manyVisits: 'viele Arztbesuche',
    fewVisits: 'wenige Arztbesuche',
    sorry: 'Das hat gerade nicht geklappt. Bitte versuchen Sie es noch einmal.',
    source: 'Quelle',
  },
  fr: {
    you: 'Vous',
    insurer: 'CSS',
    bill: 'Facture',
    franchise: 'Franchise',
    franchiseRest: 'Reste franchise',
    copayment: 'Quote-part',
    spent: 'Frais annuels',
    paidYear: 'Payé',
    most: 'Au maximum encore',
    of: 'sur',
    askFor: {
      bill: 'De combien est la facture ?',
      franchise: 'Quelle est votre franchise ?',
      spent: 'Combien de frais médicaux avez-vous eus cette année ?',
    },
    help: {
      bill: 'Le montant figure en bas de la facture. De combien est-il ?',
      franchise:
        'Votre franchise figure sur votre police et dans myCSS. Dites-la-moi dès que vous l’avez.',
      spent: 'Une estimation suffit. Combien environ ?',
    },
    usedSoft: 'Avez-vous déjà payé d’autres factures médicales cette année ? Dites-moi combien.',
    howMuch: 'Combien environ ?',
    assume: 'Hypothèse : rien n’a encore été payé sur la franchise cette année.',
    sayAssume:
      'Alors je calcule comme si vous n’aviez encore rien payé sur la franchise cette année.',
    inMyCss: 'Franchise dans myCSS',
    saySplit: (s) =>
      s.rest === 0
        ? `Toute la facture de ${money(s.bill)} tombe dans votre franchise, vous la payez vous-même.`
        : `Sur votre facture de ${money(s.bill)}, vous payez ${money(s.you)} et l’assurance ${money(s.insurer)}. ` +
          (s.capped
            ? s.deductible > 0
              ? `D’abord votre franchise, puis la quote-part, limitée à ${money(CAP)} par an.`
              : `Votre franchise est déjà atteinte, vous ne payez plus que la quote-part, limitée à ${money(CAP)} par an.`
            : s.deductible > 0
              ? 'D’abord votre franchise, puis 10 % du reste.'
              : s.franchise === 0
                ? 'Vous n’avez pas de franchise, vous payez 10 %.'
                : 'Votre franchise est déjà atteinte, vous ne payez plus que 10 %.'),
    sayYear: (y) =>
      `Cette année, vous avez payé ${money(y.paid)}. Au maximum, ${money(y.left)} peuvent encore s’ajouter.`,
    premiumHigher: 'Prime plus élevée',
    premiumLower: 'Prime plus basse',
    perYear: 'par an',
    manyVisits: 'soins fréquents',
    fewVisits: 'soins rares',
    sorry: 'Cela n’a pas fonctionné. Veuillez réessayer.',
    source: 'Source',
  },
  it: {
    you: 'Lei',
    insurer: 'CSS',
    bill: 'Fattura',
    franchise: 'Franchigia',
    franchiseRest: 'Resto franchigia',
    copayment: 'Aliquota',
    spent: 'Spese annuali',
    paidYear: 'Pagato',
    most: 'Al massimo ancora',
    of: 'di',
    askFor: {
      bill: 'A quanto ammonta la fattura?',
      franchise: 'Quanto è la sua franchigia?',
      spent: 'Quante spese mediche ha avuto quest’anno?',
    },
    help: {
      bill: 'L’importo è in fondo alla fattura. Quanto è?',
      franchise: 'La franchigia è indicata sulla polizza e in myCSS. Me la dica appena ce l’ha.',
      spent: 'Basta una stima. Quanto circa?',
    },
    usedSoft: 'Quest’anno ha già pagato altre fatture mediche? Mi dica quanto.',
    howMuch: 'Quanto circa?',
    assume: 'Ipotesi: quest’anno non ha ancora pagato nulla della franchigia.',
    sayAssume: 'Allora calcolo come se quest’anno non avesse ancora pagato nulla della franchigia.',
    inMyCss: 'Franchigia in myCSS',
    saySplit: (s) =>
      s.rest === 0
        ? `Tutta la fattura di ${money(s.bill)} rientra nella sua franchigia, la paga lei.`
        : `Della sua fattura di ${money(s.bill)} lei paga ${money(s.you)}, l’assicurazione ${money(s.insurer)}. ` +
          (s.capped
            ? s.deductible > 0
              ? `Prima la franchigia, poi l’aliquota, limitata a ${money(CAP)} all’anno.`
              : `La franchigia è già esaurita, paga solo l’aliquota, limitata a ${money(CAP)} all’anno.`
            : s.deductible > 0
              ? 'Prima la franchigia, poi il 10 % del resto.'
              : s.franchise === 0
                ? 'Non ha una franchigia, paga il 10 %.'
                : 'La franchigia è già esaurita, paga solo il 10 %.'),
    sayYear: (y) =>
      `Quest’anno ha pagato ${money(y.paid)}. Al massimo possono aggiungersi ${money(y.left)}.`,
    premiumHigher: 'Premio più alto',
    premiumLower: 'Premio più basso',
    perYear: 'all’anno',
    manyVisits: 'cure frequenti',
    fewVisits: 'cure rare',
    sorry: 'Non ha funzionato. Riprovi, per favore.',
    source: 'Fonte',
  },
  en: {
    you: 'You',
    insurer: 'CSS',
    bill: 'Bill',
    franchise: 'Deductible',
    franchiseRest: 'Rest of deductible',
    copayment: 'Co-payment',
    spent: 'Costs this year',
    paidYear: 'Paid',
    most: 'At most still',
    of: 'of',
    askFor: {
      bill: 'How much is the bill?',
      franchise: 'What is your deductible?',
      spent: 'How much have your medical costs been this year?',
    },
    help: {
      bill: 'The amount is at the bottom of the bill. How much is it?',
      franchise: 'Your deductible is on your policy and in myCSS. Tell me once you have it.',
      spent: 'An estimate is fine. Roughly how much?',
    },
    usedSoft: 'Have you already paid other medical bills this year? Then tell me how much.',
    howMuch: 'Roughly how much?',
    assume: 'Assumes you have not paid anything towards your deductible this year.',
    sayAssume:
      'Then I calculate as if you had not paid anything towards your deductible yet this year.',
    inMyCss: 'Deductible in myCSS',
    saySplit: (s) =>
      s.rest === 0
        ? `The whole bill of ${money(s.bill)} falls within your deductible, so you pay it yourself.`
        : `Of your ${money(s.bill)} bill you pay ${money(s.you)} and the insurer ${money(s.insurer)}. ` +
          (s.capped
            ? s.deductible > 0
              ? `Your deductible comes first, then the co-payment, which is limited to ${money(CAP)} a year.`
              : `Your deductible is already used up, so you only pay the co-payment, which is limited to ${money(CAP)} a year.`
            : s.deductible > 0
              ? 'Your deductible comes first, then you pay 10 % of the rest.'
              : s.franchise === 0
                ? 'You have no deductible, so you pay 10 %.'
                : 'Your deductible is already used up, so you only pay 10 %.'),
    sayYear: (y) =>
      `This year you have paid ${money(y.paid)}. At most another ${money(y.left)} can come.`,
    premiumHigher: 'Higher premium',
    premiumLower: 'Lower premium',
    perYear: 'a year',
    manyVisits: 'frequent doctor visits',
    fewVisits: 'rare doctor visits',
    sorry: 'That did not work just now. Please try again.',
    source: 'Source',
  },
};

/** Where the answers come from. Only these may be cited, by id. */
export const SOURCES: Record<string, string> = {
  S1: 'BAG',
  S2: 'KVG Art. 64',
  S3: 'priminfo.admin.ch',
  S4: 'CSS Kundendienst',
};

const WORDS: Record<Lang, RegExp> = {
  fr: /\b(je|j'|est|que|facture|quote-part|combien|dois|payer|mon|ma|les|des|une|qu'|ça)\b/g,
  it: /\b(ho|una|di|franchigia|fattura|quanto|pago|il|mi|che|aliquota|conviene)\b/g,
  en: /\b(the|my|how|what|is|bill|deductible|do|i|pay|much|there|have)\b/g,
  de: /\b(ich|die|der|das|und|ist|wie|meine|mini|isch|rechnung|rechnig|franke|franken|zahle|zahlen|muss|gibt)\b/g,
};

/** The language a question is asked in, by its most common words. The `fallback` if nothing tells. */
export function guessLang(text: string, fallback: Lang = 'de'): Lang {
  const lower = ` ${text.slice(0, 2000).toLowerCase()} `;
  let best: Lang = fallback;
  let most = 0;
  for (const lang of ['fr', 'it', 'en', 'de'] as const) {
    const count = (lower.match(WORDS[lang]) ?? []).length;
    if (count > most) {
      most = count;
      best = lang;
    }
  }
  return best;
}
