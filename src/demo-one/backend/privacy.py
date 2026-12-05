"""Removes identification numbers and email addresses from what the customer said, before any model, the screen
or the conversation history gets it. Rules only, no model. Amounts, franchise levels and dates must survive.
shortcut: names, birth dates and health details stay; they need a local name recogniser if real data is ever allowed."""
import re

# The speech model also writes single digits as words; digits_de() in main.py has already converted German except "eins".
_WORDS = {w: str(i) for line in ("zero one two three four five six seven eight nine", "zéro un deux trois quatre cinq six sept huit neuf",
                                 "zero uno due tre quattro cinque sei sette otto nove") for i, w in enumerate(line.split())} | {"eins": "1"}
_NUM = (r"(?:\d{1,3}(?:['’.]\d{3})+(?:[.,]\d\d)?(?!\d)|\d{1,2}[   ]\d{3}(?!\d)|\d+(?:[.,]\d\d(?!\d))?|\b(?:" + "|".join(_WORDS) + r")\b)")
_SEP = r"(?:[\s.,;:/…'’-]|\b(?:äh|ähm|euh|ehm|uh|um|dann|puis|poi|then|punkt|point|punto|strich)\b)+"
_DATE = r"(?<![\d.])(?:0?[1-9]|[12]\d|3[01])[./] ?(?:0?[1-9]|1[0-2])[./] ?(?:(?:19|20)\d\d|\d\d)(?![\d]|[./]\d)"
_SCAN = re.compile(rf"(?P<mail>(?<![\w.+-])[\w.+-]{{1,64}}@[\w-]{{1,64}}(?:\.[\w-]{{1,64}})+)|(?P<date>{_DATE})|(?P<run>{_NUM}(?:{_SEP}{_NUM})*)", re.I)
_CUE = re.compile(r"(?:nummer\w*|\bahv|\bavs|\bnuméro|\bnumero|\bnumber)\b([^?!\d]{0,40})$", re.I)
_MONEY = re.compile(r"franchise|rechnung|rächnig|betrag|kost|facture|montant|bill|deductible|fattura|importo", re.I)
_UNIT = re.compile(r"\s*(?:franken|fr\b|chf|francs?|franchi|stutz|prozent|pour ?cent|per ?cent|%)", re.I)


def _is_id(text: str, m: re.Match, after_number: bool) -> bool:
    raw = m["run"]
    groups = [_WORDS.get(g.lower()) or re.sub(r"\D", "", g) for g in re.findall(_NUM, raw, re.I)]
    digits = "".join(groups)
    if len(digits) <= 5 and _UNIT.match(text, m.end()):
        return False  # "756 Franken", "756, 10 Prozent"
    if digits.startswith("756") and len(digits) > 3 and (len(groups) > 1 or len(digits) > 5):
        return True  # AHV number, also an incomplete one
    cue = _CUE.search(text[:m.start()])
    if cue and len(digits) >= 4 and not (len(digits) <= 5 and _MONEY.search(cue[1])):
        return True  # "meine Versichertennummer ist 12 34 56"
    amounts = all(2 <= len(g) <= 5 and g[0] != "0" for g in groups)
    if after_number and len(digits) >= 2 and not re.search(r"[^\W\d_]", re.sub(_SEP, "", text.replace(raw, ""))):
        return not (amounts and len(groups) == 1 and digits[-1] == "0")  # the rest of a number after a pause; "300" is an answer
    if len(digits) < 8:
        return False
    listed = len(re.findall(r",\s", raw)) == len(groups) - 1 > 0  # "180, 420, 600"
    round_ = all(len(g) >= 3 and (g[-1] in "05" or g.startswith("20")) for g in groups)  # "300 500 1000", "2025/2026"
    return not (amounts and (listed or round_))


NOTICE = {  # marker in the text, sentence the assistant says instead of its thinking phrase
    "de": ("[Angabe entfernt]", "Bitte nennen Sie mir keine persönlichen Nummern oder Adressen. Ich habe die Angabe aus dem Text gelöscht."),
    "fr": ("[donnée supprimée]", "Merci de ne pas me donner de numéro personnel ni d'adresse. J'ai effacé cette donnée du texte."),
    "it": ("[dato rimosso]", "Per favore, non mi dia numeri personali o indirizzi. Ho cancellato il dato dal testo."),
    "en": ("[detail removed]", "Please don't tell me any personal numbers or addresses. I have deleted it from the text."),
}


def redact(text: str, lang: str = "de", after_number: bool = False) -> tuple[str, bool]:
    """-> (text without identification numbers, whether something was removed). after_number: the previous turn had one."""
    marker = NOTICE.get(lang, NOTICE["de"])[0]
    clean = _SCAN.sub(lambda m: marker if m["mail"] or (m["run"] and _is_id(text, m, after_number)) else m[0], text)
    # "neun sieben" is sometimes heard as "neunundsieben", which is no number and so was not converted to digits
    clean = re.sub(re.escape(marker) + r"[\s,]+\w+und(?:ein|zwei|drei|vier|fünf|sechs|sieben|acht|neun)\b", marker, clean)
    return clean, clean != text
