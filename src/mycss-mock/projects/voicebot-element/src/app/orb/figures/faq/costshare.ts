import { type FaqEntry, type ExampleLocale, type StoryStep, localized } from './types';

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

function usualShare(l: ExampleLocale): StoryStep[] {
  return [
    {
      seconds: 5,
      cue: {
        kind: 'icon',
        name: 'wallet',
        caption: localized(
          'Zuerst zahlen Sie gedeckte Behandlungskosten bis zur Höhe Ihrer Jahresfranchise.',
          'Vous payez d’abord les soins couverts jusqu’à concurrence de votre franchise annuelle.',
          'All’inizio paga le cure coperte fino a raggiungere la franchigia annuale.',
          'First, you pay for covered care until you reach your annual deductible.',
        )[l],
      },
    },
    {
      seconds: 5,
      cue: {
        kind: 'donut',
        parts: [{ value: 10 }, { value: 90 }],
        centre: '10%',
        highlight: 0,
        caption: localized(
          'Danach zahlen Sie meist noch 10 % der weiteren Kosten. Das ist der Selbstbehalt.',
          'Ensuite, vous payez en général 10 % des frais suivants. C’est la quote-part.',
          'Poi di solito paga il 10 % dei costi successivi. È l’aliquota percentuale.',
          'After that, you usually pay 10% of further covered costs. This is your co-payment.',
        )[l],
      },
    },
    {
      seconds: 5,
      cue: {
        kind: 'row',
        items: [
          { icon: 'wallet', amount: 'CHF 10', label: localized('Sie', 'Vous', 'Lei', 'You')[l] },
          {
            icon: 'insurance',
            amount: 'CHF 90',
            label: localized('Kasse', 'Caisse', 'Cassa', 'Insurer')[l],
          },
        ],
        caption: localized(
          'Beispiel vor der Jahresgrenze: Von CHF 100 zahlen Sie CHF 10 und die Kasse CHF 90.',
          'Exemple avant le plafond annuel : sur CHF 100, vous payez CHF 10 et la caisse CHF 90.',
          'Esempio prima del limite annuo: su CHF 100 paga CHF 10 e la cassa paga CHF 90.',
          'Example before the annual limit: of CHF 100, you pay CHF 10 and the insurer pays CHF 90.',
        )[l],
      },
    },
  ];
}

function annualLimit(l: ExampleLocale): StoryStep[] {
  return [
    {
      seconds: 6,
      cue: {
        kind: 'bars',
        bars: [
          {
            value: 700,
            valueLabel: 'CHF 700',
            label: localized('Erwachsene', 'Adultes', 'Adulti', 'Adults')[l],
          },
          {
            value: 350,
            valueLabel: 'CHF 350',
            label: localized('Kinder', 'Enfants', 'Bambini', 'Children')[l],
          },
        ],
        caption: localized(
          'Der übliche Selbstbehalt ist pro Jahr auf CHF 700 begrenzt, bei Kindern auf CHF 350.',
          'La quote-part ordinaire est plafonnée à CHF 700 par an pour un adulte, CHF 350 par enfant.',
          'Il limite annuo dell’aliquota ordinaria è di CHF 700 per adulto e CHF 350 per bambino.',
          'Annual limits for standard co-payments are CHF 700 per adult and CHF 350 per child.',
        )[l],
      },
    },
    {
      seconds: 5,
      cue: {
        kind: 'amount',
        icon: 'calculator',
        text: 'CHF 1’000',
        caption: localized(
          'Beispiel für Erwachsene: CHF 300 Franchise plus maximal CHF 700 üblicher Selbstbehalt.',
          'Exemple adulte : CHF 300 de franchise plus CHF 700 au plus de quote-part ordinaire.',
          'Esempio per un adulto: CHF 300 di franchigia più al massimo CHF 700 di aliquota ordinaria.',
          'Adult example: CHF 300 deductible plus up to CHF 700 in standard co-payments.',
        )[l],
      },
    },
    {
      seconds: 5,
      cue: {
        kind: 'row',
        items: [{ icon: 'bill' }, { icon: 'hospital' }],
        caption: localized(
          'Prämien und allfällige Spitalbeiträge zahlen Sie separat.',
          'Les primes et les éventuelles contributions aux frais de séjour hospitalier s’ajoutent.',
          'I premi e gli eventuali contributi per il ricovero ospedaliero si pagano a parte.',
          'Premiums and any daily hospital contributions are separate.',
        )[l],
      },
    },
    {
      seconds: 5,
      cue: {
        kind: 'icon',
        name: 'pharmacy',
        mark: 'partly',
        caption: localized(
          'Der erhöhte Selbstbehalt auf manche Medikamente zählt nur teilweise zur Jahresgrenze.',
          'La quote-part majorée de certains médicaments ne compte qu’en partie pour le plafond.',
          'L’aliquota maggiorata di alcuni farmaci conta solo in parte per il limite annuo.',
          'Only part of the higher co-payment on certain medicines counts towards the annual cap.',
        )[l],
      },
    },
  ];
}

