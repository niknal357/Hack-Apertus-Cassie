import { type FaqEntry, localized } from './types';

// Amounts above each bar are annual costs in CHF. The labels below identify the deductible.
function compareAnnualCosts(low: number, high: number) {
  return [
    { label: 'CHF 300', value: low, valueLabel: francs(low) },
    { label: 'CHF 2’500', value: high, valueLabel: francs(high) },
  ];
}

function francs(amount: number): string {
  return amount.toLocaleString('de-CH').replaceAll("'", '’');
}

function levels(amounts: number[]) {
  return amounts.map((value) => ({ value, label: francs(value) }));
}

const november = localized('Nov.', 'nov.', 'nov.', 'Nov');
const december = localized('Dez.', 'déc.', 'dic.', 'Dec');
const newYear = localized('1. Jan.', '1er janv.', '1° gen.', '1 Jan');

export const deductible: FaqEntry[] = [
  {
    id: 'deductible-01',
    question: localized(
      'Was ist eine Franchise?',
      'Qu’est-ce que la franchise ?',
      'Che cos’è la franchigia?',
      'What is a deductible?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'wallet',
          caption: localized(
            'Die Franchise ist der Betrag, bis zu dem Sie gedeckte Kosten pro Jahr selbst zahlen.',
            'La franchise est la part des frais couverts que vous payez en premier chaque année.',
            'Ogni anno paga di tasca sua le prime spese coperte, fino a raggiungere la franchigia.',
            'The deductible is the part of covered costs you pay first each calendar year.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'amount',
          icon: 'doctor',
          text: 'CHF 500',
          caption: localized(
            'Beispiel: Arztbesuch für CHF 500. Von CHF 300 Franchise haben Sie noch nichts bezahlt.',
            'Exemple : la consultation coûte CHF 500. Votre franchise de CHF 300 est encore intacte.',
            'Esempio: la visita costa CHF 500. La franchigia di CHF 300 è ancora tutta da coprire.',
            'Example: a covered visit costs CHF 500. Your full CHF 300 deductible is still outstanding.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'split',
          parts: [
            { value: 300, label: '300' },
            { value: 20, label: '20' },
            { value: 180, label: '180' },
          ],
          highlight: 0,
          caption: localized(
            'Die ersten CHF 300 zahlen Sie als Franchise. CHF 200 bleiben übrig.',
            'Vous payez les premiers CHF 300 au titre de la franchise. Il reste CHF 200.',
            'Paga i primi CHF 300 come franchigia. Restano CHF 200.',
            'You pay the first CHF 300 as your deductible. That leaves CHF 200.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'split',
          parts: [
            { value: 300, label: '300' },
            { value: 20, label: '20' },
            { value: 180, label: '180' },
          ],
          highlight: 1,
          caption: localized(
            'Vom Rest zahlen Sie meist 10 % Selbstbehalt: hier CHF 20. Die Kasse zahlt CHF 180.',
            'Votre quote-part est en général de 10 % du reste, ici CHF 20. La caisse paie CHF 180.',
            'L’aliquota percentuale è di solito il 10% del resto: qui CHF 20. La cassa paga CHF 180.',
            'You usually pay 10% of the rest: CHF 20 here. Your insurer pays CHF 180.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'meter',
          value: 20,
          max: 700,
          centre: 'CHF 20',
          caption: localized(
            'Beim üblichen Selbstbehalt zählen die CHF 20 zum Jahreslimit von CHF 700 für Erwachsene.',
            'Ces CHF 20 comptent pour la quote-part ordinaire, plafonnée à CHF 700 par an par adulte.',
            'I CHF 20 contano per l’aliquota ordinaria, fino a CHF 700 all’anno per adulto.',
            'The CHF 20 counts towards the standard adult co-payment limit of CHF 700 per year.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'deductible-02',
    question: localized(
      'Welche Franchisen kann ich wählen?',
      'Quels montants de franchise puis-je choisir ?',
      'Quali franchigie posso scegliere?',
      'Which deductible levels can I choose?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'amount',
          icon: 'person',
          text: 'CHF 300',
          caption: localized(
            'Für Erwachsene beträgt die ordentliche Franchise CHF 300 pro Kalenderjahr.',
            'Pour un adulte, la franchise ordinaire est de CHF 300 par année civile.',
            'Per gli adulti la franchigia ordinaria è di CHF 300 per anno civile.',
            'Adults have a standard annual deductible of CHF 300.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'bars',
          bars: levels([500, 1000, 1500, 2000, 2500]),
          caption: localized(
            'Erwachsene können diese fünf höheren Franchisen wählen. Alle Beträge in Franken.',
            'Voici les cinq franchises à option prévues pour les adultes, en francs.',
            'Per gli adulti sono previste queste cinque franchigie opzionali, in franchi.',
            'These are the five higher deductible levels allowed for adults, in Swiss francs.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'insurance',
          caption: localized(
            'Welche Wahlfranchisen verfügbar sind, hängt von der Krankenkasse ab.',
            'Le choix des franchises varie selon la caisse.',
            'Le franchigie opzionali disponibili dipendono dalla cassa malati.',
            'Some insurers offer only a selection of these levels.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'deductible-03',
    question: localized(
      'Welche Franchise lohnt sich für mich?',
      'Quelle franchise serait avantageuse pour moi ?',
      'Quale franchigia mi conviene?',
      'Which deductible pays off for me?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'bars',
          bars: compareAnnualCosts(4800, 3600),
          caption: localized(
            'Beispiel: Oben steht die Jahresprämie in Franken, unten die zugehörige Franchise.',
            'Exemple : en haut, la prime annuelle en francs. En bas, la franchise correspondante.',
            'Esempio: in alto il premio annuo in franchi, in basso la relativa franchigia.',
            'Example: the annual premium in francs is above each bar and the deductible is below.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'bars',
          bars: compareAnnualCosts(5000, 3800),
          highlight: 1,
          caption: localized(
            'CHF 200 gedeckte Kosten zahlen Sie selbst. Mit Prämien sind es CHF 5’000 oder CHF 3’800.',
            'Vous payez les CHF 200 de soins couverts, soit CHF 5’000 ou CHF 3’800 avec les primes.',
            'CHF 200 di cure coperte sono a suo carico: con i premi paga CHF 5’000 o CHF 3’800.',
            'You pay all CHF 200 of covered bills. With premiums, that makes CHF 5’000 or CHF 3’800.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'wallet', label: '300 + 300', amount: '600' },
            { icon: 'wallet', label: '2’500 + 80', amount: '2’580' },
          ],
          caption: localized(
            'CHF 3’300 gedeckte Kosten, 10 % Selbstbehalt: CHF 600 oder CHF 2’580 ohne Prämien.',
            'CHF 3’300 de soins couverts, quote-part de 10 % : CHF 600 ou CHF 2’580, hors primes.',
            'CHF 3’300 di cure coperte, aliquota del 10%: CHF 600 o CHF 2’580, premi esclusi.',
            'CHF 3’300 of covered bills at the usual 10% co-pay: CHF 600 or CHF 2’580 before premiums.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'bars',
          bars: compareAnnualCosts(5400, 6180),
          highlight: 0,
          caption: localized(
            'Mit Prämien sind es CHF 5’400 oder CHF 6’180. Hier kostet die tiefere Franchise weniger.',
            'Primes comprises : CHF 5’400 ou CHF 6’180. La franchise basse revient moins cher.',
            'Con i premi sono CHF 5’400 o CHF 6’180. Qui conviene la franchigia bassa.',
            'Including premiums, that is CHF 5’400 or CHF 6’180. Here the lower deductible costs less.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'calculator', amount: '1’630', label: 'CHF' },
            { icon: 'chat', label: localized('Beratung', 'Conseil', 'Consulenza', 'Advice')[l] },
          ],
          caption: localized(
            'Im Beispiel lohnt sich die tiefere Franchise ab rund CHF 1’630 gedeckten Kosten pro Jahr.',
            'Dans cet exemple, la franchise basse devient avantageuse vers CHF 1’630 de soins par an.',
            'Nell’esempio la franchigia bassa conviene da circa CHF 1’630 di cure coperte annue.',
            'Here the lower deductible pays off above about CHF 1’630 in covered bills per year.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'bars',
          bars: compareAnnualCosts(1000, 3200),
          caption: localized(
            'Jahresmaximum in CHF mit Franchise und 10 % Selbstbehalt. Prämien und Spitalbeitrag extra.',
            'Plafond annuel en CHF avec franchise et quote-part à 10 %. Hors primes et frais de séjour.',
            'Massimi annui in CHF con franchigia e aliquota del 10%. Esclusi premi e quota ospedaliera.',
            'Yearly limits in CHF for deductible and 10% co-pay. Add premiums and daily hospital fees.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'deductible-04',
    question: localized(
      'Beginnt die Franchise jedes Jahr von Neuem?',
      'La franchise repart-elle à zéro chaque année ?',
      'La franchigia riparte da zero ogni anno?',
      'Does the deductible start again every year?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'timeline',
          points: [newYear[l], localized('31. Dez.', '31 déc.', '31 dic.', '31 Dec')[l]],
          span: [0, 1],
          caption: localized(
            'Ja. Alle Behandlungen eines Kalenderjahres zählen zur selben Jahresfranchise.',
            'Oui. Les soins d’une même année civile relèvent de la même franchise annuelle.',
            'Sì. Le cure di uno stesso anno civile rientrano nella stessa franchigia annua.',
            'Yes. Treatments in the same calendar year fall under the same annual deductible.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'meter',
          value: 200,
          max: 300,
          centre: 'CHF 200',
          caption: localized(
            'Beispiel: Bis Ende Dezember sind CHF 200 Ihrer Franchise von CHF 300 aufgebraucht.',
            'Exemple : fin décembre, CHF 200 ont été imputés sur votre franchise de CHF 300.',
            'Esempio: a fine dicembre sono stati conteggiati CHF 200 sulla sua franchigia di CHF 300.',
            'Example: by the end of December you have used CHF 200 of your CHF 300 deductible.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'meter',
          value: 0,
          max: 300,
          centre: 'CHF 0',
          caption: localized(
            'Ab 1. Januar zählen Franchise und Selbstbehalt für neue Behandlungen wieder ab null.',
            'Dès le 1er janvier, franchise et quote-part repartent à zéro pour les nouveaux soins.',
            'Dal 1° gennaio franchigia e aliquota percentuale ripartono da zero per le nuove cure.',
            'On 1 January, the deductible and co-payment counters both reset for new treatment.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'deductible-05',
    question: localized(
      'Wie wirkt sich die Franchise auf meine Prämie aus?',
      'Quel effet la franchise a-t-elle sur ma prime ?',
      'Come incide la franchigia sul mio premio?',
      'How does the deductible change my premium?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            {
              icon: 'up',
              label: localized('Franchise', 'Franchise', 'Franchigia', 'Deductible')[l],
            },
            { icon: 'down', label: localized('Prämie', 'Prime', 'Premio', 'Premium')[l] },
          ],
          caption: localized(
            'Wählen Sie eine höhere Franchise, sinkt Ihre Prämie bei sonst gleicher Versicherung.',
            'À assurance identique, une franchise plus élevée réduit votre prime.',
            'A parità di assicurazione, una franchigia più alta riduce il premio.',
            'Choosing a higher deductible lowers the premium for the same cover.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'amount',
          icon: 'wallet',
          text: 'CHF 2’200',
          caption: localized(
            'Von CHF 300 auf CHF 2’500: Sie zahlen bis zu CHF 2’200 mehr selbst.',
            'De CHF 300 à CHF 2’500, vous assumez jusqu’à CHF 2’200 de plus au titre de la franchise.',
            'Da CHF 300 a CHF 2’500, la sua franchigia aumenta di CHF 2’200.',
            'With CHF 2’500 instead of CHF 300, you may pay CHF 2’200 more towards your deductible.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'amount',
          icon: 'discounts',
          text: 'CHF 1’540',
          caption: localized(
            'Der Prämienrabatt ist gesetzlich auf CHF 1’540 pro Jahr begrenzt.',
            'La loi limite alors le rabais sur la prime à CHF 1’540 par an.',
            'La legge limita lo sconto sul premio a CHF 1’540 all’anno.',
            'The legal maximum premium discount for that change is CHF 1’540 per year.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'amount',
          icon: 'calculator',
          text: 'CHF 660',
          caption: localized(
            'Bei je CHF 700 Selbstbehalt kostet die hohe Franchise im Jahr mindestens CHF 660 mehr.',
            'À CHF 700 de quote-part de part et d’autre, le surcoût annuel atteint au moins CHF 660.',
            'A CHF 700 di aliquota in entrambi i casi, il costo annuo aumenta di almeno CHF 660.',
            'If both plans reach the co-payment cap, the higher deductible costs at least CHF 660 more.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'app',
          caption: localized(
            'In myCSS sehen Sie, wie sich Ihre Prämie mit der Franchise ändert.',
            'Dans myCSS, vous pouvez comparer votre prime selon la franchise.',
            'In myCSS può confrontare il suo premio per ciascuna franchigia.',
            'Compare your own premiums for different deductibles in myCSS.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'deductible-06',
    question: localized(
      'Welche Franchisen gibt es für Kinder?',
      'Quelles franchises existe-t-il pour les enfants ?',
      'Quali franchigie sono disponibili per i bambini?',
      'Which deductibles are there for children?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'amount',
          icon: 'family',
          text: 'CHF 0',
          caption: localized(
            'Kinder: regulär CHF 0 Franchise. Beim üblichen Selbstbehalt höchstens CHF 350 pro Jahr.',
            'Enfants : franchise ordinaire de CHF 0. Quote-part ordinaire de CHF 350 par an au maximum.',
            'Bambini: franchigia ordinaria di CHF 0, aliquota ordinaria fino a CHF 350 l’anno.',
            'Standard child deductible: CHF 0. The usual 10% co-payment is capped at CHF 350 per year.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'bars',
          bars: levels([100, 200, 300, 400, 500, 600]),
          highlight: 4,
          caption: localized(
            'Für Kinder sind diese sechs Wahlfranchisen in Franken erlaubt. Das Angebot variiert.',
            'Ces six franchises à option, en francs, sont prévues pour les enfants. L’offre varie.',
            'Per i bambini sono ammesse sei franchigie opzionali, in franchi. L’offerta varia.',
            'These are the six optional child deductibles allowed by law, in francs.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'bars',
          bars: levels([100, 200, 300, 400, 600]),
          caption: localized(
            'CSS bietet für Kinder CHF 100, 200, 300, 400 und 600 als Wahlfranchisen an.',
            'Pour les enfants, CSS propose des franchises à option de CHF 100, 200, 300, 400 et 600.',
            'Per i bambini la CSS offre franchigie opzionali di CHF 100, 200, 300, 400 e 600.',
            'CSS offers child deductibles of CHF 100, 200, 300, 400 and 600 alongside CHF 0.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'wallet',
          caption: localized(
            'Mit einer Wahlfranchise sinkt die Prämie. Bei Arztkosten zahlt die Familie zuerst mehr.',
            'Une franchise à option réduit la prime. En cas de soins, la famille paie plus au départ.',
            'Una franchigia opzionale riduce il premio. In caso di cure la famiglia paga di più prima.',
            'An optional deductible lowers the premium. The family pays more when the child needs care.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'deductible-07',
    question: localized(
      'Welche Kosten fallen nicht unter die Franchise?',
      'Quels frais échappent à la franchise ?',
      'Quali costi sono esenti dalla franchigia?',
      'Which costs do not count towards the deductible?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'doctor',
          mark: 'yes',
          caption: localized(
            'Besondere Mutterschaftsleistungen wie Schwangerschaftskontrollen sind ohne Franchise.',
            'Les prestations de maternité, comme les contrôles de grossesse, sont sans franchise.',
            'Le prestazioni specifiche di maternità, come i controlli in gravidanza, sono esenti.',
            'Specific maternity benefits, such as prenatal check-ups, are exempt from the deductible.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'timeline',
          points: [
            localized('Wo. 13', 'Sem. 13', 'Sett. 13', 'Week 13')[l],
            localized('Geburt', 'Naissance', 'Parto', 'Birth')[l],
            localized('+8 Wo.', '+8 sem.', '+8 sett.', '+8 wks')[l],
          ],
          span: [0, 2],
          caption: localized(
            '2026 entfällt in dieser Zeit die Kostenbeteiligung auch bei gedeckten Krankheitskosten.',
            'En 2026, durant cette période, les soins en cas de maladie sont aussi sans participation.',
            'Nel 2026, in questo periodo anche le cure coperte per malattia sono senza partecipazione.',
            'In 2026, covered treatment for illness is also free of cost sharing during this period.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'checklist',
          items: [
            {
              mark: 'yes',
              label: localized('Mammografie', 'Mammographie', 'Mammografia', 'Mammogram')[l],
            },
            {
              mark: 'yes',
              label: localized(
                'Darmkrebs-Screening',
                'Dépistage colorectal',
                'Screening colorettale',
                'Bowel cancer screening',
              )[l],
            },
          ],
          caption: localized(
            'Im kantonalen Screeningprogramm entfällt die Franchise. Der Selbstbehalt kann bleiben.',
            'Dans un programme cantonal de dépistage, pas de franchise. La quote-part peut rester due.',
            'Nel programma cantonale niente franchigia. Può restare l’aliquota percentuale.',
            'In a cantonal screening programme these are deductible-free. A co-payment may still apply.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'checklist',
          items: [
            {
              mark: 'yes',
              label: localized(
                'Gedeckte Impfungen',
                'Vaccins couverts',
                'Vaccinazioni coperte',
                'Covered vaccinations',
              )[l],
            },
            {
              mark: 'yes',
              label: localized(
                'Impfberatung',
                'Conseil vaccinal',
                'Consulenza vaccinale',
                'Vaccination advice',
              )[l],
            },
          ],
          caption: localized(
            'Seit 1. Januar 2026 sind beide ohne Franchise. In der Regel bleibt 10 % Selbstbehalt.',
            'Dès le 1er janvier 2026, ces prestations sont sans franchise. Quote-part usuelle : 10 %.',
            'Dal 1° gennaio 2026 niente franchigia su queste prestazioni. Di regola resta il 10%.',
            'From 1 January 2026 both are deductible-free. The usual 10% co-payment still applies.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'bill',
          mark: 'no',
          caption: localized(
            'Ungedeckte Leistungen zahlen Sie ganz selbst. Sie zählen nicht zur Franchise.',
            'Les soins non couverts sont à votre charge et ne comptent pas pour la franchise.',
            'Le cure non coperte sono a suo carico e non contano per la franchigia.',
            'You pay the full cost of uncovered services. They do not count towards your deductible.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'deductible-08',
    question: localized(
      'Wo sehe ich, wie viel meiner Franchise ich schon bezahlt habe?',
      'Où voir quelle part de ma franchise j’ai déjà payée ?',
      'Dove vedo quanta franchigia ho già pagato?',
      'How do I see how much of my deductible I have used?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'app', label: 'myCSS' },
            {
              icon: 'document',
              label: localized('Abrechnung', 'Décompte', 'Conteggio', 'Statement')[l],
            },
          ],
          caption: localized(
            'Öffnen Sie in der myCSS-App die letzte Leistungsabrechnung für das Behandlungsjahr.',
            'Dans l’appli myCSS, ouvrez le dernier décompte de prestations pour l’année des soins.',
            'Nell’app myCSS apra l’ultimo conteggio delle prestazioni per l’anno delle cure.',
            'In the myCSS app, open the latest benefit statement for the year you received treatment.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'meter',
          value: 180,
          max: 300,
          centre: 'CHF 180',
          caption: localized(
            'Beispiel: CHF 180 an die Franchise von CHF 300 angerechnet. Es bleiben CHF 120.',
            'Exemple : CHF 180 imputés sur une franchise de CHF 300. Il reste CHF 120.',
            'Esempio: CHF 180 conteggiati su una franchigia di CHF 300. Restano CHF 120.',
            'Example: CHF 180 counted towards a CHF 300 deductible leaves CHF 120 to go.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'waiting',
          caption: localized(
            'Fehlt eine Rechnung? Prüfen Sie in myCSS den Status oder reichen Sie die Rechnung ein.',
            'Une facture manque ? Vérifiez son statut dans myCSS ou transmettez-la via l’appli.',
            'Manca una fattura? Controlli lo stato in myCSS o la invii tramite l’app.',
            'Missing a bill? Check its status in myCSS or submit it there if you haven’t already.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'deductible-09',
    question: localized(
      'Kann ich meine Franchise unter dem Jahr ändern?',
      'Puis-je changer de franchise en cours d’année ?',
      'Posso cambiare franchigia nel corso dell’anno?',
      'Can I change my deductible during the year?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'calendar',
          caption: localized(
            'Die Franchise gilt für das ganze Kalenderjahr. Ändern können Sie sie auf den 1. Januar.',
            'La franchise vaut pour toute l’année civile. Un changement prend effet le 1er janvier.',
            'La franchigia vale per l’intero anno civile. Il cambio ha effetto dal 1° gennaio.',
            'Your deductible stays the same all year. A change takes effect on 1 January.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'timeline',
          points: [november[l], december[l], newYear[l]],
          highlight: 0,
          caption: localized(
            'Tiefere Franchise: Der Antrag muss bis zum letzten Arbeitstag im November bei CSS sein.',
            'Baisse : CSS doit recevoir la demande au plus tard le dernier jour ouvré de novembre.',
            'Per ridurla, la CSS deve avere la domanda entro l’ultimo giorno lavorativo di novembre.',
            'To lower it, CSS must receive your request by the last working day in November.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'timeline',
          points: [november[l], december[l], newYear[l]],
          highlight: 1,
          caption: localized(
            'Höhere Franchise: Der Antrag muss bis zum letzten Arbeitstag im Dezember bei CSS sein.',
            'Hausse : CSS doit recevoir la demande au plus tard le dernier jour ouvré de décembre.',
            'Per alzarla, la CSS deve avere la domanda entro l’ultimo giorno lavorativo di dicembre.',
            'To raise it, CSS must receive your request by the last working day in December.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'app', label: 'myCSS' },
            { icon: 'insurance', label: 'CSS' },
          ],
          caption: localized(
            'Melden Sie die Änderung frühzeitig in myCSS, damit sie fristgerecht bei CSS eintrifft.',
            'Envoyez votre demande dans myCSS assez tôt pour que CSS la reçoive dans le délai.',
            'Invii la richiesta tramite myCSS in tempo perché arrivi alla CSS entro il termine.',
            'Send your request through myCSS in time for CSS to receive it by the deadline.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'deductible-10',
    question: localized(
      'Ich werde im Dezember und im Januar behandelt. Zahle ich die Franchise zweimal?',
      'Je suis en traitement en décembre et en janvier. Vais-je payer deux fois la franchise ?',
      'Ricevo cure a dicembre e a gennaio. Pago due volte la franchigia?',
      'I am treated in December and January: do I pay the deductible twice?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'timeline',
          points: [december[l], newYear[l]],
          span: [0, 1],
          caption: localized(
            'Ja, beide Jahresfranchisen können zählen. Entscheidend ist der Tag der Behandlung.',
            'Oui, les deux franchises annuelles peuvent s’appliquer. C’est la date du soin qui compte.',
            'Sì, possono valere entrambe le franchigie annue. Conta la data della cura.',
            'Yes, both years’ deductibles can apply. Each visit counts on the date of treatment.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'meter',
          value: 300,
          max: 300,
          centre: 'CHF 300',
          caption: localized(
            'Dezember: Im Beispiel sind die CHF 300 Franchise vor dem Arztbesuch schon aufgebraucht.',
            'Décembre : dans cet exemple, votre franchise de CHF 300 est déjà atteinte avant la visite.',
            'Dicembre: nell’esempio ha già raggiunto la franchigia di CHF 300 prima della visita.',
            'December: in this example, you have already met your CHF 300 deductible before the visit.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'bill',
          caption: localized(
            'Die Rechnung kommt im Januar? Für den Dezembertermin kann noch Selbstbehalt anfallen.',
            'Même facturée en janvier, la visite de décembre reste soumise à la seule quote-part.',
            'Anche se fatturata a gennaio, per la visita di dicembre resta solo l’eventuale aliquota.',
            'Even if billed in January, the December visit is only subject to any remaining co-payment.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'meter',
          value: 100,
          max: 300,
          centre: 'CHF 100',
          caption: localized(
            'Januar: Die CHF 100 für die erste Kontrolle zählen zur neuen Franchise.',
            'Janvier : les CHF 100 du premier contrôle comptent pour la nouvelle franchise.',
            'Gennaio: i CHF 100 del primo controllo contano per la nuova franchigia.',
            'January: the CHF 100 for your first follow-up counts towards the new deductible.',
          )[l],
        },
      },
    ],
  },
];
