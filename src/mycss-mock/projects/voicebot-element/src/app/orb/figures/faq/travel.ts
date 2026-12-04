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
            'Bei Lebensgefahr in der Schweiz sofort 144 anrufen. Im Ausland den lokalen Notruf wählen.',
            'Danger vital en Suisse ? Appelez le 144. À l’étranger, appelez les secours locaux.',
            'In pericolo di vita chiami il 144 in Svizzera. All’estero chiami subito i soccorsi locali.',
            'If a life is in danger, call 144 in Switzerland. Abroad, call the local emergency number.',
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
            'Nennen Sie zuerst den genauen Ort. Sagen Sie, was passiert ist und wie es der Person geht.',
            'Donnez le lieu exact, puis décrivez ce qui s’est passé et l’état de la personne.',
            'Indichi il luogo esatto, poi spieghi che cosa è successo e come sta la persona.',
            'Give the exact location, then explain what happened and how the person is doing.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'phone',
          caption: localized(
            'Bleiben Sie am Telefon und folgen Sie den Anweisungen der Notrufzentrale.',
            'Restez en ligne et suivez les instructions de la centrale d’urgence.',
            'Resti in linea e segua le istruzioni della centrale di emergenza.',
            'Stay on the line and follow the dispatcher’s instructions.',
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
            'In EU, EFTA und UK gilt die europäische Karte auf der Rückseite Ihrer Versicherungskarte.',
            'Dans l’UE, l’AELE et au Royaume-Uni, utilisez la carte européenne au dos de votre carte.',
            'Nell’UE, nell’AELS e nel Regno Unito usi la tessera europea sul retro di quella svizzera.',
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
            'Sie zahlen den örtlichen Eigenanteil. Er zählt nicht zur Schweizer Franchise.',
            'Vous payez la participation locale. Elle ne compte pas pour votre franchise suisse.',
            'Paga la partecipazione ai costi locale, che non conta per la franchigia svizzera.',
            'You pay the local patient charge. It does not count towards your Swiss deductible.',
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
          kind: 'amount',
          icon: 'insurance',
          text: '2×',
          caption: localized(
            'Die Grenze liegt beim Doppelten des Kassenanteils für dieselbe Behandlung in der Schweiz.',
            'Le plafond est le double de ce que la caisse paierait pour le même soin en Suisse.',
            'Il limite è il doppio di quanto pagherebbe la cassa per la stessa cura in Svizzera.',
            'The limit is twice what your insurer would pay for the same treatment in Switzerland.',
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
              label: localized('Limite', 'Plafond', 'Limite', 'Limit')[l],
              valueLabel: 'CHF 400',
            },
          ],
          highlight: 1,
          caption: localized(
            'Beispiel ambulant: Zahlt die Kasse hier CHF 200, liegt die Grenze dort bei CHF 400.',
            'Exemple ambulatoire : si la caisse paie CHF 200 en Suisse, le plafond est de CHF 400.',
            'Esempio ambulatoriale: se in Svizzera la cassa paga CHF 200, il limite è CHF 400.',
            'Outpatient example: if your insurer would pay CHF 200 in Switzerland, the cap is CHF 400.',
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
            'Stationär sind höchstens 90 % der Kosten für denselben Aufenthalt in der Schweiz gedeckt.',
            'Pour un séjour hospitalier, le plafond est de 90 % du coût du même séjour en Suisse.',
            'Per un ricovero il limite è il 90% di quanto costerebbe lo stesso ricovero in Svizzera.',
            'For inpatient care, the ceiling is 90% of what the same hospital stay would cost at home.',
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
            'Im Kanton Zug versichert? 2026 und 2027 liegt diese Grenze bei 2 % der Schweizer Kosten.',
            'Assuré dans le canton de Zoug ? En 2026 et 2027, ce plafond est de 2 % du coût suisse.',
            'Nel 2026 e 2027, per gli assicurati nel Canton Zugo il limite è il 2% del costo svizzero.',
            'Insured in canton Zug? In 2026 and 2027 this ceiling is 2% of the comparable Swiss cost.',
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
            'Was über der Grenze liegt, zahlen Sie selbst. Prüfen Sie vor der Reise Ihre Zusatzdeckung.',
            'Au-delà du plafond, vous payez la différence. Vérifiez votre couverture avant de partir.',
            'Oltre il limite paga lei. Verifichi la copertura supplementare prima di partire.',
            'You pay costs above the limit. Check your additional cover before you travel.',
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
            { icon: 'work', label: localized('Betrieb', 'Employeur', 'Datore', 'Employer')[l] },
            {
              icon: 'insurance',
              label: localized(
                'Unfallschutz',
                'Assurance-accidents',
                'Assicurazione',
                'Accident cover',
              )[l],
            },
          ],
          arrows: true,
          caption: localized(
            'Melden Sie einen Arbeitsunfall Ihrem Arbeitgeber. Seine Unfallversicherung zahlt.',
            'En cas d’accident au travail, prévenez votre employeur. Son assurance-accidents paie.',
            'Per un infortunio sul lavoro avvisi il datore di lavoro. Paga il suo assicuratore LAINF.',
            'Report a work accident to your employer. Their accident insurer covers the treatment.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'amount',
          icon: 'time',
          text: '8 h',
          caption: localized(
            'Ab 8 Stunden pro Woche beim selben Arbeitgeber sind auch Freizeitunfälle versichert.',
            'Dès 8 heures par semaine chez le même employeur, les accidents de loisirs sont couverts.',
            'Da 8 ore a settimana con lo stesso datore è coperto anche il tempo libero.',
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
          name: 'insurance',
          mark: 'partly',
          caption: localized(
            'Ohne UVG-Schutz zahlt die Grundversicherung mit Unfalldeckung. Die Kostenbeteiligung gilt.',
            'Sans couverture LAA, la base avec risque accident paie. Vous participez aux coûts.',
            'Senza copertura LAINF paga la base con rischio infortuni. Si partecipa ai costi.',
            'If accident insurance does not apply, basic accident cover pays, with normal cost sharing.',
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
            'Listet Ihr Wohnkanton das Spital für Ihre Behandlung, ist der volle Tarif gedeckt.',
            'Si votre canton de domicile liste l’hôpital pour ce soin, le tarif entier est couvert.',
            'Se l’ospedale è nell’elenco del suo Cantone per quella cura, è coperta la tariffa intera.',
            'If your home canton lists the hospital for your treatment, its full tariff is covered.',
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
            'Nur im Standortkanton gelistet? Bei freier Wahl gilt der Tarif des Wohnkantons als Grenze.',
            'Si seul son canton le liste et que vous le choisissez, le surcoût est à votre charge.',
            'In elenco solo nel Cantone dell’ospedale? Se lo sceglie, paga la differenza tariffaria.',
            'Listed only in its own canton? If you choose it, you pay any excess over your home tariff.',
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
          kind: 'icon',
          name: 'document',
          mark: 'partly',
          caption: localized(
            'Beim Vertragsspital ohne Listeneintrag fehlt der Kantonsanteil. Klären Sie die Kosten.',
            'Pour un hôpital conventionné hors liste, le canton ne contribue pas. Vérifiez les frais.',
            'Per un ospedale convenzionato fuori elenco manca la quota cantonale. Verifichi i costi.',
            'At an unlisted hospital with an insurer contract, the canton pays no share. Check costs.',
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
            {
              icon: 'phone',
              label: localized('Erstkontakt', 'Contact', 'Contatto', 'First contact')[l],
            },
            {
              icon: 'doctor',
              label: localized('Zuweisung', 'Orientation', 'Invio', 'Referral')[l],
            },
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
            'Kein Spital auf Ihrer kantonalen Liste bietet die Behandlung? Kostengutsprache einholen.',
            'Soin indisponible dans les hôpitaux de votre liste cantonale ? Demandez la garantie avant.',
            'Cura non disponibile negli ospedali del suo elenco cantonale? Chieda prima la garanzia.',
            'Care unavailable at hospitals on your home canton’s list? Obtain a cost guarantee first.',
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
            'Die Klinik muss für Ihre Reha zugelassen sein. Das Team beantragt die Kostengutsprache.',
            'La clinique doit être admise pour ces soins. L’équipe demande l’accord de la caisse.',
            'Serve una clinica autorizzata per queste cure. L’équipe chiede la garanzia alla cassa.',
            'The clinic must be approved for your rehab. Your care team asks the insurer for approval.',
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
            'Bei genehmigter Reha zahlen Sie die gleiche Kostenbeteiligung wie im Spital.',
            'Si le séjour est accepté, vous payez la participation habituelle d’une hospitalisation.',
            'Se il ricovero è approvato, paga la consueta partecipazione ai costi ospedalieri.',
            'Once approved, your usual hospital cost sharing applies.',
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
            { icon: 'insurance', label: localized('Kasse', 'Caisse', 'Cassa', 'Insurer')[l] },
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
        seconds: 6,
        cue: {
          kind: 'donut',
          parts: [{ value: 1 }, { value: 1 }],
          highlight: 0,
          centre: '50%',
          caption: localized(
            'Rettung in der Schweiz bei ernster Gefahr: Die Grundversicherung übernimmt die Hälfte.',
            'Pour un sauvetage en Suisse en cas de danger grave, l’assurance de base paie la moitié.',
            'Per un salvataggio in Svizzera in caso di grave pericolo, la base paga la metà.',
            'For a rescue from serious danger in Switzerland, basic insurance covers half the cost.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'amount',
          icon: 'shield',
          text: 'CHF 5’000',
          caption: localized(
            'Für solche Rettungen zahlt die Kasse höchstens CHF 5’000 pro Kalenderjahr.',
            'Pour ces sauvetages, la caisse verse au maximum CHF 5’000 par année civile.',
            'Per questi salvataggi la cassa paga al massimo CHF 5’000 per anno civile.',
            'For these rescues, the insurer pays up to CHF 5’000 per calendar year.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'split',
          parts: [
            { value: 1000, label: localized('Kasse', 'Caisse', 'Cassa', 'Insurer')[l] },
            { value: 1000, label: localized('Rest', 'Solde', 'Resto', 'Balance')[l] },
          ],
          highlight: 0,
          caption: localized(
            'Beispiel: Erste Rettung, CHF 2’000. Vor Kostenbeteiligung zahlt die Kasse CHF 1’000.',
            'Exemple : premier sauvetage, CHF 2’000. La moitié fait CHF 1’000 avant participation.',
            'Esempio: primo salvataggio, CHF 2’000. La metà è CHF 1’000 prima della partecipazione.',
            'Example: first rescue, CHF 2’000. Before cost sharing, the insurer pays CHF 1’000.',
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
            'Medizinisch nötiger Spezialtransport zur Behandlung: 50 %, höchstens CHF 500 pro Jahr.',
            'Transport spécial nécessaire pour se faire soigner : 50 %, au plus CHF 500 par an.',
            'Trasporto speciale necessario per le cure: 50%, al massimo CHF 500 l’anno.',
            'For medically necessary special transport to treatment: 50%, up to CHF 500 a year.',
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
            { icon: 'insurance', label: localized('Kasse', 'Caisse', 'Cassa', 'Insurer')[l] },
            { icon: 'person', label: localized('Sie', 'Vous', 'Lei', 'You')[l] },
            { icon: 'map', label: localized('Kanton', 'Canton', 'Cantone', 'Canton')[l] },
          ],
          caption: localized(
            'Ihr Pflegebeitrag ist begrenzt. Die Restkosten tragen Kanton oder Gemeinde.',
            'Votre contribution aux soins est plafonnée. Le canton ou la commune finance le solde.',
            'La sua quota per le cure ha un limite. Il Cantone o il Comune copre i costi residui.',
            'Your care contribution is capped. The canton or municipality covers the remaining costs.',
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
              label: localized('Haushaltshilfe', 'Aide ménagère', 'Aiuto domestico', 'Housework')[
                l
              ],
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
    ],
  },
];
