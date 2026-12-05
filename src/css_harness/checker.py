"""Checks on what Apertus wrote, one sentence at a time, before it is spoken. No model involved.

- `Sentences` cuts the token stream into sentences.
- `tidy` removes the source marks ([1], [2]) and any markdown, and returns which sources were cited.
- `problem` says why a sentence must not be spoken: a number that is in no source, in no calculation and was never
  said by the caller; a personal recommendation; a promise that something is final or surely covered; or a question to
  the caller about their health or about who they are.
- `has_label` finds a control line (`@RECHNEN …`) that slipped into the answer text.
- `snap` replaces a near-copy of a fixed legal sentence by its exact wording.
"""

from __future__ import annotations

import difflib
import re
from collections.abc import Iterable

from . import sanitize

_NUM = re.compile(r"\d+(?:[.,]\d{1,2}(?![\d.,]))?")
# thousands separators: 1'000, 1 000 (also the no-break spaces), 1.000, 1,000. "300 500" stays two numbers.
_GROUPED = re.compile(r"(?<=\d)['’](?=\d{3}(?!\d))|(?:(?<=(?<![\d.,])\d)|(?<=(?<![\d.,])\d\d))[   .,](?=\d{3}(?![\d.,]))")
_CITE = re.compile(r"\s*[\[(](?:Quelle |source |Karte )?(\d+(?:\s*(?:,|und|et|and|e)\s*\d+)*)[\])]", re.I)
_CITE_AFTER = re.compile(r"([.!?])((?:\s*,?\s*\[\d+(?:\s*,\s*\d+)*\])+)")  # "… selbst. [1], [2]"
_MARKUP = re.compile(r"\*+|`+|^#+\s*|^\s*[-•–]\s+|^\s*\d+[.)]\s+(?=[A-ZÄÖÜ])")
_SMALL = 12  # counts, months and list positions need no source
_MONEY = re.compile(r"(\d+(?:[.,]\d{1,2})?)(?:\.[–—-]+)?\s*(?:franken|fr\.|chf|francs?|franchi|rappen|stutz|%|prozent|pour ?cent|per ?cento|percent)"
                    r"|(?:chf|fr\.)\s*(\d+(?:[.,]\d{1,2})?)", re.I)
_NOT_AMOUNT = re.compile(
    r"https?://\S+|\b\d+(?:[.,]\d+)?\s*(?:%|prozent|pour ?cent|per ?cento|percent)"
    r"|\b(?:art|abs|ziff|bst|al|let)\.?\s*\d+\w*|\b\d{1,2}\.\s?\d{1,2}\.(?:\s?\d{2,4})?"
    rf"|\b\d{{1,2}}(?:\.|er)?\s(?:{sanitize.MONTHS})\b|\b(?:19[5-9]\d|20[23]\d)\b(?!\s*(?:franken|fr\.|chf|francs?|franchi))"
    r"|\b(?:144|143|145|112|117|118|1414)\b|\b0\d{2,3}(?:\s\d{2,3}){2,3}\b"
    r"|\b\d+\s*(?:jahre?n?|jährig\w*|tage?n?|monate?n?|wochen?|stunden?|uhr|ans|jours?|mois|heures?|years?|days?|months?|hours?|"
    r"anni|giorni|mesi|ore)\b", re.I)
# CSS's own numbers (rule card `css-kontakt`): no amounts, and never said. The screen shows them (see session `_point_to_screen`).
_PHONES = re.compile(r"(?:\+41\s?\(?0?\)?\s?|\b0)(?:844\s?277\s?277|58\s?277\s?77\s?77)\b")
_LABEL = re.compile(r"@[\s*`_]{0,4}(?:RECHNEN|ANTWORT|KEINE_QUELLE|ANDERES_THEMA|R(?:UE|Ü)CKFRAGE|GESUNDHEIT)|\b(?:rechnung|franchise|bezahlt|selbstbehalt)\s*=\s*\S", re.I)

_REC = re.compile(
    r"\b(ich w[üu]rde[^.?!]{0,60}(nehmen|w[äa]hlen|empfehlen|raten|bleiben|wechseln|vorschlagen)|ich (empfehle|rate)|"
    r"empfehle ich|w[üu]rde ich[^.?!]{0,60}(nehmen|w[äa]hlen|empfehlen|raten|bleiben|wechseln|vorschlagen)|"
    r"sie sollten[^.?!]{0,60}(nehmen|w[äa]hlen|wechseln|bleiben)|am besten (nehmen|w[äa]hlen|ist|w[äa]re|passt)|"
    r"(nehmen|w[äa]hlen) sie (am besten|doch|lieber)|(nehmen|w[äa]hlen|behalten) sie (die|eine|ihre)[^.?!,]{0,25}franchise|"
    r"prenez la franchise|(take|keep|choose) the [^.?!,]{0,15}deductible|prenda la franchigia|f[üu]r sie (lohnt|ist .{0,20}(beste|richtige))|lohnt sich f[üu]r sie|"
    r"(die|der|das) (beste|richtige|ideale|optimale) (wahl|franchise|modell|option|l[öo]sung)|ist f[üu]r sie am (besten|sinnvollsten)|"
    r"je (vous )?(recommande|conseille)|vous devriez (prendre|choisir)|le mieux pour vous|il vaut mieux|le meilleur choix|"
    r"i('d| would)? (recommend|suggest|advise|go (with|for))|you should (take|choose|pick|go)|(your )?best (choice|option|bet)( for you)?|"
    r"(le|la|vi|ti) (consiglio|raccomando)|dovrebbe (scegliere|prendere)|la scelta migliore)\b", re.I)
