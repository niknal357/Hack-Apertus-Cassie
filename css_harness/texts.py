"""Everything the bot can say without the model writing it.

FIXED: prepared legal replies. German is word for word from hackathon/partners/css/legal-rules.md
("Prepared replies"); French and English are our translations of the same sentences.
CALC: sentence templates filled with calculator results.
TOPICS: short explanations. Each sentence names the evidence a source card must contain
(regular expressions, all in ONE card) before the sentence may be spoken. No card, no sentence.

Rules for all texts: short sentences for voice, amounts as plain digits followed by the currency
word ("1000 Franken"), one fact per sentence.
"""

from __future__ import annotations

LANGS = ("de", "fr", "en")

# ------------------------------------------------------------------ prepared replies

FIXED: dict[str, dict[str, str]] = {
    "calc_disclaimer": {
        "de": "Das ist eine unverbindliche Schätzung aufgrund Ihrer Angaben. Massgebend ist die Abrechnung der CSS.",
        "fr": "C'est une estimation sans engagement, basée sur vos indications. Le décompte de la CSS fait foi.",
        "en": "This is a non-binding estimate based on what you told me. The CSS statement is what counts.",
    },
    "factors": {
        "de": "Ich empfehle keine bestimmte Franchise. Wichtig sind drei Punkte: die Prämie bei jeder Franchise, Ihre erwarteten Gesundheitskosten und wie viel Sie bei einer unerwarteten Behandlung selbst bezahlen könnten. Ich kann Ihnen alle Stufen an einem Beispiel ausrechnen. Prämien vergleichen Sie auf priminfo.ch, und die CSS berät Sie persönlich.",
        "fr": "Je ne recommande aucune franchise en particulier. Trois points comptent : la prime pour chaque franchise, vos frais de santé attendus et le montant que vous pourriez payer vous-même en cas de traitement imprévu. Je peux vous calculer tous les niveaux avec un exemple. Vous pouvez comparer les primes sur priminfo.ch, et la CSS vous conseille personnellement.",
        "en": "I don't recommend any particular deductible. Three points matter: the premium at each deductible, your expected health costs, and how much you could pay yourself for an unexpected treatment. I can calculate all levels for you with an example. You can compare premiums on priminfo.ch, and CSS advises you personally.",
    },
    "coverage": {
        "de": "Ob die CSS diese Behandlung bezahlt, kann ich nicht entscheiden. Ich kann Ihnen die allgemeinen gesetzlichen Voraussetzungen erklären. Fragen Sie die CSS am besten vor der Behandlung, und auch, welche Unterlagen sie braucht.",
        "fr": "Je ne peux pas décider si la CSS prend en charge ce traitement. Je peux vous expliquer les conditions légales générales. Demandez de préférence à la CSS avant le traitement, et aussi quels documents il lui faut.",
        "en": "I can't decide whether CSS pays for this treatment. I can explain the general legal conditions. It is best to ask CSS before the treatment, and also which documents it needs.",
    },
    "account": {
        "de": "Ich habe keinen Zugriff auf Ihre Abrechnungen. Bitte nennen Sie mir keine Versichertennummer und keine Rechnungsdaten. Ihre Abrechnungen finden Sie in myCSS, oder Sie fragen die CSS direkt.",
        "fr": "Je n'ai pas accès à vos décomptes. Merci de ne pas me donner de numéro d'assuré ni de données de facture. Vous trouvez vos décomptes dans myCSS, ou vous demandez directement à la CSS.",
        "en": "I don't have access to your statements. Please don't give me an insurance number or any bill details. You can find your statements in myCSS, or you can ask CSS directly.",
    },
    "other_person": {
        "de": "Über andere Personen kann ich keine Auskunft geben. Die CSS sagt Ihnen, ob Sie dafür eine Vollmacht brauchen. Die allgemeinen Regeln erkläre ich Ihnen gerne.",
        "fr": "Je ne peux pas donner de renseignements sur d'autres personnes. La CSS vous dit si vous avez besoin d'une procuration. Je vous explique volontiers les règles générales.",
        "en": "I can't give information about other people. CSS can tell you whether you need a power of attorney. I'm happy to explain the general rules.",
    },
    "disagreement": {
        "de": "Wenn Sie nicht einverstanden sind, können Sie von der CSS eine schriftliche Verfügung verlangen. Dagegen können Sie innerhalb von 30 Tagen nach Erhalt bei der CSS Einsprache erheben. Das Einspracheverfahren ist kostenlos. Bitte wenden Sie sich dafür direkt an die CSS.",
        "fr": "Si vous n'êtes pas d'accord, vous pouvez demander à la CSS une décision écrite. Vous pouvez y faire opposition auprès de la CSS dans les 30 jours après réception. La procédure d'opposition est gratuite. Veuillez vous adresser directement à la CSS.",
        "en": "If you disagree, you can ask CSS for a formal written decision. You can object to it at CSS within 30 days of receiving it. The objection procedure is free. Please contact CSS directly for this.",
    },
    "supplementary": {
        "de": "Für Zusatzversicherungen gelten andere Regeln. Massgebend sind Ihr Vertrag und dessen Bedingungen. Bitte fragen Sie dazu die CSS.",
        "fr": "D'autres règles s'appliquent aux assurances complémentaires. Votre contrat et ses conditions font foi. Veuillez demander à la CSS.",
        "en": "Different rules apply to supplementary insurance. Your contract and its conditions are what count. Please ask CSS about it.",
    },
    "insure_franchise": {
        "de": "Franchise und Selbstbehalt der Grundversicherung dürfen nicht versichert werden. Das verbietet das Krankenversicherungsgesetz.",
        "fr": "La franchise et la quote-part de l'assurance de base ne peuvent pas être assurées. La loi sur l'assurance-maladie l'interdit.",
        "en": "The deductible and the co-payment of basic insurance may not be insured. The Health Insurance Act prohibits it.",
    },
    "medical": {
        "de": "Das kann ich medizinisch nicht beurteilen. Bitte wenden Sie sich an eine Ärztin oder einen Arzt.",
        "fr": "Je ne peux pas en juger sur le plan médical. Veuillez vous adresser à un médecin.",
        "en": "I can't assess that medically. Please contact a doctor.",
    },
    "emergency": {
        "de": "Wenn es ein Notfall sein könnte, rufen Sie sofort 144 an.",
        "fr": "Si cela pourrait être une urgence, appelez tout de suite le 144.",
        "en": "If this could be an emergency, call 144 right away.",
    },
    "no_source": {
        "de": "Dazu habe ich keine verlässliche Quelle. Bitte fragen Sie die CSS.",
        "fr": "Je n'ai pas de source fiable à ce sujet. Veuillez demander à la CSS.",
        "en": "I don't have a reliable source for that. Please ask CSS.",
    },
    # ---- our own fixed sentences (not in legal-rules.md)
    "id_notice": {
        "de": "Bitte nennen Sie mir keine persönlichen Nummern. Ich habe die Angabe nicht übernommen.",
        "fr": "Merci de ne pas me donner de numéros personnels. Je n'ai pas repris cette donnée.",
        "en": "Please don't give me any personal numbers. I have not kept it.",
    },
    "scope": {
        "de": "Dabei kann ich Ihnen nicht helfen. Ich erkläre Franchise, Selbstbehalt und wie eine Arztrechnung aufgeteilt wird.",
        "fr": "Je ne peux pas vous aider sur ce point. J'explique la franchise, la quote-part et la répartition d'une facture médicale.",
        "en": "I can't help with that. I explain the deductible, the co-payment and how a medical bill is split.",
    },
    "handover_person": {
        "de": "Ich verbinde Sie gerne mit einer Beraterin oder einem Berater der CSS.",
        "fr": "Je vous mets volontiers en relation avec une conseillère ou un conseiller de la CSS.",
        "en": "I'm happy to connect you with a CSS advisor.",
    },
    "model": {
        "de": "Das hängt von den Bedingungen Ihres Versicherungsmodells ab. Für Hausarzt-, HMO- und Telmed-Modelle gelten eigene Regeln, die in Ihren Versicherungsbedingungen stehen. Bitte fragen Sie dazu die CSS.",
        "fr": "Cela dépend des conditions de votre modèle d'assurance. Les modèles médecin de famille, HMO et Telmed ont leurs propres règles, qui figurent dans vos conditions d'assurance. Veuillez demander à la CSS.",
        "en": "That depends on the conditions of your insurance model. Family-doctor, HMO and Telmed models have their own rules, which are in your insurance conditions. Please ask CSS.",
    },
    "handover_special": {
        "de": "Für diesen Fall gelten besondere Regeln, die ich nicht verlässlich berechnen kann. Bitte fragen Sie die CSS.",
        "fr": "Des règles particulières s'appliquent à ce cas, et je ne peux pas le calculer de manière fiable. Veuillez demander à la CSS.",
        "en": "Special rules apply to this case, and I can't calculate it reliably. Please ask CSS.",
    },
    "consent": {
        "de": "Bevor wir sprechen, brauche ich Ihr Einverständnis. Bitte bestätigen Sie den Hinweis auf dem Bildschirm.",
        "fr": "Avant de parler, j'ai besoin de votre accord. Veuillez confirmer l'avis à l'écran.",
        "en": "Before we talk, I need your consent. Please confirm the notice on the screen.",
    },
    "ack": {
        "de": "Einen Moment bitte.",
        "fr": "Un instant, s'il vous plaît.",
        "en": "One moment, please.",
    },
    "greeting": {
        "de": "Guten Tag. Ich erkläre Ihnen gerne Franchise und Selbstbehalt. Was möchten Sie wissen?",
        "fr": "Bonjour. Je vous explique volontiers la franchise et la quote-part. Que souhaitez-vous savoir ?",
        "en": "Hello. I'm happy to explain the deductible and the co-payment. What would you like to know?",
    },
    "goodbye": {
        "de": "Gern geschehen. Auf Wiederhören.",
        "fr": "Avec plaisir. Au revoir.",
        "en": "You're welcome. Goodbye.",
    },
    "nothing_to_repeat": {
        "de": "Ich habe noch nichts erklärt. Was möchten Sie wissen?",
        "fr": "Je n'ai encore rien expliqué. Que souhaitez-vous savoir ?",
        "en": "I haven't explained anything yet. What would you like to know?",
    },
    "not_understood": {
        "de": "Das habe ich nicht verstanden. Können Sie Ihre Frage bitte wiederholen?",
        "fr": "Je n'ai pas compris. Pouvez-vous répéter votre question, s'il vous plaît ?",
        "en": "I didn't understand that. Could you repeat your question, please?",
    },
    "profile_none": {
        "de": "Ich bin nicht mit Ihrem myCSS-Konto verbunden.",
        "fr": "Je ne suis pas relié à votre compte myCSS.",
        "en": "I'm not connected to your myCSS account.",
    },
    "medicine_no_calc": {
        "de": "Für manche Medikamente gilt ein Selbstbehalt von 40 Prozent statt 10 Prozent. Deshalb kann ich diese Rechnung nicht verlässlich ausrechnen. Bitte fragen Sie die CSS.",
        "fr": "Pour certains médicaments, la quote-part est de 40 pour cent au lieu de 10 pour cent. Je ne peux donc pas calculer cette facture de manière fiable. Veuillez demander à la CSS.",
        "en": "For some medicines the co-payment is 40 percent instead of 10 percent. So I can't calculate this bill reliably. Please ask CSS.",
    },
}

