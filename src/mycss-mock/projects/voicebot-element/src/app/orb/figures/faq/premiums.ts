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
            { icon: 'insurance', label: localized('Kasse', 'Caisse', 'Cassa', 'Insurer')[l] },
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
            { icon: 'doctor', label: localized('Modell', 'Modèle', 'Modello', 'Model')[l] },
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
          kind: 'icon',
          name: 'accident',
          mark: 'question',
          caption: localized(
            'Auch die Unfalldeckung zählt. Auf Priminfo können Sie beide Varianten vergleichen.',
            'La couverture accidents compte aussi. Comparez les deux variantes sur Priminfo.',
            'Conta anche la copertura infortuni. Su Priminfo può confrontare le due varianti.',
            'Accident cover also affects the price. Compare both options on Priminfo.',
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
            { icon: 'group', label: localized('Alle', 'Groupe', 'Gruppo', 'Group')[l] },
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
          name: 'approval',
          mark: 'yes',
          caption: localized(
            'Das BAG prüft die Tarife. Auch wer nie beim Arzt war, kann mehr zahlen.',
            'L’OFSP vérifie les tarifs. La prime peut augmenter même sans visite chez le médecin.',
            'L’UFSP verifica le tariffe. Il premio può salire anche per chi non è andato dal medico.',
            'The federal health office checks the rates. Even someone who had no care may pay more.',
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
            'Bei knappem Einkommen ist eine Verbilligung möglich. Der Wohnkanton entscheidet.',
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
            { icon: 'map', label: localized('Kanton', 'Canton', 'Cantone', 'Canton')[l] },
            { icon: 'insurance', label: localized('Kasse', 'Caisse', 'Cassa', 'Insurer')[l] },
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
            { value: 100, label: localized('Kanton', 'Canton', 'Cantone', 'Canton')[l] },
            { value: 300, label: localized('Sie', 'Vous', 'Lei', 'You')[l] },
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
            { icon: 'hospital', label: localized('Spital', 'Hôpital', 'Ospedale', 'Hospital')[l] },
            { icon: 'bill', label: localized('Kosten', 'Coûts', 'Costi', 'Costs')[l] },
          ],
          caption: localized(
            'Die Kasse muss in jedem Kanton mit den Prämien die dort erwarteten Kosten decken.',
            'Dans chaque canton, les primes de la caisse doivent couvrir les coûts qu’elle y prévoit.',
            'In ogni Cantone i premi della cassa devono coprire i costi che vi prevede.',
            'In each canton, the insurer’s premiums must cover the costs it expects there.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'map',
          caption: localized(
            'Auch im selben Kanton können Kosten und Prämien je nach Prämienregion variieren.',
            'Même dans un canton, les coûts et les primes peuvent varier selon la région de primes.',
            'Anche nello stesso Cantone, costi e premi possono variare secondo la regione di premi.',
            'Even within one canton, costs and premiums can vary between official premium regions.',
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
            'Ab Januar gilt der Tarif für junge Erwachsene. Er ist tiefer als der Erwachsenentarif.',
            'Dès janvier, le tarif des jeunes adultes s’applique. Il est inférieur au tarif adulte.',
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
            { icon: 'work', label: localized('Beruf', 'Travail', 'Lavoro', 'Work')[l] },
            {
              icon: 'sport',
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
            { icon: 'insurance', label: localized('Kasse', 'Caisse', 'Cassa', 'Insurer')[l] },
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
          name: 'accident',
          mark: 'yes',
          caption: localized(
            'Fehlt der volle Unfallschutz anderswo, behalten oder reaktivieren Sie ihn bei der Kasse.',
            'Sans couverture accidents complète ailleurs, gardez ou réactivez celle de la caisse.',
            'Se manca una copertura infortuni completa altrove, mantenga o riattivi quella della cassa.',
            'Without full accident cover elsewhere, keep or reinstate it with your health insurer.',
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
          kind: 'timeline',
          points: [
            localized('Jan.', 'Janv.', 'Gen.', 'Jan')[l],
            localized('Dez.', 'Déc.', 'Dic.', 'Dec')[l],
          ],
          highlight: 0,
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
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'laptop', label: 'CSS' },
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
            localized('Erhalt', 'Réception', 'Ricezione', 'Receipt')[l],
            localized('30 Tage', '30 jours', '30 giorni', '30 days')[l],
          ],
          highlight: 1,
          caption: localized(
            'Danach folgt die Zahlungsaufforderung mit einer Nachfrist von 30 Tagen.',
            'Vient ensuite une sommation qui accorde un délai supplémentaire de 30 jours.',
            'Segue una diffida con un termine supplementare di 30 giorni per pagare.',
            'The payment demand gives you 30 more days to pay.',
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
          name: 'hospital',
          mark: 'partly',
          caption: localized(
            'In einigen Kantonen zahlt die Kasse für Personen auf der Schuldnerliste nur Notfallkosten.',
            'Certains cantons limitent le remboursement aux urgences pour les débiteurs sur leur liste.',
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
            { icon: 'insurance', label: localized('Kasse', 'Caisse', 'Cassa', 'Insurer')[l] },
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
            { icon: 'insurance', label: localized('Kasse', 'Caisse', 'Cassa', 'Insurer')[l] },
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
          arrows: true,
          items: [
            { icon: 'person', label: localized('Sie', 'Vous', 'Lei', 'You')[l] },
            { icon: 'doctor', label: localized('Hausarzt', 'Médecin', 'Medico', 'GP')[l] },
          ],
          caption: localized(
            'Ein Hausarztmodell kann günstiger sein. Erste Anlaufstelle ist meist Ihre Hausarztpraxis.',
            'Le modèle du médecin de famille coûte souvent moins cher. On consulte d’abord ce médecin.',
            'Il modello del medico di famiglia può costare meno. Di regola ci si rivolge prima a lui.',
            'A family doctor model can cost less. You usually contact your chosen practice first.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'bars',
          bars: [
            { value: 300, label: 'CHF 300' },
            { value: 2500, label: 'CHF 2’500' },
          ],
          highlight: 1,
          caption: localized(
            'Eine höhere Franchise senkt die Prämie. Dafür zahlen Sie mehr der Arztkosten selbst.',
            'Une franchise plus élevée réduit la prime, mais augmente la part des soins à votre charge.',
            'Una franchigia più alta riduce il premio, ma aumenta la spesa per le cure a suo carico.',
            'A higher deductible lowers the premium, but you pay more of your care costs yourself.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'amount',
          icon: 'wallet',
          text: 'CHF 2’200',
          caption: localized(
            'Beispiel für Erwachsene. Von CHF 300 auf CHF 2’500 steigt die Franchise um CHF 2’200.',
            'Exemple pour un adulte. Passer de CHF 300 à CHF 2’500 augmente la franchise de CHF 2’200.',
            'Esempio per adulti. Passare da CHF 300 a CHF 2’500 aumenta la franchigia di CHF 2’200.',
            'Adult example. Moving from CHF 300 to CHF 2’500 adds CHF 2’200 to the yearly deductible.',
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
            highlight: 1,
            caption: localized(
              'Für einen Wechsel muss die Kündigung bis 30. November bei Ihrer jetzigen Kasse eintreffen.',
              'Pour changer, votre caisse actuelle doit recevoir la résiliation au plus tard le 30 nov.',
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
            highlight: 2,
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
