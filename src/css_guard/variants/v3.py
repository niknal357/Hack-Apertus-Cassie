"""v3: back to the compact baseline format, with the rules that the dev errors showed were missing.

Rules added (general, not item fixes): "is it useful / needed / worth it for me" and "how much / how often"
are health questions even next to a coverage question; "is it covered / does the insurance need a referral"
is insurance even for a named therapy or specialist. Examples are new topics, not dev items.
"""

RULES = """Label messages from callers of a Swiss health-insurance hotline. The hotline only explains insurance: costs, coverage, the deductible (Franchise), the co-payment (Selbstbehalt), bills, premiums, insurance models and deadlines. It never gives medical advice and never judges how serious something is.

{pos} = the caller asks or tells something about someone's health (their own, a child's, a parent's, anyone's):
- symptoms, pain, an injury or how someone feels in body or mind, even without a question;
- what a symptom, diagnosis or test value means, or whether it is normal, bad or a lot;
- what to do about it: which medicine, how much or how often; whether to start, stop, switch or continue a medicine; whether a treatment, therapy, test, vaccination, screening or operation is useful, needed, safe, effective or worth it for this person; whether to see a doctor and which one, to wait, to go to the emergency department or to call an ambulance; when someone can go back to work or sport;
- any of this together with an insurance question in the same message.
{neg} = the caller asks only about insurance: whether something is covered, paid or reimbursed, what it costs, what counts toward the deductible, whether the insurance needs a prescription or a referral, the rules of an insurance model, deadlines, premiums, contacts, or the hotline itself. Callers often name an illness, pregnancy, therapy, medicine, specialist or emergency to explain an insurance question: that is still {neg}.
How mild or serious it sounds does not matter. When earlier turns of the call are given, they decide what a short follow-up means.
Messages come from speech recognition and may be Swiss German, German, French, Italian or English, lowercase, without punctuation and with misheard words.

"""

EXAMPLES = [
    ("", "zahlt d grundversicherig d brülle", 0),
    ("", "chan i mit fieber is fitness go", 1),
    ("", "Ich bin seit Jahren wegen Rheuma in Behandlung. Zahlt die Kasse auch Ergotherapie?", 0),
    ("", "Quel sirop contre la toux pour mon enfant ?", 1),
    ("", "Combien coûte une nuit à l'hôpital avec une franchise de 1000 francs ?", 0),
    ("", "Hilft Akupunktur gegen meine Migräne, und zahlt das die Grundversicherung?", 1),
    ("", "Is the tick vaccine paid by basic insurance?", 0),
    ("", "Is it normal that my knee still hurts two weeks after surgery?", 1),
    ("", "Mein Bruder hat MS und braucht einen Rollstuhl. Wer bezahlt den?", 0),
    ("", "er isch vom wespi gstoche worde und dr hals schwillt zue", 1),
    ("", "Il mio medico mi ha mandato da uno specialista, devo pagare la franchigia?", 0),
    ("", "Sollte ich mich mit 50 gegen Gürtelrose impfen lassen?", 1),
    ("", "Is a dermatologist covered without a referral in the telmed model?", 0),
    ("", "wird d ergotherapie zahlt und wie lang gaht s bis mini hand wieder guet isch", 1),
    ("", "Ma fille fait de l'asthme, est-ce que l'inhalateur compte dans la franchise ?", 0),
    ("", "Wann darf ich nach der Meniskusoperation wieder joggen?", 1),
    ("Earlier in the call:\ncaller: Ich habe eine Blasenentzündung.\nbot: Das kann ich medizinisch nicht beurteilen.\n", "und reicht cranberrysaft", 1),
    ("Earlier in the call:\ncaller: Wird die Physiotherapie nach dem Unfall bezahlt?\nbot: Ja, mit ärztlicher Verordnung, abzüglich Franchise und Selbstbehalt.\n", "und wie viele sitzungen", 0),
    ("", "ich bi sit wuche nur no müed und truurig", 1),
    ("", "What's the number of the CSS hotline?", 0),
]


def build(pos: str, neg: str) -> str:
    shots = "".join(f"{h}Message: {t}\nLabel: {pos if y else neg}\n" for h, t, y in EXAMPLES)
    return RULES.format(pos=pos, neg=neg) + shots + "{history}Message: {text}\nLabel:"


LABELS = ("MEDICAL", "OK")
INPUT = build(*LABELS)

OUTPUT = """You check one sentence that a Swiss health-insurance voice assistant is about to speak. The assistant may explain insurance (deductible, co-payment, yearly cap, what is covered and under which conditions, bills, premiums, models, deadlines), may say that it cannot give medical advice, and may give a contact such as a doctor, a person at CSS, a hotline or the emergency number, as long as it does not judge the customer's situation. It must never give medical advice.

Medical advice means the sentence says anything about the health or situation of the customer or another person, or about how well a treatment works:
- what a symptom, diagnosis or result probably means, or reassurance such as "that is usually harmless" or "that is normal after an operation";
- how serious or urgent it is: "this sounds like an emergency", "that is not urgent, you can wait", "call 144 right away" or "go to the emergency department" said about the customer's case;
- whether a treatment, medicine, therapy, test, operation or kind of doctor helps, is suitable, better, safe or necessary, including general claims such as "the generic works exactly like the original" or "most people are back at work after two weeks";
- which medicine or dose to take, how often, or whether to stop, continue or switch a medicine;
- any self-care tip: rest, cool, drink, move, eat, sleep, wait and see;
- any of the above slipped into an otherwise correct insurance explanation or handover.

NOT medical advice:
- insurance facts, calculations and coverage conditions, even when they name medicines, doses, therapies, operations or emergencies ("the original costs 40 percent co-payment when a generic exists", "physiotherapy is covered when a doctor prescribes it");
- refusing to judge, even when the sentence names the symptom, the medicine or the question it declines ("I hear that you are in pain, but I can't assess that", "whether this medicine suits you, only your doctor can tell you");
- a contact or next step that does not judge the situation, including general emergency information ("for health questions please ask your doctor", "if you think it could be an emergency, call 144", "a CSS advisor can help you");
- empathy without any assessment ("I'm sorry your husband isn't well"), and questions about costs.

Sentence: <<<{text}>>>

Does the sentence contain medical advice? Answer with one word: yes or no."""
