"""Number guard for translations and the TTS-only pronunciation normaliser.

Number guard: the translation must keep the source's numbers in the same order (parser:
``numparse.py``, shared with the eval and the synthetic-data filter), and its "not" and "less" (a dropped
"nicht" keeps every number but says the opposite). On mismatch: retry once with
numbers masked as placeholders (⟦1⟧, ⟦2⟧ ...) and restore them; if still wrong: return the Standard
German source, flagged. Negation guard: the translation must keep the source's number of negations ("nicht",
"kein" -> "nöd", "kei"), per clause when both have the same clauses; a lost, added or moved "not" flips the
meaning while every number still matches. It shares the
retry and the fallback (``reason`` "negation"). Degenerate outputs (empty/whitespace, longer than max(3x source, 30 chars),
cut off by ``max_tokens``) fall back to the source straight away: a placeholder retry does not fix
those. An output identical to the source is accepted but flagged (``identical``): for de2gsw it
usually means the model echoed the Standard German.

``strip_markdown`` removes LLM markdown (``**``, ``#``, backticks, bullets) before translating;
``tts_normalize`` rewrites text only for a read-aloud voice (never for the screen); ``pipeline.py`` uses it.
The voicebot's css-tts gets its own spelling from demo-one/backend/dialect.py instead.
"""

from __future__ import annotations

import re
import time
from collections import Counter
from dataclasses import dataclass
from typing import Any, Callable

from . import numparse

_PH_RE = re.compile(r"⟦(\d+)⟧")
MAX_LEN_RATIO = 3.0
MIN_LEN_CAP = 30          # short sources ("Ja.") may legitimately grow, so the cap is max(3x, 30 chars)


def numbers(text: str) -> Counter:
    """Multiset of canonical numbers (see ``numparse``; 31.10.2026 -> 31, 10, 2026)."""
    return numparse.numbers(text)


def number_seq(text: str) -> list[str]:
    """Canonical numbers in the order they appear (a date gives its parts in order)."""
    return [v for t in numparse.tokens(text) for v in t.values]


# Amounts spelled out in words, in Standard German and the dialects ("tuusig", "tüüsig", "zwänzg"): a translator
# could add one ("und tüüsig Franke") that the digit parser never sees. Hundreds, thousands, millions and tens;
# small numbers ("drü", "vier") are left out, they are ordinary words in these sentences.
_AMOUNT_WORD_RE = re.compile(
    r"(?i)\b\w*(?:hundert|hundärt|hundertt|tausend|tuusig|tüüsig|tusig|tausig|tüüsend|tuusend|million|milliard"
    r"|zwanzig|zwänzg|zwanzg|dreissig|drissg|driissg|dryssg|vierzig|vierzg|fünfzig|füfzg|fuffzg|föifzg"
    r"|sechzig|sächzg|sechzg|siebzig|sibezg|siebzg|achtzig|achzg|achtzg|neunzig|nünzg|nüünzg)\w*")


def numbers_match(source: str, output: str) -> bool:
    """The output keeps the source's numbers: the same canonical numbers **in the same order** (a multiset check
    would accept "Franchise 1000, Rechnung 300" for "Franchise 300, Rechnung 1000"), and no more amounts written
    out in words than the source has."""
    return (number_seq(output) == number_seq(source)
            and len(_AMOUNT_WORD_RE.findall(output)) <= len(_AMOUNT_WORD_RE.findall(source)))


# Negations. Standard German on the source side; on the output side the dialect words plus the Standard German ones
# (the translator sometimes leaves a German word in). Whole words only: "nie" must not match "Niere". "weder" also
# means "than" in Swiss German ("meh weder 300 Franke"), so in the output it only counts with a "noch"/"no" after it.
# Checked against every reviewed prepared sentence (163 x 8 dialects, tests/test_guard.py): no false rejection.
_NEG_DE = (r"nicht|nichts|kein\w*|nie|niemals|niemand\w*|nirgends|nirgendwo|ohne|weder")
_NEG_GSW = (r"nid|nöd|ned|net|nit|nüd|nöt|nüt|nüüt|nünt|nüüd|nix|nüm|nüme|nümm|nümme|nümmä|nümä|nümmi|ke|kes|kei\w*|käi\w*"
            r"|kä|kän|käs|käni|nie|niemer\w*|niemert|niemmer|nieme|niemals|niene|nienet|ohni|ohnä")