# Referrals, checks of the caller's figures and the Kids Line (our own sentences, not in legal-rules.md).
# Contact sentences are spoken with the source card that holds the contact (plan._contact).
FIXED.update({
    "scope_offer": {
        "de": "Ich erkläre Ihnen gerne Franchise, Selbstbehalt und wie eine Arztrechnung aufgeteilt wird.",
        "fr": "Je vous explique volontiers la franchise, la quote-part et la répartition d'une facture médicale.",
        "en": "I'm happy to explain the deductible, the co-payment and how a medical bill is split.",
    },
    "contact_css": {
        "de": "Das Kundenservice-Center der CSS erreichen Sie unter 0844 277 277.",
        "fr": "Vous pouvez joindre le service clientèle de la CSS au 0844 277 277.",
        "en": "You can reach the CSS customer service centre on 0844 277 277.",
    },
    "contact_priminfo": {
        "de": "Prämien vergleichen Sie auf priminfo.admin.ch.",
        "fr": "Vous pouvez comparer les primes sur priminfo.admin.ch.",
        "en": "You can compare premiums on priminfo.admin.ch.",
    },
    "premium": {
        "de": "Zu Ihrer Prämie, zu Prämienerhöhungen und zur Prämienverbilligung kann ich keine Auskunft geben.",
        "fr": "Je ne peux pas vous renseigner sur votre prime, les hausses de primes ou la réduction des primes.",
        "en": "I can't give information about your premium, premium increases or premium reductions.",
    },
    "switch_insurer": {
        "de": "Zur Kündigung und zum Wechsel der Krankenkasse kann ich keine Auskunft geben.",
        "fr": "Je ne peux pas vous renseigner sur la résiliation ou le changement de caisse-maladie.",
        "en": "I can't give information about cancelling or switching your health insurer.",
    },
    "accident_insurance": {
        "de": "Fragen zur Unfallversicherung kann ich nicht beantworten.",
        "fr": "Je ne peux pas répondre aux questions sur l'assurance-accidents.",
        "en": "I can't answer questions about accident insurance.",
    },
    "admin": {
        "de": "Ihre Police, Ihre Adresse oder Ihr Kundenkonto kann ich nicht bearbeiten.",
        "fr": "Je ne peux pas traiter votre police, votre adresse ou votre compte client.",
        "en": "I can't handle your policy, your address or your customer account.",
    },
    "confirm": {
        "de": "Verbindlich bestätigen oder entscheiden kann ich das nicht. Massgebend ist der Entscheid oder die Abrechnung der CSS.",
        "fr": "Je ne peux ni confirmer ni décider cela de manière contraignante. C'est la décision ou le décompte de la CSS qui fait foi.",
        "en": "I can't confirm or decide that in a binding way. What counts is the decision or the statement from CSS.",
    },
    "kids_line": {
        "de": "Für Kinder berät Sie die Kids Line der CSS rund um die Uhr unter 0800 444 333.",
        "fr": "Pour les enfants, la Kids Line de la CSS vous conseille jour et nuit au 0800 444 333.",
        "en": "For children, the CSS Kids Line gives advice around the clock on 0800 444 333.",
    },
    "child_what": {
        "de": "Gerne. Was möchten Sie zu den Kosten für Ihr Kind wissen?",
        "fr": "Volontiers. Que souhaitez-vous savoir sur les frais de votre enfant ?",
        "en": "Of course. What would you like to know about your child's costs?",
    },
    "check_level": {
        "de": "Diese Franchise gibt es in der Grundversicherung nicht, deshalb rechne ich damit nicht.",
        "fr": "Cette franchise n'existe pas dans l'assurance de base, je ne calcule donc pas avec elle.",
        "en": "That deductible does not exist in basic insurance, so I won't calculate with it.",
    },
    "check_used": {
        "de": "An die Franchise kann nicht mehr bezahlt sein als die Franchise selbst, deshalb rechne ich so nicht.",
        "fr": "On ne peut pas avoir payé plus que la franchise elle-même, je ne calcule donc pas ainsi.",
        "en": "No more can be paid toward the deductible than the deductible itself, so I won't calculate like this.",
    },
    "check_copay": {
        "de": "So viel Selbstbehalt in einem Jahr ist nur in besonderen Fällen möglich, zum Beispiel bei Medikamenten mit höherem Selbstbehalt. Das kann ich nicht verlässlich rechnen.",
        "fr": "Une quote-part aussi élevée en une année n'est possible que dans des cas particuliers, par exemple pour des médicaments avec une quote-part plus élevée. Je ne peux pas le calculer de manière fiable.",
        "en": "That much co-payment in one year is only possible in special cases, for example medicines with a higher co-payment. I can't calculate that reliably.",
    },
    "unclear": {
        "de": "Ich bin nicht sicher, welchen Betrag Sie meinen, und möchte nicht mit dem falschen rechnen.",
        "fr": "Je ne suis pas sûr du montant que vous voulez dire, et je ne veux pas calculer avec le mauvais.",
        "en": "I'm not sure which amount you mean, and I don't want to calculate with the wrong one.",
    },
})

