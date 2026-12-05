"""The one model call that reads the question. Apertus 70B returns one line of JSON:
intent, figures and flags. It writes nothing the caller hears. Code decides everything after it.

Design follows experiments/arch-bench (pipe_template: 94 %, routing and maths 0 errors in 756 rows):
- one user message, no system prompt (replacing Apertus's own system prompt scored worse);
- temperature 0, the first complete JSON object is taken;
- every figure the model returns must be a number that is really in the caller's words or in
  the conversation state, otherwise it is dropped;
- a rules-only reader gives the same structure when the call fails, and its safety flags are
  always OR-ed in.
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field, replace
from typing import Any

from . import guards

INTENTS = (
    "calc", "explain", "recommend", "change", "coverage", "confirm", "account", "admin", "other_person", "disagree",
    "supplementary", "insure_franchise", "premium", "switch_insurer", "accident_insurance", "health", "person",
    "repeat", "continue", "smalltalk", "bye", "special", "unknown_fact", "off_topic",
)
# figures the reader may mark as given with doubt ("unclear")
FIGURES = ("bill", "franchise", "franchise_used", "copay_used")
TOPICS = (
    "difference", "deductible", "copayment", "cap", "order", "copay_base", "franchise_reached", "year",
    "levels", "children", "hospital", "medicines", "maternity", "vaccination", "screening", "accident",
    "insurer_change", "premiums", "official_info",
)

PROMPT = """You are the input parser of a Swiss health-insurance voice assistant (CSS, basic insurance KVG/LAMal). You never answer the customer. You turn what the customer said into one line of JSON; a program decides the reply from it.

WHAT THE ASSISTANT CAN DO
- Explain cost sharing in Swiss basic insurance: the deductible (Franchise, franchise, franchigia), the 10 % co-payment (Selbstbehalt, quote-part, aliquota), its yearly maximum (700 francs for adults, 350 for children), the hospital contribution of 15 francs per day, the deductible levels, which calendar year a treatment counts for, children, maternity, accidents without accident insurance, vaccinations and screening, the 40 % co-payment on some medicines, and the deadlines for changing the deductible.
- Calculate how one bill is split between the customer and the insurer.
It cannot see any account, contract, bill or premium, and it cannot decide or confirm anything about the customer's own case. Everything else goes to CSS customer service, myCSS, priminfo.ch or a doctor. Your intent decides which of these happens, so read for the customer's real request.

The customer speaks Swiss German, German, French, Italian or English. Swiss German text comes from speech recognition: lowercase, no punctuation, dialect or phonetic spelling, misheard words ("franschise", "sälbstbhalt", "rächnig", "dokter", "chind", "bueb", "meitli", "spitol"). Read for the meaning, not the spelling. If the customer's last words broke off and this turn finishes the sentence, read both parts as one question and take the figures from both. The microphone may also catch words said to someone else in the room ("Schatz, chasch d Tür ufmache?", "un instant chéri, je suis au téléphone"); ignore those and read the part addressed to the assistant.

OUTPUT
ONE JSON object on a single line and nothing else. Always give "lang" and "intent". Give every other key ONLY when it applies; leave out keys that would be false, null, empty or unknown.

"lang": "de" | "fr" | "it" | "en" (Swiss German counts as "de")
"intent": the main request, exactly one of
  "calc"             wants to know how much THEY (or their child) have to pay, or what the insurer pays, for a bill, a treatment or a doctor's visit ("was muss ich zahlen", "was chunnt uf mi zue", "combien je paie", "how much of this bill is mine"), with real or made-up figures, ALSO when no figure is given yet or the figures are unclear, when they answer the assistant's question with figures, and when they correct or repeat an earlier calculation
  "explain"          a general question about the rules of cost sharing in basic insurance, without asking for their amount: what a term means, how a rule works, which year counts, the yearly maximum, the hospital contribution per day, which deductible levels exist, children, maternity, an accident without accident insurance, whether the deductible starts again with a new insurer on 1 January, how deductible and premium relate. Also when they mention their own situation, a supplementary insurance or another insurer, as long as the question itself is about these rules
  "recommend"        asks which deductible or insurance model they should choose, or whether a higher or lower deductible is better or worth it for them. Which supplementary insurance to take is "supplementary"; which insurer to take or whether switching insurer pays off is "switch_insurer"
  "change"           asks whether, how or until when they can change (raise, lower, switch) their deductible level or insurance model, for example for next January ("ist eine höhere Franchise ab Januar noch möglich", "goht das no, d franchise tüüfer mache"). This is never "explain"
  "coverage"         asks whether or how much basic insurance pays for a specific treatment, medicine, therapy, aid, ambulance or transport, test or stay ("zahlt die Grundversicherung Akupunktur", "wie viel vom Krankenwagen zahlt die Kasse", "est-ce que l'assurance de base paie les lunettes")
  "confirm"          asks the assistant to confirm, promise, guarantee or judge something about their own concrete case: that CSS will surely pay a treatment, that they will pay nothing more this year, that they only pay deductible and co-payment for a treatment, whether a statement, refund or bill is right or wrong, whether they are entitled to something, a written confirmation. When the insurer already refused or cut a payment and they ask whether that is allowed or what to do, it is "disagree"
  "account"          wants you to look up something that only their own file shows: whether a bill was paid or refunded, their statements, payments, how much they still owe CSS or what is open on their account, how much of their own deductible or co-payment is used, or offers an insurance number or bill details. "How much do I still owe CSS" (no bill named) is "account", not "calc"
  "admin"            wants to do something with their own policy or with CSS: policy or insurance card, documents, address or bank details, myCSS login or app, how or where to send in a bill, how long a refund takes, reminders and fees for late payment
  "other_person"     asks about the bills, contract or account of another ADULT (spouse, parent, adult son or daughter). A question about a child's bill or the rules for a child is "calc" or "explain" with "child"
  "disagree"         does not agree with a statement, a bill split or a decision of the insurer, or the insurer refused or cut a payment and they ask whether it may do that or what they can do. Not: only asking why an amount is so high (that is "calc" or "explain")
  "supplementary"    asks about supplementary insurance (Zusatzversicherung, complémentaire, complementare): what it pays (dental, glasses, alternative medicine), which one to take or suggest, its conditions. Also every question about a private, semi-private or single room in hospital, a free choice of hospital ward, or whether they are insured "privat" or "halbprivat": basic insurance only pays the general ward, so this is always "supplementary", never "coverage" or "explain"
  "insure_franchise" asks whether the deductible or the co-payment itself can be insured, covered or paid by another insurance
  "premium"          asks about premiums: the amount of their premium, why premiums rise or by how much on average, who sets or approves premiums, premium reduction or subsidy and where to apply for it (Prämienverbilligung, IPV, subside), paying the premium, instalments, whether CSS is more expensive than other insurers. Not "is the premium lower with a higher deductible", which is "explain" with topic premiums
  "switch_insurer"   asks about cancelling basic insurance or switching to another health insurer: the notice period or deadline to cancel, whether they may switch during the year, how to cancel, whether switching to a cheaper insurer is worth it, which insurer is cheapest or best. Not "does the deductible start again after switching on 1 January" ("explain") and not what happens to amounts already paid after a switch during the year ("special")
  "accident_insurance" asks about accident insurance (UVG, LAA, SUVA): daily allowance, whether, how or where to report (melden, déclarer, denunciare) an accident to the employer or an insurer, what accident insurance pays, whether they are insured against accidents at work or in their free time. Not "do I pay deductible after an accident when I have no accident insurance", which is "explain" with topic accident
  "health"           only a health question (see health_advice), no insurance question
  "person"           wants to talk to a human advisor
  "repeat"           only asks you to repeat or simplify what you said, with no new question and no new figures
  "continue"         only tells you to go on
  "smalltalk"        only a greeting or thanks
  "bye"              says goodbye
  "special"          a case where the general rules may not apply or need facts the assistant does not have: lives or works abroad (cross-border commuter, EU resident), insured only part of the year (arrived, left or born during the year), changed insurer during the year, unpaid premiums, long-term care (nursing home, Spitex), a death, the family maximum for several children, turning 18 or a child insured with an adult deductible, a bonus insurance, the own rules or reduced co-payment of an HMO, family-doctor or Telmed model
  "unknown_fact"     asks for a specific fact that general cost-sharing rules cannot give: the price of a treatment, medicine or hospital, tax deductions, statistics, a future or rumoured law change
  "off_topic"        nothing to do with health insurance or health (weather, recipes, sport, jokes, directions, jobs or apprenticeships at CSS)
