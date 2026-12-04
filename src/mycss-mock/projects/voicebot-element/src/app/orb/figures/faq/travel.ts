import { type FaqEntry, localized } from './types';

export const travel: FaqEntry[] = [
  {
    id: 'travel-01',
    question: localized(
      'Was mache ich bei einem medizinischen Notfall?',
      'Que faire en cas d’urgence médicale ?',
      'Cosa devo fare in caso di emergenza medica?',
      'What do I do in a medical emergency?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'amount',
          icon: 'phone',
          text: '144',
          caption: localized(
            'Bei Lebensgefahr: Schweiz 144, EU 112, sonst den lokalen Notruf wählen.',
            'Danger vital : appelez le 144 en Suisse, le 112 dans l’UE, sinon les secours locaux.',
            'In pericolo di vita: 144 in Svizzera, 112 nell’UE, altrove il numero locale di emergenza.',
            'Life in danger? Call 144 in Switzerland, 112 in the EU or the local number elsewhere.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'place', label: localized('Wo?', 'Où ?', 'Dove?', 'Where?')[l] },
            {
              icon: 'pulse',
              label: localized('Was ist los?', 'Quoi ?', 'Cosa succede?', 'What?')[l],
            },
          ],
          arrows: true,
          caption: localized(
            'Nennen Sie den genauen Ort und was passiert ist. Folgen Sie den Anweisungen am Telefon.',
            'Donnez le lieu exact et décrivez la situation. Suivez les consignes au téléphone.',
            'Indichi il luogo esatto e cosa è successo. Segua le istruzioni al telefono.',
            'Give the exact location and say what happened. Follow the dispatcher’s instructions.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'app',
          caption: localized(
            'Bei Lebensgefahr braucht es keine Zuweisung. Melden Sie den Fall danach z. B. über myCSS.',
            'Danger vital : appelez sans attendre d’accord. Signalez ensuite le cas, p. ex. via myCSS.',
            'In pericolo di vita chiami senza attendere conferme. Poi segnali il caso, ad es. in myCSS.',
            'If life is at risk, get help without a referral. Report it afterwards, e.g. in myCSS.',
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
              icon: 'video',
              label: localized('Telemedizin', 'Télémédecine', 'Telemedicina', 'Telemedicine')[l],
            },
          ],
          caption: localized(
            'Keine Lebensgefahr? Rufen Sie Ihre Anlaufstelle oder den ärztlichen Notfalldienst an.',
            'Sans danger vital, appelez le premier contact de votre modèle ou le médecin de garde.',
            'Senza pericolo di vita, chiami il primo contatto del modello o il medico di guardia.',
            'If life is not at risk, call your plan’s first contact or the out-of-hours doctor.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'travel-02',
    question: localized(
      'Bin ich in den Ferien in Europa versichert?',
      'Suis-je couvert en vacances en Europe ?',
      'Sono coperto in vacanza in Europa?',
      'Am I covered on holiday in Europe?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'id-card',
          caption: localized(
            'Für EU, EFTA und UK: Europäische Krankenversicherungskarte (EKVK) auf der Kartenrückseite.',
            'UE, AELE, Royaume-Uni : la carte européenne d’assurance maladie est au dos de votre carte.',
            'UE, AELS e Regno Unito: la tessera europea d’assicurazione malattia (TEAM) è sul retro.',
            'In the EU, EFTA and UK, use the European Health Insurance Card on the back of your card.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'id-card' },
            { icon: 'clinic', label: localized('Praxis', 'Cabinet', 'Studio', 'Clinic')[l] },
          ],
          arrows: true,
          caption: localized(
            'Zeigen Sie die Karte im öffentlichen System für nötige Behandlungen während der Ferien.',
            'Présentez la carte dans le système public pour les soins nécessaires durant le séjour.',
            'Mostri la tessera nel sistema pubblico per le cure necessarie durante il soggiorno.',
            'Show the card to a public-system provider for care you need during your stay.',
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
            'Es gilt der örtliche statt des Schweizer Eigenanteils. Er zählt nicht zur Franchise.',
            'La part locale remplace la part suisse. Elle ne compte pas pour votre franchise suisse.',
            'Paga la quota locale anziché quella svizzera. Non conta per la franchigia svizzera.',
            'Local charges replace Swiss cost sharing. They do not count towards your deductible.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'insurance' },
            {
              icon: 'document',
              label: localized('Ersatz', 'Certificat', 'Certificato', 'Certificate')[l],
            },
          ],
          arrows: true,
          caption: localized(
            'Karte vergessen? Ihre Kasse kann eine provisorische Ersatzbescheinigung ausstellen.',
            'Carte oubliée ? Demandez un certificat provisoire de remplacement à votre caisse.',
            'Ha dimenticato la tessera? Chieda alla cassa un certificato sostitutivo provvisorio.',
            'Forgot your card? Ask your insurer for a provisional replacement certificate.',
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
            'Privat behandelt? Die Karte gilt nur im öffentlichen System. Eine Rechnung ist möglich.',
            'Hors du système public, la carte ne s’applique pas. Vous risquez de recevoir la facture.',
            'Fuori dal sistema pubblico la tessera non vale. Potrebbe ricevere lei la fattura.',
            'The card covers public-system care. A private provider outside that system can bill you.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [{ icon: 'bill' }, { icon: 'app', label: 'myCSS' }],
          arrows: true,
          caption: localized(
            'Selbst bezahlt? Reichen Sie die detaillierte Rechnung und den Zahlungsbeleg bei CSS ein.',
            'Vous avez payé ? Envoyez la facture détaillée et la preuve de paiement à la CSS.',
            'Ha pagato lei? Invii alla CSS la fattura dettagliata e la prova del pagamento.',
            'Paid for care yourself? Send CSS the itemised bill and proof of payment.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'travel-03',
    question: localized(
      'Bin ich ausserhalb Europas versichert?',
      'Suis-je couvert hors d’Europe ?',
      'Sono coperto fuori dall’Europa?',
      'Am I covered outside Europe?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'world',
          mark: 'partly',
          caption: localized(
            'Ausserhalb EU/EFTA/UK sind Notfälle gedeckt, wenn die Gesundheit keine Heimreise erlaubt.',
            'Hors UE, AELE et Royaume-Uni, l’urgence est couverte si un retour est médicalement exclu.',
            'Fuori da UE, AELS e Regno Unito l’urgenza è coperta se la salute non permette il rientro.',
            'Outside the EU, EFTA and UK, emergency care is covered if you cannot travel home safely.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'bars',
          bars: [
            { value: 200, label: 'CH', valueLabel: 'CHF 200' },
            {
              value: 400,
              label: localized('Grenze (2×)', 'Plafond (2×)', 'Limite (2×)', 'Limit (2×)')[l],
              valueLabel: 'CHF 400',
            },
            {
              value: 1000,
              label: localized('Rechnung', 'Facture', 'Fattura', 'Bill')[l],
              valueLabel: 'CHF 1’000',
            },
          ],
          highlight: 2,
          caption: localized(
            'Beispiel ambulant: CHF 1’000. Vor Kostenbeteiligung zahlt CSS CHF 400, Sie CHF 600.',
            'Exemple ambulatoire : CHF 1’000. Avant participation, CSS paie CHF 400 et vous CHF 600.',
            'Esempio: fattura di CHF 1’000. Prima della partecipazione, CSS paga CHF 400 e lei CHF 600.',
            'Outpatient example: CHF 1’000. Before cost sharing, CSS pays CHF 400 and you pay CHF 600.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'meter',
          value: 90,
          max: 100,
          centre: '90%',
          caption: localized(
            'Spital: Kanton mindestens 55 %, CSS bis 45 %. Im Ausland bis 90 % der Schweizer Kosten.',
            'Hôpital : CSS jusqu’à 45 %, le canton le reste. À l’étranger, jusqu’à 90 % du coût suisse.',
            'Ricovero: Cantone almeno 55%, CSS fino al 45%. All’estero fino al 90% del costo svizzero.',
            'Inpatient: canton at least 55%, CSS up to 45%. Abroad: at most 90% of the Swiss cost.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'meter',
          value: 2,
          max: 100,
          centre: '2%',
          caption: localized(
            'Wohnen Sie im Kanton Zug? 2026 und 2027 liegt diese Grenze bei 2 % der Schweizer Kosten.',
            'Domicilié dans le canton de Zoug ? En 2026 et 2027, ce plafond est de 2 % du coût suisse.',
            'Abita nel Canton Zugo? Nel 2026 e 2027 il limite è il 2% del costo svizzero.',
            'Live in canton Zug? In 2026 and 2027 this ceiling is 2% of the comparable Swiss cost.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'bag',
          mark: 'question',
          caption: localized(
            'Die Grenze ist das Doppelte des Schweizer Kassenanteils. Prüfen Sie Ihre Zusatzdeckung.',
            'Plafond : le double de la part de la CSS en Suisse. Vérifiez votre complémentaire.',
            'Il limite è il doppio della quota CSS in Svizzera. Verifichi la sua copertura.',
            'The limit is twice what CSS would pay in Switzerland. Check your cover before you travel.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'travel-04',
    question: localized(
      'Wer zahlt nach einem Unfall?',
      'Qui paie après un accident ?',
      'Chi paga dopo un infortunio?',
      'Who pays after an accident?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            {
              icon: 'work',
              label: localized('Betrieb', 'Employeur', 'Datore di lavoro', 'Employer')[l],
            },
            {
              icon: 'insurance',
              label: localized('UVG', 'LAA', 'Ass. infortuni', 'Accident insurer')[l],
            },
          ],
          arrows: true,
          caption: localized(
            'Melden Sie Unfälle Ihrem Arbeitgeber. Bei UVG-Deckung zahlen Sie keine Franchise.',
            'Signalez tout accident à votre employeur. La LAA couvre les soins sans franchise.',
            'Segnali gli infortuni al datore di lavoro. Se interviene la LAINF, non paga la franchigia.',
            'Report accidents to your employer. Their accident cover has no deductible.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'amount',
          icon: 'time',
          text: '8',
          caption: localized(
            'Ab 8 Stunden pro Woche beim selben Arbeitgeber sind auch Freizeitunfälle versichert.',
            'Dès 8 heures par semaine chez le même employeur, les accidents de loisirs sont couverts.',
            'Da 8 ore settimanali con lo stesso datore è assicurato anche il tempo libero.',
            'At least 8 hours a week with the same employer? Their policy covers leisure accidents too.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [{ icon: 'home' }, { icon: 'work' }],
          arrows: true,
          caption: localized(
            'Unter 8 Wochenstunden beim selben Arbeitgeber gilt ein Arbeitswegunfall als Berufsunfall.',
            'En deçà de 8 h par semaine chez cet employeur, l’accident de trajet est professionnel.',
            'Sotto le 8 ore presso quel datore, l’infortunio sul tragitto casa-lavoro è professionale.',
            'Below 8 hours with that employer, a commuting accident counts as a work accident.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'health',
          mark: 'partly',
          caption: localized(
            'Ohne UVG-Schutz zahlt die Grundversicherung mit Unfalldeckung. Die Kostenbeteiligung gilt.',
            'Sans couverture LAA, la base avec risque accident paie. Vous participez aux coûts.',
            'Senza LAINF paga la base con rischio infortuni, con la consueta partecipazione ai costi.',
            'If accident insurance does not apply, basic accident cover pays, with normal cost sharing.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'document',
          mark: 'question',
          caption: localized(
            'Voll nach UVG versichert? Mit Nachweis können Sie bei CSS die Unfalldeckung sistieren.',
            'Entièrement couvert par la LAA ? Demandez la suspension à la CSS avec un justificatif.',
            'Con prova della copertura LAINF completa può sospendere il rischio infortuni alla CSS.',
            'Covered at work and at leisure? With proof, ask CSS to suspend your basic accident cover.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'travel-05',
    question: localized(
      'Kann ich jedes Spital in der Schweiz wählen?',
      'Puis-je choisir n’importe quel hôpital en Suisse ?',
      'Posso scegliere qualsiasi ospedale in Svizzera?',
      'Can I choose any hospital in Switzerland?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'checklist',
          items: [
            {
              mark: 'yes',
              label: localized(
                'Spitalliste',
                'Liste hospitalière',
                'Elenco ospedaliero',
                'Hospital list',
              )[l],
            },
            {
              mark: 'yes',
              label: localized('Behandlung', 'Traitement', 'Trattamento', 'Treatment')[l],
            },
          ],
          caption: localized(
            'Listet Ihr Kanton das Spital für die Behandlung, ist die allgemeine Abteilung gedeckt.',
            'Si votre canton liste l’hôpital pour ce soin, la division commune est couverte.',
            'Se il suo Cantone elenca l’ospedale per quella cura, è coperto il reparto comune.',
            'If your home canton lists the hospital for your treatment, the general ward is covered.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            {
              icon: 'map',
              label: localized('Wohnkanton', 'Domicile', 'Domicilio', 'Home canton')[l],
            },
            {
              icon: 'hospital',
              label: localized('Anderer Kanton', 'Autre canton', 'Altro Cantone', 'Other canton')[
                l
              ],
            },
          ],
          arrows: true,
          caption: localized(
            'Nur im Standortkanton gelistet? Bei freier Wahl zahlen Sie den Aufpreis zum Heimtarif.',
            'Seul le canton de l’hôpital le liste ? Si vous le choisissez, le surcoût vous revient.',
            'In elenco solo nel Cantone dell’ospedale? Se lo sceglie, paga la differenza tariffaria.',
            'Listed only in its own canton? If you choose it, you pay any excess over your home tariff.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'split',
          parts: [
            {
              value: 10000,
              label: localized('Tarif 10’000', 'Tarif 10’000', 'Tariffa 10’000', 'Tariff 10’000')[
                l
              ],
            },
            {
              value: 2000,
              label: localized('Sie 2’000', 'Vous 2’000', 'Lei 2’000', 'You 2’000')[l],
            },
          ],
          highlight: 1,
          caption: localized(
            'Beispiel: Tarif zu Hause CHF 10’000, gewähltes Spital CHF 12’000. Ihr Aufpreis: CHF 2’000.',
            'Exemple : tarif cantonal CHF 10’000, hôpital choisi CHF 12’000. Différence : CHF 2’000.',
            'Esempio: tariffa cantonale CHF 10’000, ospedale scelto CHF 12’000. Differenza: CHF 2’000.',
            'Example: home tariff CHF 10’000, chosen hospital CHF 12’000. Your extra cost is CHF 2’000.',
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
            'Im Notfall oder wenn kein Spital Ihrer Liste die Behandlung anbietet, gelten Ausnahmen.',
            'Exceptions : urgence ou soin indisponible dans les hôpitaux de votre liste cantonale.',
            'Fanno eccezione le urgenze e le cure non disponibili negli ospedali del suo elenco.',
            'Exceptions apply in emergencies or if no hospital on your home list offers the treatment.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'insurance', label: 'CSS', mark: 'partly' },
            {
              icon: 'map',
              label: localized('Kanton', 'Canton', 'Cantone', 'Canton')[l],
              mark: 'no',
            },
          ],
          caption: localized(
            'Beim Vertragsspital ohne Listeneintrag fehlt der Kantonsanteil. Klären Sie die Kosten.',
            'Pour un hôpital conventionné hors liste, le canton ne contribue pas. Vérifiez les frais.',
            'Per un ospedale convenzionato fuori elenco manca la quota cantonale. Verifichi i costi.',
            'At an unlisted hospital with an insurer contract, the canton pays no share. Check costs.',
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
            'Privat, halbprivat oder Tarifdifferenz? Prüfen Sie den Vertrag Ihrer Zusatzversicherung.',
            'Privé, mi-privé ou écart de tarif ? Vérifiez les prestations de votre complémentaire.',
            'Reparto privato, semiprivato o differenza tariffaria? Verifichi il contratto integrativo.',
            'Private or semi-private ward, or a tariff gap? Check your supplementary policy.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'travel-06',
    question: localized(
      'Was mache ich vor einem geplanten Spitalaufenthalt?',
      'Quelles démarches faire avant une hospitalisation prévue ?',
      'Cosa devo fare prima di un ricovero programmato?',
      'What do I do before a planned hospital stay?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'doctor', label: localized('Zuweisung', 'Médecin', 'Invio', 'Referral')[l] },
            { icon: 'hospital', label: localized('Spital', 'Hôpital', 'Ospedale', 'Hospital')[l] },
          ],
          arrows: true,
          caption: localized(
            'Klären Sie die Zuweisung mit Ihrer Arztpraxis oder der Erstanlaufstelle Ihres Modells.',
            'Préparez votre admission avec votre médecin ou le premier contact prévu par votre modèle.',
            'Organizzi il ricovero con il medico o con il primo interlocutore previsto dal suo modello.',
            'Arrange the referral with your doctor or the first point of contact required by your plan.',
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
                'Spitalliste',
                'Liste hospitalière',
                'Elenco ospedaliero',
                'Hospital list',
              )[l],
            },
            { mark: 'question', label: localized('Abteilung', 'Division', 'Reparto', 'Ward')[l] },
            {
              mark: 'question',
              label: localized('Mehrkosten', 'Suppléments', 'Supplementi', 'Extra costs')[l],
            },
          ],
          caption: localized(
            'Fragen Sie die Kasse, ob Spital und Abteilung gedeckt sind und was Sie selbst zahlen.',
            'Demandez à la caisse si l’hôpital et la division sont couverts et ce qui reste à payer.',
            'Chieda alla cassa se ospedale e reparto sono coperti e quanto resta a suo carico.',
            'Ask your insurer whether the hospital and ward are covered and what you will owe.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'approval',
          mark: 'question',
          caption: localized(
            'Das Spital holt meist die Kostengutsprache ein. Fragen Sie vor dem Eintritt nach.',
            'L’hôpital demande en général la garantie. Avant l’entrée, vérifiez si elle a été accordée.',
            'Di solito l’ospedale chiede la garanzia. Prima del ricovero verifichi se è stata concessa.',
            'The hospital usually asks for a cost guarantee. Check for approval before admission.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'amount',
          icon: 'hospital',
          text: 'CHF 15',
          caption: localized(
            'Meist zahlen Sie Franchise, Selbstbehalt und CHF 15 Spitalbeitrag pro Tag.',
            'En général : franchise, quote-part et contribution hospitalière de CHF 15 par jour.',
            'Di regola paga franchigia, aliquota percentuale e CHF 15 al giorno per la degenza.',
            'You usually pay your deductible, co-payment and a hospital contribution of CHF 15 a day.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'family',
          caption: localized(
            'Kein Tagesbeitrag: unter 18, in Ausbildung bis 25 oder für Leistungen bei Mutterschaft.',
            'Exemptions : moins de 18 ans, formation jusqu’à 25 ans et prestations de maternité.',
            'Nessuna quota giornaliera: minori di 18 anni, in formazione fino a 25 anni e maternità.',
            'No daily charge for children, students and trainees up to 25, or maternity care.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'travel-07',
    question: localized(
      'Ist ein Rehabilitationsaufenthalt gedeckt?',
      'Un séjour de réadaptation est-il couvert ?',
      'Un soggiorno di riabilitazione è coperto?',
      'Is a rehabilitation stay covered?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'doctor' },
            {
              icon: 'clinic',
              label: localized('Rehaklinik', 'Réadaptation', 'Riabilitazione', 'Rehab clinic')[l],
            },
          ],
          arrows: true,
          caption: localized(
            'Die stationäre Reha muss ärztlich verordnet und der Aufenthalt medizinisch nötig sein.',
            'La réadaptation en clinique doit être prescrite et le séjour médicalement nécessaire.',
            'La riabilitazione in clinica va prescritta e il ricovero deve essere necessario.',
            'A doctor must prescribe rehabilitation and the inpatient stay must be medically necessary.',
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
                'Klinik zugelassen',
                'Clinique admise',
                'Clinica autorizzata',
                'Approved clinic',
              )[l],
            },
            {
              mark: 'yes',
              label: localized(
                'Kostengutsprache',
                'Garantie de paiement',
                'Garanzia dei costi',
                'Cost approval',
              )[l],
            },
          ],
          caption: localized(
            'Reha in einer gelisteten Klinik: Das Behandlungsteam holt vorab die Kostengutsprache ein.',
            'La clinique doit être listée pour ces soins. L’équipe demande la garantie avant le séjour.',
            'La clinica deve essere in elenco per la sua riabilitazione. L’équipe chiede la garanzia.',
            'Your clinic must be listed for this rehab. Your care team seeks approval in advance.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'amount',
          icon: 'hospital',
          text: 'CHF 15',
          caption: localized(
            'Bei genehmigter Reha gelten in der Regel Franchise, Selbstbehalt und CHF 15 pro Spitaltag.',
            'Séjour accepté : en général, franchise, quote-part et CHF 15 par jour d’hospitalisation.',
            'Ricovero approvato: di regola franchigia, aliquota percentuale e CHF 15 al giorno.',
            'Approved rehab usually means a deductible, co-payment and CHF 15 per hospital day.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'sun',
          mark: 'no',
          caption: localized(
            'Einen reinen Erholungsaufenthalt bezahlt die Grundversicherung nicht.',
            'Un simple séjour de repos n’est pas couvert par l’assurance de base.',
            'Un soggiorno di solo riposo non è coperto dall’assicurazione di base.',
            'Basic insurance does not cover a stay purely for rest and recovery.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'amount',
          icon: 'water',
          text: 'CHF 10',
          caption: localized(
            'Verordnete Badekur im anerkannten Heilbad: CHF 10 pro Tag, höchstens 21 Tage pro Jahr.',
            'Cure prescrite en station thermale admise : CHF 10 par jour, jusqu’à 21 jours par an.',
            'Cura prescritta in un centro termale ammesso: CHF 10 al giorno, fino a 21 giorni l’anno.',
            'Prescribed spa treatment at an approved centre: CHF 10 a day for up to 21 days per year.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'travel-08',
    question: localized(
      'Ist eine geplante Behandlung im Ausland gedeckt?',
      'Un traitement planifié à l’étranger est-il couvert ?',
      'Un trattamento programmato all’estero è coperto?',
      'Is a planned treatment abroad covered?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'abroad',
          mark: 'no',
          caption: localized(
            'Wer für eine geplante Behandlung ins Ausland reist, zahlt sie in der Regel selbst.',
            'Si vous partez à l’étranger pour un traitement prévu, il est en principe à votre charge.',
            'Di regola, chi va all’estero per un trattamento programmato lo paga di tasca propria.',
            'If you travel abroad for planned treatment, you generally pay for it yourself.',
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
                'In der Schweiz möglich?',
                'Disponible en Suisse ?',
                'Disponibile in Svizzera?',
                'Available in Switzerland?',
              )[l],
            },
            {
              mark: 'question',
              label: localized('Rechtzeitig?', 'À temps ?', 'In tempo?', 'In time?')[l],
            },
          ],
          caption: localized(
            'Ausnahme: Die nötige Behandlung ist in der Schweiz nicht rechtzeitig verfügbar.',
            'Une exception est possible si les soins requis sont indisponibles en Suisse à temps.',
            'È possibile un’eccezione se in Svizzera la cura necessaria non è disponibile in tempo.',
            'An exception is possible if you cannot get the necessary treatment in Switzerland in time.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'doctor', label: localized('Arztpraxis', 'Médecin', 'Medico', 'Doctor')[l] },
            { icon: 'insurance', label: 'CSS' },
          ],
          arrows: true,
          caption: localized(
            'Ihre Ärztin oder Ihr Arzt begründet den Antrag an den Vertrauensarzt der Kasse.',
            'Votre médecin envoie une demande motivée au médecin-conseil de la caisse.',
            'Il suo medico invia una richiesta motivata al medico di fiducia della cassa.',
            'Your doctor sends the medical reasons to your insurer’s medical adviser.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'approval',
          mark: 'question',
          caption: localized(
            'Lassen Sie sich die Kostenübernahme vor der Buchung von der Kasse schriftlich bestätigen.',
            'Avant de réserver, demandez à la caisse une confirmation écrite de la prise en charge.',
            'Prima di prenotare, chieda alla cassa la conferma scritta della copertura.',
            'Before booking, get written confirmation of what your insurer will cover.',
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
            'Manche Zusatzpolicen zahlen an geplante Behandlungen im Ausland. Prüfen Sie Ihren Vertrag.',
            'Des complémentaires couvrent des soins planifiés à l’étranger. Vérifiez votre contrat.',
            'Alcune polizze integrative coprono cure programmate all’estero. Verifichi il contratto.',
            'Some supplementary policies help pay for planned care abroad. Check your contract.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'travel-09',
    question: localized(
      'Sind Rettung und Rücktransport gedeckt?',
      'Le sauvetage et le rapatriement sont-ils couverts ?',
      'Il salvataggio e il rimpatrio sono coperti?',
      'Are rescue and repatriation covered?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'amount',
          icon: 'shield',
          text: 'CHF 5’000',
          caption: localized(
            'Rettung in der Schweiz bei ernster Gefahr: 50 % der Kosten, höchstens CHF 5’000 pro Jahr.',
            'Sauvetage en Suisse en cas de danger grave : 50 % des frais, au plus CHF 5’000 par an.',
            'Salvataggio in Svizzera per grave pericolo: 50% dei costi, fino a CHF 5’000 l’anno.',
            'Rescue from serious danger in Switzerland: 50% of the cost, up to CHF 5’000 a year.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'split',
          parts: [
            { value: 1000, label: 'CSS 1’000' },
            {
              value: 1000,
              label: localized('Sie 1’000', 'Vous 1’000', 'Lei 1’000', 'You 1’000')[l],
            },
          ],
          highlight: 0,
          caption: localized(
            'Beispiel: Erste Rettung im Jahr, CHF 2’000. CSS übernimmt 50 % vor Kostenbeteiligung.',
            'Exemple : premier sauvetage de l’année, CHF 2’000. CSS paie 50 % avant participation.',
            'Esempio: primo salvataggio annuo, CHF 2’000. CSS paga il 50% prima della partecipazione.',
            'Example: first rescue this year, CHF 2’000. CSS covers 50% before cost sharing.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'amount',
          icon: 'medical',
          text: 'CHF 500',
          caption: localized(
            'Medizinisch nötiger Krankentransport, etwa per Ambulanz: 50 %, bis CHF 500 pro Jahr.',
            'Transport médicalement nécessaire, p. ex. en ambulance : 50 %, au plus CHF 500 par an.',
            'Trasporto medicalmente necessario, ad es. in ambulanza: 50%, al massimo CHF 500 l’anno.',
            'Medically necessary patient transport, such as an ambulance: 50%, up to CHF 500 a year.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'travel',
          mark: 'no',
          caption: localized(
            'Rücktransport aus dem Ausland ist nicht gedeckt. Prüfen Sie Ihre Reiseversicherung.',
            'Le rapatriement n’est pas couvert par la base. Vérifiez votre assurance voyages.',
            'Il rimpatrio non è coperto dalla base. Verifichi la sua assicurazione viaggi.',
            'Basic insurance does not cover repatriation from abroad. Check your travel policy.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'accident',
          mark: 'yes',
          caption: localized(
            'Bei UVG-Schutz sind nötige Rettungen und Krankentransporte in der Schweiz gedeckt.',
            'Si la LAA s’applique, elle couvre les sauvetages et transports nécessaires en Suisse.',
            'Se si applica la LAINF, questa copre i salvataggi e i trasporti necessari in Svizzera.',
            'If accident insurance applies, it covers necessary rescue and transport in Switzerland.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'travel-10',
    question: localized(
      'Zahlt meine Versicherung für Pflege zu Hause (Spitex) oder im Pflegeheim?',
      'Mon assurance paie-t-elle les soins à domicile ou en établissement médico-social ?',
      'L’assicurazione paga le cure a domicilio (Spitex) o in casa di cura?',
      'Does my insurance pay for care at home (Spitex) or in a nursing home?',
    ),
    steps: (l) => [
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'home', label: localized('Spitex', 'À domicile', 'A domicilio', 'At home')[l] },
            {
              icon: 'clinic',
              label: localized('Pflegeheim', 'EMS', 'Casa di cura', 'Nursing home')[l],
            },
          ],
          caption: localized(
            'Die Grundversicherung leistet einen Beitrag an anerkannte Pflege zu Hause oder im Heim.',
            'L’assurance de base contribue aux soins admis, à domicile comme en EMS.',
            'La base contribuisce alle cure riconosciute, sia a domicilio sia in casa di cura.',
            'Basic insurance helps pay for approved nursing care at home or in a nursing home.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'clipboard',
          mark: 'yes',
          caption: localized(
            'Eine Pflegefachperson klärt Ihren Bedarf. Behandlungspflege braucht eine Arztverordnung.',
            'Une infirmière évalue vos besoins. Les soins de traitement sont prescrits par un médecin.',
            'Un infermiere valuta i suoi bisogni. Per le cure terapeutiche serve la ricetta del medico.',
            'A nurse assesses your needs with you. Treatment such as wound care needs a doctor’s order.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            {
              icon: 'home',
              label: localized('Spitex', 'Domicile', 'A domicilio', 'At home')[l],
              amount: '15.35',
            },
            {
              icon: 'clinic',
              label: localized('Pflegeheim', 'EMS', 'Casa di cura', 'Care home')[l],
              amount: '23',
            },
          ],
          caption: localized(
            'Ihr Pflegebeitrag pro Tag: zu Hause höchstens CHF 15.35, im Heim höchstens CHF 23.',
            'Votre part des soins par jour : au plus CHF 15.35 à domicile ou CHF 23 en EMS.',
            'Quota giornaliera per le cure: al massimo CHF 15.35 a domicilio o CHF 23 in casa di cura.',
            'Your daily share of care costs: at most CHF 15.35 at home or CHF 23 in a nursing home.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          items: [
            { icon: 'insurance', label: 'CSS' },
            { icon: 'person', label: localized('Sie', 'Vous', 'Lei', 'You')[l] },
            { icon: 'map', label: localized('Kanton', 'Canton', 'Cantone', 'Canton')[l] },
          ],
          caption: localized(
            'Franchise und Selbstbehalt auf dem CSS-Anteil. Kanton oder Gemeinde zahlen den Rest.',
            'Franchise et quote-part sur la part de la CSS. Le canton ou la commune finance le solde.',
            'Franchigia e aliquota percentuale sulla quota CSS. Cantone o Comune pagano il residuo.',
            'Deductible and co-payment apply to CSS’s share. The canton or municipality funds the rest.',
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
                'Haushaltshilfe',
                'Aide ménagère',
                'Aiuto domestico',
                'Housekeeping help',
              )[l],
            },
            {
              mark: 'no',
              label: localized(
                'Kost und Logis',
                'Repas et logement',
                'Vitto e alloggio',
                'Room and meals',
              )[l],
            },
          ],
          caption: localized(
            'Haushaltshilfe sowie Kost und Logis im Heim zahlen Sie in der Regel selbst.',
            'L’aide ménagère ainsi que les repas et le logement en EMS sont en général à votre charge.',
            'L’aiuto domestico e il vitto e alloggio in casa di cura sono di regola a suo carico.',
            'You generally pay for help with housework and for room and meals in a nursing home.',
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
            'Kost und Logis zu teuer? Prüfen Sie Ihren Anspruch auf Ergänzungsleistungen.',
            'Repas et logement trop chers ? Vérifiez votre droit aux prestations complémentaires.',
            'Vitto e alloggio troppo cari? Verifichi il diritto alle prestazioni complementari.',
            'If you cannot afford room and meals, check whether you qualify for supplementary benefits.',
          )[l],
        },
      },
    ],
  },
];
