"""RAG bench: which chunking, search, query rewrite and reranker put the answer into a small context?

Scoring is independent of chunking: a passage "holds" an evidence quote when at least 60 % of the quote's
16-letter shingles (letters and digits only, so PDF word breaks and markup do not matter) occur in it.

    .venv/bin/python bench.py stage1                      # chunkings x first-stage searches x query variants (dev)
    .venv/bin/python bench.py rerank_stage dev all-sec120  # rerankers on top of first stages

The later tables (final index, ablation, end-to-end) were produced by short driver snippets on top of
retrieve(), pack() and e2e.run(); results/ holds their per-question output.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import time
from pathlib import Path

import numpy as np

import corpus as C
import llm as L
import retrievers as R

HERE = Path(__file__).parent
RES = HERE / "results"
RES.mkdir(exist_ok=True)
SH = 16


# ------------------------------------------------------------------------------------------ data
def load_questions():
    rows = [json.loads(l) for f in sorted((HERE / "testset").glob("part*.jsonl")) for l in open(f, encoding="utf-8") if l.strip()]
    for r in rows:
        r["split"] = "dev" if int(hashlib.md5(r["id"].encode()).hexdigest(), 16) % 2 == 0 else "test"
        r["answerable"] = r.get("answerable", True)
        if r["answerable"]:
            r["ev_sh"] = [shingles(e) for e in r["evidence"]]
    return rows


def alnum(t: str) -> str:
    return re.sub(r"[^a-z0-9äöüßéèàç]", "", t.lower().replace("­", ""))


def shingles(t: str) -> list[str]:
    a = alnum(C.clean(t))
    return [a[i:i + SH] for i in range(0, max(1, len(a) - SH + 1), 4)] or [a]


def coverage(ev_sh: list[str], text_alnum: str) -> float:
    return sum(s in text_alnum for s in ev_sh) / len(ev_sh)


def holds(q, text_alnum: str, thr=0.6) -> bool:
    return all(coverage(e, text_alnum) >= thr for e in q["ev_sh"])


# ------------------------------------------------------------------------------------------ index
class Index:
    """One chunking of the corpus with its searchers (built lazily, cached in memory)."""

    def __init__(self, name: str, chunks: list[dict], repaired: bool = False, vocab=None):
        self.name, self.chunks = name, chunks
        view = [C.chunk_view(c) for c in chunks]
        if repaired:
            view = [C.repair(v, vocab) for v in view]
        self.view = view
        self.alnum = [alnum(c["text"]) for c in chunks]
        self._s = {}

    def searcher(self, kind: str):
        if kind not in self._s:
            t = time.time()
            if kind == "bm25w":
                self._s[kind] = R.BM25(self.view, R.tok_words)
            elif kind == "bm25g":
                self._s[kind] = R.BM25(self.view, R.tok_grams)
            else:
                self._s[kind] = R.Dense(kind, self.view, self.name)
            print(f"  [{self.name}] built {kind} in {time.time() - t:.1f}s", flush=True)
        return self._s[kind]

    def rank(self, kind: str, queries: list[str], k=100) -> list[list[int]]:
        s = self.searcher(kind)
        if kind.startswith("bm25"):
            return [R.top(s.scores(q), k) for q in queries]
        out = []
        for i in range(0, len(queries), 256):
            S = s.scores_many(queries[i:i + 256])
            out += [R.top(row, k) for row in S]
        return out


_IDX: dict[str, Index] = {}


def get_index(name: str) -> Index:
    """name: <scope>-<chunker><size>[-rep], e.g. all-sec120, core-sec80-rep, all-win100."""
    if name not in _IDX:
        scope, ch, *rest = name.split("-")
        docs = C.load_docs(scope.replace("+dig", ""))
        n = int(re.sub(r"\D", "", ch))
        chunks = C.chunk_sections(docs, max_words=n) if ch.startswith("sec") else C.chunk_windows(docs, size=n, stride=n // 2)
        if "+dig" in scope:
            chunks += C.digest_chunks(max_words=n)
            for i, c in enumerate(chunks):
                c["id"] = i
        vocab = C.build_vocab(d["text"] for d in docs) if "rep" in rest else None
        _IDX[name] = Index(name, chunks, repaired="rep" in rest, vocab=vocab)
        print(f"[{name}] {len(chunks)} chunks, mean {np.mean([len(c['text'].split()) for c in chunks]):.0f} words", flush=True)
    return _IDX[name]


# ------------------------------------------------------------------------------------------ query variants
def query_texts(qs, variant: str) -> list[str]:
    if variant == "q":
        return [q["q"] for q in qs]
    kind, model = {"rw8": ("rewrite", L.M8), "rw70": ("rewrite", L.M70), "hyde8": ("hyde", L.M8),
                   "q+rw8": ("rewrite", L.M8), "q+hyde8": ("hyde", L.M8), "q+rw70": ("rewrite", L.M70)}[variant]
    t = L.cached_transform(kind, model, qs, R.CACHE)
    if variant.startswith("q+"):
        return [q["q"] + "\n" + (t[q["id"]]["text"] or "") for q in qs]
    return [t[q["id"]]["text"] or q["q"] for q in qs]


# ------------------------------------------------------------------------------------------ metrics
KS = (1, 3, 5, 10, 20, 50)


def first_hit(q, idx: Index, ranking: list[int], depth=50) -> int | None:
    for r, i in enumerate(ranking[:depth]):
        if holds(q, idx.alnum[i]):
            return r
    return None


def pack(idx: Index, ranking: list[int], budget_words: int = 350, max_chunks: int = 4) -> list[int]:
    """Best chunks in rank order, skipping exact duplicates, until the word budget or chunk count is reached."""
    out, seen, words = [], set(), 0
    for i in ranking:
        if len(out) >= max_chunks:
            break
        if idx.alnum[i] in seen:
            continue
        w = len(idx.chunks[i]["text"].split())
        if out and words + w > budget_words:
            continue
        out.append(i); seen.add(idx.alnum[i]); words += w
    return out


def packed_hit(q, idx: Index, ranking: list[int], budget_words: int, max_chunks: int) -> bool:
    return holds(q, "".join(idx.alnum[i] for i in pack(idx, ranking[:20], budget_words, max_chunks)))


def summarize(qs, idx, rankings, budget=(350, 4)):
    fh = [first_hit(q, idx, r) for q, r in zip(qs, rankings)]
    out = {f"@{k}": np.mean([h is not None and h < k for h in fh]) for k in KS}
    out["mrr10"] = np.mean([1 / (h + 1) if h is not None and h < 10 else 0 for h in fh])
    out["pack"] = np.mean([packed_hit(q, idx, r, *budget) for q, r in zip(qs, rankings)])
    return out, fh


def fmt_row(name, m):
    return f"| {name} | " + " | ".join(f"{100 * m[k]:.0f}" for k in ("@1", "@3", "@5", "@10", "@20", "@50", "pack")) + f" | {m['mrr10']:.2f} |"


HDR = "| config | @1 | @3 | @5 | @10 | @20 | @50 | 350w | MRR@10 |\n|---|---|---|---|---|---|---|---|---|"


# ------------------------------------------------------------------------------------------ stages
def stage1(split="dev"):
    qs = [q for q in load_questions() if q["answerable"] and q["split"] == split]
    print(f"{len(qs)} {split} questions")
    lines, store = [HDR], {}
    indexes = ["all-sec60", "all-sec120", "all-sec200", "all-win100", "core-sec120", "all-sec120-rep"]
    searchers = ["bm25w", "bm25g", "bge-m3", "qwen3-emb-0.6b", "e5-large-instr"]
    variants = ["q", "rw8", "q+rw8", "hyde8", "q+hyde8"]
    for iname in indexes:
        idx = get_index(iname)
        ranks = {}
        for s in searchers:
            for v in (variants if iname == "all-sec120" else ["q", "q+rw8"]):
                try:
                    ranks[(s, v)] = idx.rank(s, query_texts(qs, v))
                except Exception as e:  # model missing etc.
                    print(f"  skip {s}/{v}: {e}", flush=True)
                    continue
                m, _ = summarize(qs, idx, ranks[(s, v)])
                lines.append(fmt_row(f"{iname} {s} {v}", m)); print(lines[-1], flush=True)
                store[f"{iname}|{s}|{v}"] = m
        # fusions
        fusions = {
            "rrf(bm25g,bge-m3)": [("bm25g", "q+rw8"), ("bge-m3", "q+rw8")],
            "rrf(bm25w,bm25g,bge-m3)": [("bm25w", "q+rw8"), ("bm25g", "q+rw8"), ("bge-m3", "q+rw8")],
            "rrf(bm25g,qwen06)": [("bm25g", "q+rw8"), ("qwen3-emb-0.6b", "q+rw8")],
            "rrf(bm25g,bge-m3,qwen06)": [("bm25g", "q+rw8"), ("bge-m3", "q+rw8"), ("qwen3-emb-0.6b", "q+rw8")],
            "rrf(bm25g,bge-m3,qwen06,e5)": [("bm25g", "q+rw8"), ("bge-m3", "q+rw8"), ("qwen3-emb-0.6b", "q+rw8"), ("e5-large-instr", "q+rw8")],
            "rrf(dense q + dense rw8 + bm25g q+rw8)": [("bge-m3", "q"), ("bge-m3", "rw8"), ("qwen3-emb-0.6b", "q"), ("bm25g", "q+rw8")],
        }
        for fname, parts in fusions.items():
            if not all(p in ranks for p in parts):
                continue
            fr = [R.rrf([ranks[p][j] for p in parts])[:100] for j in range(len(qs))]
            m, _ = summarize(qs, idx, fr)
            lines.append(fmt_row(f"{iname} {fname}", m)); print(lines[-1], flush=True)
            store[f"{iname}|{fname}"] = m
    (RES / f"stage1_{split}.md").write_text("\n".join(lines) + "\n")
    (RES / f"stage1_{split}.json").write_text(json.dumps(store, indent=1))


def first_stage(idx: Index, qs, spec: list[tuple[str, str]], k=100) -> list[list[int]]:
    """RRF over (searcher, query variant) pairs."""
    rs = [idx.rank(s, query_texts(qs, v), k) for s, v in spec]
    if len(rs) == 1:
        return rs[0]
    return [R.rrf([r[j] for r in rs])[:k] for j in range(len(qs))]


def rerank(idx: Index, qs, cands, model: str, qvariant="q", n=30, cache_tag=""):
    """Rerank the first n candidates. Returns (rankings, top scores, seconds per question). Scores cached."""
    rr = R.Reranker(model)
    qt = query_texts(qs, qvariant)
    f = R.CACHE / f"rr_{model}_{idx.name}_{qvariant}_{hashlib.md5(cache_tag.encode()).hexdigest()[:8]}.json"
    cache = json.loads(f.read_text()) if f.exists() else {}
    out, tops, secs = [], [], []
    for q, text, c in zip(qs, qt, cands):
        c = c[:n]
        key = q["id"]
        hit = cache.get(key)
        if hit and hit["ids"] == c:
            s = np.array(hit["s"]); sec = hit["sec"]
        else:
            t = time.time()
            s = rr.score(text, [idx.view[i] for i in c])
            sec = time.time() - t
            cache[key] = {"ids": c, "s": [float(x) for x in s], "sec": sec}
        order = [c[i] for i in np.argsort(-s, kind="stable")]
        out.append(order); tops.append(float(s.max()) if len(s) else 0.0); secs.append(sec)
    f.write_text(json.dumps(cache))
    return out, tops, secs


FIRST = [("bm25g", "q"), ("bge-m3", "q"), ("qwen3-emb-0.6b", "q")]


def retrieve(idx: Index, qs, mode="rrmax", n=30, reranker="bge-reranker-v2-m3", first=None):
    """The shipped recipe. Returns (rankings, top reranker score per question).
    mode "rr": rerank with the question; "rrmax": rerank with the question and with the 8B rewrite, keep the
    better score per chunk."""
    first = first or FIRST
    tag = "first:" + ",".join(f"{s}/{v}" for s, v in first)
    cands = first_stage(idx, qs, first)
    ra, ta, _ = rerank(idx, qs, cands, reranker, "q", n, tag)
    if mode == "rr":
        return ra, ta
    rb, tb, _ = rerank(idx, qs, cands, reranker, "rw8", n, tag)
    rr = R.Reranker(reranker)  # scores are cached; rebuild per-chunk max from the cache files
    fa = json.loads((R.CACHE / f"rr_{reranker}_{idx.name}_q_{hashlib.md5(tag.encode()).hexdigest()[:8]}.json").read_text())
    fb = json.loads((R.CACHE / f"rr_{reranker}_{idx.name}_rw8_{hashlib.md5(tag.encode()).hexdigest()[:8]}.json").read_text())
    out, tops = [], []
    for q in qs:
        a, b = fa[q["id"]], fb[q["id"]]
        s = np.maximum(np.array(a["s"]), np.array(b["s"]))
        out.append([a["ids"][i] for i in np.argsort(-s, kind="stable")]); tops.append(float(s.max()))
    del rr
    return out, tops


def auc(pos, neg):
    pos, neg = np.asarray(pos), np.asarray(neg)
    return float(np.mean([(p > neg).mean() + 0.5 * (p == neg).mean() for p in pos]))


def rerank_stage(split="dev", index="all-sec120"):
    allq = [q for q in load_questions() if q["split"] == split]
    qs = [q for q in allq if q["answerable"]]
    un = [q for q in allq if not q["answerable"]]
    idx = get_index(index)
    lines = [HDR]
    firsts = {
        "bm25g q+rw8": [("bm25g", "q+rw8")],
        "rrf(bm25g,bge-m3) q+rw8": [("bm25g", "q+rw8"), ("bge-m3", "q+rw8")],
        "rrf(bm25g,bge-m3,qwen06) q+rw8": [("bm25g", "q+rw8"), ("bge-m3", "q+rw8"), ("qwen3-emb-0.6b", "q+rw8")],
        "rrf(bm25g q+rw8, bge-m3 q, bge-m3 rw8)": [("bm25g", "q+rw8"), ("bge-m3", "q"), ("bge-m3", "rw8")],
    }
    for fname, spec in firsts.items():
        try:
            c_ans, c_un = first_stage(idx, qs, spec), first_stage(idx, un, spec)
        except Exception as e:
            print("skip", fname, e); continue
        m, _ = summarize(qs, idx, c_ans)
        lines.append(fmt_row(f"{fname} (no rerank)", m)); print(lines[-1], flush=True)
        for model in ("bge-reranker-v2-m3", "qwen3-rerank-0.6b", "qwen3-rerank-4b"):
            for qv in ("q", "rw8", "q+rw8"):
                for n in (30,):
                    try:
                        r_ans, top_a, secs = rerank(idx, qs, c_ans, model, qv, n, fname)
                        _, top_u, _ = rerank(idx, un, c_un, model, qv, n, fname)
                    except Exception as e:
                        print("skip", model, e); break
                    m, _ = summarize(qs, idx, r_ans)
                    lines.append(fmt_row(f"{fname} → {model} [{qv}] top{n}", m)
                                 + f" AUC none {auc(top_a, top_u):.2f}, {1000 * np.median(secs):.0f} ms")
                    print(lines[-1], flush=True)
    (RES / f"rerank_{split}_{index}.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
