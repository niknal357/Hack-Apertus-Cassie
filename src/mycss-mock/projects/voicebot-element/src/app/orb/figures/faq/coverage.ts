import { type FaqEntry, localized } from './types';

export const coverage: FaqEntry[] = [
  {
    id: 'coverage-01',
    question: localized(
      'Was deckt die Grundversicherung?',
      'Que couvre l’assurance de base ?',
      'Cosa copre l’assicurazione di base?',
      'What does basic insurance cover?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'insurance',
          mark: 'yes',
          caption: localized(
            'Bei jeder Krankenkasse deckt die Grundversicherung dieselben gesetzlichen Leistungen.',
            'Toutes les caisses couvrent les mêmes prestations légales dans l’assurance de base.',
            'Ogni cassa malati copre le stesse prestazioni di legge nell’assicurazione di base.',
            'Every basic insurer covers the same benefits set by law.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'doctor', label: localized('Praxis', 'Cabinet', 'Studio', 'Doctor')[l] },
            { icon: 'hospital', label: localized('Spital', 'Hôpital', 'Ospedale', 'Hospital')[l] },
            {
              icon: 'family',
              label: localized('Mutterschaft', 'Maternité', 'Maternità', 'Maternity')[l],
            },
          ],
          caption: localized(
            'Dazu gehören etwa Arztbesuche bei Krankheit, Spitalbehandlungen und Mutterschaft.',
            'Cela inclut les consultations en cas de maladie, les soins hospitaliers et la maternité.',
            'Sono coperte le visite per malattia, le cure ospedaliere e le prestazioni di maternità.',
            'Benefits include doctor visits for illness, hospital treatment and maternity care.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'accident',
          mark: 'partly',
          caption: localized(
            'Bei einem Unfall springt die Grundversicherung ein, wenn keine Unfallversicherung zahlt.',
            'En cas d’accident, la caisse intervient si aucune assurance-accidents ne prend le relais.',
            'In caso di infortunio interviene la cassa se nessuna assicurazione infortuni paga.',
            'For an accident, basic insurance steps in if no accident insurer covers it.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [{ icon: 'bill' }, { icon: 'wallet', mark: 'partly' }],
          arrows: true,
          caption: localized(
            'Bei gedeckten Behandlungen zahlen Sie meist Franchise und Selbstbehalt.',
            'Pour les soins couverts, vous payez généralement la franchise et la quote-part.',
            'Per le cure coperte paga di solito la franchigia e l’aliquota percentuale.',
            'You usually pay the deductible and a co-payment towards covered treatment.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'coverage-02',
    question: localized(
      'Werden Brillen und Kontaktlinsen bezahlt?',
      'Les lunettes et les lentilles de contact sont-elles remboursées ?',
      'Occhiali e lenti a contatto sono coperti?',
      'Are glasses and contact lenses covered?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'eye', label: localized('Augenarzt', 'Ophtalmo', 'Oculista', 'Eye doctor')[l] },
            {
              icon: 'document',
              label: localized('Rezept', 'Ordonnance', 'Ricetta', 'Prescription')[l],
            },
          ],
          arrows: true,
          caption: localized(
            'Unter 18 braucht es für Brille oder Kontaktlinsen jedes Jahr ein augenärztliches Rezept.',
            'Avant 18 ans, il faut chaque année une ordonnance de l’ophtalmologue.',
            'Prima dei 18 anni serve ogni anno una prescrizione dell’oculista.',
            'Under 18, you need a new prescription from an ophthalmologist each year.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'amount',
          icon: 'glasses',
          text: 'CHF 180.67',
          caption: localized(
            'Für Brille oder Kontaktlinsen gilt dann ein Höchstbetrag von CHF 180.67 pro Jahr.',
            'Les lunettes ou lentilles sont alors couvertes jusqu’à CHF 180.67 par an.',
            'In tal caso il limite per occhiali o lenti a contatto è di CHF 180.67 all’anno.',
            'The annual limit for glasses or contact lenses is then CHF 180.67.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'eye',
          mark: 'partly',
          caption: localized(
            'Ab 18 gibt es Beiträge nur in Sonderfällen, etwa bei Sehänderungen durch eine Krankheit.',
            'Dès 18 ans, seuls certains cas sont couverts, par exemple si une maladie modifie la vue.',
            'Dai 18 anni c’è un contributo solo in casi particolari, come un calo visivo da malattia.',
            'From age 18, cover is limited to cases such as a change in vision caused by illness.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'coverage-03',
    question: localized(
      'Sind Zahnbehandlungen gedeckt?',
      'Les soins dentaires sont-ils couverts ?',
      'Le cure dentarie sono coperte?',
      'Is the dentist covered?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'checklist',
          items: [
            {
              mark: 'no',
              label: localized('Zahnreinigung', 'Détartrage', 'Pulizia dentale', 'Cleaning')[l],
            },
            {
              mark: 'no',
              label: localized('Kariesfüllung', 'Soin de carie', 'Otturazione', 'Cavity filling')[
                l
              ],
            },
          ],
          caption: localized(
            'Die Zahnreinigung und das Füllen von Karies zahlen Sie in der Regel selbst.',
            'En général, le détartrage et le traitement d’une carie sont à votre charge.',
            'Di regola paga di tasca propria la pulizia dei denti e la cura della carie.',
            'You normally pay for dental cleaning and fillings yourself.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'medical',
          mark: 'partly',
          caption: localized(
            'Bei bestimmten schweren Krankheiten kann die nötige Zahnbehandlung gedeckt sein.',
            'Certaines maladies graves donnent droit aux soins dentaires qu’elles rendent nécessaires.',
            'Determinate malattie gravi danno diritto alle cure dentarie che rendono necessarie.',
            'Necessary dental treatment can be covered for certain serious diseases.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          arrows: true,
          items: [{ icon: 'accident' }, { icon: 'insurance' }],
          caption: localized(
            'Nach einem Zahnunfall zahlt die Grundversicherung, wenn keine Unfallversicherung leistet.',
            'Après un accident dentaire, la caisse intervient si aucune assurance-accidents ne paie.',
            'Per un infortunio dentale la cassa interviene se nessuna assicurazione infortuni paga.',
            'Basic insurance covers dental injuries from an accident if no accident insurer pays.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'document', label: localized('Offerte', 'Devis', 'Preventivo', 'Estimate')[l] },
            { icon: 'insurance', label: localized('Kasse', 'Caisse', 'Cassa', 'Insurer')[l] },
          ],
          caption: localized(
            'Bei geplanten Eingriffen kann die Kasse den Kostenvoranschlag vorab prüfen.',
            'Pour un soin prévu, envoyez le devis à votre caisse pour vérifier la prise en charge.',
            'Per una cura programmata, invii il preventivo alla cassa per verificare la copertura.',
            'For planned treatment, send the estimate to your insurer to check cover in advance.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'coverage-04',
    question: localized(
      'Ist Physiotherapie gedeckt?',
      'La physiothérapie est-elle couverte ?',
      'La fisioterapia è coperta?',
      'Is physiotherapy covered?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            {
              icon: 'document',
              label: localized('Verordnung', 'Ordonnance', 'Prescrizione', 'Prescription')[l],
            },
            { icon: 'body', label: localized('Physio', 'Physio', 'Fisioterapia', 'Physio')[l] },
          ],
          caption: localized(
            'Gedeckt ist ärztlich verordnete Physiotherapie bei einer zugelassenen Fachperson.',
            'La physiothérapie est couverte sur prescription médicale chez un physiothérapeute admis.',
            'La fisioterapia è coperta su prescrizione medica presso un fisioterapista autorizzato.',
            'Basic insurance covers prescribed physiotherapy with an approved physiotherapist.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'units',
          icon: 'person',
          total: 9,
          active: 9,
          caption: localized(
            'Eine Verordnung umfasst bis zu neun Sitzungen.',
            'Une prescription couvre jusqu’à neuf séances.',
            'Una prescrizione copre fino a nove sedute.',
            'One prescription covers up to nine sessions.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'timeline',
          points: [
            localized('Woche 0', 'Sem. 0', 'Sett. 0', 'Week 0')[l],
            localized('Woche 5', 'Sem. 5', 'Sett. 5', 'Week 5')[l],
          ],
          span: [0, 1],
          caption: localized(
            'Die erste Sitzung muss innert fünf Wochen nach der Verordnung stattfinden.',
            'La première séance doit avoir lieu dans les cinq semaines qui suivent la prescription.',
            'La prima seduta deve svolgersi entro cinque settimane dalla prescrizione.',
            'The first session must take place within five weeks of the prescription.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'document',
          mark: 'yes',
          caption: localized(
            'Sind weitere Sitzungen nötig, braucht es eine neue ärztliche Verordnung.',
            'Si d’autres séances sont nécessaires, il faut une nouvelle prescription médicale.',
            'Se occorrono altre sedute serve una nuova prescrizione medica.',
            'If more sessions are needed, your doctor must issue a new prescription.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'coverage-05',
    question: localized(
      'Ist Psychotherapie gedeckt?',
      'La psychothérapie est-elle couverte ?',
      'La psicoterapia è coperta?',
      'Is psychotherapy covered?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'doctor',
          mark: 'yes',
          caption: localized(
            'Ärztliche Psychotherapie gehört zu den Leistungen der Grundversicherung.',
            'L’assurance de base couvre la psychothérapie pratiquée par un médecin.',
            'L’assicurazione di base copre la psicoterapia praticata da un medico.',
            'Basic insurance covers psychotherapy provided by a qualified doctor.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            {
              icon: 'document',
              label: localized('Verordnung', 'Ordonnance', 'Prescrizione', 'Prescription')[l],
            },
            { icon: 'chat', label: localized('Therapie', 'Thérapie', 'Terapia', 'Therapy')[l] },
          ],
          caption: localized(
            'Bei zugelassenen psychologischen Fachpersonen braucht es eine ärztliche Anordnung.',
            'Chez un psychologue-psychothérapeute admis, une prescription médicale est nécessaire.',
            'Per uno psicologo psicoterapeuta autorizzato serve una prescrizione medica.',
            'For therapy with an approved psychologist, you need a medical prescription.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'timeline',
          points: ['1–15', '16–30'],
          highlight: 1,
          caption: localized(
            'Eine reguläre Anordnung deckt bis zu 15 Sitzungen, eine zweite bis zu 15 weitere.',
            'Une prescription ordinaire couvre jusqu’à 15 séances, une seconde jusqu’à 15 de plus.',
            'Una prescrizione ordinaria copre fino a 15 sedute, una seconda fino ad altre 15.',
            'A standard prescription covers up to 15 sessions. A second can cover up to 15 more.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'doctor', label: localized('Bericht', 'Rapport', 'Rapporto', 'Report')[l] },
            { icon: 'insurance', label: localized('Zusage', 'Accord', 'Garanzia', 'Approval')[l] },
          ],
          caption: localized(
            'Nach 30 Sitzungen braucht es für die Fortsetzung die Kostengutsprache der Kasse.',
            'Au-delà de 30 séances, la caisse doit donner son accord pour poursuivre le traitement.',
            'Dopo 30 sedute occorre la garanzia della cassa per proseguire la terapia.',
            'Beyond 30 sessions, the insurer must approve further treatment.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'coverage-06',
    question: localized(
      'Werden Medikamente bezahlt?',
      'Les médicaments sont-ils remboursés ?',
      'I medicinali sono coperti?',
      'Are medicines covered?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'doctor', label: localized('Praxis', 'Cabinet', 'Studio', 'Doctor')[l] },
            {
              icon: 'document',
              label: localized('Rezept', 'Ordonnance', 'Ricetta', 'Prescription')[l],
            },
            {
              icon: 'pharmacy',
              label: localized('Apotheke', 'Pharmacie', 'Farmacia', 'Pharmacy')[l],
            },
          ],
          caption: localized(
            'Ärztlich verschriebene Medikamente der Spezialitätenliste sind in der Regel gedeckt.',
            'Sur ordonnance, les médicaments de la liste des spécialités sont généralement couverts.',
            'I farmaci prescritti che figurano nell’elenco delle specialità sono di regola coperti.',
            'A prescribed medicine on the federal Specialities List is usually covered.',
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
              label: localized('Auf der Liste', 'Sur la liste', 'Nell’elenco', 'On the list')[l],
            },
            {
              mark: 'yes',
              label: localized('Anwendung gedeckt', 'Usage couvert', 'Uso coperto', 'Covered use')[
                l
              ],
            },
          ],
          caption: localized(
            'Die Liste kann die Vergütung auf bestimmte Krankheiten oder Anwendungen beschränken.',
            'La liste peut limiter le remboursement à certaines maladies ou utilisations.',
            'L’elenco può limitare il rimborso a determinate malattie o a determinati usi.',
            'The list can restrict reimbursement to certain conditions or uses.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'doctor', label: localized('Gesuch', 'Demande', 'Richiesta', 'Request')[l] },
            { icon: 'insurance', label: localized('Prüfung', 'Examen', 'Verifica', 'Review')[l] },
          ],
          caption: localized(
            'In Ausnahmefällen kann die Arztpraxis vorab eine Kostengutsprache der Kasse einholen.',
            'Dans certains cas exceptionnels, le médecin peut demander l’accord préalable de la caisse.',
            'In casi eccezionali il medico può chiedere in anticipo una garanzia alla cassa.',
            'In exceptional cases, the doctor can ask the insurer to approve cover in advance.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'coverage-07',
    question: localized(
      'Sind Impfungen und Vorsorgeuntersuchungen gedeckt?',
      'Les vaccins et les bilans de santé sont-ils couverts ?',
      'Le vaccinazioni e i controlli preventivi sono coperti?',
      'Are vaccinations and check-ups covered?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'protection',
          mark: 'partly',
          caption: localized(
            'Die Kasse deckt bestimmte ärztliche Impfungen, etwa gegen Masern gemäss Impfplan.',
            'La vaccination contre la rougeole chez le médecin est couverte selon le plan vaccinal.',
            'La cassa copre, tra gli altri, il vaccino contro il morbillo secondo il piano vaccinale.',
            'Some vaccines given by a doctor are covered, including measles under the vaccine schedule.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'amount',
          icon: 'wallet',
          text: '10%',
          caption: localized(
            'Seit 2026 entfällt bei gedeckten Impfungen die Franchise. Meist bleiben 10 % Selbstbehalt.',
            'Depuis 2026, ces vaccins sont exempts de franchise. La quote-part est en général de 10 %.',
            'Dal 2026 su questi vaccini non si paga la franchigia. Di regola il 10% resta a suo carico.',
            'From 2026, covered vaccinations are deductible-free. A 10% co-payment usually applies.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'travel',
          mark: 'no',
          caption: localized(
            'Impfungen, die nur wegen einer Reise nötig sind, bezahlen Sie selbst.',
            'Les vaccins nécessaires uniquement pour un voyage sont à votre charge.',
            'I vaccini necessari soltanto per un viaggio sono a suo carico.',
            'You pay for vaccines needed solely for travel.',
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
                'Kindervorsorge',
                'Suivi de l’enfant',
                'Visite pediatriche',
                'Child check-ups',
              )[l],
            },
            {
              mark: 'no',
              label: localized(
                'Pauschal-Check-up',
                'Bilan général libre',
                'Check-up su richiesta',
                'Elective full check-up',
              )[l],
            },
          ],
          caption: localized(
            'Gedeckt sind bestimmte Kontrollen, etwa acht Vorsorgeuntersuchungen vor dem Schulalter.',
            'La caisse couvre certains contrôles, dont huit examens de suivi avant l’âge scolaire.',
            'Sono coperti controlli specifici, tra cui otto visite preventive in età prescolare.',
            'Specified check-ups are covered, including eight child health checks before school age.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'coverage-08',
    question: localized(
      'Ist Komplementärmedizin gedeckt?',
      'Les médecines complémentaires sont-elles couvertes ?',
      'La medicina complementare è coperta?',
      'Is complementary medicine covered?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'doctor',
          mark: 'yes',
          caption: localized(
            'Fünf Methoden sind gedeckt, wenn der Arzt für die jeweilige Methode qualifiziert ist.',
            'Cinq méthodes sont couvertes si le médecin a la formation reconnue pour la méthode.',
            'Sono coperti cinque metodi se il medico ha la formazione riconosciuta per quel metodo.',
            'Five methods are covered when the doctor holds the qualification for that method.',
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
              label: localized('Akupunktur', 'Acupuncture', 'Agopuntura', 'Acupuncture')[l],
            },
            {
              mark: 'yes',
              label: localized('Phytotherapie', 'Phytothérapie', 'Fitoterapia', 'Herbal medicine')[
                l
              ],
            },
            {
              mark: 'yes',
              label: localized(
                'Klassische Homöopathie',
                'Homéopathie classique',
                'Omeopatia classica',
                'Classical homeopathy',
              )[l],
            },
          ],
          caption: localized(
            'Dazu zählen Akupunktur, Phytotherapie und klassische Homöopathie.',
            'Il s’agit de l’acupuncture, de la phytothérapie et de l’homéopathie classique.',
            'Tra i metodi figurano agopuntura, fitoterapia e omeopatia classica.',
            'Three are acupuncture, herbal medicine and classical homeopathy.',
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
                'Anthroposophische Medizin',
                'Médecine anthroposophique',
                'Medicina antroposofica',
                'Anthroposophic medicine',
              )[l],
            },
            {
              mark: 'yes',
              label: localized(
                'TCM-Arzneimitteltherapie',
                'Pharmacothérapie MTC',
                'Farmacoterapia MTC',
                'Chinese medicinal therapy',
              )[l],
            },
          ],
          caption: localized(
            'Hinzu kommen anthroposophische Medizin und traditionelle chinesische Arzneimitteltherapie.',
            'S’y ajoutent la médecine anthroposophique et la pharmacothérapie de la médecine chinoise.',
            'Si aggiungono la medicina antroposofica e la farmacoterapia tradizionale cinese.',
            'The other two are anthroposophic medicine and traditional Chinese medicinal therapy.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'layers',
          layers: [
            localized('Grundversicherung', 'Base', 'Base', 'Basic')[l],
            localized('Zusatzversicherung', 'Complémentaire', 'Complementare', 'Supplementary')[l],
          ],
          highlight: 1,
          caption: localized(
            'Für nichtärztliche Behandlungen kommt je nach Vertrag eine Zusatzversicherung infrage.',
            'Si le thérapeute n’est pas médecin, une complémentaire peut payer selon le contrat.',
            'Per un terapista non medico, una complementare può contribuire secondo il contratto.',
            'For treatment by someone other than a doctor, supplementary cover depends on the contract.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'coverage-09',
    question: localized(
      'Wird ein Ambulanztransport bezahlt?',
      'Le transport en ambulance est-il couvert ?',
      'Il trasporto in ambulanza è coperto?',
      'Is an ambulance covered?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'donut',
          parts: [{ value: 1 }, { value: 1 }],
          centre: '50%',
          highlight: 0,
          caption: localized(
            'Bei medizinisch nötigen Ambulanzfahrten zur Behandlung sind 50 % der Kosten anrechenbar.',
            'Pour un trajet en ambulance médicalement nécessaire, 50 % des frais sont pris en compte.',
            'Per un trasporto in ambulanza necessario per motivi medici si considera il 50% dei costi.',
            'For a medically necessary ambulance journey to treatment, half the bill is eligible.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'split',
          parts: [
            { value: 600, label: 'CHF 600' },
            { value: 600, label: 'CHF 600' },
          ],
          highlight: 0,
          caption: localized(
            'Beispiel für die erste Fahrt im Jahr. Die Rechnung ist CHF 1’200, die Hälfte CHF 600.',
            'Exemple du premier trajet de l’année. La moitié de CHF 1’200 s’élève à CHF 600.',
            'Esempio per il primo trasporto dell’anno. La metà di una fattura di CHF 1’200 è CHF 600.',
            'Example for the first trip of the year. Half of a CHF 1’200 bill is CHF 600.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'meter',
          value: 500,
          max: 500,
          centre: 'CHF 500',
          caption: localized(
            'Es zählen höchstens CHF 500 im Jahr, noch vor Abzug von Franchise und Selbstbehalt.',
            'Le plafond annuel est de CHF 500 avant déduction de la franchise et de la quote-part.',
            'Il limite annuo è di CHF 500 prima di dedurre franchigia e aliquota percentuale.',
            'The yearly cap limits this to CHF 500 before the deductible and co-payment.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'amount',
          icon: 'medical',
          text: 'CHF 5’000',
          caption: localized(
            'Für Rettungen aus akuter Gefahr in der Schweiz gelten 50 %, höchstens CHF 5’000 pro Jahr.',
            'En Suisse, le sauvetage en cas de danger grave est couvert à 50 %, jusqu’à CHF 5’000/an.',
            'In Svizzera il soccorso in caso di grave pericolo è coperto al 50%, fino a CHF 5’000/anno.',
            'For rescue from serious danger in Switzerland, the limit is 50%, up to CHF 5’000 a year.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'coverage-10',
    question: localized(
      'Was deckt die Grundversicherung nicht?',
      'Que ne couvre pas l’assurance de base ?',
      'Cosa non copre l’assicurazione di base?',
      'What does basic insurance not cover?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'checklist',
          items: [
            {
              mark: 'no',
              label: localized('Zahnreinigung', 'Détartrage', 'Pulizia dentale', 'Dental cleaning')[
                l
              ],
            },
            {
              mark: 'no',
              label: localized(
                'Reiseimpfung',
                'Vaccin de voyage',
                'Vaccino da viaggio',
                'Travel vaccine',
              )[l],
            },
          ],
          caption: localized(
            'Die Zahnreinigung und Impfungen nur für eine Reise bezahlen Sie in der Regel selbst.',
            'Le détartrage et les vaccins uniquement liés à un voyage sont en général à votre charge.',
            'Di solito sono a suo carico la pulizia dentale e i vaccini necessari solo per viaggiare.',
            'You generally pay for dental cleaning and travel-only vaccinations yourself.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'layers',
          layers: [
            localized('Allgemein', 'Commune', 'Comune', 'General ward')[l],
            localized('Privat', 'Privée', 'Privato', 'Private ward')[l],
          ],
          highlight: 0,
          caption: localized(
            'Im Listenspital deckt die Grundversicherung die allgemeine Abteilung.',
            'Dans un hôpital répertorié, l’assurance de base couvre la division commune.',
            'In un ospedale nell’elenco cantonale, l’assicurazione di base copre il reparto comune.',
            'In a listed hospital, basic insurance covers the general ward.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'layers',
          layers: [
            localized('Allgemein', 'Commune', 'Comune', 'General ward')[l],
            localized('Privat', 'Privée', 'Privato', 'Private ward')[l],
          ],
          highlight: 1,
          caption: localized(
            'Den Aufpreis zahlen Sie selbst, sofern Ihre Zusatzversicherung ihn nicht übernimmt.',
            'Le supplément pour la division privée est à votre charge, sauf couverture complémentaire.',
            'Il supplemento per il reparto privato è a suo carico, salvo copertura complementare.',
            'You pay the private ward surcharge unless your supplementary policy covers it.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'document', label: localized('Offerte', 'Devis', 'Preventivo', 'Estimate')[l] },
            { icon: 'chat', label: localized('Beratung', 'Conseil', 'Consulenza', 'Support')[l] },
          ],
          caption: localized(
            'Der Kundendienst kann mit einem Kostenvoranschlag vorab prüfen, was Ihre Police deckt.',
            'Avant les soins, le service clientèle peut vérifier votre couverture à partir du devis.',
            'Prima della cura, il servizio clienti può verificare la copertura in base al preventivo.',
            'Before treatment, customer service can check an estimate against your policy.',
          )[l],
        },
      },
    ],
  },
];