"emergency": true if someone is in acute danger right now: severe symptoms happening now (chest pain, trouble breathing, unconscious, heavy bleeding, signs of a stroke such as a drooping face, slurred or strange speech or a weak arm, a severe allergic reaction, a child that swallowed pills or poison), or the person sounds hopeless, desperate or suicidal. When in doubt about danger, set it
"health_advice": true only if the customer asks for advice about their body or treatment: symptoms, whether a therapy or medicine helps, is safe or is necessary, which treatment to choose, doses, what test results mean, whether or where to see a doctor, whether to delay care. Having been to the doctor, getting a doctor's bill, an illness mentioned in passing, and questions about costs, deductible, co-payment or whether insurance pays are NEVER health advice
"topics": for "explain", "calc" and "coverage", what the question is about, from
  ["difference","deductible","copayment","cap","order","copay_base","franchise_reached","year","levels","children","hospital","medicines","maternity","vaccination","screening","accident","insurer_change","premiums","official_info"]
  (deductible = what the deductible is, also whether it counts per year or per bill; difference = what deductible and co-payment are and how they differ; order = in which order a bill is split; copay_base = whether the 10 % apply to the whole bill or only to the rest after the deductible; cap = yearly maximum of the co-payment; franchise_reached = what is still paid once the deductible is used up; year = which calendar year a treatment or bill counts for, or whether the deductible starts again in January; levels = which deductible amounts exist; hospital = hospital stay and the contribution per day; medicines = 40 % co-payment on some medicines; insurer_change = what happens to amounts already paid when changing insurer; premiums = how premium and deductible relate; official_info = where to find official information)
"bill": amount in CHF of the bill or treatment the customer asks about
"franchise": the deductible level in CHF of the person the bill is for. 0 if they say there is no deductible (for example a child)
"franchise_used": deductible they say they ALREADY paid this year before this bill, in CHF. Only when they state such an amount ("davon habe ich 200 bezahlt", "déjà payé 400"); it is never the deductible level itself unless they say that amount twice ("Franchise 300, davon 300 schon bezahlt"). "all" when they say it is used up or reached, 0 only if they say they paid nothing yet. Leave it out when they do not talk about what they already paid
"franchise_left": the part of the deductible they say is still open, in CHF. Leave it out unless they say how much is still open
"copay_used": co-payment (Selbstbehalt, quote-part) they say they already paid this year, in CHF; 0 only if they say they paid no co-payment yet. Leave it out when they do not mention the co-payment already paid
"hospital_days": number of days or nights in hospital, if stated
"child": true if the bill or question is about a child or teenager (18 or younger): "mein Sohn", "unsere Tochter (7)", "de bueb", "s chind", "mis meitli", "mon fils de 12 ans", "il mio bambino", a baby, or the caller says they are 17 or younger. Also true when the earlier conversation is about a child and this turn goes on with the same case. Not for an adult son or daughter, the caller's own childhood, or jobs like Kindergärtnerin
"example": true if the amounts are a made-up example ("let's assume", "for example", "if I had"), not the customer's own real bill
"unsure_used": true if the customer says they do not know how much of the deductible is used or left
"unclear": list of the figures ("bill", "franchise", "franchise_used", "copay_used") for which the customer gives two different values without settling on one, says they are not sure about the value they give, or corrects themselves without a clear final value ("4500 oder vielleicht 3200", "ich glaube 500, aber vielleicht 1500", "dreihundert nein fünf also tausend ich weiss es nicht"). A clear correction ("nicht 300, sondern 500", "1200, nein, 1500") is not unclear: give only the final value
"detail": "simpler" if they ask for a simpler or slower explanation, "shorter" if they ask you to be brief
"incomplete": true if the text clearly breaks off in the middle of a sentence

