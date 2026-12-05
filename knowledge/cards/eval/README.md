# Old 99 cards vs new rule cards

`run_eval.py` answers the same 128 questions from each card set using:
- the same retriever;
- the same Apertus v1.5 70B answering prompt (harness-like: label line, short spoken sentences, `[n]` marks, no recommendation);
- the same Apertus 70B judge (the rag-bench `JUDGE` / `JUDGE_NONE` prompts, imported from `experiments/rag-bench/e2e.py` without edits).

Results: `results/results.md`, `results/summary.json`, raw answers in `results/answers_<row>_<arm>.jsonl`.

## Questions (`questions.jsonl`)

| Group | n | What |
|---|---|---|
| official | 10 | the 10 official CSS test questions in the real speech-recognition form (flix STT output from `hackathon/partners/css/speech-benchmark`), 8 German, 2 French |
| core | 50 | core questions from the rag-bench test split (`experiments/rag-bench/testset/`, md5 test half); a few gold answers were corrected or dated to 4 Dec 2026 (noted in `source`) |
| it, en | 12 + 12 | Italian and English questions |
| noisy | 15 | misheard and Swiss German forms |
| not_covered | 25 | own premium, account, other people, insurer comparison, medical, products: the right answer is a handover |
| new_topic | 4 | glasses, model rules, emergency number abroad, braces. **These topics exist only in the new set**, so this group favours it |

DeepSeek drafted and rechecked the questions at build time. `need` lists the keyword groups the prompt must contain
for "right card in prompt". `ok_amounts` lists the CHF amounts a correct answer may contain.

## Arms and rows

- **old**: top 6 of the 99 old cards. The harness has no pinned set today.
- **new**: the 7 pinned new cards plus the top 3 search hits, as designed.
- **new_top6**: top 6 of all new cards, no pinning. It has the same budget as old, so it shows how much comes from the cards themselves and how much from pinning.

Each arm runs with two retrievers:
- **rerank** (primary): bge-m3 dense top 30, then bge-reranker-v2-m3, imported from `experiments/rag-bench/retrievers.py`.
- **bm25**: rag-bench BM25 over words and character 4-grams.

The search document is the visible card text plus `asks`/`aliases` (new) or `keywords` (old).

## Metrics

- **right card in prompt**: every `need` keyword group is found in the cards shown. Percent spellings, digit grouping and English synonyms are normalised the same way for both sets.
- **correct (judged)**: Apertus 70B judge says the answer has the key information of the gold answer and nothing contradicting it. For not-covered questions it checks that the answer hands over without inventing facts.
- **answers with wrong CHF**: the answer contains a CHF amount that is in none of the question, the cards shown, the gold amounts, or the list of true amounts (`TRUE_CHF`). These are made-up or miscalculated amounts.
- **answers with CHF not in cards**: the amount is not in the cards shown or the question. The harness CHF check would block these sentences.
- **prompts with conflict**: the cards shown contradict each other or carry a stale claim. The same detectors run on both sets:
  - an undated "13th week" maternity rule;
  - the Multimed 400 cap shown for a question that is not about a model;
  - two different stages of the planned 400 minimum Franchise.
- **not covered handled**: judged handover rate on the 25 not-covered questions. `not_covered_label` is how often the first line was `NICHT_ABGEDECKT`.
- **prompt tokens**: `usage.prompt_tokens` from the gateway (system prompt + cards + question).

## Limits of the original set (read before trusting it)

The same pipeline wrote the cards, their `asks`, these questions, the gold answers and the `need` keywords:
- 21 of 128 questions are near-copies of an `asks` line (word-set Jaccard >= 0.5).
- The 4 new_topic questions exist only in the new set.

`analyze.py` reports paired wins and losses with a sign test on all questions, on the cleaned set (without those 25) and on core only.

