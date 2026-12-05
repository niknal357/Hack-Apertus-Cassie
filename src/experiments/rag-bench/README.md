# RAG bench: retrieval for the CSS voicebot

4 Dec 2026. Which retrieval gets the answer into a **small** context (Apertus gets worse with long
prompts), fast enough for voice? 460 new test questions, 30+ retrieval variants, end-to-end check with
Apertus 70B answering.

**Needs a local crawl of css.ch.** The pages and PDF texts are not in the repository (CSS copyright).
Build them first: [`knowledge/css-website/README.md`](../../knowledge/css-website/README.md#rebuilding-the-crawl).
Without them `corpus.load_docs` stops with `CrawlMissing`, and the harness keeps BM25.

## Result

**Use `rag.py`:**

```
question ─ bge-m3 dense search → 30 candidates ─ bge-reranker-v2-m3 → ~350 words, ≤6 chunks (advice sentences removed)
           (optional, rewrite=True: Apertus 8B rewrite in parallel, reranked too, higher score kept)
```

Index: German css.ch pages + PDF texts (no annual reports, magazines, job pages), cut at headings into
chunks of ~120 words (target; page and PDF chunks reach ~180, digest entries ~400), plus the 14 digests as Q&A, glossary and fact entries (12,966 entries).
The ~350-word budget counts passage text without the one-line headers (rendered packets: median 368, p95 408, max 433 words) and
always admits the best eligible chunk, as in every benchmarked configuration.
Both models are open weights (bge-m3: MIT, bge-reranker-v2-m3: Apache-2.0) and run locally; by default
retrieval makes no gateway call.

| Held-out test split (203 answerable, 21 unanswerable) | Answer correct (70B, judged) | Unanswerable handled | Retrieval time (RTX 4080) |
|---|---|---|---|
| Team pipeline (`context-selection/pipeline.py`) | 87 % | 95 % | 0.78 s median |
| Full hybrid (BM25 + bge-m3 + Qwen3-Emb → rerank question & rewrite) | 93 % | 95 % | 0.28 s median |
| **`rag.py` (bge-m3 → rerank)** | **93 %** | 100 % | **0.08 s median, 0.12 s p95** |

On dev: `rag.py` 95 %, full hybrid 96 %, team 88 %. Paired over both splits, `rag.py` beats the team
pipeline on 41 questions and loses on 13 (sign test p < 0.001); against the full hybrid it is 9 vs 10
(p = 1.0), so the extra searchers and the rewrite were dropped. By style on test: plain 96, dialect 97,
speech recognition 96, indirect 85, French 89 %.

`rewrite=True` adds the 8B call (+0.17 s median) and helps dialect and French in the retrieval metric
(below) but not measurably end to end.

## What made the difference (dev split, "evidence in the 350-word context")

| Step | Evidence in context |
|---|---|
| Letter-group BM25 alone (≈ team search) | 43–47 % |
| bge-m3 dense alone | 60 % |
| BM25 + bge-m3 + Qwen3-Emb fused (RRF) | 61 % (answer in top 50: 92 %) |
| + bge-reranker-v2-m3 on top 30 | 70 % |
| + rerank also with the 8B rewrite, keep max | 72 % (dialect 51 → 63 %, French 50 → 62 %) |
| + 6 small chunks instead of 4 within 350 words | 76 % |

The verbatim metric undercounts: it cannot credit digest entries (paraphrased) or the same fact on
another page. The judged end-to-end numbers above are the real measure.

## Ablation (final index, dev / test)

| Variant | Evidence in 350-word context | Answer correct (70B, judged) | Questions only full hybrid / only variant got right |
|---|---|---|---|
| Full hybrid: BM25 + bge-m3 + Qwen → rerank (question & rewrite) | 73 / 66 % | 96 / 93 % | — |
| − Qwen3-Emb | 72 / 63 % | | |
| − bge-m3 | 72 / 61 % | | |
| − BM25 | 70 / 64 % | | |
| bge-m3 only → rerank (question & rewrite) | 70 / 66 % | 97 / 93 % | 8 vs 9 (p = 1.0) |
| **bge-m3 only → rerank (question only) = `rag.py`** | 68 / 65 % | 95 / 93 % | 10 vs 9 (p = 1.0) |
| BM25 only → rerank | 67 / 52 % | | |
| no rewrite (rerank question only) | 70 / 65 % | 94 / 92 % | 12 vs 7 (p = 0.36) |
| no reranker (RRF of three) | 63 / 57 % | 93 / 93 % | 19 vs 12 (p = 0.28) |
| bge-m3 only, no reranker | 62 / 59 % | 92 / 91 % | 23 vs 11 (p = 0.06) |

The reranker is the only part with a clear retrieval effect (+9 points); every single searcher can go
for −1 to −5 points. End to end, none of the parts is significant on 415 questions: the 70B with 350
words is forgiving. The simplest variant within noise of the full one is **bge-m3 → bge-reranker**, which `rag.py` now uses.

## Tried and not worth it

- **Rewrite before dense search:** hurts (bge-m3 handles dialect and French itself). Rewrite only helps the reranker.
- **HyDE** (8B writes a fake answer passage): worse everywhere, and it invents facts.
- **Doc2query** (8B writes 3 questions per chunk, 15k calls): +7 points for dense search alone, 0 after reranking.
- **Qwen3-Reranker-4B:** 77 vs 73 % but 1.2 s per question (bge reranker: 46 ms). Qwen3-Reranker-0.6B: worse and slower than bge.
- **Bigger chunks (200 words), sliding windows, PDF word-break repair:** no gain.
- **Fewer words (200 words / 3 chunks):** end-to-end 88 % instead of 95 % on dev.
- **"Nothing fits" gate on the reranker score:** separates well (AUC 0.93), but many of our "unanswerable"
  questions turned out answerable from the corpus (prices in myFlex tables, a recipe in an e-book), so a
  hard gate costs real answers. `rag.py` uses a low threshold only (0.02 without, 0.10 with the rewrite;
  both keep ~98 % of answerable questions on dev).

## What retrieval cannot fix (the ten official questions, `results/official_rag.json`)

Retrieval finds the right entries for all ten (top reranker score 0.6–1.0). The 70B answer step still:

- says no Selbstbehalt is due once the franchise is used up (Q5) although the packet says the opposite;
- invents years (Q6: "2023/2024") and quotes the Multimed cap (CHF 400) for a standard adult (Q2);
- leans towards recommending a franchise (Q7). Part of this came from CSS's own pages
  ("Unter CHF 2'000? Wählen Sie Franchise CHF 2'500."); `rag.py` now strips such advice sentences
  (`corpus.strip_advice`) before the packet reaches the model;
- writes 4–6 sentences despite "at most three".

So calculations, years and the recommendation/personal-data cases still need checks outside the model.

## Files

| File | What |
|---|---|
| `rag.py` | the module to use: `RAG().retrieve(question)` → packet, sources, top score, nothing-fits flag, timings |
| `corpus.py` | load and clean pages/PDFs, heading chunker, digest entries, advice filter |
| `corpus_files.txt` | the 1,006 crawl files the bench indexed (German pages and PDF texts); `corpus.py` reads only these from a rebuilt crawl |
| `retrievers.py` | BM25 (words / letter groups), dense embedders, rerankers |
| `llm.py` | Keera gateway client, 8B rewrite and HyDE |
| `bench.py`, `e2e.py`, `doc2query.py` | the experiments; `e2e.py` answers with the 70B and judges against the reference |
| `testset/` | 460 questions (`BRIEF.md` = how they were written), `validate_testset.py` checks every evidence quote |
| `results/` | per-question end-to-end answers and judgements, baseline packets, official questions |

Test set: 415 answerable questions with verbatim evidence and a reference answer (plain 35 %,
Swiss German 20 %, speech-recognition errors 15 %, indirect 15 %, French 15 %) and 45 unanswerable
ones; written by DeepSeek agents from 157 source files (development only), every quote
machine-checked. Split 50/50 into dev (tuning) and test (reported) by id hash. Judge: Apertus 70B with
the reference answer; it is slightly lenient (spot checks).

## Run

```
cd src/experiments/rag-bench
uv venv -p 3.13 .venv && uv pip install -p .venv/bin/python torch sentence-transformers numpy transformers pystemmer
.venv/bin/python rag.py "Wie vill mues i sälber zale wenn i is Spital mues?"
```

Gateway credentials: `LLM_BASE_URL` / `LLM_API_KEY`, else `~/.config/swissai/{base_url_2,api_key_2}`.
First start embeds the index (~30 s on a 4080, cached in `cache/`). The gateway is only needed with
`rewrite=True` and for the experiments.