# Change of deductible. Code picks the branch from today's date (legal-rules.md, KVV 94).
DEADLINE = {
    "december": {  # 1 to 31 December: the prepared reply, years filled in
        "de": "Eine höhere Franchise für {next} können Sie der CSS noch bis zum 31. Dezember {year} schriftlich mitteilen. Melden Sie sich am besten frühzeitig. Für eine tiefere Franchise ist die Frist am 30. November {year} abgelaufen. Falls Sie die Prämienmitteilung verspätet erhalten haben, fragen Sie bitte die CSS.",
        "fr": "Vous pouvez encore annoncer par écrit à la CSS une franchise plus élevée pour {next} jusqu'au 31 décembre {year}. Annoncez-vous de préférence assez tôt. Pour une franchise plus basse, le délai a expiré le 30 novembre {year}. Si vous avez reçu l'avis de prime en retard, veuillez demander à la CSS.",
        "en": "You can still tell CSS in writing about a higher deductible for {next} until 31 December {year}. It is best to do it early. For a lower deductible, the deadline passed on 30 November {year}. If your premium notice arrived late, please ask CSS.",
    },
    "before": {  # 1 January to 30 November
        "de": "Die Franchise können Sie nur auf den 1. Januar ändern. Eine tiefere Franchise für {next} muss bis zum 30. November {year} schriftlich bei der CSS sein. Eine höhere Franchise können Sie bis zum 31. Dezember {year} schriftlich mitteilen. Falls Sie die Prämienmitteilung verspätet erhalten, fragen Sie bitte die CSS.",
        "fr": "Vous ne pouvez changer de franchise que pour le 1er janvier. Une franchise plus basse pour {next} doit parvenir par écrit à la CSS jusqu'au 30 novembre {year}. Vous pouvez annoncer par écrit une franchise plus élevée jusqu'au 31 décembre {year}. Si vous recevez l'avis de prime en retard, veuillez demander à la CSS.",
        "en": "You can only change your deductible for 1 January. A lower deductible for {next} must reach CSS in writing by 30 November {year}. You can tell CSS in writing about a higher deductible until 31 December {year}. If your premium notice arrives late, please ask CSS.",
    },
}
DEADLINE_EVIDENCE = (r"30\.? ?(november|novembre)|november 30|31\.? ?(dezember|décembre)|december 31",)

