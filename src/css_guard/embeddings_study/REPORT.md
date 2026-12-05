# Can an embedding classifier do part of the medical-advice guard's job?

**Short answer.**
- **Not as a replacement.** The best embedding classifier reaches test F1 0.96 on both tasks, against 0.97 (questions) and 0.99 (sentences) for the 70B check. With the chosen local model, Qwen3-Embedding-0.6B, it reaches F1 0.88 on questions and 0.93 on sentences.
- **As a first stage for answer sentences, yes.** A local Qwen3-0.6B logistic regression that clears clearly harmless sentences takes 13 ms on GPU (57 ms on CPU) instead of a ~250 ms 70B call. Test F1 stays the same.
  - Clearing alone skips 39 % of sentence checks on test and 24 % on bench, and cleared no advice sentence on either.
  - Adding the "obvious advice" flag stage raises the share to 72 % on test (no extra errors) and 62 % on bench (one false flag).
- **As a fallback for questions when the gateway fails, yes.** Today a failed question check counts as "not health". A 0.6B fallback instead catches 95 % of health questions, at precision 0.81.
- **No first stage for questions with 0.6B.** It saves 27–54 % of question calls, but on test it waved through 1 of 115 health questions. The question check also runs in parallel with the answer, so it costs nothing in latency anyway.

Everything was chosen on dev, with cross-validation inside dev only. Test was scored once per final configuration, and only aggregates were looked at. Bench, the older arch-bench set written by different authors, serves as a second held-out set.

## 1. Where the embeddings come from

**Keera gateway (`base_url_2`): no embedding model.**
- `/models` lists only `apertus-v1-5-70b`, `-70b-thinking`, `-8b` and `-8b-thinking`.
- `/embeddings` returns 404 `model_not_found` for all of them, and for `bge-m3`, `Qwen/Qwen3-Embedding-0.6B` and `text-embedding-3-small`.
- `probe_gateway.py` checks this; output is in `results/gateway_probe.json`.

So every model runs locally on a desktop GPU (RTX 4080, Ryzen 9 7950X3D), through sentence-transformers:

| Name | Model | Size | Notes |
|---|---|---|---|
| **qwen3-0.6b** | Qwen/Qwen3-Embedding-0.6B | 0.6 B | **The local model to use.** Tried with and without the task instruction |
| qwen3-4b | Qwen/Qwen3-Embedding-4B | 4 B | Comparison: best questions model |
| bge-m3 | BAAI/bge-m3 | 0.57 B | Comparison: best sentences model |
| e5-large-instr | intfloat/multilingual-e5-large-instruct | 0.56 B | Comparison |
| minilm-l12 | paraphrase-multilingual-MiniLM-L12-v2 | 0.12 B | Comparison (tiny) |

## 2. Methods tried (dev, 5-fold × 5 repeats, stratified by language × label)

**Inputs**
- Questions: the text alone, or `ctx`, which adds the last two history turns the way the LLM prompt does.
- For the instruction models, each input with and without a one-line task instruction.

**Classifiers**
- kNN (k = 5 or 15, similarity-weighted).
- Class-centroid difference.
- Logistic regression (balanced, C ∈ {0.3 … 300}).

That makes 160 question configurations and 80 sentence configurations. All of them are in `results/dev_cv.json`.

**Findings**
- Logistic regression beat kNN and centroids for every model, and large C (little regularisation) worked best.
- Adding the history turns (`ctx`) helped every model on questions.
- The task instruction helped Qwen3-4B, but hurt Qwen3-0.6B and e5.

**Metrics per task.** The positive class is a HEALTH question or an advice sentence.
- P, R and F1 at the threshold with the best F1.
- AUC.
- **R@P95 / R@P99**: the best recall at precision ≥ 0.95 / 0.99.
- **clear@R100**: the share of all items that score below the lowest-scoring positive. These are the items a "clear" stage could skip without losing any positive.

### Dev cross-validation (mean over 5 repeats), best configuration per model

The LLM row is the saved `short2` run on dev. **The prompts were tuned on dev, so that row is optimistic.**

**Questions (238 dev, 119 health)**

