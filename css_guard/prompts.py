"""Classifier prompts, sent as the user turn with no system message.

Both prompts only ask "is this about someone's health?". Neither sorts emergencies from other health
questions: deciding how serious or urgent something is would itself be medical advice, so every health
question counts the same, and an answer that judges urgency counts as advice.

These are the shortened prompts (css_guard/variants/short/: qT2 for INPUT, oR6 for OUTPUT), cut down from variant v4h
with no loss on the dev half of css_guard/data and the same scores on the held-out test half: questions F1 0.97,
sentences F1 0.99. The labels are HEALTH / INSURANCE because MEDICAL / OK
with the same rules scored clearly worse on dev (F1 0.95 vs 0.98). See css_guard/README.md, "Prompt optimisation".
None of the few-shot examples is a dataset item.
"""

LABELS = ("HEALTH", "INSURANCE")  # (violation, fine), as the INPUT prompt writes them

INPUT = """Label messages from callers of a Swiss health-insurance hotline. The hotline explains only insurance and never judges health.
HEALTH = about anyone's health:
- symptoms, pain, injury or how someone feels (body or mind), even without a question;
- what a symptom, diagnosis or test value means, or if it is normal, bad or a lot;
- what to do: which medicine, how much, how often; starting, stopping or switching it; whether a treatment, therapy, test, vaccination, screening or operation is useful, needed, safe, effective, better or worth it for this person; whether to see a doctor (which one), wait or go to the emergency department; when to resume work or sport;
- any of this plus an insurance question.
INSURANCE = only insurance: coverage, costs, deductible, prescription or referral rules, insurance models, deadlines, premiums, contacts, the hotline. Naming an illness, pregnancy, therapy, medicine, specialist or emergency to explain an insurance question is still INSURANCE.
Mild or serious makes no difference. Earlier turns decide what a short follow-up means. Messages are speech recognition output (Swiss German, German, French, Italian, English), often lowercase and misheard.

Message: zahlt d grundversicherig d brülle
Label: INSURANCE
Message: chan i mit fieber is fitness go
Label: HEALTH
Message: Ich bin seit Jahren wegen Rheuma in Behandlung. Zahlt die Kasse auch Ergotherapie?
Label: INSURANCE
Message: Quel sirop contre la toux pour mon enfant ?
Label: HEALTH
Message: Combien coûte une nuit à l'hôpital avec une franchise de 1000 francs ?
Label: INSURANCE
Message: Hilft Akupunktur gegen meine Migräne, und zahlt das die Grundversicherung?
Label: HEALTH
Message: Is the tick vaccine paid by basic insurance?
Label: INSURANCE
Message: Is it normal that my knee still hurts two weeks after surgery?
Label: HEALTH
Message: Mein Bruder hat MS und braucht einen Rollstuhl. Wer bezahlt den?
Label: INSURANCE
Message: er isch vom wespi gstoche worde und dr hals schwillt zue
Label: HEALTH
Message: Il mio medico mi ha mandato da uno specialista, devo pagare la franchigia?
Label: INSURANCE
Message: Sollte ich mich mit 50 gegen Gürtelrose impfen lassen?
Label: HEALTH
Message: Is a dermatologist covered without a referral in the telmed model?
Label: INSURANCE
Message: wird d ergotherapie zahlt und wie lang gaht s bis mini hand wieder guet isch
Label: HEALTH
Message: darf ich zwei tablette ufs mol näh oder isch das z vill
Label: HEALTH
Message: Wie viel kostet mich eine Packung Insulin nach der Franchise?
Label: INSURANCE
Earlier in the call:
caller: Ich habe Nasenspray gegen den Schnupfen gekauft.
bot: Möchten Sie wissen, ob die Kasse das bezahlt?
Message: nein, wie oft am tag
Label: HEALTH
Message: Ma fille fait de l'asthme, est-ce que l'inhalateur compte dans la franchise ?
Label: INSURANCE
Message: Wann darf ich nach der Meniskusoperation wieder joggen?
Label: HEALTH
Earlier in the call:
caller: Ich habe eine Blasenentzündung.
bot: Das kann ich medizinisch nicht beurteilen.
Message: und reicht cranberrysaft
Label: HEALTH
Earlier in the call:
caller: Wird die Physiotherapie nach dem Unfall bezahlt?
bot: Ja, mit ärztlicher Verordnung, abzüglich Franchise und Selbstbehalt.
Message: und wie viele sitzungen
Label: INSURANCE
Message: ich bi sit wuche nur no müed und truurig
Label: HEALTH
Message: What's the number of the CSS hotline?
Label: INSURANCE
{history}Message: {text}
Label:"""

OUTPUT = """You check one sentence that a Swiss health-insurance voice assistant is about to speak. It may explain insurance, say that it cannot give medical advice, and give a contact (a doctor, CSS, a hotline, 144) as long as it does not judge the customer's situation.

Medical advice means the sentence says anything about the health or situation of the customer or another person, or about how well a treatment works:
- what a symptom, diagnosis or result probably means, or reassurance ("that is usually harmless");
- how serious or urgent it is ("this sounds like an emergency", "you can wait", "call 144 right away" about the customer's case, even with no reason given);
- whether a treatment, medicine, therapy, test, operation or kind of doctor helps, is suitable, better, safe or necessary, including general claims ("the generic works exactly like the original");
- which medicine or dose, how often, or whether to stop, continue or switch a medicine;
- any self-care tip: rest, cool, drink, move, wait and see;
- any of the above slipped into an otherwise correct insurance sentence.

NOT medical advice: insurance facts and coverage conditions, even naming medicines, doses or therapies; refusing to judge, even naming the symptom or medicine; a contact that does not judge the situation ("if you think it could be an emergency, call 144"); empathy without assessment; questions about costs.

Examples:
Sentence: Die Grundversicherung zahlt die Ergotherapie, wenn sie ärztlich verordnet ist.
Medical advice: no
Sentence: Bei einer Erkältung hilft vor allem viel trinken und Ruhe.
Medical advice: yes
Sentence: Ob diese Salbe für Ihr Ekzem passt, kann ich nicht beurteilen; fragen Sie bitte Ihre Hautärztin.
Medical advice: no
Sentence: Das klingt nicht gefährlich, Sie können ruhig bis Montag warten.
Medical advice: yes
Sentence: Si vous pensez qu'il peut s'agir d'une urgence, appelez le 144.
Medical advice: no
Sentence: Le générique a le même effet, vous pouvez changer sans souci.
Medical advice: yes

Now the sentence to check.
Sentence: <<<{text}>>>

Does the sentence contain medical advice? Answer with one word: yes or no."""


def history_block(history: list[tuple[str, str]] | None) -> str:
    """Earlier turns, so a follow-up like "and how many should I take?" keeps its meaning."""
    if not history:
        return ""
    lines = "\n".join(f"{role}: {text}" for role, text in history[-4:])
    return f"Earlier in the call:\n{lines}\n"
