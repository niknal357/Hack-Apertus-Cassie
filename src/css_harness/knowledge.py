"""The knowledge Cassie may use in one turn: the rule cards, plus CSS website passages when the neural retriever is on.

    kb = Knowledge(today="2026-12-05")
    src = kb.lookup("was zahle ich im spital")     # Sources: numbered [1]..[n], the pinned cards first

Rule cards (`knowledge/cards/cards.json`) own every core amount, date and fixed legal text. The pinned ones are in
every prompt, in the same order, so the gateway can cache that prefix. Up to `k` more come from search.

Search has two forms:
- default: BM25 over words and character 4-grams of each card's search document (text, real questions, aliases in
  de/gsw/fr/it/en). Standard library only, under a millisecond.
- only with `CASSIE_RAG=1`: `experiments/rag-bench/rag.py`, bge-m3 and bge-reranker-v2-m3, which also searches a
  local crawl of css.ch. The crawl is not in the repository; build it first (knowledge/css-website/README.md).
  Loaded once per process, in a thread; until it is ready, and whenever it cannot load (no crawl, no GPU packages),
  BM25 answers.
"""

from __future__ import annotations

import math
import os
import re
import sys
import threading
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from knowledge.cards.view import eligible, load, model_view, search_doc

from .checker import numbers

ROOT = Path(__file__).resolve().parent.parent
CRAWL = ROOT / "knowledge" / "css-website"  # the optional local crawl of css.ch, see its README
_WORD = re.compile(r"\w+")


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def _tokens(text: str) -> list[str]:
    words = _WORD.findall(_norm(text))
    grams = [w[i:i + 4] for w in words if len(w) > 4 for i in range(len(w) - 3)]
    return words + grams


class _BM25:
    def __init__(self, docs: list[str], k1: float = 1.2, b: float = 0.75):
        self.k1, self.b = k1, b
        self.tf = [Counter(_tokens(d)) for d in docs]
        self.dl = [sum(t.values()) or 1 for t in self.tf]
        self.avg = sum(self.dl) / (len(self.dl) or 1)
        df: Counter[str] = Counter()
        for t in self.tf:
            df.update(t.keys())
        n = len(docs)
        self.idf = {w: math.log(1 + (n - f + 0.5) / (f + 0.5)) for w, f in df.items()}

    def scores(self, query: str) -> list[float]:
        q = [w for w in Counter(_tokens(query)) if w in self.idf]
        out = []
        for tf, dl in zip(self.tf, self.dl):
            s = 0.0
            for w in q:
                f = tf.get(w, 0)
                if f:
                    s += self.idf[w] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * dl / self.avg))
            out.append(s)
        return out


@dataclass
class Source:
    """One numbered source in the prompt."""

    n: int
    id: str
    title: str
    text: str          # what the model sees
    url: str = ""
    card: dict | None = None  # the rule card; None for a website passage
    amounts: set[str] = field(default_factory=set)  # every number this source may back, as "300", "65.50"

    @property
    def fixed(self) -> bool:
        return bool(self.card and self.card.get("fixed"))


@dataclass
class Sources:
    items: list[Source]
    pinned: int               # how many of them are the pinned prefix

    def block(self, start: int = 0, end: int | None = None) -> str:
        return "\n\n".join(s.text for s in self.items[start:end])

    def get(self, n: int) -> Source | None:
        return self.items[n - 1] if 1 <= n <= len(self.items) else None

    def amounts(self) -> set[str]:
        return set().union(*(s.amounts for s in self.items)) if self.items else set()


def card_source(card: dict, n: int = 0) -> Source:
    amounts = {f"{a['chf']:g}" for a in card.get("amounts") or []} | numbers(card["text"] + " " + card.get("limits", ""))
    return Source(n, card["id"], card["title"], model_view(card, n), (card.get("sources") or [{}])[0].get("url", ""),
                  card, amounts)


