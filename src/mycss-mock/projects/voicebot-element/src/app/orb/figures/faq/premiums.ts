import { type FaqEntry, localized } from './types';

export const premiums: FaqEntry[] = [
  {
    id: 'premiums-01',
    question: localized(
      'Wie wird meine Prämie berechnet?',
      'Comment ma prime est-elle calculée ?',
      'Come viene calcolato il mio premio?',
      'How is my premium worked out?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'row',
          items: [
            { icon: 'map', label: localized('Wohnort', 'Domicile', 'Domicilio', 'Home')[l] },
            { icon: 'person', label: localized('Alter', 'Âge', 'Età', 'Age')[l] },
            { icon: 'insurance', label: 'CSS' },
          ],
          caption: localized(
            'Wohnort, Altersgruppe und Krankenkasse bestimmen den Ausgangstarif.',
            'Le tarif de départ dépend du domicile, de la tranche d’âge et de la caisse.',
            'La tariffa di partenza dipende da domicilio, fascia d’età e cassa malati.',
            'Your home region, age group and insurer determine your starting rate.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'row',
          items: [
            {
              icon: 'wallet',
              label: localized('Franchise', 'Franchise', 'Franchigia', 'Deductible')[l],
            },
            { icon: 'doctor', label: localized('Hausarzt', 'Médecin', 'Medico', 'GP')[l] },
          ],
          caption: localized(
            'Eine höhere Franchise oder ein Hausarztmodell kann die Prämie senken.',
            'Une franchise plus élevée ou un modèle du médecin de famille peut réduire la prime.',
            'Una franchigia più alta o un modello del medico di famiglia può ridurre il premio.',
            'A higher deductible or a family doctor model can lower the premium.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'row',
          items: [
            {
              icon: 'shield',
              label: localized('Mit Unfall', 'Avec accidents', 'Con infortuni', 'With accidents')[
                l
              ],
              mark: 'yes',
            },
            {
              icon: 'shield',
              label: localized(
                'Ohne Unfall',
                'Sans accidents',
                'Senza infortuni',
                'Without accidents',
              )[l],
              mark: 'no',
            },
          ],
          caption: localized(
            'Deckt der Arbeitgeber auch Freizeitunfälle, können Sie Unfall bei der Kasse ausschliessen.',
            'Si l’employeur couvre aussi les accidents de loisirs, la caisse peut retirer cette option.',
            'Con copertura aziendale anche nel tempo libero, può escludere gli infortuni dalla base.',
            'If your employer covers leisure accidents too, you can remove accident cover at CSS.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'premiums-02',
    question: localized(
      'Warum steigt meine Prämie?',
      'Pourquoi ma prime augmente-t-elle ?',
      'Perché il mio premio aumenta?',
      'Why does my premium go up?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            {
              icon: 'group',
              label: localized('Versicherte', 'Assurés', 'Assicurati', 'Insured')[l],
            },
            { icon: 'bill', label: localized('Kosten', 'Coûts', 'Costi', 'Costs')[l] },
          ],
          caption: localized(
            'Die Kasse schätzt, was die Behandlungen ihrer Versicherten im Kanton kosten werden.',
            'La caisse estime le coût des soins de ses assurés dans le canton pour l’année à venir.',
            'La cassa stima quanto costeranno le cure dei suoi assicurati nel Cantone.',
            'The insurer forecasts the cost of care for everyone it insures in the canton.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'treatment', label: localized('Behandlungen', 'Soins', 'Cure', 'Care')[l] },
            { icon: 'up', label: localized('Prämie', 'Prime', 'Premio', 'Premium')[l] },
          ],
          caption: localized(
            'Mehr Behandlungen oder teurere Medikamente können Kosten und Prämien erhöhen.',
            'Des soins plus fréquents ou des médicaments plus chers peuvent faire monter les primes.',
            'Cure più frequenti o medicamenti più costosi possono far salire i premi.',
            'More treatments or pricier medicines can drive up costs and premiums.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'shield',
          mark: 'yes',
          caption: localized(
            'Das BAG genehmigt die Prämien jeder Kasse. Sie können auch ohne Arztbesuch steigen.',
            'L’OFSP approuve les primes de chaque caisse. Elles peuvent monter même sans consultation.',
            'L’UFSP approva i premi di ogni cassa. Possono salire anche senza visite mediche.',
            'The federal health office approves premiums. They can rise even if you had no treatment.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'checklist',
          items: [
            {
              mark: 'question',
              label: localized(
                'Alter 19 oder 26',
                'Âge de 19 ou 26 ans',
                'Età di 19 o 26 anni',
                'Age 19 or 26',
              )[l],
            },
            { mark: 'question', label: localized('Umzug', 'Déménagement', 'Trasloco', 'Move')[l] },
          ],
          caption: localized(
            'Altersgruppe oder Umzug können die Prämie erhöhen. Vergleichen Sie auf Priminfo.',
            'À 19 ou 26 ans ou après un déménagement, la prime peut monter. Comparez sur Priminfo.',
            'A 19 o 26 anni o dopo un trasloco il premio può salire. Confronti i premi su Priminfo.',
            'Turning 19 or 26 or moving regions can raise your premium. Compare prices on Priminfo.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'bill',
          mark: 'question',
          caption: localized(
            'Fällt die kantonale Verbilligung weg, steigt Ihr Anteil an der Rechnung.',
            'Si le subside cantonal prend fin, votre part de la facture augmente.',
            'Se termina la riduzione cantonale, aumenta la sua parte della fattura.',
            'If your cantonal subsidy ends, your share of the premium bill increases.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'premiums-03',
    question: localized(
      'Kann ich von meinem Kanton eine Prämienverbilligung erhalten?',
      'Puis-je obtenir une réduction de prime de mon canton ?',
      'Posso ottenere una riduzione del premio dal mio Cantone?',
      'Can I get a premium reduction from my canton?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'wallet', label: localized('Einkommen', 'Revenu', 'Reddito', 'Income')[l] },
            { icon: 'map', label: localized('Kanton', 'Canton', 'Cantone', 'Canton')[l] },
          ],
          caption: localized(
            'Bei tiefem Einkommen ist eine Verbilligung möglich. Der Wohnkanton entscheidet.',
            'Si vos revenus sont modestes, votre canton de domicile peut vous accorder un subside.',
            'Se il reddito è modesto, il Cantone di domicilio può concedere una riduzione.',
            'If your income is modest, your canton of residence may grant a subsidy.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'checklist',
          items: [
            {
              mark: 'question',
              label: localized(
                'Antrag nötig?',
                'Demande nécessaire ?',
                'Serve una domanda?',
                'Need to apply?',
              )[l],
            },
            {
              mark: 'question',
              label: localized('Frist?', 'Quel délai ?', 'Entro quando?', 'Deadline?')[l],
            },
          ],
          caption: localized(
            'Manche Kantone prüfen automatisch. Fragen Sie die kantonale Stelle nach Antrag und Frist.',
            'Certains cantons examinent le droit d’office. Vérifiez la démarche et le délai au canton.',
            'Alcuni Cantoni verificano il diritto d’ufficio. Chieda se e quando fare domanda.',
            'Some cantons check automatically. Ask your cantonal office how and when to apply.',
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
              icon: 'map',
              amount: 'CHF 100',
              label: localized('Kanton', 'Canton', 'Cantone', 'Canton')[l],
            },
            { icon: 'insurance', label: 'CSS' },
          ],
          caption: localized(
            'Beispiel mit CHF 400 Monatsprämie. Der Kanton zahlt CHF 100 direkt an die Kasse.',
            'Exemple avec une prime de CHF 400 par mois. Le canton verse CHF 100 à la caisse.',
            'Esempio con un premio mensile di CHF 400. Il Cantone versa CHF 100 alla cassa.',
            'Example with a CHF 400 monthly premium. The canton pays CHF 100 directly to the insurer.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'split',
          parts: [
            {
              value: 100,
              label: localized('Kanton 100', 'Canton 100', 'Cantone 100', 'Canton 100')[l],
            },
            { value: 300, label: localized('Sie 300', 'Vous 300', 'Lei 300', 'You 300')[l] },
          ],
          highlight: 1,
          caption: localized(
            'Auf Ihrer Prämienrechnung bleiben im Beispiel CHF 300 für diesen Monat.',
            'Dans cet exemple, vous payez CHF 300 ce mois-ci.',
            'Nell’esempio lei paga CHF 300 per quel mese.',
            'In this example, your premium bill for that month comes to CHF 300.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'row',
          items: [
            {
              icon: 'family',
              label: localized('Kinder', 'Enfants', 'Figli', 'Children')[l],
              amount: '80%',
            },
            {
              icon: 'education',
              label: localized(
                '19–25 in Ausbildung',
                '19–25 en formation',
                '19–25 in formazione',
                '19–25 in education',
              )[l],
              amount: '50%',
            },
          ],
          caption: localized(
            'Bei tiefem bis mittlerem Familieneinkommen gelten diese Mindestverbilligungen.',
            'Ces réductions minimales concernent les familles à revenu faible ou moyen.',
            'Queste riduzioni minime si applicano alle famiglie con redditi bassi o medi.',
            'These minimum reductions apply to low- and middle-income families.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'premiums-04',
    question: localized(
      'Warum unterscheiden sich die Prämien je nach Kanton und Region?',
      'Pourquoi les primes varient-elles selon le canton et la région ?',
      'Perché i premi variano a seconda del Cantone e della regione?',
      'Why do premiums differ between cantons and regions?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            {
              icon: 'doctor',
              label: localized('Arztpraxen', 'Cabinets', 'Studi medici', 'Practices')[l],
            },
            { icon: 'bill', label: localized('Kosten', 'Coûts', 'Costi', 'Costs')[l] },
          ],
          caption: localized(
            'Mehr Arztpraxen und mehr Behandlungen können die Kosten und Prämien im Kanton erhöhen.',
            'Le nombre de cabinets et de soins varie selon le canton, ce qui influe sur les primes.',
            'Il numero di studi medici e di cure varia da Cantone a Cantone e incide sui premi.',
            'The number of practices and treatments varies by canton. This affects costs and premiums.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'units',
          icon: 'map',
          total: 3,
          active: 1,
          caption: localized(
            'Ein Kanton hat bis zu drei Prämienregionen. Die Prämien können je nach Region variieren.',
            'Un canton compte jusqu’à trois régions de primes. Les primes peuvent varier entre elles.',
            'Ogni Cantone ha fino a tre regioni di premio. I premi possono variare da una all’altra.',
            'A canton can have up to three premium regions. Premiums can differ between them.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'home', label: localized('Gemeinde', 'Commune', 'Comune', 'Town')[l] },
            { icon: 'calculator', label: 'Priminfo' },
          ],
          caption: localized(
            'Ihre Wohngemeinde bestimmt die Region. Auf Priminfo finden Sie die Prämien für diesen Ort.',
            'Votre commune de domicile détermine la région. Priminfo indique les primes de ce lieu.',
            'Il Comune di domicilio determina la regione. Priminfo mostra i premi per quel Comune.',
            'Your municipality determines your region. Look it up on Priminfo to see local premiums.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'premiums-05',
    question: localized(
      'Sind die Prämien für Kinder und junge Erwachsene tiefer?',
      'Les primes sont-elles plus basses pour les enfants et les jeunes adultes ?',
      'I premi sono più bassi per bambini e giovani adulti?',
      'Are premiums lower for children and young adults?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'timeline',
          points: ['0–18', '19–25', '26+'],
          highlight: 0,
          caption: localized(
            'Kinder haben den tiefsten Tarif. Er gilt bis Ende des Jahres, in dem sie 18 werden.',
            'Le tarif enfant est le plus bas. Il vaut jusqu’à la fin de l’année des 18 ans.',
            'I bambini pagano la tariffa più bassa fino alla fine dell’anno in cui compiono 18 anni.',
            'Children pay the lowest rate through the end of the year they turn 18.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'timeline',
          points: ['0–18', '19–25', '26+'],
          highlight: 1,
          caption: localized(
            'Ab dem folgenden Januar gilt der Tarif für 19- bis 25-Jährige. Er liegt unter dem ab 26.',
            'Dès le mois de janvier suivant, le tarif est inférieur à celui des 26 ans et plus.',
            'Dal gennaio successivo vale la tariffa giovani adulti, più bassa di quella per adulti.',
            'From the following January, the young adult rate applies. It is below the adult rate.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'timeline',
          points: ['0–18', '19–25', '26+'],
          highlight: 2,
          caption: localized(
            'Wer im Juni 25 wird, zahlt die Erwachsenenprämie erst ab dem folgenden 1. Januar.',
            'Qui fête ses 25 ans en juin paie le tarif adulte dès le 1er janvier suivant.',
            'Chi compie 25 anni in giugno paga la tariffa per adulti dal 1° gennaio successivo.',
            'Someone turning 25 in June starts paying the adult rate the following 1 January.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'premiums-06',
    question: localized(
      'Kann ich sparen, wenn ich die Unfalldeckung ausschliesse?',
      'Puis-je économiser en excluant la couverture accidents ?',
      'Posso risparmiare escludendo la copertura infortuni?',
      'Can I save by leaving out accident cover?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'row',
          items: [
            { icon: 'work', label: localized('Arbeitgeber', 'Employeur', 'Datore', 'Employer')[l] },
            { icon: 'time', label: '≥ 8 h' },
          ],
          caption: localized(
            'Arbeiten Sie mindestens 8 Stunden pro Woche bei demselben Arbeitgeber?',
            'Travaillez-vous au moins 8 heures par semaine chez le même employeur ?',
            'Lavora almeno 8 ore alla settimana per lo stesso datore di lavoro?',
            'Do you work at least 8 hours weekly for one employer?',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'row',
          items: [
            {
              icon: 'work',
              mark: 'yes',
              label: localized('Beruf', 'Travail', 'Lavoro', 'Work')[l],
            },
            {
              icon: 'sport',
              mark: 'yes',
              label: localized('Freizeit', 'Loisirs', 'Tempo libero', 'Leisure')[l],
            },
          ],
          caption: localized(
            'Dann deckt dessen Unfallversicherung auch Freizeitunfälle.',
            'Son assurance-accidents couvre alors aussi les accidents durant vos loisirs.',
            'L’assicurazione del datore di lavoro copre anche gli infortuni nel tempo libero.',
            'Then that employer’s accident insurance also covers accidents outside work.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'document', label: localized('Nachweis', 'Preuve', 'Attestato', 'Proof')[l] },
            { icon: 'insurance', label: 'CSS' },
            { icon: 'down', label: localized('Prämie', 'Prime', 'Premio', 'Premium')[l] },
          ],
          caption: localized(
            'Mit Nachweis können Sie die Unfalldeckung der Kasse sistieren lassen. Die Prämie sinkt.',
            'Sur justificatif, la caisse peut suspendre la couverture accidents et réduire la prime.',
            'Con un attestato può chiedere alla cassa di sospendere la copertura e ridurre il premio.',
            'Send proof to your health insurer to suspend accident cover and lower your premium.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'shield',
          mark: 'question',
          caption: localized(
            'Endet die Stelle oder sinkt die Wochenzeit unter 8 Stunden, melden Sie das sofort der CSS.',
            'Si l’emploi prend fin ou passe sous 8 h par semaine, prévenez CSS sans attendre.',
            'Se il lavoro termina o scende sotto 8 ore settimanali, avvisi subito la CSS.',
            'If the job ends or falls below 8 hours a week, tell CSS straight away.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'timeline',
          points: [
            localized('Lohn ≥ 50 %', 'Salaire ≥ ½', 'Salario ≥ ½', 'Pay ≥ 50%')[l],
            localized('+31 Tage', '+31 jours', '+31 giorni', '+31 days')[l],
          ],
          highlight: 1,
          caption: localized(
            'Bei Stellenende bleibt der Schutz 31 Tage nach Ende des Anspruchs auf mind. halben Lohn.',
            'La couverture dure 31 jours après la fin du droit à au moins la moitié du salaire.',
            'Dopo la fine del diritto ad almeno metà del salario, la copertura dura ancora 31 giorni.',
            'When the job ends, cover lasts 31 days after entitlement to at least half pay ends.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'shield',
          mark: 'yes',
          caption: localized(
            'Endet die volle Unfalldeckung über die Arbeit, braucht es wieder Schutz bei der Kasse.',
            'Si la couverture complète par l’employeur prend fin, réactivez celle de la caisse.',
            'Se termina la copertura completa del datore di lavoro, riattivi quella della cassa.',
            'When full accident cover through work ends, restore it with your health insurer.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'premiums-07',
    question: localized(
      'Kann ich meine Prämien einmal im Jahr zahlen?',
      'Puis-je payer mes primes une fois par an ?',
      'Posso pagare i premi una volta all’anno?',
      'Can I pay my premiums once a year?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'calendar',
          mark: 'yes',
          caption: localized(
            'Ja. Bei der CSS können Sie die Prämien monatlich, halbjährlich oder jährlich zahlen.',
            'Oui. Chez CSS, vous pouvez payer vos primes par mois, par semestre ou par an.',
            'Sì. Con la CSS può pagare i premi ogni mese, ogni semestre o una volta all’anno.',
            'Yes. CSS offers monthly, half-yearly and annual premium payments.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'bars',
          bars: [
            {
              value: 12,
              label: localized('Monatlich', 'Mensuel', 'Mensile', 'Monthly')[l],
              valueLabel: '12',
            },
            {
              value: 1,
              label: localized('Jährlich', 'Annuel', 'Annuale', 'Annual')[l],
              valueLabel: '1',
            },
          ],
          highlight: 1,
          caption: localized(
            'Bei jährlicher Zahlung zahlen Sie die Prämie für das ganze Jahr im Voraus.',
            'Avec le paiement annuel, vous réglez d’avance la prime pour toute l’année.',
            'Con il pagamento annuale versa in anticipo il premio per tutto l’anno.',
            'With annual payment, you pay the full year’s premium in advance.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'discounts',
          mark: 'question',
          caption: localized(
            'Fragen Sie bei der CSS, ob es für die jährliche Vorauszahlung einen Rabatt gibt.',
            'Demandez à CSS si le paiement annuel d’avance donne droit à un rabais.',
            'Chieda alla CSS se offre uno sconto per il pagamento annuale anticipato.',
            'Ask CSS whether it offers a discount for paying the year’s premium in advance.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'insurance', label: 'CSS' },
            { icon: 'document', label: localized('Formular', 'Formulaire', 'Modulo', 'Form')[l] },
          ],
          caption: localized(
            'Mit dem Formular «Zahlungsmodus ändern» auf css.ch können Sie auf jährlich umstellen.',
            'Sur css.ch, le formulaire de changement du rythme de paiement permet de passer à l’année.',
            'Sul sito css.ch può richiedere il pagamento annuale con il modulo per cambiare frequenza.',
            'Use the payment frequency form on css.ch to request annual billing.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'premiums-08',
    question: localized(
      'Was passiert, wenn ich meine Prämien nicht bezahle?',
      'Que se passe-t-il si je ne paie pas mes primes ?',
      'Cosa succede se non pago i premi?',
      'What happens if I do not pay my premiums?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'letter',
          caption: localized(
            'Bleibt eine Prämie offen, schickt die Krankenkasse zuerst eine schriftliche Mahnung.',
            'Si une prime reste impayée, la caisse envoie d’abord un rappel écrit.',
            'Se un premio resta insoluto, la cassa invia prima un richiamo scritto.',
            'If a premium is overdue, the insurer first sends a written reminder.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'timeline',
          points: [
            localized('Erhalt', 'Reçu', 'Arrivo', 'Receipt')[l],
            localized('30 Tage', '30 jours', '30 giorni', '30 days')[l],
          ],
          highlight: 1,
          caption: localized(
            'Danach folgt die Zahlungsaufforderung mit einer Nachfrist von 30 Tagen.',
            'Vient ensuite une sommation qui accorde un délai supplémentaire de 30 jours.',
            'Segue una diffida con un termine supplementare di 30 giorni per pagare.',
            'Next comes a formal payment demand giving you 30 more days to pay.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'warning',
          caption: localized(
            'Bleibt die Forderung danach offen, muss die Kasse die Betreibung einleiten.',
            'Si la dette reste impayée après ce délai, la caisse doit engager une poursuite.',
            'Se il debito resta insoluto dopo il termine, la cassa deve avviare l’esecuzione.',
            'If the debt is still unpaid after the deadline, the insurer must start debt collection.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'change',
          mark: 'no',
          caption: localized(
            'Bis 30. Nov. gemahnt und am 31. Dez. noch offen? Dann ist kein Wechsel im Januar möglich.',
            'Rappel reçu au 30 nov., dette impayée au 31 déc. ? Le changement de caisse est bloqué.',
            'Richiamo entro il 30 novembre e debito ancora aperto il 31 dicembre? Il cambio è bloccato.',
            'A debt with a reminder by 30 Nov blocks a January switch if still unpaid on 31 Dec.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'checklist',
          items: [
            {
              mark: 'yes',
              label: localized('Notfall', 'Urgences', 'Urgenze', 'Emergency care')[l],
            },
            {
              mark: 'no',
              label: localized('Übrige Behandlungen', 'Autres soins', 'Altre cure', 'Other care')[
                l
              ],
            },
          ],
          caption: localized(
            'In einigen Kantonen zahlt die Kasse für Personen auf der Schuldnerliste nur Notfallkosten.',
            'Seules les urgences sont couvertes pour les inscrits sur une liste cantonale de débiteurs.',
            'In alcuni Cantoni, per chi è sulla lista dei morosi la cassa paga solo le cure d’urgenza.',
            'In some cantons, the insurer pays only for emergency care for people on the arrears list.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'phone', label: localized('Anruf', 'Appel', 'Chiamata', 'Call')[l] },
            { icon: 'insurance', label: 'CSS' },
          ],
          caption: localized(
            'Wird das Zahlen schwierig, fragen Sie die Kasse frühzeitig, ob Raten möglich sind.',
            'En cas de difficulté, contactez vite la caisse pour discuter d’un paiement échelonné.',
            'In caso di difficoltà chieda subito di pagare a rate.',
            'If paying is difficult, contact the insurer early to ask about instalments.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'premiums-09',
    question: localized(
      'Wie kann ich meine Prämie senken?',
      'Comment réduire ma prime ?',
      'Come posso ridurre il mio premio?',
      'How can I lower my premium?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'calculator', label: 'Priminfo' },
            { icon: 'insurance', label: 'CSS' },
          ],
          caption: localized(
            'Vergleichen Sie die Kassen auf Priminfo bei gleicher Franchise und gleichem Modell.',
            'Sur Priminfo, comparez les primes des caisses à franchise et modèle identiques.',
            'Su Priminfo confronti i premi delle casse a parità di franchigia e modello.',
            'On Priminfo, compare insurers with the same deductible and model.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'row',
          items: [
            { icon: 'phone', label: 'Telmed' },
            { icon: 'clinic', label: 'HMO' },
            { icon: 'doctor', label: localized('Hausarzt', 'Médecin', 'Medico', 'GP')[l] },
          ],
          caption: localized(
            'Telmed, HMO und Hausarztmodelle sind oft günstiger. Wichtig ist die erste Anlaufstelle.',
            'Les modèles Telmed, HMO et médecin de famille coûtent souvent moins cher.',
            'I modelli Telmed, HMO e medico di famiglia costano spesso meno.',
            'Telmed, HMO and family doctor models often cost less. Check whom to contact first.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'person', label: localized('Sie', 'Vous', 'Lei', 'You')[l] },
            { icon: 'doctor', label: localized('Hausarzt', 'Médecin', 'Medico', 'GP')[l] },
          ],
          caption: localized(
            'Im Hausarztmodell gehen Sie zuerst zur gewählten Hausarztpraxis, ausser im Notfall.',
            'Avec le modèle du médecin de famille, consultez d’abord votre cabinet, sauf urgence.',
            'Nel modello del medico di famiglia si rivolga prima allo studio scelto, salvo urgenze.',
            'In a family doctor model, contact your chosen practice first, except in an emergency.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'bars',
          bars: [
            {
              value: 500,
              label: localized(
                'Franchise 300',
                'Franchise 300',
                'Franchigia 300',
                'Deductible 300',
              )[l],
              valueLabel: 'CHF 500',
            },
            {
              value: 400,
              label: localized(
                'Franchise 2’500',
                'Franchise 2’500',
                'Franchigia 2’500',
                'Deductible 2’500',
              )[l],
              valueLabel: 'CHF 400',
            },
          ],
          highlight: 1,
          caption: localized(
            'Beispiel für Erwachsene. Die Monatsprämie sinkt mit der höheren Franchise um CHF 100.',
            'Exemple pour un adulte. La franchise plus élevée réduit la prime de CHF 100 par mois.',
            'Esempio per adulti. La franchigia più alta riduce il premio mensile da CHF 500 a CHF 400.',
            'Adult example. Raising the deductible cuts the monthly premium from CHF 500 to CHF 400.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'split',
          parts: [
            {
              value: 1200,
              label: localized('Rabatt 1’200', 'Rabais 1’200', 'Sconto 1’200', 'Saving 1’200')[l],
            },
            {
              value: 1000,
              label: localized('Rest 1’000', 'Écart 1’000', 'Divario 1’000', 'Gap 1’000')[l],
            },
          ],
          highlight: 0,
          caption: localized(
            'Die Franchise steigt um CHF 2’200. Die Ersparnis im Beispiel beträgt CHF 1’200 im Jahr.',
            'La franchise augmente de CHF 2’200. L’économie dans cet exemple est de CHF 1’200 par an.',
            'La franchigia aumenta di CHF 2’200. Nell’esempio si risparmiano CHF 1’200 all’anno.',
            'The deductible rises by CHF 2’200. In this example the premium saving is CHF 1’200 a year.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'meter',
          value: 1540,
          max: 2200,
          centre: '70 %',
          caption: localized(
            'Der Jahresrabatt ist auf 70 % der zusätzlichen Franchise begrenzt, hier also CHF 1’540.',
            'Le rabais annuel est plafonné à 70 % du supplément de franchise, soit CHF 1’540 ici.',
            'Lo sconto annuo non supera il 70 % della franchigia aggiuntiva, qui CHF 1’540.',
            'The annual discount is capped at 70% of the extra deductible, here CHF 1’540.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'premiums-10',
    question: localized(
      'Wann erfahre ich meine Prämie für nächstes Jahr?',
      'Quand connaîtrai-je ma prime pour l’année prochaine ?',
      'Quando saprò a quanto ammonta il mio premio per l’anno prossimo?',
      'When do I find out next year’s premium?',
    ),
    steps: (l) => {
      const points = [
        localized('Ende Sept.', 'Fin sept.', 'Fine sett.', 'End Sep')[l],
        localized('31. Okt.', '31 oct.', '31 ott.', '31 Oct')[l],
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
              'Ende September erscheinen die genehmigten Prämien auf Priminfo.',
              'Fin septembre, les primes approuvées sont publiées sur Priminfo.',
              'Priminfo pubblica i premi approvati a fine settembre.',
              'The approved premiums are published on Priminfo at the end of September.',
            )[l],
          },
        },

        {
          seconds: 5,
          cue: {
            kind: 'timeline',
            points,
            highlight: 1,
            caption: localized(
              'Bis 31. Oktober teilt Ihnen Ihre Krankenkasse die Prämie für das nächste Jahr mit.',
              'Votre caisse vous communique votre prime pour l’année suivante au plus tard le 31 octobre.',
              'La cassa le comunica il premio per il prossimo anno entro il 31 ottobre.',
              'Your insurer must tell you your premium for next year by 31 October.',
            )[l],
          },
        },
        {
          seconds: 5,
          cue: {
            kind: 'timeline',
            points,
            highlight: 2,
            caption: localized(
              'Für einen Wechsel muss die Kündigung bis 30. November bei Ihrer jetzigen Kasse eintreffen.',
              'Votre caisse doit recevoir la résiliation au plus tard le 30 novembre.',
              'Per cambiare cassa, la disdetta deve arrivare alla cassa attuale entro il 30 novembre.',
              'To switch, your current insurer must receive your cancellation by 30 November.',
            )[l],
          },
        },
        {
          seconds: 4,
          cue: {
            kind: 'timeline',
            points,
            highlight: 3,
            caption: localized(
              'Die neue Jahresprämie gilt ab 1. Januar.',
              'La nouvelle prime s’applique dès le 1er janvier.',
              'Il nuovo premio si applica dal 1° gennaio.',
              'The new premium takes effect on 1 January.',
            )[l],
          },
        },
      ];
    },
  },
];
