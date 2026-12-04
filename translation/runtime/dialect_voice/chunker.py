"""Incremental sentence chunker for a streamed Standard German LLM answer.

Feed raw token strings with ``feed()``; it returns the sentences completed so far.
Call ``flush()`` at the end of the stream for the remainder.

A boundary is a ``.``, ``!``, ``?`` or ``…`` (optionally followed by closing quotes or
brackets) that is followed by whitespace and then a plausible sentence start. A boundary is
never confirmed until the next non-space character has arrived, so a trailing ``"Dr."`` or
``"1."`` waits for more text instead of being emitted early. Newlines that end a paragraph
(blank line) or precede a list bullet are boundaries too.

Not a boundary:
- decimals and thousands separators: ``0.05``, ``1'200``, ``1’200``, ``1.200`` (no space follows)
- known abbreviations: ``z. B.``, ``Dr.``, ``Art.``, ``Abs.``, ``bzw.``, ``ca.``, ``Nr.`` ...
  (dot-less acronyms like ``KVG``/``CHF`` are ordinary words: ``nach KVG. Die`` splits; only
  ``CHF. 570`` is kept together because an amount follows)
- ordinals / dates: ``1. Januar``, ``1. Jan.``, ``am 31.12.2026``, ``3. Säule``, and an ordinal after
  an article/preposition (``Beim 2. Arztbesuch``, ``Ab dem 65. Altersjahr``)
- list numbering: ``1. Die Franchise ...`` (the ``1.`` is kept with its item)
- ``…`` followed by a lowercase word

But a sentence-final number is a boundary: ``370.50. Die``, ``2.5. Die``, ``300. 10 Prozent``,
``2025. 2026``: number + dot + number only continues for day-like ordinals (1-2 digits, <= 31).
"""

from __future__ import annotations

import re
from typing import Iterable, Iterator

# Lower-cased, without the final dot. Multi-part ones ("z. b.") are matched on their last
# token too ("b" after "z."), see _is_abbrev.
ABBREVIATIONS = {
    "z", "b", "zb", "dr", "prof", "art", "abs", "bzw", "ca", "nr", "inkl", "exkl", "usw", "etc",
    "fr", "sfr", "rp", "evtl", "ggf", "vgl", "bspw", "d", "h", "u", "a", "s", "sog", "str",
    "st", "mio", "mrd", "tel", "max", "min", "mind", "jan", "feb", "mär", "apr", "jun", "jul",
    "aug", "sep", "sept", "okt", "nov", "dez", "lit", "ziff", "bst", "al", "kap", "anm", "hr",
    "hrn", "jh", "jhd", "zzgl", "abzgl", "gem", "lt", "o", "ä", "m", "w", "v",
    "chr", "resp", "allg", "betr", "bzgl",
    "u.a", "z.b", "d.h", "u.s.w", "usf", "ebd", "ff", "f", "sr", "zt", "pers",
}

MONTHS = {
    "januar", "februar", "märz", "april", "mai", "juni", "juli", "august", "september",
    "oktober", "november", "dezember", "jänner",
}
MONTH_ABBREV = {"jan", "feb", "mär", "apr", "jun", "jul", "aug", "sep", "sept", "okt", "nov", "dez"}
# words after which "<n>." is an ordinal, not a sentence end ("Beim 2. Arztbesuch", "Ab dem 65.")
ORDINAL_LEADS_ARTICLE = {"am", "im", "dem", "der", "den", "des", "die", "das", "beim", "vom", "zum", "zur",
                         "ihr", "ihre", "ihrem", "ihren", "ihrer", "ihres"}
ORDINAL_LEADS_PREP = {"ab", "seit", "bis", "nach"}   # bare prepositions: only 1-2 digit numbers
CURRENCY = {"chf"}
# words that typically follow an ordinal number ("3. Säule", "2. Mal", "1. Stock")
ORDINAL_NOUNS = {"säule", "mal", "stock", "quartal", "semester", "klasse", "stufe", "rang", "platz",
                 "jahrhundert", "kalenderjahr", "jahr", "monat", "woche", "tag", "teil", "kapitel",
                 "absatz", "lebensjahr", "altersjahr", "geburtstag", "hälfte", "august",
                 "arztbesuch", "rechnung", "mahnung", "zahlung", "prämienrechnung", "versuch"}

_TERMINATORS = ".!?…"
_CLOSERS = "\"'”’»)]"
_OPENERS = "\"'„“«(["
_BULLET_RE = re.compile(r"\s*(?:[-*•–]\s|\d{1,2}[.)]\s)")


def _prev_word(text: str, end: int) -> str:
    """The word directly before position ``end`` (exclusive), letters/digits/dots only."""
    i = end
    while i > 0 and (text[i - 1].isalnum() or text[i - 1] in "."):
        i -= 1
    return text[i:end]


def _is_abbrev(word: str) -> bool:
    w = word.lower().rstrip(".")
    if not w:
        return False
    if w in ABBREVIATIONS:
        return True
    # dotted forms: "z.B", "u.a", "d.h" (alphabetic parts only: "370.50" / "2.5" are numbers)
    if "." in w and all(p.isalpha() and len(p) <= 3 for p in w.split(".")):
        return True
    # single letters ("A." in "Art. 64 Abs. 2 lit. a.") are treated as abbreviations / initials
    return len(w) == 1 and w.isalpha()


