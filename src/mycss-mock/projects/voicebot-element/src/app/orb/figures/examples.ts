/**
 * Example cues for the topics of the CSS challenge, in the four languages.
 *
 * These stand in for the answer pipeline, which is not built yet: each story
 * is the series of cues the pipeline would send while the assistant explains
 * one topic. The amounts are either set by law (deductible levels, 10 %
 * co-payment, CHF 700 a year, CHF 15 per hospital day) or belong to a worked
 * example that is named as one. Nothing here is personal data or advice.
 */

import type { OrbFigureSpec } from './spec';

export type ExampleLocale = 'de' | 'fr' | 'it' | 'en';

export interface StoryStep {
  /** What the orb shows; `null` is the orb itself. */
  cue: OrbFigureSpec | null;
  /** How long it stays before the next step. */
  seconds: number;
}

type Texts = Record<ExampleLocale, string>;

const T = {
  billIntro: {
    de: 'Beispiel: eine Arztrechnung über CHF 1’000',
    fr: 'Exemple : une facture de médecin de CHF 1’000',
    it: 'Esempio: una fattura medica di CHF 1’000',
    en: 'Example: a doctor’s bill of CHF 1’000',
  },
  billFirst: {
    de: 'Zuerst zahlen Sie die Franchise',
    fr: 'Vous payez d’abord la franchise',
    it: 'Prima paga la franchigia',
    en: 'First you pay the deductible',
  },
  billThen: {
    de: 'Vom Rest zahlen Sie 10 % Selbstbehalt',
    fr: 'Sur le reste, vous payez 10 % de quote-part',
    it: 'Sul resto paga il 10 % di aliquota percentuale',
    en: 'Of the rest you pay a 10 % co-payment',
  },
  billRest: {
    de: 'Den Rest übernimmt die Versicherung',
    fr: 'L’assurance prend en charge le reste',
    it: 'Il resto lo paga l’assicurazione',
    en: 'The insurer pays the rest',
  },
  billShare: {
    de: 'Ihr Anteil in diesem Beispiel',
    fr: 'Votre part dans cet exemple',
    it: 'La sua parte in questo esempio',
    en: 'Your share in this example',
  },
  deductible: { de: 'Franchise', fr: 'Franchise', it: 'Franchigia', en: 'Deductible' },
  copayment: { de: 'Selbstbehalt', fr: 'Quote-part', it: 'Aliquota', en: 'Co-payment' },
  insurer: { de: 'Versicherung', fr: 'Assurance', it: 'Assicurazione', en: 'Insurer' },
  tenPercent: {
    de: 'Selbstbehalt: in der Regel 10 % der Kosten nach der Franchise',
    fr: 'Quote-part : en règle générale 10 % des coûts après la franchise',
    it: 'Aliquota percentuale: di regola il 10 % dei costi dopo la franchigia',
    en: 'Co-payment: as a rule 10 % of the costs after the deductible',
  },
  cap: {
    de: 'Beispiel: CHF 70 von höchstens CHF 700 pro Jahr (Erwachsene)',
    fr: 'Exemple : CHF 70 sur un maximum de CHF 700 par an (adultes)',
    it: 'Esempio: CHF 70 su un massimo di CHF 700 all’anno (adulti)',
    en: 'Example: CHF 70 of at most CHF 700 a year (adults)',
  },
  deductibleExample: {
    de: 'Beispiel: eine Franchise von CHF 300 pro Jahr',
    fr: 'Exemple : une franchise de CHF 300 par an',
    it: 'Esempio: una franchigia di CHF 300 all’anno',
    en: 'Example: a deductible of CHF 300 a year',
  },
  levels: {
    de: 'Wählbare Franchisen für Erwachsene, in Franken pro Jahr',
    fr: 'Franchises à choix pour les adultes, en francs par an',
    it: 'Franchigie a scelta per gli adulti, in franchi all’anno',
    en: 'Deductibles adults can choose, in francs a year',
  },
  tradeOff: {
    de: 'Schematisch: höhere Franchise, tiefere Prämie',
    fr: 'Schéma : franchise plus élevée, prime plus basse',
    it: 'Schema: franchigia più alta, premio più basso',
    en: 'Schematic: higher deductible, lower premium',
  },
  year: {
    de: 'Die Franchise gilt pro Kalenderjahr und beginnt am 1. Januar neu',
    fr: 'La franchise vaut par année civile et repart à zéro le 1er janvier',
    it: 'La franchigia vale per anno civile e riparte da zero il 1° gennaio',
    en: 'The deductible applies per calendar year and starts again on 1 January',
  },
  hospital: {
    de: 'Spitalbeitrag: CHF 15 pro Tag (Ausnahmen, etwa für Kinder)',
    fr: 'Contribution hospitalière : CHF 15 par jour (exceptions, p. ex. enfants)',
    it: 'Contributo ospedaliero: CHF 15 al giorno (eccezioni, p. es. bambini)',
    en: 'Hospital contribution: CHF 15 a day (exceptions, such as children)',
  },
  models: {
    de: 'Versicherungsmodelle: Wohin wenden Sie sich zuerst?',
    fr: 'Modèles d’assurance : à qui vous adressez-vous d’abord ?',
    it: 'Modelli assicurativi: a chi si rivolge per primo?',
    en: 'Insurance models: who do you turn to first?',
  },
  freeChoice: { de: 'Freie Arztwahl', fr: 'Libre choix', it: 'Libera scelta', en: 'Free choice' },
  familyDoctor: {
    de: 'Hausarzt',
    fr: 'Médecin de famille',
    it: 'Medico di famiglia',
    en: 'Family doctor',
  },
  telemedicine: { de: 'Telemedizin', fr: 'Télémédecine', it: 'Telemedicina', en: 'Telemedicine' },
  cover: {
    de: 'Grundversicherung für alle, Zusatzversicherungen nach Wahl',
    fr: 'Assurance de base pour tous, complémentaires à choix',
    it: 'Assicurazione di base per tutti, complementari a scelta',
    en: 'Basic insurance for everyone, supplementary insurance by choice',
  },
  basic: {
    de: 'Grundversicherung',
    fr: 'Assurance de base',
    it: 'Assicurazione di base',
    en: 'Basic insurance',
  },
  supplementary: {
    de: 'Zusatzversicherung',
    fr: 'Complémentaire',
    it: 'Complementare',
    en: 'Supplementary',
  },
  advice: {
    de: 'Für eine persönliche Beratung verbinde ich Sie mit dem Kundendienst',
    fr: 'Pour un conseil personnel, je vous mets en relation avec le service clientèle',
    it: 'Per una consulenza personale la metto in contatto con il servizio clienti',
    en: 'For personal advice I will put you through to customer service',
  },
  assistant: { de: 'KI-Assistent', fr: 'Assistant IA', it: 'Assistente IA', en: 'AI assistant' },
  service: {
    de: 'Kundendienst',
    fr: 'Service clientèle',
    it: 'Servizio clienti',
    en: 'Customer service',
  },
} satisfies Record<string, Texts>;