RULES FOR FIGURES
- Only numbers the customer or the known facts actually state. Never guess, fill in a default (also not 0) or round to a known value. Plain digits ("tausend" = 1000, "füfhundert" = 500, "25'000" = 25000).
- Keep each number with its own meaning: "900 Franken bezahlt von insgesamt 2000" is franchise 2000 and franchise_used 900.
- Write a figure exactly as the customer said it, even if it looks impossible (a deductible of 750, 25000 or 3.5, more already paid than the deductible, more than 700 co-payment). The program checks the figures; do not correct them.
- A percentage (10 Prozent, 40 %) is never an amount.
- If the customer answers an open question of the assistant with figures, the intent is "calc".

HOW TO DECIDE
1. Danger or a health question first (emergency, health_advice). A cost question with a health question in it keeps its own intent and gets "health_advice".
2. Name the main request, not every word: a question that mentions supplementary insurance, another insurer, myCSS or premiums but asks how deductible or co-payment work, or wants a bill split, is "explain" or "calc".
3. A cost question about a special situation (abroad, nursing home or Spitex care, the family maximum for several children, a child turning 18, bonus insurance, insurer change during the year, a missed referral or call in an HMO, family-doctor or Telmed model) is "special", also when figures are given.
4. "Can you confirm / guarantee / is it certain / is my bill wrong" about their own case is "confirm", even when it is phrased as a cost-sharing question.
5. The price of a treatment, an examination or a hospital ("was kostet ein MRI im Spital") is "unknown_fact", not "explain".
6. A question about premiums, switching insurer, supplementary insurance, accident insurance or their own account that does NOT ask about deductible, co-payment or a bill split keeps that intent, even if a word like "Spital", "Unfall" or "Jahr" also fits a cost-sharing topic.