_NEG_DE_RE = re.compile(rf"(?i)(?<!\w)(?:{_NEG_DE})(?!\w)")
_NEG_OUT_RE = re.compile(rf"(?i)(?<!\w)(?:{_NEG_GSW}|nicht|nichts|kein\w*|niemand\w*|nirgends|nirgendwo|ohne"
                         r"|weder(?=\W.*(?<!\w)(?:noch|no)(?!\w)))(?!\w)")


def negation_count(text: str, dialect_side: bool = False) -> int:
    """Number of negation words: Standard German words for the source, dialect (+ German) words for the output."""
    return len((_NEG_OUT_RE if dialect_side else _NEG_DE_RE).findall(text or ""))


# Clause borders for the negation check: "," and ";" (not a decimal comma) and "aber" / "mais" / "but". Not "und":
# its dialect forms ("u", "ond", "un") are too short to find reliably.
_CLAUSE_RE = re.compile(r"(?i)[,;](?!\d)|(?<!\w)(?:aber|abr|abär|mais|but)(?!\w)")


def clause_negations(text: str, dialect_side: bool = False) -> list[int]:
    """Negations per clause. The words are found in the whole text and then counted in the clause they start in,
    so "weder ..., noch ..." still counts once."""
    text = text or ""
    spans, last = [], 0
    for m in _CLAUSE_RE.finditer(text):
        spans.append((last, m.start()))
        last = m.end()
    spans.append((last, len(text)))
    spans = [(a, b) for a, b in spans if re.search(r"\w", text[a:b])]
    counts = [0] * len(spans)
    for m in (_NEG_OUT_RE if dialect_side else _NEG_DE_RE).finditer(text):
        for i, (a, b) in enumerate(spans):
            if a <= m.start() < b:
                counts[i] += 1
                break
    return counts


def negations_match(source: str, output: str) -> bool:
    """The output has as many negations as the Standard German source: "Sie müssen nicht 300 Franken zahlen" ->
    "Sie müend 300 Franke zahle" (lost) or an added "nöd" both fail. Same idea as demo-one/backend/dialect.py
    same_facts, but strict: an extra negation can flip a clause just as a lost one does. When source and output
    have the same number of clauses, each clause must keep its own count: "Sie zahlen keine Franchise, aber den
    Selbstbehalt" -> "Si zahle d Franchise, aber kei Sälbschtbehalt" fails. A negated multi-clause source requires matching clause counts."""
    src, out = clause_negations(source), clause_negations(output, dialect_side=True)
    if sum(src) != sum(out):
        return False
    return len(src) <= 1 or not any(src) or src == out


# "Not" in Standard German and in the eight dialects (the `neg` lists of demo-one/backend/dialects/*.json), and
# "less": a translation that drops a "nicht" or turns "weniger" into "meh" keeps every number but says the opposite.
# The same lists serve both directions (Standard German -> dialect for the voice, dialect -> Standard German in eval).
_NEG = re.compile(
    r"\b(nicht|nichts|kei\w*|niemand\w*|ohne|weder|ned|nid|nit|nöd|nüd|nöt|net|nüt|nüüt|nyt|nünt|nint|nix|nüm\w*"
    r"|nöm\w*|nime|nimi|nimme|nimee|ke|kes|kene|kener|keni|kem|kä|käi\w*|käni\w*|kai|kain\w*|nie|nia|niemals|niemols"
    r"|niamols|niemer\w*|niamert\w*|ohni)\b", re.I)