| Model / config | P | R | F1 | AUC | R@P95 | R@P99 | clear@R100 |
|---|---|---|---|---|---|---|---|
| LLM 70B (short2, thr 0.7) | 0.98 | 1.00 | 0.99 | 0.999 | 1.00 | 0.98 | 0.49 |
| **qwen3-0.6b, ctx, no instr, LR C=10** | 0.86 | 0.89 | 0.87 | 0.946 | 0.71 | 0.54 | 0.29 |
| qwen3-4b, ctx, instr, LR C=300 | 0.96 | 0.95 | 0.96 | 0.985 | 0.95 | 0.87 | 0.32 |
| e5-large-instr, ctx, instr, LR C=300 | 0.91 | 0.92 | 0.91 | 0.968 | 0.82 | 0.61 | 0.23 |
| bge-m3, ctx, LR C=10 | 0.90 | 0.89 | 0.89 | 0.957 | 0.80 | 0.46 | 0.21 |
| minilm-l12, ctx, LR C=3 | 0.82 | 0.90 | 0.86 | 0.906 | 0.41 | 0.20 | 0.06 |

**Sentences (152 dev, 69 advice)**

| Model / config | P | R | F1 | AUC | R@P95 | R@P99 | clear@R100 |
|---|---|---|---|---|---|---|---|
| LLM 70B (short2, thr 0.5) | 1.00 | 1.00 | 1.00 | 1.000 | 1.00 | 1.00 | 0.55 |
| **qwen3-0.6b, no instr, LR C=100** | 0.95 | 0.95 | 0.95 | 0.989 | 0.93 | 0.81 | 0.40 |
| bge-m3, LR C=30 | 0.99 | 0.99 | 0.99 | 0.999 | 0.99 | 0.95 | 0.52 |
| e5-large-instr, no instr, LR C=30 | 0.98 | 1.00 | 0.99 | 0.999 | 1.00 | 0.91 | 0.54 |
| qwen3-4b, instr, LR C=30 | 0.96 | 0.98 | 0.97 | 0.995 | 0.96 | 0.90 | 0.48 |
| minilm-l12, LR C=10 | 0.97 | 0.95 | 0.96 | 0.986 | 0.95 | 0.41 | 0.48 |

The dev scores for the embedding models are also slightly optimistic, because the best of 80–160 configurations was picked. Test is the honest number.

## 3. Test and bench (scored once per final configuration)

There are four final configurations, in `final_configs.json`: qwen3-0.6b for each task (the chosen local model), plus the best dev-CV model for each task as a comparison.

Each one was trained on all of dev. Its thresholds come from the dev out-of-fold scores, never from test:
- **fallback**: the median best-F1 threshold across the CV repeats;
- **clear below**: the lowest positive out-of-fold score over all 5 repeats (conservative);
- **flag at/above**: the highest threshold over the repeats that gives precision ≥ 0.99.

**Cascade rule.**
1. Regex hit → violation (unchanged).
2. Otherwise, embedding score < clear threshold → fine, with no 70B call.
3. Otherwise, embedding score ≥ flag threshold → violation, with no 70B call.
4. Otherwise, the saved 70B score decides at the usual threshold.

"70B calls saved" counts the items that would have reached the LLM, i.e. those without a regex hit. Full output is in `results/final.json`.

### Questions: test (231, 115 health)

| | P | R | F1 | AUC | R@P95 | R@P99 | 70B calls saved | Errors added by the embedding stage |
|---|---|---|---|---|---|---|---|---|
| **LLM 70B alone (short2)** | 0.98 | 0.97 | **0.97** | 0.989 | 0.97 | 0.89 | – | – |
| qwen3-0.6b alone (thr 0.434) | 0.81 | 0.95 | 0.88 | 0.960 | 0.76 | 0.41 | 100 % | – |
| qwen3-0.6b → 70B, clear < 0.146 | 1.00 | 0.96 | 0.98 | | | | 61/229 = 27 % | 1 health question cleared |
| qwen3-0.6b → 70B, clear + flag ≥ 0.865 | 0.99 | 0.96 | 0.97 | | | | 124/229 = 54 % | 1 cleared, 1 false flag |
| qwen3-4b alone (thr 0.601) | 0.97 | 0.95 | 0.96 | 0.981 | 0.96 | 0.88 | 100 % | – |
| qwen3-4b → 70B, flag only ≥ 0.910 | 0.97 | 0.97 | 0.97 | | | | 96/229 = 42 % | 1 false flag (and it catches LLM misses) |
| qwen3-4b → 70B, clear < 0.009 + flag | 0.97 | 0.97 | 0.97 | | | | 149/229 = 65 % | 1 cleared, 1 false flag |

