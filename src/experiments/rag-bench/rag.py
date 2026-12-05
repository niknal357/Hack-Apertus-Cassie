"""Retrieval for the CSS voicebot: the simplest recipe that held up in the bench (see README.md).

    spoken question ─ bge-m3 dense search → 30 candidates ─ bge-reranker-v2-m3 → pack ~350 words / ≤6 chunks
                    └ (optional) Apertus 8B rewrite to Standard German ─ same reranker ─ keep the higher score

Index: German css.ch pages and PDF texts (without reports, magazines, job pages) cut at headings into
chunks of ~120 words (a target: page and PDF chunks reach ~180; digest entries up to ~400), plus the 14 digests as Q&A / glossary / fact entries (12,966 entries).
The word budget counts passage text, not the one-line headers, and always admits the best eligible chunk (the top one
may be skipped when advice filtering leaves under 8 words).
Both models are open weights (bge-m3: MIT, bge-reranker-v2-m3: Apache-2.0) and run locally; with
rewrite=False retrieval makes no gateway call at all.

    from rag import RAG
    rag = RAG()                                   # ~30 s first time (embeds the index, cached), seconds after
    r = rag.retrieve("Wie vill mues i sälber zale wenn i is Spital mues?")
    r["packet"]        # text block for the answering model (advice sentences removed)
    r["sources"]       # [{"title", "url"}] to cite
    r["nothing_fits"]  # True when even the best chunk scores very low: hand over instead of answering
    r["timings"]       # seconds per step

    python rag.py "Zahlt die CSS meine Brille?"
"""
from __future__ import annotations

import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import corpus as C
import llm as L
import retrievers as R

# Top reranker score below this: no usable passage. Calibrated on the dev split so that ~98 % of
# answerable questions pass (the score scale differs with and without the rewrite).
NOTHING_FITS = {False: 0.02, True: 0.10}


class RAG:
    def __init__(self, scope: str = "core", digests: bool = True, max_words: int = 120,
                 embedder: str = "bge-m3", reranker: str = "bge-reranker-v2-m3",
                 rewrite: bool = False, rewrite_model: str = L.M8):
        t = time.time()
        self.chunks = C.chunk_sections(C.load_docs(scope), max_words=max_words)
        if digests:
            self.chunks += C.digest_chunks(max_words=max_words)
        self.view = [C.chunk_view(c) for c in self.chunks]          # what search and reranker read
        self.safe = [C.strip_advice(c["text"]) for c in self.chunks]  # what the answering model may see
        self._norm = [re.sub(r"\W", "", c["text"].lower()) for c in self.chunks]
        tag = f"{scope}{'+dig' if digests else ''}-sec{max_words}"
        self.dense = R.Dense(embedder, self.view, tag)
        self.rr = R.Reranker(reranker)
        self.use_rewrite, self.rewrite_model = rewrite, rewrite_model
        self.pool = ThreadPoolExecutor(2) if rewrite else None
        print(f"RAG ready: {len(self.chunks)} chunks in {time.time() - t:.1f}s", file=sys.stderr)

    def _rewrite(self, q: str) -> str:
        try:
            txt, _ = L.rewrite(q, self.rewrite_model)
            return txt or q
        except RuntimeError:
            return q

    def retrieve(self, question: str, n: int = 30, budget_words: int = 350, max_chunks: int = 6) -> dict:
        tm = {}
        t0 = time.perf_counter()
        fut = self.pool.submit(self._rewrite, question) if self.use_rewrite else None   # runs while we search
        t = time.perf_counter()
        cands = R.top(self.dense.scores_many([question])[0], n)
        tm["dense"] = time.perf_counter() - t
        t = time.perf_counter()
        s = self.rr.score(question, [self.view[i] for i in cands])
        tm["rerank"] = time.perf_counter() - t
        rewrite, used_rewrite = question, False
        if fut is not None:
            t = time.perf_counter()
            try:
                rewrite = fut.result(timeout=3)
            except TimeoutError:          # slow gateway: keep the ranking we already have
                fut.cancel()              # a rewrite still queued must not run after we return
                rewrite = question
            tm["wait_rewrite"] = time.perf_counter() - t
            if rewrite != question:
                used_rewrite = True
                t = time.perf_counter()
                s = np.maximum(s, self.rr.score(rewrite, [self.view[i] for i in cands]))
                tm["rerank_rewrite"] = time.perf_counter() - t
        order = [cands[i] for i in np.argsort(-s, kind="stable")]
        chosen, seen, words = [], set(), 0
        for i in order[:20]:
            if len(chosen) >= max_chunks:
                break
            w = len(self.safe[i].split())
            if w < 8 or self._norm[i] in seen or (chosen and words + w > budget_words):
                continue
            chosen.append(i); seen.add(self._norm[i]); words += w
        tm["total"] = time.perf_counter() - t0
        top = float(s.max())
        packet = "\n\n".join(f"[{k}] {C.header(self.chunks[i])}\n{self.safe[i]}" for k, i in enumerate(chosen, 1))
        sources = []
        for i in chosen:
            for url in self.chunks[i].get("urls") or [self.chunks[i]["url"]]:   # digest groups cite several pages
                src = {"title": C.header(self.chunks[i]), "url": url}
                if src not in sources:
                    sources.append(src)
        return {"question": question, "rewrite": rewrite, "packet": packet, "sources": sources, "top_score": top,
                "nothing_fits": top < NOTHING_FITS[used_rewrite], "chunk_ids": chosen, "words": words,
                "timings": {k: round(v, 3) for k, v in tm.items()}}


if __name__ == "__main__":
    rag = RAG()
    for q in sys.argv[1:] or ["Wie vill mues i sälber zale wenn i is Spital mues?"]:
        r = rag.retrieve(q)
        print(f"\n{q}\n  top score {r['top_score']:.2f}, nothing fits: {r['nothing_fits']}, {r['words']} words, {r['timings']}")
        print("  " + r["packet"].replace("\n", "\n  "))