_REC_ABOUT = re.compile(r"franchise|franchigia|deductible|modell|mod[èe]le|model|versicherer|kasse|assureur|insurer|"
                        r"\b(300|500|1000|1500|2000|2500)\b", re.I)
_REC_NOT = re.compile(r"\b(keine|nicht|aucune?|ne .{0,15}pas|not|don't|do not|can't|cannot|non|nessuna)\b", re.I)
# A promise only CSS can make: "that is final", "that is surely covered".
_PAYS = r"(bezahl|zahlt|[üu]bern|gedeckt|verg[üu]t|erstatt|rembours|pris en charge|couvert|cover|paid|reimburs|copert|rimbors|pagat)"
# "that is final": said of CSS's own statement it is the rule, not a promise
_FINAL = re.compile(r"\b(definitiv\w*|endg[üu]ltig\w*|définiti\w+|definitive)\b", re.I)
_BINDING = re.compile(
    r"\b(garantier\w*|garanti\w*|definitely|guaranteed?|garantit[oa]|"
    rf"(?:auf jeden fall|mit sicherheit|ganz sicher|sicherlich|bestimmt|sans aucun doute|à coup sûr|certainement|for sure|for certain|"
    rf"certainly|sicuramente|di sicuro|senza dubbio)\b[^.?!]{{0,45}}{_PAYS}|"
    rf"{_PAYS}\w*\b[^.?!]{{0,45}}\b(?:auf jeden fall|mit sicherheit|ganz sicher|sicherlich|sans aucun doute|à coup sûr|for sure|"
    r"for certain|sicuramente|di sicuro|senza dubbio))", re.I)

_NO_SPLIT = "".join(rf"(?<!\b{a}\.)" for a in ("Art", "Abs", "Nr", "Fr", "ca", "art", "al", "Dr", "z", "bzw", "inkl", "exkl", "max",
                                               "min", "resp", "evtl", "etc", "St"))
_AFTER_NUMBER = (r"Danach|Dann|Das|Die|Der|Den|Dem|Sie|Dazu|Davon|Ab|Bei|Für|Wenn|Ihre?|Diese[rs]?|Es|Mit|Vous|Le|La|Les|Il|Elle|"
                 r"Ensuite|Puis|You|The|This|That|Then|After|Lei|Poi")


def split_sentences(text: str) -> list[str]:
    """Sentences of a text. Does not split after "31." or "1er" (dates and ordinals), nor after "Dr." or "z. B."."""
    parts = re.split(r"(?<=[^\d\s][.!?])" + _NO_SPLIT + r"(?<!\bz\. B\.)(?<!\bz\.B\.)(?<!\bd\.h\.)(?<!\bu\.a\.)(?<!\bMio\.)"
                     r"\s+(?=[A-ZÄÖÜÉÈÀÇ\d])|(?<=\s[?!])\s+(?=[A-ZÄÖÜÉÈÀÇ])"
                     r"|(?<=\d{3}\.)\s+(?=[A-ZÄÖÜÉÈÀÇ])|(?<=[.!?][»”\"])\s+(?=[A-ZÄÖÜÉÈÀÇ])"
                     rf"|(?<=\d\.)\s+(?=(?:{_AFTER_NUMBER})\b)", text.strip())
    out: list[str] = []
    for p in (p.strip() for p in parts):
        if out and re.fullmatch(r"\d{1,2}[.)]", out[-1]):  # "1. Die Franchise." is one item, not a spoken "1." alone
            out[-1] += " " + p
        elif p:
            out.append(p)
    return out


