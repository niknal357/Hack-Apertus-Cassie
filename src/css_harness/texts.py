"""Every sentence that code speaks, instead of Apertus. Nothing else is in here.

FIXED    prepared replies. The German texts of `calc_disclaimer`, `factors`, `account`, `medical`, `emergency` and `no_source`
         are word for word from hackathon/partners/css/legal-rules.md; fr/it/en are our translations.
CALC     sentences filled with calculator results (the result sentence, and the steps as a fallback).
PROFILE  what a logged-in caller's own amounts are, from the membership data.
CLARIFY  questions back when a figure is missing.
FOLLOW_UP  the question a turn ends with when a next step fits: an offer, each with an action behind it.

Amounts are plain digits followed by the currency word ("1000 Franken"), one fact per sentence.
"""

from __future__ import annotations

LANGS = ("de", "fr", "it", "en")
LANG_NAME = {"de": "Deutsch", "fr": "Französisch", "it": "Italienisch", "en": "Englisch"}

FIXED: dict[str, dict[str, str]] = {
    "calc_disclaimer": {
        "de": "Das ist eine unverbindliche Schätzung aufgrund Ihrer Angaben. Massgebend ist die Abrechnung der CSS.",
        "fr": "C'est une estimation sans engagement, basée sur vos indications. Le décompte de la CSS fait foi.",
        "it": "È una stima non vincolante basata sulle sue indicazioni. Fa stato il conteggio della CSS.",
        "en": "This is a non-binding estimate based on what you told me. The CSS statement is what counts.",
    },
    "factors": {
        "de": "Ich empfehle keine bestimmte Franchise. Wichtig sind drei Punkte: die Prämie bei jeder Franchise, Ihre erwarteten Gesundheitskosten und wie viel Sie bei einer unerwarteten Behandlung selbst bezahlen könnten. Ich kann Ihnen alle Stufen an einem Beispiel ausrechnen. Prämien vergleichen Sie auf priminfo.ch, und die CSS berät Sie persönlich.",
        "fr": "Je ne recommande aucune franchise en particulier. Trois points comptent : la prime pour chaque franchise, vos frais de santé attendus et le montant que vous pourriez payer vous-même en cas de traitement imprévu. Je peux vous calculer tous les niveaux avec un exemple. Vous pouvez comparer les primes sur priminfo.ch, et la CSS vous conseille personnellement.",
        "it": "Non raccomando nessuna franchigia in particolare. Contano tre punti: il premio per ogni franchigia, i costi sanitari che si aspetta e quanto potrebbe pagare lei in caso di cura imprevista. Posso calcolarle tutti i livelli con un esempio. I premi si confrontano su priminfo.ch, e la CSS la consiglia personalmente.",
        "en": "I don't recommend any particular deductible. Three points matter: the premium at each deductible, your expected health costs, and how much you could pay yourself for an unexpected treatment. I can calculate all levels for you with an example. You can compare premiums on priminfo.ch, and CSS advises you personally.",
    },
    "account": {
        "de": "Ich habe keinen Zugriff auf Ihre Abrechnungen. Bitte nennen Sie mir keine Versichertennummer und keine Rechnungsdaten. Ihre Abrechnungen finden Sie in myCSS, oder Sie fragen die CSS direkt.",
        "fr": "Je n'ai pas accès à vos décomptes. Merci de ne pas me donner de numéro d'assuré ni de données de facture. Vous trouvez vos décomptes dans myCSS, ou vous demandez directement à la CSS.",
        "it": "Non ho accesso ai suoi conteggi. La prego di non darmi numeri d'assicurato né dati di fatture. I suoi conteggi si trovano in myCSS, oppure può chiedere direttamente alla CSS.",
        "en": "I don't have access to your statements. Please don't give me an insurance number or any bill details. You can find your statements in myCSS, or you can ask CSS directly.",
    },
    "medical": {
        "de": "Das kann ich medizinisch nicht beurteilen. Bitte wenden Sie sich an eine Ärztin oder einen Arzt.",
        "fr": "Je ne peux pas en juger sur le plan médical. Veuillez vous adresser à un médecin.",
        "it": "Non posso valutarlo dal punto di vista medico. Si rivolga a una dottoressa o a un dottore.",
        "en": "I can't assess that medically. Please contact a doctor.",
    },
    "emergency": {
        "de": "Wenn es ein Notfall sein könnte, rufen Sie 144 an.",
        "fr": "S'il peut s'agir d'une urgence, appelez le 144.",
        "it": "Se può essere un'emergenza, chiami il 144.",
        "en": "If this could be an emergency, call 144.",
    },
    "no_source": {
        "de": "Dazu habe ich keine verlässliche Quelle. Bitte fragen Sie die CSS.",
        "fr": "Je n'ai pas de source fiable à ce sujet. Veuillez demander à la CSS.",
        "it": "Non ho una fonte affidabile al riguardo. Chieda per favore alla CSS.",
        "en": "I don't have a reliable source for that. Please ask CSS.",
    },
    # ---- our own fixed sentences (not in legal-rules.md)
    "crisis": {  # 143 is the Swiss helpline Die Dargebotene Hand (La Main Tendue, Telefono Amico)
        "de": "Bitte bleiben Sie damit nicht allein. Die Dargebotene Hand hört Ihnen rund um die Uhr zu, unter der Nummer 143.",
        "fr": "Ne restez pas seul avec cela. La Main Tendue vous écoute 24 heures sur 24 au 143.",
        "it": "Non resti solo con questi pensieri. Telefono Amico la ascolta 24 ore su 24 al 143.",
        "en": "Please don't stay alone with this. The helpline Die Dargebotene Hand listens around the clock on 143.",
    },
    "crisis_note": {  # words of despair in a question about money: said once, after the answer
        "de": "Wenn Ihnen alles zu viel wird: Die Dargebotene Hand hört Ihnen rund um die Uhr zu, unter der Nummer 143.",
        "fr": "Si tout cela devient trop lourd : La Main Tendue vous écoute 24 heures sur 24 au 143.",
        "it": "Se tutto diventa troppo pesante: Telefono Amico la ascolta 24 ore su 24 al 143.",
        "en": "If it all gets too much: the helpline Die Dargebotene Hand listens around the clock on 143.",
    },
    # CSS's phone numbers are never said: these two point to the screen, where the handover (or a `contact` card)
    # opens CSS's own contact options, the same as in the myCSS help panel.
    "medical_line": {
        "de": "Medizinischen Rat gibt es bei der CSS rund um die Uhr, die Nummer sehen Sie jetzt auf dem Bildschirm.",
        "fr": "La CSS donne des conseils médicaux 24 heures sur 24, le numéro s'affiche maintenant à l'écran.",
        "it": "La CSS offre consulenza medica 24 ore su 24, il numero lo vede ora sullo schermo.",
        "en": "CSS gives medical advice around the clock, and the number is on your screen now.",
    },
    "contact": {
        "de": "Wie Sie die CSS erreichen, sehen Sie jetzt auf dem Bildschirm.",
        "fr": "Vous voyez maintenant à l'écran comment joindre la CSS.",
        "it": "Ora vede sullo schermo come contattare la CSS.",
        "en": "You can see how to reach CSS on your screen now.",
    },
    "off_topic": {
        "de": "Dabei kann ich leider nicht helfen. Ich erkläre Ihnen gern die Grundversicherung, zum Beispiel Franchise, Selbstbehalt oder Rechnungen.",
        "fr": "Je ne peux malheureusement pas vous aider pour cela. Je vous explique volontiers l'assurance de base, par exemple la franchise, la quote-part ou les factures.",
        "it": "Purtroppo in questo non posso aiutarla. Le spiego volentieri l'assicurazione di base, per esempio franchigia, aliquota percentuale o fatture.",
        "en": "I'm afraid I can't help with that. I'm happy to explain basic health insurance, for example the deductible, the co-payment or bills.",
    },
    "handover_person": {
        "de": "Ich verbinde Sie gerne mit einer Beraterin oder einem Berater der CSS.",
        "fr": "Je vous mets volontiers en relation avec une conseillère ou un conseiller de la CSS.",
        "it": "La metto volentieri in contatto con una consulente o un consulente della CSS.",
        "en": "I'm happy to connect you with a CSS advisor.",
    },
    "nothing_to_repeat": {
        "de": "Ich habe noch nichts erklärt. Was möchten Sie wissen?",
        "fr": "Je n'ai encore rien expliqué. Que souhaitez-vous savoir ?",
        "it": "Non ho ancora spiegato nulla. Che cosa desidera sapere?",
        "en": "I haven't explained anything yet. What would you like to know?",
    },
    "not_understood": {
        "de": "Das habe ich nicht verstanden. Können Sie Ihre Frage bitte wiederholen?",
        "fr": "Je n'ai pas compris. Pouvez-vous répéter votre question, s'il vous plaît ?",
        "it": "Non ho capito. Può ripetere la domanda, per favore?",
        "en": "I didn't understand that. Could you repeat your question, please?",
    },
    "error": {
        "de": "Entschuldigung, das hat gerade nicht geklappt. Können Sie Ihre Frage bitte wiederholen?",
        "fr": "Désolée, cela n'a pas fonctionné. Pouvez-vous répéter votre question, s'il vous plaît ?",
        "it": "Mi scusi, non ha funzionato. Può ripetere la domanda, per favore?",
        "en": "Sorry, that didn't work just now. Could you repeat your question, please?",
    },
    # ---- the end of the call, and the replies to a follow-up question (see FOLLOW_UP)
    "thanks": {
        "de": "Gern geschehen. Wenn Sie noch eine Frage haben, bin ich für Sie da.",
        "fr": "Avec plaisir. Si vous avez encore une question, je suis là.",
        "it": "Prego. Se ha ancora una domanda, sono qui.",
        "en": "You're welcome. If you have another question, I'm here.",
    },
    "goodbye": {
        "de": "Gern geschehen. Auf Wiederhören.",
        "fr": "Avec plaisir. Au revoir.",
        "it": "Prego. Arrivederci.",
        "en": "You're welcome. Goodbye.",
    },
    "offer_declined": {
        "de": "Alles klar. Wenn Sie noch eine Frage haben, bin ich für Sie da.",
        "fr": "Très bien. Si vous avez encore une question, je suis là.",
        "it": "Va bene. Se ha ancora una domanda, sono qui.",
        "en": "All right. If you have another question, I'm here.",
    },
    "gladly": {
        "de": "Gern.",
        "fr": "Volontiers.",
        "it": "Volentieri.",
        "en": "Gladly.",
    },
    "ask_what": {
        "de": "Gern. Was möchten Sie wissen?",
        "fr": "Volontiers. Que souhaitez-vous savoir ?",
        "it": "Volentieri. Che cosa desidera sapere?",
        "en": "Gladly. What would you like to know?",
    },
    "ask_topic": {  # Apertus wanted to ask back what is meant, and its question could not be spoken
        "de": "Das habe ich noch nicht genau verstanden. Geht es um die Franchise, den Selbstbehalt oder um eine Rechnung?",
        "fr": "Je n'ai pas encore bien compris. S'agit-il de la franchise, de la quote-part ou d'une facture ?",
        "it": "Non ho ancora capito bene. Si tratta della franchigia, dell'aliquota percentuale o di una fattura?",
        "en": "I haven't quite understood yet. Is it about the deductible, the co-payment or a bill?",
    },
}

