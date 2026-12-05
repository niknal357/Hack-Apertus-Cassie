"""Load the rule cards and render them the way the model sees them. Standard library only.

    from knowledge.cards.view import load, model_view, search_doc
    pinned, searchable = load(today="2026-12-04")
    prompt_block = "\n\n".join(model_view(c, n) for n, c in enumerate(pinned + hits, 1))

The model sees only `[n] title (source, validity)`, the text and the limits. Everything else (amounts, owns,
quotes, asks, aliases, visual, handover) is for code: the CHF check, the sources card on screen, search.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
CARDS = HERE / "cards.json"


def _valid_on(card: dict, day: str) -> bool:
    v = card.get("valid") or {}
    # Cards whose validity follows the treatment date stay searchable: the text itself names the dates.
    if v.get("basis") != "today":
        return True
    return (v.get("from") or "0000") <= day <= (v.get("to") or "9999")


def load(today: str | None = None, path: Path = CARDS) -> tuple[list[dict], list[dict]]:
    """Return (pinned cards, searchable cards) valid on `today` (ISO date, default: the real date)."""
    day = today or date.today().isoformat()
    cards = [c for c in json.loads(path.read_text(encoding="utf-8"))["cards"] if _valid_on(c, day)]
    pinned = [c for c in cards if c.get("pinned")]
    searchable = [c for c in cards if not c.get("pinned") and c.get("search", True)]
    return pinned, searchable


def source_line(card: dict) -> str:
    s = card["sources"][0]
    who = s.get("cites") or s["label"]
    v = card.get("valid") or {}
    if v.get("from") and v.get("to"):
        return f"{who}; gilt {v['from']} bis {v['to']}"
    if v.get("from") and v["from"] > "2026-01-01":
        return f"{who}; gilt ab {v['from']}"
    return who


def model_view(card: dict, n: int) -> str:
    """What the model gets for one card."""
    out = f"[{n}] {card['title']} ({source_line(card)})\n{card['text']}"
    if card.get("limits"):
        out += f"\nGrenzen: {card['limits']}"
    return out


def eligible(card: dict, query: str) -> bool:
    """A card with `only_if` may come from search only when the query contains one of those words (e.g. the
    Multimed cap only when the caller names a model), so a special-case amount never reaches a general question."""
    words = card.get("only_if")
    return not words or any(w in query.lower() for w in words)


def search_doc(card: dict) -> str:
    """What the retriever indexes: the visible text plus the questions and aliases (de, gsw, fr, it, en, STT forms)."""
    return " \n".join([card["title"], card["text"], card.get("limits", ""), " | ".join(card.get("asks", [])),
                       " | ".join(card.get("aliases", []))])