class SentenceChunker:
    def __init__(self, min_chars: int = 2, max_chars: int = 400):
        self.buf = ""
        self.min_chars = min_chars
        self.max_chars = max_chars

    # -- public API -------------------------------------------------------------------
    def feed(self, token: str) -> list[str]:
        self.buf += token
        out = []
        while True:
            cut = self._find_boundary()
            if cut is None:
                break
            sent, self.buf = self.buf[:cut].strip(), self.buf[cut:].lstrip()
            if len(sent) >= self.min_chars:
                out.append(sent)
        return out

    def flush(self) -> list[str]:
        sent, self.buf = self.buf.strip(), ""
        return [sent] if len(sent) >= self.min_chars else []

    def stream(self, tokens: Iterable[str]) -> Iterator[str]:
        for t in tokens:
            yield from self.feed(t)
        yield from self.flush()

    # -- internals --------------------------------------------------------------------
    def _find_boundary(self) -> int | None:
        b = self.buf
        n = len(b)
        i = 0
        while i < n:
            c = b[i]
            if c == "\n":
                # paragraph break or a new list bullet ends the current chunk
                j = i + 1
                if j >= n:
                    return None  # wait for what follows the newline
                if b[j] == "\n" or _BULLET_RE.match(b, j):
                    if b[:i].strip():
                        return j
                    # leading newline(s): drop them
                i += 1
                continue
            if c in _TERMINATORS:
                j = i + 1
                while j < n and b[j] in _TERMINATORS:  # "?!", "..."
                    j += 1
                while j < n and b[j] in _CLOSERS:
                    j += 1
                if j >= n:
                    return None  # need lookahead
                if not b[j].isspace():
                    i = j  # "0.05", "31.12.2026", "z.B", "1'200" (apostrophe is not a terminator)
                    continue
                k = j
                while k < n and b[k].isspace():
                    k += 1
                if k >= n:
                    return None  # need the next non-space char
                if "\n" in b[j:k]:
                    return j  # punctuation + line break: always a boundary
                run = b[i:j]
                if "…" in run or "..." in run:
                    if b[k].islower():   # "Dann ging er… und kam zurück": pause, not a sentence end
                        i = k
                        continue
                    return j
                if c == ".":
                    verdict = self._dot_is_boundary(i, k)
                    if verdict is None:
                        return None  # next word still streaming in
                    if not verdict:
                        i = k
                        continue
                return j
            i += 1
        if n > self.max_chars:
            # runaway sentence without punctuation: cut at the last comma (if it leaves a reasonable
            # chunk), else at the last space
            comma = b.rfind(", ", 0, self.max_chars)
            if comma >= self.max_chars // 3:
                return comma + 1
            cut = b.rfind(" ", 0, self.max_chars)
            return (cut + 1) if cut > 0 else self.max_chars
        return None

    def _dot_is_boundary(self, dot: int, nxt: int) -> bool | None:
        b = self.buf
        word = _prev_word(b, dot)
        if not word:
            return True
        start_of_word = dot - len(word)
        at_line_start = b[:start_of_word].strip() == "" or b[:start_of_word].rstrip(" \t").endswith("\n")
        if word.isdigit():
            # list numbering at the start of a line / chunk: "1. Die Franchise ..."
            if at_line_start and len(word) <= 2:
                return False
            nxt_word = re.match(r"[\wäöüÄÖÜ]+", b[nxt:])
            if nxt_word is None:
                return True
            if nxt + nxt_word.end() >= len(b):
                return None  # wait until the following word is complete ("1. Jan" -> "1. Januar")
            w = nxt_word.group(0).lower()
            if w in MONTHS or w in ORDINAL_NOUNS:
                return False
            if w in MONTH_ABBREV and b[nxt + nxt_word.end()] == ".":
                return False  # "1. Jan. 2027"
            day_like = len(word) <= 2 and 1 <= int(word) <= 31
            if w.isdigit():
                return not day_like   # "am 1. 2. 2026" vs "300. 10 Prozent" / "2025. 2026"
            # ordinal after an article / preposition: "Beim 2. Arztbesuch", "Ab dem 65. Altersjahr"
            m = re.search(r"(\w+)\s*$", b[:start_of_word])
            lead = m.group(1).lower() if m else ""
            if (lead in ORDINAL_LEADS_ARTICLE and len(word) <= 3) or (lead in ORDINAL_LEADS_PREP and len(word) <= 2):
                return False
            # a lowercase next word means mid-sentence
            if b[nxt].islower():
                return False
            # number at sentence end followed by a capitalised word: "... 630 Franken. Die ..."
            return True
        if any(ch.isdigit() for ch in word) and re.fullmatch(r"[\d.,]+", word):
            # decimal / date at sentence end: "370.50. Die", "2.5. Danach", "1'200.50. Die"
            ch = b[nxt]
            return ch.isupper() or ch.isdigit() or ch in _OPENERS or ch in "-*•–"
        if word.lower() in CURRENCY and b[nxt].isdigit():
            return False  # "CHF. 570"
        if _is_abbrev(word):
            # "CHF." at the real end of a sentence is rare; amounts come after CHF.
            # But "usw." / "etc." often end a sentence: boundary if next is uppercase and the
            # abbreviation is a typical sentence-ender.
            if word.lower().rstrip(".") in {"usw", "etc", "usf", "ff"} and b[nxt].isupper():
                return True
            return False
        # ordinary word: boundary only if the next char can start a sentence
        ch = b[nxt]
        return ch.isupper() or ch.isdigit() or ch in _OPENERS or ch in "-*•–"


def chunk_text(text: str, step: int = 3) -> list[str]:
    """Convenience: run the chunker over a full text fed in small pieces (for tests)."""
    c = SentenceChunker()
    out: list[str] = []
    for i in range(0, len(text), step):
        out += c.feed(text[i:i + step])
    return out + c.flush()