class Sentences:
    """Feed text deltas, get finished sentences. A line break always ends a sentence."""

    def __init__(self) -> None:
        self._buf = ""

    def feed(self, delta: str) -> list[str]:
        # a mark written after the full stop belongs to the sentence before it: "… selbst. [1] Danach" -> "… selbst [1]. Danach"
        self._buf = _CITE_AFTER.sub(lambda m: " " + " ".join(re.findall(r"\[[\d, ]+\]", m.group(2))) + m.group(1),
                                    self._buf + delta)
        *lines, last = self._buf.split("\n")
        out = [s for line in lines for s in split_sentences(line)]
        parts = split_sentences(last)
        if len(parts) > 1:
            out += parts[:-1]
            last = parts[-1] + last[len(last.rstrip()):]  # the space a delta ended on still separates the next word
        self._buf = last
        return out

    def more(self) -> bool:
        """Text of a further sentence has arrived already."""
        return bool(self._buf.strip())

    def flush(self) -> list[str]:
        out, self._buf = split_sentences(self._buf), ""
        return out


def numbers(text: str) -> set[str]:
    """Every number in a text in one form: "1'000.–" and "1 000" are "1000", "65,50" is "65.50", "10,5" is "10.50"."""
    return set(number_list(text))


def number_list(text: str) -> list[str]:
    """`numbers` in the order they stand in the text: to pick one of them, never take one out of a set."""
    out = []
    for m in _NUM.findall(_GROUPED.sub("", text)):
        m = m.replace(",", ".")
        if "." in m and len(m.split(".")[1]) == 1:
            m += "0"
        out.append(m[:-3] if m.endswith(".00") else m)
    return out


def tidy(sentence: str) -> tuple[str, list[int]]:
    """(the sentence as it is spoken, the source numbers it cited)."""
    cites = [int(n) for m in _CITE.finditer(sentence) for n in re.findall(r"\d+", m.group(1))]
    s = _MARKUP.sub("", _CITE.sub("", sentence))
    s = re.sub(r"\s+([.,;:!?])", r"\1", re.sub(r"\s+", " ", s)).strip()
    s = re.sub(r"([.!?])[\s,;]+$", r"\1", re.sub(r",(?:\s*,)+", ",", s))  # what a list of marks leaves behind
    s = re.sub(r",\s*(?=[.!?]$)", "", s)
    return s, list(dict.fromkeys(cites))


def amounts(text: str) -> set[str]:
    """The CHF amounts in a sentence, for `Say.numbers`: no percentages, dates, years, durations or phone numbers."""
    return numbers(_NOT_AMOUNT.sub(" ", _GROUPED.sub("", text)))


def unsupported(sentence: str, allowed: Iterable[str]) -> list[str]:
    """Numbers in the sentence that nothing backs. Number words count too ("achthundert Franken"). A small number
    (a count, a month, a list position) needs no source, unless it is an amount or a rate ("9 Franken")."""
    text = _GROUPED.sub("", sanitize.number_words(_PHONES.sub(" ", sentence)))
    ok = set(allowed) | {"0"}
    money = numbers(" ".join(a or b for a, b in _MONEY.findall(text)))
    return sorted(n for n in numbers(text) if n not in ok
                  and (n in money or not (n.isdigit() and int(n) <= _SMALL and not n.startswith("0"))))


_SUB = re.compile(r"\s*(welche[rsnm]?|was|ob|dass|wie|which|what|whether|that|if|quel(le)?s?|si|que|quale|se|che)\b", re.I)


def _unless_negated(rx: re.Pattern, sentence: str) -> bool:
    """`rx` matches and no "no" stands with it in its clause ("Ich empfehle keine bestimmte Franchise"). A "nicht" in
    another clause changes nothing ("Wenn Sie nicht oft krank sind, empfehle ich ..."), unless the match is in a
    clause that depends on it ("Ich kann nicht sagen, welche die beste Wahl ist")."""
    cut = lambda i: max(sentence.rfind(c, 0, i) for c in ",;:") + 1  # noqa: E731 - where the clause at i begins
    for m in rx.finditer(sentence):  # every match: "Ich empfehle nichts, aber nehmen Sie am besten die 300"
        start = cut(m.start())
        if start > 0 and _SUB.match(sentence[start:]):
            start = cut(start - 1)
        ends = [i for i in (sentence.find(c, m.end()) for c in ",;:") if i >= 0]
        end = min(ends) if ends else len(sentence)
        if not _REC_NOT.search(sentence[max(start, m.start() - 40):min(end, m.end() + 25)]):
            return True
    return False


def recommends(sentence: str) -> bool:
    """A personal recommendation of a deductible, model or insurer (never allowed)."""
    return bool(_REC_ABOUT.search(sentence)) and _unless_negated(_REC, sentence)


def binding(sentence: str) -> bool:
    """A promise that an amount is final or that CSS will surely pay (only CSS decides that)."""
    if _unless_negated(_BINDING, sentence):
        return True
    # "the final statement comes from CSS" is the rule, not a promise
    return not re.search(r"abrechnung|décompte|statement|conteggio", sentence, re.I) and _unless_negated(_FINAL, sentence)


def has_label(text: str) -> bool:
    """A control line or one of its fields inside the answer text: never spoken."""
    return bool(_LABEL.search(text))


