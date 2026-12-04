import { type FaqEntry, type ExampleLocale, type StoryStep, localized, placeholder } from './types';

function annualSwitch(l: ExampleLocale): StoryStep[] {
  const points = [
    localized('30. Nov.', '30 nov.', '30 nov.', '30 Nov')[l],
    localized('1. Jan.', '1er janv.', '1° gen.', '1 Jan')[l],
  ];
  return [
    {
      seconds: 5,
      cue: {
        kind: 'timeline',
        points,
        highlight: 0,
        caption: localized(
          'Für den Jahreswechsel muss die Kündigung bis 30. November bei der alten Kasse sein.',
          'Pour changer en janvier, votre caisse doit recevoir le congé le 30 novembre au plus tard.',
          'Per cambiare a gennaio, la vecchia cassa deve ricevere la disdetta entro il 30 novembre.',
          'To switch at the new year, your current insurer must receive notice by 30 November.',
        )[l],
      },
    },
    {
      seconds: 5,
      cue: {
        kind: 'row',
        arrows: true,
        items: [
          {
            icon: 'person',
            label: localized('Anmeldung', 'Inscription', 'Iscrizione', 'Enrol')[l],
          },
          {
            icon: 'insurance',
            label: localized('Neue Kasse', 'Nouvelle caisse', 'Nuova cassa', 'New insurer')[l],
          },
        ],
        caption: localized(
          'Melden Sie sich auch bei der neuen Kasse an. Sie bestätigt die Deckung der alten Kasse.',
          'Affiliez-vous aussi à la nouvelle caisse. Elle confirme la couverture à l’ancienne.',
          'Si iscriva anche alla nuova cassa, che conferma la copertura alla vecchia.',
          'Enrol with the new insurer too. It confirms your cover to your current insurer.',
        )[l],
      },
    },
    {
      seconds: 4,
      cue: {
        kind: 'timeline',
        points,
        highlight: 1,
        caption: localized(
          'Beim regulären Jahreswechsel beginnt die neue Deckung am 1. Januar.',
          'Lors du changement annuel, la nouvelle couverture débute le 1er janvier.',
          'Con il cambio di fine anno la nuova copertura inizia il 1° gennaio.',
          'For the annual switch, the new cover starts on 1 January.',
        )[l],
      },
    },
  ];
}

export const switching: FaqEntry[] = [
  {
    id: 'switching-01',
    question: localized(
      'Wann kann ich meine Grundversicherung wechseln?',
      'Quand puis-je changer d’assurance de base ?',
      'Quando posso cambiare l’assicurazione di base?',
      'When can I switch my basic insurance?',
    ),
    steps: annualSwitch,
  },
  {
    id: 'switching-02',
    question: localized(
      'Kann ich die Krankenkasse zur Jahresmitte wechseln?',
      'Puis-je changer de caisse en milieu d’année ?',
      'Posso cambiare cassa malati a metà anno?',
      'Can I switch in the middle of the year?',
    ),
    // TODO(faq) Write this explanation.
    steps: placeholder,
  },
  {
    id: 'switching-03',
    question: localized(
      'Verliere ich Leistungen, wenn ich die Grundversicherung wechsle?',
      'Vais-je perdre des prestations si je change d’assureur pour la base ?',
      'Perdo delle prestazioni se cambio assicuratore per l’assicurazione di base?',
      'Do I lose anything when I switch basic insurer?',
    ),
    // TODO(faq) Write this explanation.
    steps: placeholder,
  },
  {
    id: 'switching-04',
    question: localized(
      'Kann mich eine Krankenkasse für die Grundversicherung ablehnen?',
      'Une caisse peut-elle refuser de m’assurer pour l’assurance de base ?',
      'Una cassa malati può rifiutarmi per l’assicurazione di base?',
      'Can an insurer refuse me for basic insurance?',
    ),
    // TODO(faq) Write this explanation.
    steps: placeholder,
  },
  {
    id: 'switching-05',
    question: localized(
      'Wie kündige ich meine Grundversicherung?',
      'Comment résilier mon assurance de base ?',
      'Come posso disdire la mia assicurazione di base?',
      'How do I cancel my basic insurance?',
    ),
    // TODO(faq) Write this explanation.
    steps: placeholder,
  },
  {
    id: 'switching-06',
    question: localized(
      'Kann ich mein Versicherungsmodell wechseln?',
      'Puis-je changer de modèle d’assurance ?',
      'Posso cambiare modello assicurativo?',
      'Can I change my insurance model?',
    ),
    // TODO(faq) Write this explanation.
    steps: placeholder,
  },
  {
    id: 'switching-07',
    question: localized(
      'Wann kann ich meine Franchise erhöhen oder senken?',
      'Quand puis-je augmenter ou diminuer ma franchise ?',
      'Quando posso aumentare o ridurre la franchigia?',
      'When can I raise or lower my deductible?',
    ),
    // TODO(faq) Write this explanation.
    steps: placeholder,
  },
  {
    id: 'switching-08',
    question: localized(
      'Kann ich meine Zusatzversicherung behalten, wenn ich die Grundversicherung wechsle?',
      'Puis-je garder ma complémentaire si je change d’assureur pour la base ?',
      'Posso mantenere la complementare se cambio assicuratore per la base?',
      'Can I keep my supplementary insurance when I switch basic insurer?',
    ),
    // TODO(faq) Write this explanation.
    steps: placeholder,
  },
  {
    id: 'switching-09',
    question: localized(
      'Wie kündige ich eine Zusatzversicherung?',
      'Comment résilier une assurance complémentaire ?',
      'Come posso disdire un’assicurazione complementare?',
      'How do I cancel a supplementary insurance?',
    ),
    // TODO(faq) Write this explanation.
    steps: placeholder,
  },
  {
    id: 'switching-10',
    question: localized(
      'Meine Prämienmitteilung kam zu spät. Was nun?',
      'Mon avis de prime est arrivé en retard. Que faire ?',
      'La comunicazione del premio è arrivata in ritardo. Cosa posso fare?',
      'My premium notice came late: what now?',
    ),
    // TODO(faq) Write this explanation.
    steps: placeholder,
  },
];
