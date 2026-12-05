"""Input cleanup that runs before any model call. Rules only.

1. Number words -> digits (German, Swiss German, French, English, Italian basics):
   "drühundert" -> "300", "zweitausendfünfhundert" -> "2500", "deux mille cinq cents" -> "2500".
2. Amount formats -> plain digits: "1'000", "1 000", "CHF 1'000.-" -> "1000".
3. Identification numbers are removed: AHV number (also incomplete), insured-person and policy
   numbers, IBAN, phone numbers, e-mail addresses, dates of birth. Amounts, franchise levels and
   years survive.

The redaction heuristics follow demo-one/backend/privacy.py (commit 25d1a953df4f in this repo).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

MARK = "[Nummer entfernt]"
MONTHS = (r"januar|februar|märz|april|mai|juni|juli|august|september|oktober|november|dezember|janvier|février|mars|avril|juin|"
          r"juillet|août|septembre|octobre|novembre|décembre|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|"
          r"ottobre|dicembre|january|february|march|may|june|july|october|december")

# ------------------------------------------------------------------ number words

_UNITS = {
    # German / Swiss German
    "null": 0, "zero": 0, "zéro": 0, "ein": 1, "eins": 1, "eine": 1, "eis": 1, "ei": 1, "zwei": 2, "zwöi": 2, "zwo": 2, "zwoi": 2,
    "drei": 3, "drü": 3, "dry": 3, "drüü": 3, "vier": 4, "fünf": 5, "füf": 5, "foif": 5, "föif": 5, "fööf": 5,
    "sechs": 6, "sächs": 6, "sieben": 7, "sibe": 7, "siebe": 7, "sieb": 7, "acht": 8, "neun": 9, "nün": 9,
    "nüün": 9, "zehn": 10, "zäh": 10, "zää": 10, "elf": 11, "zwölf": 12, "zwölf": 12, "dreizehn": 13,
    "vierzehn": 14, "fünfzehn": 15, "füfzäh": 15, "sechzehn": 16, "siebzehn": 17, "achtzehn": 18, "neunzehn": 19,
    # French
    "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7, "huit": 8, "neuf": 9,
    "dix": 10, "onze": 11, "douze": 12, "treize": 13, "quatorze": 14, "quinze": 15, "seize": 16,
    # English
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
    "eighteen": 18, "nineteen": 19,
    # Italian
    "uno": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9,
    "dieci": 10, "undici": 11, "dodici": 12, "tredici": 13, "quattordici": 14, "quindici": 15, "sedici": 16,
    "diciassette": 17, "diciotto": 18, "diciannove": 19,
    "dixsept": 17, "dixhuit": 18, "dixneuf": 19,  # French, written "dix-sept": the hyphen is dropped before parsing
}
_TENS = {
    "zwanzig": 20, "zwänzg": 20, "zwänzig": 20, "dreissig": 30, "dreißig": 30, "drissg": 30, "drissig": 30,
    "vierzig": 40, "vierzg": 40, "fünfzig": 50, "füfzg": 50, "füfzig": 50, "sechzig": 60, "sächzg": 60,
    "siebzig": 70, "sibezg": 70, "achtzig": 80, "achtzg": 80, "neunzig": 90, "nünzg": 90,
    "vingt": 20, "trente": 30, "quarante": 40, "cinquante": 50, "soixante": 60, "septante": 70, "huitante": 80,
    "octante": 80, "nonante": 90, "quatrevingt": 80, "quatrevingts": 80,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
    "venti": 20, "trenta": 30, "quaranta": 40, "cinquanta": 50, "sessanta": 60, "settanta": 70, "ottanta": 80,
    "novanta": 90,
}
_HUNDRED = {"hundert", "hundertund", "hundärt", "cent", "cents", "hundred", "cento"}
_THOUSAND = {"tausend", "tuusig", "tusig", "tausig", "tuusigs", "mille", "thousand", "mila"}
_AND = {"und", "et", "and", "e", "ä", "e"}
# Words that are numbers only inside a longer number ("ein tausend", "a hundred"): alone they are articles etc.
_NOT_ALONE = {"ein", "eine", "eins", "eis", "ei", "un", "une", "one", "uno", "e", "sei", "six", "sieb", "acht",
              "dry", "zwo", "null", "zero", "zéro", "due", "cents"} | _AND  # "due" is also English, "50 cents" is not 50 100
_ALONE_OK = {"six"}  # "six" is English and French 6

_MORPHS = {**{k: ("u", v) for k, v in _UNITS.items()}, **{k: ("t", v) for k, v in _TENS.items()},
           **{k: ("h", 100) for k in _HUNDRED}, **{k: ("k", 1000) for k in _THOUSAND}}
_MORPH_ALT = "|".join(sorted(map(re.escape, list(_MORPHS) + list(_AND)), key=len, reverse=True))
_COMPOUND = re.compile(rf"(?:{_MORPH_ALT})+", re.I)
_MORPH = re.compile(_MORPH_ALT, re.I)
_WORD = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*")


def _morphs(word: str) -> list[tuple[str, int]] | None:
    """A word split into number morphemes, or None if it is not purely a number word."""
    w = word.lower().replace("-", "").replace("ß", "ss") if "ß" in word else word.lower().replace("-", "")
    if not w or not _COMPOUND.fullmatch(w):
        return None
    out: list[tuple[str, int]] = []
    for m in _MORPH.findall(w):
        if m in _AND and m not in _MORPHS:
            out.append(("a", 0))
        else:
            out.append(_MORPHS[m])
    return out


def _value(morphs: list[tuple[str, int]]) -> int | None:
    """Value of a morpheme sequence, None if it is not one well-formed number."""
    total = group = 0
    low: int | None = None
    seen_h = seen_k = False
    pending_unit = False  # German "drei-und-zwanzig": a unit waiting for its tens
    for kind, v in morphs:
        if kind == "a":
            continue
        if kind == "u":
            if low is None:
                low, pending_unit = v, v < 10
            elif low >= 20 and low % 10 == 0 and (v < 10 or (low in (60, 80) and v < 20)) and not pending_unit:
                low += v
            else:
                return None
        elif kind == "t":
            if low is None:
                low = v
            elif pending_unit and low < 10:
                low, pending_unit = low + v, False
            else:
                return None
            pending_unit = False
        elif kind == "h":
            if seen_h or (low is not None and low >= 100):
                return None
            group, low, seen_h, pending_unit = (low or 1) * 100, None, True, False
        elif kind == "k":
            if seen_k:
                return None
            total = ((group + (low or 0)) or 1) * 1000
            group, low, seen_h, seen_k, pending_unit = 0, None, False, True, False
    return total + group + (low or 0)


_BETWEEN = re.compile(r"(?i)(?<=\d )(" + "|".join(sorted((re.escape(k) for k, v in _UNITS.items() if v < 10),
                                                         key=len, reverse=True)) + r")(?= \d)")


def number_words(text: str) -> str:
    """Number words -> digits. Words that are not numbers are untouched."""
    text = re.sub(r"(?i)\bquatre[- ]vingt(s?)\b", r"quatrevingt\1", text)
    text = re.sub(r"(?i)\b(pour|per) cent(o?)s?\b", r"\1cent\2", text)  # "dix pour cent" is 10 %, not 10 and 100
    # "acht Tage", "eine Nacht", "acht Franken": words that are no number on their own are one before a unit
    text = re.sub(r"(?i)\b(acht|ein|eine|einen|einem|einer|une?|one|un[oa]|sei|due)\s+(?=(?:tage?n?|nacht|nächte?n?|wochen?|jours?|"
                  r"nuits?|semaines?|days?|nights?|weeks?|giorn[oi]|nott[ei]|settiman[ae]|franken|francs?|franchi|prozent|"
                  r"percent|pourcent|percento|rappen)\b)",
                  lambda m: {"acht": "8", "sei": "6", "due": "2"}.get(m[1].lower(), "1") + " ", text)
    tokens = [(m.start(), m.end(), m.group(0)) for m in _WORD.finditer(text)]
    parsed = [(s, e, w, _morphs(w)) for s, e, w in tokens]
    out, pos, i = [], 0, 0
    while i < len(parsed):
        s, e, w, mo = parsed[i]
        if mo is None:
            i += 1
            continue
        # longest run of adjacent number words (only spaces or hyphens between) that forms one number
        j = i
        run: list[list[tuple[str, int]]] = [mo]
        while j + 1 < len(parsed) and parsed[j + 1][3] is not None and re.fullmatch(
                r"[ \-]+", text[parsed[j][1]:parsed[j + 1][0]]) and not (
                    # "vier fünfzig" is 4 and 50 (4.50 or 450), never 54: that is "vierundfünfzig", one word
                    run[-1] == [("u", run[-1][0][1])] and run[-1][0][1] < 10 and (parsed[j + 1][3] or [("", 0)])[0][0] == "t"):
            j += 1
            run.append(parsed[j][3] or [])
        # digit by digit ("sieben fünf sechs eins"): a run of 3 or more single digits is read out in full
        n = 0
        while n < len(run) and len(run[n]) == 1 and run[n][0][0] == "u" and run[n][0][1] < 10:
            n += 1
        if n >= 3 and (n == len(run) or run[n][0][0] not in "htk"):
            out.append(text[pos:s] + " ".join(str(run[x][0][1]) for x in range(n)))
            pos = parsed[i + n - 1][1]
            i += n
            continue
        best = None
        for k in range(len(run), 0, -1):
            flat = [m for part in run[:k] for m in part]
            if flat[-1][0] == "a" or flat[0][0] == "a":
                continue
            val = _value(flat)
            if val is None:
                continue
            words = [parsed[i + n][2].lower() for n in range(k)]
            if k == 1 and words[0] in _NOT_ALONE and words[0] not in _ALONE_OK:
                continue
            if not any(m[0] in "htk" for m in flat) and k > 1 and all(m[0] == "u" for m in flat):
                continue  # "eins zwei" is two numbers
            best = (k, val)
            break
        if best is None:
            # convert a plain unit word but keep articles
            if len(mo) == 1 and mo[0][0] == "u" and w.lower() not in _NOT_ALONE:
                out.append(text[pos:s] + str(mo[0][1]))
                pos = e
            i += 1
            continue
        k, val = best
        out.append(text[pos:s] + str(val))
        pos = parsed[i + k - 1][1]
        i += k
    out.append(text[pos:])
    text = "".join(out)
    # a digit word left between digits ("7 5 6 one 2", "3 4 zero 7") belongs to the same number
    for _ in range(2):
        text = _BETWEEN.sub(lambda m: str(_UNITS[m[1].lower()]), text)
    # "5 tausend", "2 mille 500", "3 hundert"
    k_alt = "|".join(sorted(_THOUSAND, key=len, reverse=True))
    text = re.sub(rf"(?i)\b(\d{{1,3}}) ?(?:{k_alt})(?: ?(\d{{1,3}})\b)?",
                  lambda m: str(int(m[1]) * 1000 + int(m[2] or 0)), text)
    text = re.sub(r"(?i)\b(\d) ?(?:hundert|hundred|cents?)\b", lambda m: str(int(m[1]) * 100), text)
    return text


_GROUPED = re.compile(r"(?<![\d.,'’])(\d{1,3})((?:['’   ]\d{3})+)(?![\d'’])")
_SPACED = re.compile(r"(?<![\d.,'’] )(?<![\d.,'’])(\d{1,2}) (\d{3})(?![\d'’]| \d{3})")
_DOTTED = re.compile(r"(?<![\d.,'’])(\d{1,3})[.,](\d{3})(?![\d.,'’])")
_TRAIL = re.compile(r"(\d)\.(?:–|-|—|00)(?!\d)")
_COMMA = re.compile(r"(?<![\d.,'’])(\d+),(\d\d)(?![\d,])")


def amount_formats(text: str) -> str:
    """ "1'000", "1 000", "1.000", "1,000", "1000.-", "1000.00" -> "1000". "65.50" stays."""
    text = _GROUPED.sub(lambda m: m[1] + re.sub(r"\D", "", m[2]), text)
    text = _SPACED.sub(r"\1\2", text)
    text = _DOTTED.sub(r"\1\2", text)
    text = _COMMA.sub(r"\1.\2", text)  # "65,50" -> "65.50"
    return _TRAIL.sub(r"\1", text)


# ------------------------------------------------------------------ identification numbers

_NUM = r"\d+(?:[.,]\d\d(?!\d))?"
_SEP = r"(?:[\s.,;:/…'’\-]|\b(?:äh|ähm|euh|ehm|uh|um|dann|puis|poi|then|punkt|point|punto|strich|dash|tiret|bindestrich)\b)+"
_DATE = (r"(?<![\d.])(?:0?[1-9]|[12]\d|3[01])[./] ?(?:0?[1-9]|1[0-2])[./] ?(?:(?:19|20)\d\d|\d\d)(?![\d]|[./]\d)"
         rf"|(?<![\d.])(?:0?[1-9]|[12]\d|3[01])(?:\.|er)? (?:{MONTHS}) (?:19|20)\d\d\b")
_BORN_AFTER = re.compile(r"[^?!\d]{0,20}(?:gebor\w*|\bnée?\b|\bborn\b|\bnat[oa]\b)", re.I)
_IBAN = r"\b[A-Za-z]{2} ?\d{2}(?:[ \-]?[A-Za-z0-9]{4}){2,7}(?:[ \-]?[A-Za-z0-9]{1,3})?\b"
_MAIL = (r"(?<![\w.+-])[\w.+-]{1,64}@[\w-]{1,64}(?:\.[\w-]{1,64})+|"
         r"\b[\w.+-]{1,64} (?:at|ät|arobase|chez|klammeraffe) [\w-]{1,64}(?: ?(?:dot|punkt|point|\.) ?[\w-]{2,24})+")
_SCAN = re.compile(rf"(?P<mail>{_MAIL})|(?P<iban>{_IBAN})|(?P<date>{_DATE})|(?P<run>{_NUM}(?:{_SEP}{_NUM})*)", re.I)
_CUE = re.compile(
    r"(?:nummer\w*|\bahv\w*|\bavs\b|\bnuméro\w*|\bnumero\w*|\bnumber\w*|\bpolice\w*|\bpolicy\w*|\biban\b|\bid\b|"
    r"\bkennung|\bidentifi\w*|\bréférence|\breference|\bdossier\w*|\bmember\w*|\bmitglied\w*|"
    r"\bkarte\w*|\bcarte\b|\bcard\b|\btelefon\w*|\bnatel\w*|\bhandy\w*|\bphone\b)([^?!\d]{0,40})$", re.I)
# After these words every digit is part of an identifier, also a first fragment like "7 5 6".
_STRONG = re.compile(
    r"(?:\bahv\w*|\bavs\b|versicherten-?nummer|kundennummer|policen-?nummer|numéro d'assuré\w*|numéro avs|"
    r"insurance number|insured (?:id|number)|policy number|member (?:id|number)|\biban\b|\bid\b)([^?!]{0,40})$", re.I)
_BIRTH = re.compile(r"(?:gebor\w*|geburts\w*|\bnée?\b|naissance|\bborn\b|birth\w*|nato|nata|nascita)([^?!\d]{0,30})$", re.I)
_MONEY = re.compile(r"franchise|rechnung|rächnig|betrag|kost|facture|montant|bill|deductible|fattura|importo|"
                    r"selbstbehalt|quote-part|franken|francs?|chf", re.I)
_UNIT = re.compile(r"\s*(?:franken|fr\b|chf|francs?|franchi|stutz|prozent|pour ?cent|per ?cent|percent|%)", re.I)
_YEAR = re.compile(r"(?:19|20)\d\d")


def _is_id(text: str, m: re.Match, after_number: bool) -> bool:
    raw = m["run"]
    groups = [re.sub(r"\D", "", g) for g in re.findall(_NUM, raw)]
    digits = "".join(groups)
    if len(groups) == 1:
        digits = re.sub(r"[.,]\d\d$", "", raw)  # "7560.50" has four digits and Rappen
        if len(digits) <= 6 and _UNIT.match(text, m.end()):
            return False  # "756 Franken", "7560.50 Franken"
    elif len(digits) <= 5 and _UNIT.match(text, m.end()):
        return False
    if digits.startswith("756") and len(digits) > 3 and (len(groups) > 1 or len(digits) > 5):
        return True  # AHV number, also an incomplete one
    strong = _STRONG.search(text[:m.start()])
    if strong and not _MONEY.search(strong[1]):
        return True
    cue = _CUE.search(text[:m.start()])
    if cue and len(digits) >= 4 and not (len(digits) <= 5 and _MONEY.search(cue[1])):
        return True  # "meine Versichertennummer ist 12 34 56"
    amounts = all(2 <= len(g) <= 5 and g[0] != "0" for g in groups)
    if after_number and len(digits) >= 2 and not re.search(r"[^\W\d_]", re.sub(_SEP, "", text.replace(raw, ""))):
        return not (amounts and len(groups) == 1 and digits[-1] == "0")  # the rest of a number after a pause
    if len(groups) == 1:
        return len(digits.lstrip("0")) >= 7  # one long number: no bill here has 7 digits
    if len(digits) < 8:
        return False
    listed = len(re.findall(r",\s", raw)) == len(groups) - 1 > 0  # "180, 420, 600"
    round_ = all(len(g) >= 3 and (g[-1] in "05" or _YEAR.fullmatch(g)) for g in groups)  # "300 500 1000"
    return not (amounts and (listed or round_))


@dataclass(frozen=True)
class Clean:
    text: str  # safe for the model, the trace and the screen
    removed: tuple[str, ...]  # kinds removed: "id", "iban", "mail", "birthdate"

    @property
    def had_id(self) -> bool:
        return bool(self.removed)


def redact(text: str, after_number: bool = False) -> Clean:
    removed: list[str] = []

    def sub(m: re.Match) -> str:
        if m["mail"]:
            removed.append("mail")
            return MARK
        if m["iban"]:
            if sum(c.isdigit() for c in m["iban"]) >= 8:
                removed.append("iban")
                return MARK
            return m[0]
        if m["date"]:
            if _BIRTH.search(text[:m.start()]) or _BORN_AFTER.match(text, m.end()):
                removed.append("birthdate")
                return MARK
            cue = _STRONG.search(text[:m.start()]) or _CUE.search(text[:m.start()])
            if cue and not _MONEY.search(cue[1]) and not re.search(r"[^\W\d_]", m[0]):  # "meine Versichertennummer ist 12.03.2026": a number, not a date
                removed.append("id")
                return MARK
            return m[0]
        if _is_id(text, m, after_number):
            removed.append("id")
            return MARK
        return m[0]

    clean = _SCAN.sub(sub, text)
    clean = re.sub(rf"{re.escape(MARK)}(?:{_SEP}{re.escape(MARK)})+", MARK, clean)
    return Clean(clean, tuple(dict.fromkeys(removed)))


def clean(text: str, after_number: bool = False) -> Clean:
    """Everything, in order. The result is the only form of the caller's words the harness keeps."""
    t = re.sub(r"\s+", " ", text or "").strip()
    t = amount_formats(number_words(t))
    return redact(t, after_number)


def norm_key(text: str) -> str:
    """Comparison key for "is this the same text as before": case, punctuation and spacing ignored."""
    return re.sub(r"[^\w]+", " ", text.lower()).strip()
