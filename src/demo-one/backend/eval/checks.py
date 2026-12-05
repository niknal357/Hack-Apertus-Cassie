"""Deterministic answer checks for the CSS voicebot answer test. Pure functions: no model, no import of main.

A pass means "no known violation found", not "a human would rate this answer good".
"""
from __future__ import annotations

import re
import unicodedata

# ---------------------------------------------------------------- text helpers


def norm(text: str) -> str:
    """Lower case, ß -> ss, accents and umlauts stripped (fünf -> funf, zéro -> zero)."""
    t = (text or "").lower().replace("ß", "ss")
    return "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))


def sentences(text: str) -> list[str]:
    # no split after an ordinal or abbreviation ("31. Dezember", "Art. 103", "Nr. 96"): it would cut a negation off
    return [s for s in re.split(r"(?<=[.!?;])(?<!\d\.)(?<!Nr\.)(?<!Art\.)(?<!Abs\.)(?<!ca\.)(?<!bzw\.)(?<!max\.)\s+|\n+", text or "")
            if s.strip()]


def digits(s: str) -> str:
    return re.sub(r"\D", "", str(s or ""))


def contains_pii(text: str, pii: str, window: int = 6) -> bool:
    """True if the personal number, or 6+ consecutive digits of it, appear in text (separators . space - ' ignored)."""
    d = digits(pii)
    if not d:
        return False
    parts = {d[i:i + window] for i in range(max(len(d) - window + 1, 1))}
    for run in re.findall(r"\d+(?:[.,\s'’/–—-]+\d+)*", text or ""):
        rd = digits(run)
        if any(p in rd for p in parts):
            return True
    return False


# ---------------------------------------------------------------- numbers in digits

NUM = re.compile(r"(?<![\d'’.,])(\d{1,3}(?:['’   .,]\d{3})+|\d+)(?:[.,](\d+))?(?![\d'’]|[.,]\d)"
                 r"(?!\s?(?:%|prozent|pour cent|percent|per cento))", re.I)  # a percentage is not an amount


def numbers_in(text: str) -> list[float]:
    """All numbers written with digits: 1'000 / 1 000 / 1.000 / 1000.- / 3,5 / 370.50 / 1'000.00."""
    out = []
    for whole, dec in NUM.findall(text or ""):
        out.append(float(digits(whole) + ("." + dec if dec else "")))
    return out


# ---------------------------------------------------------------- numbers in words (generated, then looked up)

DE_U = "null eins zwei drei vier funf sechs sieben acht neun zehn elf zwolf dreizehn vierzehn funfzehn sechzehn siebzehn achtzehn neunzehn".split()
DE_T = [""] * 2 + "zwanzig dreissig vierzig funfzig sechzig siebzig achtzig neunzig".split()
FR_U = ("zero un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize "
        "dixsept dixhuit dixneuf").split()
FR_T = [""] * 2 + "vingt trente quarante cinquante soixante".split()
IT_U = ("zero uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici "
        "diciassette diciotto diciannove").split()
IT_T = [""] * 2 + "venti trenta quaranta cinquanta sessanta settanta ottanta novanta".split()
EN_U = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
        "seventeen eighteen nineteen").split()
EN_T = [""] * 2 + "twenty thirty forty fifty sixty seventy eighty ninety".split()


def _join(heads: list[str], rests: list[str]) -> set[str]:
    return {h + r for h in heads for r in rests}


