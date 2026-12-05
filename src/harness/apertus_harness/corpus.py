"""Load documents into stable-id chunks and search them with BM25 plus cross-language term expansion."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from . import lang

CHUNK_CHARS = 1400

# Small DE/FR/IT/EN expansion map for common Swiss admin/insurance/industry terms. Extend per brief
# with --terms file.json ({"term": ["synonym", ...]}). Keys and values are folded before matching.
DEFAULT_TERMS: dict[str, list[str]] = {
    "kundigung": ["resiliation", "disdetta", "termination", "cancellation"],
    "kundigungsfrist": ["delai de resiliation", "termine di disdetta", "notice period"],
    "frist": ["delai", "termine", "deadline"],
    "krankenversicherung": ["assurance maladie", "assicurazione malattie", "health insurance"],
    "grundversicherung": ["assurance de base", "assicurazione di base", "basic insurance"],
    "pramie": ["prime", "premio", "premium"],
    "franchise": ["franchigia", "deductible", "selbstbehalt"],
    "unfall": ["accident", "infortunio"],
    "vertrag": ["contrat", "contratto", "contract"],
    "gesetz": ["loi", "legge", "law", "act"],
    "artikel": ["article", "articolo"],
    "kanton": ["canton", "cantone"],
    "gemeinde": ["commune", "comune", "municipality"],
    "einwohner": ["habitants", "abitanti", "inhabitants", "population"],
    "stadt": ["ville", "citta", "city"],
    "schraube": ["vis", "vite", "screw"],
    "befestigung": ["fixation", "fissaggio", "fastening"],
    "norm": ["norme", "standard"],
    "anforderung": ["exigence", "requisito", "requirement"],
    "sicherheit": ["securite", "sicurezza", "safety"],
    "preis": ["prix", "prezzo", "price"],
    "kosten": ["couts", "costi", "costs"],
}


@dataclass(frozen=True)
class Chunk:
    id: str
    title: str
    url: str
    lang: str
    text: str


_EXPANSION_STOP = {"de", "di", "la", "le", "of", "the", "des", "del", "della", "der", "die", "das", "and"}
_TOK = re.compile(r"[^\W_]+", re.UNICODE)


def _tokens(text: str) -> list[str]:
    """Folded word and number tokens (numbers kept: years, article numbers, ids)."""
    return [lang.fold(w) for w in _TOK.findall(text.lower()) if len(w) > 1 or w.isdigit()]


def _split(text: str, size: int = CHUNK_CHARS) -> list[str]:
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    out, cur = [], ""
    for p in paras:
        while len(p) > size:  # hard-wrap giant paragraphs at a sentence or space
            cut = p.rfind(". ", 0, size)
            if cut <= size // 2:
                cut = p.rfind(" ", 0, size)
            cut = cut + 1 if cut > size // 2 else size
            if cur:
                out.append(cur)
                cur = ""
            out.append(p[:cut].strip())
            p = p[cut:].strip()
        if cur and len(cur) + len(p) + 2 > size:
            out.append(cur)
            cur = p
        else:
            cur = f"{cur}\n\n{p}" if cur else p
    if cur:
        out.append(cur)
    return out


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", lang.fold(s)).strip("-")[:40] or "doc"


class Corpus:
    def __init__(self, chunks: list[Chunk], terms: dict[str, list[str]] | None = None, embedder=None):
        from rank_bm25 import BM25Plus  # BM25Plus keeps scores positive in tiny corpora (Okapi IDF can go <= 0)

        if not chunks:
            raise ValueError("corpus is empty")
        dup = {c.id for c in chunks if sum(1 for d in chunks if d.id == c.id) > 1}
        if dup:
            raise ValueError(f"duplicate chunk ids: {sorted(dup)[:5]}")
        self.chunks = chunks
        self.by_id = {c.id: c for c in chunks}
        docs = [_tokens(f"{c.title} {c.text}") for c in chunks]
        self._sets = [set(d) for d in docs]
        self._bm25 = BM25Plus(docs)
        # synonym groups keyed by folded token sequences (phrases work in both directions)
        self.terms: dict[tuple[str, ...], list[str]] = {}
        for k, vs in {**DEFAULT_TERMS, **(terms or {})}.items():
            group = [" ".join(_tokens(x)) for x in [k, *vs]]
            for g in group:
                key = tuple(g.split())
                if key:
                    self.terms.setdefault(key, [])
                    self.terms[key] += [x for x in group if x != g and x not in self.terms[key]]
        self._max_ngram = max((len(k) for k in self.terms), default=1)
        # optional dense side (open-weights embedding model); BM25-only when absent or unreachable
        self.embedder, self._vecs, self.dense_error = embedder, None, ""
        if embedder is not None:
            try:
                self._vecs = embedder.embed([f"{c.title}\n{c.text}" for c in chunks])
            except Exception as e:  # noqa: BLE001 - never let the helper take retrieval down
                self.dense_error = f"{type(e).__name__}: {e}"[:200]

    # ------------------------------------------------------------------ loading
    @classmethod
    def from_path(cls, path: str | Path, terms_file: str | Path | None = None, embedder=None) -> "Corpus":
        path = Path(path)
        files = sorted(p for p in ([path] if path.is_file() else path.rglob("*"))
                       if p.suffix.lower() in {".txt", ".md", ".pdf", ".jsonl"})
        root = path.parent if path.is_file() else path
        chunks: list[Chunk] = []
        for f in files:
            rel = f.relative_to(root).with_suffix("")
            chunks += cls._load_file(f, "-".join(rel.parts))
        terms = json.loads(Path(terms_file).read_text()) if terms_file else None
        return cls(chunks, terms, embedder)

    @staticmethod
    def _load_file(f: Path, stem_id: str | None = None) -> list[Chunk]:
        docs: list[tuple[str, str, str, str]] = []  # (stem, title, url, text)
        if f.suffix.lower() == ".jsonl":
            for i, line in enumerate(f.read_text().splitlines()):
                if line.strip():
                    d = json.loads(line)
                    docs.append((d.get("id") or f"{f.stem}-{i}", d.get("title", ""), d.get("url", ""), d["text"]))
        elif f.suffix.lower() == ".pdf":
            from pypdf import PdfReader

            text = "\n\n".join((p.extract_text() or "") for p in PdfReader(str(f)).pages)
            docs.append((stem_id or f.stem, f.stem, str(f), text))
        else:
            text = f.read_text()
            title, url = f.stem, str(f)
            lines = text.splitlines()
            if lines and lines[0].startswith("# "):
                title, lines = lines[0][2:].strip(), lines[1:]
            if lines and lines[0].lower().startswith("source:"):
                url, lines = lines[0].split(":", 1)[1].strip(), lines[1:]
            docs.append((stem_id or f.stem, title, url, "\n".join(lines)))
        out = []
        for stem, title, url, text in docs:
            for n, part in enumerate(_split(text)):
                out.append(Chunk(f"{_slug(stem)}#{n}", title, url, lang.guess(part) or "?", part))
        return out

    # ------------------------------------------------------------------ search
    def expand(self, query: str) -> list[str]:
        toks = _tokens(query)
        out = list(dict.fromkeys(toks))
        for n in range(1, self._max_ngram + 1):
            for i in range(len(toks) - n + 1):
                for syn in self.terms.get(tuple(toks[i:i + n]), []):
                    for t in syn.split():
                        if len(t) > 2 and t not in _EXPANSION_STOP and t not in out:
                            out.append(t)
        return out

    def lexical(self, query: str) -> list[int]:
        """Chunk indices ranked by BM25 over the expanded query; only chunks sharing a query term."""
        q = self.expand(query)
        if not q:
            return []
        qs = set(q)
        scores = self._bm25.get_scores(q)
        return sorted((i for i in range(len(scores)) if self._sets[i] & qs), key=lambda i: scores[i], reverse=True)

    DENSE_MIN = 0.25   # bge-multilingual-gemma2 on dev2: relevant questions >= 0.32, off-topic <= 0.14
    WEAK_BELOW = 0.20  # best match below this: tell the model the documents may not cover the question

    def dense(self, query: str, depth: int = 20) -> list[int]:
        return self.dense_scored(query, depth)[0]

    def dense_scored(self, query: str, depth: int = 20) -> tuple[list[int], float | None]:
        """(indices with similarity >= DENSE_MIN, best similarity or None when dense is unavailable)."""
        if self._vecs is None or not query.strip():
            return [], None
        try:
            qv = self.embedder.embed_query(query)
            sims = self._vecs @ qv  # dimension mismatch (stale cache) also lands in the BM25 fallback
        except Exception as e:  # noqa: BLE001 - circuit breaker: one failure turns dense off for this corpus
            self.dense_error = f"{type(e).__name__}: {e}"[:200]
            self._vecs = None
            return [], None
        order = sims.argsort()[::-1][:depth]
        return [int(i) for i in order if sims[i] >= self.DENSE_MIN], float(sims[order[0]]) if len(order) else None

    def search(self, query: str, k: int = 4, rrf_k: int = 60) -> list[Chunk]:
        return self.search_with_signal(query, k, rrf_k)[0]

    def search_with_signal(self, query: str, k: int = 4, rrf_k: int = 60) -> tuple[list[Chunk], bool]:
        """Reciprocal-rank fusion of BM25 (with cross-language expansion) and dense hits above DENSE_MIN.
        Returns (chunks, weak): weak = the dense model finds nothing close (documents likely silent)."""
        lex = self.lexical(query)[:30]
        den, best = self.dense_scored(query)
        weak = best is not None and best < self.WEAK_BELOW
        if not den:
            return [self.chunks[i] for i in lex[:k]], weak
        score: dict[int, float] = {}
        for ranking in (lex, den):
            for r, i in enumerate(ranking):
                score[i] = score.get(i, 0.0) + 1.0 / (rrf_k + r + 1)
        ranked = sorted(score, key=lambda i: score[i], reverse=True)
        return [self.chunks[i] for i in ranked[:k]], weak

    def excerpt(self, text: str, query: str, size: int = 1400) -> str:
        """The ~size-char window of whole sentences with the most (expanded) query-term overlap."""
        if len(text) <= size:
            return text
        q = set(self.expand(query))
        sents = re.split(r"(?<=[.!?])\s+|\n+", text)
        best, best_score = "", -1.0
        for i in range(len(sents)):
            win, j = "", i
            while j < len(sents) and len(win) + len(sents[j]) + 1 <= size:
                win = f"{win} {sents[j]}".strip()
                j += 1
            if not win:
                win = sents[i][:size]
            toks = _tokens(win)
            score = sum(t in q for t in toks) + 0.1 * len(set(toks) & q)
            if score > best_score:
                best, best_score = win, score
        return best

    def get(self, chunk_id: str) -> Chunk | None:
        return self.by_id.get(chunk_id.strip().strip("[]"))