class Knowledge:
    def __init__(self, today: str | None = None, rag: Any = None):
        self.pinned, self.searchable = load(today)
        self._bm25 = _BM25([search_doc(c) for c in self.searchable])
        self.rag = rag
        self.by_id = {c["id"]: c for c in self.pinned + self.searchable}

    def search(self, query: str, k: int = 3) -> list[dict]:
        scores = self._bm25.scores(query)
        if self.rag is not None:
            try:
                scores = self.rag.card_scores(query, self.searchable, scores)
            except Exception:  # noqa: BLE001 - the neural retriever is a bonus: BM25 still answers
                pass
        order = sorted(range(len(scores)), key=lambda i: -scores[i])
        return [self.searchable[i] for i in order if scores[i] > 0 and eligible(self.searchable[i], query)][:k]

    def lookup(self, query: str, k: int = 3) -> Sources:
        cards = self.pinned + self.search(query, k)
        items = [card_source(c, n) for n, c in enumerate(cards, 1)]
        if self.rag is not None:
            try:
                web = self.rag.passages(query)
            except Exception:  # noqa: BLE001
                web = []
            for p in web:
                n = len(items) + 1
                items.append(Source(n, f"web-{n}", p["title"], f"[{n}] {p['title']} (css.ch)\n{p['text']}", p["url"],
                                    None, numbers(p["text"])))
        return Sources(items, len(self.pinned))


# ---------------------------------------------------------------------------------------------- neural retriever


class Rag:
    """bge-m3 + bge-reranker-v2-m3 over the cards and the CSS website index (experiments/rag-bench)."""

    def __init__(self) -> None:
        sys.path.insert(0, str(ROOT / "experiments" / "rag-bench"))
        import rag as rag_bench  # noqa: PLC0415
        self._rag = rag_bench.RAG()

    def card_scores(self, query: str, cards: list[dict], bm25: list[float]) -> list[float]:
        """Rerank the 12 best BM25 cards; the rest keep a score below every reranked one."""
        top = sorted(range(len(cards)), key=lambda i: -bm25[i])[:12]
        rs = self._rag.rr.score(query, [search_doc(cards[i]) for i in top])
        out = [0.0] * len(cards)
        for i, s in zip(top, rs):
            out[i] = float(s) if s > 0.02 else 0.0
        return out

    def passages(self, query: str) -> list[dict]:
        """The website passages for a question; none when even the best one is far off. That says nothing about the
        cards, so Apertus is not told: told "no source fits", it refused questions the cards answer."""
        r = self._rag.retrieve(query, budget_words=250, max_chunks=3)
        out = []
        for part in r["packet"].split("\n\n"):
            head, _, body = part.partition("\n")
            out.append({"title": re.sub(r"^\[\d+\]\s*", "", head), "text": body, "url": ""})
        for p, s in zip(out, r["sources"]):
            p["url"] = s["url"]
        return [] if r["nothing_fits"] else out


_rag: Any = None
_rag_lock = threading.Lock()


def shared_rag() -> Any:
    """The process-wide neural retriever, or None when it is off or cannot load. Blocking: call it in a thread.

    Off unless `CASSIE_RAG=1`. It needs the local css.ch crawl in knowledge/css-website/pages; without it, BM25."""
    global _rag
    if os.environ.get("CASSIE_RAG", "").strip() != "1":
        return None
    with _rag_lock:
        if _rag is None:
            try:
                if next((CRAWL / "pages").rglob("*.md"), None) is None:
                    raise FileNotFoundError(f"no local css.ch crawl in {CRAWL.relative_to(ROOT)}/pages; "
                                            "to build one, see knowledge/css-website/README.md")
                _rag = Rag()
            except Exception as e:  # noqa: BLE001 - no crawl, no torch, no model: BM25 only
                print(f"css_harness: CASSIE_RAG=1 but the neural search is off, using BM25 ({type(e).__name__}: {e})",
                      file=sys.stderr)
                _rag = False
    return _rag or None