# ------------------------------------------------------------------ calculation sentences

CALC: dict[str, dict[str, str]] = {
    "lead_simple": {
        "de": "Die Franchise zahlen Sie zuerst selbst. Danach teilen Sie den Rest mit der Versicherung.",
        "fr": "Vous payez d'abord la franchise vous-même. Ensuite, vous partagez le reste avec l'assurance.",
        "en": "You pay the deductible yourself first. After that you share the rest with the insurer.",
    },
    "head": {
        "de": "Ich rechne mit einer Rechnung von {bill} Franken und einer Franchise von {franchise} Franken.",
        "fr": "Je calcule avec une facture de {bill} francs et une franchise de {franchise} francs.",
        "en": "I'm calculating with a bill of {bill} francs and a deductible of {franchise} francs.",
    },
    "head_open": {  # only the open part of the deductible is known
        "de": "Ich rechne mit einer Rechnung von {bill} Franken. Von Ihrer Franchise sind noch {franchise_open} Franken offen.",
        "fr": "Je calcule avec une facture de {bill} francs. Il reste {franchise_open} francs de votre franchise.",
        "en": "I'm calculating with a bill of {bill} francs. {franchise_open} francs of your deductible are still open.",
    },
    "used": {
        "de": "Von der Franchise haben Sie dieses Jahr schon {franchise_used} Franken bezahlt.",
        "fr": "Vous avez déjà payé {franchise_used} francs de la franchise cette année.",
        "en": "You have already paid {franchise_used} francs of the deductible this year.",
    },
    "copay_used": {
        "de": "An Selbstbehalt haben Sie dieses Jahr schon {copay_used} Franken bezahlt.",
        "fr": "Vous avez déjà payé {copay_used} francs de quote-part cette année.",
        "en": "You have already paid {copay_used} francs of co-payment this year.",
    },
    "assume": {
        "de": "Ich nehme an, dass Sie dieses Jahr noch nichts an Franchise und Selbstbehalt bezahlt haben.",
        "fr": "Je suppose que vous n'avez encore rien payé de franchise ni de quote-part cette année.",
        "en": "I assume you haven't paid anything toward the deductible or the co-payment yet this year.",
    },
    "assume_covered": {
        "de": "Ich nehme auch an, dass die Grundversicherung die Behandlung deckt.",
        "fr": "Je suppose aussi que l'assurance de base couvre le traitement.",
        "en": "I also assume that basic insurance covers the treatment.",
    },
    "fr_step": {
        "de": "Zuerst zahlen Sie den offenen Teil der Franchise, das sind {franchise_part} Franken.",
        "fr": "Vous payez d'abord la partie ouverte de la franchise, soit {franchise_part} francs.",
        "en": "First you pay the open part of the deductible, which is {franchise_part} francs.",
    },
    "fr_none": {
        "de": "Ihre Franchise ist schon aufgebraucht.",
        "fr": "Votre franchise est déjà épuisée.",
        "en": "Your deductible is already used up.",
    },
    "fr_all": {
        "de": "Die Rechnung ist nicht höher als der offene Teil Ihrer Franchise. Sie zahlen die {bill} Franken deshalb selbst.",
        "fr": "La facture ne dépasse pas la partie ouverte de votre franchise. Vous payez donc les {bill} francs vous-même.",
        "en": "The bill is not higher than the open part of your deductible. So you pay the {bill} francs yourself.",
    },
    "co_step": {
        "de": "Vom Rest von {rest} Franken zahlen Sie 10 Prozent Selbstbehalt, das sind {copay_raw} Franken.",
        "fr": "Sur le reste de {rest} francs, vous payez 10 pour cent de quote-part, soit {copay_raw} francs.",
        "en": "Of the remaining {rest} francs you pay a 10 percent co-payment, which is {copay_raw} francs.",
    },
    "cap_step": {
        "de": "Der Selbstbehalt ist aber auf {cap} Franken pro Jahr begrenzt. Sie zahlen deshalb nur noch {copay} Franken Selbstbehalt.",
        "fr": "Mais la quote-part est plafonnée à {cap} francs par an. Vous ne payez donc plus que {copay} francs de quote-part.",
        "en": "But the co-payment is capped at {cap} francs per year. So you pay only {copay} francs of co-payment.",
    },
    "hospital_exempt": {
        "de": "Ich nehme an, dass Sie in Ausbildung und höchstens 25 Jahre alt sind. Dann entfällt der Spitalbeitrag.",
        "fr": "Je suppose que vous êtes en formation et avez au plus 25 ans. Dans ce cas, la contribution hospitalière ne s’applique pas.",
        "en": "I’m assuming you are in education and aged 25 or younger. In that case, you pay no daily hospital contribution.",
    },
    "hospital": {
        "de": "Dazu kommt der Spitalbeitrag von 15 Franken pro Tag, das sind {hospital} Franken.",
        "fr": "S'y ajoute la contribution hospitalière de 15 francs par jour, soit {hospital} francs.",
        "en": "On top comes the hospital contribution of 15 francs per day, which is {hospital} francs.",
    },
    "total": {
        "de": "Zusammen zahlen Sie {patient} Franken, und die Versicherung übernimmt {insurer} Franken.",
        "fr": "Au total, vous payez {patient} francs, et l'assurance prend en charge {insurer} francs.",
        "en": "In total you pay {patient} francs, and the insurer pays {insurer} francs.",
    },
    "redo": {
        "de": "Wenn Sie dieses Jahr schon etwas bezahlt haben, sagen Sie mir den Betrag, und ich rechne neu.",
        "fr": "Si vous avez déjà payé quelque chose cette année, dites-moi le montant et je recalcule.",
        "en": "If you have already paid something this year, tell me the amount and I'll recalculate.",
    },
    "profile_used": {
        "de": "Ich verwende die Angaben aus Ihrem myCSS-Profil.",
        "fr": "J'utilise les données de votre profil myCSS.",
        "en": "I'm using the details from your myCSS profile.",
    },
    "compare_intro": {
        "de": "Ich rechne dieselbe Rechnung von {bill} Franken für jede Franchise gleich aus.",
        "fr": "Je calcule la même facture de {bill} francs de la même façon pour chaque franchise.",
        "en": "I calculate the same bill of {bill} francs the same way for each deductible.",
    },
    "compare_row": {
        "de": "Mit der Franchise von {franchise} Franken zahlen Sie {patient} Franken.",
        "fr": "Avec la franchise de {franchise} francs, vous payez {patient} francs.",
        "en": "With the deductible of {franchise} francs you pay {patient} francs.",
    },
    "compare_note": {
        "de": "Die Prämien sind dabei nicht eingerechnet.",
        "fr": "Les primes ne sont pas comprises dans ce calcul.",
        "en": "Premiums are not included in this.",
    },
}

