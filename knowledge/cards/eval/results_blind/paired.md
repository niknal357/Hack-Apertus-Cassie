# Paired comparison against `old` (results_blind)

Near-copies of an `asks` line (Jaccard >= 0.5): 8 of 80.

Wins = new arm judged correct where old was not; losses = the reverse; p = exact two-sided sign test.

## all

| retriever / arm | n | correct old | correct arm | wins | losses | p | CHF not in cards (old → arm) | wrong CHF (old → arm) | prompts w/ conflict (old → arm) |
|---|---|---|---|---|---|---|---|---|---|
| rerank / new | 80 | 0.825 | 0.925 | 10 | 2 | 0.04 | 8 → 7 | 3 → 2 | 7 → 0 |
| rerank / new_top6 | 80 | 0.825 | 0.925 | 10 | 2 | 0.04 | 8 → 11 | 3 → 6 | 7 → 0 |
| bm25 / new | 80 | 0.738 | 0.900 | 16 | 3 | 0.00 | 7 → 5 | 0 → 1 | 5 → 0 |
