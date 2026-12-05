"""Knowledge base of dated source cards loaded from `knowledge/*.json`. Implements `css_contract.KnowledgeBase`.

Each file is `{"_about": ..., "cards": [{id, title, text, url, lang, as_of, ...extra}]}`. Extra keys are kept
in `extra(card_id)`. Search is a small BM25 over title + text + keywords, preferring the caller's language.
"""

from __future__ import annotations

import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

from css_contract import SourceCard

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DIR = ROOT / "knowledge"
_WORD = re.compile(r"\w+", re.UNICODE)
_STOP = set("""der die das und oder ein eine einer eines ist sind im in am an auf zu zum zur von vom mit für fur
wie was wer ich sie du es er wir ihr den dem des nicht auch noch nur so wenn dann als bei
le la les un une des et ou est sont en au aux du de pour par que qui ne pas sur avec je vous
the a an and or is are of to in on for with what how i you it this that not
il lo gli una di da per che non con""".split())


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def tokens(s: str) -> list[str]:
    return [t for t in _WORD.findall(_norm(s)) if t not in _STOP and len(t) > 1]


class JsonKnowledgeBase:
    def __init__(self, directory: str | Path = DEFAULT_DIR, *, include: list[str] | None = None,
                 exclude_ids: set[str] | None = None):
        self.directory = Path(directory)
        self._cards: list[SourceCard] = []
        self._extra: dict[str, dict[str, Any]] = {}
        files = sorted(self.directory.glob("*.json"))
        if include is not None:
            files = [f for f in files if f.stem in include]
        for f in files:
            data = json.loads(f.read_text(encoding="utf-8"))
            for c in data.get("cards", []):
                if exclude_ids and c["id"] in exclude_ids:
                    continue
                if c["id"] in self._extra:
                    raise ValueError(f"duplicate card id {c['id']} in {f.name}")
                self._cards.append(SourceCard(id=c["id"], title=c["title"], text=c["text"], url=c["url"],
                                              lang=c.get("lang", "de"), as_of=c.get("as_of", "")))
                self._extra[c["id"]] = {k: v for k, v in c.items()
                                        if k not in ("id", "title", "text", "url", "lang", "as_of")}
        self._index()

    def _index(self) -> None:
        self._docs = []
        for c in self._cards:
            kw = " ".join(self._extra[c.id].get("keywords", []) or [])
            self._docs.append(Counter(tokens(f"{c.title} {c.title} {kw} {c.text}")))
        n = len(self._docs) or 1
        df: Counter[str] = Counter()
        for d in self._docs:
            df.update(d.keys())
        self._idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self._avg = sum(sum(d.values()) for d in self._docs) / n

    def cards(self) -> list[SourceCard]:
        return list(self._cards)

    def get(self, card_id: str) -> SourceCard | None:
        return next((c for c in self._cards if c.id == card_id), None)

    def extra(self, card_id: str) -> dict[str, Any]:
        return dict(self._extra.get(card_id, {}))

    def search(self, query: str, lang: str = "de", k: int = 4) -> list[SourceCard]:
        q = tokens(query)
        scored = []
        for c, d in zip(self._cards, self._docs):
            ln = sum(d.values()) or 1
            s = 0.0
            for t in q:
                f = d.get(t, 0)
                if f:
                    s += self._idf[t] * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * ln / self._avg))
            if s <= 0:
                continue
            if c.lang == lang:
                s *= 1.3
            elif c.lang != "de" and lang != c.lang:
                s *= 0.7
            if self._extra[c.id].get("kind") == "prepared_reply":
                s *= 0.8
            scored.append((s, c))
        scored.sort(key=lambda x: -x[0])
        return [c for _, c in scored[:k]]