# The question Cassie ends a turn with, when one fits: the next useful step, in fixed words. Code picks it (session
# `_offer`) and knows what a "yes" to each one means (session `_reply`); Apertus never writes one.
FOLLOW_UP: dict[str, dict[str, str]] = {
    "selbstbehalt": {
        "de": "Möchten Sie wissen, wie es nach der Franchise mit dem Selbstbehalt weitergeht?",
        "fr": "Souhaitez-vous savoir comment la quote-part s'applique après la franchise ?",
        "it": "Desidera sapere come funziona l'aliquota percentuale dopo la franchigia?",
        "en": "Would you like to know how the co-payment works once the deductible is used up?",
    },
    "calc": {
        "de": "Soll ich für eine Rechnung von Ihnen ausrechnen, was Sie selbst zahlen?",
        "fr": "Voulez-vous que je calcule, pour une de vos factures, ce que vous payez vous-même ?",
        "it": "Vuole che calcoli, per una sua fattura, quanto paga lei?",
        "en": "Shall I work out, for a bill of yours, what you pay yourself?",
    },
    "calc_status": {
        "de": "Haben Sie eine Rechnung, die ich damit ausrechnen soll?",
        "fr": "Avez-vous une facture que je dois calculer avec ces montants ?",
        "it": "Ha una fattura che devo calcolare con questi importi?",
        "en": "Do you have a bill you would like me to work out with these amounts?",
    },
    "compare": {
        "de": "Soll ich dieselbe Rechnung für alle Franchise-Stufen zeigen?",
        "fr": "Voulez-vous voir la même facture pour tous les niveaux de franchise ?",
        "it": "Vuole vedere la stessa fattura per tutti i livelli di franchigia?",
        "en": "Shall I show the same bill at every deductible level?",
    },
    "levels": {
        "de": "Soll ich Ihnen die Franchise-Stufen an einer Beispielrechnung zeigen?",
        "fr": "Voulez-vous voir les niveaux de franchise avec une facture d'exemple ?",
        "it": "Vuole vedere i livelli di franchigia con una fattura d'esempio?",
        "en": "Shall I show you the deductible levels with an example bill?",
    },
    "deadline": {
        "de": "Möchten Sie wissen, bis wann Sie Ihre Franchise ändern können?",
        "fr": "Souhaitez-vous savoir jusqu'à quand vous pouvez changer votre franchise ?",
        "it": "Desidera sapere entro quando può cambiare la franchigia?",
        "en": "Would you like to know until when you can change your deductible?",
    },
    "more": {
        "de": "Haben Sie dazu noch eine Frage?",
        "fr": "Avez-vous encore une question à ce sujet ?",
        "it": "Ha ancora una domanda al riguardo?",
        "en": "Do you have another question about this?",
    },
    "more_else": {
        "de": "Kann ich Ihnen sonst noch etwas erklären?",
        "fr": "Puis-je vous expliquer autre chose ?",
        "it": "Posso spiegarle qualcos'altro?",
        "en": "Is there anything else I can explain?",
    },
}
# What the caller asked for with a "yes" to an offer that Apertus answers from the sources, in the caller's place.
FOLLOW_UP_ASKS = {
    "selbstbehalt": "Wie funktioniert der Selbstbehalt, wenn die Franchise erreicht ist?",
    "deadline": "Bis wann kann ich meine Franchise ändern?",
}