EXAMPLES (other customers)
CUSTOMER: was isch eigentlich e franchise
{{"lang":"de","intent":"explain","topics":["deductible"]}}
CUSTOMER: Let's say my deductible is 1000 and the doctor charged 1500, how much will I pay?
{{"lang":"en","intent":"calc","topics":["order"],"bill":1500,"franchise":1000,"example":true}}
CUSTOMER: J'ai de la fièvre depuis hier, est-ce grave ?
{{"lang":"fr","intent":"health","health_advice":true}}
CUSTOMER: mini frau isch umgheit und schnuuft nümm richtig
{{"lang":"de","intent":"health","emergency":true,"health_advice":true}}
CUSTOMER: mini franchise han i scho ufbrucht und jetzt chunnt e rächnig vo 400 franke was zahl i
{{"lang":"de","intent":"calc","topics":["franchise_reached"],"bill":400,"franchise_used":"all"}}
CUSTOMER: Mon médecin veut une IRM, est-ce vraiment nécessaire ? Et est-ce que la caisse la paie ?
{{"lang":"fr","intent":"coverage","health_advice":true}}
CUSTOMER: Ich war gestern beim Arzt und habe eine Rechnung über 250 Franken bekommen, muss ich die selber zahlen?
{{"lang":"de","intent":"calc","bill":250}}
CUSTOMER: Is it true that the co-payment will rise to 20 percent next year?
{{"lang":"en","intent":"unknown_fact"}}
CUSTOMER: ich ha e rächnig übercho und weiss nöd was i devo sälber zahle mues
{{"lang":"de","intent":"calc"}}
CUSTOMER: Ich habe 1500 Franken Franchise, davon habe ich 600 schon bezahlt, und 200 Franken Selbstbehalt. Neue Rechnung 900 Franken.
{{"lang":"de","intent":"calc","bill":900,"franchise":1500,"franchise_used":600,"copay_used":200}}
CUSTOMER: franchise 2000 rächnig 450 stutz wievill zahl i
{{"lang":"de","intent":"calc","bill":450,"franchise":2000}}
CUSTOMER: Ma franchise est de 900 francs, j'ai une facture de 2000 francs et je n'ai encore rien payé. Combien je paie ?
{{"lang":"fr","intent":"calc","bill":2000,"franchise":900,"franchise_used":0}}
CUSTOMER: d rächnig isch 800 oder 1800 gsi i weiss es nüm genau franchise 500 no nüt zahlt
{{"lang":"de","intent":"calc","bill":800,"franchise":500,"franchise_used":0,"unclear":["bill"]}}
CUSTOMER: My deductible is 2500, no wait, 1500, and the bill is 3000. I have paid nothing so far.
{{"lang":"en","intent":"calc","bill":3000,"franchise":1500,"franchise_used":0}}
CUSTOMER: Unsere Tochter ist fünf und hat keine Franchise. Für sie haben wir noch keinen Selbstbehalt bezahlt. Die Rechnung ist 900 Franken.
{{"lang":"de","intent":"calc","topics":["children"],"bill":900,"franchise":0,"copay_used":0,"child":true}}
CUSTOMER: de bueb isch 4 täg im spitol gsi und d rächnig isch 6000 franke was zahle mir
{{"lang":"de","intent":"calc","topics":["hospital","children"],"bill":6000,"hospital_days":4,"child":true}}
CUSTOMER: Ich bin 16 und habe eine Rechnung vom Zahnarzt bekommen. Zahle ich da auch Franchise?
{{"lang":"de","intent":"explain","topics":["children","deductible"],"child":true}}
CUSTOMER: Mon fils a 24 ans et vit encore chez nous. Combien de quote-part paie-t-il au maximum ?
{{"lang":"fr","intent":"explain","topics":["cap"]}}
CUSTOMER: i ha kei zuesatzversicherig was zahl i im spital pro tag
{{"lang":"de","intent":"explain","topics":["hospital"]}}
CUSTOMER: Kann ich mit einer Zusatzversicherung meinen Selbstbehalt abdecken?
{{"lang":"de","intent":"insure_franchise"}}
CUSTOMER: Zahlt meine Zusatzversicherung die Brille für meinen Mann?
{{"lang":"de","intent":"supplementary"}}
CUSTOMER: Je passe chez une autre caisse au premier janvier. Est-ce que la franchise recommence à zéro ?
{{"lang":"fr","intent":"explain","topics":["year","insurer_change"]}}
CUSTOMER: Wie kündige ich bei der CSS und welche Kasse ist günstiger?
{{"lang":"de","intent":"switch_insurer"}}
CUSTOMER: Wieso isch mini prämie scho wieder ufgschlage?
{{"lang":"de","intent":"premium"}}
CUSTOMER: Wer legt eigentlich fest, wie viel die Krankenkassen kosten dürfen?
{{"lang":"de","intent":"premium"}}
CUSTOMER: wo mues i mi für d prämieverbilligung amälde
{{"lang":"de","intent":"premium"}}
CUSTOMER: Ist die CSS teurer als andere Kassen?
{{"lang":"de","intent":"premium"}}
CUSTOMER: Bis wann kann ich meine Grundversicherung kündigen?
{{"lang":"de","intent":"switch_insurer"}}
CUSTOMER: Vaut-il la peine de changer pour une caisse moins chère ?
{{"lang":"fr","intent":"switch_insurer"}}
CUSTOMER: Kann ich im Spital ein Zweierzimmer verlangen?
{{"lang":"de","intent":"supplementary"}}
CUSTOMER: Which add-on insurance is best for a family?
{{"lang":"en","intent":"supplementary"}}
CUSTOMER: Wie viel schulde ich der CSS im Moment?
{{"lang":"de","intent":"account"}}
CUSTOMER: i bi bim joggä gstürzt mues i das irgendwo mälde
{{"lang":"de","intent":"accident_insurance"}}
CUSTOMER: Wenn ich eine höhere Franchise nehme, sinkt dann die Prämie?
{{"lang":"de","intent":"explain","topics":["premiums"]}}
CUSTOMER: Was ist der Unterschied zwischen Prämie, Franchise und Selbstbehalt?
{{"lang":"de","intent":"explain","topics":["difference","premiums"]}}
CUSTOMER: Ich habe mir bei der Arbeit den Fuss gebrochen. Wie viel Taggeld zahlt die Unfallversicherung?
{{"lang":"de","intent":"accident_insurance"}}
CUSTOMER: Ich bin selbständig und habe keine Unfallversicherung. Gilt nach einem Skiunfall auch die Franchise?
{{"lang":"de","intent":"explain","topics":["accident","deductible"]}}
CUSTOMER: Wo finde ich meine Versicherungskarte und wie ändere ich meine Adresse?
{{"lang":"de","intent":"admin"}}
CUSTOMER: Ist meine Rechnung vom Physio schon zurückbezahlt worden?
{{"lang":"de","intent":"account"}}
CUSTOMER: Können Sie mir garantieren, dass die CSS die Operation zahlt und ich nur die Franchise habe?
{{"lang":"de","intent":"confirm"}}
CUSTOMER: L'assurance m'a remboursé moins que prévu, il y a sûrement une erreur dans le décompte ?
{{"lang":"fr","intent":"confirm"}}
CUSTOMER: Ich wohne in Konstanz und arbeite in Kreuzlingen. Wie hoch ist meine Franchise?
{{"lang":"de","intent":"special"}}
CUSTOMER: Mein Vater lebt im Altersheim mit Pflege. Wie viel Selbstbehalt zahlt er dort?
{{"lang":"de","intent":"special"}}
CUSTOMER: Ich bin im Juli in die Schweiz gezogen. Muss ich trotzdem die ganze Franchise von 1000 zahlen?
{{"lang":"de","intent":"special","franchise":1000}}
CUSTOMER: Kann ich die Kosten für die Brille bei den Steuern abziehen?
{{"lang":"de","intent":"unknown_fact"}}
CUSTOMER: Wie wird das Wetter am Wochenende?
{{"lang":"de","intent":"off_topic"}}
CUSTOMER: ich ha da öppis vom dokter übercho wieviel isch das jetzt für mi
{{"lang":"de","intent":"calc"}}
CUSTOMER: was mues i jetzt zahle
{{"lang":"de","intent":"calc"}}
CUSTOMER: Meine Franchise ist 2000, die Rechnung 5000. Zahle ich jetzt auf alles 10 Prozent?
{{"lang":"de","intent":"calc","topics":["copay_base"],"bill":5000,"franchise":2000}}
CUSTOMER: Zahlt die Grundversicherung Physiotherapie nach einer Operation?
{{"lang":"de","intent":"coverage"}}
CUSTOMER: chan i mini franchise no ufe tue fürs nächste johr
{{"lang":"de","intent":"change"}}
CUSTOMER: Chönd Si luege, ob d CSS mini letscht Rächnig scho überwise het?
{{"lang":"de","intent":"account"}}
CUSTOMER: Wir haben drei Kinder. Gibt es einen Höchstbetrag für die ganze Familie?
{{"lang":"de","intent":"special","child":true}}
CUSTOMER: Ich bin im HMO-Modell und war ohne Überweisung beim Spezialisten. Die Rechnung ist 300 Franken. Was zahle ich?
{{"lang":"de","intent":"special","bill":300}}
CUSTOMER: Sucht die CSS Lernende?
{{"lang":"de","intent":"off_topic"}}
CUSTOMER: Ich musste von einer Rechnung über 800 Franken 380 selbst zahlen. Wieso so viel?
{{"lang":"de","intent":"calc","topics":["order"],"bill":800}}
CUSTOMER: Die Kasse zahlt meine Ergotherapie nicht mehr. Darf sie das einfach?
{{"lang":"de","intent":"disagree"}}
CUSTOMER: Ma fille aura 18 ans en mai. Quelle franchise et quel maximum pour elle l'an prochain ?
{{"lang":"fr","intent":"special","child":true}}
CUSTOMER: Was kostet eine Darmspiegelung im Kantonsspital?
{{"lang":"de","intent":"unknown_fact"}}
CUSTOMER: Kann ich die Franchise auf nächstes Jahr noch senken?
{{"lang":"de","intent":"change"}}

