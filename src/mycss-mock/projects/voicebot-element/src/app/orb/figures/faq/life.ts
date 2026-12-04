import { type FaqEntry, localized } from './types';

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
            localized('Woche 13', 'Sem. 13', 'Sett. 13', 'Week 13')[l],
            localized('Geburt', 'Jour J', 'Nascita', 'Birth')[l],
            localized('+8 Wochen', '+8 sem.', '+8 sett.', '+8 weeks')[l],
          ],
          span: [0, 2],
          caption: localized(
            '2026 gilt das bei Krankheit ab der 13. Schwangerschaftswoche bis 8 Wochen nach der Geburt.',
            'En 2026, cela vaut en cas de maladie de la 13e semaine à 8 semaines après la naissance.',
            'Nel 2026 vale anche per le cure di malattia dalla 13ª settimana a 8 settimane dal parto.',
            'In 2026, illness care is also exempt from week 13 until 8 weeks after birth.',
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
            { icon: 'insurance', label: localized('Kasse', 'Caisse', 'Cassa', 'Insurer')[l] },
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
          kind: 'icon',
          name: 'calendar',
          mark: 'partly',
          caption: localized(
            'Bei verspäteter Anmeldung beginnt die Deckung erst am Tag des Beitritts.',
            'Si l’inscription est tardive, la couverture débute le jour de l’affiliation.',
            'In caso di iscrizione tardiva, la copertura inizia solo il giorno dell’affiliazione.',
            'If enrolment is late, cover starts only on the date of enrolment.',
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
            'Indiquez à la caisse votre nouvelle adresse et la date du déménagement, p. ex. via myCSS.',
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
      'Sono appena arrivato in Svizzera. Entro quando devo assicurarmi?',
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
            { icon: 'insurance', label: localized('Kasse', 'Caisse', 'Cassa', 'Insurer')[l] },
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
            'Dès le 1er janvier de l’année de ses 19 ans, votre enfant paie la prime jeune adulte.',
            'Dal 1° gennaio dell’anno in cui compie 19 anni, suo figlio paga il premio giovani adulti.',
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
          kind: 'timeline',
          points: ['0–18', '19–25', '26+'],
          highlight: 2,
          caption: localized(
            'Ab 1. Januar des Jahres, in dem Ihr Kind 26 wird, gilt die reguläre Erwachsenenprämie.',
            'Dès le 1er janvier de l’année de ses 26 ans, votre enfant paie la prime adulte ordinaire.',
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
              label: localized('Ausbildung', 'Formation', 'Formazione', 'Education')[l],
            },
            { icon: 'place', label: localized('Kanton', 'Canton', 'Cantone', 'Canton')[l] },
          ],
          arrows: true,
          caption: localized(
            'In Ausbildung? Fragen Sie beim Kanton nach Prämienverbilligung. Das Einkommen zählt mit.',
            'En formation ? Demandez au canton si vous avez droit à un subside selon vos revenus.',
            'È in formazione? Chieda al Cantone se il suo reddito dà diritto a una riduzione dei premi.',
            'In education or training? Ask your canton about premium subsidies based on income.',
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
              icon: 'hospital',
              label: localized('Überweisung', 'Orientation', 'Invio', 'Referral')[l],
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
          kind: 'row',
          items: [
            { icon: 'down', label: localized('Prämie', 'Prime', 'Premio', 'Premium')[l] },
            {
              icon: 'up',
              label: localized('Franchise', 'Franchise', 'Franchigia', 'Deductible')[l],
            },
          ],
          caption: localized(
            'Eine höhere Franchise senkt die Prämie. Bei Krankheit zahlen Sie zuerst mehr selbst.',
            'Une franchise plus élevée réduit la prime. En cas de maladie, vous payez plus vous-même.',
            'Una franchigia più alta riduce il premio. Se si ammala, paga di più di tasca propria.',
            'A higher deductible lowers your premium. If you need care, you pay more of the bill first.',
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
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'work', label: localized('Arbeitgeber', 'Employeur', 'Datore', 'Employer')[l] },
            {
              icon: 'accident',
              label: localized('Unfall', 'Accident', 'Infortuni', 'Accidents')[l],
            },
          ],
          caption: localized(
            'Waren Freizeitunfälle über die Arbeit gedeckt? Fragen Sie, wann diese Deckung endet.',
            'Les accidents de loisirs étaient couverts par l’employeur ? Vérifiez la date de fin.',
            'Lavorando era coperto per gli infortuni nel tempo libero? Verifichi fino a quando.',
            'Were off-duty accidents covered through work? Ask when that cover ends.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            {
              icon: 'accident',
              label: localized('Unfall', 'Accident', 'Infortuni', 'Accidents')[l],
            },
            { icon: 'insurance', label: localized('Kasse', 'Caisse', 'Cassa', 'Insurer')[l] },
          ],
          arrows: true,
          caption: localized(
            'Endet der Unfallschutz ohne Ersatz, schliessen Sie Unfall ab dann bei Ihrer Kasse ein.',
            'Si cette couverture prend fin sans relais, incluez dès cette date l’accident dans la base.',
            'Se la copertura termina senza un’alternativa, includa da allora gli infortuni nella base.',
            'If you have no replacement accident cover, arrange it with your health insurer from then.',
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
          kind: 'row',
          items: [
            {
              icon: 'calendar',
              label: localized('Todestag', 'Jour du décès', 'Decesso', 'Date of death')[l],
            },
            { icon: 'insurance', label: localized('Kasse', 'Caisse', 'Cassa', 'Insurer')[l] },
          ],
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
            { icon: 'insurance', label: localized('Kasse', 'Caisse', 'Cassa', 'Insurer')[l] },
          ],
          arrows: true,
          caption: localized(
            'Melden Sie den Todesfall der CSS mit einer Kopie der Todesurkunde oder der Todesanzeige.',
            'Signalez le décès à la CSS avec une copie de l’acte de décès ou de l’avis mortuaire.',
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
            {
              icon: 'document',
              label: localized('Nachweis', 'Attestation', 'Attestato', 'Proof')[l],
            },
            { icon: 'insurance', label: localized('Kasse', 'Caisse', 'Cassa', 'Insurer')[l] },
          ],
          arrows: true,
          caption: localized(
            'Mit Nachweis können Sie die Unfalldeckung bei der Kasse schriftlich sistieren lassen.',
            'Avec un justificatif, demandez par écrit à la caisse de suspendre la couverture accidents.',
            'Con un attestato chieda alla cassa per iscritto di sospendere la copertura infortuni.',
            'Send proof to your health insurer and ask in writing to suspend its accident cover.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'accident',
          mark: 'question',
          caption: localized(
            'Überall unter 8 Wochenstunden? Ohne anderen Freizeitschutz bleibt Unfall bei der Kasse.',
            'Moins de 8 h par employeur ? Sans autre couverture loisirs, gardez celle de la base.',
            'Meno di 8 ore per datore? Senza altra copertura nel tempo libero, tenga quella di base.',
            'Under 8 hours a week with each employer? Keep accident cover unless covered elsewhere.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'timeline',
          points: [
            localized('Lohn endet', 'Fin du droit', 'Fine paga', 'Pay ends')[l],
            localized('+31 Tage', '+31 jours', '+31 giorni', '+31 days')[l],
          ],
          span: [0, 1],
          caption: localized(
            'Der Freizeitschutz endet 31 Tage nach Ende des Anspruchs auf mindestens den halben Lohn.',
            'La couverture loisirs cesse 31 jours après la fin du droit à au moins un demi-salaire.',
            'Il tempo libero resta coperto per 31 giorni dalla fine del diritto ad almeno metà salario.',
            'Off-duty cover ends 31 days after the last day you are entitled to at least half your pay.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'work', label: localized('Arbeitgeber', 'Employeur', 'Datore', 'Employer')[l] },
            { icon: 'insurance', label: localized('Kasse', 'Caisse', 'Cassa', 'Insurer')[l] },
          ],
          arrows: true,
          caption: localized(
            'Ohne anschliessenden Unfallschutz schliessen Sie Unfall ab Fristende bei der Kasse ein.',
            'Sans autre couverture, faites inclure l’accident dans la base dès la fin du délai.',
            'Se non subentra un’altra copertura, includa gli infortuni nella base alla scadenza.',
            'If no other accident cover takes over, arrange cover with your health insurer from then.',
          )[l],
        },
      },
    ],
  },
];