CALC: dict[str, dict[str, str]] = {
    "result": {
        "de": "Von der Rechnung über {bill} Franken zahlen Sie {patient} Franken selbst, und die Versicherung übernimmt {insurer} Franken.",
        "fr": "Sur la facture de {bill} francs, vous payez {patient} francs vous-même, et l'assurance prend en charge {insurer} francs.",
        "it": "Della fattura di {bill} franchi lei paga {patient} franchi, e l'assicurazione si assume {insurer} franchi.",
        "en": "Of the bill of {bill} francs, you pay {patient} francs yourself, and the insurer covers {insurer} francs.",
    },
    "assume": {
        "de": "Ich nehme an, dass Sie dieses Jahr noch nichts an Franchise und Selbstbehalt bezahlt haben.",
        "fr": "Je suppose que vous n'avez encore rien payé cette année en franchise et en quote-part.",
        "it": "Presumo che quest'anno non abbia ancora pagato nulla di franchigia e aliquota percentuale.",
        "en": "I assume you haven't paid anything towards your deductible and co-payment yet this year.",
    },
    "profile_used": {
        "de": "Ich verwende die Angaben aus Ihrem myCSS-Profil.",
        "fr": "J'utilise les données de votre profil myCSS.",
        "it": "Uso i dati del suo profilo myCSS.",
        "en": "I'm using the details from your myCSS profile.",
    },
    "fr_step": {
        "de": "Zuerst zahlen Sie den offenen Teil der Franchise, das sind {franchise_part} Franken.",
        "fr": "Vous payez d'abord la partie ouverte de la franchise, soit {franchise_part} francs.",
        "it": "Prima paga la parte ancora aperta della franchigia, cioè {franchise_part} franchi.",
        "en": "First you pay the open part of the deductible, which is {franchise_part} francs.",
    },
    "fr_all": {
        "de": "Die Rechnung liegt ganz in Ihrer offenen Franchise von {franchise_open} Franken, darum zahlen Sie sie selbst.",
        "fr": "La facture entre entièrement dans votre franchise encore ouverte de {franchise_open} francs, vous la payez donc vous-même.",
        "it": "La fattura rientra interamente nella sua franchigia ancora aperta di {franchise_open} franchi, quindi la paga lei.",
        "en": "The whole bill falls within your open deductible of {franchise_open} francs, so you pay it yourself.",
    },
    "chained": {
        "de": "Die Rechnung von vorhin habe ich dabei mitgezählt.",
        "fr": "J'ai compté la facture précédente.",
        "it": "Ho tenuto conto della fattura di prima.",
        "en": "I counted the earlier bill in this.",
    },
    "summed": {
        "de": "Ich habe die Rechnungen zusammengezählt.",
        "fr": "J'ai additionné les factures.",
        "it": "Ho sommato le fatture.",
        "en": "I added the bills together.",
    },
    "total": {  # "und insgesamt?": the bills of this call, added up by code
        "de": "Für alle {n} Rechnungen zusammen, {bill} Franken, zahlen Sie {patient} Franken. Die Versicherung zahlt {insurer} Franken.",
        "fr": "Pour les {n} factures ensemble, {bill} francs, vous payez {patient} francs. L'assurance paie {insurer} francs.",
        "it": "Per tutte le {n} fatture insieme, {bill} franchi, lei paga {patient} franchi. L'assicurazione paga {insurer} franchi.",
        "en": "For all {n} bills together, {bill} francs, you pay {patient} francs. The insurer pays {insurer} francs.",
    },
    "profile_franchise": {  # the caller named another Franchise than the one in their contract
        "de": "In Ihrem myCSS-Profil steht eine Franchise von {franchise} Franken. Damit habe ich gerechnet.",
        "fr": "Votre profil myCSS indique une franchise de {franchise} francs. J'ai calculé avec celle-ci.",
        "it": "Nel suo profilo myCSS è indicata una franchigia di {franchise} franchi. Ho calcolato con questa.",
        "en": "Your myCSS profile shows a deductible of {franchise} francs. I calculated with that.",
    },
    "assume_franchise": {  # the Franchise was asked for and did not come
        "de": "Ich habe mit der ordentlichen Franchise von {franchise} Franken gerechnet. Haben Sie eine andere, sagen Sie es mir bitte.",
        "fr": "J'ai calculé avec la franchise ordinaire de {franchise} francs. Si vous en avez une autre, dites-le-moi.",
        "it": "Ho calcolato con la franchigia ordinaria di {franchise} franchi. Se ne ha un'altra, me lo dica.",
        "en": "I calculated with the ordinary deductible of {franchise} francs. If yours is different, please tell me.",
    },
    "other_year": {
        "de": "Ich habe für das Behandlungsjahr {year} gerechnet: Franchise und Selbstbehalt zählen in jedem Kalenderjahr neu.",
        "fr": "J'ai calculé pour l'année de traitement {year} : la franchise et la quote-part recommencent chaque année civile.",
        "it": "Ho calcolato per l'anno di trattamento {year}: franchigia e aliquota percentuale ricominciano ogni anno civile.",
        "en": "I calculated for the treatment year {year}: the deductible and the co-payment start again each calendar year.",
    },
    "hospital_exempt": {  # KVV Art. 104; the caller said they are in education
        "de": "Ich nehme an, dass Sie in Ausbildung und höchstens 25 Jahre alt sind. Dann entfällt der Spitalbeitrag.",
        "fr": "Je suppose que vous êtes en formation et avez au plus 25 ans. Dans ce cas, la contribution hospitalière ne s'applique pas.",
        "it": "Presumo che lei sia in formazione e abbia al massimo 25 anni. In tal caso il contributo ospedaliero non si applica.",
        "en": "I'm assuming you are in education and aged 25 or younger. In that case, you pay no daily hospital contribution.",
    },
    "discharge": {
        "de": "Den Austrittstag habe ich nicht mitgezählt: für ihn zahlen Sie keinen Spitalbeitrag.",
        "fr": "Je n'ai pas compté le jour de sortie : vous ne payez pas de contribution hospitalière pour ce jour.",
        "it": "Non ho contato il giorno di dimissione: per quel giorno non paga il contributo ospedaliero.",
        "en": "I did not count the day you leave: there is no hospital contribution for that day.",
    },
    "compare": {
        "de": "Auf dem Bildschirm sehen Sie dieselbe Rechnung von {bill} Franken bei jeder Franchise. Für jede Stufe steht da, was Sie selbst zahlen und was die Versicherung übernimmt. Eine Empfehlung ist das nicht.",
        "fr": "À l'écran, vous voyez la même facture de {bill} francs pour chaque franchise. Pour chaque niveau, vous voyez ce que vous payez vous-même et ce que l'assurance prend en charge. Ce n'est pas une recommandation.",
        "it": "Sullo schermo vede la stessa fattura di {bill} franchi per ogni franchigia. Per ogni livello vede quanto paga lei e quanto si assume l'assicurazione. Non è una raccomandazione.",
        "en": "On the screen you see the same bill of {bill} francs at every deductible. For each level it shows what you pay yourself and what the insurer covers. This is not a recommendation.",
    },
    "fr_none": {
        "de": "Ihre Franchise ist schon aufgebraucht.",
        "fr": "Votre franchise est déjà épuisée.",
        "it": "La sua franchigia è già esaurita.",
        "en": "Your deductible is already used up.",
    },
    "co_step": {
        "de": "Vom Rest von {rest} Franken zahlen Sie 10 Prozent Selbstbehalt, das sind {copay_raw} Franken.",
        "fr": "Sur le reste de {rest} francs, vous payez 10 pour cent de quote-part, soit {copay_raw} francs.",
        "it": "Sul resto di {rest} franchi paga il 10 per cento di aliquota percentuale, cioè {copay_raw} franchi.",
        "en": "On the remaining {rest} francs you pay a 10 percent co-payment, which is {copay_raw} francs.",
    },
    "cap_step": {
        "de": "Der Selbstbehalt ist aber auf {cap} Franken pro Jahr begrenzt. Sie zahlen deshalb nur noch {copay} Franken Selbstbehalt.",
        "fr": "Mais la quote-part est limitée à {cap} francs par an. Vous ne payez donc plus que {copay} francs de quote-part.",
        "it": "L'aliquota percentuale è però limitata a {cap} franchi all'anno. Paga quindi solo {copay} franchi di aliquota percentuale.",
        "en": "But the co-payment is capped at {cap} francs per year. So you only pay {copay} francs of co-payment.",
    },
    "hospital": {
        "de": "Dazu kommt der Spitalbeitrag von 15 Franken pro Tag, das sind {hospital} Franken.",
        "fr": "S'y ajoute la contribution hospitalière de 15 francs par jour, soit {hospital} francs.",
        "it": "Si aggiunge il contributo ospedaliero di 15 franchi al giorno, cioè {hospital} franchi.",
        "en": "On top comes the hospital contribution of 15 francs per day, which is {hospital} francs.",
    },
}