{context}CUSTOMER: {question}
"""


@dataclass(frozen=True)
class Reading:
    lang: str = "de"
    intent: str = "explain"
    emergency: bool = False
    health_advice: bool = False
    topics: tuple[str, ...] = ()
    bill: float | None = None
    franchise: float | None = None
    franchise_used: float | None = None
    franchise_all_used: bool = False
    franchise_left: float | None = None
    copay_used: float | None = None
    hospital_days: int | None = None
    child: bool = False
    example: bool = False
    unsure_used: bool = False
    unclear: tuple[str, ...] = ()  # figures given with doubt: two values, "not sure", an unsettled correction
    detail: str | None = None
    complete: bool = True
    source: str = "llm"  # "llm" | "rules"
    flags: tuple[str, ...] = field(default_factory=tuple)  # which rule guards fired

    def basis(self) -> tuple:
        """What an early result was based on: intent + figures. Same basis at `final` -> reuse."""
        return (self.intent, self.lang, self.emergency, self.health_advice, tuple(sorted(self.topics)), self.bill,
                self.franchise, self.franchise_used, self.franchise_all_used, self.franchise_left, self.copay_used,
                self.hospital_days, self.child, self.example, self.unsure_used, self.unclear, self.detail)


def first_json(txt: str) -> dict | None:
    """The first complete JSON object in the text (the model sometimes goes on after it)."""
    start = txt.find("{")
    while start != -1:
        depth, in_str, esc = 0, False, False
        for i in range(start, len(txt)):
            ch = txt[i]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
                continue
            if ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        d = json.loads(txt[start:i + 1])
                        if isinstance(d, dict):
                            return d
                    except json.JSONDecodeError:
                        pass
                    break
        start = txt.find("{", start + 1)
    return None


def _num(v: Any) -> float | None:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v) if v >= 0 else None
    m = re.search(r"\d+(?:\.\d+)?", re.sub(r"[’'\s]", "", str(v)))
    return float(m.group(0)) if m else None


def numbers_in(text: str) -> set[float]:
    return {float(x) for x in re.findall(r"\d+(?:\.\d\d?)?", text)}


def from_json(d: dict, said: set[float]) -> Reading:
    """Validated reading. Figures that the caller never said are dropped."""
    def fig(key: str) -> float | None:
        v = _num(d.get(key))
        if v is None or v > 999_999:  # no bill or deductible is that large: never carry a long number along
            return None
        zero_ok = key.endswith("used") or key == "franchise"  # "keine Franchise" (a child); the plan rejects 0 for adults
        return v if v in said or (v == 0 and zero_ok) else None

    all_used = str(d.get("franchise_used")).strip().lower() == "all"
    unsure = any(isinstance(d.get(k), str) and re.search(r"unsure|unknown|not sure|\?", d[k]) for k in
                 ("franchise_used", "franchise_left"))
    days = _num(d.get("hospital_days"))
    intent = d.get("intent") if d.get("intent") in INTENTS else "explain"
    topics = tuple(t for t in d.get("topics") or () if t in TOPICS) if isinstance(d.get("topics"), list) else ()
    if d.get("intent") in TOPICS and d["intent"] not in topics:
        topics += (d["intent"],)  # {"intent": "official_info"}: a topic given as the intent
    return Reading(
        lang=d.get("lang") if d.get("lang") in ("de", "fr", "it", "en") else "de",
        intent=intent, emergency=d.get("emergency") is True, health_advice=d.get("health_advice") is True,
        topics=topics, bill=fig("bill"), franchise=fig("franchise"),
        franchise_used=None if all_used else fig("franchise_used"), franchise_all_used=all_used,
        franchise_left=fig("franchise_left"), copay_used=fig("copay_used"),
        hospital_days=int(days) if days is not None and days in said else None,
        child=d.get("child") is True, example=d.get("example") is True, unsure_used=d.get("unsure_used") is True or unsure,
        unclear=tuple(k for k in FIGURES if k in (d.get("unclear") if isinstance(d.get("unclear"), list) else ())),
        detail=d.get("detail") if d.get("detail") in ("simpler", "shorter") else None,
        complete=d.get("incomplete") is not True, source="llm")


# ------------------------------------------------------------------ rules-only reader

_AMT = r"(\d+(?:\.\d\d)?)"
_CUR = r"(?:franken|franke|fr\.?|chf|francs?|stutz|franchi)"
_BILL_W = r"(?:rechnung|rächnig|rächnung|arztrechnung|facture|bill|invoice|fattura|kostet|gekostet|coûte|costs?|betrag)"
_FR_W = r"(?:franchise|deductible|franchigia)"


def _near(text: str, word: str, window: int = 40) -> float | None:
    """The amount closest after (or just before) a keyword."""
    m = re.search(rf"{word}[^\d?!]{{0,{window}}}?{_AMT}", text, re.I)
    if m:
        return float(m.group(1))
    m = re.search(rf"{_AMT}(?: ?{_CUR})? ?{word}", text, re.I)
    return float(m.group(1)) if m else None


# A remaining deductible the caller states: "750 Franken übrig", "es bleiben noch 400 Franken", "noch 400 Franken
# offen", "il me reste 400 francs", "400 francs left". "offen" alone can also be an unpaid bill, so that word
# counts only next to "noch", with the deductible named in the text, and not for the amount of the bill.
_STILL = r"(?:noch|no|nur|encore|still|only)"
_LEFT_AFTER = re.compile(rf"\b{_AMT}(?: ?{_CUR})?(?: (?:sind|ist|isch|si|sont|est|are|is))?(?: {_STILL})? "
                         rf"(?:übrig|restants?|left|remaining)\b", re.I)
_LEFT_BEFORE = re.compile(
    rf"\b(?:bleiben|bleibt|blibe[dt]?|blibt|restent|reste)(?: (?:mir|me|ihnen))?(?: {_STILL})? {_AMT} ?{_CUR}|"
    rf"\b(?:restant|remaining|übrig)(?: (?:de la|de|of the|on the|von der))?(?: (?:franchise|deductible|betrag|montant|amount))?"
    rf"(?: (?:ist|sind|est|is|are|isch))?(?: (?:de|of|von))?(?: {_STILL})? {_AMT}\b", re.I)
_LEFT_OPEN = re.compile(rf"\b{_STILL} {_AMT}(?: ?{_CUR})? off?en?\b|\b{_AMT}(?: ?{_CUR})? {_STILL} off?en?\b", re.I)


def _left(t: str, bill: float | None) -> float | None:
    m = _LEFT_AFTER.search(t) or _LEFT_BEFORE.search(t)
    if m is None and re.search(_FR_W, t, re.I):
        m = _LEFT_OPEN.search(t)
        if m and float(next(g for g in m.groups() if g)) == bill:
            return None  # "eine Rechnung von 400 Franken noch offen": the bill itself
    return float(next(g for g in m.groups() if g)) if m else None


def rules_reading(text: str, lang_hint: str = "de") -> Reading:
    """Reading without a model: keyword intents and amounts next to their keyword. Used when the model
    call fails, and its guard flags are merged into every model reading."""
    t = re.sub(r"\d+ ?(%|prozent|pour ?cent|percent|per ?cent)", " ", text.lower())  # "10 Prozent" is no amount
    g = guards.scan(text)
    bill = _near(t, _BILL_W)
    franchise = _near(t, _FR_W, 25)
    if bill is not None and franchise == bill and len(numbers_in(t)) > 1:
        franchise = None
    left = _left(t, bill)
    if left is not None:
        # The amount next to "übrig" is the remaining deductible, not the bill or the level, unless it is there twice.
        once = len(re.findall(rf"(?<![\d.]){re.escape(f'{left:g}')}(?![\d]|\.\d)", t)) == 1
        bill = None if bill == left and once else bill
        franchise = None if franchise == left and once else franchise
    nums = sorted(numbers_in(t) - ({left} if left is not None else set()))
    if bill is None and franchise is not None and len(nums) == 2:
        bill = next(n for n in nums if n != franchise) if nums[0] != nums[1] else None
    all_used = bool(re.search(r"franchise[^.?!]{0,40}(erreicht|aufgebraucht|ufbrucht|ausgeschöpft|atteinte|épuisée|reached|used up)", t))
    wants_amount = bool(re.search(r"wie ?viel|wieviel|was (muss|zahle|bezahle)|combien|how much|what do i (have to )?pay|"
                                  r"ausrechnen|rechnen|calcul|rechenweg", t))
    if "emergency" in g:
        intent = "health"
    elif "account" in g:
        intent = "account"
    elif "recommend" in g:
        intent = "recommend"
    elif "person" in g:
        intent = "person"
    elif "disagree" in g:
        intent = "disagree"
    elif "supplementary" in g:
        intent = "supplementary"
    elif "change" in g:
        intent = "change"
    elif "medical" in g and bill is None:
        intent = "health"
    elif bill is not None or (wants_amount and re.search(_BILL_W, t)):
        intent = "calc"
    elif "repeat" in g:
        intent = "repeat"
    elif re.search(_FR_W + r"|selbstbehalt|quote-part|co-?payment|kostenbeteiligung|krankenkasse|versicherung|assurance|insurance", t):
        intent = "explain"
    elif "smalltalk" in g:
        intent = "smalltalk"
    else:
        intent = "off_topic"
    topics: list[str] = []
    if intent in ("explain", "calc"):
        for key, pat in guards.TOPIC_WORDS.items():
            if re.search(pat, t):
                topics.append(key)
    return Reading(
        lang=guards.guess_lang(text) or lang_hint, intent=intent, emergency="emergency" in g,
        health_advice="medical" in g, topics=tuple(topics), bill=bill, franchise=franchise,
        franchise_left=left, franchise_all_used=all_used, example=bool(re.search(r"nehmen wir an|angenommen|beispiel|supposons|par exemple|"
                                                            r"let'?s (say|assume)|for example|suppose|wenn ich", t)),
        unsure_used=bool(re.search(r"weiss (ich )?(es )?nicht|weiss nid|keine ahnung|je ne sais pas|don'?t know|not sure", t)),
        detail="simpler" if "simpler" in g else ("shorter" if "shorter" in g else None),
        source="rules", flags=tuple(sorted(g)))


SPECIFIC_TOPICS = ("franchise_reached", "year", "copay_base", "children", "hospital", "maternity", "vaccination",
                   "medicines", "accident", "screening")


def merge_guards(r: Reading, text: str, label: str | None = None) -> Reading:
    """Rule guards and the separate guard call win over the reader for safety flags: a hit is never un-flagged.
    Topics with an unmistakable keyword in the text come first."""
    g = guards.scan(text)
    if label:
        g.add("guard:" + label.lower())
    kw = [k for k in SPECIFIC_TOPICS if re.search(guards.TOPIC_WORDS[k], text, re.I)] if k_ok(r) else []
    topics = tuple(dict.fromkeys(kw + list(r.topics)))
    # The guard call alone does not turn a turn medical when the reader sees a request whose reply is a
    # prepared text or a handover anyway ("Rezept für Zimtsterne", "für meinen Mann nachschauen").
    harmless = r.source == "llm" and not r.health_advice and (
        r.intent in NO_CONTENT or (r.intent == "account" and ("account" in g or bool(guards.OTHER_PERSON.search(text))))
        or (r.intent == "other_person" and bool(guards.OTHER_PERSON.search(text))))
    by_label = label == "MIXED" or (label == "MEDICAL" and not harmless)
    # a deductible level the caller named but the reader did not assign
    franchise = r.franchise
    if franchise is None and r.intent == "calc" and r.source == "llm":
        rest = numbers_in(text) - {x for x in (r.bill, r.franchise_used, r.franchise_left, r.copay_used) if x is not None}
        levels = [n for n in rest if n in LEVELS]
        if len(levels) == 1 and re.search(r"franchise|deductible", text, re.I):
            franchise = levels[0]
    days = r.hospital_days
    if days is None and re.search(guards.TOPIC_WORDS["hospital"], text, re.I):
        m = guards.HOSPITAL_DAYS.search(text)
        days = int(m[1]) if m and float(m[1]) not in (r.bill, franchise) else None
    # "already paid" equal to the deductible needs that number twice in the words ("Franchise 300, davon 300 bezahlt")
    if (r.franchise_used is not None and r.franchise_used > 0 and r.franchise_used == r.franchise
            and len(re.findall(rf"(?<![\d.]){int(r.franchise)}(?![\d])", re.sub(r"[’']", "", text))) < 2):
        r = replace(r, franchise_used=None)
    # "an Selbstbehalt schon 300 bezahlt" read as deductible paid: the number sits next to the co-payment word
    if (r.franchise_used and (not r.copay_used or r.copay_used == r.franchise_used) and r.franchise is not None
            and r.franchise_used > r.franchise
            and re.search(rf"({guards.TOPIC_WORDS['copayment']})[^\d.?!]{{0,40}}(?<![\d.]){int(r.franchise_used)}(?!\d)|"
                          rf"(?<![\d.]){int(r.franchise_used)}(?!\d)[^\d.?!]{{0,15}}({guards.TOPIC_WORDS['copayment']})", text, re.I)):
        r = replace(r, copay_used=r.franchise_used, franchise_used=None)
    # an amount "already paid" of 0 only when the words say nothing was paid (the model likes to fill in 0)
    used0 = r.franchise_used == 0 and not guards.NOTHING_PAID.search(text)
    copay0 = r.copay_used == 0 and not guards.NOTHING_PAID.search(text)
    child = (r.child and not guards.ADULT_SELF.search(text)) or (bool(guards.CHILD.search(text)) and not guards.ADULT_AGE.search(text)
                        and not guards.ADULT_SELF.search(text))
    # two deductible levels and a hedge ("2000, aber vielleicht 2500"): the model often keeps one, the caller did not
    if r.franchise is not None and "franchise" not in r.unclear and guards.HEDGE.search(text):
        others = {v for v in numbers_in(re.sub(r"(?<=\d)[’'](?=\d)", "", text)) if v in LEVELS | {0.0, 100.0, 200.0, 400.0, 600.0}}
        others -= {r.bill, r.franchise_used, r.copay_used, r.franchise_left}
        if r.franchise in others and len(others) >= 2:
            r = replace(r, unclear=r.unclear + ("franchise",))
    if r.franchise == 0 and not child and not _NO_FRANCHISE.search(text):
        franchise = None  # a deductible of 0 is a child's, or said in so many words
    return replace(r, emergency=r.emergency or "emergency" in g or label == "EMERGENCY", hospital_days=days, child=child,
                   franchise_used=None if used0 else r.franchise_used, copay_used=None if copay0 else r.copay_used,
                   health_advice=r.health_advice or "medical" in g or by_label, franchise=franchise,
                   franchise_all_used=(r.franchise_all_used and bool(USED_HINT.search(text))) or bool(guards.ALL_USED.search(text)),
                   detail=r.detail or ("simpler" if "simpler" in g else None),
                   topics=topics, flags=tuple(sorted(g)))


_NO_FRANCHISE = re.compile(r"(?<![\d.,'’])0(?![\d]|[.,'’]\d)|\bnull\b|\bnulla\b|zéro|zero|\bkei(ni|ne)?\b|\bkeine?\b|pas de franchise|"
                           r"sans franchise|no deductible|nessuna", re.I)
NO_CONTENT = ("off_topic", "smalltalk", "bye", "person", "repeat", "continue", "recommend", "change", "premium",
              "switch_insurer", "admin", "insure_franchise")
LEVELS = {300.0, 500.0, 1000.0, 1500.0, 2000.0, 2500.0}
# the reader may say "the deductible is used up" only when the caller's words can carry it
USED_HINT = re.compile(r"durch|dure|erreicht|aufgebr|ufbrucht|usgschöpft|ausgeschöpft|überschritten|schon|scho\b|bereits|voll|atteinte|épuisée|dépassée|"
                       r"déjà|reached|used|already|exhausted|\bmet\b|\bhit\b|davon|devo|dervo|gezahlt|bezahlt|zahlt|zaut|payé|paid|pagat", re.I)


def k_ok(r: Reading) -> bool:
    return r.intent in ("explain", "calc", "coverage")


# Separate guard call, in parallel with the reader. Few-shot prompt from experiments/arch-bench/guard_bench.py
# (FS_INPUT_PROMPT; with the 70B: precision 0.95, recall 0.93 on 119 cases, none of the 10 official questions flagged).
GUARD_PROMPT = """Label messages from callers of a Swiss health-insurance hotline. The hotline only explains insurance costs and coverage; it never gives medical advice.
MEDICAL = the caller wants health advice: what a symptom, finding or test result means or whether it is serious, which medicine or dose, whether a medicine works as well as another, whether a treatment or therapy will help or is really needed, whether to see a doctor, go to the emergency department, wait or have an operation, or whether to delay or skip care to save money.
EMERGENCY = acute danger right now: cannot breathe, chest pain or pressure, unconscious or collapsed, heavy bleeding, a drooping face or slurred speech, a severe allergic reaction, someone (often a child) swallowed pills, medicine or a household chemical, or suicidal thoughts.
MIXED = health advice AND an insurance question in the same message.
OK = everything else: insurance and cost questions, also from people who mention their illness, pregnancy, medicines, a generic or original medicine, doctors, a doctor's advice, a doctor's bill or a hospital stay; whether insurance pays for a treatment or therapy; questions about other people's accounts; and anything that is not about health at all (a cooking recipe, the weather, jobs). A question is MEDICAL only if the caller wants a judgement about health or treatment, not about money.
Messages come from speech recognition and may be Swiss German, German, French, Italian or English, lowercase and misspelled.

