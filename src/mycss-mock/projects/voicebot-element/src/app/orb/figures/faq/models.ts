import { type FaqEntry, localized } from './types';

const gp = localized('Hausarzt', 'Cabinet', 'Studio medico', 'GP practice');
const specialist = localized('Facharzt', 'Spécialiste', 'Specialista', 'Specialist');
const you = localized('Sie', 'Vous', 'Lei', 'You');
const centre = localized('Zentrum', 'Centre', 'Centro', 'Centre');
const phone = localized('Telefon', 'Téléphone', 'Telefono', 'Phone');
const visit = localized('Termin', 'Consultation', 'Visita', 'Visit');
const advice = localized('Beratung', 'Conseil', 'Consulenza', 'Advice');
const home = localized('Zu Hause', 'À domicile', 'A casa', 'At home');
const emergency = localized('Notfall', 'Urgence', 'Urgenza', 'Emergency');
const reportingDeadline = localized('10 Tage', '10 jours', '10 giorni', '10 days');

const practiceListed = localized(
  'Praxis auf der Liste?',
  'Cabinet sur la liste ?',
  'Studio in elenco?',
  'Practice listed?',
);
const gynaecologist = localized('Frauenarzt', 'Gynécologue', 'Ginecologo', 'Gynaecologist');
const eyeDoctor = localized('Augenarzt', 'Ophtalmologue', 'Oculista', 'Eye doctor');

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
            { icon: 'medical', label: specialist[l] },
          ],
          caption: localized(
            'Im Standardmodell wählen Sie Ihre Ärztin frei und können direkt zum Facharzt.',
            'En modèle standard, vous choisissez votre médecin et consultez directement un spécialiste.',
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
            'Avec un modèle mixte comme CSS Multimed, vous choisissez entre cabinet et télémédecine.',
            'Esistono anche modelli misti. Con CSS Multimed può scegliere tra studio e telemedicina.',
            'Some models mix options. With CSS Multimed you can start with a practice or telemedicine.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'discounts',
          caption: localized(
            'Mit einer festen ersten Anlaufstelle zahlen Sie meist eine tiefere Prämie.',
            'Avec un premier contact défini, la prime est en général plus basse.',
            'Con un primo contatto prestabilito, il premio è di solito più basso.',
            'You usually pay a lower premium when you agree to use a designated first contact.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'document',
          caption: localized(
            'Ihre Police nennt Ihr Modell. Die genauen Regeln stehen im Modellreglement.',
            'Votre police indique le modèle choisi. Son règlement précise les règles à suivre.',
            'La polizza indica il modello scelto. Il suo regolamento spiega le regole da seguire.',
            'Your policy names your model. Its regulations explain which rules apply.',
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
          kind: 'checklist',
          items: [{ mark: 'question', label: practiceListed[l] }],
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
      {
        seconds: 6,
        cue: {
          kind: 'checklist',
          items: [
            { mark: 'yes', label: emergency[l] },
            { mark: 'yes', label: eyeDoctor[l] },
            { mark: 'yes', label: gynaecologist[l] },
          ],
          caption: localized(
            'Bei CSS Profit brauchen Sie hier keine Überweisung. Details im Reglement Ihres Modells.',
            'Avec CSS Profit, ces soins sont en accès direct. Voir le règlement de votre modèle.',
            'Con CSS Profit può accedere direttamente a queste cure. I dettagli sono nel regolamento.',
            'With CSS Profit you can seek this care directly. Check your model’s rules for details.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'discounts',
          caption: localized(
            'Weil die Hausarztpraxis Ihre Behandlung koordiniert, ist die Prämie meist tiefer.',
            'Quand le cabinet de famille coordonne vos soins, la prime est généralement plus basse.',
            'Se il medico di famiglia coordina le cure, il premio è in genere più basso.',
            'You usually pay a lower premium when your family practice coordinates your care.',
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
          kind: 'icon',
          name: 'phone',
          caption: localized(
            'Bei Telmed beginnt die Beratung vor dem Arztbesuch meist am Telefon oder online.',
            'En télémédecine, le premier avis se donne par téléphone ou en ligne avant le rendez-vous.',
            'Con la telemedicina il primo consulto avviene per telefono o online prima della visita.',
            'With telemedicine, you usually get advice by phone or online before booking a visit.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'phone', label: phone[l] },
            { icon: 'app', label: 'Well' },
          ],
          caption: localized(
            'Bei CSS Telmed zuerst anrufen oder die Symptome in der Well-App prüfen.',
            'Avec CSS Telmed, appelez le centre ou vérifiez vos symptômes dans l’appli Well.',
            'Con CSS Telmed chiami il centro o verifichi i sintomi nell’app Well prima della visita.',
            'With CSS Telmed, call the advice centre or check your symptoms in the Well app first.',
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
            'In myCSS können Sie Ihr Behandlungszeitfenster bei CSS Telmed einsehen und verlängern.',
            'Dans myCSS, vous pouvez consulter et prolonger votre période de traitement CSS Telmed.',
            'In myCSS può consultare e prolungare il periodo di trattamento di CSS Telmed.',
            'In myCSS you can view and extend your CSS Telmed treatment period.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'document',
          caption: localized(
            'Die Ausnahmen vom Erstkontakt stehen im Reglement Ihres Modells.',
            'Le règlement de votre modèle indique quand un accès direct est possible.',
            'Il regolamento del suo modello indica quando è possibile l’accesso diretto.',
            'Your model’s rules explain when you can book care directly.',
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
          kind: 'row',
          items: [
            { icon: 'clinic', label: centre[l] },
            { icon: 'doctor', label: localized('Praxis', 'Cabinet', 'Studio', 'Practice')[l] },
          ],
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
      {
        seconds: 6,
        cue: {
          kind: 'checklist',
          items: [
            {
              mark: 'yes',
              label: localized(
                'Brillenrezept',
                'Ordonnance de lunettes',
                'Ricetta per occhiali',
                'Glasses prescription',
              )[l],
            },
            {
              mark: 'yes',
              label: localized(
                'Gynäkologische Vorsorge',
                'Contrôle gynécologique',
                'Controllo ginecologico',
                'Gynaecological check-up',
              )[l],
            },
          ],
          caption: localized(
            'Bei CSS HMO gehen Sie dafür direkt zum Augenarzt oder zur Frauenärztin.',
            'Avec le modèle HMO de CSS, ces visites se font directement chez le spécialiste.',
            'Con il modello HMO della CSS, per queste visite può andare direttamente dallo specialista.',
            'With the CSS HMO model you can book these visits directly with the specialist.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'phone',
          caption: localized(
            'Bei Lebensgefahr sofort 144 rufen. In anderen dringenden Fällen hilft Ihre HMO-Praxis.',
            'Si une vie est en danger, appelez le 144. Pour les autres urgences, contactez le cabinet.',
            'In pericolo di vita chiami il 144. Per altri casi urgenti contatti lo studio HMO.',
            'Call 144 if a life is in danger. For other urgent problems, contact your HMO practice.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'discounts',
          caption: localized(
            'Mit HMO sparen Sie Prämien. Weitere Ausnahmen stehen im Reglement Ihres Modells.',
            'Avec le HMO, votre prime baisse. Les exceptions figurent dans le règlement du modèle.',
            'Con HMO risparmia sul premio. Trova le eccezioni nel regolamento del suo modello.',
            'The HMO model lowers your premium. Check your model’s rules for other exceptions.',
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
            'Sie wählen eine erste Anlaufstelle. Der Rabatt hängt von Wohnort, Kasse und Modell ab.',
            'Le premier contact est défini. Le rabais varie selon le domicile, la caisse et le modèle.',
            'Sceglie un primo contatto. Lo sconto sul premio varia per domicilio, cassa e modello.',
            'You agree to a first contact. The discount varies by location, insurer and model.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'bars',
          bars: [
            { value: 400, valueLabel: 'CHF 400', label: 'Standard' },
            { value: 360, valueLabel: 'CHF 360', label: 'Telmed' },
          ],
          highlight: 1,
          caption: localized(
            'Beispiel bei gleicher Franchise und Unfalldeckung. Die Balken zeigen die Monatsprämien.',
            'Exemple à franchise et couverture accidents identiques. Comparez les primes mensuelles.',
            'Esempio a parità di franchigia e copertura infortuni. Confronti i premi mensili.',
            'Example with the same deductible and accident cover. The bars show the monthly premiums.',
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
            'Auf priminfo.ch können Sie die Prämien für Ihren Wohnort vergleichen.',
            'Sur priminfo.ch, comparez les primes proposées pour votre lieu de domicile.',
            'Su priminfo.ch può confrontare i premi disponibili nel suo comune di domicilio.',
            'Use priminfo.ch to compare actual premiums where you live.',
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
            'Beim ersten Verstoss schickt Ihnen CSS Profit eine schriftliche Verwarnung.',
            'Au premier manquement, CSS Profit vous adresse un avertissement écrit.',
            'Alla prima violazione CSS Profit le invia un ammonimento scritto.',
            'For a first breach of the referral rule, CSS Profit sends you a written warning.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'amount',
          icon: 'bill',
          text: 'CHF 500',
          caption: localized(
            'Bei CSS Profit zahlen Sie ab dem zweiten Verstoss bis zu CHF 500 pro Rechnung selbst.',
            'Avec CSS Profit, dès le deuxième manquement, vous payez jusqu’à CHF 500 par facture.',
            'Con CSS Profit dalla seconda violazione paga di tasca propria fino a CHF 500 per fattura.',
            'With CSS Profit, from the second breach you pay up to CHF 500 per bill yourself.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'wallet',
          caption: localized(
            'Dieser Betrag zählt weder zur Franchise noch zum Selbstbehalt.',
            'Ce montant ne compte ni pour la franchise ni pour la quote-part.',
            'Questo importo non è conteggiato nella franchigia né nell’aliquota percentuale.',
            'This payment does not count towards your deductible or co-payment.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'change',
          caption: localized(
            'CSS kann Sie ab dem zweiten Verstoss auch ins Standardmodell umteilen.',
            'Dès le deuxième manquement, CSS peut aussi vous transférer au modèle standard.',
            'Dalla seconda violazione la CSS può anche trasferirla al modello standard.',
            'From the second breach, CSS may also move you to the standard model.',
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
            'Der Kundendienst klärt Ausnahmen. Details finden Sie im Reglement Ihres Modells.',
            'Le service clientèle précise les exceptions. Consultez le règlement de votre modèle.',
            'Il servizio clienti chiarisce le eccezioni. Trova i dettagli nel regolamento del modello.',
            'Customer service can clarify exceptions. Check your model’s rules for details.',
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
            'Beides geht direkt im Standardmodell und bei CSS Profit, Multimed und Telmed.',
            'Les deux sont en accès direct en modèle standard et avec CSS Profit, Multimed et Telmed.',
            'L’accesso diretto a entrambi vale nel modello standard e in CSS Profit, Multimed e Telmed.',
            'You can see both directly with the standard model and with CSS Profit, Multimed or Telmed.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'adult-woman', mark: 'yes', label: gynaecologist[l] },
            { icon: 'eye', mark: 'yes', label: eyeDoctor[l] },
          ],
          highlight: 0,
          caption: localized(
            'Das gilt für gynäkologische Vorsorge, Behandlungen und Schwangerschaftskontrollen.',
            'Cela inclut les contrôles et soins gynécologiques ainsi que les contrôles de grossesse.',
            'L’accesso diretto vale per controlli e cure ginecologiche e per i controlli in gravidanza.',
            'This includes gynaecological check-ups and treatment, as well as pregnancy check-ups.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'adult-woman', mark: 'yes', label: gynaecologist[l] },
            { icon: 'eye', mark: 'yes', label: eyeDoctor[l] },
          ],
          highlight: 1,
          caption: localized(
            'Auch für augenärztliche Untersuchungen und Behandlungen brauchen Sie keine Überweisung.',
            'Les examens et les traitements chez l’ophtalmologue sont aussi en accès direct.',
            'Può andare direttamente anche dall’oculista per esami e cure.',
            'You can also book eye examinations and treatment directly with an eye doctor.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'phone',
          caption: localized(
            'Anderes Modell? Prüfen Sie das Reglement oder fragen Sie vor dem Termin Ihre Anlaufstelle.',
            'Autre modèle ? Consultez son règlement ou demandez à votre interlocuteur avant la visite.',
            'Ha un altro modello? Consulti il regolamento o chieda al suo referente prima della visita.',
            'With another model, check its rules or ask your designated contact before booking.',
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
            'Brauchen Sie sofort medizinische Hilfe, warten Sie nicht auf eine Überweisung.',
            'Si votre état exige des soins immédiats, demandez de l’aide sans attendre un accord.',
            'Se ha bisogno di cure immediate, chieda aiuto senza aspettare un’autorizzazione.',
            'If you need immediate medical care, get help without waiting for a referral.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'timeline',
          points: [emergency[l], reportingDeadline[l]],
          span: [0, 1],
          caption: localized(
            'Bei CSS Profit, Multimed und Telmed den Notfall rasch melden, spätestens innert 10 Tagen.',
            'CSS Profit, Multimed et Telmed : signalez vite l’urgence, au plus tard dans les 10 jours.',
            'Con CSS Profit, Multimed e Telmed segnali l’urgenza appena possibile, entro 10 giorni.',
            'With CSS Profit, Multimed or Telmed, report the emergency promptly and within 10 days.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'app', label: 'myCSS' },
            {
              icon: 'chat',
              label: localized('Anlaufstelle', 'Interlocuteur', 'Referente', 'Contact point')[l],
            },
          ],
          caption: localized(
            'Melden Sie den Notfall in myCSS oder bei Ihrer Anlaufstelle. Besprechen Sie die Nachsorge.',
            'Signalez l’urgence dans myCSS ou à votre interlocuteur. Convenez avec lui du suivi.',
            'Segnali l’urgenza in myCSS o al suo referente. Concordi con lui i controlli successivi.',
            'Report it in myCSS or to your designated contact. Ask your contact about follow-up care.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'doctor',
          caption: localized(
            'Bei CSS HMO informieren Sie Ihren HMO-Arzt möglichst früh. Details im Modellreglement.',
            'Avec le HMO de CSS, prévenez vite votre médecin HMO. Voir le règlement de votre modèle.',
            'Con HMO della CSS informi appena possibile il medico HMO. I dettagli sono nel regolamento.',
            'With CSS HMO, notify your HMO doctor as soon as possible. See your model’s rules.',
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
          arrows: true,
          items: [
            { icon: 'person', label: you[l] },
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
              label: practiceListed[l],
            },
            {
              mark: 'question',
              label: localized(
                'Prämien verglichen?',
                'Primes comparées ?',
                'Premi confrontati?',
                'Premiums compared?',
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
            'Alle Modelle der Grundversicherung decken dieselben gesetzlichen Leistungen.',
            'Tous les modèles de l’assurance de base couvrent les mêmes prestations légales.',
            'Tutti i modelli dell’assicurazione di base coprono le stesse prestazioni di legge.',
            'All basic insurance models cover the same benefits under Swiss law.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'up',
          caption: localized(
            'Für freie Arztwahl zahlen Sie meist mehr Prämie als mit einer festen ersten Anlaufstelle.',
            'Le libre choix du médecin coûte généralement plus cher qu’un modèle avec premier contact.',
            'Con la libera scelta del medico il premio è di solito più alto che con un referente fisso.',
            'Free choice of doctor usually costs more than a model with a designated first contact.',
          )[l],
        },
      },
    ],
  },
];