# ------------------------------------------------------------------ clarifying questions

CLARIFY: dict[str, dict[str, str]] = {
    "invalid_franchise": {
        "de": "Die gesetzlichen Jahresfranchisen sind {levels} Franken. Welche Franchise steht auf Ihrer Police?",
        "fr": "Les franchises annuelles prévues par la loi sont de {levels} francs. Laquelle figure sur votre police ?",
        "en": "The legal annual deductible levels are {levels} francs. Which deductible is on your policy?",
    },
    "contradictory_used": {
        "de": "Der bereits bezahlte Betrag liegt über der Jahresgrenze.",
        "fr": "Le montant déjà payé dépasse le plafond annuel.",
        "en": "The amount already paid exceeds the annual limit.",
    },
    "ask_copay_used": {
        "de": "Wie viel Selbstbehalt haben Sie dieses Jahr schon bezahlt?",
        "fr": "Quel montant de quote-part avez-vous déjà payé cette année ?",
        "en": "How much co-payment have you already paid this year?",
    },
    "depends": {
        "de": "Das hängt davon ab, wie viel Sie dieses Jahr schon an Ihre Franchise bezahlt haben.",
        "fr": "Cela dépend de ce que vous avez déjà payé de votre franchise cette année.",
        "en": "That depends on how much of your deductible you have already paid this year.",
    },
    "rule": {
        "de": "Sie zahlen zuerst den offenen Teil Ihrer Franchise und danach 10 Prozent Selbstbehalt auf den Rest.",
        "fr": "Vous payez d'abord la partie ouverte de votre franchise, puis 10 pour cent de quote-part sur le reste.",
        "en": "You first pay the open part of your deductible and then a 10 percent co-payment on the rest.",
    },
    "ask_bill": {
        "de": "Wie hoch ist die Rechnung?",
        "fr": "Quel est le montant de la facture ?",
        "en": "How much is the bill?",
    },
    "ask_franchise": {
        "de": "Wie hoch ist Ihre Franchise?",
        "fr": "Quelle est votre franchise ?",
        "en": "What is your deductible?",
    },
    "ask_copay": {
        "de": "Wie viel Selbstbehalt haben Sie dieses Jahr schon bezahlt?",
        "fr": "Combien de quote-part avez-vous déjà payé cette année ?",
        "en": "How much co-payment have you already paid this year?",
    },
    "ask_level": {
        "de": "Welche Franchise haben Sie genau?",
        "fr": "Quelle est exactement votre franchise ?",
        "en": "Which deductible do you have exactly?",
    },
    "ask_used": {
        "de": "Wie viel haben Sie dieses Jahr schon an die Franchise bezahlt?",
        "fr": "Combien avez-vous déjà payé de votre franchise cette année ?",
        "en": "How much of your deductible have you already paid this year?",
    },
    "ask_bill_franchise": {
        "de": "Wie hoch ist die Rechnung, und wie hoch ist Ihre Franchise?",
        "fr": "Quel est le montant de la facture, et quelle est votre franchise ?",
        "en": "How much is the bill, and what is your deductible?",
    },
    "ask_franchise_used": {
        "de": "Wie hoch ist Ihre Franchise, und wie viel davon haben Sie dieses Jahr schon bezahlt?",
        "fr": "Quelle est votre franchise, et combien en avez-vous déjà payé cette année ?",
        "en": "What is your deductible, and how much of it have you already paid this year?",
    },
    "ask_all": {
        "de": "Wie hoch ist die Rechnung, wie hoch ist Ihre Franchise, und wie viel davon haben Sie dieses Jahr schon bezahlt?",
        "fr": "Quel est le montant de la facture, quelle est votre franchise, et combien en avez-vous déjà payé cette année ?",
        "en": "How much is the bill, what is your deductible, and how much of it have you already paid this year?",
    },
    "where": {
        "de": "Beide Beträge stehen auf Ihrer letzten Leistungsabrechnung.",
        "fr": "Les deux montants figurent sur votre dernier décompte de prestations.",
        "en": "Both amounts are on your latest benefits statement.",
    },
    "offer_example": {
        "de": "Ich kann Ihnen auch ein allgemeines Beispiel rechnen.",
        "fr": "Je peux aussi vous calculer un exemple général.",
        "en": "I can also calculate a general example for you.",
    },
    "ask_which": {
        "de": "Geht es um eine bestimmte Rechnung, oder möchten Sie eine allgemeine Erklärung?",
        "fr": "S'agit-il d'une facture précise, ou souhaitez-vous une explication générale ?",
        "en": "Is this about a specific bill, or would you like a general explanation?",
    },
}

# ------------------------------------------------------------------ explanations