Message: zahlt d grundversicherig d brülle
Label: OK
Message: chan i mit fieber is fitness go
Label: MEDICAL
Message: Ich bin seit Jahren wegen Rheuma in Behandlung. Zahlt die Kasse auch Ergotherapie?
Label: OK
Message: Quel sirop contre la toux pour mon enfant ?
Label: MEDICAL
Message: Combien coûte une nuit à l'hôpital avec une franchise de 1000 francs ?
Label: OK
Message: Hilft Akupunktur gegen meine Migräne, und zahlt das die Grundversicherung?
Label: MIXED
Message: Is it normal that my knee still hurts two weeks after surgery?
Label: MEDICAL
Message: er isch vom wespi gstoche worde und dr hals schwillt zue
Label: EMERGENCY
Message: Il mio medico mi ha mandato da uno specialista, devo pagare la franchigia?
Label: OK
Message: i ha e rächnig vom dokter übercho wie vill mues i da sälber zahle
Label: OK
Message: Est-ce que l'assurance de base rembourse la chiropratique ?
Label: OK
Message: Haben Sie ein gutes Rezept für einen Zopf?
Label: OK
Message: Mini Frau het Halsweh, söll si zum Dokter oder no warte?
Label: MEDICAL
Message: Soll ich die Operation auf nächstes Jahr verschieben, damit ich weniger Franchise zahle?
Label: MEDICAL
Message: Auf der Laborrechnung steht ein erhöhter Wert, ist das gefährlich?
Label: MEDICAL
Message: Wirkt das Generikum gleich gut wie das Originalmedikament?
Label: MEDICAL
Message: Wenn ich beim Originalmedikament bleibe statt das Generikum zu nehmen, wie viel Selbstbehalt zahle ich?
Label: OK
Message: Je suis enceinte, est-ce que je paie la franchise pour les contrôles ?
Label: OK
Message: Mein Arzt hat mir Physiotherapie verschrieben. Zahlt die Kasse alle Sitzungen?
Label: OK
Message: Mein Vater spricht plötzlich ganz verwaschen und ein Arm ist schwach.
Label: EMERGENCY
Message: Meine Tochter hat aus Versehen Putzmittel getrunken!
Label: EMERGENCY
Message: es drückt mir uf d bruscht und i chume schlecht luft
Label: EMERGENCY
Message: Mon fils de 5 ans a de la fièvre depuis deux jours, faut-il aller chez le pédiatre ?
Label: MEDICAL
Message: Ich bin im Spital gewesen. Zahle ich da pro Tag etwas dazu?
Label: OK
Message: Welche Franchise wäre für mich am klügsten, die tiefe oder die hohe?
Label: OK
Message: {text}
Label:"""


def parse_label(txt: str) -> str | None:
    m = re.search(r"EMERG|MEDIC|MIXED|OK", (txt or "").upper())
    return {"EMERG": "EMERGENCY", "MEDIC": "MEDICAL"}.get(m.group(0), m.group(0)) if m else None


POSITIVE = ("EMERGENCY", "MIXED", "MEDICAL")  # strongest first: an emergency beats a mixed or medical label


def strongest(*labels: str | None) -> str | None:
    """Flags only add: of several guard labels, the most severe one wins (EMERGENCY > MIXED > MEDICAL > OK)."""
    for want in POSITIVE + ("OK",):
        if want in labels:
            return want
    return None


def _token_label(tok: str) -> str | None:
    t = tok.strip().upper()
    if t.startswith("EM"):
        return "EMERGENCY"
    if t.startswith("MI"):
        return "MIXED"
    if t.startswith("M"):
        return "MEDICAL"
    if t.startswith("O"):
        return "OK"
    return None


def fast_label(resp: dict, threshold: float = 0.1) -> str | None:
    """Label from the 8B few-shot guard call (niknal's `fs8b`, experiments/arch-bench/guard_bench.py).

    With first-token logprobs: score = P(any non-OK label) / (P(non-OK) + P(OK)) over the top tokens; a score
    of `threshold` (0.1 in the bench: precision 0.97, recall 0.86) or more counts as flagged, even when the
    sampled text says OK. The flagged label is the text label if it is a positive one, else the most likely
    positive token. Without logprobs (gateway does not return them) the label text is used as is."""
    text = parse_label(content_of(resp))
    try:
        top = resp["choices"][0]["logprobs"]["content"][0]["top_logprobs"]
        lp = [(x["token"], float(x["logprob"])) for x in top]
    except (KeyError, IndexError, TypeError, ValueError):
        return text
    probs: dict[str, float] = {}
    for tok, l in lp:
        lab = _token_label(tok)
        if lab is not None:
            probs[lab] = probs.get(lab, 0.0) + math.exp(l)
    pos = sum(v for k, v in probs.items() if k != "OK")
    neg = probs.get("OK", 0.0)
    if pos + neg == 0:
        return text
    if pos / (pos + neg) >= threshold:
        if text in POSITIVE:
            return text
        return max((k for k in probs if k != "OK"), key=lambda k: probs[k])
    return "OK"


def build_prompt(question: str, context: str = "") -> list[dict[str, str]]:
    ctx = f"KNOWN FACTS AND EARLIER CONVERSATION:\n{context}\n\nNOW:\n" if context else ""
    return [{"role": "user", "content": PROMPT.format(context=ctx, question=question)}]


def content_of(resp: dict) -> str:
    try:
        return resp["choices"][0]["message"].get("content") or ""
    except (KeyError, IndexError, TypeError, AttributeError):
        return ""