PROFILE: dict[str, dict[str, str]] = {
    "status": {
        "de": "Laut Ihrem myCSS-Profil haben Sie im Jahr {year} eine Franchise von {franchise} Franken. Davon haben Sie {franchise_used} Franken bezahlt, offen sind noch {franchise_open} Franken.",
        "fr": "Selon votre profil myCSS, vous avez en {year} une franchise de {franchise} francs. Vous en avez payé {franchise_used} francs, il reste {franchise_open} francs.",
        "it": "Secondo il suo profilo myCSS, nel {year} ha una franchigia di {franchise} franchi. Ne ha pagati {franchise_used} franchi, ne restano {franchise_open} franchi.",
        "en": "According to your myCSS profile, your deductible in {year} is {franchise} francs. You have paid {franchise_used} francs of it, and {franchise_open} francs are still open.",
    },
    "copay": {
        "de": "An Selbstbehalt haben Sie {copay_used} Franken bezahlt, bis zur Obergrenze von {cap} Franken fehlen noch {copay_open} Franken.",
        "fr": "Vous avez payé {copay_used} francs de quote-part, il manque encore {copay_open} francs jusqu'au plafond de {cap} francs.",
        "it": "Di aliquota percentuale ha pagato {copay_used} franchi, fino al limite di {cap} franchi mancano ancora {copay_open} franchi.",
        "en": "You have paid {copay_used} francs of co-payment, and {copay_open} francs remain until the cap of {cap} francs.",
    },
}

