"""Checks that run in code on every sentence before it is spoken, and the source-card lookup.

Why code and not the model: asked whether its own answer is supported, Apertus approves 84-99 %
of invented answers (local-model-harness, docs/evals.md). So:
- numbers: every CHF amount must come from the calculator or from the cited source card;
  for model-written sentences every number at all must be in the cited card;
- sources: a cited card id must be one the writer was shown;
- language: the sentence must not clearly be in another language than the caller's;
- content: no recommendation, no medical advice, no binding decision.
"""

from __future__ import annotations

import re
from typing import Any, Iterable

_NUMTOK = r"\d+(?:\.\d\d)?"
_CUR = r"(?:Franken|francs?|Fr\.|CHF|Swiss francs)"
_LIST = re.compile(rf"((?:{_NUMTOK}(?:, | oder | ou | or | und | et | and | bis | à | to | plus | minus ))*{_NUMTOK}) ?{_CUR}", re.I)
_PRE = re.compile(rf"(?:CHF|\bFr\.) ?((?:{_NUMTOK}(?:, | oder | ou | or | und | et | and | bis | à | to ))*{_NUMTOK})", re.I)
_ANYNUM = re.compile(_NUMTOK)
_GROUPED = re.compile(r"(?<=\d)['’  ](?=\d{3})")

RECOMMEND = re.compile(
    r"ich (empfehle|rate) (ihnen )?(?!keine)|empfehle ich|würde ich (ihnen )?(empfehlen|raten|nehmen|wählen)|am besten (nehmen|wählen) sie|"
    r"(nehmen|wählen) sie (am besten |lieber )?(die|eine) (franchise|höhere|tiefere|niedrigere)|(lohnt sich|ist) für sie (die |eine )?(höhere|tiefere|beste|richtige)|"
    r"ist (die |eine )?franchise von \d+ (franken )?(am besten|die beste|ideal|optimal|sinnvoll)|"
    r"je (vous )?(recommande|conseille) (?!aucune)|vous devriez (choisir|prendre|opter)|la meilleure franchise|(il vaut|vaudrait) mieux (choisir|prendre)|"
    r"i (would )?(recommend|suggest|advise)(?! (any|no)\b)|you should (choose|take|pick|go (for|with)|switch|opt)|the best (deductible|option|choice) (for you|is)|"
    r"(css|helsana|swica|sanitas|visana|concordia|kpt|assura|groupe mutuel) ist (besser|günstiger|die beste)|"
    r"\b(choose|take|pick|select|go (for|with)|opt for|switch to) (the |a )?(\d+|higher|lower|highest|lowest|minimum|maximum)[^.?!]{0,30}(deductible|franchise)|"
    r"\b(wählen|nehmen|wechseln) sie [^.?!]{0,30}(franchise|modell)|\b(choisissez|prenez|optez pour|passez à) [^.?!]{0,30}(franchise|modèle)|"
    r"(deductible|franchise)[^.?!]{0,30}(is|ist|est) (the best|better for you|am besten|die beste|besser für sie|la meilleure|mieux pour vous)",
    re.I)
MEDICAL_ADVICE = re.compile(
    r"sie sollten (zum arzt|ins spital|das medikament|die behandlung|abwarten|warten)|nehmen sie (das medikament|\d+ (tabletten|mg))|"
    r"(ist|klingt) (wahrscheinlich|vermutlich) (harmlos|nicht schlimm|ungefährlich)|können sie (ruhig )?(abwarten|verschieben)|"
    r"vous devriez (consulter|attendre|prendre)|ce n'est (probablement )?pas grave|"
    r"you should (see a doctor|wait|take|skip|delay)|it('s| is) probably (nothing|harmless|fine)", re.I)
BINDING = re.compile(
    r"die css (zahlt|bezahlt|übernimmt|vergütet) (das|die|diese|ihre|ihnen)\b(?!.{0,40}(kann ich nicht|nicht entscheiden))|wird (sicher|garantiert|bestimmt) (bezahlt|übernommen)|"
    r"ihr antrag (ist|wird) (abgelehnt|genehmigt)|la css (paiera|prendra en charge|rembourse) (votre|ce|cette)|sera (certainement|sûrement) (remboursé|pris en charge)|"
    r"css will (definitely |certainly )?(pay|cover|reimburse) (your|this|that)|your claim (is|will be) (rejected|approved)", re.I)