def label_at(text: str) -> int:
    m = _LABEL.search(text)
    return m.start() if m else len(text)


_CSS_DIGITS = re.compile(r"0844277277|582777777")  # the same two numbers, digits only (058…, +41 58…, 0041 58…)


def css_phone(sentence: str) -> bool:
    """The sentence names one of CSS's phone numbers, in any grouping (0844-277-277, 058.277.77.77) or digit by
    digit in words: it is not said; the screen shows how to reach CSS."""
    return _PHONES.search(sentence) is not None or _CSS_DIGITS.search(re.sub(r"\D", "", sanitize.number_words(sentence))) is not None


# What Cassie never asks a caller about: their health, and anything that identifies them.
_PERSONAL = re.compile(
    r"gesundheit|beschwerde|symptom|schmerz|diagnos|krankheit|erkrank|\bkrank\b|verletz|behandlung|behandelt|therapie|"
    r"medikament|tablette|schwanger|operation|operiert|untersuch|arztbesuch|\bleiden\b|\bfehlt ihnen\b|wie geht es ihnen|"
    r"\bname|vorname|heissen sie|geburts|geboren|wie alt|ihr alter\b|adresse|wohnen sie|wohnort|versichertennummer|"
    r"versicherungsnummer|policennummer|kundennummer|\bahv|\biban\b|kontonummer|telefonnummer|handynummer|e-?mail|"
    r"santé|symptôme|douleur|maladie|traitement|médicament|enceinte|\bnom\b|prénom|date de naissance|quel âge|numéro d'assuré|"
    r"salute|sintom|dolor|malattia|terapia|farmac|incinta|\bnome\b|cognome|data di nascita|quanti anni|numero d'assicurato|"
    r"health|symptom|\bpain\b|illness|disease|treatment|medication|pregnan|your name|date of birth|how old|insurance number|"
    r"phone number|address", re.I)
# words of the insurance itself that contain one of them: "health insurer", "assurance-maladie", "Behandlungsjahr"
_NOT_PERSONAL = re.compile(r"health[- ](?:insur\w*|costs?|care)|treatment (?:year|costs?)|(?:assurance|caisse)s?[- ]maladie|"
                           r"frais de (?:santé|traitement)|(?:assicurazione|cassa)\s+malatti[ae]|cassa malati|costi (?:della salute|sanitari)|"
                           r"behandlungs(?:jahr|kosten|datum)\w*|gesundheitskosten|krankheitskosten|arztrechnung\w*", re.I)
# asked for without a question mark: "Bitte nennen Sie mir Ihren Namen."
_TELL_ME = re.compile(r"\b(?:nennen|verraten|buchstabieren) sie\b|\b(?:sagen|geben|teilen|schildern|beschreiben) sie mir\b|"
                      r"\bich (?:brauche|benötige) (?:noch |zuerst |dafür )*ihr|\b(?:dites|donnez|indiquez)-moi\b|"
                      r"\b(?:tell|give) me your\b|\bi need your\b|\bmi (?:dica|dia|indichi)\b", re.I)


def asks_personal(sentence: str) -> bool:
    """A question to the caller about their health or about who they are: never asked."""
    s = _NOT_PERSONAL.sub(" ", sentence.replace("ß", "ss"))
    return (s.rstrip(" »\"”").endswith("?") or bool(_TELL_ME.search(s))) and bool(_PERSONAL.search(s))


def problem(sentence: str, allowed: Iterable[str]) -> str | None:
    """Why this sentence must not be spoken, or None. The reason never contains the sentence itself."""
    if not re.search(r"\w", sentence):
        return "empty"
    if asks_personal(sentence):
        return "personal_question"
    bad = unsupported(sentence, allowed)
    if bad:
        return "number:" + ",".join(bad)
    if recommends(sentence):
        return "recommendation"
    if binding(sentence):
        return "binding"
    return None


def same(a: str, b: str, threshold: float = 0.9) -> bool:
    """Nearly the same sentence."""
    a, b = sanitize.norm_key(a), sanitize.norm_key(b)
    return a == b or difflib.SequenceMatcher(None, a, b).ratio() > threshold


def snap(sentence: str, fixed: Iterable[str], threshold: float = 0.82, same_words: float = 0.7) -> str | None:
    """The exact fixed sentence this one paraphrases, if any: nearly the same characters, or nearly the same words
    in another order."""
    key, words = sentence.lower(), set(re.findall(r"\w+", sentence.lower()))
    best, score = None, 1.0
    for f in fixed:
        fw = set(re.findall(r"\w+", f.lower()))
        r = max(difflib.SequenceMatcher(None, key, f.lower()).ratio() / threshold,
                len(words & fw) / len(words | fw) / same_words if len(fw) >= 5 else 0.0)
        if r >= score:
            best, score = f, r
    return best
