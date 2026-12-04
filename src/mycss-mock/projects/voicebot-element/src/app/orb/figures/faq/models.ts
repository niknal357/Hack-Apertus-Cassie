import { type FaqEntry, localized } from './types';

const gp = localized('Hausarzt', 'Cabinet', 'Studio medico', 'GP practice');
const specialist = localized('Facharzt', 'Spécialiste', 'Specialista', 'Specialist');
const you = localized('Sie', 'Vous', 'Lei', 'You');
const centre = localized('Zentrum', 'Centre', 'Centro', 'Centre');
const phone = localized('Telefon', 'Téléphone', 'Telefono', 'Phone');
const visit = localized('Termin', 'Consultation', 'Visita', 'Visit');
const advice = localized('Beratung', 'Conseil', 'Consulenza', 'Advice');
const home = localized('Zu Hause', 'À domicile', 'A casa', 'At home');
const treatment = localized('Notfall', 'Soins', 'Cure', 'Care');
const reportingDeadline = localized('10 Tage', '10 jours', '10 giorni', '10 days');

export const models: FaqEntry[] = [
  {
    id: 'models-01',
    question: localized(
      'Welche Versicherungsmodelle gibt es?',
      'Quels modèles d’assurance existe-t-il ?',
      'Quali modelli assicurativi esistono?',
      'Which insurance models are there?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'insurance',
          mark: 'yes',
          caption: localized(
            'Alle Modelle der Grundversicherung decken dieselben gesetzlichen Leistungen.',
            'Tous les modèles de l’assurance de base couvrent les mêmes prestations légales.',
            'Tutti i modelli dell’assicurazione di base coprono le stesse prestazioni di legge.',
            'Every basic insurance model covers the same benefits under Swiss law.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'person', label: you[l] },
            { icon: 'doctor', label: specialist[l] },
          ],
          caption: localized(
            'Im Standardmodell wählen Sie die Arztpraxis selbst, auch für den direkten Facharztbesuch.',
            'Avec le modèle standard, vous choisissez votre médecin et pouvez consulter un spécialiste.',
            'Nel modello standard sceglie il medico e può rivolgersi direttamente a uno specialista.',
            'With the standard model you choose your doctor and can go straight to a specialist.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'doctor', label: gp[l] },
            { icon: 'clinic', label: 'HMO' },
            { icon: 'phone', label: 'Telmed' },
          ],
          caption: localized(
            'Je nach Modell ist die Hausarztpraxis, das HMO-Zentrum oder Telmed Ihr erster Kontakt.',
            'Selon le modèle, vous contactez d’abord le cabinet, le centre HMO ou la télémédecine.',
            'Si inizia dal medico di famiglia, dal centro HMO o dalla telemedicina, secondo il modello.',
            'Other models start with a family practice, an HMO centre or a telemedicine service.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'doctor', label: gp[l] },
            { icon: 'phone', label: 'Telmed' },
          ],
          caption: localized(
            'Es gibt auch Mischmodelle. Bei CSS Multimed etwa können Sie Praxis oder Telmed wählen.',
            'CSS Multimed combine ces options. Vous pouvez choisir le cabinet ou la télémédecine.',
            'Esistono anche modelli misti. Con CSS Multimed può scegliere tra studio e telemedicina.',
            'Some models mix options. With CSS Multimed you can start with a practice or telemedicine.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'models-02',
    question: localized(
      'Wie funktioniert das Hausarztmodell?',
      'Comment fonctionne le modèle du médecin de famille ?',
      'Come funziona il modello del medico di famiglia?',
      'How does the family doctor model work?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'document',
          caption: localized(
            'Prüfen Sie auf der Liste des Modells, ob Ihre Hausarztpraxis dabei ist.',
            'Vérifiez si votre cabinet de médecine de famille figure sur la liste du modèle.',
            'Verifichi se lo studio del suo medico di famiglia figura nell’elenco del modello.',
            'Check the model’s list to see whether it includes your family practice.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'person', label: you[l] },
            { icon: 'doctor', label: gp[l] },
          ],
          caption: localized(
            'Bei neuen Beschwerden wenden Sie sich in der Regel zuerst an die gewählte Praxis.',
            'En cas de nouveau problème de santé, contactez en principe votre cabinet en premier.',
            'Di regola, per un nuovo problema di salute si rivolga prima allo studio scelto.',
            'For a new health problem, your chosen practice is usually your first contact.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'doctor', label: gp[l] },
            { icon: 'medical', label: specialist[l] },
          ],
          caption: localized(
            'Die Praxis behandelt Sie selbst oder überweist Sie bei Bedarf an eine Fachperson.',
            'Le cabinet vous soigne ou vous adresse à un spécialiste si nécessaire.',
            'Lo studio la cura direttamente o, se necessario, la indirizza a uno specialista.',
            'The practice treats you or refers you to a specialist if needed.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'models-03',
    question: localized(
      'Wie funktioniert das Telemedizinmodell?',
      'Comment fonctionne le modèle de télémédecine ?',
      'Come funziona il modello di telemedicina?',
      'How does the telemedicine model work?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'phone', label: phone[l] },
            { icon: 'app', label: localized('App', 'Appli', 'App', 'App')[l] },
          ],
          caption: localized(
            'Bei CSS Telmed nutzen Sie vor dem Arztbesuch die Telefonberatung oder die Well-App.',
            'Avec CSS Telmed, appelez le centre ou utilisez l’outil de tri Well avant la consultation.',
            'Con CSS Telmed, prima della visita chiami il centro o usi la verifica dei sintomi di Well.',
            'With CSS Telmed, call the advice centre or use the Well symptom checker before a visit.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'chat', label: advice[l] },
            { icon: 'home', label: home[l] },
          ],
          caption: localized(
            'Sie schildern Ihre Beschwerden. Manchmal reicht der Rat für die Behandlung zu Hause.',
            'Décrivez vos symptômes. Les conseils peuvent suffire pour vous soigner à domicile.',
            'Descriva i sintomi. A volte i consigli bastano per curarsi a casa.',
            'Describe your symptoms. The advice may be all you need to manage them at home.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          arrows: true,
          items: [{ icon: 'calendar' }, { icon: 'doctor', label: visit[l] }],
          caption: localized(
            'Braucht es einen Arztbesuch, halten Sie das vereinbarte Behandlungszeitfenster ein.',
            'Si une consultation s’impose, respectez la période prévue pour le traitement.',
            'Se serve una visita, rispetti il periodo stabilito per il trattamento.',
            'If you need to see a doctor, arrange the visit within the agreed treatment period.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'app',
          mark: 'yes',
          caption: localized(
            'In myCSS sehen Sie, wie lange Ihr Behandlungszeitfenster bei CSS Telmed gilt.',
            'Dans myCSS, vous voyez la date de fin de votre période de traitement CSS Telmed.',
            'In myCSS può vedere fino a quando è valido il periodo di trattamento di CSS Telmed.',
            'In myCSS you can see when your CSS Telmed treatment period ends.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'models-04',
    question: localized(
      'Was ist ein HMO-Modell mit Gesundheitszentrum?',
      'Qu’est-ce qu’un modèle HMO avec centre de santé ?',
      'Cos’è un modello HMO con centro medico?',
      'What is a health centre (HMO) model?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'map',
          caption: localized(
            'Beim HMO-Modell wählen Sie ein Gesundheitszentrum oder eine Praxis im Ärztenetz.',
            'Avec le modèle HMO, vous choisissez un centre de santé ou un cabinet du réseau.',
            'Nel modello HMO sceglie un centro sanitario o uno studio della rete medica.',
            'With an HMO, you choose a health centre or a practice in the model’s network.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'person', label: you[l] },
            { icon: 'clinic', label: centre[l] },
          ],
          caption: localized(
            'Bei Beschwerden kontaktieren Sie zuerst Ihr Zentrum. Das Team koordiniert Ihre Behandlung.',
            'En cas de problème de santé, contactez d’abord le centre choisi. Il organise vos soins.',
            'In caso di disturbi si rivolga prima al centro scelto. Il team organizza le sue cure.',
            'For a health problem, contact your chosen centre first. Its team coordinates your care.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'clinic', label: centre[l] },
            { icon: 'medical', label: specialist[l] },
          ],
          caption: localized(
            'Brauchen Sie eine fachärztliche Behandlung, organisiert das Zentrum die Überweisung.',
            'Si vous avez besoin de soins spécialisés, le centre vous adresse à un spécialiste.',
            'Se ha bisogno di cure specialistiche, il centro la indirizza a uno specialista.',
            'If you need specialist care, the centre arranges the referral.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'models-05',
    question: localized(
      'Wie viel kann ich mit einem alternativen Modell sparen?',
      'Combien puis-je économiser avec un modèle alternatif ?',
      'Quanto posso risparmiare con un modello alternativo?',
      'How much can I save with an alternative model?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'discounts',
          caption: localized(
            'Der Rabatt hängt von Wohnort, Kasse und Modell ab. Vergleichen Sie bei gleicher Franchise.',
            'Le rabais dépend du domicile, de la caisse et du modèle. Comparez à franchise égale.',
            'Lo sconto varia per domicilio, cassa e modello. Confronti i premi a parità di franchigia.',
            'Savings vary by location, insurer and model. Compare premiums with the same deductible.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'bars',
          bars: [
            { value: 400, valueLabel: '400', label: 'Standard' },
            { value: 360, valueLabel: '360', label: 'Telmed' },
          ],
          highlight: 1,
          caption: localized(
            'Beispiel mit gleicher Unfalldeckung. Pro Monat kostet Standard CHF 400, Telmed CHF 360.',
            'Exemple à couverture accidents égale. Par mois, CHF 400 en standard et CHF 360 en Telmed.',
            'Esempio con la stessa copertura infortuni. Al mese, standard CHF 400 e Telmed CHF 360.',
            'Example with the same accident cover. Standard costs CHF 400 a month and Telmed CHF 360.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'amount',
          icon: 'wallet',
          text: 'CHF 480',
          caption: localized(
            'Im Beispiel sparen Sie CHF 40 pro Monat. In zwölf Monaten sind das CHF 480.',
            'Dans cet exemple, vous économisez CHF 40 par mois, soit CHF 480 sur douze mois.',
            'Nell’esempio risparmia CHF 40 al mese, ossia CHF 480 in dodici mesi.',
            'In this example you save CHF 40 each month, or CHF 480 over twelve months.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'calculator',
          caption: localized(
            'Auf Priminfo können Sie die Prämien für Ihren Wohnort vergleichen.',
            'Sur Priminfo, comparez les primes proposées pour votre lieu de domicile.',
            'Su Priminfo può confrontare i premi disponibili nel suo comune di domicilio.',
            'Use Priminfo to compare actual premiums where you live.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'models-06',
    question: localized(
      'Was passiert, wenn ich im Hausarztmodell direkt zum Spezialisten gehe?',
      'Que se passe-t-il si je consulte directement un spécialiste avec le modèle du médecin de famille ?',
      'Cosa succede se nel modello del medico di famiglia vado direttamente da uno specialista?',
      'What happens if I go straight to a specialist in the family doctor model?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'doctor', label: gp[l] },
            { icon: 'medical', label: specialist[l] },
          ],
          caption: localized(
            'Für den geplanten Facharztbesuch brauchen Sie meist eine Überweisung der Hausarztpraxis.',
            'Pour consulter un spécialiste, il faut en général l’accord préalable de votre cabinet.',
            'Per una visita specialistica di regola serve prima l’invio del medico di famiglia.',
            'For a planned specialist visit, you usually need a referral from your family practice.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'letter',
          caption: localized(
            'Bei CSS Profit erhalten Sie beim ersten Verstoss eine schriftliche Erinnerung.',
            'Avec CSS Profit, le premier manquement entraîne un rappel écrit.',
            'Con CSS Profit, alla prima violazione riceve un richiamo scritto.',
            'With CSS Profit, you receive a written reminder the first time you break this rule.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'bill',
          mark: 'partly',
          caption: localized(
            'Bei weiteren Verstössen können Kosten zusätzlich zu Franchise und Selbstbehalt anfallen.',
            'En cas de récidive, des frais peuvent s’ajouter à votre franchise et à votre quote-part.',
            'Se ricapita, può dover pagare costi oltre alla franchigia e all’aliquota percentuale.',
            'If it happens again, you may owe extra on top of your deductible and co-payment.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          arrows: true,
          items: [{ icon: 'bill' }, { icon: 'chat', label: advice[l] }],
          caption: localized(
            'Schon beim Spezialisten gewesen? Der Kundendienst prüft, ob eine Ausnahme gilt.',
            'Vous avez déjà consulté ? Le service clientèle peut vérifier si une exception s’applique.',
            'Ha già consultato lo specialista? Il servizio clienti può verificare se vale un’eccezione.',
            'Already seen the specialist? Customer service can check whether an exception applies.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'models-07',
    question: localized(
      'Kann ich direkt zur Frauenärztin oder zum Augenarzt gehen?',
      'Puis-je consulter directement un gynécologue ou un ophtalmologue ?',
      'Posso andare direttamente dal ginecologo o dall’oculista?',
      'Can I go straight to a gynaecologist or eye doctor?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'document',
          caption: localized(
            'Im Standardmodell geht beides direkt. Andere Modelle haben eigene Ausnahmen.',
            'Avec le modèle standard, les deux sont possibles en accès direct. Les exceptions varient.',
            'Con il modello standard può andare direttamente da entrambi. Altrove valgono altre regole.',
            'The standard model allows direct access to both. Other models have their own exceptions.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'checkup',
          mark: 'yes',
          caption: localized(
            'Bei CSS Profit ist für die gynäkologische Vorsorge keine Überweisung nötig.',
            'Avec CSS Profit, un contrôle gynécologique préventif est possible sans accord préalable.',
            'Con CSS Profit, per un controllo ginecologico preventivo non serve un invio.',
            'With CSS Profit, you can book a preventive gynaecological check-up directly.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            {
              icon: 'checkup',
              mark: 'yes',
              label: localized('Vorsorge', 'Dépistage', 'Controllo', 'Check-up')[l],
            },
            {
              icon: 'eye',
              mark: 'yes',
              label: localized('Augenarzt', 'Ophtalmo', 'Oculista', 'Eye doctor')[l],
            },
          ],
          highlight: 1,
          caption: localized(
            'Bei CSS Profit können Sie auch direkt zur augenärztlichen Untersuchung oder Behandlung.',
            'Avec CSS Profit, l’accès direct vaut aussi pour les examens et soins chez l’ophtalmologue.',
            'Con CSS Profit può anche rivolgersi direttamente all’oculista per esami e cure.',
            'CSS Profit also allows direct access to an eye doctor for examinations and treatment.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'phone',
          caption: localized(
            'Fragen Sie im Zweifel vor dem Termin bei der Anlaufstelle Ihres Modells nach.',
            'En cas de doute, contactez le point de contact de votre modèle avant le rendez-vous.',
            'Se ha dubbi, chieda al punto di riferimento del suo modello prima dell’appuntamento.',
            'If unsure about a visit, check with your model’s contact point before booking.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'models-08',
    question: localized(
      'Was mache ich im Notfall, wenn ich ein alternatives Modell habe?',
      'Que faire en cas d’urgence avec un modèle alternatif ?',
      'Cosa devo fare in caso di urgenza con un modello alternativo?',
      'What do I do in an emergency if I have an alternative model?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'amount',
          icon: 'phone',
          text: '144',
          caption: localized(
            'Bei Lebensgefahr in der Schweiz sofort 144 anrufen, auch mit alternativem Modell.',
            'En Suisse, si une vie est en danger, appelez aussitôt le 144, quel que soit le modèle.',
            'In Svizzera, in pericolo di vita chiami subito il 144, anche con un modello alternativo.',
            'In Switzerland, call 144 immediately if a life is in danger, whatever your model.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'hospital',
          mark: 'yes',
          caption: localized(
            'Im medizinischen Notfall können Sie ohne vorherige Überweisung Hilfe holen.',
            'En cas d’urgence médicale, vous pouvez obtenir de l’aide sans accord préalable.',
            'In caso di emergenza medica può chiedere aiuto senza attendere un’autorizzazione.',
            'In a medical emergency you can get help without waiting for a referral.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'timeline',
          points: [treatment[l], reportingDeadline[l]],
          span: [0, 1],
          caption: localized(
            'Bei CSS Profit melden Sie die Notfallbehandlung so bald wie möglich, innert 10 Tagen.',
            'Avec CSS Profit, annoncez les soins urgents au plus vite, au plus tard dans les 10 jours.',
            'Con CSS Profit segnali le cure d’urgenza appena possibile, al più tardi entro 10 giorni.',
            'With CSS Profit, report emergency treatment as soon as possible and within 10 days.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          arrows: true,
          items: [{ icon: 'phone' }, { icon: 'doctor', label: gp[l] }],
          caption: localized(
            'Melden Sie sich bei Ihrer Anlaufstelle und klären Sie dort auch die Nachkontrolle.',
            'Prévenez votre point de contact et convenez avec lui de la suite des soins.',
            'Informi il suo punto di riferimento e concordi con esso anche i controlli successivi.',
            'Notify your designated contact and agree on any follow-up care with them.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'models-09',
    question: localized(
      'Welches Modell passt zu mir?',
      'Quel modèle me convient ?',
      'Quale modello fa al caso mio?',
      'Which model fits me?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'doctor', label: gp[l] },
            { icon: 'medical', label: specialist[l] },
          ],
          caption: localized(
            'Möchten Sie Fachärzte direkt wählen? Das ist beim Standardmodell möglich.',
            'Vous préférez choisir vos spécialistes directement ? Le modèle standard le permet.',
            'Preferisce scegliere direttamente lo specialista? Il modello standard lo permette.',
            'Want to choose specialists directly? The standard model gives you that option.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'doctor', label: gp[l] },
            { icon: 'clinic', label: 'HMO' },
            { icon: 'phone', label: 'Telmed' },
          ],
          caption: localized(
            'Was passt zu Ihrem Alltag als erster Kontakt: Hausarztpraxis, HMO-Zentrum oder Telmed?',
            'Quel premier contact vous convient : cabinet de famille, centre HMO ou télémédecine ?',
            'Quale primo contatto preferisce: medico di famiglia, centro HMO o telemedicina?',
            'Which first contact suits your routine: a family practice, HMO centre or telemedicine?',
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
                'Praxis auf der Liste?',
                'Cabinet sur la liste ?',
                'Studio in elenco?',
                'Practice listed?',
              )[l],
            },
            {
              mark: 'question',
              label: localized(
                'Prämie passend?',
                'Prime abordable ?',
                'Premio sostenibile?',
                'Premium affordable?',
              )[l],
            },
          ],
          caption: localized(
            'Prüfen Sie die Anbieterliste und vergleichen Sie die Prämien für Ihren Wohnort.',
            'Vérifiez la liste des cabinets et comparez les primes pour votre domicile.',
            'Controlli l’elenco degli studi e confronti i premi per il suo domicilio.',
            'Check which practices are listed and compare the premiums available where you live.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'chat',
          caption: localized(
            'Der Kundendienst kann mit Ihnen prüfen, welche Modelle Ihre Wünsche erfüllen.',
            'Le service clientèle peut vous aider à trouver les modèles qui vous conviennent.',
            'Il servizio clienti può aiutarla a individuare i modelli adatti alle sue esigenze.',
            'Customer service can help you check which models match your preferences.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'models-10',
    question: localized(
      'Was ist das Standardmodell mit freier Arztwahl?',
      'Qu’est-ce que le modèle standard avec libre choix du médecin ?',
      'Cos’è il modello standard con libera scelta del medico?',
      'What is the standard model with free choice of doctor?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'person', label: you[l] },
            { icon: 'doctor', label: gp[l] },
          ],
          caption: localized(
            'Im Standardmodell wählen Sie selbst eine für die Grundversicherung zugelassene Arztpraxis.',
            'En modèle standard, vous choisissez un médecin agréé pour l’assurance de base.',
            'Nel modello standard sceglie un medico ammesso a carico dell’assicurazione di base.',
            'With the standard model you can choose a doctor approved to bill basic insurance.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'person', label: you[l] },
            { icon: 'medical', label: specialist[l] },
          ],
          caption: localized(
            'Sie können auch direkt zum Facharzt. Das Modell verlangt vorher keine Überweisung.',
            'Vous pouvez aussi consulter un spécialiste sans passer par votre médecin de famille.',
            'Può anche rivolgersi direttamente allo specialista senza passare dal medico di famiglia.',
            'You can also book a specialist directly. Your model does not require a GP referral.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'insurance',
          mark: 'yes',
          caption: localized(
            'Die gesetzlichen Leistungen sind gleich. Für freie Arztwahl ist die Prämie meist höher.',
            'Mêmes prestations légales. En modèle standard, la prime est souvent plus élevée.',
            'Le prestazioni di legge sono le stesse. Con la libera scelta il premio è spesso più alto.',
            'The statutory benefits are the same. You generally pay a higher premium for free choice.',
          )[l],
        },
      },
    ],
  },
];
