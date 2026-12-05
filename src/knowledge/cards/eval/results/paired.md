# Paired comparison against `old` (results)

Near-copies of an `asks` line (Jaccard >= 0.5): 21 of 128.

Wins = new arm judged correct where old was not; losses = the reverse; p = exact two-sided sign test.

## all

| retriever / arm | n | correct old | correct arm | wins | losses | p | CHF not in cards (old → arm) | wrong CHF (old → arm) | prompts w/ conflict (old → arm) |
|---|---|---|---|---|---|---|---|---|---|
| rerank / new | 128 | 0.922 | 0.977 | 10 | 3 | 0.09 | 10 → 4 | 3 → 0 | 13 → 0 |
| rerank / new_top6 | 128 | 0.922 | 0.961 | 10 | 5 | 0.30 | 10 → 4 | 3 → 1 | 13 → 0 |
| bm25 / new | 128 | 0.828 | 0.953 | 17 | 1 | 0.00 | 7 → 3 | 1 → 3 | 11 → 0 |

## cleaned (no new_topic, no near-copy of an ask)

| retriever / arm | n | correct old | correct arm | wins | losses | p | CHF not in cards (old → arm) | wrong CHF (old → arm) | prompts w/ conflict (old → arm) |
|---|---|---|---|---|---|---|---|---|---|
| rerank / new | 103 | 0.932 | 0.981 | 7 | 2 | 0.18 | 9 → 4 | 2 → 0 | 10 → 0 |
| rerank / new_top6 | 103 | 0.932 | 0.971 | 7 | 3 | 0.34 | 9 → 3 | 2 → 0 | 10 → 0 |
| bm25 / new | 103 | 0.874 | 0.971 | 11 | 1 | 0.01 | 5 → 2 | 0 → 2 | 11 → 0 |

## core only, cleaned

| retriever / arm | n | correct old | correct arm | wins | losses | p | CHF not in cards (old → arm) | wrong CHF (old → arm) | prompts w/ conflict (old → arm) |
|---|---|---|---|---|---|---|---|---|---|
| rerank / new | 42 | 0.881 | 0.976 | 5 | 1 | 0.22 | 2 → 1 | 0 → 0 | 3 → 0 |
| rerank / new_top6 | 42 | 0.881 | 0.952 | 5 | 2 | 0.45 | 2 → 1 | 0 → 0 | 3 → 0 |
| bm25 / new | 42 | 0.857 | 0.952 | 4 | 0 | 0.12 | 2 → 1 | 0 → 1 | 8 → 0 |
