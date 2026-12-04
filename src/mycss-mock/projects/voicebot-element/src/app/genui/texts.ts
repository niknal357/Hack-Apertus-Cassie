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

/** A sentence, and the name of the figure step that is shown while it is said. */
export type Part = [step: string | null, text: string];

/** The sentences of an explanation as one text. */
export const said = (parts: readonly Part[]): string => parts.map((part) => part[1]).join(' ');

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
  /** A bill, sentence by sentence: each one with the figure step it speaks of, if any. */
  explainSplit: (split: BillSplit) => Part[];
  /** The year so far, in the same way. */
  explainYear: (year: YearSoFar) => Part[];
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

/** The sentences of an explanation in one language. Amounts come in written out ("CHF 300"). */
interface Explaining {
  bill: (amount: string) => string;
  allInFranchise: string;
  noFranchise: string;
  franchiseUsedUp: string;
  franchiseOpen: (amount: string) => string;
  franchiseFirst: (amount: string) => string;
  copay: (amount: string) => string;
  copayCapped: (amount: string) => string;
  /** The same two where no part of the bill falls into the deductible: there is no "rest". */
  copayOnAll: (amount: string) => string;
  copayOnAllCapped: (amount: string) => string;
  limit: (cap: string) => string;
  limitReached: (cap: string) => string;
  insurer: (amount: string) => string;
  payAll: string;
  payNothing: string;
  pay: (amount: string) => string;
  yearFranchiseFull: (franchise: string) => string;
  yearFranchise: (franchise: string, paid: string) => string;
  yearCopay: (paid: string, cap: string) => string;
  yearLeft: (amount: string) => string;
  yearNothingLeft: string;
}

/**
 * How a result is explained, the same way in every language: which sentences are said
 * for a case and which figure step each one speaks of. A step is named only where the
 * figure has it (see billSteps and yearScene in scenes.ts).
 */
