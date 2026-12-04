import { type FaqEntry, localized } from './types';

const patient = localized('Sie', 'Vous', 'Lei', 'You');
const practice = localized('Praxis', 'Cabinet', 'Studio', 'Practice');
const deductible = localized('Franchise', 'Franchise', 'Franchigia', 'Deductible');
const retention = localized('Selbstbehalt', 'Quote-part', 'Aliquota percentuale', 'Co-payment');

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
                'Refund form',
              )[l],
            },
            { mark: 'yes', label: localized('QR-Blatt', 'Feuille QR', 'Foglio QR', 'QR sheet')[l] },
          ],
          caption: localized(
            'Rechnung an Sie? Prüfen Sie sie und legen Sie Rückforderungsbeleg und QR-Blatt bereit.',
            'Facture à votre nom ? Vérifiez-la et préparez le justificatif et la feuille QR.',
            'Fattura intestata a lei? La controlli e prepari il giustificativo e il foglio QR.',
            'Bill addressed to you? Check it and get the refund form and QR code sheet ready.',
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
            'Submit the refund form. CSS reimburses the covered costs minus your share.',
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
            'Beim Tiers payant zahlt CSS direkt an die Praxis. Sie erhalten eine Rechnungskopie.',
            'En tiers payant, la CSS paie le cabinet directement. Vous recevez une copie de la facture.',
            'Con il terzo pagante la CSS paga lo studio medico. Lei riceve una copia della fattura.',
            'Under tiers payant, CSS pays the practice directly. You get a copy of the bill.',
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
            localized('Eingang', 'Reçu', 'Arrivo', 'Received')[l],
            localized('30 Tage', '30 jours', '30 giorni', '30 days')[l],
          ],
          span: [0, 1],
          caption: localized(
            'Meist erfolgt die Rückerstattung innert 30 Tagen nach Eingang der Rechnung.',
            'Le remboursement a généralement lieu dans les 30 jours après réception de la facture.',
            'Il rimborso avviene di solito entro 30 giorni dal ricevimento della fattura.',
            'Refunds usually arrive within 30 days of the insurer receiving the bill.',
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
          items: [{ icon: 'app', label: 'myCSS' }, { icon: 'chat' }],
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
            'Beispiel einer gedeckten Arztrechnung. Ihre Jahresfranchise ist bereits ausgeschöpft.',
            'Exemple de facture médicale couverte. Votre franchise annuelle est déjà atteinte.',
            'Esempio di fattura medica coperta. Ha già raggiunto la franchigia annua.',
            'Example of a covered doctor’s bill. You have already met your annual deductible.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'split',
          parts: [
            { value: 20, label: patient[l] },
            { value: 180, label: 'CSS' },
          ],
          highlight: 0,
          caption: localized(
            'Ist der volle übliche Selbstbehalt noch geschuldet, zahlen Sie 10 %, also CHF 20.',
            'Si la quote-part ordinaire s’applique en entier, vous payez 10 %, soit CHF 20.',
            'Se si applica per intero l’aliquota percentuale ordinaria, paga il 10%, cioè CHF 20.',
            'If the full standard co-payment still applies, your 10% share is CHF 20.',
          )[l],
        },
      },
      {
        seconds: 4,
        cue: {
          kind: 'split',
          parts: [
            { value: 20, label: patient[l] },
            { value: 180, label: 'CSS' },
          ],
          highlight: 1,
          caption: localized(
            'Die Versicherung übernimmt die übrigen CHF 180.',
            'L’assureur prend en charge les CHF 180 restants.',
            'L’assicuratore paga i restanti CHF 180.',
            'The insurer covers the remaining CHF 180.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'checklist',
          items: [
            { mark: 'yes', label: deductible[l] },
            {
              mark: 'yes',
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
          kind: 'checklist',
          items: [
            { mark: 'yes', label: localized('Praxis', 'Cabinet', 'Studio medico', 'Provider')[l] },
            { mark: 'yes', label: localized('Behandlung', 'Traitement', 'Cura', 'Treatment')[l] },
            { mark: 'yes', label: localized('Betrag', 'Montant', 'Importo', 'Amount')[l] },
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
          kind: 'row',
          items: [
            { icon: 'insurance', label: 'CSS' },
            { icon: 'person', label: patient[l] },
          ],
          caption: localized(
            'Die Abrechnung zeigt den Beitrag der CSS und den Betrag, der auf Sie entfällt.',
            'Le décompte indique la part prise en charge par la CSS et celle qui vous revient.',
            'Il conteggio indica quanto paga la CSS e quanto resta a suo carico.',
            'The statement shows how much CSS covers and how much you pay.',
          )[l],
        },
      },
      {
        seconds: 6,
        cue: {
          kind: 'checklist',
          items: [
            { mark: 'yes', label: deductible[l] },
            { mark: 'yes', label: retention[l] },
            {
              mark: 'yes',
              label: localized(
                'Ungedeckte Kosten',
                'Frais non couverts',
                'Costi non coperti',
                'Uncovered costs',
              )[l],
            },
          ],
          caption: localized(
            'Ihr Anteil ist nach Franchise, Selbstbehalt und allfälligen ungedeckten Kosten aufgeteilt.',
            'Votre part comprend la franchise, la quote-part et les éventuels frais non couverts.',
            'La sua quota comprende franchigia, aliquota percentuale ed eventuali costi non coperti.',
            'Your share includes any deductible, co-payment and uncovered costs shown.',
          )[l],
        },
      },
      {
        seconds: 4,
        cue: {
          kind: 'row',
          arrows: true,
          items: [{ icon: 'bill' }, { icon: 'chat' }],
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
          items: [{ icon: 'upload' }, { icon: 'folder' }],
          caption: localized(
            'Legen Sie das Original nach dem Hochladen für Rückfragen zur Rechnung ab.',
            'Après l’envoi en ligne, gardez l’original pour toute question sur la facture.',
            'Dopo l’invio online conservi l’originale per eventuali domande sulla fattura.',
            'After uploading a bill, keep the original in case there are questions about it.',
          )[l],
        },
      },
      {
        seconds: 5,
        cue: {
          kind: 'icon',
          name: 'abroad',
          caption: localized(
            'Bei Rechnungen aus dem Ausland kann CSS das Original per Post verlangen.',
            'Pour une facture de l’étranger, la CSS peut demander l’original par courrier.',
            'Per le fatture estere la CSS può chiedere l’originale per posta.',
            'For bills from abroad, CSS may ask you to post the original.',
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
            'Müssen Sie ein Original einsenden, behalten Sie eine Kopie für Ihre Unterlagen.',
            'Si vous devez envoyer un original, gardez-en une copie dans vos dossiers.',
            'Se deve spedire un originale, ne conservi una copia per il suo archivio.',
            'If you need to send an original, keep a copy for your records.',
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
            'Melden Sie Ihre neue Adresse über myCSS oder das Adressformular auf css.ch.',
            'Annoncez votre nouvelle adresse dans myCSS ou via le formulaire d’adresse sur css.ch.',
            'Comunichi il nuovo indirizzo in myCSS o con il modulo per il cambio d’indirizzo su css.ch.',
            'Report your new address in myCSS or use the change of address form on css.ch.',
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
            'Dans myCSS, ouvrez « Documents » dans votre profil pour obtenir l’attestation fiscale PDF.',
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
            'Il indique les primes et vos frais. C’est l’année du décompte qui compte.',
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
          kind: 'timeline',
          points: ['08:00', '18:00'],
          span: [0, 1],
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
          items: [{ icon: 'laptop' }, { icon: 'send' }],
          caption: localized(
            'Möchten Sie lieber schreiben? Senden Sie Ihre Frage über das Kontaktformular auf css.ch.',
            'Vous préférez écrire ? Envoyez votre question via le formulaire de contact sur css.ch.',
            'Preferisce scrivere? Invii la domanda con il modulo di contatto su css.ch.',
            'Prefer to write? Send your question using the contact form on css.ch.',
          )[l],
        },
      },
    ],
  },
];
