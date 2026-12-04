import { type ExampleLocale, type FaqEntry, type StoryStep, localized } from './types';

function endOfWorkCover(l: ExampleLocale): StoryStep {
  return {
    seconds: 6,
    cue: {
      kind: 'timeline',
      points: [
        localized('Lohn endet', 'Fin du droit', 'Fine paga', 'Pay ends')[l],
        localized('+31 Tage', '+31 jours', '+31 giorni', '+31 days')[l],
      ],
      span: [0, 1],
      caption: localized(
        'Freizeitschutz vom Betrieb: 31 Tage ab Ende des Anspruchs auf mindestens halben Lohn.',
        'L’employeur couvre les loisirs 31 jours après la fin du droit à au moins un demi-salaire.',
        'Il datore copre il tempo libero per 31 giorni dalla fine del diritto ad almeno metà paga.',
        'Off-duty cover through work ends 31 days after entitlement to at least half your pay ends.',
      )[l],
    },
  };
}

function reportEndOfCover(l: ExampleLocale): StoryStep {
  return {
    seconds: 6,
    cue: {
      kind: 'row',
      items: [
        {
          icon: 'notice',
          label: localized('Ende melden', 'Annoncer', 'Segnalare', 'Report end')[l],
        },
        { icon: 'insurance', label: 'CSS' },
      ],
      arrows: true,
      caption: localized(
        'Melden Sie der Kasse das Ende. Ohne Ersatz deckt sie Unfälle wieder, die Prämie steigt.',
        'Sans relais, avisez la caisse. Elle couvre à nouveau les accidents et la prime augmente.',
        'Senza altra copertura, avvisi la cassa. Copre di nuovo gli infortuni e il premio sale.',
        'No other cover? Tell your health insurer. Its accident cover resumes at a higher premium.',
      )[l],
    },
  };
}