function explain(w: Explaining): Pick<Texts, 'explainSplit' | 'explainYear'> {
  return {
    explainSplit: (s) => {
      const parts: Part[] = [['bill', w.bill(money(s.bill))]];
      if (s.rest === 0) {
        // The whole bill falls into the deductible.
        parts.push(['first', w.allInFranchise], ['total', w.payAll]);
        return parts;
      }
      if (s.franchise === 0) parts.push([null, w.noFranchise]);
      else if (s.deductible === 0) parts.push([null, w.franchiseUsedUp]);
      else if (s.used > 0) parts.push(['first', w.franchiseOpen(money(s.deductible))]);
      else parts.push(['first', w.franchiseFirst(money(s.deductible))]);
      if (s.copayment > 0) {
        const amount = money(s.copayment);
        const whole = s.deductible === 0;
        if (s.capped) {
          parts.push(
            ['second', whole ? w.copayOnAllCapped(amount) : w.copayCapped(amount)],
            ['limit', w.limit(money(CAP))],
          );
        } else {
          parts.push(['second', whole ? w.copayOnAll(amount) : w.copay(amount)]);
        }
      } else if (s.capped) {
        // Nothing of the co-payment is left to pay this year.
        parts.push([null, w.limitReached(money(CAP))]);
      }
      if (s.insurer > 0) parts.push(['third', w.insurer(money(s.insurer))]);
      parts.push(['total', s.you > 0 ? w.pay(money(s.you)) : w.payNothing]);
      return parts;
    },
    explainYear: (y) => {
      const parts: Part[] = [];
      if (y.franchise > 0) {
        parts.push([
          'franchise',
          y.deductible >= y.franchise
            ? w.yearFranchiseFull(money(y.franchise))
            : w.yearFranchise(money(y.franchise), money(y.deductible)),
        ]);
      }
      parts.push(['copay', w.yearCopay(money(y.copayment), money(CAP))]);
      parts.push(['total', y.left > 0 ? w.yearLeft(money(y.left)) : w.yearNothingLeft]);
      return parts;
    },
  };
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
    ...explain({
      bill: (a) => `Ihre Rechnung beträgt ${a}.`,
      allInFranchise: 'Sie fällt ganz in Ihre Franchise.',
      noFranchise: 'Sie haben keine Franchise.',
      franchiseUsedUp: 'Ihre Franchise ist schon aufgebraucht.',
      franchiseOpen: (a) => `Von Ihrer Franchise sind noch ${a} offen, die zahlen Sie zuerst.`,
      franchiseFirst: (a) => `Zuerst zahlen Sie Ihre Franchise, ${a}.`,
      copay: (a) => `Vom Rest zahlen Sie 10 % Selbstbehalt, das sind ${a}.`,
      copayCapped: (a) => `Vom Rest zahlen Sie den Selbstbehalt, ${a}.`,
      copayOnAll: (a) => `Auf die ganze Rechnung zahlen Sie 10 % Selbstbehalt, das sind ${a}.`,
      copayOnAllCapped: (a) => `Auf die Rechnung zahlen Sie den Selbstbehalt, ${a}.`,
      limit: (cap) => `Er ist auf ${cap} pro Jahr begrenzt.`,
      limitReached: (cap) => `Den Selbstbehalt von ${cap} haben Sie dieses Jahr schon erreicht.`,
      insurer: (a) => `${a} übernimmt die CSS.`,
      payAll: 'Sie zahlen sie also selbst.',
      payNothing: 'Sie zahlen also nichts.',
      pay: (a) => `Sie zahlen also ${a}.`,
      yearFranchiseFull: (f) => `Ihre Franchise von ${f} ist aufgebraucht.`,
      yearFranchise: (f, paid) => `Von Ihrer Franchise von ${f} haben Sie ${paid} bezahlt.`,
      yearCopay: (paid, cap) => `Vom Selbstbehalt haben Sie ${paid} von ${cap} bezahlt.`,
      yearLeft: (a) => `An Franchise und Selbstbehalt kommen dieses Jahr höchstens noch ${a} dazu.`,
      yearNothingLeft:
        'Franchise und Selbstbehalt sind für dieses Jahr erreicht, es kommt nichts mehr dazu.',
    }),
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
    ...explain({
      bill: (a) => `Votre facture est de ${a}.`,
      allInFranchise: 'Elle tombe entièrement dans votre franchise.',
      noFranchise: 'Vous n’avez pas de franchise.',
      franchiseUsedUp: 'Votre franchise est déjà atteinte.',
      franchiseOpen: (a) => `Il reste ${a} de votre franchise, que vous payez d’abord.`,
      franchiseFirst: (a) => `Vous payez d’abord votre franchise, ${a}.`,
      copay: (a) => `Sur le reste, vous payez 10 % de quote-part, soit ${a}.`,
      copayCapped: (a) => `Sur le reste, vous payez la quote-part, ${a}.`,
      copayOnAll: (a) => `Sur toute la facture, vous payez 10 % de quote-part, soit ${a}.`,
      copayOnAllCapped: (a) => `Sur la facture, vous payez la quote-part, ${a}.`,
      limit: (cap) => `Elle est limitée à ${cap} par an.`,
      limitReached: (cap) => `Vous avez déjà atteint la quote-part de ${cap} cette année.`,
      insurer: (a) => `La CSS prend en charge ${a}.`,
      payAll: 'Vous la payez donc vous-même.',
      payNothing: 'Vous ne payez donc rien.',
      pay: (a) => `Vous payez donc ${a}.`,
      yearFranchiseFull: (f) => `Votre franchise de ${f} est atteinte.`,
      yearFranchise: (f, paid) => `Sur votre franchise de ${f}, vous avez payé ${paid}.`,
      yearCopay: (paid, cap) => `Vous avez payé ${paid} de quote-part, sur ${cap} au maximum.`,
      yearLeft: (a) =>
        `Cette année, ${a} de franchise et de quote-part au maximum peuvent encore s’ajouter.`,
      yearNothingLeft:
        'La franchise et la quote-part sont atteintes pour cette année, vous n’avez plus rien à payer pour elles.',
    }),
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
    ...explain({
      bill: (a) => `La sua fattura è di ${a}.`,
      allInFranchise: 'Rientra interamente nella sua franchigia.',
      noFranchise: 'Non ha una franchigia.',
      franchiseUsedUp: 'La sua franchigia è già esaurita.',
      franchiseOpen: (a) => `Le restano ${a} di franchigia, che paga prima di tutto.`,
      franchiseFirst: (a) => `Prima paga la sua franchigia, ${a}.`,
      copay: (a) => `Sul resto paga il 10 % di aliquota, cioè ${a}.`,
      copayCapped: (a) => `Sul resto paga l’aliquota, ${a}.`,
      copayOnAll: (a) => `Sull’intera fattura paga il 10 % di aliquota, cioè ${a}.`,
      copayOnAllCapped: (a) => `Sulla fattura paga l’aliquota, ${a}.`,
      limit: (cap) => `È limitata a ${cap} all’anno.`,
      limitReached: (cap) => `Quest’anno ha già raggiunto l’aliquota di ${cap}.`,
      insurer: (a) => `La CSS copre ${a}.`,
      payAll: 'La paga quindi lei.',
      payNothing: 'Lei quindi non paga nulla.',
      pay: (a) => `Lei paga quindi ${a}.`,
      yearFranchiseFull: (f) => `La sua franchigia di ${f} è esaurita.`,
      yearFranchise: (f, paid) => `Della sua franchigia di ${f} ha pagato ${paid}.`,
      yearCopay: (paid, cap) => `Per l’aliquota ha pagato ${paid} su ${cap}.`,
      yearLeft: (a) => `Quest’anno possono aggiungersi al massimo ${a} di franchigia e aliquota.`,
      yearNothingLeft:
        'Ha raggiunto franchigia e aliquota per quest’anno, non dovrà più pagare nulla per entrambe.',
    }),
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
    ...explain({
      bill: (a) => `Your bill is ${a}.`,
      allInFranchise: 'It falls entirely within your deductible.',
      noFranchise: 'You have no deductible.',
      franchiseUsedUp: 'Your deductible is already used up.',
      franchiseOpen: (a) => `You still have ${a} left on your deductible, which you pay first.`,
      franchiseFirst: (a) => `First you pay your deductible, ${a}.`,
      copay: (a) => `On the rest you pay a 10 % co-payment, which is ${a}.`,
      copayCapped: (a) => `On the rest you pay the co-payment, ${a}.`,
      copayOnAll: (a) => `On the whole bill you pay a 10 % co-payment, which is ${a}.`,
      copayOnAllCapped: (a) => `On the bill you pay the co-payment, ${a}.`,
      limit: (cap) => `It is limited to ${cap} a year.`,
      limitReached: (cap) => `You have already reached the co-payment limit of ${cap} this year.`,
      insurer: (a) => `CSS covers ${a}.`,
      payAll: 'So you pay it yourself.',
      payNothing: 'So you pay nothing.',
      pay: (a) => `So you pay ${a}.`,
      yearFranchiseFull: (f) => `Your deductible of ${f} is used up.`,
      yearFranchise: (f, paid) => `Of your deductible of ${f} you have paid ${paid}.`,
      yearCopay: (paid, cap) => `You have paid ${paid} of the ${cap} co-payment limit.`,
      yearLeft: (a) => `You will pay at most another ${a} in deductible and co-payment this year.`,
      yearNothingLeft:
        'You have reached your deductible and your co-payment limit, so you will not pay more of either this year.',
    }),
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

/** The page each of these sources can be read on, by its name. */
export const SOURCE_LINKS: Record<string, string> = {
  BAG: 'https://www.bag.admin.ch/de/krankenversicherung-kostenbeteiligung-fuer-in-der-schweiz-wohnhafte-versicherte',
  'KVG Art. 64': 'https://www.fedlex.admin.ch/eli/cc/1995/1328_1328_1328/de#art_64',
  'priminfo.admin.ch': 'https://www.priminfo.admin.ch',
  'CSS Kundendienst': 'https://www.css.ch/de/privatkunden/schnell-erledigt/kontakt.html',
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