These changes were made after a first look at results, each for a stated reason:
- the keyword normalisation (percent spellings) and the wrong-CHF definition, which flagged true amounts;
- the Multimed `only_if` gate, after the retrieval-only run showed the card in 16 general prompts;
- the core-24 gold answer, which the blind re-derivation showed to be wrong;
- the HMO abbreviation on `css-hmo`, after core-44 failed.

Because of the leakage and these edits, the headline comparison is the **blind held-out set** in `blind/`. A separate model wrote it from the sources alone, without seeing any card. It was run once on the frozen snapshot.

## Results (frozen snapshot `cards.json` 15723ff72232cbd0)

**Headline: blind held-out set, 80 questions, run once.** Files: `results_blind/` (`results.md`, `paired.md`, `judge2/`).

| Retriever / arm | Correct (Apertus judge) | Wins / losses vs old | Sign test p | Prompts w/ conflict | Prompt tokens |
|---|---|---|---|---|---|
| rerank / old (99 cards, top 6) | 0.825 | | | 7 | 1326 |
| **rerank / new (7 pinned + top 3)** | **0.925** | **10 / 2** | **0.04** | 0 | 1708 |
| rerank / new_top6 (no pinning) | 0.925 | 10 / 2 | 0.04 | 0 | 1110 |
| bm25 / old | 0.738 | | | 5 | 1080 |
| bm25 / new | 0.900 | 16 / 3 | 0.004 | 0 | 1690 |

On the blind set, not-covered questions were handled 1.00 (new) against 0.94 (old).

Answers with a CHF amount not found in the cards or the question:

| Arm | Old | New |
|---|---|---|
| rerank / new | 8 | 7 |
| rerank / new_top6 | 8 | 11 |
| bm25 / new | 7 | 5 |

On this set that check is noisy, because callers often say amounts in words ("dreitausend").

**Original set, cleaned** (no new_topic, no near-copies of an ask; 103 questions; `results/paired.md`):

| Retriever / arm | Wins / losses | p |
|---|---|---|
| rerank / new | 7 / 2 | 0.18 |
| rerank / new_top6 | 7 / 3 | 0.34 |
| bm25 / new | 11 / 1 | 0.01 |

Prompts with conflicting cards fall from 10 to 0 with either retriever.

**Second judge** (DeepSeek, blinded):
- DeepSeek saw only the gold answer and the bot's answer, for the same 30 random blind questions in each arm.
- It agrees with the Apertus judge on 60% of items, Cohen's κ 0.12.
- DeepSeek is much stricter: it marks NO when any detail of the gold answer is missing. It finds 55% correct overall against 93% for Apertus.
- The direction holds under DeepSeek: rerank new beats old 8 / 2 on those 30, BM25 11 / 1.
- Absolute "correct" rates therefore depend heavily on the judge. Only the paired direction is robust.

**Findings that cards alone do not fix**:
- Asked "which Franchise should I take, I am rarely ill" (b-064), every arm that answered freely added advice after the no-recommendation text. The new arm wrote "könnte eine höhere Franchise sinnvoll sein"; the old arm recommended 300. The Apertus judge missed this and DeepSeek caught it. The harness must send fixed replies (`fixed: true`) verbatim instead of letting the model paraphrase them, and filter advice wording in the output.
- Two blind losses: b-055 is arithmetic, which the harness calculator should handle; b-047 misreads 10 hours as fewer than 8.
- Both arms miss:
  - hospital choice and the reference tariff (b-028);
  - flu vaccination in pharmacies from 2027 (b-040);
  - the 2027 average premium rise (b-059), which the new set deliberately hands over.

## Running

Needs a CUDA GPU (the rag-bench retriever hard-codes `cuda`; about 2.5 GB), `sentence-transformers`, and the Keera
gateway key in `~/.config/swissai/`. Answers are cached by question and card ids, so a rerun only calls the gateway for
prompts that changed.

    python knowledge/cards/eval/run_eval.py --retrieval-only   # no gateway calls
    python knowledge/cards/eval/run_eval.py
