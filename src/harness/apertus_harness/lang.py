"""Tiny stopword-based language guess for DE/FR/IT/EN (enough to flag answer-language drift)."""

from __future__ import annotations

import re
import unicodedata

# language-exclusive markers only (homographs like in/an/la/le/un/die/con are left out)
_STOP = {
    "de": "der das und ist nicht ein eine zu den von mit sich auf für dem im auch es werden wird oder bei nach wie kann sind wurde hat des am".split(),
    "fr": "de les et est des une du pour que qui dans pas sur au par avec ce plus sont ou être peut aux".split(),
    "it": "il lo gli è di che non una per del della sono nel alla dei anche come può essere sul ha".split(),
    "en": "the and is of to that it for not on with as are be this by or can from at which was has".split(),
}
_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)


def words(text: str) -> list[str]:
    return _WORD.findall(text.lower())


def fold(token: str) -> str:
    """Strip diacritics and map German umlauts, so 'Kündigung' ~ 'kundigung' ('ue' spellings are not folded)."""
    t = token.lower().replace("ä", "a").replace("ö", "o").replace("ü", "u").replace("ß", "ss")
    return "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))


def guess(text: str) -> str | None:
    ws = words(text)
    if len(ws) < 4:
        return None
    scores = {lang: sum(w in set(sw) for w in ws) for lang, sw in _STOP.items()}
    ranked = sorted(scores.values(), reverse=True)
    best = max(scores, key=scores.get)
    if ranked[0] < 2 or ranked[0] == ranked[1]:
        return None  # too little signal, or a tie: indeterminate
    return best
