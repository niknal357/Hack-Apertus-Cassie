# Baselines (2026-12-04, before any fine-tuning)

Real test set = `~/apertus-data/data/real/test.jsonl` (city + wiki rows, Standard German → dialect), stratified subset of 120 by dialect. NTREX = 100–200 human BE/ZH lines (`data/ntrex_test.jsonl`). `copy-source` = output the German input unchanged (the floor). Greedy decoding; local runs on an M4 16 GB **while other jobs shared the GPU** (latencies are pessimistic). The 70B ran via Infomaniak.

Columns: chrF++ per dialect; `numbers kept` = share of rows whose numbers survive; `dialect-ID` = share of outputs the char-n-gram classifier assigns to the requested dialect; `identical` = output equals the input.

| run | n | macro chrF++ | macro BLEU | worst | ag | be | bs | gr | lu | sg | vs | zh | numbers kept | dialect-ID | identical | lat mean s | lat p95 s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1.1-1.5B_0shot_test_n120 | 120 | 42.19 | 11.36 | ag (38.43) | 38.43 | 39.72 | 44.13 | 43.96 | 43.28 | 39.79 | 43.06 | 45.12 | 0.963 | 0.075 | 0.458 | 0.385 | 0.742 |
| 1.1-4B_0shot_test_n120 | 120 | 44.83 | 14.57 | be (39.42) | 42.46 | 39.42 | 52.41 | 43.92 | 44.69 | 42.85 | 45.45 | 47.43 | 0.926 | 0.183 | 0.1 | 1.114 | 2.139 |
| 1.5-70B_3shot_ntrex_test_n100 | 100 | 40.78 | 8.89 | be (40.24) | - | 40.24 | - | - | - | - | - | 41.32 | 0.957 | 0.36 | 0.0 | 1.932 | 4.387 |
| 1.5-70B_3shot_test_n120 | 120 | 56.76 | 26.43 | gr (49.7) | 57.02 | 52.99 | 62.83 | 49.7 | 55.6 | 54.23 | 58.14 | 63.56 | 1.0 | 0.542 | 0.0 | 1.174 | 2.73 |
| copy-source_ntrex_n200 | 200 | 33.63 | 3.83 | be (32.1) | - | 32.1 | - | - | - | - | - | 35.16 | 1.0 | 0.015 | 1.0 | 0.0 | 0.0 |
| copy-source_test_n120 | 120 | 41.83 | 10.72 | ag (37.16) | 37.16 | 40.38 | 42.58 | 43.11 | 41.77 | 40.64 | 42.65 | 46.35 | 1.0 | 0.008 | 1.0 | 0.0 | 0.0 |

**Reading:** the small Apertus models do not translate zero-shot (1.5B echoes 46 % of inputs; both score about the copy-source floor, dialect-ID 8–18 %). The 70B with 3 retrieved examples is the bar to beat: chrF++ 56.8, numbers 100 %, right dialect 54 %. NTREX is harder (different orthography per writer), 70B only 40.8 vs 33.6 floor. Fine-tuning targets: ≥ 70B 3-shot chrF++ and dialect-ID at ≤ 0.3 s/sentence.

Caveat (review): the real test mixes human city references with wiki rows whose dialect side is human but German side machine-made; use city + NTREX scores for model selection.

Raw outputs of these runs (every source, reference and model output, plus `summary.json`/`summary.md`) are in [`baselines/`](baselines/). To include them in `make_table.py` next to your own runs: `cp -r translation/eval/baselines/* ~/apertus-data/evals/`.
