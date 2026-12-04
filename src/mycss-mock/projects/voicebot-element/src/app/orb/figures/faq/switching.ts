import { type FaqEntry, type ExampleLocale, type StoryStep, localized } from './types';

const marchEnd = localized('31. März', '31 mars', '31 mar.', '31 Mar');
const juneEnd = localized('30. Juni', '30 juin', '30 giu.', '30 Jun');
const julyStart = localized('1. Juli', '1er juil.', '1° lug.', '1 Jul');
const octoberEnd = localized('31. Okt.', '31 oct.', '31 ott.', '31 Oct');
const novemberEnd = localized('30. Nov.', '30 nov.', '30 nov.', '30 Nov');
const decemberEnd = localized('Ende Dez.', 'Fin déc.', 'Fine dic.', 'End Dec');
const januaryStart = localized('1. Jan.', '1er janv.', '1° gen.', '1 Jan');

const currentInsurer = localized('Alte Kasse', 'Ancienne caisse', 'Vecchia cassa', 'Old insurer');
const newInsurer = localized('Neue Kasse', 'Nouvelle caisse', 'Nuova cassa', 'New insurer');
const gp = localized('Hausarzt', 'Médecin traitant', 'Medico di base', 'GP');
const telmed = localized('Telmed', 'Télémédecine', 'Telemedicina', 'Telemedicine');
const basic = localized(
  'Grundversicherung',
  'Assurance de base',
  'Assicurazione di base',
  'Basic insurance',
);
const supplementary = localized(
  'Zusatzversicherung',
  'Complémentaire',
  'Complementare',
  'Supplementary',
);
const notice = localized('Kündigung', 'Résiliation', 'Disdetta', 'Notice');
const you = localized('Sie', 'Vous', 'Lei', 'You');

