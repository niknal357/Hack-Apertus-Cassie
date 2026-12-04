"""Shared number parser for Standard German / Swiss German text (stdlib only).

One tokenizer + canonicaliser used by the runtime number guard (``guard.py``), the eval number
score (``translation/eval/number_guard.py``) and the synthetic-data filter (``scripts/prep_mix.py``).
The eval and prep scripts import it via ``translation/runtime`` on ``sys.path``.

Rules (see tests/test_numparse.py):

- **Digit boundaries, not word boundaries.** ``3a``, ``11i``, ``14h``, ``50mg``, ``5x`` all contain a
  number; ``Covid-19`` contains 19. Digits inside placeholders ``⟦1⟧`` are ignored.
- **Thousands separators** ``1'200``, ``1’200``, ``1ʼ200``, ``1 200`` (ASCII space, NBSP, thin space,
  narrow NBSP) -> ``1200``. A space only groups when the leading group is 1-3 digits without a leading
  zero and every following group is exactly 3 digits, and never right after another digit+space
  (so phone numbers ``061 123 45 67`` / ``0844 277 277`` stay separate numbers).
- **Decimals** ``3,5`` = ``3.5``; ``1,250`` = ``1.25`` (a comma is always a German decimal comma,
  never a thousands separator, unless a dot decimal follows: ``1,200.50``). Trailing decimal zeros are
  dropped (``12.50`` = ``12.5``), so a year-less date ``31.10`` canonicalises like ``31.1``.
- **Dot + exactly 3 digits** after a 1-3 digit group without leading zero is a thousands dot:
  ``1.200`` = ``1200``, ``12.000`` = ``12000``. Ambiguous with a 3-decimal value, but in CHF texts
  amounts never carry 3 decimals, so the thousands reading wins. ``0.050`` stays a decimal.
- **Mixed** ``1'200.50`` and ``1.200,50`` -> ``1200.5``.
- **Dates / versions** with 2+ dots that are not pure thousands groups (``31.10.2026``, ``1.3.2024``)
  are split into their parts, each kept verbatim (``31``, ``10``, ``2026``): no zero stripping.
- **Leading zeros are kept** on integers (``0844``, ``058``, ``05``), they matter for phone numbers.
- **Sign is kept**: ``-300`` / ``−300`` -> ``-300`` when the minus is not glued to a preceding
  letter/digit (``1990-2000`` is a range, ``Covid-19`` a name).
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

SPACES = "    "          # ASCII space, NBSP, thin space, narrow NBSP
APOS = "'’ʼ"
_SP = f"[{SPACES}]"
_AP = f"[{APOS}]"

NUMBER_RE = re.compile(
    rf"(?:(?<![\w.,{APOS}⟦\-−])(?P<sign>[-−]))?"
    r"(?<![\d⟦])"                                                         # digit boundary
    r"(?P<body>"
    rf"(?<!\d{_SP})[1-9]\d{{0,2}}(?:{_SP}\d{{3}}(?!\d))+(?:[.,]\d+(?![.,{APOS}]?\d))?"   # 1 200 / 1 200,50
    rf"|\d+(?:(?:[.,]|{_AP})\d+)*"                                        # 1'200.50 / 1.200,50 / 31.10.2026
    r")"
    r"(?!\d|⟧)"
)


@dataclass(frozen=True)
class NumToken:
    start: int
    end: int
    raw: str
    values: tuple[str, ...]      # canonical value(s); a date gives several


def _dec(int_part: str, frac: str) -> str:
    int_part = int_part.lstrip("0") or "0"
    frac = frac.rstrip("0")
    return f"{int_part}.{frac}" if frac else int_part


def _is_group_lead(g: str) -> bool:
    return 1 <= len(g) <= 3 and not (len(g) > 1 and g[0] == "0") and g != "0"


def canon(body: str) -> list[str]:
    """Canonical value(s) of one number token (without sign)."""
    s = body
    for ch in SPACES:
        s = s.replace(ch, "'")
    for ch in APOS:
        s = s.replace(ch, "'")
    parts = re.split(r"([.,'])", s)
    groups, seps = parts[0::2], parts[1::2]
    if not seps:
        return [groups[0]]
    # apostrophe thousands, optionally followed by one decimal separator
    if "'" in seps:
        n_ap = 0
        while n_ap < len(seps) and seps[n_ap] == "'":
            n_ap += 1
        rest = seps[n_ap:]
        ok = (n_ap > 0 and _is_group_lead(groups[0]) and all(len(g) == 3 for g in groups[1:n_ap + 1])
              and len(rest) <= 1 and "'" not in rest)
        if ok:
            ip = "".join(groups[:n_ap + 1])
            return [_dec(ip, groups[-1])] if rest else [ip]
        return [g for g in groups if g]
    kinds = set(seps)
    if kinds == {".", ","}:
        dec = seps[-1]
        th = "," if dec == "." else "."
        if seps.count(dec) == 1 and _is_group_lead(groups[0]) and all(len(g) == 3 for g in groups[1:-1]) \
                and all(sp == th for sp in seps[:-1]):
            return [_dec("".join(groups[:-1]), groups[-1])]
        return [g for g in groups if g]
    if kinds == {","}:
        if len(seps) == 1:
            return [_dec(groups[0], groups[1])]
        return [g for g in groups if g]
    # only dots
    if len(seps) == 1:
        a, b = groups
        if len(b) == 3 and _is_group_lead(a):
            return [a + b]                        # 1.200 -> 1200 (thousands dot, see module doc)
        return [_dec(a, b)]
    if _is_group_lead(groups[0]) and all(len(g) == 3 for g in groups[1:]):
        return ["".join(groups)]                  # 1.200.000
    return [g for g in groups if g]               # 31.10.2026 -> 31, 10, 2026 (verbatim)


def tokens(text: str) -> list[NumToken]:
    out = []
    for m in NUMBER_RE.finditer(text):
        vals = canon(m.group("body"))
        if m.group("sign"):
            vals = ["-" + vals[0]] + vals[1:]
        out.append(NumToken(m.start(), m.end(), m.group(0), tuple(vals)))
    return out


def numbers(text: str) -> Counter:
    """Multiset of canonical numbers in ``text``."""
    c: Counter = Counter()
    for t in tokens(text):
        c.update(t.values)
    return c


def diff(source: str, output: str) -> tuple[Counter, Counter]:
    """(missing, inserted): numbers of ``source`` absent from ``output`` and vice versa."""
    a, b = numbers(source), numbers(output)
    return a - b, b - a


def amount_value(body: str) -> tuple[str, str] | None:
    """Split a single amount into (francs, cents) strings, e.g. ``1'200.50`` -> ("1200", "50").
    Returns None for dates/multi-part tokens."""
    vals = canon(body)
    if len(vals) != 1:
        return None
    v = vals[0]
    if "." in v:
        ip, frac = v.split(".", 1)
        return ip, (frac + "0")[:2] if len(frac) < 2 else frac
    return v, ""