function hospitalContribution(l: ExampleLocale): StoryStep[] {
  return [
    {
      seconds: 5,
      cue: {
        kind: 'amount',
        icon: 'hospital',
        text: 'CHF 15',
        caption: localized(
          'Bei einem stationären Aufenthalt zahlen Sie zusätzlich CHF 15 pro anrechenbaren Spitaltag.',
          'En cas d’hospitalisation, vous payez en plus CHF 15 par journée de séjour facturable.',
          'In caso di ricovero paga inoltre CHF 15 per ogni giorno di degenza conteggiato.',
          'As an inpatient, you pay an extra CHF 15 for each chargeable day of your stay.',
        )[l],
      },
    },
    {
      seconds: 5,
      cue: {
        kind: 'timeline',
        points: [
          localized('Mo', 'Lun', 'Lun', 'Mon')[l],
          localized('Di', 'Mar', 'Mar', 'Tue')[l],
          localized('Mi', 'Mer', 'Mer', 'Wed')[l],
        ],
        span: [0, 1],
        caption: localized(
          'Beispiel: Eintritt am Montag, Austritt am Mittwoch. Zwei Tage kosten zusammen CHF 30.',
          'Exemple : entrée lundi, sortie mercredi. Les deux jours facturés coûtent CHF 30 au total.',
          'Esempio: ricovero lunedì, dimissione mercoledì. I due giorni conteggiati costano CHF 30.',
          'Example: admitted Monday, discharged Wednesday. Two chargeable days come to CHF 30.',
        )[l],
      },
    },
    {
      seconds: 4,
      cue: {
        kind: 'icon',
        name: 'calendar',
        amount: 'CHF 0',
        caption: localized(
          'Am Austrittstag und an Urlaubstagen fällt der Beitrag weg.',
          'Le jour de sortie et les jours de congé sont exempts de cette contribution.',
          'Il giorno della dimissione e i giorni di congedo sono esenti dal contributo.',
          'The day of discharge and days on leave are exempt from this charge.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'checklist',
        items: [
          { mark: 'yes', label: localized('Kinder', 'Enfants', 'Bambini', 'Children')[l] },
          {
            mark: 'yes',
            label: localized(
              'In Ausbildung bis 25',
              'En formation jusqu’à 25 ans',
              'In formazione fino a 25 anni',
              'In education up to age 25',
            )[l],
          },
          {
            mark: 'yes',
            label: localized('Mutterschaft', 'Maternité', 'Maternità', 'Maternity')[l],
          },
        ],
        caption: localized(
          'Befreit sind Kinder, junge Erwachsene bis 25 in Ausbildung und Frauen bei Mutterschaft.',
          'Exemptions : enfants, jeunes en formation jusqu’à 25 ans et prestations de maternité.',
          'Esenzioni: bambini, giovani in formazione fino a 25 anni e prestazioni di maternità.',
          'Exempt: children, young adults in education or training up to age 25, and maternity care.',
        )[l],
      },
    },
  ];
}

function medicineShare(l: ExampleLocale): StoryStep[] {
  return [
    {
      seconds: 5,
      cue: {
        kind: 'donut',
        parts: [{ value: 10 }, { value: 90 }],
        centre: '10%',
        highlight: 0,
        caption: localized(
          'Nach der Franchise zahlen Sie für gedeckte Medikamente meist 10 %.',
          'Une fois la franchise atteinte, vous payez en général 10 % des médicaments couverts.',
          'Raggiunta la franchigia, di solito paga il 10 % del costo dei farmaci coperti.',
          'Once you meet your deductible, you usually pay 10% for covered medicines.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'donut',
        parts: [{ value: 40 }, { value: 60 }],
        centre: '40%',
        highlight: 0,
        caption: localized(
          'Über der Preisgrenze für Mittel mit gleichem Wirkstoff kann Ihr Anteil auf 40 % steigen.',
          'À substance active identique, la quote-part peut passer à 40 % au-delà d’un prix seuil.',
          'A parità di principio attivo, oltre la soglia di prezzo l’aliquota può salire al 40 %.',
          'For the same active ingredient, medicines above a price threshold can carry a 40% share.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'row',
        items: [
          {
            icon: 'wallet',
            amount: 'CHF 40',
            label: localized('Bezahlt', 'Payé', 'Pagato', 'Paid')[l],
          },
          {
            icon: 'calendar',
            amount: 'CHF 25',
            label: localized('Angerechnet', 'Compté', 'Conteggiato', 'Counted')[l],
          },
        ],
        caption: localized(
          'Beispiel bei CHF 100: Sie zahlen CHF 40. Davon zählen CHF 25 zur Jahresgrenze.',
          'Exemple à CHF 100 : vous payez CHF 40, dont CHF 25 comptent pour le plafond annuel.',
          'Esempio su CHF 100: paga CHF 40, di cui CHF 25 contano per il limite annuo.',
          'CHF 100 example: you pay CHF 40. Of that, CHF 25 counts towards your annual cap.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'icon',
        name: 'doctor',
        mark: 'yes',
        caption: localized(
          'Ist das Original aus medizinischen Gründen ausdrücklich verordnet, gilt der übliche Satz.',
          'Le taux usuel s’applique si le médecin prescrit l’original pour des raisons médicales.',
          'Se il medico prescrive l’originale per motivi medici documentati, vale l’aliquota usuale.',
          'The usual rate applies if your doctor expressly prescribes the brand on medical grounds.',
        )[l],
      },
    },
    {
      seconds: 4,
      cue: {
        kind: 'icon',
        name: 'pharmacy',
        mark: 'question',
        caption: localized(
          'Fragen Sie in der Apotheke nach einem günstigeren Generikum oder Biosimilar.',
          'Demandez en pharmacie s’il existe un générique ou un biosimilaire moins cher.',
          'Chieda in farmacia se esiste un generico o un biosimilare meno caro.',
          'Ask the pharmacist whether a cheaper generic or biosimilar is available.',
        )[l],
      },
    },
  ];
}

function highestDeductible(l: ExampleLocale): StoryStep[] {
  const parts = [
    { value: 2500, label: 'CHF 2’500' },
    { value: 700, label: 'CHF 700' },
  ];
  return [
    {
      seconds: 5,
      cue: {
        kind: 'split',
        parts,
        highlight: 0,
        caption: localized(
          'Mit der höchsten Erwachsenenfranchise zahlen Sie zuerst bis zu CHF 2’500 pro Jahr.',
          'Avec la franchise adulte la plus élevée, vous payez d’abord jusqu’à CHF 2’500 par an.',
          'Con la franchigia adulti più alta paga prima fino a CHF 2’500 l’anno.',
          'With the highest adult deductible, you first pay up to CHF 2’500 each calendar year.',
        )[l],
      },
    },
    {
      seconds: 5,
      cue: {
        kind: 'split',
        parts,
        highlight: 1,
        caption: localized(
          'Danach zahlen Sie meist 10 % der weiteren Kosten, höchstens CHF 700 pro Jahr.',
          'Vous payez ensuite en général 10 % des frais suivants, jusqu’à CHF 700 par an.',
          'Di norma paga poi il 10 % dei costi successivi, fino a CHF 700 l’anno.',
          'Then you usually pay 10% of further covered costs, up to CHF 700 per year.',
        )[l],
      },
    },
    {
      seconds: 4,
      cue: {
        kind: 'amount',
        icon: 'calculator',
        text: 'CHF 3’200',
        caption: localized(
          'Franchise und üblicher Selbstbehalt ergeben zusammen höchstens CHF 3’200 im Kalenderjahr.',
          'Franchise et quote-part ordinaire totalisent au plus CHF 3’200 par année civile.',
          'Franchigia e aliquota ordinaria ammontano al massimo a CHF 3’200 per anno civile.',
          'Your deductible and standard co-payments together come to at most CHF 3’200 per year.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'row',
        items: [{ icon: 'bill' }, { icon: 'hospital' }, { icon: 'pharmacy' }],
        caption: localized(
          'Dazu kommen Prämien, allfällige Spitalbeiträge und Mehrkosten für bestimmte Medikamente.',
          'Ajoutez les primes, les contributions hospitalières et le surcoût de certains médicaments.',
          'Si aggiungono premi, eventuali contributi ospedalieri e supplementi per alcuni farmaci.',
          'Add premiums, any daily hospital charges and any extra co-payment for certain medicines.',
        )[l],
      },
    },
  ];
}

function childShare(l: ExampleLocale): StoryStep[] {
  return [
    {
      seconds: 5,
      cue: {
        kind: 'amount',
        icon: 'family',
        text: 'CHF 0',
        caption: localized(
          'Kinder haben normalerweise keine Franchise. Eine Wahlfranchise ist möglich.',
          'La franchise ordinaire des enfants est nulle. Une franchise à option est possible.',
          'La franchigia ordinaria dei bambini è zero. Si può scegliere una franchigia opzionale.',
          'Children have a zero deductible as standard. Families can choose an optional deductible.',
        )[l],
      },
    },
    {
      seconds: 5,
      cue: {
        kind: 'donut',
        parts: [{ value: 10 }, { value: 90 }],
        centre: '10%',
        highlight: 0,
        caption: localized(
          'Auch Kinder zahlen meist 10 % Selbstbehalt, bei CHF 0 Franchise ab dem ersten Franken.',
          'Les enfants paient en général 10 %, dès le premier franc si la franchise est nulle.',
          'Anche i bambini pagano di norma il 10 %, dal primo franco se la franchigia è zero.',
          'Children usually pay 10% too. With a zero deductible, this starts with the first franc.',
        )[l],
      },
    },
    {
      seconds: 5,
      cue: {
        kind: 'amount',
        icon: 'bill',
        text: 'CHF 8',
        caption: localized(
          'Beispiel ohne Franchise: Bei der ersten gedeckten Rechnung über CHF 80 zahlen Sie CHF 8.',
          'Exemple sans franchise : sur une première facture couverte de CHF 80, vous payez CHF 8.',
          'Esempio senza franchigia: su una prima fattura coperta di CHF 80 paga CHF 8.',
          'Example with a zero deductible: the child’s share of a first covered CHF 80 bill is CHF 8.',
        )[l],
      },
    },
    {
      seconds: 4,
      cue: {
        kind: 'meter',
        value: 350,
        max: 350,
        centre: 'CHF 350',
        caption: localized(
          'Der übliche Selbstbehalt ist pro Kind und Kalenderjahr auf CHF 350 begrenzt.',
          'La quote-part ordinaire est plafonnée à CHF 350 par enfant et par année civile.',
          'Il limite dell’aliquota ordinaria è di CHF 350 per bambino e per anno civile.',
          'Standard co-payments are capped at CHF 350 per child per calendar year.',
        )[l],
      },
    },
  ];
}

function treatmentYear(l: ExampleLocale): StoryStep[] {
  const points = [
    localized('Dez. 2026', 'Déc. 2026', 'Dic. 2026', 'Dec 2026')[l],
    localized('Jan. 2027', 'Janv. 2027', 'Gen. 2027', 'Jan 2027')[l],
  ];
  return [
    {
      seconds: 5,
      cue: {
        kind: 'timeline',
        points,
        highlight: 0,
        caption: localized(
          'Beispiel: Arztbesuch im Dezember 2026. Das Behandlungsdatum bestimmt das Jahr.',
          'Exemple : consultation en décembre 2026. La date des soins détermine l’année.',
          'Esempio: visita a dicembre 2026. È la data della cura a determinare l’anno.',
          'Example: a doctor’s visit in December 2026. The treatment date determines the year.',
        )[l],
      },
    },
    {
      seconds: 5,
      cue: {
        kind: 'timeline',
        points,
        highlight: 1,
        caption: localized(
          'Die Rechnung kommt im Januar 2027. Franchise und Selbstbehalt zählen noch für 2026.',
          'La facture arrive en janvier 2027. La franchise et la quote-part sont celles de 2026.',
          'La fattura arriva a gennaio 2027. Franchigia e aliquota sono ancora quelle del 2026.',
          'The bill arrives in January 2027. It counts towards your 2026 deductible and co-payment.',
        )[l],
      },
    },
    {
      seconds: 5,
      cue: {
        kind: 'amount',
        icon: 'doctor',
        text: '2027',
        caption: localized(
          'Eine weitere Behandlung im Januar zählt dagegen bereits zum neuen Kalenderjahr.',
          'Si vous retournez chez le médecin en janvier, cette visite compte pour la nouvelle année.',
          'Una nuova visita a gennaio conta già per il nuovo anno civile.',
          'A follow-up visit in January counts towards the new calendar year.',
        )[l],
      },
    },
  ];
}

function runningTotal(l: ExampleLocale): StoryStep[] {
  return [
    {
      seconds: 5,
      cue: {
        kind: 'amount',
        icon: 'bill',
        text: '10%',
        caption: localized(
          'Nach der Franchise fällt meist pro Rechnung ein Selbstbehalt von 10 % an.',
          'Une fois la franchise atteinte, la quote-part est généralement de 10 % sur chaque facture.',
          'Raggiunta la franchigia, su ogni fattura si paga di norma il 10 % di aliquota percentuale.',
          'Once you meet your deductible, you usually pay a 10% co-payment on each covered bill.',
        )[l],
      },
    },
    {
      seconds: 5,
      cue: {
        kind: 'meter',
        value: 680,
        max: 700,
        centre: 'CHF 680',
        caption: localized(
          'Beispiel: Eine erwachsene Person hat dieses Jahr schon CHF 680 Selbstbehalt bezahlt.',
          'Exemple : un adulte a déjà payé CHF 680 de quote-part ordinaire cette année.',
          'Esempio: un adulto ha già pagato CHF 680 di aliquota ordinaria quest’anno.',
          'Example: an adult has already paid CHF 680 in standard co-payments this year.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'meter',
        value: 700,
        max: 700,
        centre: 'CHF 700',
        caption: localized(
          'Bei der nächsten gedeckten Rechnung über CHF 300 zahlen Sie nur noch CHF 20.',
          'Sur la facture couverte suivante de CHF 300, il ne reste que CHF 20 à payer.',
          'Sulla successiva fattura coperta di CHF 300 restano da pagare solo CHF 20.',
          'On the next covered bill of CHF 300, only CHF 20 remains to reach the cap.',
        )[l],
      },
    },
    {
      seconds: 5,
      cue: {
        kind: 'amount',
        icon: 'calendar',
        text: 'CHF 0',
        caption: localized(
          'Für weitere Behandlungen im selben Jahr fällt jetzt kein üblicher Selbstbehalt mehr an.',
          'Une fois le plafond atteint, la quote-part ordinaire est nulle pour le reste de l’année.',
          'Raggiunto il limite, l’aliquota ordinaria è zero per le cure nel resto dell’anno.',
          'Once you reach the cap, standard co-payments are zero for further care that calendar year.',
        )[l],
      },
    },
  ];
}

function pharmacyBilling(l: ExampleLocale): StoryStep[] {
  const pharmacy = {
    icon: 'pharmacy',
    label: localized('Apotheke', 'Pharmacie', 'Farmacia', 'Pharmacy')[l],
  } as const;
  const insurer = {
    icon: 'insurance',
    label: localized('Kasse', 'Caisse', 'Cassa', 'Insurer')[l],
  } as const;
  return [
    {
      seconds: 5,
      cue: {
        kind: 'row',
        items: [pharmacy, insurer],
        arrows: true,
        arrowLabels: [localized('Rechnung', 'Facture', 'Fattura', 'Bill')[l]],
        caption: localized(
          'Beim Tiers payant schickt die Apotheke die Rechnung direkt an Ihre Krankenkasse.',
          'En tiers payant, la pharmacie envoie la facture directement à votre caisse.',
          'Nel sistema del terzo pagante, la farmacia invia la fattura direttamente alla sua cassa.',
          'Under direct billing (tiers payant), the pharmacy sends its bill to your insurer.',
        )[l],
      },
    },
    {
      seconds: 5,
      cue: {
        kind: 'row',
        items: [insurer, pharmacy],
        arrows: true,
        arrowLabels: ['CHF 100'],
        caption: localized(
          'Beispiel: Die Kasse bezahlt der Apotheke CHF 100 für ein gedecktes Medikament.',
          'Exemple : la caisse verse CHF 100 à la pharmacie pour un médicament couvert.',
          'Esempio: la cassa paga alla farmacia CHF 100 per un farmaco coperto.',
          'Example: the insurer pays the pharmacy CHF 100 for a covered medicine.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'row',
        items: [{ icon: 'wallet', label: localized('Sie', 'Vous', 'Lei', 'You')[l] }, insurer],
        arrows: true,
        arrowLabels: ['CHF 10'],
        caption: localized(
          'Nach der Franchise, vor der Jahresgrenze: Beim üblichen Satz zahlen Sie der Kasse CHF 10.',
          'Franchise atteinte et plafond encore loin, vous devez la quote-part usuelle de CHF 10.',
          'Dopo la franchigia e sotto il limite annuo, alla cassa spettano CHF 10 al tasso usuale.',
          'After the deductible and below the cap, the usual 10% means you owe the insurer CHF 10.',
        )[l],
      },
    },
    {
      seconds: 5,
      cue: {
        kind: 'icon',
        name: 'document',
        caption: localized(
          'Die offene Franchise zahlen Sie zuerst. Die Aufteilung steht auf der Abrechnung.',
          'Le solde de la franchise est facturé en premier. Le décompte détaille votre part.',
          'Se resta della franchigia, paga prima quella. Il conteggio riporta il dettaglio.',
          'Any remaining deductible comes first. Your benefits statement shows the breakdown.',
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
    steps: usualShare,
  },
  {
    id: 'costshare-02',
    question: localized(
      'Gibt es eine Obergrenze für meine jährliche Kostenbeteiligung?',
      'Y a-t-il un plafond à ma participation annuelle aux coûts ?',
      'C’è un limite alla mia partecipazione annuale ai costi?',
      'Is there a limit to what I pay in a year?',
    ),
    steps: annualLimit,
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
    steps: hospitalContribution,
  },
  {
    id: 'costshare-05',
    question: localized(
      'Warum zahle ich für manche Originalmedikamente mehr?',
      'Pourquoi certains médicaments originaux me coûtent-ils plus cher ?',
      'Perché pago di più per alcuni farmaci originali?',
      'Why do I pay more for some original medicines?',
    ),
    steps: medicineShare,
  },
  {
    id: 'costshare-06',
    question: localized(
      'Wie viel zahle ich mit CHF 2’500 Franchise höchstens pro Jahr?',
      'Avec une franchise de CHF 2’500, combien puis-je payer au maximum par an ?',
      'Con una franchigia di CHF 2’500, quanto posso pagare al massimo in un anno?',
      'What is the most I can pay in a year with a CHF 2’500 deductible?',
    ),
    steps: highestDeductible,
  },
  {
    id: 'costshare-07',
    question: localized(
      'Zahlen Kinder einen Selbstbehalt?',
      'Les enfants paient-ils une quote-part ?',
      'I bambini pagano l’aliquota percentuale?',
      'Do children pay a co-payment?',
    ),
    steps: childShare,
  },
  {
    id: 'costshare-08',
    question: localized(
      'Eine Rechnung kommt nach Jahresende. Für welches Jahr zählt sie?',
      'Une facture arrive après la fin de l’année. À quelle année est-elle rattachée ?',
      'Una fattura arriva dopo la fine dell’anno. A quale anno viene attribuita?',
      'A bill arrives after the year has ended: which year does it count for?',
    ),
    steps: treatmentYear,
  },
  {
    id: 'costshare-09',
    question: localized(
      'Wird der Selbstbehalt pro Rechnung oder pro Jahr berechnet?',
      'La quote-part se calcule-t-elle par facture ou par année ?',
      'L’aliquota percentuale si calcola per fattura o per anno?',
      'Is the co-payment charged per bill or per year?',
    ),
    steps: runningTotal,
  },
  {
    id: 'costshare-10',
    question: localized(
      'Warum schickt mir meine Versicherung eine Rechnung für meine Apothekenkosten?',
      'Pourquoi mon assureur me facture-t-il des frais de pharmacie ?',
      'Perché l’assicuratore mi manda una fattura per le spese in farmacia?',
      'Why did my insurer send me a bill for my pharmacy costs?',
    ),
    steps: pharmacyBilling,
  },
];
