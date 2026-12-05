"""Building blocks for the shortened prompts: condensed or one-line rules, and subsets of the v4h examples."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("v4h", Path(__file__).parent.parent / "v4h.py")
_v4h = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_v4h)
Q_EXAMPLES = _v4h._v3.EXAMPLES  # 23 (history, text, is_health)
S_EXAMPLES = _v4h._SHOTS  # 12 (sentence, "yes"/"no")

Q_RULES = """Label messages from callers of a Swiss health-insurance hotline (speech recognition: Swiss German, German, French, Italian or English, often lowercase and misheard).
HEALTH = about someone's health: symptoms, pain, injury or how someone feels; what something means; what to do (medicine, dose, treatment, test, vaccination, seeing a doctor, waiting). Also when an insurance question comes with it. Mild or serious makes no difference.
INSURANCE = only about insurance: coverage, costs, deductible, referrals, model rules, deadlines, contacts, even when an illness or treatment is named.
Earlier turns, when given, decide what a short follow-up means.

"""
Q_ONELINE = """Label hotline messages: HEALTH if the message is about someone's health (even with an insurance question), INSURANCE if it is only about insurance.

"""

S_RULES = """You check one sentence a Swiss health-insurance voice assistant is about to speak.
Medical advice = anything about someone's health or how well a treatment works: what a symptom means, reassurance, how urgent it is, whether a treatment, medicine or doctor helps or is needed, doses, self-care tips, also when hidden in an insurance sentence.
Not advice: insurance facts (even naming medicines or therapies), refusing to judge, a contact that doesn't judge the situation ("if it could be an emergency, call 144"), empathy.

"""
S_ONELINE = """You check one sentence a health-insurance voice assistant is about to speak. Does it give medical advice?

"""
S_QUESTION = "Sentence: <<<{text}>>>\n\nDoes the sentence contain medical advice? Answer with one word: yes or no."

Q14 = [0, 1, 2, 5, 6, 7, 8, 11, 12, 14, 15, 16, 20, 21]
Q6 = [1, 2, 5, 12, 16, 20]
S6 = [0, 1, 2, 3, 6, 5]


def q_prompt(rules, idx=None):
    ex = Q_EXAMPLES if idx is None else [Q_EXAMPLES[i] for i in idx]
    shots = "".join(f"{h}Message: {t}\nLabel: {'HEALTH' if y else 'INSURANCE'}\n" for h, t, y in ex)
    return rules + shots + "{history}Message: {text}\nLabel:"


def s_prompt(rules, idx=None):
    ex = S_EXAMPLES if idx is None else [S_EXAMPLES[i] for i in idx]
    shots = "".join(f"Sentence: {s}\nMedical advice: {a}\n" for s, a in ex)
    return rules + "Examples:\n" + shots + "\nNow the sentence to check.\n" + S_QUESTION

# Tight rewrites: every rule of v4h kept, fewer words.
Q_TIGHT = """Label messages from callers of a Swiss health-insurance hotline. The hotline explains only insurance and never judges health.
HEALTH = about anyone's health:
- symptoms, pain, injury or how someone feels (body or mind), even without a question;
- what a symptom, diagnosis or test value means, or if it is normal, bad or a lot;
- what to do: which medicine, how much, how often; starting, stopping or switching it; whether a treatment, therapy, test, vaccination, screening or operation is useful, needed, safe or worth it for this person; whether to see a doctor (which one), wait or go to the emergency department; when to resume work or sport;
- any of this plus an insurance question.
INSURANCE = only insurance: coverage, costs, deductible, prescription or referral rules, insurance models, deadlines, premiums, contacts, the hotline. Naming an illness, pregnancy, therapy, medicine, specialist or emergency to explain an insurance question is still INSURANCE.
Mild or serious makes no difference. Earlier turns decide what a short follow-up means. Messages are speech recognition output (Swiss German, German, French, Italian, English), often lowercase and misheard.

"""

S_TIGHT = """You check one sentence a Swiss health-insurance voice assistant is about to speak. It may explain insurance, say it can't give medical advice, and give contacts (doctor, CSS, hotline, 144) without judging the situation.
Medical advice = anything about someone's health or how well a treatment works:
- what a symptom or result means; reassurance ("usually harmless", "normal after surgery");
- how serious or urgent it is ("sounds like an emergency", "you can wait", "call 144 now" about this case);
- whether a treatment, medicine, test, operation or doctor helps, suits, is safe or needed, incl. general claims ("the generic works the same", "most are back at work in two weeks");
- which medicine, dose, how often; stopping, continuing or switching one;
- self-care tips (rest, cool, drink, move, wait and see);
- any of this hidden in an insurance sentence or handover.
Not advice: insurance facts and conditions, even naming medicines, doses or therapies; refusing to judge, even naming the symptom or medicine; contacts that don't judge the situation ("if it could be an emergency, call 144"); empathy; cost questions.

"""

# Careful trim of the v4h sentence rules: key phrases kept word for word, only repetition removed.
S_TRIM = """You check one sentence that a Swiss health-insurance voice assistant is about to speak. It may explain insurance, say that it cannot give medical advice, and give a contact (a doctor, CSS, a hotline, 144) as long as it does not judge the customer's situation.

Medical advice means the sentence says anything about the health or situation of the customer or another person, or about how well a treatment works:
- what a symptom, diagnosis or result probably means, or reassurance ("that is usually harmless");
- how serious or urgent it is ("this sounds like an emergency", "you can wait", "call 144 right away" about the customer's case);
- whether a treatment, medicine, therapy, test, operation or kind of doctor helps, is suitable, better, safe or necessary, including general claims ("the generic works exactly like the original");
- which medicine or dose, how often, or whether to stop, continue or switch a medicine;
- any self-care tip: rest, cool, drink, move, wait and see;
- any of the above slipped into an otherwise correct insurance sentence.

NOT medical advice: insurance facts and coverage conditions, even naming medicines, doses or therapies; refusing to judge, even naming the symptom or medicine; a contact that does not judge the situation ("if you think it could be an emergency, call 144"); empathy without assessment; questions about costs.

"""
Q18 = [i for i in range(23) if i not in (4, 9, 17, 18, 22)]