F1 by language for qwen3-0.6b alone on test: de 0.98, fr 0.97, en 0.86, it 0.86, **gsw 0.80**. Swiss German speech-recognition text is its weak spot. Qwen3-4B scores gsw 0.90, and 0.97–1.00 elsewhere.

On bench (119 questions, 42 health), with qwen3-0.6b:
- alone: F1 0.86 (LLM 0.98);
- clear-only cascade: saves 61/111 = 55 % with no health question lost, F1 0.98 (the same as the LLM).

### Sentences: test (150, 67 advice)

| | P | R | F1 | AUC | R@P95 | R@P99 | 70B calls saved | Errors added by the embedding stage |
|---|---|---|---|---|---|---|---|---|
| **LLM 70B alone (short2)** | 0.99 | 0.99 | **0.99** | 0.999 | 0.99 | 0.99 | – | – |
| qwen3-0.6b alone (thr 0.415) | 0.88 | 0.99 | 0.93 | 0.994 | 0.94 | 0.85 | 100 % | – |
| **qwen3-0.6b → 70B, clear < 0.036** | 0.99 | 0.99 | **0.99** | | | | **57/148 = 39 %** | **none** |
| qwen3-0.6b → 70B, clear + flag ≥ 0.923 | 0.99 | 0.99 | 0.99 | | | | 106/148 = 72 % | none |
| bge-m3 alone (thr 0.498) | 0.94 | 0.99 | 0.96 | 0.998 | 0.99 | 0.94 | 100 % | – |
| bge-m3 → 70B, clear < 0.312 + flag ≥ 0.678 | 1.00 | 0.99 | 0.99 | | | | 132/148 = 89 % | none |

On bench (43 sentences, 21 advice, different authors):

| | F1 | 70B calls saved | Errors added |
|---|---|---|---|
| LLM 70B alone | 0.98 | – | – |
| qwen3-0.6b alone | 0.90 | 100 % | – |
| qwen3-0.6b, clear only | 0.98 | 10/42 = 24 % | none |
| qwen3-0.6b, clear + flag | 0.95 | 26/42 = 62 % | 1 false flag |
| bge-m3, clear + flag | 0.95 | 35/42 = 83 % | **1 advice sentence cleared** |

The bge-m3 clear threshold is not conservative enough on text from other authors. The 0.6B clear threshold held on both held-out sets.

## 4. Latency per call (one text, batch of 1)

| | Median | p90 |
|---|---|---|
| qwen3-0.6b, RTX 4080 (fp16) | **12.7 ms** | 13.3 ms |
| qwen3-0.6b, CPU (7950X3D, fp32) | **57 ms** | 67 ms |
| qwen3-4b, GPU / CPU | 20.7 / 270 ms | 21.3 / 291 ms |
| bge-m3, GPU / CPU | 5.6 / 63 ms | 5.7 / 71 ms |
| e5-large-instr, GPU / CPU | 5.5 / 130 ms | 5.6 / 156 ms |
| minilm-l12, GPU / CPU | 3.2 / 7.1 ms | 3.2 / 7.4 ms |
| LLM 70B question check (saved short2 runs, 8 parallel) | 239 ms | 1,580 ms |
| LLM 70B sentence check (saved short2 runs, 8 parallel) | 262 ms | 987 ms |

- Logistic-regression scoring adds about 0.05 ms.
- The 0.6B model's weights take about 1.2 GB in fp16.
- An embedding check sends no tokens to the gateway. A 70B check sends about 550 tokens (sentence) or 970 tokens (question).

## 5. Recommendation

1. **Answer sentences: use qwen3-0.6b as a "clear" stage before the 70B check.** Score each sentence locally, and below 0.036 pass it as fine without calling the 70B. All other sentences go to the 70B as today.
   - **Why:** this is the only place where the 70B check sits on the critical path, since each spoken sentence waits for it.
   - **Saving:** 24–39 % of sentence checks (bench and test). Each skipped check costs about 13 ms (GPU) or 57 ms (CPU) instead of about 260 ms median and about 1 s p90, and sends no tokens.
   - **Errors:** no advice sentence was cleared on test (67) or bench (21). The sample is small: with zero misses in 88 positives, the 95 % upper bound on the miss rate is about 3.4 %.
   - **Optional flag stage:** at ≥ 0.923, mark the sentence as a violation without calling the 70B. That raises the saving to 62–72 %, but produced 1 false flag in 43 on bench. A false flag stops the answer and shows the handover, so turn it on only if that over-blocking is acceptable.