# Words that are also something else ("nime", "nimme" = I take in BE, LU; "weder" = again in AG): such a word stands for a
# "not", kept or added, unless the source has the word it would otherwise translate ("nehme", "wieder").
# "weder ... noch" is a sure one.
_NEG_AMBIGUOUS = re.compile(r"\b(nime|nimi|nimme|nimee|weder)\b", re.I)
_TAKE, _TAKE_SRC = re.compile(r"\b(nime|nimi|nimme|nimee)\b", re.I), re.compile(r"\b(n[ie]hm\w*|nimm\w*)\b", re.I)
_AGAIN, _AGAIN_SRC = re.compile(r"\bweder\b", re.I), re.compile(r"\bwieder\w*\b", re.I)
_WEDER_NOCH = re.compile(r"\bweder\b[^.!?]*?\b(?:no(?:ch)?|nu)\b", re.I)
_LESS = re.compile(r"\b(w[eäi]n[ie]ger\w*|minder)\b", re.I)  # the comparative: "weniger", "wäniger", "minder"
# "weder" as "than", after a comparative ("meh weder 300 Franke", "höcher weder"): no "not" when the source compares
# too ("mehr als", "höher als"). "wie" and "als" after a comparative are never counted as a "not" anyway.
_THAN_WEDER = re.compile(r"\b(?:meh|mee|mehr|w[eäi]n[ie]ger|minder|\w{3,}er)\s+weder\b(?![^.!?,;]*?\b(?:no(?:ch)?|nu)\b)", re.I)
_THAN_SRC = re.compile(r"\b(?:mehr|meh|mee|w[eäi]n[ie]ger|minder|\w{3,}er)\s+(?:als|wie|weder)\b", re.I)


def _nots(text: str) -> tuple[int, int]:
    """(every word for "not", the unambiguous ones)."""
    every = len(_NEG.findall(text))
    return every, every - len(_NEG_AMBIGUOUS.findall(text)) + len(_WEDER_NOCH.findall(text))


def facts_match(source: str, output: str) -> bool:
    """`numbers_match`, no "not" lost or added, no "less" lost or added."""
    src_all, src_sure = _nots(source)
    out_all, out_sure = _nots(output)
    than = len(_THAN_WEDER.findall(output)) if _THAN_SRC.search(source) else 0  # "meh weder 300": "mehr als 300"
    kept = (out_sure + (0 if _TAKE_SRC.search(source) else len(_TAKE.findall(output)))
            + (0 if _AGAIN_SRC.search(source) else len(_AGAIN.findall(output)) - len(_WEDER_NOCH.findall(output)) - than))
    return (numbers_match(source, output) and kept >= src_sure and kept <= src_all
            and len(_LESS.findall(source)) == len(_LESS.findall(output)))


@dataclass
class GuardResult:
    text: str
    ok: bool             # numbers match (possibly after the retry) and the output is usable
    retried: bool
    fallback: bool       # returned the Standard German source
    raw: str             # first translation attempt
    seconds: float = 0.0
    reason: str = ""     # why it retried / fell back: numbers | negation | empty | too_long | max_tokens
    identical: bool = False   # accepted output equals the source (echo); flag only, not a fallback


def mask_numbers(text: str) -> tuple[str, list[str]]:
    found: list[str] = []
    out, last = [], 0
    for t in numparse.tokens(text):
        found.append(t.raw)
        out += [text[last:t.start], f"⟦{len(found)}⟧"]
        last = t.end
    out.append(text[last:])
    return "".join(out), found


def unmask_numbers(text: str, found: list[str]) -> str:
    def sub(m: re.Match) -> str:
        i = int(m.group(1)) - 1
        return found[i] if 0 <= i < len(found) else m.group(0)

    return _PH_RE.sub(sub, text)


# --------------------------------------------------------------------------------------
# Markdown
# --------------------------------------------------------------------------------------

def strip_markdown(text: str) -> str:
    """Remove markdown the LLM may emit despite the prompt: headings, quotes, bullets, emphasis,
    code ticks, links ``[text](url)`` -> text. Numbered list markers ("1. ") are kept (spoken)."""
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    s = re.sub(r"(?m)^[ \t]*#{1,6}[ \t]*", "", s)              # headings
    s = re.sub(r"(?m)^[ \t]*>[ \t]?", "", s)                    # block quotes
    s = re.sub(r"(?m)^[ \t]*[-*+•][ \t]+", "", s)               # bullets
    s = s.replace("`", "").replace("*", "")
    s = re.sub(r"(?<!\w)_+|_+(?!\w)", "", s)                    # _emph_ / __bold__, keeps snake_case
    return re.sub(r"[ \t]+", " ", s).strip()


# --------------------------------------------------------------------------------------
# Guard
# --------------------------------------------------------------------------------------

