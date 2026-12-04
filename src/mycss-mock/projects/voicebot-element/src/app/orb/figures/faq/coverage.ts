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
          name: 'warning',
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
            'Meist zahlen Sie Franchise und Selbstbehalt. Mutterschaftsleistungen sind davon befreit.',
            'Franchise et quote-part sont usuelles. Les prestations de maternité en sont exemptes.',
            'Di regola paga franchigia e aliquota percentuale. Le prestazioni di maternità sono esenti.',
            'You usually pay a deductible and a co-payment. Maternity benefits are exempt.',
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
            'Die Grenze für Brillen samt Fassung oder Kontaktlinsen liegt bei CHF 180.67 pro Jahr.',
            'Lunettes avec monture ou lentilles de contact sont couvertes jusqu’à CHF 180.67 par an.',
            'Per occhiali completi di montatura o lenti a contatto il limite è di CHF 180.67 all’anno.',
            'The yearly limit for glasses, including the frame, or contact lenses is CHF 180.67.',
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
          kind: 'checklist',
          items: [
            {
              mark: 'partly',
              label: localized(
                'Schwere Krankheit',
                'Maladie grave',
                'Malattia grave',
                'Serious illness',
              )[l],
            },
          ],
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
          items: [
            {
              icon: 'warning',
              label: localized(
                'Zahnunfall',
                'Accident dentaire',
                'Infortunio dentale',
                'Dental accident',
              )[l],
            },
            { icon: 'insurance', label: 'CSS' },
          ],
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
            { icon: 'insurance', label: 'CSS' },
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
          kind: 'timeline',
          points: ['1–9', '10–18', '19–27', '28–36', '37+'],
          highlight: 4,
          caption: localized(
            'Für jede weitere Serie bis zur 36. Sitzung braucht es eine neue Verordnung.',
            'Jusqu’à la 36e séance, chaque nouvelle série nécessite une nouvelle prescription.',
            'Fino alla 36ª seduta, ogni nuova serie richiede una nuova prescrizione.',
            'Up to session 36, each new series requires a new prescription.',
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
            {
              icon: 'clipboard',
              label: localized('Prüfung', 'Examen', 'Esame', 'Review')[l],
            },
            { icon: 'insurance', label: 'CSS' },
          ],
          caption: localized(
            'Ab Sitzung 37 prüft der Vertrauensarzt den ärztlichen Bericht. Die Kasse entscheidet.',
            'Dès la 37e séance, le médecin-conseil examine le rapport médical. La caisse décide.',
            'Dalla 37ª seduta il medico di fiducia valuta il rapporto medico. La cassa decide.',
            'From session 37, the medical adviser reviews the doctor’s report. The insurer decides.',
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
              label: localized('Anordnung', 'Ordonnance', 'Prescrizione', 'Prescription')[l],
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
          span: [0, 1],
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
            { icon: 'insurance', label: 'CSS' },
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
          kind: 'checklist',
          items: [
            {
              mark: 'no',
              label: localized(
                'Ohne Rezept',
                'Sans ordonnance',
                'Senza ricetta',
                'No prescription',
              )[l],
            },
            {
              mark: 'no',
              label: localized('Nicht auf der Liste', 'Hors liste', 'Fuori elenco', 'Off the list')[
                l
              ],
            },
          ],
          caption: localized(
            'Ohne Rezept oder bei einem Medikament ausserhalb der Liste zahlen Sie meist selbst.',
            'Sans ordonnance ou pour un médicament hors liste, vous payez en général vous-même.',
            'Senza ricetta o se il farmaco non è nell’elenco, di regola paga di tasca propria.',
            'You usually pay yourself if you have no prescription or the medicine is off the list.',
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
            { icon: 'insurance', label: 'CSS' },
          ],
          caption: localized(
            'In Ausnahmefällen kann die Arztpraxis vorab eine Kostengutsprache der Kasse einholen.',
            'Dans certains cas exceptionnels, le médecin peut demander l’accord préalable de la caisse.',
            'In casi eccezionali il medico può chiedere in anticipo una garanzia alla cassa.',
            'In exceptional cases, the doctor can ask the insurer to approve cover in advance.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'bars',
          bars: [
            {
              value: 10,
              valueLabel: '10 %',
              label: localized('Üblich', 'Usuelle', 'Ordinaria', 'Standard')[l],
            },
            {
              value: 40,
              valueLabel: '40 %',
              label: localized('Erhöht', 'Majorée', 'Maggiorata', 'Higher')[l],
            },
          ],
          highlight: 1,
          caption: localized(
            'Ist das Generikum günstiger, sind beim Original laut Liste 40 % Selbstbehalt möglich.',
            'Si un générique coûte moins cher, la liste signale les originaux à 40 % de quote-part.',
            'Se un generico costa meno, l’elenco indica gli originali con aliquota del 40 %.',
            'When a cheaper generic exists, an original flagged on the list carries a 40% co-payment.',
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
            'Ist ein Original aus medizinischen Gründen nötig, bleiben es mit ärztlichem Nachweis 10 %.',
            'Si l’original est nécessaire pour un motif médical documenté, la quote-part reste de 10 %.',
            'Se l’originale è necessario per motivi medici documentati, l’aliquota resta del 10 %.',
            'If the original is needed for documented medical reasons, the co-payment stays at 10%.',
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
          kind: 'checklist',
          items: [
            {
              mark: 'no',
              label: localized('Franchise', 'Franchise', 'Franchigia', 'Deductible')[l],
            },
            {
              mark: 'yes',
              label: localized(
                '10 % Selbstbehalt',
                'Quote-part de 10 %',
                'Aliquota del 10 %',
                '10% co-payment',
              )[l],
            },
          ],
          caption: localized(
            'Seit 2026 entfällt bei gedeckten Impfungen die Franchise. Meist bleiben 10 % Selbstbehalt.',
            'Depuis 2026, ces vaccins sont exempts de franchise. La quote-part est en général de 10 %.',
            'Dal 2026 niente franchigia. Di regola resta l’aliquota percentuale del 10 %.',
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
                'Check-up ohne Anlass',
                'Bilan sur demande',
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
            'Fünf Methoden sind gedeckt, wenn die Ärztin oder der Arzt dafür qualifiziert ist.',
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
            'Elles comprennent l’acupuncture, la phytothérapie et l’homéopathie classique.',
            'Tra i metodi figurano agopuntura, fitoterapia e omeopatia classica.',
            'They include acupuncture, herbal medicine and classical homeopathy.',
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
          kind: 'split',
          parts: [
            { value: 500, label: 'CHF 500' },
            { value: 700, label: 'CHF 700' },
          ],
          highlight: 1,
          caption: localized(
            'Die Jahresgrenze liegt bei CHF 500. Von dieser Rechnung zahlen Sie CHF 700 selbst.',
            'Le plafond annuel est de CHF 500. Sur cette facture, CHF 700 restent à votre charge.',
            'Il limite annuo è di CHF 500. Di questa fattura, CHF 700 sono a suo carico.',
            'The annual cap is CHF 500. The remaining CHF 700 of this bill is yours to pay.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'split',
          parts: [
            { value: 500, label: 'CHF 500' },
            { value: 700, label: 'CHF 700' },
          ],
          highlight: 0,
          caption: localized(
            'Auf den anrechenbaren CHF 500 fallen zusätzlich Franchise und Selbstbehalt an.',
            'La franchise et la quote-part s’appliquent aussi aux CHF 500 pris en compte.',
            'Sui CHF 500 riconosciuti si applicano anche la franchigia e l’aliquota percentuale.',
            'The deductible and co-payment also apply to the eligible CHF 500.',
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
            'En Suisse, le sauvetage en cas de péril est couvert à 50 %, jusqu’à CHF 5’000 par an.',
            'In Svizzera il soccorso per grave pericolo è coperto al 50%, fino a CHF 5’000 all’anno.',
            'For rescue from serious danger in Switzerland, the limit is 50%, up to CHF 5’000 a year.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            {
              icon: 'warning',
              label: localized(
                'Unfall (UVG)',
                'Accident (LAA)',
                'Infortunio (LAINF)',
                'Accident cover',
              )[l],
            },
            {
              icon: 'extra',
              label: localized('Zusatzschutz', 'Complémentaire', 'Complementare', 'Extra cover')[l],
            },
          ],
          caption: localized(
            'Bei UVG-Deckung zahlt die Unfallversicherung. Sonst kann Zusatzschutz Restkosten decken.',
            'Si la LAA s’applique, elle couvre le transport. Sinon, une complémentaire peut contribuer.',
            'Con la LAINF paga l’assicurazione infortuni. Altrimenti può contribuire la complementare.',
            'Accident insurance pays for covered accidents. Otherwise, a supplementary policy may help.',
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
                'Alltagsbrille ab 18',
                'Lunettes usuelles dès 18 ans',
                'Occhiali usuali dai 18 anni',
                'Routine glasses from 18',
              )[l],
            },
            {
              mark: 'no',
              label: localized(
                'Reiner Schönheitseingriff',
                'Chirurgie esthétique',
                'Chirurgia solo estetica',
                'Purely cosmetic surgery',
              )[l],
            },
            {
              mark: 'no',
              label: localized(
                'Reiseimpfung',
                'Vaccin de voyage',
                'Vaccino da viaggio',
                'Travel-only vaccine',
              )[l],
            },
          ],
          caption: localized(
            'Diese Kosten tragen Sie meist selbst. Für Brillen gibt es medizinische Ausnahmen.',
            'Ces frais sont en général à votre charge. Certains troubles de la vue font exception.',
            'Questi costi sono di solito a suo carico. Per gli occhiali esistono eccezioni mediche.',
            'You usually pay for these yourself. Medical exceptions apply to glasses.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'layers',
          layers: [
            localized('Allgemein', 'Commune', 'Comune', 'General ward')[l],
            localized('Halbprivat', 'Semi-privée', 'Semiprivato', 'Semi-private')[l],
            localized('Privat', 'Privée', 'Privato', 'Private')[l],
          ],
          highlight: 0,
          caption: localized(
            'Halbprivat oder privat kostet extra. Je nach Vertrag zahlt die Zusatzversicherung.',
            'Vous payez le supplément en privé ou semi-privé si votre complémentaire ne le couvre pas.',
            'Paga il supplemento per il reparto privato o semiprivato se la complementare non lo copre.',
            'You pay extra for semi-private or private care unless your supplementary policy covers it.',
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
