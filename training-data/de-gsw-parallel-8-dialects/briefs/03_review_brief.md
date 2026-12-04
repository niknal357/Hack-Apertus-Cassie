# Brief 03: Probe review of Standard German -> Swiss German dialect pairs

Dataset dir (absolute): `/Users/benajaheger/.t3/worktrees/Apertus/t3-98bcbb38-1864856685bd6d24/training-data/de-gsw-parallel-8-dialects` (below `DS/`).
Shared checkout: do not switch branches, do not commit, write only the two output files named below.

Context: `DS/sources/*.jsonl` are Standard German sentences; language-model agents translated each shard into 8 Swiss
German dialects (ag Aargau, be Bern, bs Basel, gr Graubünden/Chur, lu Luzern, sg St. Gallen, vs Wallis, zh Zürich)
following `DS/profiles/<dialect>.md` and `DS/briefs/02_translation_brief.md`. The pairs become training data for a
Standard German -> dialect translator. No native speaker has checked them. You are an independent reviewer: judge a
random sample and report honestly what you find. Your review is independent; do not read other files in `DS/qa/reviews/`.

Your review name `<NAME>` is given in your task. Sample: `DS/qa/samples/<NAME>.jsonl`
(`{"id","dialect","domain","de","gsw","confidence"}`).

## What to check for every sampled pair
1. **Meaning**: nothing added, dropped, softened or reversed (negations, amounts, conditions, deadlines); digits identical.
2. **Dialect authenticity**: would a native speaker of exactly this dialect say and write it like this? Look for
   Standard German leftovers (Präteritum, genitive, `nicht/ist/haben/wir`, word-by-word syntax), forms of a
   neighbouring dialect (e.g. Zürich forms in a Bern line, `nid`/`nöd`/`nit`, `gsi`/`gsii`, l-vocalisation only in BE,
   `-nd- > -ng-` in BE, Walliser forms only in VS, Basel `-lig`/unrounding, Chur `-a` endings), wrong polite form
   versus the profile, invented words.
3. **Consistency** with the dialect profile and within the dialect (same word spelled in several ways across lines).
4. **Usefulness as training data**: natural spoken wording, sentence type and register kept.
Where your own knowledge of a dialect is limited, say so and lower your certainty rather than guessing.

## Output 1: `DS/qa/reviews/<NAME>.jsonl`, one line per sampled pair, same order
`{"id": "<as in sample>", "verdict": "ok|minor|major", "issue": "", "suggested_gsw": "", "certainty": "high|medium|low"}`
- `ok`: acceptable training pair. `minor`: understandable and mostly authentic, small spelling/form issue.
  `major`: meaning error, mostly Standard German, wrong dialect, or digits/negation wrong (should be fixed or removed).
- `issue`: short English description (empty for ok). `suggested_gsw`: corrected line for minor/major where you can give one.

## Output 2: `DS/qa/reviews/<NAME>.md` (short)
- Table: per dialect counts of ok / minor / major.
- Systematic problems per dialect (patterns that recur and probably affect the whole dataset), each with 2–3 example ids
  and the correction rule a translator should apply.
- Dialects you could judge well versus poorly.
- Overall recommendation: usable as is / usable after listed fixes / not usable, per dialect.

Final message (short): the per-dialect table and the top systematic problems.