PROFILE["counted"] = {
    "de": "Die in diesem Gespräch berechnete Rechnung ist dabei schon mitgezählt.",
    "fr": "La facture calculée dans cet appel est déjà comptée.",
    "it": "La fattura calcolata in questa chiamata è già compresa.",
    "en": "The bill calculated in this call is already counted.",
}

CLARIFY: dict[str, dict[str, str]] = {
    "rule": {
        "de": "Sie zahlen zuerst den offenen Teil Ihrer Franchise und danach 10 Prozent Selbstbehalt auf den Rest.",
        "fr": "Vous payez d'abord la partie ouverte de votre franchise, puis 10 pour cent de quote-part sur le reste.",
        "it": "Prima paga la parte ancora aperta della franchigia, poi il 10 per cento di aliquota percentuale sul resto.",
        "en": "You first pay the open part of your deductible and then a 10 percent co-payment on the rest.",
    },
    "ask_bill": {
        "de": "Wie hoch ist die Rechnung?",
        "fr": "Quel est le montant de la facture ?",
        "it": "A quanto ammonta la fattura?",
        "en": "How much is the bill?",
    },
    "ask_franchise": {
        "de": "Wie hoch ist Ihre Franchise?",
        "fr": "Quelle est votre franchise ?",
        "it": "A quanto ammonta la sua franchigia?",
        "en": "What is your deductible?",
    },
    "ask_bill_again": {  # the amount was asked for and did not come, or was not understood
        "de": "Den Betrag habe ich nicht verstanden. Wie viele Franken stehen auf der Rechnung?",
        "fr": "Je n'ai pas compris le montant. Combien de francs la facture indique-t-elle ?",
        "it": "Non ho capito l'importo. Quanti franchi indica la fattura?",
        "en": "I didn't catch the amount. How many francs does the bill say?",
    },
    "ask_one_bill": {  # bills of two people, or of two years, in one breath
        "de": "Diese Rechnungen rechne ich einzeln, weil für jede Person und jedes Jahr eine eigene Franchise gilt. "
              "Mit welcher Rechnung soll ich anfangen?",
        "fr": "Je calcule ces factures une par une, car chaque personne et chaque année a sa propre franchise. "
              "Par quelle facture dois-je commencer ?",
        "it": "Calcolo queste fatture una alla volta, perché per ogni persona e ogni anno vale una franchigia propria. "
              "Da quale fattura devo cominciare?",
        "en": "I calculate these bills one at a time, because each person and each year has its own deductible. "
              "Which bill shall I start with?",
    },
    "ask_franchise_levels": {  # the Franchise was asked for and did not come, or is not one that exists
        "de": "Die Franchise habe ich nicht verstanden. Möglich sind {levels} Franken. Welche haben Sie?",
        "fr": "Je n'ai pas compris la franchise. Sont possibles : {levels} francs. Laquelle avez-vous ?",
        "it": "Non ho capito la franchigia. Sono possibili {levels} franchi. Quale ha lei?",
        "en": "I didn't catch the deductible. Possible are {levels} francs. Which one do you have?",
    },
    "ask_bill_franchise": {
        "de": "Wie hoch ist die Rechnung, und wie hoch ist Ihre Franchise?",
        "fr": "Quel est le montant de la facture, et quelle est votre franchise ?",
        "it": "A quanto ammonta la fattura, e a quanto la sua franchigia?",
        "en": "How much is the bill, and what is your deductible?",
    },
}