function annualSwitch(l: ExampleLocale): StoryStep[] {
  const points = [novemberEnd[l], januaryStart[l]];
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

function midyearSwitch(l: ExampleLocale): StoryStep[] {
  const points = [marchEnd[l], juneEnd[l], julyStart[l]];
  return [
    {
      seconds: 6,
      cue: {
        kind: 'icon',
        name: 'doctor',
        mark: 'yes',
        caption: localized(
          'Im Standardmodell mit freier Arztwahl ist ein Wechsel auf Ende Juni möglich.',
          'Le modèle standard avec libre choix du médecin permet de changer de caisse fin juin.',
          'Nel modello standard con libera scelta del medico si può cambiare cassa a fine giugno.',
          'With the standard model and free choice of doctor, you can switch at the end of June.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'row',
        items: [
          {
            icon: 'adult-woman',
            label: localized('Erwachsene', 'Adultes', 'Adulti', 'Adults')[l],
            amount: 'CHF 300',
          },
          {
            icon: 'family',
            label: localized('Kinder', 'Enfants', 'Bambini', 'Children')[l],
            amount: 'CHF 0',
          },
        ],
        caption: localized(
          'Nötig ist die ordentliche Franchise von CHF 300 für Erwachsene oder CHF 0 für Kinder.',
          'Il faut la franchise ordinaire de CHF 300 pour un adulte ou de CHF 0 pour un enfant.',
          'Serve anche la franchigia ordinaria di CHF 300 per gli adulti o CHF 0 per i bambini.',
          'You also need the standard deductible of CHF 300 for adults or CHF 0 for children.',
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
          'Die bisherige Kasse muss Ihre Kündigung bis 31. März erhalten.',
          'Votre caisse actuelle doit recevoir la résiliation au plus tard le 31 mars.',
          'La cassa attuale deve ricevere la disdetta entro il 31 marzo.',
          'Your current insurer must receive your notice by 31 March.',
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
          'Die bisherige Deckung endet am 30. Juni. Die neue beginnt am 1. Juli.',
          'La couverture actuelle prend fin le 30 juin. La nouvelle commence le 1er juillet.',
          'La copertura attuale termina il 30 giugno. La nuova inizia il 1° luglio.',
          'Your current cover ends on 30 June. Your new cover starts on 1 July.',
        )[l],
      },
    },
  ];
}

function sameBenefits(l: ExampleLocale): StoryStep[] {
  return [
    {
      seconds: 6,
      cue: {
        kind: 'row',
        items: [
          { icon: 'insurance', label: currentInsurer[l], mark: 'yes' },
          { icon: 'insurance', label: newInsurer[l], mark: 'yes' },
        ],
        caption: localized(
          'Jede Grundversicherung deckt dieselben gesetzlich vorgeschriebenen Leistungen.',
          'Toutes les caisses couvrent les mêmes prestations légales dans l’assurance de base.',
          'Tutte le casse coprono le stesse prestazioni di legge nell’assicurazione di base.',
          'Every basic insurer covers the same benefits set by law.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'icon',
        name: 'wallet',
        caption: localized(
          'Die Prämie kann sich beim Kassenwechsel ändern. Vergleichen Sie sie auf Priminfo.',
          'La prime peut changer d’une caisse à l’autre. Comparez les primes sur Priminfo.',
          'Il premio può cambiare da una cassa all’altra. Confronti i premi su Priminfo.',
          'Your premium can change when you switch insurers. Compare premiums on Priminfo.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'row',
        items: [
          { icon: 'doctor', label: gp[l] },
          { icon: 'phone', label: telmed[l] },
        ],
        caption: localized(
          'Je nach Modell gehen Sie zuerst zur Hausarztpraxis oder rufen die Telemedizin an.',
          'Selon le modèle, contactez d’abord votre médecin de famille ou la télémédecine.',
          'A seconda del modello, si rivolga prima al medico di famiglia o alla telemedicina.',
          'Depending on the model, your first contact may be your GP or a telemedicine service.',
        )[l],
      },
    },
  ];
}

function openAdmission(l: ExampleLocale): StoryStep[] {
  return [
    {
      seconds: 6,
      cue: {
        kind: 'icon',
        name: 'insurance',
        mark: 'yes',
        caption: localized(
          'Jede Kasse, die am Wohnort Grundversicherungen anbietet, muss Sie aufnehmen.',
          'Toute caisse qui propose l’assurance de base à votre domicile doit vous accepter.',
          'Ogni cassa che offre l’assicurazione di base dove risiede deve accettarla.',
          'Any insurer offering basic insurance where you live must accept you.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'row',
        items: [
          { icon: 'person', label: localized('Alter', 'Âge', 'Età', 'Age')[l] },
          { icon: 'health', label: localized('Gesundheit', 'Santé', 'Salute', 'Health')[l] },
        ],
        caption: localized(
          'Das gilt in jedem Alter, auch bei bestehender Krankheit und ohne Gesundheitsprüfung.',
          'La caisse vous accepte à tout âge, même en cas de maladie, sans examen de santé.',
          'Vale a ogni età, anche in caso di malattie preesistenti. Non serve un esame sanitario.',
          'This applies at any age, even with an existing illness. There is no health screening.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'layers',
        layers: [basic[l], supplementary[l]],
        highlight: 1,
        caption: localized(
          'Bei einer Zusatzversicherung darf die Kasse Gesundheitsfragen stellen und Sie ablehnen.',
          'Pour une complémentaire, la caisse peut poser des questions de santé et vous refuser.',
          'Per la complementare la cassa può fare domande sulla salute e rifiutare la domanda.',
          'For supplementary insurance, the insurer may ask health questions and decline you.',
        )[l],
      },
    },
  ];
}

function cancelBasic(l: ExampleLocale): StoryStep[] {
  return [
    {
      seconds: 6,
      cue: {
        kind: 'row',
        arrows: true,
        items: [
          { icon: 'letter', label: notice[l] },
          { icon: 'insurance', label: currentInsurer[l] },
        ],
        caption: localized(
          'Kündigen Sie die Grundversicherung schriftlich, am besten per Einschreiben.',
          'Résiliez l’assurance de base par écrit, de préférence par courrier recommandé.',
          'Disdica l’assicurazione di base per iscritto, preferibilmente per raccomandata.',
          'Cancel your basic policy in writing. Registered post gives you a record.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'timeline',
        points: [novemberEnd[l], januaryStart[l]],
        highlight: 0,
        caption: localized(
          'Für den üblichen Januarwechsel muss der Brief bis 30. November bei der Kasse sein.',
          'Pour changer en janvier, la lettre doit parvenir à la caisse au plus tard le 30 novembre.',
          'Per il cambio di gennaio la lettera deve arrivare alla cassa entro il 30 novembre.',
          'For the annual January switch, the letter must reach your insurer by 30 November.',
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
          { icon: 'enrol', label: newInsurer[l] },
        ],
        caption: localized(
          'Melden Sie sich gleichzeitig bei der neuen Kasse für die Grundversicherung an.',
          'Affiliez-vous en même temps à la nouvelle caisse pour l’assurance de base.',
          'Nel frattempo si iscriva alla nuova cassa per l’assicurazione di base.',
          'Apply for basic insurance with your new insurer at the same time.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'row',
        arrows: true,
        items: [
          { icon: 'insurance', label: newInsurer[l] },
          { icon: 'insurance', label: currentInsurer[l] },
        ],
        arrowLabels: [localized('Zusage', 'Accord', 'Conferma', 'Confirms')[l]],
        caption: localized(
          'Sie bleiben gedeckt, bis die neue Kasse der alten die lückenlose Deckung bestätigt.',
          'L’ancienne caisse vous couvre jusqu’à ce que la nouvelle lui confirme la prise en charge.',
          'La vecchia cassa la copre finché la nuova le conferma la continuità della copertura.',
          'Your current insurer covers you until the new one confirms there will be no gap.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'icon',
        name: 'bill',
        mark: 'question',
        caption: localized(
          'Bis Ende November gemahnte Schulden? Für den Januarwechsel bis Ende Dezember begleichen.',
          'Rappel reçu d’ici fin novembre ? Payez d’ici fin décembre pour changer en janvier.',
          'Sollecito entro fine novembre? Per cambiare a gennaio, paghi entro fine dicembre.',
          'A payment reminder by 30 November? Settle the debt by 31 December to switch in January.',
        )[l],
      },
    },
  ];
}

function changeModel(l: ExampleLocale): StoryStep[] {
  return [
    {
      seconds: 6,
      cue: {
        kind: 'row',
        arrows: true,
        items: [
          {
            icon: 'doctor',
            label: localized('Freie Arztwahl', 'Libre choix', 'Libera scelta', 'Free choice')[l],
          },
          { icon: 'home', label: gp[l] },
        ],
        caption: localized(
          'Bei derselben Kasse können Sie von freier Arztwahl jederzeit ins Hausarztmodell wechseln.',
          'Au sein de la même caisse, passez à tout moment du libre choix au médecin de famille.',
          'Con la stessa cassa può passare in ogni momento dalla libera scelta al medico di famiglia.',
          'With the same insurer, you can move from free choice of doctor to a GP model at any time.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'row',
        arrows: true,
        items: [
          { icon: 'home', label: gp[l] },
          { icon: 'phone', label: telmed[l] },
        ],
        caption: localized(
          'Schon im Hausarztmodell? Sie können zum Beispiel am 1. Januar zu Telmed wechseln.',
          'Du modèle du médecin de famille, vous pouvez passer à la télémédecine le 1er janvier.',
          'Ha già il modello del medico di famiglia? Può passare alla telemedicina il 1° gennaio.',
          'Already in a GP model? You can switch to a telemedicine model on 1 January.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'timeline',
        points: [novemberEnd[l], januaryStart[l]],
        span: [0, 1],
        caption: localized(
          'Wollen Sie das Hausarztmodell verlassen, muss Ihr Brief bis 30. November eintreffen.',
          'Pour quitter ce modèle, votre caisse doit recevoir la demande écrite d’ici au 30 novembre.',
          'Per uscire dal modello, la domanda scritta deve arrivare alla cassa entro il 30 novembre.',
          'To leave the GP model, your written request must reach the insurer by 30 November.',
        )[l],
      },
    },
  ];
}

function changeDeductible(l: ExampleLocale): StoryStep[] {
  const points = [novemberEnd[l], decemberEnd[l], januaryStart[l]];
  return [
    {
      seconds: 6,
      cue: {
        kind: 'timeline',
        points,
        highlight: 2,
        caption: localized(
          'Eine neue Franchise gilt immer ab 1. Januar, auch wenn Sie die Kasse behalten.',
          'Une nouvelle franchise prend effet le 1er janvier, même si vous gardez la même caisse.',
          'La nuova franchigia vale dal 1° gennaio, anche se rimane con la stessa cassa.',
          'Your new deductible takes effect on 1 January, even if you stay with the same insurer.',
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
          'Tiefere Franchise? Ihr schriftlicher Antrag muss bis 30. November bei der Kasse sein.',
          'Pour la baisser, votre caisse doit recevoir votre demande écrite d’ici au 30 novembre.',
          'Per ridurla, la cassa deve ricevere la richiesta scritta entro il 30 novembre.',
          'For a lower deductible, your written request must reach the insurer by 30 November.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'timeline',
        points,
        highlight: 1,
        caption: localized(
          'Höhere Franchise? Melden Sie sie bis Ende Dezember, am besten schon Mitte Monat.',
          'Pour l’augmenter, prévenez la caisse avant fin décembre, de préférence dès la mi-décembre.',
          'Per alzare la franchigia, avvisi la cassa entro fine dicembre, meglio già a metà mese.',
          'For a higher deductible, tell the insurer by the end of December, ideally by mid-month.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'row',
        items: [
          { icon: 'down', label: localized('Prämie', 'Prime', 'Premio', 'Premium')[l] },
          { icon: 'up', label: localized('Franchise', 'Franchise', 'Franchigia', 'Deductible')[l] },
        ],
        caption: localized(
          'Eine höhere Franchise senkt die Prämie. Bei Krankheit zahlen Sie zuerst mehr selbst.',
          'Une franchise plus élevée réduit la prime. En cas de maladie, vous payez plus vous-même.',
          'Una franchigia più alta riduce il premio. Se si ammala, paga di più di tasca propria.',
          'A higher deductible lowers your premium. If you need care, you pay more yourself first.',
        )[l],
      },
    },
  ];
}

function keepSupplementary(l: ExampleLocale): StoryStep[] {
  const layers = [basic[l], supplementary[l]];
  return [
    {
      seconds: 5,
      cue: {
        kind: 'layers',
        layers,
        highlight: 0,
        caption: localized(
          'Ja. Sie können allein die Grundversicherung wechseln.',
          'Oui. Vous pouvez changer uniquement d’assurance de base.',
          'Sì. Può cambiare solo l’assicurazione di base.',
          'Yes. You can switch just your basic insurance.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'layers',
        layers,
        highlight: 1,
        caption: localized(
          'Die Zusatzversicherung ist ein eigener Vertrag. Sie kann bei Ihrer alten Kasse bleiben.',
          'La complémentaire a son propre contrat. Vous pouvez la garder auprès de l’ancienne caisse.',
          'La complementare è un contratto separato e può restare presso la vecchia cassa.',
          'Supplementary cover is a separate contract. You can keep it with your current insurer.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'icon',
        name: 'letter',
        caption: localized(
          'Schreiben Sie in die Kündigung, dass Sie nur die Grundversicherung kündigen.',
          'Précisez dans votre lettre que vous résiliez uniquement l’assurance de base.',
          'Nella lettera precisi che disdice solo l’assicurazione di base.',
          'In your letter, specify that you are cancelling only the basic policy.',
        )[l],
      },
    },
  ];
}

function cancelSupplementary(l: ExampleLocale): StoryStep[] {
  return [
    {
      seconds: 6,
      cue: {
        kind: 'checklist',
        items: [
          {
            mark: 'question',
            label: localized(
              'Vertragsende',
              'Échéance du contrat',
              'Scadenza del contratto',
              'Policy end date',
            )[l],
          },
          {
            mark: 'question',
            label: localized(
              'Kündigungsfrist',
              'Délai de résiliation',
              'Termine di disdetta',
              'Notice period',
            )[l],
          },
        ],
        caption: localized(
          'Prüfen Sie in Police und Bedingungen den Kündigungstermin und die Kündigungsfrist.',
          'Vérifiez dans la police et les conditions à quelle date résilier et avec quel préavis.',
          'Controlli nella polizza e nelle condizioni la data di scadenza e il preavviso richiesto.',
          'Check the policy and its terms for the cancellation date and the notice required.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'timeline',
        points: [
          localized('3 Monate', '3 mois', '3 mesi', '3 months')[l],
          localized('Ende', 'Fin', 'Fine', 'Year end')[l],
        ],
        span: [0, 1],
        caption: localized(
          'Ab dem 3. Jahr können Sie mit 3 Monaten Frist auf Ende des Versicherungsjahres kündigen.',
          'Dès la 3e année, un préavis de 3 mois suffit pour résilier en fin d’année d’assurance.',
          'Dal 3° anno può disdire a fine anno assicurativo con 3 mesi di preavviso.',
          'From the end of policy year 3, you can cancel at a policy year end with 3 months’ notice.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'icon',
        name: 'approval',
        mark: 'yes',
        caption: localized(
          'Möchten Sie Ersatz? Warten Sie vor der Kündigung auf die schriftliche Aufnahmebestätigung.',
          'Si vous changez de complémentaire, attendez l’acceptation écrite avant de résilier.',
          'Se cambia complementare, attenda la conferma scritta di ammissione prima di disdire.',
          'If switching, get written acceptance for your new supplementary cover before cancelling.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'row',
        arrows: true,
        items: [
          { icon: 'letter', label: notice[l] },
          { icon: 'insurance', label: currentInsurer[l] },
        ],
        caption: localized(
          'Senden Sie die Kündigung schriftlich und so früh, dass sie fristgerecht eintrifft.',
          'Envoyez votre résiliation par écrit assez tôt pour qu’elle arrive dans le délai.',
          'Invii la disdetta scritta in tempo perché la cassa la riceva entro il termine.',
          'Send written notice early enough for it to reach the insurer by your policy’s deadline.',
        )[l],
      },
    },
  ];
}

function lateNotice(l: ExampleLocale): StoryStep[] {
  return [
    {
      seconds: 6,
      cue: {
        kind: 'timeline',
        points: [octoberEnd[l], januaryStart[l]],
        span: [0, 1],
        caption: localized(
          'Bis 31. Oktober muss die Kasse Ihnen die Januarprämie und Ihr Kündigungsrecht mitteilen.',
          'La caisse doit annoncer la prime de janvier et le droit de résilier d’ici au 31 octobre.',
          'Entro il 31 ottobre la cassa deve indicarle il premio di gennaio e il diritto di disdetta.',
          'The insurer must tell you the January premium and your right to cancel by 31 October.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'row',
        items: [
          { icon: 'letter', label: localized('Brief', 'Courrier', 'Lettera', 'Letter')[l] },
          { icon: 'app', label: localized('Kundenportal', 'Portail', 'Portale', 'Portal')[l] },
        ],
        caption: localized(
          'Wann kam die Mitteilung an? Späteres Öffnen im Portal verlängert die Frist nicht.',
          'Quand l’avis est-il arrivé ? L’ouvrir plus tard sur le portail ne prolonge pas le délai.',
          'Quando è arrivato l’avviso? Aprirlo dopo nel portale non prolunga il termine.',
          'Check when it arrived. Opening a timely portal notice later does not extend your deadline.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'icon',
        name: 'letter',
        caption: localized(
          'Bei verspäteter Mitteilung muss Ihre Kündigung innert eines Monats nach Erhalt eintreffen.',
          'Si l’avis est tardif, votre caisse doit recevoir le congé dans le mois suivant cet avis.',
          'Se l’avviso è tardivo, la disdetta deve arrivare alla cassa entro un mese dal ricevimento.',
          'If it arrived late, the insurer must get your cancellation within a month of receipt.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'timeline',
        points: [
          localized('2. Feb.', '2 févr.', '2 feb.', '2 Feb')[l],
          localized('18. Feb.', '18 févr.', '18 feb.', '18 Feb')[l],
          localized('31. März', '31 mars', '31 mar.', '31 Mar')[l],
        ],
        highlight: 2,
        caption: localized(
          'Beispiel: Prämie am 2. Feb. mitgeteilt, Kündigung am 18. Feb. erhalten, Ende am 31. März.',
          'Exemple : avis le 2 février, résiliation reçue le 18 février, fin du contrat le 31 mars.',
          'Esempio: avviso il 2 febbraio, disdetta ricevuta il 18, fine contratto il 31 marzo.',
          'Example: premium notice on 2 Feb, cancellation received on 18 Feb, policy ends on 31 Mar.',
        )[l],
      },
    },
    {
      seconds: 6,
      cue: {
        kind: 'row',
        arrows: true,
        items: [
          { icon: 'mail-open', label: localized('Beleg', 'Preuve', 'Prova', 'Proof')[l] },
          { icon: 'chat', label: localized('Kasse', 'Caisse', 'Cassa', 'Insurer')[l] },
        ],
        caption: localized(
          'Behalten Sie den Zustellbeleg. Lassen Sie sich den Wechseltermin schriftlich bestätigen.',
          'Gardez la preuve de réception et demandez la date du changement par écrit.',
          'Conservi la prova della consegna e chieda conferma scritta della data del cambio.',
          'Keep proof of delivery and ask your insurer to confirm your switch date in writing.',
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
    steps: midyearSwitch,
  },
  {
    id: 'switching-03',
    question: localized(
      'Verliere ich Leistungen, wenn ich die Grundversicherung wechsle?',
      'Vais-je perdre des prestations si je change d’assureur pour la base ?',
      'Perdo delle prestazioni se cambio assicuratore per l’assicurazione di base?',
      'Do I lose anything when I switch basic insurer?',
    ),
    steps: sameBenefits,
  },
  {
    id: 'switching-04',
    question: localized(
      'Kann mich eine Krankenkasse für die Grundversicherung ablehnen?',
      'Une caisse peut-elle refuser de m’assurer pour l’assurance de base ?',
      'Una cassa malati può rifiutarmi per l’assicurazione di base?',
      'Can an insurer refuse me for basic insurance?',
    ),
    steps: openAdmission,
  },
  {
    id: 'switching-05',
    question: localized(
      'Wie kündige ich meine Grundversicherung?',
      'Comment résilier mon assurance de base ?',
      'Come posso disdire la mia assicurazione di base?',
      'How do I cancel my basic insurance?',
    ),
    steps: cancelBasic,
  },
  {
    id: 'switching-06',
    question: localized(
      'Kann ich mein Versicherungsmodell wechseln?',
      'Puis-je changer de modèle d’assurance ?',
      'Posso cambiare modello assicurativo?',
      'Can I change my insurance model?',
    ),
    steps: changeModel,
  },
  {
    id: 'switching-07',
    question: localized(
      'Wann kann ich meine Franchise erhöhen oder senken?',
      'Quand puis-je augmenter ou diminuer ma franchise ?',
      'Quando posso aumentare o ridurre la franchigia?',
      'When can I raise or lower my deductible?',
    ),
    steps: changeDeductible,
  },
  {
    id: 'switching-08',
    question: localized(
      'Kann ich meine Zusatzversicherung behalten, wenn ich die Grundversicherung wechsle?',
      'Puis-je garder ma complémentaire si je change d’assureur pour la base ?',
      'Posso mantenere la complementare se cambio assicuratore per la base?',
      'Can I keep my supplementary insurance when I switch basic insurer?',
    ),
    steps: keepSupplementary,
  },
  {
    id: 'switching-09',
    question: localized(
      'Wie kündige ich eine Zusatzversicherung?',
      'Comment résilier une assurance complémentaire ?',
      'Come posso disdire un’assicurazione complementare?',
      'How do I cancel a supplementary insurance?',
    ),
    steps: cancelSupplementary,
  },
  {
    id: 'switching-10',
    question: localized(
      'Meine Prämienmitteilung kam zu spät. Was nun?',
      'Mon avis de prime est arrivé en retard. Que faire ?',
      'La comunicazione del premio è arrivata in ritardo. Cosa posso fare?',
      'My premium notice came late: what now?',
    ),
    steps: lateNotice,
  },
];
