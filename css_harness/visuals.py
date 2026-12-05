"""Screen cards. Code builds every one of them from data it already holds; Apertus never writes a card.

| When                                   | Card                                   |
|----------------------------------------|----------------------------------------|
| a bill was calculated                  | `cost_split` + `calc_steps`            |
| sentences cited sources                | `sources`                              |
| the cited rule card declares a visual  | `key_facts`, or `cost_split` (example) |
| the deadline card was cited            | `deadline`                             |
| "which Franchise?"                     | `compare` (every level, same bill)     |
| logged in, own amounts were mentioned  | `profile`                              |
"""

from __future__ import annotations

from typing import Any

from . import calc, texts
from .knowledge import Source

_LABELS = {
    "de": {"levels": "Franchise-Stufen Erwachsene", "child": "Kinder, wählbar bis", "copay": "Selbstbehalt",
           "cap": "Höchstens pro Jahr", "cap_child": "Kinder, höchstens pro Jahr", "hospital": "Spitalbeitrag",
           "per_day": "pro Tag", "year": "Es zählt", "treatment": "das Behandlungsdatum", "chf": "Franken"},
    "fr": {"levels": "Franchises adultes", "child": "Enfants, au choix jusqu'à", "copay": "Quote-part",
           "cap": "Au maximum par an", "cap_child": "Enfants, au maximum par an", "hospital": "Contribution hospitalière",
           "per_day": "par jour", "year": "Ce qui compte", "treatment": "la date du traitement", "chf": "francs"},
    "it": {"levels": "Franchigie adulti", "child": "Bambini, a scelta fino a", "copay": "Aliquota percentuale",
           "cap": "Al massimo all'anno", "cap_child": "Bambini, al massimo all'anno", "hospital": "Contributo ospedaliero",
           "per_day": "al giorno", "year": "Conta", "treatment": "la data del trattamento", "chf": "franchi"},
    "en": {"levels": "Deductible levels, adults", "child": "Children, optional up to", "copay": "Co-payment",
           "cap": "At most per year", "cap_child": "Children, at most per year", "hospital": "Hospital contribution",
           "per_day": "per day", "year": "What counts", "treatment": "the date of treatment", "chf": "francs"},
}


def cost_cards(s: calc.Split, year: int, lang: str) -> list[tuple[str, dict]]:
    """The two cards of a calculation. `cost_split` keeps the fixed keys of the contract."""
    d = s.amounts()
    split = {"bill": d["bill"], "franchise_open": d["franchise_open"], "franchise_part": d["franchise_part"],
             "copay": d["copay"], "hospital": d["hospital"], "patient": d["patient"], "insurer": d["insurer"],
             "year": year, "assumptions": s.assumptions(), "notice": texts.fixed("calc_disclaimer", lang),
             "inputs": {"franchise": d["franchise"], "franchise_used": d["franchise_used"],
                        "copay_used": d["copay_used"], "copay_cap": d["cap"]}}
    return [("cost_split", split), ("calc_steps", {"steps": s.steps()})]


def sources_card(cited: list[Source]) -> tuple[str, dict] | None:
    if not cited:
        return None
    return "sources", {"sources": [{"id": s.id, "title": _source_title(s), "url": s.url} for s in cited]}


def _source_title(s: Source) -> str:
    if s.card is None:
        return f"css.ch: {s.title}"
    src = (s.card.get("sources") or [{}])[0]
    return src.get("cites") or src.get("label") or s.title


def card_visual(s: Source, lang: str, year: int) -> tuple[str, dict] | None:
    """The picture a rule card declares, built from the card's own amounts."""
    card = s.card or {}
    t = _LABELS[texts.lang_of(lang)]
    by = {}
    for a in card.get("amounts") or []:
        by.setdefault(a["what"], []).append(a["chf"])

    def chf(n: float) -> str:
        return f"{n:g} {t['chf']}"

    kind = card.get("visual")
    if card.get("id") == "reply-change-deadline":
        v = card.get("valid") or {}
        y = int((v.get("to") or f"{year}-12-31")[:4])
        return "deadline", {"for_year": y + 1, "lower": {"deadline": f"{y}-11-30"}, "higher": {"deadline": f"{y}-12-31"}}
    if kind == "franchise_levels":
        levels = by.get("franchise_ordinary", []) + by.get("level", [])
        facts = [{"label": t["levels"], "value": " / ".join(f"{n:g}" for n in levels) + f" {t['chf']}"}]
        if by.get("child_level_max"):
            facts.append({"label": t["child"], "value": chf(by["child_level_max"][0])})
    elif kind == "cap_bar":
        facts = [{"label": t["copay"], "value": "10 %"}]
        facts += [{"label": t[k2], "value": chf(by[k][0])} for k, k2 in (("cap_adult", "cap"), ("cap_child", "cap_child")) if by.get(k)]
    elif kind == "hospital_days":
        facts = [{"label": t["hospital"], "value": f"{chf(by.get('hospital_day', [calc.HOSPITAL_DAY])[0])} {t['per_day']}"}]
    elif kind == "year_split":
        facts = [{"label": t["year"], "value": t["treatment"]}]
    elif kind == "cost_split" and by.get("example_bill") and by.get("example_franchise"):
        f = by["example_franchise"][0]
        used = min(f, max(0, f - by["example_franchise_open"][0])) if by.get("example_franchise_open") else 0
        split = calc.split(by["example_bill"][0], f, used, 0)
        return cost_cards(split, year, lang)[0]
    else:
        return None
    return "key_facts", {"title": card["title"].split(":")[0], "facts": facts}


def compare_card(bill: float, child: bool = False) -> tuple[str, dict]:
    """The same bill at every Franchise level, calculated the same way. No ranking, no recommendation."""
    return "compare", {"bill": calc.fmt(calc.rappen(bill)), "rows": calc.compare(bill, child=child)}


def profile_card(p: Any, own: tuple[float, float] | None = None) -> tuple[str, dict]:
    """`own`: Franchise and co-payment paid once the bills calculated in this call are counted."""
    used, copay = own if own is not None else (p.franchise_used, p.copay_used)
    def n(x: float) -> float:
        return int(x) if float(x).is_integer() else round(float(x), 2)
    return "profile", {"year": p.year, "franchise": n(p.franchise), "franchise_used": n(used), "copay_used": n(copay),
                       "copay_cap": n(p.copay_cap)}


def emergency_card(lang: str, crisis: bool = False) -> tuple[str, dict]:
    title, label = texts.EMERGENCY_CARD[texts.lang_of(lang)]
    facts = [{"label": texts.CRISIS_LINE[texts.lang_of(lang)], "value": "143"}] if crisis else []
    return "key_facts", {"title": title, "facts": [*facts, {"label": label, "value": "144"}]}