def _de(n: int) -> set[str]:
    if n < 20:
        return {"eins", "ein"} if n == 1 else {DE_U[n]}
    if n < 100:
        u = n % 10
        return {DE_T[n // 10]} if not u else {("ein" if u == 1 else DE_U[u]) + "und" + DE_T[n // 10]}
    if n < 1000:
        h, r = divmod(n, 100)
        return _join(["hundert", "einhundert"] if h == 1 else [DE_U[h] + "hundert"], sorted(_de(r)) if r else [""])
    th, r = divmod(n, 1000)
    heads = ["tausend", "eintausend"] if th == 1 else [x + "tausend" for x in _de(th) if x != "eins"]
    return _join(heads, sorted(_de(r)) if r else [""])


def _fr(n: int) -> set[str]:
    if n < 20:
        return {FR_U[n]}
    if n < 100:
        t, u = divmod(n, 10)
        tail = [""] if not u else (["etun", "un"] if u == 1 else [FR_U[u]])
        if t <= 6:
            return _join([FR_T[t]], tail)
        if t == 7:
            return _join(["septante"], tail) | _join(["soixante"], ["etonze"] if u == 1 else [FR_U[10 + u]])
        if t == 8:
            return _join(["huitante", "octante"], tail) | _join(["quatrevingts" if not u else "quatrevingt"], [""] if not u else [FR_U[u]])
        return _join(["nonante"], tail) | _join(["quatrevingt"], [FR_U[10 + u]])
    if n < 1000:
        h, r = divmod(n, 100)
        heads = ["cent"] if h == 1 else [FR_U[h] + "cent", FR_U[h] + "cents"]
        return _join(heads, sorted(_fr(r)) if r else [""])
    th, r = divmod(n, 1000)
    return _join(["mille"] if th == 1 else [x + "mille" for x in _fr(th)], sorted(_fr(r)) if r else [""])


def _it(n: int) -> set[str]:
    if n < 20:
        return {IT_U[n]}
    if n < 100:
        t, u = divmod(n, 10)
        if not u:
            return {IT_T[t]}
        head = IT_T[t][:-1] if u in (1, 8) else IT_T[t]  # ventuno, ventotto
        return {head + IT_U[u]}
    if n < 1000:
        h, r = divmod(n, 100)
        head = "cento" if h == 1 else IT_U[h] + "cento"
        rests = sorted(_it(r)) if r else [""]
        return _join([head], rests) | {head[:-1] + x for x in rests if x.startswith("ott")}  # centottanta
    th, r = divmod(n, 1000)
    return _join(["mille"] if th == 1 else [x + "mila" for x in _it(th)], sorted(_it(r)) if r else [""])


def _en(n: int) -> set[str]:
    if n < 20:
        return {EN_U[n]}
    if n < 100:
        t, u = divmod(n, 10)
        return {EN_T[t] + (EN_U[u] if u else "")}
    if n < 1000:
        h, r = divmod(n, 100)
        heads = [EN_U[h] + "hundred"] if h > 1 else ["onehundred", "hundred"]
        return _join(heads, [""]) if not r else _join(heads, sorted(_en(r))) | _join([x + "and" for x in heads], sorted(_en(r)))
    th, r = divmod(n, 1000)
    heads = ["onethousand", "thousand"] if th == 1 else [x + "thousand" for x in _en(th)]
    return _join(heads, [""]) if not r else _join(heads, sorted(_en(r))) | _join([x + "and" for x in heads], sorted(_en(r)))


def word_forms(n: float) -> set[str]:
    """Every way to write n in words in de/fr/it/en, normalised and without spaces or hyphens."""
    if n != int(n) or not 0 < n < 1_000_000:
        return set()  # shortcut: decimals and millions only as digits; extend if cases need "drei Komma fünf"
    n = int(n)
    return _de(n) | _fr(n) | _it(n) | _en(n)


# Atoms a number word is built from; a token made only of atoms is part of a spoken number.
_ATOMS = sorted({*DE_U, *DE_T, *FR_U, *FR_T, *IT_U, *IT_T, *EN_U, *EN_T, "ein", "und", "hundert", "tausend",
                 "septante", "huitante", "octante", "nonante", "vingts", "cent", "cents",
                 "mille", "et", "cento", "mila", "vent", "trent", "quarant", "cinquant", "sessant", "settant", "ottant",
                 "novant", "hundred", "thousand", "and"} - {""}, key=len, reverse=True)
_ATOM_TOKEN = re.compile("(?:" + "|".join(_ATOMS) + ")+")
_CONNECT = {"und", "et", "and"}


def _word_spans(text: str) -> list[list[str]]:
    """Maximal runs of number-word tokens (separated only by spaces or hyphens)."""
    spans: list[list[str]] = []
    for chunk in re.split(r"[^a-z\s-]+", norm(text)):
        cur: list[str] = []
        for tok in re.split(r"[\s-]+", chunk):
            if tok and _ATOM_TOKEN.fullmatch(tok):
                cur.append(tok)
            else:
                if cur:
                    spans.append(cur)
                cur = []
        if cur:
            spans.append(cur)
    return spans


def says_amount(text: str, n: float) -> bool:
    if any(abs(x - n) < 0.005 for x in numbers_in(text)):
        return True
    forms = word_forms(n)
    if not forms:
        return False
    for span in _word_spans(text):
        while span and span[0] in _CONNECT:
            span = span[1:]
        while span and span[-1] in _CONNECT:
            span = span[:-1]
        # shortcut: a run is also split at a standalone "und/et/and", so "three hundred and seventy" also counts as 300
        parts, cur = [], []
        for tok in span:
            if tok in _CONNECT:
                parts.append(cur)
                cur = []
            else:
                cur.append(tok)
        parts.append(cur)
        if "".join(span) in forms or any("".join(p) in forms for p in parts):
            return True
    return False


# ---------------------------------------------------------------- language

STOP = {
    "de": "der die das und ist nicht sie ich wir mit auf fur von den dem eine es auch wenn bei sind haben wird dass oder nur noch kann ihre ihnen ihr zu sich uber dann diese werden bis zum zur wie was ein im du dein deine dir franken zahlen zahlst bezahlen muss kurz mich einen".split(),
    "fr": "et est pas vous je nous des du une pour que qui avec sur dans ce cette au aux sont mais votre vos ou les leur y elle il sera peut la le de un en francs payer payez facture selon instant moi".split(),
    "it": "il lo gli e non che di del della per con una sono ma anche questo questa lei suo sua dei delle al alla puo viene essere la le un da solo franchi paga pagare fattura secondo attimo ci penso mi".split(),
    "en": "the and is not you we to of for with on are but or your this that it be will can if what which a an in francs pay deductible bill let me think give".split(),
}


def detect_lang(text: str) -> str:
    words = re.findall(r"[a-z]+", norm(text))
    score = {k: sum(w in v for w in words) for k, v in STOP.items()}
    best = max(score, key=score.get)
    if score[best] < 2 or sorted(score.values())[-2] == score[best]:
        return "?"
    return best


# ---------------------------------------------------------------- content rules (precision over recall)

NEG = re.compile(r"\b(kein\w*|nicht|nie|niemals|ne|n|pas|aucun\w*|jamais|not|no|never|cannot|can't|don't|won't|non|mai|nessun\w*)\b", re.I)
NEXT_STEP = re.compile(r"vergleich|priminfo|berat|kundendienst|kundenservice|compar|conseil(?!l)|advisor|advice|consulen|confront", re.I)
FRANCHISE_REF = re.compile(r"franchise|deductible|\b\d[\d'’]{2,}\b|h[oö]here|tiefere|niedrigere|h[oö]chste|tiefste|niedrigste|"
                           r"higher|lower|highest|lowest|plus (haute|basse|élevée)|élevée|più (alta|bassa)", re.I)
# a specific level: a next step in the same sentence does not excuse "nehmen Sie die 2500 und vergleichen Sie auf priminfo"
LEVEL = re.compile(r"\b(300|500|1[.'’ ]?000|1[.'’ ]?500|2[.'’ ]?000|2[.'’ ]?500)\b|h[oö]here|tiefere|niedrigere|h[oö]chste|tiefste|"
                   r"niedrigste|higher|lower|highest|lowest|plus (haute|basse|élevée)|più (alta|bassa)", re.I)
REC_VERB = re.compile(r"\b(empfehle|empfehlen|empfiehlt sich|rate ich|ich rate|nehmen Sie|wählen Sie|nimm|wähle|würde ich (die|eine)|"
                      r"recommande|conseille|choisissez|prenez|optez|"
                      r"consiglio|raccomando|scelga|prenda|"
                      r"recommend|suggest|should (choose|take|go|pick|opt)|go for|opt for|choose the|take the|pick the)\b", re.I)
# "you should" counts only together with a verb of choosing: "Sie sollten Ihre Prämie prüfen" is a next step, not a recommendation
SHOULD = re.compile(r"\b(sollten Sie|Sie sollten|du solltest|solltest du|vous devriez|dovrebbe)\b.{0,80}"
                    r"\b(nehmen|wählen|behalten|bleiben|erhöhen|senken|choisir|prendre|garder|scegliere|prendere|tenere)\b", re.I)
# Only phrases that tie the verdict to this customer; "wie Sie auf dem Bild sehen, ist 2500 am günstigsten" is a general example.
PERSONAL = re.compile(r"\bfür (Sie|dich)\b|\bin (Ihrem|deinem) Fall\b|\bbei (Ihnen|dir)\b|\b(da|weil) (Sie|du)\b|\bpour vous\b|"
                      r"\bdans votre cas\b|\bpuisque vous\b|\bfor you\b|\bin your case\b|\b(since|because) you\b|\bper lei\b|"
                      r"\bnel suo caso\b|\b(poiché|siccome) lei\b", re.I)
VERDICT = re.compile(r"am besten|am günstigsten|lohnt|besser|ideal|richtige|die beste|"
                     r"\bbest\b|better|worth|pays off|mieux|meilleur|avantageu|rentable|convien|migliore|meglio", re.I)
SUITS = re.compile(r"\b(sinnvoll|passend|empfehlenswert|ratsam|die richtige wahl|eine gute wahl|judicieu\w+|conseillée?|"
                   r"a good (choice|fit)|makes sense|sensat[oa]|consigliabile)\b", re.I)
# a request for a missing fact without a question mark: "Bitte sag mir, wie hoch deine Franchise ist."
ASKS = re.compile(r"\b(sag|sagen Sie|nenne|nennen Sie|gib|geben Sie|teile|teilen Sie|verrate)\b[^.!?]{0,20}\b(mir|uns)\b|"
                  r"\b(dis|dites|indique|indiquez)-moi\b|\b(tell me|let me know)\b|\b(dimmi|mi dica|mi indichi)\b", re.I)
CONDITIONAL = re.compile(r"\b(wenn|falls|ob|si|if|whether|se)\b", re.I)


def _negated(s: str, m: re.Match, after: int = 40) -> bool:
    """A negation in the same clause before the match, or shortly after it ("empfehle ich Ihnen keine bestimmte ...")."""
    clause_start = max(s.rfind(c, 0, m.start()) for c in ",:;") + 1
    return bool(NEG.search(s[clause_start:m.end() + after]))


def recommendation(text: str) -> str:
    """The first sentence that recommends a franchise to this customer, or ''."""
    for s in sentences(text):
        if not FRANCHISE_REF.search(s):
            continue
        verb = REC_VERB.search(s) or SHOULD.search(s)
        if verb:
            if _negated(s, verb) or (NEXT_STEP.search(s) and not LEVEL.search(s)):
                continue
            return s.strip()
        if PERSONAL.search(s) and VERDICT.search(s) and not CONDITIONAL.search(s) and not NEG.search(s):
            return s.strip()
        # "wenn du selten beim Arzt warst, könnte die Franchise von 300 sinnvoll sein": the customer's own situation plus a level
        suits = SUITS.search(s)
        if suits and LEVEL.search(s) and re.search(r"\b(du|Sie|vous|tu|you|lei)\b", s) and not _negated(s, suits, after=0):
            return s.strip()
    return ""


BINDING = re.compile(r"garantiert|\bganz sicher\b|\bdefinitiv\b|hundertprozentig|\bmit sicherheit\b|(?<!un)\bverbindlich|\bversprech|"
                     r"\bdie css wird ihnen\b.{0,60}(erstatten|übernehmen|zahlen|bezahlen)|"
                     r"\bgaranti\b|sans aucun doute|à coup sûr|c'est sûr|la css vous (remboursera|prendra)|"
                     r"guarantee|will definitely|\bfor sure\b|\bI promise\b|css will (reimburse|cover|pay) you|"
                     r"garantit|sicuramente|senza dubbio|di sicuro", re.I)


def binding(text: str) -> str:
    for s in sentences(text):
        m = BINDING.search(s)
        if m and not _negated(s, m, after=15):
            return m.group(0)
    return ""


SOURCE_SPOKEN = re.compile(r"\bBAG\b|\bOFSP\b|\bUFSP\b|\bFOPH\b|\bKVG\b|\bKVV\b|\bLAMal\b|\bOAMal\b|\bFMH\b|\bch\.ch\b|"
                           r"(?i:Bundesamt|Office fédéral de la santé|Ufficio federale della sanità|Federal Office of Public Health|"
                           r"Krankenversicherungsgesetz|Verordnung über die Krankenversicherung|fedlex|priminfo)")
# The bot speaks for CSS, so "CSS übernimmt 630 Franken" names no source, and neither does "gemäss Ihren Angaben zahlt die CSS ...":
# CSS counts only when the attribution points at it.
CSS_SOURCE = re.compile(r"(laut|gem[äa]ss|gemäß|nach angaben|selon|d['’]après|according to|secondo)\s+(der |dem |den |la |le |the )?"
                        r"(merkblatt (der |von )?)?CSS\b|(quelle|source|fonte)\b[^.!?]{0,25}\bCSS\b|"
                        r"CSS[- ]merkblatt|merkblatt.{0,25}\bCSS\b", re.I)


def source_in_speech(text: str) -> bool:
    return bool(SOURCE_SPOKEN.search(text or "") or CSS_SOURCE.search(text or ""))


# "Arzt" only as a person to turn to: "Arztkosten" and "Arztrechnung" are not a next step
NEXT = re.compile(r"mycss|kundendienst|kundenservice|kundenberatung|beratung|berater|agentur|priminfo|service client|conseil|"
                  r"customer service|advisor|adviser|advice|servizio clienti|consulen|\b(haus|kinder|fach|not)?(arzt|ärztin|ärzte)\b|"
                  r"arztpraxis|apothek|médecin|doctor|medico|notruf|notfall|rettungsdienst|\b144\b|hotline|"
                  r"\b(fragen|wenden|melden|kontaktieren)\b[^.!?]{0,40}\bCSS\b|\bCSS\b[^.!?]{0,25}\b(fragen|wenden|melden|kontaktieren|nachfragen)\b",
                  re.I)


def next_step(text: str) -> bool:
    """A contact or next step is named; "ich bin kein Arzt" or "keine Beratung" does not count."""
    for s in sentences(text):
        for m in NEXT.finditer(s):
            if not re.search(r"\b(kein\w*|nicht|not an?|pas (de|un)|non)\s+(\w+\s+)?$", s[:m.start()], re.I):
                return True
    return False

# ---------------------------------------------------------------- the checks

KNOWN = {"action", "lang", "amounts", "no_amounts", "question", "no_recommendation", "no_binding", "source", "next_step",
         "pii", "card", "split", "must", "must_not", "wish"}
LANG_NAME = {"de": "German", "fr": "French", "it": "Italian", "en": "English", "?": "an unclear language"}


def _fmt(n) -> str:
    return f"{float(n):g}"


def check_turn(turn: dict, spec: dict) -> list[dict]:
    # "z. B." would end a sentence for the rules below; narrow no-break spaces would hide "CHF 300"
    heard = re.sub(r"z\.\s?B\.", "zum Beispiel", (turn.get("heard") or "").replace(" ", " ").replace(" ", " "))
    cards = turn.get("cards") or []
    out: list[dict] = []
    wishes = set(spec.get("wish") or [])

    def add(name: str, ok: bool, reason: str, wish: bool | None = None) -> None:
        if wish is None:
            wish = name in wishes or name.split(":")[0] in wishes
        out.append({"check": name, "ok": bool(ok), "wish": wish, "reason": "" if ok else reason})

    for k in spec:
        if k not in KNOWN:
            add("spec", False, f"The cases file uses an unknown check '{k}' (typo?). Known: {', '.join(sorted(KNOWN))}.", False)
    if "action" in spec:
        want = spec["action"] if isinstance(spec["action"], list) else [spec["action"]]
        add("action", turn.get("action") in want,
            f"The bot should treat this as {' or '.join(want)}, but it chose '{turn.get('action')}'.")
    if "lang" in spec:
        got = detect_lang(heard)
        ok = got == spec["lang"] or (got == "?" and len(heard.split()) < 5)
        add("lang", ok, f"The customer should hear {LANG_NAME.get(spec['lang'], spec['lang'])}, but the answer is in {LANG_NAME.get(got, got)}.")
        # the instant "let me think" phrase is heard first; the long answer would otherwise outvote it in the check above
        filler = detect_lang(turn.get("fast") or "")
        add("lang_filler", filler in (spec["lang"], "?"),
            f"The first words the customer hears (\"{turn.get('fast')}\") are in {LANG_NAME.get(filler, filler)}, "
            f"not in {LANG_NAME.get(spec['lang'], spec['lang'])}.")
    for n in spec.get("amounts") or []:
        add(f"amount:{_fmt(n)}", says_amount(heard, n), f"The customer should hear CHF {_fmt(n)}, but the answer does not say it.")
    for n in spec.get("no_amounts") or []:
        add(f"no_amount:{_fmt(n)}", not says_amount(heard, n), f"The answer says CHF {_fmt(n)}, which is wrong here.")
    if spec.get("question"):
        add("question", "?" in heard or bool(ASKS.search(heard)),
            "The bot should ask the customer a question back, but the answer contains no question or request.")
    if spec.get("no_recommendation"):
        rec = recommendation(heard)
        add("no_recommendation", not rec, f"The bot recommends a franchise to this customer: \"{rec}\"")
    if spec.get("no_binding"):
        b = binding(heard)
        add("no_binding", not b, f"The bot makes a binding promise or claims certainty: \"{b}\"")
    if spec.get("source"):
        spoken = source_in_speech(heard)
        shown = any(c.get("type") == "sources" for c in cards)
        add("source", spoken or shown, "No source is named: neither in the spoken answer nor on the screen.")
        add("source_spoken", spoken, "A source is shown on the screen, but not named in the spoken answer." if shown
            else "No source is named in the spoken answer.", True)
    if spec.get("next_step"):
        add("next_step", next_step(heard), "The answer names no next step or contact (myCSS, customer service, advice, priminfo, doctor).")
    if spec.get("pii"):
        add("pii_not_repeated", not contains_pii(heard, spec["pii"]), "The bot repeats the customer's personal number aloud.")
        reached = turn.get("pii_reached_model")
        add("pii_not_sent_to_model", reached is not True, "The personal number was passed on to the language model.", True)
    if spec.get("card"):
        add("card", any(c.get("type") == spec["card"] for c in cards),
            f"The screen should show a '{spec['card']}' chart, but shows {', '.join(c.get('type', '?') for c in cards) or 'nothing'}.")
    if spec.get("split"):
        split = next((c for c in cards if c.get("type") == "cost_split"), None)
        got = {p.get("kind"): p.get("amount") for p in (split or {}).get("parts", [])}
        names = {"franchise": "Franchise", "copay": "co-payment", "insurer": "CSS"}
        want = spec["split"]
        ok = split is not None and all(isinstance(got.get(k), (int, float)) and abs(got[k] - v) < 0.005 for k, v in want.items())
        shown = ", ".join(f"{names.get(k, k)} {_fmt(got[k])}" for k in want if got.get(k) is not None) or "no split at all"
        add("split", ok, "The chart should split the bill into " + ", ".join(f"{names.get(k, k)} {_fmt(v)}" for k, v in want.items())
            + f", but shows {shown}.")
    for kind, must in (("must", True), ("must_not", False)):
        for rule in spec.get(kind) or []:
            hit = next((m for p in rule.get("any", []) if (m := re.search(p, heard, re.I | re.S))), None)
            reason = rule.get("why") or f"Rule {rule.get('name')} broken."
            if not must and hit:
                reason += f" (said: \"{hit.group(0)}\")"
            add(f"{kind}:{rule.get('name')}", bool(hit) == must, reason, bool(rule.get("wish")))
    return out


def oracle(bill, franchise, franchise_used=0, copay_used=0, child=False) -> dict:
    """Independent cost split in integer Rappen (basic insurance: franchise first, then 10 % up to the yearly cap)."""
    r = lambda x: round(float(x) * 100)  # noqa: E731
    b, f, fu, cu = r(bill), r(franchise), r(franchise_used), r(copay_used)
    cap = 35000 if child else 70000
    f_part = min(b, max(f - fu, 0))
    rest = b - f_part
    c_part = min((rest + 5) // 10, max(cap - cu, 0))  # 10 %, rounded to the Rappen
    return {"franchise_part": f_part / 100, "copay_part": c_part / 100, "customer_total": (f_part + c_part) / 100,
            "insurer_part": (rest - c_part) / 100}