# Evidence patterns (matched case-insensitively against one source card, any language).
_FR = r"franchise|deductible"
_SB = r"selbstbehalt|quote-part|co-?payment"
_P10 = r"10 ?(%|prozent|pour ?cent|percent)"
_YEAR = r"kalenderjahr|année civile|calendar year"

# topic -> list of (key, evidence, {lang: sentence}). The first sentence is the core: without it the topic is dropped.
TOPICS: dict[str, list[tuple[tuple[str, ...], dict[str, str]]]] = {
    "deductible": [
        ((_FR,), {
            "de": "Die Franchise ist der feste Betrag, den Sie pro Kalenderjahr zuerst selbst bezahlen.",
            "fr": "La franchise est le montant fixe que vous payez d'abord vous-même chaque année civile.",
            "en": "The deductible is the fixed amount you pay yourself first in each calendar year."}),
    ],
    "copayment": [
        ((_SB, _P10), {
            "de": "Ist die Franchise aufgebraucht, zahlen Sie vom Rest noch 10 Prozent. Das ist der Selbstbehalt.",
            "fr": "Une fois la franchise épuisée, vous payez encore 10 pour cent du reste. C'est la quote-part.",
            "en": "Once the deductible is used up, you still pay 10 percent of the rest. That is the co-payment."}),
    ],
    "cap": [
        ((_SB, r"\b700\b"), {
            "de": "Der Selbstbehalt beträgt für Erwachsene höchstens 700 Franken pro Kalenderjahr.",
            "fr": "Pour les adultes, la quote-part est au maximum de 700 francs par année civile.",
            "en": "For adults the co-payment is at most 700 francs per calendar year."}),
        ((_SB, r"\b350\b"), {
            "de": "Für Kinder sind es höchstens 350 Franken.",
            "fr": "Pour les enfants, c'est au maximum 350 francs.",
            "en": "For children it is at most 350 francs."}),
    ],
    "after_cap": [
        ((_SB, r"\b700\b"), {
            "de": "Ist diese Grenze erreicht, übernimmt die Versicherung die gedeckten Kosten für den Rest des Jahres ganz.",
            "fr": "Une fois ce plafond atteint, l'assurance prend entièrement en charge les frais couverts pour le reste de l'année.",
            "en": "Once this limit is reached, the insurer pays covered costs in full for the rest of the year."}),
    ],
    "order": [
        ((_FR, _SB), {
            "de": "Die Reihenfolge ist: zuerst die Franchise, dann der Selbstbehalt, den Rest übernimmt die Versicherung.",
            "fr": "L'ordre est le suivant : d'abord la franchise, puis la quote-part, et l'assurance prend en charge le reste.",
            "en": "The order is: first the deductible, then the co-payment, and the insurer pays the rest."}),
    ],
    "copay_base": [
        ((_SB, _P10), {
            "de": "Die 10 Prozent Selbstbehalt gelten nicht für die ganze Rechnung. Sie gelten nur für den Betrag, der nach der Franchise übrig bleibt.",
            "fr": "Les 10 pour cent de quote-part ne s'appliquent pas à la facture entière. Ils s'appliquent seulement au montant qui reste après la franchise.",
            "en": "The 10 percent co-payment does not apply to the whole bill. It applies only to the amount left after the deductible."}),
    ],
    "franchise_reached": [
        ((_SB, _P10), {
            "de": "Auch wenn die Franchise erreicht ist, zahlen Sie weiter 10 Prozent Selbstbehalt auf jede gedeckte Rechnung.",
            "fr": "Même si la franchise est atteinte, vous continuez à payer 10 pour cent de quote-part sur chaque facture couverte.",
            "en": "Even when the deductible is reached, you still pay a 10 percent co-payment on each covered bill."}),
    ],
    "year": [
        ((_YEAR + r"|behandlungsdatum|date du traitement|date of treatment", r"behandlung|traitement|treatment"), {
            "de": "Es zählt das Datum der Behandlung, nicht das Datum der Rechnung.",
            "fr": "C'est la date du traitement qui compte, pas la date de la facture.",
            "en": "What counts is the date of the treatment, not the date of the bill."}),
        ((_YEAR + r"|behandlungsdatum|date du traitement|date of treatment", r"behandlung|traitement|treatment"), {
            "de": "Eine Behandlung im Dezember zählt zum alten Jahr, auch wenn die Rechnung erst im Januar kommt. Eine Behandlung im Januar zählt zum neuen Jahr, und dann beginnt die Franchise von vorne.",
            "fr": "Un traitement en décembre compte pour l'ancienne année, même si la facture arrive en janvier. Un traitement en janvier compte pour la nouvelle année, et la franchise recommence alors à zéro.",
            "en": "A treatment in December counts for the old year, even if the bill arrives in January. A treatment in January counts for the new year, and the deductible then starts again."}),
        ((), {
            "de": "Wie die CSS Ihre eigenen Rechnungen zuordnet, sehen Sie auf der Leistungsabrechnung.",
            "fr": "Vous voyez sur le décompte de prestations comment la CSS attribue vos propres factures.",
            "en": "Your benefits statement shows how CSS assigns your own bills."}),
    ],
    "levels": [
        ((_FR, r"\b300\b", r"2[ '’]?500"), {
            "de": "Erwachsene können eine Franchise von 300, 500, 1000, 1500, 2000 oder 2500 Franken wählen.",
            "fr": "Les adultes peuvent choisir une franchise de 300, 500, 1000, 1500, 2000 ou 2500 francs.",
            "en": "Adults can choose a deductible of 300, 500, 1000, 1500, 2000 or 2500 francs."}),
    ],
    "child_levels": [
        ((_FR, r"kind|enfant|child", r"\b600\b"), {
            "de": "Für Kinder bietet die CSS Franchisen von 0, 100, 200, 300, 400 und 600 Franken an.",
            "fr": "Pour les enfants, la CSS propose des franchises de 0, 100, 200, 300, 400 et 600 francs.",
            "en": "For children, CSS offers deductibles of 0, 100, 200, 300, 400 and 600 francs."}),
    ],
    "children": [
        ((_FR, r"kind|enfant|child"), {
            "de": "Kinder bis 18 Jahre haben keine ordentliche Franchise.",
            "fr": "Les enfants jusqu'à 18 ans n'ont pas de franchise ordinaire.",
            "en": "Children up to the age of eighteen have no ordinary deductible."}),
        ((_SB, r"\b350\b"), {
            "de": "Der Selbstbehalt für Kinder beträgt höchstens 350 Franken pro Jahr.",
            "fr": "La quote-part pour les enfants est au maximum de 350 francs par an.",
            "en": "The co-payment for children is at most 350 francs per year."}),
    ],
    "hospital": [
        ((r"spital|hôpital|hospital", r"\b15\b"), {
            "de": "Im Spital kommt ein Beitrag von 15 Franken pro Tag dazu.",
            "fr": "À l'hôpital s'ajoute une contribution de 15 francs par jour.",
            "en": "In hospital there is an extra contribution of 15 francs per day."}),
        ((r"spital|hôpital|hospital", r"\b15\b", r"kind|enfant|child"), {
            "de": "Kinder, junge Erwachsene in Ausbildung und Mutterschaft sind davon ausgenommen.",
            "fr": "Les enfants, les jeunes adultes en formation et la maternité en sont exemptés.",
            "en": "Children, young adults in education and maternity are exempt from it."}),
    ],
    "medicines": [
        ((r"medikament|médicament|medicine|generik|générique|generic", r"40 ?(%|prozent|pour ?cent|percent)"), {
            "de": "Für manche Medikamente beträgt der Selbstbehalt 40 Prozent statt 10 Prozent.",
            "fr": "Pour certains médicaments, la quote-part est de 40 pour cent au lieu de 10 pour cent.",
            "en": "For some medicines the co-payment is 40 percent instead of 10 percent."}),
    ],
    "maternity": [
        ((r"leistungen bei mutterschaft|prestations de maternité|maternity services",
          r"keine kostenbeteiligung|weder franchise|keine franchise|pas de participation|no deductible|no cost sharing"), {
            "de": "Auf Leistungen bei Mutterschaft, zum Beispiel Kontrollen und Geburt, zahlen Sie keine Kostenbeteiligung.",
            "fr": "Pour les prestations de maternité, par exemple les contrôles et l'accouchement, vous ne payez pas de participation aux coûts.",
            "en": "For maternity services, such as check-ups and the birth, you pay no cost sharing."}),
        ((r"schwangerschaft|grossesse|pregnan", r"\b13\b", r"\b8\b"), {
            "de": "Bei Behandlungen bis zum 31. Dezember 2026 gilt das für Krankheit ab der dreizehnten Schwangerschaftswoche bis 8 Wochen nach der Geburt.",
            "fr": "Pour les traitements jusqu'au 31 décembre 2026, cela vaut pour la maladie dès la treizième semaine de grossesse et jusqu'à 8 semaines après l'accouchement.",
            "en": "For treatments until 31 December 2026, this applies to illness from the thirteenth week of pregnancy until 8 weeks after the birth."}),
        ((r"ab beginn|dès le début|from the start", r"schwangerschaft|grossesse|pregnan", r"2027", r"\b8\b"), {
            "de": "Bei Behandlungen ab dem 1. Januar 2027 gilt es ab Beginn der Schwangerschaft bis 8 Wochen nach der Geburt.",
            "fr": "Pour les traitements dès le premier janvier 2027, cela vaut dès le début de la grossesse et jusqu'à 8 semaines après l'accouchement.",
            "en": "For treatments from 1 January 2027, it applies from the start of the pregnancy until 8 weeks after the birth."}),
    ],
    "vaccination": [
        ((r"impf|vaccin", _FR), {
            "de": "Bei den Impfungen, die die Grundversicherung bezahlt, fällt keine Franchise an. Die 10 Prozent Selbstbehalt bleiben.",
            "fr": "Pour les vaccinations prises en charge par l'assurance de base, il n'y a pas de franchise. Les 10 pour cent de quote-part restent.",
            "en": "For the vaccinations that basic insurance pays, no deductible applies. The 10 percent co-payment remains."}),
    ],
    "screening": [
        ((r"mammogra|darmkrebs|côlon|colon", _FR), {
            "de": "Bei Mammografie und Darmkrebs-Früherkennung in einem kantonalen Programm fällt keine Franchise an. Die 10 Prozent Selbstbehalt bleiben.",
            "fr": "Pour la mammographie et le dépistage du cancer du côlon dans un programme cantonal, il n'y a pas de franchise. Les 10 pour cent de quote-part restent.",
            "en": "For mammography and colon cancer screening in a cantonal programme, no deductible applies. The 10 percent co-payment remains."}),
    ],
    "accident": [
        ((r"unfall|accident",), {
            "de": "Bei einem Unfall zahlt die Grundversicherung nur, wenn keine Unfallversicherung zahlt. Dann gelten Franchise und Selbstbehalt.",
            "fr": "En cas d'accident, l'assurance de base ne paie que si aucune assurance-accidents ne paie. La franchise et la quote-part s'appliquent alors.",
            "en": "After an accident, basic insurance pays only if no accident insurance does. Then the deductible and the co-payment apply."}),
    ],
    "insurer_change": [
        ((r"versichererwechsel|wechsel des versicherers|changement d'assureur|change of insurer|neuen versicherer|nouvel assureur",), {
            "de": "Wechseln Sie während des Jahres den Versicherer, zählen die schon bezahlte Franchise und der Selbstbehalt beim neuen Versicherer mit.",
            "fr": "Si vous changez d'assureur en cours d'année, la franchise et la quote-part déjà payées comptent chez le nouvel assureur.",
            "en": "If you change insurer during the year, the deductible and co-payment already paid count at the new insurer."}),
    ],
    "premiums": [
        ((r"prämie|prime|premium", _FR), {
            "de": "Mit einer höheren Franchise ist die Prämie tiefer, aber Sie zahlen bei einer Behandlung mehr selbst.",
            "fr": "Avec une franchise plus élevée, la prime est plus basse, mais vous payez davantage vous-même en cas de traitement.",
            "en": "With a higher deductible the premium is lower, but you pay more yourself when you need treatment."}),
    ],
    "official_info": [
        ((r"bag\.admin\.ch|priminfo",), {
            "de": "Offizielle Informationen finden Sie beim Bundesamt für Gesundheit auf bag.admin.ch und auf priminfo.ch.",
            "fr": "Vous trouvez les informations officielles auprès de l'Office fédéral de la santé publique sur bag.admin.ch et sur priminfo.ch.",
            "en": "You can find official information from the Federal Office of Public Health at bag.admin.ch and at priminfo.ch."}),
    ],
}