/** The stories, by name. Each returns its steps in the given language. */
const STORIES = {
  /** A bill of CHF 1'000 with a deductible of CHF 300: who pays what, step by step. */
  bill: (l) => {
    const parts = [
      { value: 300, label: `${T.deductible[l]}\nCHF 300` },
      { value: 70, label: `${T.copayment[l]}\nCHF 70` },
      { value: 630, label: `${T.insurer[l]}\nCHF 630` },
    ];
    const bare = parts.map((part) => ({ value: part.value }));
    return [
      {
        seconds: 3.6,
        cue: { kind: 'amount', text: 'CHF 1’000', icon: 'document', caption: T.billIntro[l] },
      },
      {
        seconds: 3.6,
        cue: {
          kind: 'split',
          parts: [
            { ...parts[0], emphasis: 'accent' },
            { ...bare[1], emphasis: 'faint' },
            { ...bare[2], emphasis: 'faint' },
          ],
          caption: T.billFirst[l],
        },
      },
      {
        seconds: 3.6,
        cue: {
          kind: 'split',
          parts: [parts[0], { ...parts[1], emphasis: 'accent' }, { ...bare[2], emphasis: 'faint' }],
          caption: T.billThen[l],
        },
      },
      {
        seconds: 3.6,
        cue: {
          kind: 'split',
          parts: [parts[0], parts[1], { ...parts[2], emphasis: 'accent' }],
          caption: T.billRest[l],
        },
      },
      {
        seconds: 3.6,
        cue: { kind: 'amount', text: 'CHF 370', icon: 'wallet', caption: T.billShare[l] },
      },
    ];
  },
  /** The co-payment: ten per cent, up to a yearly limit. */
  copayment: (l) => [
    {
      seconds: 4,
      cue: { kind: 'meter', value: 10, max: 100, centre: '10 %', caption: T.tenPercent[l] },
    },
    {
      seconds: 4,
      cue: { kind: 'meter', value: 70, max: 700, centre: 'CHF 70', caption: T.cap[l] },
    },
  ],
  /** The deductible: an amount, the levels to choose from, and what a higher one does to the premium. */
  deductibles: (l) => [
    {
      seconds: 3.6,
      cue: { kind: 'amount', text: 'CHF 300', icon: 'health', caption: T.deductibleExample[l] },
    },
    {
      seconds: 4.2,
      cue: {
        kind: 'bars',
        bars: [300, 500, 1000, 1500, 2000, 2500].map((value) => ({
          value,
          label:
            value < 1000
              ? `${value}`
              : `${Math.floor(value / 1000)}’${`${value % 1000}`.padStart(3, '0')}`,
        })),
        caption: T.levels[l],
      },
    },
    {
      seconds: 4.2,
      cue: {
        kind: 'line',
        values: [100, 94, 82, 71, 61, 52],
        labels: [`${T.deductible[l]} 300`, '2’500'],
        caption: T.tradeOff[l],
      },
    },
  ],
  /** The deductible starts again every calendar year. */
  year: (l) => [
    { seconds: 4.5, cue: { kind: 'icon', name: 'calendar', amount: '1.1.', caption: T.year[l] } },
  ],
  /** The daily contribution to a hospital stay. */
  hospital: (l) => [
    {
      seconds: 4.5,
      cue: { kind: 'amount', text: 'CHF 15', icon: 'hospital', caption: T.hospital[l] },
    },
  ],
  /** The kinds of insurance model, by where the customer turns first. */
  models: (l) => [
    {
      seconds: 5,
      cue: {
        kind: 'row',
        items: [
          { icon: 'person', label: T.freeChoice[l] },
          { icon: 'home', label: T.familyDoctor[l] },
          { icon: 'phone', label: T.telemedicine[l] },
        ],
        caption: T.models[l],
      },
    },
  ],
  /** Basic and supplementary insurance. */
  cover: (l) => [
    {
      seconds: 5,
      cue: {
        kind: 'row',
        items: [
          { icon: 'insurance', label: T.basic[l] },
          { icon: 'extra', label: T.supplementary[l] },
        ],
        caption: T.cover[l],
      },
    },
  ],
  /** Handing over to a person. */
  advice: (l) => [
    {
      seconds: 5,
      cue: {
        kind: 'row',
        arrows: true,
        items: [
          { icon: 'chat', label: T.assistant[l] },
          { icon: 'family', label: T.service[l] },
        ],
        caption: T.advice[l],
      },
    },
  ],
} satisfies Record<string, (locale: ExampleLocale) => StoryStep[]>;

export type StoryName = keyof typeof STORIES;
export const STORY_NAMES = Object.keys(STORIES) as StoryName[];

/** The steps of an example story, or `null` if there is no story of that name. */
export function exampleStory(name: string, locale: ExampleLocale): StoryStep[] | null {
  return Object.hasOwn(STORIES, name) ? STORIES[name as StoryName](locale) : null;
}