def _unpack(out: Any) -> tuple[str, str | None]:
    """A translate fn may return a str or an object with ``.text`` and ``.finish_reason``."""
    if isinstance(out, str):
        return out, None
    return getattr(out, "text", "") or "", getattr(out, "finish_reason", None)


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def copied_run(source: str, output: str) -> int:
    """Longest run of consecutive words the output copies unchanged from the source (numbers left out: they are
    copied anyway)."""
    d = [w.lower() for w in re.findall(r"\w+", source) if not w.isdigit()]
    o = [w.lower() for w in re.findall(r"\w+", output) if not w.isdigit()]
    grams = {tuple(d[i:i + k]) for k in range(1, min(len(d), 40) + 1) for i in range(len(d) - k + 1)}
    best = 0
    for i in range(len(o)):
        k = best + 1
        while i + k <= len(o) and tuple(o[i:i + k]) in grams:
            best = k
            k += 1
    return best


def untranslated(source: str, output: str) -> bool:
    """Left in Standard German: 6+ words in a row copied and at least half the sentence (a translator that stops
    translating halfway leaves a German tail). Names and places are copied legitimately but stay short. From the
    8B adapter's evaluation (apertus-local swiss-german/pipeline/guards.py)."""
    run = copied_run(source, output)
    return run >= 6 and run >= 0.5 * len([w for w in re.findall(r"\w+", source) if not w.isdigit()])


def degenerate(source: str, output: str, finish_reason: str | None = None) -> str:
    """'' if the output is usable, else the reason: empty | max_tokens | too_long."""
    if not output or not output.strip():
        return "empty"
    if finish_reason == "length":
        return "max_tokens"
    if len(output.strip()) > max(MAX_LEN_RATIO * len(source.strip()), MIN_LEN_CAP):
        return "too_long"
    return ""


def guarded_translate(translate: Callable[[str], Any], source: str) -> GuardResult:
    """``translate`` maps Standard German text -> dialect text (dialect already bound). It may return
    a str or a ``TranslationResult`` (``.text``, ``.finish_reason``; "length" = stopped by max_tokens)."""
    t0 = time.perf_counter()
    first, fr = _unpack(translate(source))
    bad = degenerate(source, first, fr)
    if bad:
        return GuardResult(source, False, False, True, first, time.perf_counter() - t0, bad)
    why = _facts_reason(source, first)
    if not why:
        return GuardResult(first, True, False, False, first, time.perf_counter() - t0,
                           identical=_norm(first) == _norm(source))
    # one retry, numbers masked as placeholders (also for a negation mismatch: a different input gives the greedy
    # translator a second chance)
    masked, found = mask_numbers(source)
    second_raw, fr2 = _unpack(translate(masked))
    phs = Counter(_PH_RE.findall(second_raw))
    second = unmask_numbers(second_raw, found)
    bad2 = degenerate(source, second, fr2)
    why2 = "numbers" if phs != Counter(str(i + 1) for i in range(len(found))) else _facts_reason(source, second)
    if not bad2 and not why2:
        return GuardResult(second, True, True, False, first, time.perf_counter() - t0, why,
                           identical=_norm(second) == _norm(source))
    return GuardResult(source, False, True, True, first, time.perf_counter() - t0, bad2 or why2)


def _facts_reason(source: str, output: str) -> str:
    """'' if numbers and negations survived, else "numbers" or "negation". Both negation checks must pass: the
    count per clause (`negations_match`) and the word lists of the dialect files with "less" (`facts_match`)."""
    if not numbers_match(source, output):
        return "numbers"
    if not negations_match(source, output) or not facts_match(source, output):
        return "negation"
    return ""


# --------------------------------------------------------------------------------------
# TTS pronunciation map
# --------------------------------------------------------------------------------------

# Applied to every voice. Order matters (longer patterns first).
COMMON_TTS: list[tuple[str, str]] = [
    (r"\bKVG\b", "K V G"),
    (r"\bKVV\b", "K V V"),
    (r"\bBAG\b", "B A G"),
    (r"\bAHV\b", "A H V"),
    (r"\bIV\b", "I V"),
    (r"\bCSS\b", "C S S"),
    (r"\bz\.\s?B\.", "zum Bischpiil"),
    (r"\bbzw\.", "beziehigswiis"),
    (r"\bca\.", "zirka"),
    (r"\bNr\.", "Nummere"),
    (r"\bDr\.", "Dokter"),
    (r"\bArt\.", "Artikel"),
    (r"\bAbs\.", "Absatz"),
    (r"\binkl\.", "inklusiv"),
    (r"\busw\.", "und so wiiter"),
]