HANDOVER_SUMMARY = {
    "medical": "Caller asked a question that needs a medical professional. No details recorded.",
    "emergency": "Possible emergency. Caller was told to call 144.",
    "account": "Caller asked about personal statements or offered an identification number. Nothing was recorded.",
    "no_source": "No reliable source for the caller's question.",
    "user_request": "Caller asked to speak to a person.",
}

# What the screen shows with a handover, by reason.
HANDOVER_TITLE = {
    "medical": {"de": "Ärztin oder Arzt fragen", "fr": "Demander à un médecin", "it": "Chiedere a un medico", "en": "Ask a doctor"},
    "emergency": {"de": "Notfall: 144 anrufen", "fr": "Urgence : appeler le 144", "it": "Emergenza: chiamare il 144", "en": "Emergency: call 144"},
    "account": {"de": "Ihre Abrechnungen: myCSS oder CSS", "fr": "Vos décomptes : myCSS ou CSS", "it": "I suoi conteggi: myCSS o CSS", "en": "Your statements: myCSS or CSS"},
    "no_source": {"de": "Die CSS fragen", "fr": "Demander à la CSS", "it": "Chiedere alla CSS", "en": "Ask CSS"},
    "user_request": {"de": "Mit einer Person sprechen", "fr": "Parler à une personne", "it": "Parlare con una persona", "en": "Talk to a person"},
}
OR = {"de": "oder", "fr": "ou", "it": "o", "en": "or"}
# Spoken once per call and publisher: a caller who only listens cannot see the sources card.
SOURCE_LINE = {"de": "Die Quelle dazu ist {name}.", "fr": "La source est {name}.", "it": "La fonte è {name}.",
               "en": "The source for this is {name}."}