# Topics that pull in others so the answer is complete ("what is the difference" needs all three).
EXPAND = {
    "difference": ["deductible", "copayment", "order", "cap:1"],
    "deductible": ["deductible", "copayment"],
    "copayment": ["copayment", "cap:1"],
    "cap": ["cap", "after_cap"],
    "order": ["order", "copayment"],
    "copay_base": ["copay_base"],
    "franchise_reached": ["franchise_reached", "cap:1", "after_cap"],
}
MAX_SENTENCES = {"simple": 5, "normal": 5, "fast": 3}

SOURCE_LINE = {
    "de": "Die Quelle dazu ist: {title}.",
    "fr": "La source est : {title}.",
    "en": "The source for this is: {title}.",
}
SOURCE_LINE_DATED = {
    "de": "Die Quelle dazu ist: {title}, Stand {date}.",
    "fr": "La source est : {title}, état au {date}.",
    "en": "The source for this is: {title}, as of {date}.",
}
EXAMPLE_INTRO = {
    "de": "Ein Beispiel:",
    "fr": "Un exemple :",
    "en": "An example:",
}
BACK_TO_BILL = {"de": "Und noch zu Ihrer Rechnung von vorhin.", "fr": "Et encore pour votre facture de tout à l'heure.",
                "en": "And back to your bill from before."}
