import { type FaqEntry, type ExampleLocale, type StoryStep, localized, placeholder } from './types';

function billExample(l: ExampleLocale): StoryStep[] {
  const parts = [{ value: 300 }, { value: 70 }, { value: 630 }];
  const you = localized('Sie', 'Vous', 'Lei', 'You')[l];
  const insurer = localized('Versicherung', 'Assureur', 'Assicuratore', 'Insurer')[l];
  return [
    {
      seconds: 4,
      cue: {
        kind: 'amount',
        icon: 'bill',
        text: 'CHF 1’000',
        caption: localized(
          'Beispiel: die erste gedeckte Arztrechnung des Jahres.',
          'Exemple : la première facture médicale couverte de l’année.',
          'Esempio: la prima fattura medica coperta dell’anno.',
          'Example: the first covered doctor’s bill of the year.',
        )[l],
      },
    },
    {
      seconds: 4,
      cue: {
        kind: 'split',
        parts,
        highlight: 0,
        caption: localized(
          'Sie zahlen zuerst die ganze Franchise von CHF 300.',
          'Vous payez d’abord toute la franchise de CHF 300.',
          'Prima paga l’intera franchigia di CHF 300.',
          'First, you pay the full CHF 300 deductible.',
        )[l],
      },
    },
    {
      seconds: 4,
      cue: {
        kind: 'split',
        parts,
        highlight: 1,
        caption: localized(
          'Von den übrigen CHF 700 zahlen Sie 10 %, also CHF 70.',
          'Sur les CHF 700 restants, vous payez 10 %, soit CHF 70.',
          'Dei CHF 700 rimanenti paga il 10 %, ossia CHF 70.',
          'You pay 10% of the remaining CHF 700, which is CHF 70.',
        )[l],
      },
    },
    {
      seconds: 5,
      cue: {
        kind: 'row',
        items: [
          { icon: 'wallet', amount: 'CHF 370', label: you },
          { icon: 'insurance', amount: 'CHF 630', label: insurer },
        ],
        caption: localized(
          'Ihr Anteil beträgt CHF 370. Die Versicherung übernimmt CHF 630.',
          'Votre part est de CHF 370. L’assureur prend en charge CHF 630.',
          'La sua quota è di CHF 370. L’assicuratore paga CHF 630.',
          'Your share is CHF 370. The insurer pays CHF 630.',
        )[l],
      },
    },
  ];
}

export const costshare: FaqEntry[] = [
  {
    id: 'costshare-01',
    question: localized(
      'Was ist der Selbstbehalt?',
      'Qu’est-ce que la quote-part ?',
      'Che cos’è l’aliquota percentuale?',
      'What is the co-payment (Selbstbehalt)?',
    ),
    // TODO(faq) Write this explanation.
    steps: placeholder,
  },
  {
    id: 'costshare-02',
    question: localized(
      'Gibt es eine Obergrenze für meine jährliche Kostenbeteiligung?',
      'Y a-t-il un plafond à ma participation annuelle aux coûts ?',
      'C’è un limite alla mia partecipazione annuale ai costi?',
      'Is there a limit to what I pay in a year?',
    ),
    // TODO(faq) Write this explanation.
    steps: placeholder,
  },
  {
    id: 'costshare-03',
    question: localized(
      'Wie viel zahle ich bei CHF 300 Franchise von einer Arztrechnung über CHF 1’000?',
      'Avec une franchise de CHF 300, combien vais-je payer sur une facture médicale de CHF 1’000 ?',
      'Con una franchigia di CHF 300, quanto pago di una fattura medica di CHF 1’000?',
      'How much do I pay of a CHF 1’000 doctor’s bill with a CHF 300 deductible?',
    ),
    steps: billExample,
  },
  {
    id: 'costshare-04',
    question: localized(
      'Was ist der Spitalbeitrag von CHF 15 pro Tag und wer ist davon befreit?',
      'Que couvre la contribution hospitalière de CHF 15 par jour et qui en est dispensé ?',
      'Cos’è il contributo ospedaliero di CHF 15 al giorno e chi ne è esente?',
      'What is the hospital contribution of CHF 15 a day, and who does not pay it?',
    ),
    // TODO(faq) Write this explanation.
    steps: placeholder,
  },
  {
    id: 'costshare-05',
    question: localized(
      'Warum zahle ich für manche Originalmedikamente mehr?',
      'Pourquoi certains médicaments originaux me coûtent-ils plus cher ?',
      'Perché pago di più per alcuni farmaci originali?',
      'Why do I pay more for some original medicines?',
    ),
    // TODO(faq) Write this explanation.
    steps: placeholder,
  },
  {
    id: 'costshare-06',
    question: localized(
      'Wie viel zahle ich mit CHF 2’500 Franchise höchstens pro Jahr?',
      'Avec une franchise de CHF 2’500, combien puis-je payer au maximum par an ?',
      'Con una franchigia di CHF 2’500, quanto posso pagare al massimo in un anno?',
      'What is the most I can pay in a year with a CHF 2’500 deductible?',
    ),
    // TODO(faq) Write this explanation.
    steps: placeholder,
  },
  {
    id: 'costshare-07',
    question: localized(
      'Zahlen Kinder einen Selbstbehalt?',
      'Les enfants paient-ils une quote-part ?',
      'I bambini pagano l’aliquota percentuale?',
      'Do children pay a co-payment?',
    ),
    // TODO(faq) Write this explanation.
    steps: placeholder,
  },
  {
    id: 'costshare-08',
    question: localized(
      'Eine Rechnung kommt nach Jahresende. Für welches Jahr zählt sie?',
      'Une facture arrive après la fin de l’année. À quelle année est-elle rattachée ?',
      'Una fattura arriva dopo la fine dell’anno. A quale anno viene attribuita?',
      'A bill arrives after the year has ended: which year does it count for?',
    ),
    // TODO(faq) Write this explanation.
    steps: placeholder,
  },
  {
    id: 'costshare-09',
    question: localized(
      'Wird der Selbstbehalt pro Rechnung oder pro Jahr berechnet?',
      'La quote-part se calcule-t-elle par facture ou par année ?',
      'L’aliquota percentuale si calcola per fattura o per anno?',
      'Is the co-payment charged per bill or per year?',
    ),
    // TODO(faq) Write this explanation.
    steps: placeholder,
  },
  {
    id: 'costshare-10',
    question: localized(
      'Warum schickt mir meine Versicherung eine Rechnung für meine Apothekenkosten?',
      'Pourquoi mon assureur me facture-t-il des frais de pharmacie ?',
      'Perché l’assicuratore mi manda una fattura per le spese in farmacia?',
      'Why did my insurer send me a bill for my pharmacy costs?',
    ),
    // TODO(faq) Write this explanation.
    steps: placeholder,
  },
];
