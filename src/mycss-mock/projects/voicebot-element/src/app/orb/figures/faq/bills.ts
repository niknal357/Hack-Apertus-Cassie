import { type ExampleLocale, type FaqEntry, localized } from './types';

const patient = localized('Sie', 'Vous', 'Lei', 'You');
const practice = localized('Praxis', 'Cabinet', 'Studio', 'Practice');
const deductible = localized('Franchise', 'Franchise', 'Franchigia', 'Deductible');

function exampleShares(locale: ExampleLocale) {
  return [
    { value: 20, label: patient[locale] },
    { value: 180, label: 'CSS' },
  ];
}

export const bills: FaqEntry[] = [
  {
    id: 'bills-01',
    question: localized(
      'Wie reiche ich eine Rechnung ein?',
      'Comment transmettre une facture ?',
      'Come posso inviare una fattura?',
      'How do I send in a bill?',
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
                'Rückforderungsbeleg',
                'Justificatif',
                'Giustificativo',
                'Refund copy',
              )[l],
            },
            {
              mark: 'yes',
              label: localized('QR-Code-Blatt', 'Feuille QR', 'Foglio QR', 'QR sheet')[l],
            },
          ],
          caption: localized(
            'Rechnung an Sie? Zahlen Sie sie. Halten Sie Rückforderungsbeleg und QR-Code-Blatt bereit.',
            'Payez la facture à votre nom. Préparez le justificatif de remboursement et la feuille QR.',
            'Paghi la fattura a lei intestata. Prepari il giustificativo di rimborso e il foglio QR.',
            'Pay the bill addressed to you. Have the refund copy and QR code sheet ready.',
          )[l],
        },
      },
      {
        seconds: 4,
        cue: {
          kind: 'row',
          arrows: true,
          items: [{ icon: 'camera' }, { icon: 'app', label: 'myCSS' }],
          caption: localized(
            'Fotografieren Sie alle Seiten lesbar und laden Sie sie in der myCSS-App hoch.',
            'Prenez une photo lisible de chaque page et envoyez le tout dans l’appli myCSS.',
            'Fotografi ogni pagina in modo leggibile e carichi le foto nell’app myCSS.',
            'Take a clear photo of every page and upload the photos in the myCSS app.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [{ icon: 'letter' }, { icon: 'insurance', label: 'CSS' }],
          caption: localized(
            'Per Post schicken Sie die Unterlagen an CSS, Postfach 2550, 6002 Luzern.',
            'Par courrier, envoyez les documents à CSS, case postale 2550, 6002 Lucerne.',
            'Per posta, invii i documenti a CSS, casella postale 2550, 6002 Lucerna.',
            'By post, send the documents to CSS, PO Box 2550, 6002 Luzern.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'bills-02',
    question: localized(
      'Wer bezahlt den Arzt, ich oder die Versicherung?',
      'Qui paie le médecin, moi ou l’assureur ?',
      'Chi paga il medico, io o l’assicuratore?',
      'Who pays the doctor: me or the insurer?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          arrowLabels: [localized('zahlt', 'paie', 'paga', 'pays')[l]],
          items: [
            { icon: 'person', label: patient[l] },
            { icon: 'doctor', label: practice[l] },
          ],
          caption: localized(
            'Beim Tiers garant erhalten Sie die Rechnung und bezahlen die Praxis.',
            'En tiers garant, vous recevez la facture et payez le cabinet.',
            'Con il terzo garante riceve la fattura e paga lo studio medico.',
            'Under tiers garant, the practice bills you and you pay the practice.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          arrowLabels: [localized('erstattet', 'rembourse', 'rimborsa', 'refunds')[l]],
          items: [
            { icon: 'insurance', label: 'CSS' },
            { icon: 'person', label: patient[l] },
          ],
          caption: localized(
            'Reichen Sie den Beleg ein. CSS erstattet die gedeckten Kosten abzüglich Ihres Anteils.',
            'Envoyez le justificatif. La CSS rembourse les frais couverts, moins votre part.',
            'Invii il giustificativo. La CSS rimborsa i costi coperti, dedotta la sua quota.',
            'Submit the refund copy. CSS reimburses the covered costs minus your share.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          arrowLabels: [localized('zahlt', 'paie', 'paga', 'pays')[l]],
          items: [
            { icon: 'insurance', label: 'CSS' },
            { icon: 'doctor', label: practice[l] },
          ],
          caption: localized(
            'Beim Tiers payant zahlt CSS die Praxis. Die Praxis schickt Ihnen eine Rechnungskopie.',
            'En tiers payant, la CSS paie le cabinet. Celui-ci vous envoie une copie de la facture.',
            'Con il terzo pagante la CSS paga lo studio, che le invia una copia della fattura.',
            'Under tiers payant, CSS pays the practice. The practice sends you a copy of the bill.',
          )[l],
        },
      },
      {
        seconds: 4,
        cue: {
          kind: 'row',
          arrows: true,
          arrowLabels: [localized('Anteil', 'part', 'quota', 'share')[l]],
          items: [
            { icon: 'person', label: patient[l] },
            { icon: 'insurance', label: 'CSS' },
          ],
          caption: localized(
            'Ist ein Anteil offen, stellt CSS ihn Ihnen in Rechnung.',
            'Si une part reste à votre charge, la CSS vous la facture.',
            'Se resta una quota a suo carico, la CSS gliela fattura.',
            'If you owe a share, CSS bills you for it.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'bills-03',
    question: localized(
      'Wie lange dauert eine Rückerstattung?',
      'Combien de temps prend un remboursement ?',
      'Quanto tempo ci vuole per un rimborso?',
      'How long does a refund take?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'timeline',
          points: [
            localized('Eingang', 'Reçu', 'Arrivo', 'Receipt')[l],
            localized('Prüfung', 'Examen', 'Esame', 'Review')[l],
            localized('Zahlung', 'Versé', 'Pagato', 'Refund')[l],
          ],
          span: [0, 2],
          caption: localized(
            'CSS prüft die eingereichte Rechnung und zahlt danach den erstattungsfähigen Betrag aus.',
            'La CSS vérifie la facture reçue, puis verse le montant à rembourser.',
            'La CSS verifica la fattura ricevuta, poi versa l’importo da rimborsare.',
            'CSS checks the bill after it arrives, then pays the amount due.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'icon',
          name: 'documents',
          mark: 'question',
          caption: localized(
            'Es gibt keine feste gesetzliche Frist. Fehlen Angaben, dauert die Prüfung länger.',
            'La loi ne fixe pas de délai précis. Des informations manquantes prolongent l’examen.',
            'La legge non fissa un termine preciso. Se mancano dati, la verifica richiede più tempo.',
            'There is no fixed legal deadline. Missing information can slow the review.',
          )[l],
        },
      },
      {
        seconds: 4,
        cue: {
          kind: 'row',
          arrows: true,
          items: [{ icon: 'app', label: 'myCSS' }, { icon: 'phone' }],
          caption: localized(
            'Den Status sehen Sie in myCSS. Bei Verzögerungen hilft der Kundendienst.',
            'Suivez la facture dans myCSS. En cas de retard, contactez le service clientèle.',
            'Segua lo stato della fattura in myCSS. In caso di ritardo contatti il servizio clienti.',
            'Track your bill in myCSS. For delays, call CSS.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'bills-04',
    question: localized(
      'Warum wurde meine Rechnung nicht vollständig bezahlt?',
      'Pourquoi ma facture n’a-t-elle pas été entièrement remboursée ?',
      'Perché la mia fattura non è stata rimborsata integralmente?',
      'Why was my bill not paid in full?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'amount',
          icon: 'bill',
          text: 'CHF 200',
          caption: localized(
            'Beispiel für Erwachsene mit ausgeschöpfter Franchise: CHF 200 für gedeckte Arztkosten.',
            'Exemple pour un adulte ayant atteint sa franchise : CHF 200 de soins couverts.',
            'Esempio per un adulto che ha raggiunto la franchigia: CHF 200 di cure coperte.',
            'Example for an adult who has met the deductible: CHF 200 for covered treatment.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'split',
          parts: exampleShares(l),
          highlight: 0,
          caption: localized(
            'Der übliche Selbstbehalt beträgt 10 %, höchstens CHF 700 im Jahr. Hier sind es CHF 20.',
            'La quote-part ordinaire est de 10 %, au maximum CHF 700 par an. Ici, elle est de CHF 20.',
            'L’aliquota percentuale ordinaria è del 10%, al massimo CHF 700 all’anno. Qui sono CHF 20.',
            'The usual co-payment is 10%, up to CHF 700 a year. In this example you pay CHF 20.',
          )[l],
        },
      },
      {
        seconds: 4,
        cue: {
          kind: 'split',
          parts: exampleShares(l),
          highlight: 1,
          caption: localized(
            'CSS übernimmt die übrigen CHF 180.',
            'La CSS prend en charge les CHF 180 restants.',
            'La CSS paga i restanti CHF 180.',
            'CSS covers the remaining CHF 180.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'checklist',
          items: [
            { mark: 'question', label: deductible[l] },
            {
              mark: 'question',
              label: localized(
                'Ungedeckte Kosten',
                'Frais non couverts',
                'Costi non coperti',
                'Uncovered costs',
              )[l],
            },
          ],
          caption: localized(
            'Andere mögliche Abzüge sind die offene Franchise und nicht versicherte Leistungen.',
            'Une franchise encore due ou des soins non couverts peuvent aussi expliquer un écart.',
            'La differenza può dipendere anche da una franchigia residua o da prestazioni non coperte.',
            'A remaining deductible or an uncovered service can also explain a difference.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'pharmacy',
          amount: '40%',
          caption: localized(
            'Bei bestimmten teureren Medikamenten kann der Selbstbehalt 40 % betragen.',
            'Pour certains médicaments plus chers, la quote-part peut atteindre 40 %.',
            'Per alcuni farmaci più cari l’aliquota percentuale può essere del 40%.',
            'For certain higher-priced medicines, the co-payment can be 40%.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'amount',
          icon: 'hospital',
          text: 'CHF 15',
          caption: localized(
            'Bei einem Spitalaufenthalt können zusätzlich CHF 15 pro Tag anfallen.',
            'En cas d’hospitalisation, une contribution de CHF 15 par jour peut s’ajouter.',
            'In caso di ricovero può aggiungersi un contributo di CHF 15 al giorno.',
            'An inpatient hospital stay can also carry a contribution of CHF 15 per day.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'bills-05',
    question: localized(
      'Wie lese ich meine Leistungsabrechnung?',
      'Comment lire mon décompte de prestations ?',
      'Come si legge il conteggio delle prestazioni?',
      'How do I read my statement of benefits?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'row',
          items: [
            { icon: 'bill', label: localized('Rechnung', 'Facture', 'Fattura', 'Bill')[l] },
            {
              icon: 'document',
              label: localized('Abrechnung', 'Décompte', 'Conteggio', 'Statement')[l],
            },
          ],
          caption: localized(
            'Vergleichen Sie Praxis, Behandlung und Betrag mit Ihrer Rechnung oder Rechnungskopie.',
            'Comparez le cabinet, le traitement et le montant avec la facture ou sa copie.',
            'Confronti lo studio medico, la cura e l’importo con la fattura o la sua copia.',
            'Match the provider, treatment and amount to your bill or bill copy.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'split',
          parts: exampleShares(l),
          highlight: 1,
          caption: localized(
            'Beispiel: Von einer Rechnung über CHF 200 übernimmt CSS CHF 180.',
            'Exemple : sur une facture de CHF 200, la CSS prend en charge CHF 180.',
            'Esempio: su una fattura di CHF 200, la CSS paga CHF 180.',
            'Example: CSS covers CHF 180 of a CHF 200 bill.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'split',
          parts: exampleShares(l),
          highlight: 0,
          caption: localized(
            'Hier zahlen Sie CHF 20 Selbstbehalt. Prüfen Sie auch Franchise und ungedeckte Kosten.',
            'Ici, la quote-part est de CHF 20. Vérifiez aussi la franchise et les frais non couverts.',
            'Qui paga CHF 20 di aliquota percentuale. Verifichi anche franchigia e costi non coperti.',
            'Here your co-payment is CHF 20. Check for any deductible or uncovered costs as well.',
          )[l],
        },
      },
      {
        seconds: 4,
        cue: {
          kind: 'row',
          arrows: true,
          items: [{ icon: 'bill' }, { icon: 'phone' }],
          caption: localized(
            'Ein Posten ist unklar? Fragen Sie den Kundendienst nach dieser Rechnungsposition.',
            'Une ligne vous semble peu claire ? Indiquez-la au service clientèle.',
            'Una voce non è chiara? Chieda al servizio clienti di spiegarle quella voce.',
            'If a charge is unclear, ask customer service about that line on the statement.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'bills-06',
    question: localized(
      'Muss ich die Originalrechnungen aufbewahren?',
      'Dois-je conserver les factures originales ?',
      'Devo conservare le fatture originali?',
      'Do I need to keep the original bills?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [{ icon: 'bill' }, { icon: 'folder' }],
          caption: localized(
            'Behalten Sie die Rechnung, bis Sie die Abrechnung geprüft und offene Fragen geklärt haben.',
            'Gardez la facture le temps de vérifier le décompte et de clarifier les points en suspens.',
            'Conservi la fattura fino alla verifica del conteggio e al chiarimento di eventuali dubbi.',
            'Keep the bill while you check the statement and resolve any questions.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'checklist',
          items: [
            { mark: 'yes', label: localized('Rechnung', 'Facture', 'Fattura', 'Bill')[l] },
            {
              mark: 'yes',
              label: localized(
                'Auslandfragebogen',
                'Questionnaire',
                'Questionario',
                'Treatment form',
              )[l],
            },
            {
              mark: 'yes',
              label: localized(
                'Zahlungsnachweis',
                'Preuve de paiement',
                'Prova di pagamento',
                'Proof of payment',
              )[l],
            },
          ],
          caption: localized(
            'Auslandrechnung? Legen Sie den Auslandfragebogen und den Zahlungsnachweis bei.',
            'Soins à l’étranger ? Joignez à la facture le questionnaire et la preuve de paiement.',
            'Per cure all’estero, alleghi alla fattura il questionario e la prova di pagamento.',
            'For bills from abroad, include the overseas treatment form and proof of payment.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [{ icon: 'documents' }, { icon: 'letter' }],
          caption: localized(
            'Per Post senden Sie die Originale an CSS. Machen Sie vorher Kopien für Ihre Unterlagen.',
            'Par courrier, envoyez les originaux à la CSS. Gardez-en d’abord une copie.',
            'Per posta invii gli originali alla CSS. Prima ne faccia una copia per il suo archivio.',
            'If submitting by post, copy the originals for your records, then mail them to CSS.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'row',
          items: [{ icon: 'app', label: 'myCSS' }, { icon: 'folder' }],
          arrows: true,
          caption: localized(
            'Bei Einreichung in myCSS behalten Sie die Originale der Auslandrechnungen für Rückfragen.',
            'Si vous passez par myCSS, gardez les originaux des factures étrangères à disposition.',
            'Se usa myCSS, conservi gli originali delle fatture estere per eventuali richieste.',
            'If you submit through myCSS, keep the foreign bills in case CSS asks for the originals.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'bills-07',
    question: localized(
      'Wozu dient meine Versicherungskarte?',
      'À quoi sert ma carte d’assuré ?',
      'A cosa serve la tessera d’assicurato?',
      'What is my insurance card for?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [{ icon: 'id-card' }, { icon: 'doctor', label: practice[l] }],
          caption: localized(
            'Zeigen Sie die Karte in der Praxis oder im Spital. Sie enthält Ihre Versicherungsdaten.',
            'Présentez la carte au cabinet ou à l’hôpital. Elle contient vos données d’assurance.',
            'Mostri la tessera nello studio medico o in ospedale. Contiene i suoi dati assicurativi.',
            'Show the card at the practice or hospital so staff can record your insurance details.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [{ icon: 'pharmacy' }, { icon: 'insurance', label: 'CSS' }],
          caption: localized(
            'Mit Karte und Rezept kann die Apotheke gedeckte Medikamente direkt mit CSS abrechnen.',
            'Carte et ordonnance en main, la pharmacie peut facturer les médicaments couverts à la CSS.',
            'Con tessera e ricetta la farmacia può fatturare i farmaci coperti direttamente alla CSS.',
            'With the card and prescription, the pharmacy can bill CSS directly for covered medicines.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'row',
          arrows: true,
          items: [{ icon: 'id-card' }, { icon: 'abroad' }],
          caption: localized(
            'EU/EFTA und UK: Bei nötiger Behandlung während einer Reise zeigen Sie die Rückseite.',
            'En voyage dans l’UE, l’AELE ou au Royaume-Uni, le verso sert pour les soins nécessaires.',
            'In viaggio nell’UE, nell’AELS o nel Regno Unito, mostri il retro per le cure necessarie.',
            'In the EU, EFTA or UK, show the back for medically necessary public care during a visit.',
          )[l],
        },
      },
      {
        seconds: 4,
        cue: {
          kind: 'icon',
          name: 'id-card',
          mark: 'yes',
          caption: localized(
            'Nehmen Sie die physische Karte mit auf die Reise. Die digitale Karte allein genügt nicht.',
            'Emportez la carte physique en voyage. La carte dans l’appli ne suffit pas.',
            'In viaggio porti la tessera fisica. Quella nell’app da sola non basta.',
            'Take the physical card on your trip. The digital card alone is insufficient.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'bills-08',
    question: localized(
      'Wie ändere ich meine Adresse oder meine Bankverbindung?',
      'Comment modifier mon adresse ou mes coordonnées bancaires ?',
      'Come cambio il mio indirizzo o le coordinate bancarie?',
      'How do I change my address or bank details?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [{ icon: 'app', label: 'myCSS' }, { icon: 'home' }],
          caption: localized(
            'Melden Sie den Umzug in myCSS oder per Formular auf css.ch. Die Prämie kann sich ändern.',
            'Annoncez l’adresse dans myCSS ou via le formulaire sur css.ch. La prime peut changer.',
            'Comunichi l’indirizzo in myCSS o con il modulo su css.ch. Il premio può cambiare.',
            'Report a move in myCSS or via the form on css.ch. Your premium may change.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [{ icon: 'app', label: 'myCSS' }, { icon: 'wallet' }],
          caption: localized(
            'Ihr Konto für Rückzahlungen ändern Sie in myCSS oder mit dem Kontoformular auf css.ch.',
            'Modifiez le compte de remboursement dans myCSS ou via le formulaire de compte sur css.ch.',
            'Modifichi il conto per i rimborsi in myCSS o con l’apposito modulo su css.ch.',
            'Update the account for refunds in myCSS or use the payment account form on css.ch.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [{ icon: 'family' }, { icon: 'approval' }],
          caption: localized(
            'Das Konto gilt für die ganze Familie. Wer die Prämien zahlt, muss die Änderung bestätigen.',
            'Le compte est familial. La personne qui paie les primes doit approuver le changement.',
            'Il conto vale per tutta la famiglia. Chi paga i premi deve approvare la modifica.',
            'The account applies to the whole family. The person who pays the premiums must approve it.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'bills-09',
    question: localized(
      'Wo bekomme ich die Unterlagen für meine Steuererklärung?',
      'Où obtenir les documents pour ma déclaration d’impôts ?',
      'Dove trovo i documenti per la dichiarazione d’imposta?',
      'Where do I get the documents for my tax return?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [
            { icon: 'profile', label: localized('Profil', 'Profil', 'Profilo', 'Profile')[l] },
            {
              icon: 'folder',
              label: localized('Dokumente', 'Documents', 'Documenti', 'Documents')[l],
            },
          ],
          caption: localized(
            'Im myCSS-Profil finden Sie unter «Dokumente» den jährlichen Steuerauszug als PDF.',
            'Dans votre profil myCSS, sous « Documents », téléchargez l’attestation fiscale en PDF.',
            'Nel profilo myCSS apra «Documenti» per scaricare l’estratto fiscale annuale in PDF.',
            'Open Documents in your myCSS profile to download your annual tax statement as a PDF.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'checklist',
          items: [
            { mark: 'yes', label: localized('Prämien', 'Primes', 'Premi', 'Premiums')[l] },
            {
              mark: 'yes',
              label: localized(
                'Eigene Kosten',
                'Frais à votre charge',
                'Costi a suo carico',
                'Your costs',
              )[l],
            },
          ],
          caption: localized(
            'Er zeigt Prämien und eigene Kosten. Massgebend ist das Jahr der Abrechnung.',
            'Elle indique les primes et vos frais. C’est l’année du décompte qui compte.',
            'Indica i premi e i costi a suo carico. Conta l’anno del conteggio della CSS.',
            'It shows premiums and your own costs. Bills appear in the year CSS settles them.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [{ icon: 'laptop' }, { icon: 'letter' }],
          caption: localized(
            'Ohne myCSS bestellen Sie den Auszug auf css.ch. Danach kommt er jedes Jahr per Post.',
            'Sans myCSS, commandez-la sur css.ch. Elle arrivera ensuite chaque année par courrier.',
            'Senza myCSS lo ordini su css.ch. In seguito lo riceverà ogni anno per posta.',
            'Without myCSS, order the statement on css.ch. It then comes by post each year.',
          )[l],
        },
      },
    ],
  },
  {
    id: 'bills-10',
    question: localized(
      'Wie erreiche ich eine Person beim Kundendienst?',
      'Comment parler à une personne du service clientèle ?',
      'Come posso parlare con una persona del servizio clienti?',
      'How do I reach a person at customer service?',
    ),
    steps: (l) => [
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [{ icon: 'phone' }, { icon: 'person' }],
          caption: localized(
            'Unter 0844 277 277 erreichen Sie das Kundenservice-Center der CSS.',
            'Pour parler au service clientèle de la CSS, appelez le 0844 277 277.',
            'Per parlare con il servizio clienti della CSS chiami lo 0844 277 277.',
            'To speak to someone at the CSS Customer Service Centre, call 0844 277 277.',
          )[l],
        },
      },
      {
        seconds: 4,
        cue: {
          kind: 'row',
          items: [
            { icon: 'calendar', label: localized('Mo–Fr', 'Lu–ve', 'Lu–ve', 'Mon–Fri')[l] },
            { icon: 'time', label: '08:00–18:00' },
          ],
          caption: localized(
            'Das Team ist von Montag bis Freitag von 8 bis 18 Uhr für Sie da.',
            'L’équipe vous répond du lundi au vendredi, de 8 h à 18 h.',
            'Il team risponde dal lunedì al venerdì, dalle 8 alle 18.',
            'The team takes calls Monday to Friday, from 8 am to 6 pm.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'row',
          arrows: true,
          items: [{ icon: 'place' }, { icon: 'person' }],
          caption: localized(
            'Für ein Gespräch vor Ort finden Sie Ihre Agentur und deren Öffnungszeiten auf css.ch.',
            'Pour un entretien sur place, trouvez votre agence CSS et ses horaires sur css.ch.',
            'Per parlare di persona, cerchi su css.ch l’agenzia CSS più vicina e gli orari.',
            'To speak in person, find your nearest CSS agency and its opening hours on css.ch.',
          )[l],
        },
      },
    ],
  },
];