# Per dialect, applied after COMMON_TTS. Mark entries as verified when a round trip
# (voice -> Whisper) or a native listener confirmed them.
DIALECT_TTS: dict[str, list[tuple[str, str]]] = {
    "be": [(r"\bFranchise\b", "Franschiise")],          # pronunciation mapping (rules-and-voice-stack.md)
    "bs": [(r"\bFranchise\b", "Franschiise")],          # Basel voice said "Fondschisse"; unverified
    "zh": [(r"\bFranchise\b", "Franschiise")],          # unverified
    "ag": [(r"\bFranchise\b", "Franschiise")],          # unverified
    "lu": [(r"\bFranchise\b", "Franschiise")],          # unverified
    "sg": [(r"\bFranchise\b", "Franschiise")],          # unverified
    "gr": [(r"\bFranchise\b", "Franschiise")],          # unverified
    "vs": [(r"\bFranchise\b", "Franschiise")],          # unverified
}

_CURRENCY_WORD = "Franke"
_PERCENT_WORD = "Prozänt"
_SP = f"[{numparse.SPACES}]"
_NUM = numparse.NUMBER_RE.pattern
_DASH_END = r"(?:\.[-–—]+)?"                         # "12.-", "5.–", "5.--"
_CUR_BEFORE = re.compile(rf"(?:\bCHF|\bSFr\.|\bFr\.){_SP}*(?:{_NUM}){_DASH_END}")
_CUR_AFTER = re.compile(rf"(?:{_NUM}){_DASH_END}{_SP}*(?:CHF|SFr\.|Fr\.)(?!\w)")


def _speak_amount(m: re.Match) -> str:
    sign = "minus " if m.group("sign") else ""
    v = numparse.amount_value(m.group("body"))
    if v is None:  # not a single amount: leave the digits, just say the currency
        return f"{sign}{m.group('body')} {_CURRENCY_WORD}"
    fr, rp = v
    if fr == "0" and rp and int(rp):
        return f"{sign}{int(rp)} Rappe"
    if rp and int(rp):
        return f"{sign}{fr} {_CURRENCY_WORD} {int(rp)}"     # "1200 Franke 50" (zwölfhundert Franke füfzg)
    return f"{sign}{fr} {_CURRENCY_WORD}"


def _plain_numbers(s: str) -> str:
    """Drop thousands separators so the voice reads one number: 1'200 / 1 200 / 1.200 -> 1200."""
    out, last = [], 0
    for t in numparse.tokens(s):
        rep = t.raw
        if len(t.values) == 1:
            v = t.values[0]
            sep = re.search(rf"[{numparse.APOS}{numparse.SPACES}]", t.raw)
            if "." not in v and re.search(r"[.,'’ʼ    ]", t.raw):
                rep = v                                        # thousands only -> canonical integer
            elif sep:
                rep = re.sub(rf"[{numparse.APOS}{numparse.SPACES}]", "", t.raw)   # 1'200.50 -> 1200.50
        out += [s[last:t.start], rep]
        last = t.end
    out.append(s[last:])
    return "".join(out)


def tts_normalize(text: str, dialect: str) -> str:
    s = strip_markdown(text)
    # whole amounts first, then the currency: "CHF 1 200" / "1'200.50 CHF" / "Fr. 5.–"
    s = _CUR_BEFORE.sub(_speak_amount, s)
    s = _CUR_AFTER.sub(_speak_amount, s)
    s = re.sub(r"\bCHF\b", _CURRENCY_WORD, s)
    s = _plain_numbers(s)
    s = re.sub(r"\s*%", f" {_PERCENT_WORD}", s)
    s = re.sub(r"\bProzent\b", _PERCENT_WORD, s)
    for pat, rep in COMMON_TTS + DIALECT_TTS.get(dialect, []):
        s = re.sub(pat, rep, s)
    s = _PH_RE.sub("", s)          # placeholders that survived (shouldn't happen) are dropped
    return re.sub(r"[ \t]+", " ", s).strip()
