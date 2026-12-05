"""Value normalisation for extraction checks: Swiss/DE/FR/IT/EN dates, numbers and strings."""

from __future__ import annotations

import math
import re
from datetime import date

from . import lang

_MONTHS = {}
for i, names in enumerate([
    "januar janvier gennaio january jan janner janv genn",
    "februar fevrier febbraio february feb fev fevr febr",
    "marz mars marzo march mar mrz",
    "april avril aprile apr avr",
    "mai mai maggio may magg mag",
    "juni juin giugno june jun giu",
    "juli juillet luglio july jul juil lug",
    "august aout agosto august aug ago",
    "september septembre settembre september sep sept set sett",
    "oktober octobre ottobre october okt oct ott",
    "november novembre novembre november nov",
    "dezember decembre dicembre december dez dec dic",
], start=1):
    for n in names.split():
        _MONTHS[n] = i

_MONTH_RE = "|".join(sorted(_MONTHS, key=len, reverse=True))


def _mk(y: int, m: int, d: int) -> str | None:
    if y < 100:
        y += 2000 if y < 70 else 1900
    try:
        return date(y, m, d).isoformat()
    except ValueError:
        return None


def dates(text: str) -> list[str]:
    """All dates found in text as ISO strings (day-first for numeric forms, as in Switzerland)."""
    t = lang.fold(text).replace("°", "o").replace("º", "o")
    out: list[str] = []
    for m in re.finditer(r"(?<!\d)(\d{4})-(\d{1,2})-(\d{1,2})(?!\d)", t):
        out.append(_mk(int(m[1]), int(m[2]), int(m[3])))
    for m in re.finditer(r"(?<![\d.])(\d{1,2})[./](\d{1,2})[./](\d{4}|\d{2})(?![\d])", t):
        out.append(_mk(int(m[3]), int(m[2]), int(m[1])))
    for m in re.finditer(rf"(?<!\d)(\d{{1,2}})(?:er|\.|o|st|nd|rd|th)?\s+({_MONTH_RE})\.?\s+(\d{{4}})(?!\d)", t):
        out.append(_mk(int(m[3]), _MONTHS[m[2]], int(m[1])))
    for m in re.finditer(rf"\b({_MONTH_RE})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})(?!\d)", t):
        out.append(_mk(int(m[3]), _MONTHS[m[1]], int(m[2])))
    return [d for d in dict.fromkeys(out) if d]


def to_date(value) -> str | None:
    if value is None:
        return None
    ds = dates(str(value))
    return ds[0] if ds else None


def to_number(value) -> float | None:
    """1250, "1'250.50", "CHF 1 250,50", "3,5 %" -> float. None when no number is present."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        v = float(value)
        return v if math.isfinite(v) else None
    from .evidence import numbers

    ns = numbers(str(value).replace(".–", "").replace(".-", ""))
    if not ns:
        return None
    try:
        v = float(ns[0][1].rstrip("%"))
    except ValueError:
        return None
    return v if math.isfinite(v) else None


_NUMERIC_DATE = re.compile(r"(?<![\d.])\d{1,2}[./]\d{1,2}[./](?:\d{4}|\d{2})(?!\d)|(?<!\d)\d{4}-\d{1,2}-\d{1,2}(?!\d)")


def numbers_in(text: str) -> list[float]:
    """Numbers in text, ignoring the parts of numeric dates (01.03.2024 is not 1.03)."""
    from .evidence import numbers

    out = []
    for _, c in numbers(_NUMERIC_DATE.sub(" ", text).replace(".–", "").replace(".-", "")):
        try:
            out.append(float(c.rstrip("%")))
        except ValueError:
            pass
    return out


def same_number(a: float, b: float) -> bool:
    """Equal as decimals (to 6 places): 1351.25 == 1'351.25, but 2.005 != 2.001 and -125.5 != 125.5."""
    if not (math.isfinite(a) and math.isfinite(b)):
        return False
    return round(a, 6) == round(b, 6)


def to_bool(value) -> bool | None:
    if isinstance(value, bool) or value is None:
        return value
    v = lang.fold(str(value)).strip()
    if v in ("true", "yes", "ja", "oui", "si", "1", "wahr", "vrai", "vero"):
        return True
    if v in ("false", "no", "nein", "non", "0", "falsch", "faux", "falso"):
        return False
    return None


def tokens(s: str) -> list[str]:
    return [lang.fold(w) for w in re.findall(r"[^\W_]+", str(s).lower())]


def same_string(a: str, b: str) -> bool:
    """Folded equality, or a contains b as a contiguous token run ('Muster AG, Basel' vs expected 'Muster AG')."""
    ta, tb = tokens(a), tokens(b)
    if not ta or not tb:
        return False
    if ta == tb:
        return True
    sa, sb = " ".join(ta), " ".join(tb)
    return f" {sb} " in f" {sa} "  # a (extracted) contains b (expected) as a contiguous token run
