"""Deterministic checks on a submitted answer against the spans the model actually saw.

- A quote must be a case-exact substring of ONE delivered span of the cited source (only whitespace runs
  and typographic quote marks are normalised). An elision mark ("...") may skip text between parts that
  each appear verbatim, in order, in that same span.
- Every number in the answer must appear among the cited quotes, a calculator result, or the question.
- The answer language must match the user's (ties / short answers are 'indeterminate', not a failure).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from . import lang
from .tools import RunContext

# a number: optional sign, digit groups separated by ' ’ thin/normal space (thousands), optional decimals, optional %
_NUM = re.compile(r"(?<![\d.,'’_])([-−+]?)(\d{1,3}(?:[ '’  ]\d{3})+|\d{1,3}(?:\.\d{3})+(?=,\d)|\d{1,3}(?:,\d{3})+(?=\.\d)|\d+)(?:[.,](\d+))?(\s?%)?(?![\w])")
_LIST_MARKER = re.compile(r"(?m)^\s*\d{1,2}[.)]\s")
_DATE_NUM = re.compile(r"(?<![\d.])(\d{1,2})\.(\d{1,2})\.(\d{4})(?!\d)|(?<!\d)(\d{4})-(\d{1,2})-(\d{1,2})(?!\d)")
_LEADER = re.compile(r"(?:\s?\.){4,}\s?|(?:\s?…){2,}\s?|_{4,}|-{4,}")
_REF = re.compile(r"(?i)\b(?:art\.?|artikel|article|articolo|art[ií]culo|§|ziff\.?|ziffer|chiffre|punto|abschnitt|"
                  r"section|sezione|kapitel|chapitre|capitolo|pos\.?|position)\s*(\d+(?:\.\d+)*)")
_CITE_MARKER = re.compile(r"\[?[\w.-]+#\d+\]?")  # inline source ids like [de-basel#12]


def _ws(s: str) -> str:
    s = unicodedata.normalize("NFC", s)
    for a, b in (("’", "'"), ("‘", "'"), ("«", '"'), ("»", '"'), ("“", '"'), ("”", '"'), ("„", '"'),
                 (" ", " "), (" ", " ")):
        s = s.replace(a, b)
    s = _LEADER.sub(" ", s)  # table dot leaders ("M6 ........ 7,5 Nm") are layout, not text
    return re.sub(r"\s+", " ", s).strip()


def numbers(text: str) -> list[tuple[str, str]]:
    """[(surface, canonical)] e.g. "180'097" -> "180097", "-12 %" -> "-12%", "3,5" -> "3.5"."""
    return [(s, c) for s, c, _ in readings(text)]


def readings(text: str) -> list[tuple[str, str, set[str]]]:
    """[(surface, canonical, alternative readings)]. Ambiguous forms get every plausible reading:
    "30 200" (table columns or French thousands) -> 30200 | 30, 200; "4,000" / "4.000" -> 4 | 4000."""
    text = _CITE_MARKER.sub(" ", _LIST_MARKER.sub(" ", text))
    out: list = []
    # numeric dates (11.04.2026, 2026-04-11) contribute day, month and year, not "11.04"
    def _date(m: re.Match) -> str:
        for part in m.groups():
            if part:
                out.append((part, str(int(part)), set()))
        return " "
    text = _DATE_NUM.sub(_date, text)
    for m in _NUM.finditer(text):
        sign, intpart, dec, pct = m.groups()
        if sign and m.start() > 0 and text[m.start() - 1].isalnum():
            sign = ""  # "RH-07", "SJ-4017": a hyphen inside an identifier is not a minus sign
        raw_dec = dec or ""
        canon = ("-" if sign in "-−" and sign else "") + re.sub(r"\D", "", intpart)
        canon = re.sub(r"^(-?)0+(?=\d)", r"\1", canon)  # "04" -> "4"
        dec = (dec or "").rstrip("0")                       # "1'250.00" -> "1250", "3.50" -> "3.5"
        if dec:
            canon += "." + dec
        canon += "%" if pct else ""
        alts: set[str] = set()
        neg = "-" if canon.startswith("-") else ""
        if re.search(r"\d\s\d", intpart):  # space-separated groups: also read each group alone
            alts |= {str(int(g)) for g in intpart.split()}
            if raw_dec:
                alts.add(str(int(intpart.split()[-1])) + "." + raw_dec.rstrip("0") if raw_dec.rstrip("0")
                         else str(int(intpart.split()[-1])))
        if len(raw_dec) == 3 and intpart.isdigit() and len(intpart) <= 3:  # 4,000 / 4.000 as thousands
            alts.add(neg + str(int(intpart + raw_dec)))
        out.append((m.group(0).strip(), canon, alts))
    return out


_ELLIPSIS = re.compile(r"\s*(?:\.\.\.|…|\[\.\.\.\]|\[…\])\s*")


def quote_lines(raw) -> str:
    """A line break inside a quote marks skipped lines (models compress multi-line blocks such as
    addresses and table rows): treat it like an elision; each line must still be verbatim, in order."""
    return " … ".join(line for line in str(raw).splitlines() if line.strip())


def _in_order(quote: str, span: str) -> bool:
    """Verbatim in one span; an elision mark ("...", "…", "[...]") may skip text between verbatim parts."""
    # quotes often end a mid-sentence excerpt with "." (source has "," or continues): edges don't count
    parts = [p.strip(" .,;:!?\"'«»") for p in _ELLIPSIS.split(quote)]
    parts = [p for p in parts if p]
    if not parts or (len(parts) == 1 and len(parts[0]) < 3) or any(len(p) < 2 for p in parts):
        return False
    pos = 0
    for n, p in enumerate(parts):
        i = span.find(p, pos)
        while i >= 0 and ((n == 0 and _cuts_number_left(span, i)) or
                          (n == len(parts) - 1 and _cuts_number_right(span, i + len(p)))):
            i = span.find(p, i + 1)
        if i < 0 or (n > 0 and i - pos > MAX_ELISION):
            return False
        pos = i + len(p)
    return True


MAX_ELISION = 300  # an elision mark may skip at most this many characters


_SEP = ".,'’  "


def closest(quote: str, spans: list[str], width: int = 160) -> str:
    """The shown sentence/line with the most word overlap with a failed quote: a repair hint."""
    qw = set(lang.fold(w) for w in lang.words(quote))
    best, score = "", 0
    for s in spans:
        for piece in re.split(r"(?<=[.!?;])\s+|\s{2,}|(?<=\S) - ", s):
            sc = len(qw & set(lang.fold(w) for w in lang.words(piece)))
            if sc > score:
                best, score = piece, sc
    return best[:width] if score >= 2 else ""


def _cuts_number_left(span: str, i: int) -> bool:
    """True if a match starting at i begins inside a number ('250.50' taken from '1'250.50')."""
    if i == 0 or not span[i].isdigit():
        return False
    if span[i - 1].isdigit():
        return True
    if span[i - 1] == " ":  # a space groups thousands only before exactly three digits ("180 097")
        return i >= 2 and span[i - 2].isdigit() and re.match(r"\d{3}(?!\d)", span[i:]) is not None
    return span[i - 1] in _SEP and i >= 2 and span[i - 2].isdigit()


def _cuts_number_right(span: str, j: int) -> bool:
    """True if a match ending at j stops inside a number ('CHF 250' taken from 'CHF 250.50')."""
    if j == 0 or j >= len(span) or not span[j - 1].isdigit():
        return False
    if span[j].isdigit():
        return True
    if span[j] == " ":
        return re.match(r" \d{3}(?!\d)", span[j:]) is not None
    return span[j] in _SEP and j + 1 < len(span) and span[j + 1].isdigit()


_STOPLIKE = {w for ws in lang._STOP.values() for w in ws} | {"die", "le", "la", "un", "in", "an", "con", "con"}


def _content(text: str) -> set[str]:
    """Folded content words (>3 letters, not function words) plus canonical numbers."""
    ws = {lang.fold(w) for w in lang.words(text) if len(w) > 2 and w not in _STOPLIKE}
    return ws | {x for _, c, alts in readings(text) for x in (c, *alts)}


@dataclass
class Report:
    citations_ok: int = 0
    citations_bad: list[str] = field(default_factory=list)
    unsupported_numbers: list[str] = field(default_factory=list)
    answer_lang: str | None = None
    expected_lang: str | None = None
    lang_indeterminate: bool = False
    issues: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not self.issues

    def as_dict(self) -> dict:
        return {"passed": self.passed, "citations_ok": self.citations_ok, "citations_bad": self.citations_bad,
                "unsupported_numbers": self.unsupported_numbers, "answer_lang": self.answer_lang,
                "expected_lang": self.expected_lang, "lang_indeterminate": self.lang_indeterminate,
                "issues": self.issues}


def check(answer: str, citations: list[dict], status: str, ctx: RunContext, user_lang: str | None,
          question: str = "") -> Report:
    r = Report(expected_lang=user_lang, answer_lang=lang.guess(answer))
    if status == "answered" and not citations:
        r.issues.append("answered without citations")
    cited: list[str] = []
    for c in citations:
        sid = str(c.get("source_id", "")).strip().strip("[]").strip()
        quote = re.sub(r"^(?:\.\.\.|…)\s*|\s*(?:\.\.\.|…)$", "", _ws(quote_lines(c.get("quote", ""))))  # elision marks
        spans = [_ws(d.text) for d in ctx.delivered if d.source_id == sid]
        if not spans:
            r.citations_bad.append(f"{sid}: source never shown")
        elif len(quote) < 3 or not any(_in_order(quote, s) for s in spans):
            hint = closest(quote, spans)
            r.citations_bad.append(f"{sid}: quote not verbatim in a shown passage"
                                   + (f' (closest text shown: "{hint}")' if hint else ""))
        else:
            r.citations_ok += 1
            cited.append(quote)
    if r.citations_bad:
        r.issues.append(f"{len(r.citations_bad)} citation(s) not verifiable")
    # relevance: in the same language, the quotes must share a content word or number with the answer
    if cited and status == "answered":
        qtext = " ".join(cited)
        qlang = lang.guess(qtext)
        comparable = qlang is None or qlang == r.answer_lang or r.answer_lang is None
        ans = _content(answer)
        if ctx.corpus is not None and hasattr(ctx.corpus, "expand"):  # cross-language synonyms
            ans |= set(ctx.corpus.expand(answer))
        aw = lang.words(answer)
        literal = len(aw) <= 2 or (set(aw) <= set(lang.words(qtext)) and aw)  # "Ja." / "Oui, inclus."
        if comparable and not literal and not (ans & _content(qtext)):
            r.issues.append("cited quotes share no content word with the answer")
    # support: cited quotes, the question, calculator results, and the cited documents' titles/ids
    # (edition years and document numbers the model saw in "[id] Title" headers)
    cited_ids = {str(c.get("source_id", "")).strip().strip("[]").strip() for c in citations}
    meta = " ".join({f"{d.title} {d.source_id.split('#')[0].replace('-', ' ')}" for d in ctx.delivered
                     if d.source_id in cited_ids})
    allowed: set[str] = set()
    for _, c, alts in readings(" ".join(cited)) + readings(question) + readings(meta):
        allowed |= {c.rstrip("%"), *alts}
    allowed |= {str(v) for v in ctx.extra.get("computed", [])}
    # article/section references ("Art. 4", "articolo 2.1", "§ 3") point at a passage, they are not claims:
    # they need only appear somewhere in the shown text of a cited source
    shown_nums: set[str] = set()
    for _, c, alts in readings(" ".join(d.text for d in ctx.delivered if d.source_id in cited_ids)):
        shown_nums |= {c.rstrip("%"), *alts}
    refs = {m.group(1) for m in _REF.finditer(answer)}
    for surface, canon, alts in readings(answer):
        if {canon.rstrip("%"), *alts} & allowed:
            continue
        if surface in refs and canon in shown_nums:
            continue
        r.unsupported_numbers.append(surface)
    if r.unsupported_numbers:
        r.issues.append(f"numbers not found in cited quotes: {', '.join(r.unsupported_numbers[:5])}")
    if user_lang:
        if r.answer_lang is None:
            r.lang_indeterminate = True
        elif r.answer_lang != user_lang:
            r.issues.append(f"answer language {r.answer_lang} != user language {user_lang}")
    return r