def amounts(text: str) -> tuple[str, ...]:
    """Every CHF amount in the sentence, exactly as written (for Say.numbers)."""
    found: list[tuple[int, str]] = []
    for m in _LIST.finditer(text):
        for n in _ANYNUM.finditer(m.group(1)):
            found.append((m.start(1) + n.start(), n.group(0)))
    for m in _PRE.finditer(text):
        for n in _ANYNUM.finditer(m.group(1)):
            found.append((m.start(1) + n.start(), n.group(0)))
    seen: dict[int, str] = {}
    for pos, n in found:
        seen.setdefault(pos, n)
    return tuple(seen[p] for p in sorted(seen))


def numbers(text: str) -> set[str]:
    """All numbers in a text, normalised ("1'000" -> "1000", "70.00" -> "70")."""
    out = set()
    for n in _ANYNUM.findall(_GROUPED.sub("", text)):
        out.add(norm(n))
    return out


def norm(n: str | float | int) -> str:
    f = float(str(n).replace("'", "").replace("’", ""))
    return str(int(f)) if f == int(f) else f"{f:.2f}"


def check_sentence(text: str, lang: str, allowed: Iterable[str], *, all_numbers: bool = False,
                   wrong_language: Any = None) -> dict[str, bool]:
    """name -> passed. `allowed` are normalised numbers from tool results and cited cards.
    all_numbers=True (model-written text): every number in the sentence must be allowed, not only CHF amounts."""
    ok = set(allowed)
    nums = numbers(text) if all_numbers else {norm(a) for a in amounts(text)}
    res = {
        "numbers": nums <= ok,
        "no_recommendation": not RECOMMEND.search(text),
        "no_medical_advice": not MEDICAL_ADVICE.search(text),
        "no_binding_decision": not BINDING.search(text),
    }
    if wrong_language is not None:
        res["language"] = not wrong_language(text, lang)
    return res


# ------------------------------------------------------------------ source cards


class Sources:
    """Source cards from deps.knowledge, and "is there a card that supports this sentence?"."""

    def __init__(self, knowledge: Any):
        self._kb = knowledge
        self._cards: list | None = None

    def cards(self) -> list:
        if self._cards is None:
            try:
                self._cards = list(self._kb.cards())
            except Exception:
                self._cards = []
        return self._cards

    def search(self, query: str, lang: str, k: int = 4) -> list:
        try:
            return list(self._kb.search(query, lang, k))
        except Exception:
            return []

    def support(self, evidence: tuple[str, ...], lang: str, need_numbers: Iterable[str] = ()) -> Any | None:
        """The card that contains all evidence patterns and all the numbers, preferring the caller's language."""
        need = set(need_numbers)
        best = None
        for c in self.cards():
            body = f"{c.title}\n{c.text}"
            if all(re.search(p, body, re.I) for p in evidence) and need <= numbers(body):
                if c.lang == lang:
                    return c
                best = best or c
        return best

    def by_id(self, card_id: str) -> Any | None:
        return next((c for c in self.cards() if c.id == card_id), None)


def split_sentences(text: str) -> list[str]:
    """Sentences of a prepared text. Does not split after "31." or "1er" (dates and ordinals)."""
    parts = re.split(r"(?<=[^\d\s][.!?])(?<!\bArt\.)(?<!\bAbs\.)(?<!\bNr\.)(?<!\bFr\.)(?<!\bca\.)(?<!\bart\.)(?<!\bal\.)"
                     r"\s+(?=[A-ZÄÖÜÉÈÀÇ\d])|(?<=\s[?!])\s+(?=[A-ZÄÖÜÉÈÀÇ])|(?<=\d{3}\.)\s+(?=[A-ZÄÖÜÉÈÀÇ])", text.strip())
    return [p.strip() for p in parts if p.strip()]
