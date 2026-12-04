import { type FaqEntry, localized } from './types';

export const supplementary: FaqEntry[] = [
  {
    id: 'supplementary-01',
    question: localized(
      'Was ist eine Zusatzversicherung und brauche ich eine?',
      'Qu’est-ce qu’une assurance complémentaire et en ai-je besoin ?',
      'Cos’è un’assicurazione complementare e mi serve?',
      'What is supplementary insurance, and do I need it?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'layers',
          layers: [
            localized(
              'Grundversicherung',
              'Assurance de base',
              'Assicurazione di base',
              'Basic insurance',
            )[l],
            localized('Zusatzversicherung', 'Complémentaire', 'Complementare', 'Supplementary')[l],
          ],
          highlight: 0,
          caption: localized(
            'Die Grundversicherung ist obligatorisch. Ihre Leistungen sind gesetzlich festgelegt.',
            'L’assurance de base est obligatoire.\nLa loi fixe ses prestations.',
            'L’assicurazione di base è obbligatoria. Le sue prestazioni sono stabilite per legge.',
            'Basic insurance is compulsory. The law sets the benefits it covers.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'layers',
          layers: [
            localized(
              'Grundversicherung',
              'Assurance de base',
              'Assicurazione di base',
              'Basic insurance',
            )[l],
            localized('Zusatzversicherung', 'Complémentaire', 'Complementare', 'Supplementary')[l],
          ],
          highlight: 1,
          caption: localized(
            'Eine Zusatzversicherung ist freiwillig. Der Vertrag bestimmt die zusätzlichen Leistungen.',
            'La complémentaire est facultative. Le contrat définit les prestations supplémentaires.',
            'La complementare è facoltativa. Il contratto stabilisce le prestazioni aggiuntive.',
            'Supplementary insurance is optional. The contract sets out the extra benefits.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            {
              icon: 'hospital',
              label: localized(
                'Einzelzimmer',
                'Chambre individuelle',
                'Camera singola',
                'Single room',
              )[l],
            },
            { icon: 'wallet', label: localized('Prämie', 'Prime', 'Premio', 'Premium')[l] },
          ],
          caption: localized(
            'Ob ein Einzelzimmer die zusätzliche Prämie wert ist, entscheiden Sie.',
            'À vous de voir si une chambre individuelle justifie une prime plus élevée.',
            'Valuti se per lei una camera singola vale il premio in più.',
            'You decide whether a single hospital room is worth the extra premium.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'clipboard',
          mark: 'question',
          caption: localized(
            'Klären Sie den Bedarf früh: Die Aufnahme kann von Ihrer Gesundheit beim Antrag abhängen.',
            'Pensez-y assez tôt : l’admission peut dépendre de votre santé au moment de la demande.',
            'Valuti per tempo: l’ammissione può dipendere dalla sua salute al momento della domanda.',
            'Consider cover early. Acceptance can depend on your health at the time you apply.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'checklist',
          items: [
            { mark: 'question', label: localized('Spital', 'Hôpital', 'Ospedale', 'Hospital')[l] },
            { mark: 'question', label: localized('Zähne', 'Dents', 'Denti', 'Dental care')[l] },
            { mark: 'question', label: localized('Brille', 'Lunettes', 'Occhiali', 'Glasses')[l] },
            {
              mark: 'question',
              label: localized('Ausland', 'Étranger', 'Estero', 'Travel abroad')[l],
            },
          ],
          caption: localized(
            'Welche Leistungen sind Ihnen wichtig? Der CSS-Kundendienst berät Sie.',
            'Quelles prestations comptent pour vous ? Le service client de la CSS peut vous conseiller.',
            'Quali prestazioni contano per lei? Il servizio clienti CSS può aiutarla a scegliere.',
            'Which benefits matter to you? CSS customer service can help you decide.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'supplementary-02',
    question: localized(
      'Was unterscheidet die allgemeine, halbprivate und private Spitalabteilung?',
      'Quelle différence entre les divisions commune, semi-privée et privée à l’hôpital ?',
      'Qual è la differenza tra reparto comune, semiprivato e privato?',
      'What is the difference between the general, semi-private and private ward?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'layers',
          layers: [
            localized('Allgemein', 'Commune', 'Comune', 'General')[l],
            localized('Halbprivat', 'Semi-privée', 'Semiprivato', 'Semi-private')[l],
            localized('Privat', 'Privée', 'Privato', 'Private')[l],
          ],
          highlight: 0,
          caption: localized(
            'Grundversicherung: allgemeine Abteilung im Listenspital, meist im Mehrbettzimmer.',
            'La base couvre la division commune d’un hôpital répertorié, souvent en chambre commune.',
            'La base copre il reparto comune di un ospedale in elenco, di solito in camera condivisa.',
            'Basic insurance covers the general ward at a listed hospital, usually in a shared room.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'units',
          icon: 'person',
          total: 2,
          active: 2,
          caption: localized(
            'Halbprivat bedeutet in der Regel ein Zweibettzimmer.',
            'En division semi-privée, on partage en général une chambre à deux.',
            'In reparto semiprivato la camera è di solito a due letti.',
            'A semi-private ward usually means sharing a room with one other patient.',
          )[l],
        },
      },
      {
        seconds: 4,
        cue: {
          kind: 'units',
          icon: 'person',
          total: 1,
          active: 1,
          caption: localized(
            'Privat bedeutet in der Regel ein Einzelzimmer.',
            'En division privée, on dispose en général d’une chambre individuelle.',
            'In reparto privato di solito si ha una camera singola.',
            'A private ward usually means a room of your own.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'checklist',
          items: [
            {
              mark: 'question',
              label: localized(
                'Spital- und Arztwahl',
                'Médecin et hôpital',
                'Scelta di medico e ospedale',
                'Doctor and hospital choice',
              )[l],
            },
            {
              mark: 'question',
              label: localized(
                'Eigener Anteil',
                'Part à votre charge',
                'Quota a suo carico',
                'Your share',
              )[l],
            },
          ],
          caption: localized(
            'Halbprivat und privat bieten meist freie Arztwahl, oft auch schweizweite Spitalwahl.',
            'Selon le contrat, vous choisissez votre médecin et votre hôpital dans toute la Suisse.',
            'In semiprivato e privato si può spesso scegliere medico e ospedale in tutta la Svizzera.',
            'Semi-private and private plans often offer doctor and hospital choice across Switzerland.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'wallet',
          mark: 'question',
          caption: localized(
            'Fragen Sie CSS vor dem Eintritt, wie viel Sie für die gewünschte Abteilung selbst zahlen.',
            'Avant l’admission, demandez à la CSS votre part pour la division choisie.',
            'Prima del ricovero, chieda alla CSS quanto pagherà per il reparto scelto.',
            'Before admission, ask CSS how much you will pay for your chosen ward.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'supplementary-03',
    question: localized(
      'Zahlt eine Zusatzversicherung für den Zahnarzt oder eine Zahnspange?',
      'Une complémentaire rembourse-t-elle les soins dentaires ou un appareil dentaire ?',
      'Una complementare paga il dentista o l’apparecchio ortodontico?',
      'Does a supplementary insurance pay for the dentist or braces?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'checkup',
          mark: 'no',
          caption: localized(
            'Zahnkontrollen und übliche Zahnspangen zahlt die Grundversicherung in der Regel nicht.',
            'En général, la base ne couvre ni les contrôles dentaires ni les appareils courants.',
            'Di norma la base non rimborsa i controlli dentistici né gli apparecchi ortodontici comuni.',
            'Basic insurance usually excludes routine dental check-ups and standard braces.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'health',
          mark: 'partly',
          caption: localized(
            'Bei bestimmten schweren Krankheiten zahlt die Kasse, bei Unfällen nur ohne andere Deckung.',
            'Exceptions : certaines maladies graves et les accidents si aucune autre assurance ne paie.',
            'Eccezioni: alcune malattie gravi e gli infortuni se nessun’altra assicurazione paga.',
            'Exceptions include certain serious illnesses and accidents covered by no other insurer.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'calendar',
          mark: 'question',
          caption: localized(
            'Für Kinder früh abklären, ob eine Zusatzversicherung spätere Zahnspangen mitfinanziert.',
            'Pour un enfant, vérifiez tôt si une complémentaire participera aux frais d’orthodontie.',
            'Per i bambini, verifichi per tempo se una complementare contribuirà ai costi ortodontici.',
            'For children, check early whether a supplementary plan will help pay for braces later.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'checklist',
          items: [
            {
              mark: 'question',
              label: localized(
                'Zahnbehandlung',
                'Soins dentaires',
                'Cure dentarie',
                'Dental treatment',
              )[l],
            },
            {
              mark: 'question',
              label: localized('Zahnspange', 'Orthodontie', 'Ortodonzia', 'Braces')[l],
            },
          ],
          caption: localized(
            'Eine Zusatzversicherung kann sich beteiligen. Prüfen Sie Altersgrenze und Höchstbetrag.',
            'Une complémentaire peut contribuer aux frais. Vérifiez la limite d’âge et le plafond.',
            'Una complementare può contribuire ai costi. Verifichi il limite d’età e il massimale.',
            'Supplementary cover may pay a share. Check the age limit and maximum benefit.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'document', label: localized('Offerte', 'Devis', 'Preventivo', 'Estimate')[l] },
            { icon: 'insurance', label: 'CSS' },
          ],
          arrows: true,
          caption: localized(
            'Reichen Sie den Kostenvoranschlag vor der Behandlung ein und fragen Sie nach Ihrem Anteil.',
            'Envoyez le devis avant les soins pour savoir combien il vous restera à payer.',
            'Invii il preventivo prima della cura per sapere quanto resterà a suo carico.',
            'Send the estimate before treatment and ask how much you would pay.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'supplementary-04',
    question: localized(
      'Bezahlt eine Zusatzversicherung Brillen für Erwachsene?',
      'Une complémentaire rembourse-t-elle les lunettes des adultes ?',
      'Una complementare paga gli occhiali per gli adulti?',
      'Does a supplementary insurance pay for glasses for adults?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'glasses',
          mark: 'no',
          caption: localized(
            'Gewöhnliche Brillen für Erwachsene zahlt die Grundversicherung in der Regel nicht.',
            'En général, la base ne paie pas les lunettes ordinaires des adultes.',
            'Di norma la base non paga gli occhiali comuni per adulti.',
            'Basic insurance rarely covers glasses for adults.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'eye',
          mark: 'partly',
          caption: localized(
            'Bei bestimmten Augenkrankheiten zahlt die Grundversicherung einen Beitrag an die Gläser.',
            'Pour certaines maladies oculaires, la base peut participer au coût des verres.',
            'Per alcune malattie degli occhi, la base può contribuire al costo delle lenti.',
            'For certain eye conditions, basic insurance can contribute towards the lenses.',
          )[l],
        },
      },
      {
        seconds: 4,
        cue: {
          kind: 'amount',
          icon: 'glasses',
          text: 'CHF 400',
          caption: localized(
            'Beispiel: Die Brille kostet CHF 400.',
            'Exemple : les lunettes coûtent CHF 400.',
            'Esempio: gli occhiali costano CHF 400.',
            'Example: the glasses cost CHF 400.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'split',
          parts: [
            { value: 100, label: 'CSS 100' },
            { value: 300, label: localized('Sie 300', 'Vous 300', 'Lei 300', 'You 300')[l] },
          ],
          highlight: 0,
          caption: localized(
            'Beispiel: Sind noch CHF 100 für die Brille gedeckt, zahlen Sie die übrigen CHF 300.',
            'Exemple : s’il reste CHF 100 de couverture pour les lunettes, vous payez CHF 300.',
            'Esempio: se per gli occhiali restano CHF 100 di copertura, lei paga gli altri CHF 300.',
            'Example: if CHF 100 is available for these glasses, you pay the remaining CHF 300.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'checklist',
          items: [
            { mark: 'question', label: localized('Betrag', 'Montant', 'Importo', 'Allowance')[l] },
            { mark: 'question', label: localized('Zeitraum', 'Période', 'Periodo', 'Period')[l] },
          ],
          caption: localized(
            'Prüfen Sie vor dem Kauf, wie viel Ihr Vertrag zahlt und wie oft Sie den Beitrag erhalten.',
            'Avant l’achat, vérifiez le montant et la fréquence du remboursement dans votre contrat.',
            'Prima dell’acquisto, verifichi nel contratto l’importo e la frequenza del rimborso.',
            'Before buying, check how much your contract pays and how often you can claim.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'supplementary-05',
    question: localized(
      'Sind komplementärmedizinische Behandlungen durch Personen ohne Arztdiplom gedeckt?',
      'Les soins de médecine complémentaire prodigués par des thérapeutes non médecins sont-ils couverts ?',
      'Le cure di medicina complementare prestate da terapisti non medici sono coperte?',
      'Are non-medical practitioners of complementary medicine covered?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'doctor',
          mark: 'partly',
          caption: localized(
            'Die Grundversicherung deckt bestimmte Methoden bei ärztlicher Zusatzqualifikation.',
            'La base couvre certaines méthodes si le médecin a la formation complémentaire requise.',
            'La base copre alcuni metodi se il medico ha la formazione complementare richiesta.',
            'Basic insurance covers certain methods when a doctor has the required extra training.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'nature',
          mark: 'no',
          caption: localized(
            'Komplementärmedizin bei nichtärztlichen Therapeuten zahlt die Grundversicherung nicht.',
            'La base ne couvre pas la médecine complémentaire pratiquée par un thérapeute non médecin.',
            'La base non copre la medicina complementare praticata da terapisti non medici.',
            'Basic insurance excludes complementary medicine provided by non-medical therapists.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'checklist',
          items: [
            {
              mark: 'question',
              label: localized(
                'Methode anerkannt?',
                'Méthode reconnue ?',
                'Metodo riconosciuto?',
                'Method recognised?',
              )[l],
            },
            {
              mark: 'question',
              label: localized(
                'Fachperson anerkannt?',
                'Thérapeute reconnu ?',
                'Terapista riconosciuto?',
                'Therapist recognised?',
              )[l],
            },
          ],
          caption: localized(
            'Eine Zusatzversicherung kann zahlen, wenn sie Methode und Fachperson anerkennt.',
            'Une complémentaire peut participer si elle reconnaît la méthode et le thérapeute.',
            'Una complementare può pagare se riconosce sia il metodo sia il terapista.',
            'Supplementary insurance may pay if it recognises both the method and the therapist.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'chat', label: localized('Anfrage', 'Demande', 'Richiesta', 'Enquiry')[l] },
            { icon: 'calendar', label: localized('Termin', 'Séance', 'Seduta', 'Session')[l] },
          ],
          arrows: true,
          caption: localized(
            'Nennen Sie dem Kundendienst vor der ersten Sitzung Methode und Namen der Fachperson.',
            'Avant la première séance, indiquez la méthode et le nom du thérapeute au service client.',
            'Prima della prima seduta, comunichi al servizio clienti il metodo e il nome del terapista.',
            'Before the first session, give customer service the method and the therapist’s name.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'supplementary-06',
    question: localized(
      'Kann mich eine Zusatzversicherung ablehnen?',
      'Une assurance complémentaire peut-elle me refuser ?',
      'Un’assicurazione complementare può rifiutarmi?',
      'Can I be refused for a supplementary insurance?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            {
              icon: 'clipboard',
              label: localized('Antrag', 'Demande', 'Domanda', 'Application')[l],
            },
            { icon: 'insurance', label: 'CSS' },
          ],
          arrows: true,
          caption: localized(
            'Ja. Beantworten Sie Gesundheitsfragen vollständig. Falsche Angaben gefährden den Vertrag.',
            'Oui. Répondez à toute question de santé. Une fausse déclaration met le contrat en péril.',
            'Sì. Risponda a ogni domanda sulla salute. Risposte false possono causare la disdetta.',
            'Yes. Answer health questions fully. False statements can lead to cancellation.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'checklist',
          items: [
            { mark: 'yes', label: localized('Aufnahme', 'Admission', 'Ammissione', 'Accepted')[l] },
            {
              mark: 'partly',
              label: localized('Mit Vorbehalt', 'Avec réserve', 'Con riserva', 'With an exclusion')[
                l
              ],
            },
            { mark: 'no', label: localized('Ablehnung', 'Refus', 'Rifiuto', 'Declined')[l] },
          ],
          caption: localized(
            'Die Kasse kann Sie aufnehmen, bestimmte Leistungen ausschliessen oder den Antrag ablehnen.',
            'La caisse peut vous accepter, exclure certaines prestations ou refuser la demande.',
            'La cassa può accettarla, escludere determinate prestazioni o rifiutare la domanda.',
            'The insurer can accept you, exclude specific benefits or turn down the application.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'protection',
          mark: 'yes',
          caption: localized(
            'Jede Grundversicherung an Ihrem Wohnort muss Sie auch bei Krankheit aufnehmen.',
            'Pour la base, toute caisse de votre région doit vous accepter même si vous êtes malade.',
            'Per la base, ogni cassa attiva dove abita deve accettarla anche in caso di malattia.',
            'Every basic insurer serving your place of residence must accept you, whatever your health.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'timeline',
          points: [
            localized('Zusage', 'Accord', 'Conferma', 'Approval')[l],
            localized('Kündigen', 'Résilier', 'Disdetta', 'Cancel')[l],
          ],
          highlight: 0,
          caption: localized(
            'Kündigen Sie die alte Zusatzversicherung erst nach schriftlicher Zusage der neuen Kasse.',
            'Attendez l’accord écrit de la nouvelle caisse avant de résilier votre complémentaire.',
            'Attenda la conferma scritta della nuova cassa prima di disdire la vecchia complementare.',
            'If switching supplementary cover, get written acceptance before cancelling the old policy.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'supplementary-07',
    question: localized(
      'Soll ich mein Baby vor der Geburt versichern?',
      'Dois-je assurer mon bébé avant sa naissance ?',
      'Dovrei assicurare il mio bambino prima della nascita?',
      'Should I insure my baby before it is born?',
    ),
    steps: (l) => {
      const points = [
        localized('Antrag', 'Dépôt', 'Domanda', 'Apply')[l],
        localized('Geburt', 'Naissance', 'Nascita', 'Birth')[l],
        localized('3 Mon.', '3 mois', '3 mesi', '3 mo.')[l],
      ];
      return [
        {
          seconds: 6,
          cue: {
            kind: 'icon',
            name: 'family',
            mark: 'yes',
            caption: localized(
              'Ihr Baby braucht eine eigene Grundversicherung. Sie können es vor der Geburt anmelden.',
              'Votre bébé a besoin de sa propre assurance de base. L’inscription prénatale est possible.',
              'Può annunciare il bebè prima della nascita. Gli occorre un’assicurazione di base propria.',
              'You can register your baby before birth. Your baby needs their own basic insurance.',
            )[l],
          },
        },
        {
          seconds: 6,
          cue: {
            kind: 'timeline',
            points,
            span: [1, 2],
            caption: localized(
              'Bei Anmeldung innert drei Monaten nach der Geburt gilt die Grundversicherung ab Geburt.',
              'Si vous inscrivez votre bébé dans les trois mois, la base le couvre dès sa naissance.',
              'Se iscrive il bebè entro tre mesi dalla nascita, la base lo copre fin dalla nascita.',
              'Register within three months of birth and basic insurance covers your baby from birth.',
            )[l],
          },
        },
        {
          seconds: 6,
          cue: {
            kind: 'timeline',
            points,
            highlight: 0,
            caption: localized(
              'Je nach Zusatzvertrag ist die Aufnahme vor der Geburt ohne Gesundheitsfragen möglich.',
              'Certaines complémentaires acceptent le bébé avant la naissance sans questions de santé.',
              'Alcune complementari accettano il bebè prima della nascita senza domande sulla salute.',
              'Some supplementary plans accept babies before birth without a health questionnaire.',
            )[l],
          },
        },
        {
          seconds: 6,
          cue: {
            kind: 'timeline',
            points,
            caption: localized(
              'Nach der Geburt sind bei Zusatzversicherungen Gesundheitsfragen und Vorbehalte möglich.',
              'Après la naissance, des questions de santé et des réserves sont possibles.',
              'Dopo la nascita, la complementare può fare domande sulla salute e applicare riserve.',
              'After birth, supplementary insurers may ask health questions and exclude some conditions.',
            )[l],
            highlight: 1,
          },
        },
        {
          seconds: 6,
          cue: {
            kind: 'checklist',
            items: [
              {
                mark: 'question',
                label: localized(
                  'Anmeldefrist',
                  'Délai d’inscription',
                  'Termine d’iscrizione',
                  'Application deadline',
                )[l],
              },
              {
                mark: 'question',
                label: localized(
                  'Deckung ab Geburt',
                  'Couverture dès la naissance',
                  'Copertura dalla nascita',
                  'Cover from birth',
                )[l],
              },
            ],
            caption: localized(
              'Fragen Sie die Kasse, bis wann der Antrag vorliegen muss und was ab Geburt gedeckt ist.',
              'Demandez à la caisse le délai de demande et ce qui est couvert dès la naissance.',
              'Chieda alla cassa entro quando fare domanda e cosa è coperto dalla nascita.',
              'Ask the insurer when to apply and which benefits will be covered from birth.',
            )[l],
          },
        },
      ];
    },
  },
  {
    id: 'supplementary-08',
    question: localized(
      'Bin ich auf Reisen und für Hilfe im Ausland versichert?',
      'Suis-je couvert pour les voyages et l’assistance à l’étranger ?',
      'Ho una copertura per viaggi e assistenza all’estero?',
      'Am I covered for travel and assistance abroad?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'card', label: localized('Karte', 'Carte', 'Tessera', 'Card')[l] },
            {
              icon: 'hospital',
              label: localized('EU/EFTA, UK', 'UE/AELE, R.-U.', 'UE/AELS, UK', 'EU/EFTA, UK')[l],
            },
          ],
          arrows: true,
          caption: localized(
            'Die europäische Versicherungskarte gilt für nötige Versorgung im öffentlichen System.',
            'La carte européenne donne accès aux soins nécessaires selon les règles du système public.',
            'La tessera europea dà accesso alle cure necessarie secondo le regole del sistema pubblico.',
            'The European insurance card gives access to necessary public care on local terms.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'world',
          mark: 'partly',
          caption: localized(
            'Anderswo sind Notfälle gedeckt, wenn eine Heimreise medizinisch unmöglich ist.',
            'Ailleurs, la base couvre les urgences si un retour est médicalement impossible.',
            'Altrove la base copre le urgenze se il rientro è impossibile per motivi medici.',
            'Elsewhere, basic insurance covers emergencies when you cannot return for medical reasons.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'bars',
          bars: [
            {
              value: 1,
              label: localized('Anteil in CH', 'Part en Suisse', 'Quota in CH', 'Swiss share')[l],
              valueLabel: '1×',
            },
            {
              value: 2,
              label: localized('Höchstbetrag', 'Plafond', 'Massimo', 'Limit')[l],
              valueLabel: '2×',
            },
          ],
          highlight: 1,
          caption: localized(
            'Die Kasse zahlt bis zum Doppelten ihres Anteils für dieselbe Behandlung in der Schweiz.',
            'La caisse paie au plus le double de sa part pour le même traitement en Suisse.',
            'La cassa paga al massimo il doppio della sua quota per lo stesso trattamento in Svizzera.',
            'The insurer pays at most twice its share of the cost of the same treatment in Switzerland.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'hospital',
          mark: 'partly',
          caption: localized(
            'Bei Spitalaufenthalten zählt nur der Anteil der Kasse. Der Kantonsanteil entfällt.',
            'En cas d’hospitalisation, seule la part de la caisse compte. Le canton ne contribue pas.',
            'In caso di ricovero conta solo la quota della cassa. Il Cantone non contribuisce.',
            'For inpatient care, only the insurer’s Swiss share counts. The canton does not contribute.',
          )[l],
        },
      },
      {
        seconds: 4,
        cue: {
          kind: 'icon',
          name: 'home',
          mark: 'no',
          caption: localized(
            'Die Grundversicherung zahlt keinen Rücktransport in die Schweiz.',
            'La base ne paie pas le rapatriement en Suisse.',
            'La base non paga il rimpatrio in Svizzera.',
            'Basic insurance excludes repatriation to Switzerland.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'checklist',
          items: [
            {
              mark: 'question',
              label: localized('Reiseziel', 'Destination', 'Destinazione', 'Destination')[l],
            },
            {
              mark: 'question',
              label: localized('Rücktransport', 'Rapatriement', 'Rimpatrio', 'Repatriation')[l],
            },
            {
              mark: 'question',
              label: localized(
                'Notrufnummer',
                'Numéro d’assistance',
                'Numero di assistenza',
                'Helpline',
              )[l],
            },
          ],
          caption: localized(
            'Prüfen Sie vor der Reise, ob Ihr Zusatz- oder Reisevertrag Hilfe und Rücktransport deckt.',
            'Avant le voyage, vérifiez si votre police couvre l’assistance et le rapatriement.',
            'Prima del viaggio, verifichi se la sua polizza copre assistenza e rimpatrio.',
            'Before travel, check if your travel or supplementary policy covers help and repatriation.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'supplementary-09',
    question: localized(
      'Zahlt eine Zusatzversicherung an Fitness und Prävention?',
      'Une complémentaire participe-t-elle aux frais de fitness et de prévention ?',
      'Una complementare contribuisce alle spese per fitness e prevenzione?',
      'Does a supplementary insurance pay towards fitness and prevention?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            {
              icon: 'fitness',
              label: localized('Fitnessabo', 'Fitness', 'Abbonamento', 'Gym pass')[l],
              mark: 'no',
            },
            {
              icon: 'checkup',
              label: localized('Vorsorge', 'Prévention', 'Prevenzione', 'Prevention')[l],
              mark: 'partly',
            },
          ],
          caption: localized(
            'Die Grundversicherung zahlt für bestimmte Vorsorge.\nEin Fitnessabo deckt sie nicht.',
            'La base ne paie pas l’abonnement au fitness. Elle couvre certains actes de prévention.',
            'La base non paga l’abbonamento in palestra, ma copre alcuni esami di prevenzione.',
            'Basic insurance excludes gym memberships but covers specified medical preventive care.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'checklist',
          items: [
            {
              mark: 'question',
              label: localized(
                'Kurs oder Abo',
                'Cours ou abonnement',
                'Corso o abbonamento',
                'Course or pass',
              )[l],
            },
            {
              mark: 'question',
              label: localized(
                'Anbieter anerkannt?',
                'Prestataire reconnu ?',
                'Centro riconosciuto?',
                'Provider recognised?',
              )[l],
            },
          ],
          caption: localized(
            'Ihr Zusatzvertrag kann einen Beitrag an anerkannte Fitnessabos oder Kurse vorsehen.',
            'La complémentaire peut participer aux frais d’un cours ou d’un fitness reconnu.',
            'La complementare può contribuire ai costi di corsi o palestre riconosciuti.',
            'Your supplementary plan may contribute to a recognised gym membership or course.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'amount',
          text: 'CHF 500',
          icon: 'fitness',
          caption: localized(
            'Beispiel: Abo CHF 500. Angenommen, die Hälfte ist gedeckt, bis CHF 200 im Jahr.',
            'Exemple fictif : abonnement à CHF 500, remboursé à moitié, jusqu’à CHF 200 par an.',
            'Esempio ipotetico: abbonamento di CHF 500, rimborsato a metà, fino a CHF 200 all’anno.',
            'Example: a CHF 500 pass. Suppose the plan pays half, up to CHF 200 a year.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'insurance', label: 'CSS', amount: 'CHF 200' },
            { icon: 'wallet', label: localized('Sie', 'Vous', 'Lei', 'You')[l], amount: 'CHF 300' },
          ],
          caption: localized(
            'Beispiel: Ist der Jahresbeitrag noch verfügbar, zahlt CSS CHF 200 und Sie CHF 300.',
            'Exemple : si le plafond annuel est intact, la CSS paie CHF 200 et vous, CHF 300.',
            'Esempio: se il contributo annuo è ancora disponibile, la CSS paga CHF 200 e lei CHF 300.',
            'Example: with the full allowance left, CSS pays CHF 200 and you pay CHF 300.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'app',
          mark: 'question',
          caption: localized(
            'Prüfen Sie vor dem Kauf in myCSS, ob das Angebot anerkannt ist und wie viel Sie erhalten.',
            'Avant l’achat, vérifiez dans myCSS si l’offre est reconnue et quel montant est prévu.',
            'Prima dell’acquisto, verifichi in myCSS se l’offerta è riconosciuta e quanto viene pagato.',
            'Before paying, check myCSS to see whether the offer is recognised and how much is covered.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'supplementary-10',
    question: localized(
      'Brauche ich vor einer Behandlung oder einem Spitalaufenthalt eine Kostengutsprache?',
      'Me faut-il une garantie de prise en charge avant un traitement ou une hospitalisation ?',
      'Prima di un trattamento o di un ricovero serve una garanzia di assunzione dei costi?',
      'Do I need a cost approval before a treatment or hospital stay?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'approval',
          mark: 'question',
          caption: localized(
            'Bei gewissen geplanten Behandlungen braucht es vorher eine Kostengutsprache der Kasse.',
            'Certains soins planifiés nécessitent au préalable une garantie de prise en charge.',
            'Per alcune cure programmate serve prima una garanzia di assunzione dei costi della cassa.',
            'Some planned treatments need advance approval from the insurer.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'hospital', label: localized('Spital', 'Hôpital', 'Ospedale', 'Hospital')[l] },
            { icon: 'insurance', label: 'CSS' },
          ],
          arrows: true,
          arrowLabels: [localized('Anfrage', 'Demande', 'Richiesta', 'Request')[l]],
          caption: localized(
            'Bei einem geplanten Aufenthalt stellt meist das Spital die Anfrage. Fragen Sie nach.',
            'Pour un séjour planifié, l’hôpital fait généralement la demande. Vérifiez avec lui.',
            'Per un ricovero programmato, di solito è l’ospedale a fare la richiesta. Chieda conferma.',
            'For a planned stay, the hospital usually sends the request. Check that it has done so.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'checklist',
          items: [
            {
              mark: 'question',
              label: localized('Eingriff', 'Intervention', 'Intervento', 'Procedure')[l],
            },
            { mark: 'question', label: localized('Abteilung', 'Division', 'Reparto', 'Ward')[l] },
            {
              mark: 'question',
              label: localized(
                'Eigener Anteil',
                'Part à votre charge',
                'Quota a suo carico',
                'Your share',
              )[l],
            },
          ],
          caption: localized(
            'Lassen Sie sich Eingriff, Abteilung und Ihren Kostenanteil vorab schriftlich bestätigen.',
            'Faites confirmer par écrit l’intervention, la division et la part à votre charge.',
            'Si faccia confermare per iscritto l’intervento, il reparto e la quota a suo carico.',
            'Get written confirmation of the procedure, ward and your share of the cost beforehand.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'wallet',
          mark: 'partly',
          caption: localized(
            'Ohne Kostengutsprache zahlen Sie die Mehrkosten der höheren Abteilung womöglich selbst.',
            'Sans garantie de prise en charge, le surcoût de la division supérieure peut vous revenir.',
            'Senza garanzia, i costi aggiuntivi del reparto superiore potrebbero restare a suo carico.',
            'Without approval, you may have to pay the extra cost of the higher ward yourself.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'medical',
          mark: 'yes',
          caption: localized(
            'Im Notfall sofort Hilfe holen. Warten Sie nicht auf die Kostengutsprache.',
            'En cas d’urgence, faites-vous soigner sans attendre la garantie de prise en charge.',
            'In caso di urgenza, chieda subito aiuto senza attendere la garanzia della cassa.',
            'In an emergency, get help immediately. Do not wait for insurance approval.',
          )[l],
        },
      },
    ],
  },
];