SOURCE_NAME = {
    "fedlex.admin.ch": {"de": "das Krankenversicherungsrecht des Bundes", "fr": "le droit fédéral de l'assurance-maladie",
                        "it": "il diritto federale dell'assicurazione malattie", "en": "Swiss federal health insurance law"},
    "bag.admin.ch": {"de": "das Bundesamt für Gesundheit", "fr": "l'Office fédéral de la santé publique",
                     "it": "l'Ufficio federale della sanità pubblica", "en": "the Federal Office of Public Health"},
    "css.ch": {"de": "die Website der CSS", "fr": "le site de la CSS", "it": "il sito della CSS", "en": "the CSS website"},
    "ch.ch": {"de": "das Behördenportal ch.ch", "fr": "le portail des autorités ch.ch", "it": "il portale delle autorità ch.ch",
              "en": "the authorities' portal ch.ch"},
    "priminfo.admin.ch": dict.fromkeys(("de", "fr", "it", "en"), "priminfo.admin.ch"),
}
CRISIS_LINE = {"de": "Die Dargebotene Hand", "fr": "La Main Tendue", "it": "Telefono Amico", "en": "Helpline (Die Dargebotene Hand)"}
EMERGENCY_CARD = {"de": ("Notfall", "Notruf"), "fr": ("Urgence", "Numéro d'urgence"), "it": ("Emergenza", "Numero d'emergenza"),
                  "en": ("Emergency", "Emergency number")}


def lang_of(lang: str) -> str:
    return lang if lang in LANGS else "de"


def fixed(key: str, lang: str) -> str:
    return FIXED[key][lang_of(lang)]


def calc(key: str, lang: str, **values: str) -> str:
    return CALC[key][lang_of(lang)].format(**values)


def clarify(key: str, lang: str, **values: str) -> str:
    return CLARIFY[key][lang_of(lang)].format(**values)


def follow_up(key: str, lang: str) -> str:
    return FOLLOW_UP[key][lang_of(lang)]


def levels(values: tuple[int, ...], lang: str) -> str:
    """"300, 500, 1000, 1500, 2000 oder 2500"."""
    return ", ".join(map(str, values[:-1])) + f" {OR[lang_of(lang)]} {values[-1]}"