export const life: FaqEntry[] = [
  {
    id: 'life-01',
    question: localized(
      'Ich bin schwanger. Was zahlt meine Versicherung?',
      'Je suis enceinte. Que prend en charge mon assurance ?',
      'Sono incinta. Cosa paga la mia assicurazione?',
      'I am pregnant: what does my insurance pay?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            {
              icon: 'checkup',
              label: localized('Kontrollen', 'Contrôles', 'Controlli', 'Check-ups')[l],
            },
            { icon: 'hospital', label: localized('Geburt', 'Naissance', 'Nascita', 'Birth')[l] },
          ],
          caption: localized(
            'Die Grundversicherung deckt die vorgesehenen Schwangerschaftskontrollen und die Geburt.',
            'L’assurance de base couvre les contrôles de grossesse prévus et l’accouchement.',
            'L’assicurazione di base copre i controlli di gravidanza previsti e il parto.',
            'Basic insurance covers the scheduled antenatal checks and childbirth.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'amount',
          icon: 'wallet',
          text: 'CHF 0',
          caption: localized(
            'Auf diesen Leistungen zahlen Sie von Anfang an weder Franchise noch Selbstbehalt.',
            'Dès le début, ces prestations sont exemptes de franchise et de quote-part.',
            'Fin dall’inizio, per queste prestazioni non paga né franchigia né aliquota percentuale.',
            'You pay no deductible or co-payment for these services, even in early pregnancy.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'timeline',
          points: [
            localized('Beginn', 'Début', 'Inizio', 'Start')[l],
            localized('Woche 13', 'Sem. 13', 'Sett. 13', 'Week 13')[l],
            localized('Geburt', 'Jour J', 'Nascita', 'Birth')[l],
            localized('+8 Wo.', '+8 sem.', '+8 sett.', '+8 weeks')[l],
          ],
          span: [1, 3],
          caption: localized(
            '2026 gilt das bei Krankheit ab der 13. Schwangerschaftswoche bis 8 Wochen nach der Geburt.',
            'En 2026, cela vaut en cas de maladie de la 13e semaine à 8 semaines après la naissance.',
            'Nel 2026 vale anche per le cure di malattia dalla 13ª settimana a 8 settimane dal parto.',
            'In 2026, illness care is also exempt from week 13 until 8 weeks after birth.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'timeline',
          points: [
            localized('Beginn', 'Début', 'Inizio', 'Start')[l],
            localized('Woche 13', 'Sem. 13', 'Sett. 13', 'Week 13')[l],
            localized('Geburt', 'Jour J', 'Nascita', 'Birth')[l],
            localized('+8 Wo.', '+8 sem.', '+8 sett.', '+8 weeks')[l],
          ],
          span: [0, 3],
          caption: localized(
            'Ab 1.1.2027 gilt dies bei Krankheit ab Schwangerschaftsbeginn bis 8 Wochen nach Geburt.',
            'Dès le 1.1.2027, pour la maladie : du début de grossesse à 8 semaines après la naissance.',
            'Dal 1.1.2027 vale per malattia dall’inizio della gravidanza a 8 settimane dal parto.',
            'From 1 Jan 2027, this covers illness from the start of pregnancy to 8 weeks after birth.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            {
              icon: 'doctor',
              label: localized('Hebamme', 'Sage-femme', 'Levatrice', 'Midwife')[l],
            },
            { icon: 'insurance', label: 'CSS' },
          ],
          arrows: true,
          caption: localized(
            'Ab 2027 kann auch die Hebamme der Kasse den Schwangerschaftsbeginn bestätigen.',
            'Dès 2027, la sage-femme peut aussi attester le début de la grossesse auprès de la caisse.',
            'Dal 2027 anche la levatrice può attestare alla cassa la data di inizio della gravidanza.',
            'From 2027, either your doctor or your midwife can confirm the start date to your insurer.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'amount',
          icon: 'education',
          text: 'CHF 150',
          caption: localized(
            'Die Kasse zahlt CHF 150 an den Geburtsvorbereitungskurs einer Hebamme.',
            'La caisse verse CHF 150 pour un cours de préparation à la naissance avec une sage-femme.',
            'La cassa contribuisce con CHF 150 a un corso di preparazione al parto con una levatrice.',
            'Basic insurance contributes CHF 150 towards an antenatal class led by a midwife.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'life-02',
    question: localized(
      'Wie versichere ich mein Neugeborenes?',
      'Comment assurer mon nouveau-né ?',
      'Come assicuro il mio neonato?',
      'How do I insure my newborn?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'family', label: localized('Familie', 'Famille', 'Famiglia', 'Family')[l] },
            { icon: 'insurance', label: 'CSS' },
          ],
          arrows: true,
          caption: localized(
            'Ihr Baby braucht eine eigene Grundversicherung. Sie dürfen die Krankenkasse wählen.',
            'Votre bébé a besoin de sa propre assurance de base. Vous pouvez choisir sa caisse.',
            'Il bebè ha bisogno di una propria assicurazione di base. Può scegliere la cassa.',
            'Your baby needs their own basic insurance. You can choose their insurer.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'timeline',
          points: [
            localized('Geburt', 'Jour J', 'Nascita', 'Birth')[l],
            localized('3 Monate', '3 mois', '3 mesi', '3 months')[l],
          ],
          span: [0, 1],
          caption: localized(
            'Melden Sie Ihr Baby innert drei Monaten nach der Geburt bei der gewählten Kasse an.',
            'Inscrivez votre bébé auprès de la caisse choisie dans les trois mois suivant la naissance.',
            'Iscriva il bebè alla cassa scelta entro tre mesi dalla nascita.',
            'Enrol your baby with your chosen insurer within three months of birth.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'timeline',
          points: [
            localized('Geburt', 'Jour J', 'Nascita', 'Birth')[l],
            localized('3 Monate', '3 mois', '3 mesi', '3 months')[l],
          ],
          highlight: 0,
          caption: localized(
            'Bei rechtzeitiger Anmeldung gelten Deckung und Prämie ab dem Tag der Geburt.',
            'En cas d’inscription dans le délai, la couverture et la prime courent dès la naissance.',
            'Se l’iscrizione avviene in tempo, copertura e premio decorrono dal giorno della nascita.',
            'If you enrol on time, cover starts and premiums are due from the day of birth.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'timeline',
          points: [
            localized('Geburt', 'Jour J', 'Nascita', 'Birth')[l],
            localized('3 Monate', '3 mois', '3 mesi', '3 months')[l],
            localized('Beitritt', 'Retard', 'Ritardo', 'Late entry')[l],
          ],
          highlight: 2,
          caption: localized(
            'Bei Verspätung gilt die Deckung erst ab Beitritt. Ein unbegründeter Verzug kostet extra.',
            'En cas de retard, la couverture débute à l’affiliation, avec surprime sauf motif valable.',
            'In caso di ritardo è coperto dall’iscrizione. Senza valido motivo paga un supplemento.',
            'If you enrol late, cover starts at enrolment. An unjustified delay also means a surcharge.',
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
            'Zusatzschutz können Sie vor der Geburt beantragen. Die Vertragsbedingungen gelten.',
            'Demandez la complémentaire avant la naissance. L’admission dépend du contrat.',
            'Può chiedere una complementare prima della nascita. Valgono le condizioni del contratto.',
            'You can apply for supplementary cover before birth. Acceptance depends on the contract.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'life-03',
    question: localized(
      'Ich ziehe in einen anderen Kanton. Was ändert sich?',
      'Je déménage dans un autre canton. Qu’est-ce qui change ?',
      'Mi trasferisco in un altro Cantone. Cosa cambia?',
      'I am moving to another canton: what changes?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            {
              icon: 'home',
              label: localized('Neue Adresse', 'Adresse', 'Indirizzo', 'New address')[l],
            },
            { icon: 'app', label: 'myCSS' },
          ],
          arrows: true,
          caption: localized(
            'Melden Sie Ihrer Kasse die neue Adresse und das Umzugsdatum. Bei CSS geht das in myCSS.',
            'Annoncez votre adresse et la date du déménagement à la caisse. Chez CSS, utilisez myCSS.',
            'Comunichi alla cassa il nuovo indirizzo e la data del trasloco. Con CSS può usare myCSS.',
            'Tell your insurer your new address and moving date. CSS customers can use myCSS.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'map', label: localized('Prämienregion', 'Région', 'Regione', 'Region')[l] },
            { icon: 'wallet', label: localized('Prämie', 'Prime', 'Premio', 'Premium')[l] },
          ],
          arrows: true,
          caption: localized(
            'Am neuen Wohnort kann die Prämie anders sein. Die gesetzlichen Leistungen bleiben gleich.',
            'La prime peut changer selon le domicile. Les prestations légales restent les mêmes.',
            'Il premio può cambiare con il domicilio. Le prestazioni di legge restano le stesse.',
            'Your new premium region may mean a different price. The statutory benefits stay the same.',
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
                'Modell verfügbar?',
                'Modèle disponible ?',
                'Modello disponibile?',
                'Plan available?',
              )[l],
            },
            {
              mark: 'question',
              label: localized(
                'Praxis im Netz?',
                'Cabinet du réseau ?',
                'Studio nella rete?',
                'Practice in network?',
              )[l],
            },
          ],
          caption: localized(
            'Klären Sie mit der Kasse, ob Ihr Modell und Ihre Arztpraxis am neuen Wohnort passen.',
            'Vérifiez avec la caisse si votre modèle et votre cabinet conviennent au nouveau domicile.',
            'Verifichi con la cassa se il modello e lo studio medico vanno bene al nuovo domicilio.',
            'Check with your insurer whether your plan and doctor’s practice work at your new address.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'life-04',
    question: localized(
      'Ich bin neu in der Schweiz. Bis wann muss ich versichert sein?',
      'Je viens d’arriver en Suisse. Dans quel délai dois-je m’assurer ?',
      'Vivo da poco in Svizzera. Entro quando devo assicurarmi?',
      'I am new in Switzerland: by when must I be insured?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'timeline',
          points: [
            localized('Zuzug', 'Domicile', 'Domicilio', 'Move in')[l],
            localized('3 Monate', '3 mois', '3 mesi', '3 months')[l],
          ],
          span: [0, 1],
          caption: localized(
            'Ab Wohnsitznahme in der Schweiz haben Sie in der Regel drei Monate für die Anmeldung.',
            'En général, vous avez trois mois dès la prise de domicile en Suisse pour vous assurer.',
            'Di regola ha tre mesi per assicurarsi da quando prende domicilio in Svizzera.',
            'You usually have three months to enrol from the day you take up residence in Switzerland.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            {
              icon: 'person',
              label: localized('Anmeldung', 'Affiliation', 'Iscrizione', 'Enrol')[l],
            },
            { icon: 'insurance', label: 'CSS' },
          ],
          arrows: true,
          caption: localized(
            'Wählen Sie eine zugelassene Kasse. Für die Grundversicherung muss sie Sie aufnehmen.',
            'Choisissez une caisse agréée. Elle doit vous accepter pour l’assurance de base.',
            'Scelga una cassa autorizzata. Per l’assicurazione di base deve accettarla.',
            'Choose an authorised insurer. It must accept your application for basic insurance.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'timeline',
          points: [
            localized('Zuzug', 'Domicile', 'Domicilio', 'Move in')[l],
            localized('3 Monate', '3 mois', '3 mesi', '3 months')[l],
          ],
          highlight: 0,
          caption: localized(
            'Bei rechtzeitiger Anmeldung laufen Deckung und Prämie ab Wohnsitznahme.',
            'Si vous vous affiliez à temps, couverture et prime courent dès la prise de domicile.',
            'Se si iscrive in tempo, copertura e premio decorrono dalla data di domicilio.',
            'If you enrol on time, cover and premiums date back to the day you became resident.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'waiting',
          mark: 'partly',
          caption: localized(
            'Bei Verspätung gilt die Deckung erst ab Beitritt. Ohne triftigen Grund zahlen Sie mehr.',
            'En cas de retard, la couverture débute à l’affiliation, avec surprime sauf motif valable.',
            'In caso di ritardo è coperto dall’iscrizione. Senza valido motivo paga un supplemento.',
            'If you enrol late, cover starts at enrolment. An unjustified delay means a surcharge.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'bill',
          caption: localized(
            'Ohne triftigen Grund beträgt der Zuschlag in der Regel 30 bis 50 % der Prämie.',
            'Sans motif valable, le supplément est en règle générale de 30 à 50 % de la prime.',
            'Senza un valido motivo, il supplemento è in genere del 30–50 % del premio.',
            'Without a valid reason for the delay, the surcharge is normally 30–50% of the premium.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'life-05',
    question: localized(
      'Ich ziehe ins Ausland. Was passiert mit meiner Versicherung?',
      'Je pars vivre à l’étranger. Qu’advient-il de mon assurance ?',
      'Mi trasferisco all’estero. Cosa succede alla mia assicurazione?',
      'I am moving abroad: what happens to my insurance?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'home', label: localized('Schweiz', 'Suisse', 'Svizzera', 'Switzerland')[l] },
            { icon: 'world', label: localized('Ausland', 'Étranger', 'Estero', 'Abroad')[l] },
          ],
          arrows: true,
          caption: localized(
            'Bei einem Wohnsitzwechsel ins Ausland endet die Schweizer Grundversicherung in der Regel.',
            'En général, l’assurance de base suisse prend fin si vous partez vivre à l’étranger.',
            'Di regola l’assicurazione di base svizzera termina se trasferisce il domicilio all’estero.',
            'Swiss basic insurance generally ends when you leave Switzerland to live abroad.',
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
                'Grenzgänger/in',
                'Travail frontalier',
                'Lavoro frontaliero',
                'Cross-border work',
              )[l],
            },
            {
              mark: 'question',
              label: localized('Entsendung', 'Détachement', 'Distacco', 'Posting abroad')[l],
            },
            {
              mark: 'question',
              label: localized(
                'Schweizer Rente',
                'Rente suisse',
                'Rendita svizzera',
                'Swiss pension',
              )[l],
            },
          ],
          caption: localized(
            'Je nach Land, Arbeitsort oder Rente kann die Schweizer Versicherungspflicht weitergelten.',
            'Selon le pays, le lieu de travail ou la rente, l’assurance suisse peut rester obligatoire.',
            'Secondo il Paese, il lavoro o la rendita, la copertura svizzera può restare obbligatoria.',
            'Depending on the country, your work or your pension, Swiss cover may still be compulsory.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            {
              icon: 'chat',
              label: localized('Abklären', 'Se renseigner', 'Informarsi', 'Check')[l],
            },
            { icon: 'shield', label: localized('Deckung', 'Couverture', 'Copertura', 'Cover')[l] },
          ],
          arrows: true,
          caption: localized(
            'Klären Sie vor dem Wegzug mit der Kasse, wo Sie sich ab wann versichern müssen.',
            'Avant le départ, demandez à votre caisse où et à partir de quand vous assurer.',
            'Prima di partire chieda alla cassa dove deve assicurarsi e da quale data.',
            'Before you move, ask your insurer where you need cover and when it must start.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            {
              icon: 'document',
              label: localized('Gemeinde', 'Commune', 'Comune', 'Municipality')[l],
            },
            { icon: 'insurance', label: 'CSS' },
          ],
          arrows: true,
          caption: localized(
            'Schicken Sie der Kasse auf Wunsch die Abmeldebestätigung der Gemeinde mit Wegzugsdatum.',
            'Sur demande, envoyez à la caisse l’attestation de la commune avec la date du départ.',
            'Su richiesta, invii alla cassa l’attestato del Comune con la data di partenza.',
            'If asked, send your insurer your municipality’s certificate showing your departure date.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'life-06',
    question: localized(
      'Mein Kind wird 19 oder 26. Was ändert sich?',
      'Mon enfant fête ses 19 ou ses 26 ans. Qu’est-ce qui change ?',
      'Mio figlio compie 19 o 26 anni. Cosa cambia?',
      'My child turns 19, or 26: what changes?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'timeline',
          points: ['0–18', '19–25', '26+'],
          highlight: 1,
          caption: localized(
            'Ab 1. Januar des Jahres, in dem Ihr Kind 19 wird, gilt die Prämie für junge Erwachsene.',
            'La prime jeune adulte s’applique dès le 1er janvier de l’année des 19 ans.',
            'Dal 1° gennaio dell’anno in cui compie 19 anni si applica il premio per giovani adulti.',
            'The young adult premium starts on 1 January of the year your child turns 19.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'amount',
          icon: 'bill',
          text: 'CHF 300',
          caption: localized(
            'Ab dann gilt die Erwachsenenfranchise. Die ordentliche Franchise beträgt CHF 300 pro Jahr.',
            'La franchise adulte s’applique dès lors. La franchise ordinaire est de CHF 300 par an.',
            'Da allora vale la franchigia per adulti. Quella ordinaria è di CHF 300 all’anno.',
            'The adult deductible applies from then on. The standard deductible is CHF 300 a year.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'bars',
          bars: [
            { value: 350, label: '0–18', valueLabel: '350' },
            { value: 700, label: '19+', valueLabel: '700' },
          ],
          caption: localized(
            'Der jährliche Höchstbetrag für den Selbstbehalt steigt von CHF 350 auf CHF 700.',
            'Le plafond annuel de la quote-part passe de CHF 350 à CHF 700.',
            'Il tetto annuo dell’aliquota percentuale passa da CHF 350 a CHF 700.',
            'The annual co-payment limit rises from CHF 350 to CHF 700.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'timeline',
          points: ['0–18', '19–25', '26+'],
          highlight: 2,
          caption: localized(
            'Ab 1. Januar des Jahres, in dem Ihr Kind 26 wird, gilt die reguläre Erwachsenenprämie.',
            'La prime adulte ordinaire s’applique dès le 1er janvier de l’année des 26 ans.',
            'Dal 1° gennaio dell’anno in cui compie 26 anni si applica il premio ordinario per adulti.',
            'The regular adult premium starts on 1 January of the year your child turns 26.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'life-07',
    question: localized(
      'Wie kann ich im Studium oder als junge erwachsene Person sparen?',
      'Comment économiser en tant qu’étudiant ou jeune adulte ?',
      'Come posso risparmiare se studio o sono un giovane adulto?',
      'I am a student or young adult: how can I save?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            {
              icon: 'education',
              label: localized('19–25 Jahre', '19–25 ans', '19–25 anni', 'Ages 19–25')[l],
            },
            { icon: 'place', label: localized('Kanton', 'Canton', 'Cantone', 'Canton')[l] },
          ],
          arrows: true,
          caption: localized(
            'In Ausbildung bei tiefem oder mittlerem Familieneinkommen? Die Prämie sinkt um mind. 50 %.',
            'En formation avec un revenu familial faible ou moyen ? La prime baisse d’au moins 50 %.',
            'In formazione con reddito familiare basso o medio? Il premio è ridotto di almeno il 50 %.',
            'In education with low or middle family income? Your canton cuts premiums by at least 50%.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'doctor', label: localized('Hausarzt', 'Médecin', 'Medico', 'GP')[l] },
            {
              icon: 'clinic',
              label: localized('Fachperson', 'Spécialiste', 'Specialista', 'Specialist')[l],
            },
          ],
          arrows: true,
          caption: localized(
            'Ein Hausarztmodell kann günstiger sein. Sie gehen in der Regel zuerst zur Hausarztpraxis.',
            'Le modèle médecin de famille peut coûter moins cher. En général, vous le voyez en premier.',
            'Il modello del medico di famiglia può costare meno. Di regola si rivolge prima a lui.',
            'A family doctor plan can cost less. You usually contact your family doctor first.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'bars',
          bars: [
            {
              value: 300,
              label: localized('Standard', 'Ordinaire', 'Ordinaria', 'Standard')[l],
              valueLabel: '300',
            },
            {
              value: 500,
              label: localized('Wahl', 'À option', 'Opzione', 'Optional')[l],
              valueLabel: '500',
            },
          ],
          caption: localized(
            'Beispiel: Mit CHF 500 Franchise statt CHF 300 sinkt die Prämie. Sie tragen mehr selbst.',
            'Exemple : avec CHF 500 de franchise au lieu de CHF 300, la prime baisse, le risque monte.',
            'Esempio: con CHF 500 di franchigia anziché CHF 300, il premio cala ma il rischio aumenta.',
            'Example: a CHF 500 deductible cuts premiums compared with CHF 300. You pay more for care.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'work', label: localized('Nebenjob', 'Emploi', 'Lavoro', 'Job')[l] },
            { icon: 'insurance', label: 'CSS' },
          ],
          arrows: true,
          caption: localized(
            'Ab 8 Wochenstunden beim selben Betrieb können Sie die Unfalldeckung der Kasse sistieren.',
            'Dès 8 h par semaine chez le même employeur, la caisse peut suspendre le risque accident.',
            'Da 8 ore settimanali con lo stesso datore può sospendere gli infortuni presso la cassa.',
            'Work 8+ hours a week for one employer? You can suspend accident cover with your insurer.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'calculator',
          caption: localized(
            'Vergleichen Sie Modelle und Franchisen auf Priminfo, dem Prämienrechner des Bundes.',
            'Comparez modèles et franchises sur Priminfo, le calculateur de primes de la Confédération.',
            'Confronti modelli e franchigie su Priminfo, il calcolatore dei premi della Confederazione.',
            'Compare plans and deductibles on Priminfo, the federal premium calculator.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'life-08',
    question: localized(
      'Ich gehe in Pension. Was ändert sich?',
      'Je prends ma retraite. Qu’est-ce qui change ?',
      'Vado in pensione. Cosa cambia?',
      'I am retiring: what changes?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'insurance',
          mark: 'yes',
          caption: localized(
            'Bei Wohnsitz in der Schweiz läuft Ihre Grundversicherung nach der Pensionierung weiter.',
            'Si vous gardez votre domicile en Suisse, votre assurance de base continue à la retraite.',
            'Se resta domiciliato in Svizzera, l’assicurazione di base continua anche in pensione.',
            'If you stay resident in Switzerland, your basic insurance continues when you retire.',
          )[l],
        },
      },
      endOfWorkCover(l),
      reportEndOfCover(l),
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'wallet',
          caption: localized(
            'Die Unfallprämie ist wieder fällig. Bei verspäteter Meldung können Zinsen anfallen.',
            'La prime accident est à nouveau due. En cas de retard, des intérêts peuvent s’ajouter.',
            'È di nuovo dovuta la quota di premio infortuni. Il ritardo può comportare interessi.',
            'The accident part of the premium is due again. Late notification can also mean interest.',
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
            'Sinkt Ihr Einkommen, können Sie beim Kanton Ihren Anspruch auf Prämienverbilligung prüfen.',
            'Si vos revenus baissent, demandez au canton si vous avez droit à un subside.',
            'Se il reddito diminuisce, chieda al Cantone se ha diritto a una riduzione dei premi.',
            'If your income falls, ask your canton whether you qualify for a premium subsidy.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'life-09',
    question: localized(
      'Ein Familienmitglied ist gestorben. Was geschieht mit seiner Versicherung?',
      'Un membre de ma famille est décédé. Que devient son assurance ?',
      'Un familiare è deceduto. Cosa succede alla sua assicurazione?',
      'A family member has died: what happens to their insurance?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'timeline',
          points: [
            localized('Beginn', 'Début', 'Inizio', 'Start')[l],
            localized('Tod', 'Décès', 'Decesso', 'Death')[l],
          ],
          highlight: 1,
          caption: localized(
            'Die Grundversicherung Ihres Angehörigen endet am Todestag.',
            'L’assurance de base de votre proche prend fin le jour de son décès.',
            'L’assicurazione di base del suo familiare termina il giorno del decesso.',
            'Your family member’s basic insurance ends on the date of death.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            {
              icon: 'document',
              label: localized('Nachweis', 'Justificatif', 'Documento', 'Document')[l],
            },
            { icon: 'insurance', label: 'CSS' },
          ],
          arrows: true,
          caption: localized(
            'Melden Sie den Todesfall der CSS mit einer Kopie des Todesscheins oder der Todesanzeige.',
            'Signalez le décès à la CSS avec une copie de l’acte de décès ou de l’avis de décès.',
            'Comunichi il decesso alla CSS con una copia dell’atto di morte o dell’annuncio funebre.',
            'Notify CSS with a copy of the death certificate or death notice.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'wallet',
          caption: localized(
            'Die Kasse berechnet die Prämie bis zum Todestag und erstattet zu viel bezahlte Prämien.',
            'La caisse calcule la prime jusqu’au jour du décès et rembourse le trop-perçu.',
            'La cassa calcola il premio fino al giorno del decesso e rimborsa quanto pagato in più.',
            'The insurer charges premiums up to the date of death and refunds any overpayment.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'bill',
          caption: localized(
            'Rechnungen für frühere Behandlungen können Sie auch nach dem Todesfall einreichen.',
            'Vous pouvez encore transmettre les factures des soins reçus avant le décès.',
            'Può ancora inviare le fatture per le cure ricevute prima del decesso.',
            'You can still submit bills for care your family member received before they died.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'life-10',
    question: localized(
      'Ich beginne oder beende eine Arbeit. Was gilt für die Unfalldeckung?',
      'Je commence ou quitte un emploi. Que devient ma couverture accidents ?',
      'Inizio o lascio un lavoro. Cosa succede alla copertura infortuni?',
      'I start or stop working: what about accident cover?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'work', label: localized('Arbeit', 'Travail', 'Lavoro', 'Work')[l] },
            {
              icon: 'sport',
              label: localized('Freizeit', 'Loisirs', 'Tempo libero', 'Off duty')[l],
            },
          ],
          caption: localized(
            'Ab 8 Stunden pro Woche beim selben Arbeitgeber sind auch Freizeitunfälle über ihn gedeckt.',
            'Dès 8 heures par semaine chez le même employeur, il couvre aussi les accidents de loisirs.',
            'Da 8 ore a settimana con lo stesso datore, la copertura vale anche nel tempo libero.',
            'At least 8 hours a week with one employer? Their cover includes off-duty accidents.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'document', label: localized('Nachweis', 'Preuve', 'Attestato', 'Proof')[l] },
            {
              icon: 'calendar',
              label: localized('Folgemonat', 'Mois suivant', 'Mese dopo', 'Next month')[l],
            },
          ],
          arrows: true,
          caption: localized(
            'Sistierung mit Nachweis schriftlich beantragen. Sie gilt frühestens ab 1. des Folgemonats.',
            'Avec justificatif, demandez la suspension par écrit. Au plus tôt le 1er du mois suivant.',
            'Alleghi un attestato alla domanda scritta. Vale al più presto dal 1° del mese successivo.',
            'Apply in writing with proof. Suspension can start on the first day of the following month.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'shield',
          mark: 'question',
          caption: localized(
            'Überall unter 8 Wochenstunden? Ohne anderen Freizeitschutz bleibt Unfall bei der Kasse.',
            'Moins de 8 h par employeur ? Sans autre couverture loisirs, gardez celle de la base.',
            'Meno di 8 ore per datore? Senza altra copertura nel tempo libero, tenga quella di base.',
            'Under 8 hours a week with each employer? Keep accident cover unless covered elsewhere.',
          )[l],
        },
      },
      endOfWorkCover(l),
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            {
              icon: 'calendar',
              label: localized('Abrede', 'Convention', 'Proroga', 'Extension')[l],
            },
            { icon: 'shield', label: 'Suva' },
          ],
          caption: localized(
            'Vor Ablauf: Abredeversicherung bis 6 Monate. Bei Arbeitslosentaggeld deckt die Suva.',
            'Avant l’échéance, prolongez de 6 mois au plus. Au chômage indemnisé, la Suva vous couvre.',
            'Proroga fino a 6 mesi prima della scadenza. Con indennità di disoccupazione copre la Suva.',
            'Extend by up to 6 months before expiry. Suva covers you if you get unemployment benefits.',
          )[l],
        },
      },
      reportEndOfCover(l),
    ],
  },
];