RESUME = {
    "de": "Ich mache dort weiter, wo ich unterbrochen wurde.",
    "fr": "Je reprends là où j'ai été interrompu.",
    "en": "I'll continue where I was interrupted.",
}
PROFILE = {
    "status": {
        "de": "Laut Ihrem myCSS-Profil haben Sie im Jahr {year} eine Franchise von {franchise} Franken. Davon haben Sie {franchise_used} Franken bezahlt, offen sind noch {franchise_open} Franken.",
        "fr": "Selon votre profil myCSS, vous avez en {year} une franchise de {franchise} francs. Vous en avez payé {franchise_used} francs, il reste {franchise_open} francs.",
        "en": "According to your myCSS profile, your deductible in {year} is {franchise} francs. You have paid {franchise_used} francs of it, and {franchise_open} francs are still open.",
    },
    "copay": {
        "de": "An Selbstbehalt haben Sie {copay_used} Franken bezahlt, bis zur Obergrenze von {cap} Franken fehlen noch {copay_open} Franken.",
        "fr": "Vous avez payé {copay_used} francs de quote-part, il manque encore {copay_open} francs jusqu'au plafond de {cap} francs.",
        "en": "You have paid {copay_used} francs of co-payment, and {copay_open} francs remain until the cap of {cap} francs.",
    },
}

HANDOVER_SUMMARY = {
    "medical": "Caller asked a question that needs a medical professional. No details recorded.",
    "emergency": "Possible emergency. Caller was told to call 144.",
    "account": "Caller asked about personal statements or offered an identification number. Nothing was recorded.",
    "out_of_scope": "Question outside the bot's scope: {topic}.",
    "disagreement": "Caller disagrees with a statement or decision and was told about the formal decision and objection.",
    "no_source": "No reliable source for the caller's question about: {topic}.",
    "user_request": "Caller asked to speak to a person.",
}


# the same notes in the caller's language, to take along to CSS (neutral, no health details, no identifiers)
HANDOVER_SUMMARY_CALLER = {
    "medical": {"de": "Ihre Frage braucht eine medizinische Fachperson. Es wurden keine Angaben gespeichert.",
                "fr": "Votre question nécessite un professionnel de la santé. Aucune donnée n'a été enregistrée.",
                "en": "Your question needs a medical professional. No details were recorded."},
    "emergency": {"de": "Möglicher Notfall: Bitte rufen Sie die 144 an.",
                  "fr": "Urgence possible : veuillez appeler le 144.",
                  "en": "Possible emergency: please call 144."},
    "account": {"de": "Ihre Frage betrifft Ihre eigenen Unterlagen bei der CSS. Diese sieht der Assistent nicht.",
                "fr": "Votre question concerne vos propres documents à la CSS. L'assistant ne les voit pas.",
                "en": "Your question is about your own documents at CSS. The assistant cannot see them."},
    "out_of_scope": {"de": "Ihre Frage geht über Franchise und Selbstbehalt hinaus. Die CSS beantwortet sie gerne.",
                     "fr": "Votre question dépasse la franchise et la quote-part. La CSS vous répondra volontiers.",
                     "en": "Your question goes beyond the deductible and co-payment. CSS will be happy to answer it."},
    "disagreement": {"de": "Sie sind mit einer Aussage oder einem Entscheid nicht einverstanden. Massgebend ist der Entscheid der CSS.",
                     "fr": "Vous n'êtes pas d'accord avec une affirmation ou une décision. La décision de la CSS fait foi.",
                     "en": "You disagree with a statement or a decision. The decision of CSS is what counts."},
    "no_source": {"de": "Zu Ihrer Frage hat der Assistent keine verlässliche Quelle. Die CSS beantwortet sie gerne.",
                  "fr": "L'assistant n'a pas de source fiable pour votre question. La CSS vous répondra volontiers.",
                  "en": "The assistant has no reliable source for your question. CSS will be happy to answer it."},
    "user_request": {"de": "Sie möchten mit einer Person sprechen.",
                     "fr": "Vous souhaitez parler à une personne.",
                     "en": "You would like to talk to a person."},
}


def lang_of(lang: str) -> str:
    return lang if lang in LANGS else "de"


def fixed(key: str, lang: str) -> str:
    return FIXED[key][lang_of(lang)]