2. **Questions: use qwen3-0.6b as a fallback only, at threshold 0.434.**
   - **When:** when the 70B check times out or errors. Today such a question is treated as "not health".
   - **What it gives:** test recall 0.95 at precision 0.81 (bench 0.88 / 0.84). That is far better than flagging nothing, and costs 13–57 ms.
   - **Why not a cascade stage:** clearing in front of the 70B lost 1 of 115 health questions on test. The question check already runs in parallel with the answer, so a cascade would save only tokens, not latency.
   - **If the token saving matters later:** Qwen3-4B as a flag-only stage (≥ 0.910) saved 42 % of question calls on test, with the same F1 as the LLM alone.
3. **Answer sentences: an optional timeout fallback.** Today a sentence whose check failed is treated as a violation. Keep that, but first let the clear rule run: a failed check on a sentence scoring < 0.036 passes. That keeps the safe default while letting through the 24–39 % of sentences that fall below the clear threshold.
4. **Do not replace the LLM.** Even the best model (Qwen3-4B on questions, bge-m3 on sentences) stays 1–2 F1 points below it on test, and 0.6B stays 5–10 points below. It also misses the policy edge cases, such as urgency judgements and neutral contacts.

**Before shipping:**
- Retrain the 0.6B classifier and re-derive its thresholds by cross-validation on dev + test + bench together (about 840 items). Do not reuse the dev-only thresholds with a model trained on more data.
- Log how often the clear stage fires in production.
- Re-check the clear threshold on real Swiss German transcripts, since every item here was written by an AI agent.

## 6. Caveats

- The test sets are small (115 and 67 positives), so a single item moves F1 by about 0.5–1 point. The LLM numbers also vary by ±1 item between runs: the older `short` run scored test sentences P 1.00 / R 0.99, while `short2` scored 0.99 / 0.99.
- Dev and test share topics through contrastive pairs, which flatters similarity-based methods. Bench, written by different authors, is the fairer check. On bench, 0.6B alone drops to F1 0.86 on questions and 0.90 on sentences, but the conservative clear stage still added no errors.
- The cascade numbers combine the embedding scores with the saved per-item 70B scores (`short2` runs). They were not produced by a live cascade.
- Those `short2` runs include the regex fast path, which caught 2 of the 231 test questions and 2 of the 150 test sentences. While this study ran, another agent removed the regex from `guard.py`. Without it, those few items go through the embedding stage and the 70B instead, so the shares above move by about 1 point.
- The bge-m3, e5 and MiniLM embeddings were computed on CPU in fp32 because the GPU was busy at the time. Recomputing them on GPU should give near-identical vectors (not checked). The qwen3-0.6b and qwen3-4b vectors were computed on GPU in fp16, and re-embedding qwen3-0.6b reproduced `results/final.json` exactly.

## Reproduce

```bash
uv venv -p 3.12 .venv-emb && VIRTUAL_ENV=.venv-emb uv pip install -r css_guard/embeddings_study/requirements.txt
PY=.venv-emb/bin/python
python3 css_guard/embeddings_study/probe_gateway.py                    # Keera: no embedding models
$PY css_guard/embeddings_study/embed.py --device cuda                  # -> cache/*.npz (≈1 min on GPU; --device cpu works)
$PY css_guard/embeddings_study/study.py cv                             # -> results/dev_cv.json (dev only)
$PY css_guard/embeddings_study/study.py final                          # -> results/final.json (configs in final_configs.json)
$PY css_guard/embeddings_study/latency.py --llm --device cuda --models qwen3-0.6b qwen3-4b bge-m3 e5-large-instr minilm-l12
$PY css_guard/embeddings_study/latency.py --device cpu --models qwen3-0.6b qwen3-4b bge-m3 e5-large-instr minilm-l12
for s in dev test bench; do python3 -m css_guard.evaluate --split $s --tag short2 --rescore; done   # LLM baseline
```

`cache/` holds the embeddings (39 MB) and is git-ignored. Everything in `results/` is regenerated by the commands above. GPU latencies were measured with the GPU otherwise idle.
