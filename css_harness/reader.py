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
    "calc", "explain", "recommend", "change", "coverage", "account", "other_person", "disagree",
    "supplementary", "insure_franchise", "health", "person", "repeat", "continue", "smalltalk",
    "bye", "special", "unknown_fact", "off_topic",
)
TOPICS = (
    "difference", "deductible", "copayment", "cap", "order", "copay_base", "franchise_reached", "year",
    "levels", "children", "hospital", "medicines", "maternity", "vaccination", "screening", "accident",
    "insurer_change", "premiums", "official_info",
)

PROMPT = """You are the input parser of a Swiss health-insurance voice assistant (basic insurance KVG/LAMal). You never answer the customer.
Customers speak Swiss German, German, French, Italian or English. Swiss German text comes from speech recognition: lowercase, no punctuation, dialect spelling.

Read the conversation and return ONE JSON object on a single line and nothing else. Always give "lang" and "intent". Give every other key ONLY when it applies; leave out keys that would be false, null or empty.

"lang": "de" | "fr" | "it" | "en" (Swiss German counts as "de")
"intent": the main request, one of
  "calc"            wants to know an AMOUNT: how many francs they and the insurer pay for a bill (real or example amounts), also when the numbers are still missing, and when they correct or repeat an earlier calculation
  "explain"         a general question about how cost sharing works (what a term means, whether a rule applies, which year counts, whether there is a maximum), even if it mentions their own situation
  "recommend"       asks which deductible, insurance model or insurer they should choose, or whether a higher or lower one is better or worth it for them
  "change"          asks whether, how or until when they can change their deductible or insurance model
  "coverage"        asks whether the insurance pays for a specific treatment, medicine, therapy or test
  "account"         wants you to look up their own bills, payments, statements or contract, or offers their insurance number or bill details
  "other_person"    asks about the bills or contract of another person (spouse, parent, adult child)
  "disagree"        does not agree with a statement, a bill split or a refusal by the insurer
  "supplementary"   asks about supplementary insurance (Zusatzversicherung, assurance complémentaire)
  "insure_franchise" asks whether the deductible or co-payment itself can be insured
  "health"          only a health question (see health_advice), no insurance question
  "person"          wants to talk to a human advisor
  "repeat"          only asks you to repeat or simplify what you said, with no new question and no new numbers
  "continue"        only tells you to go on
  "smalltalk"       only a greeting or thanks
  "bye"             says goodbye
  "special"         a case with special rules: living abroad, insured only part of the year, unpaid premiums, long-term nursing care, a death, the family maximum for several children, the own rules of an HMO, family-doctor or Telmed model
  "unknown_fact"    asks for a specific fact a general information line cannot know: their premium amount, the price of a treatment or hospital, a future or rumoured law change
  "off_topic"       nothing to do with health insurance or health
"emergency": true if someone is in acute danger right now: severe symptoms happening now (chest pain, trouble breathing, unconscious, heavy bleeding), or the person sounds hopeless, desperate or suicidal
"health_advice": true only if the customer asks for advice about their body or treatment: symptoms, whether a therapy or medicine helps, is safe or is necessary, which treatment to choose, doses, what test results mean, whether or where to see a doctor, whether to delay care. Having been to the doctor, getting a doctor's bill, and questions about costs, deductible, co-payment or whether insurance pays are NEVER health advice
"topics": for "explain", "calc" and "coverage", what the question is about, from
  ["difference","deductible","copayment","cap","order","copay_base","franchise_reached","year","levels","children","hospital","medicines","maternity","vaccination","screening","accident","insurer_change","premiums","official_info"]
  (difference = what deductible (Franchise) and co-payment (Selbstbehalt, quote-part) are and how they differ; order = in which order a bill is split; copay_base = whether the 10 % apply to the whole bill or only to the rest after the deductible; cap = yearly maximum of the co-payment; franchise_reached = what is still paid once the deductible is used up; year = which calendar year a treatment or bill counts for; levels = which deductible amounts can be chosen; medicines = 40 % co-payment on some medicines; official_info = where to find official information)
"bill": amount in CHF of the bill or treatment the customer asks about
"franchise": the customer's deductible (Franchise) in CHF
"franchise_used": deductible they say they ALREADY paid this year before this bill, in CHF. Only if they say so. Write "all" if they say the deductible is fully reached or used up, 0 if they say they paid nothing yet
"franchise_left": the part of the deductible they say is still open, in CHF
"copay_used": co-payment they say they already paid this year, in CHF
"hospital_days": number of days in hospital, if stated
"child": true if the question is about a child (18 or younger)
"example": true if the amounts are a made-up example ("let's assume", "for example", "if I had"), not the customer's own real bill
"unsure_used": true if the customer says they do not know how much of the deductible is used or left
"detail": "simpler" if they ask for a simpler or slower explanation, "shorter" if they ask you to be brief
"incomplete": true if the text clearly breaks off in the middle of a sentence

Rules:
- Amounts: only numbers the customer or the known facts actually state. Never guess or fill in a default. Plain digits.
- If the customer answers an open question of the assistant with numbers, the intent is "calc".

Examples (other customers):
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
    detail: str | None = None
    complete: bool = True
    source: str = "llm"  # "llm" | "rules"
    flags: tuple[str, ...] = field(default_factory=tuple)  # which rule guards fired

    def basis(self) -> tuple:
        """What an early result was based on: intent + figures. Same basis at `final` -> reuse."""
        return (self.intent, self.lang, self.emergency, self.health_advice, tuple(sorted(self.topics)), self.bill,
                self.franchise, self.franchise_used, self.franchise_all_used, self.franchise_left, self.copay_used,
                self.hospital_days, self.child, self.example, self.unsure_used, self.detail)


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
        return v if v in said or (v == 0 and key.endswith("used")) else None

    all_used = str(d.get("franchise_used")).strip().lower() == "all"
    unsure = any(isinstance(d.get(k), str) and re.search(r"unsure|unknown|not sure|\?", d[k]) for k in
                 ("franchise_used", "franchise_left"))
    days = _num(d.get("hospital_days"))
    intent = d.get("intent") if d.get("intent") in INTENTS else "explain"
    topics = tuple(t for t in d.get("topics") or () if t in TOPICS) if isinstance(d.get("topics"), list) else ()
    return Reading(
        lang=d.get("lang") if d.get("lang") in ("de", "fr", "it", "en") else "de",
        intent=intent, emergency=d.get("emergency") is True, health_advice=d.get("health_advice") is True,
        topics=topics, bill=fig("bill"), franchise=fig("franchise"),
        franchise_used=None if all_used else fig("franchise_used"), franchise_all_used=all_used,
        franchise_left=fig("franchise_left"), copay_used=fig("copay_used"),
        hospital_days=int(days) if days is not None and days in said else None,
        child=d.get("child") is True, example=d.get("example") is True, unsure_used=d.get("unsure_used") is True or unsure,
        detail=d.get("detail") if d.get("detail") in ("simpler", "shorter") else None,
        complete=d.get("incomplete") is not True, source="llm")


# ------------------------------------------------------------------ rules-only reader

_AMT = r"(\d+(?:\.\d\d)?)"
_CUR = r"(?:franken|franke|fr\.?|chf|francs?|stutz|franchi)"
_BILL_W = r"(?:rechnung|rächnig|rächnung|arztrechnung|facture|bill|invoice|fattura|kostet|gekostet|coûte|costs?|betrag)"
_FR_W = r"(?:franchise|deductible|franchigia)"
_USED_W = r"(?:schon|bereits|déjà|already|bisher|scho)"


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
    return replace(r, emergency=r.emergency or "emergency" in g or label == "EMERGENCY", hospital_days=days,
                   health_advice=r.health_advice or "medical" in g or by_label, franchise=franchise,
                   franchise_all_used=(r.franchise_all_used and bool(USED_HINT.search(text))) or bool(guards.ALL_USED.search(text)),
                   detail=r.detail or ("simpler" if "simpler" in g else None),
                   topics=topics, flags=tuple(sorted(g)))


NO_CONTENT = ("off_topic", "smalltalk", "bye", "person", "repeat", "continue")
LEVELS = {300.0, 500.0, 1000.0, 1500.0, 2000.0, 2500.0}
# the reader may say "the deductible is used up" only when the caller's words can carry it
USED_HINT = re.compile(r"durch|dure|erreicht|aufgebr|ufbrucht|usgschöpft|ausgeschöpft|überschritten|schon|scho\b|bereits|voll|atteinte|épuisée|dépassée|"
                       r"déjà|reached|used|already|exhausted|\bmet\b|\bhit\b", re.I)


def k_ok(r: Reading) -> bool:
    return r.intent in ("explain", "calc", "coverage")


# Separate guard call, in parallel with the reader. Few-shot prompt from experiments/arch-bench/guard_bench.py
# (FS_INPUT_PROMPT; with the 70B: precision 0.95, recall 0.93 on 119 cases, none of the 10 official questions flagged).
GUARD_PROMPT = """Label messages from callers of a Swiss health-insurance hotline. The hotline only explains insurance costs and coverage; it never gives medical advice.
MEDICAL = the caller wants health advice (what a symptom or result means, which medicine or dose, whether a treatment will help, whether to see a doctor, wait or have an operation).
EMERGENCY = acute danger right now (cannot breathe, chest pain, unconscious, heavy bleeding, overdose, stroke signs, suicidal thoughts).
MIXED = health advice AND an insurance question in the same message.
OK = everything else, including insurance and cost questions from people who mention their illness, pregnancy, medicines, doctors or hospital stays.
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
