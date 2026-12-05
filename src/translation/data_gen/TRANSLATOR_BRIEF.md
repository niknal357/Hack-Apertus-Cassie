# Brief: translate Standard German source sentences into ONE Swiss German dialect

Repo checkout: /Users/benajaheger/.t3/worktrees/Apertus/t3-e9473afd-f410bfb9ea6be7dd. Your dialect code `<D>` is given in your task.

Read first: `translation/profiles/<D>.md` (your dialect's spelling + grammar profile, follow it), `translation/profiles/README.md`, and skim one other profile for contrast.

Input: the source file `<SRC>` named in your task (round 1: `translation/data_gen/sources_de.jsonl`, 900 lines `{"id","de","domain",...}`). If your task names an id range, translate only that range.
Output: the file `<OUT>` named in your task (round 1: `translation/data_gen/out/<D>.jsonl`), one line per source, same order: `{"id": "...", "dialect": "<D>", "gsw": "...", "confidence": "high|medium|low"}`.

Rules
- Translate meaning faithfully into natural spoken **<D>** dialect as a native from that region writes it in WhatsApp-style dialect spelling (Dieth-like, SwissDial conventions in the profile). Not generic Swiss German: use this dialect's specific forms (pronouns, negation, verb endings, vowels, vocabulary).
- Customer-service register: polite form as defined in the profile.
- **Copy every number exactly as digits** (300, 1'200, 10 %, 31.12.2026, 0844 277 277). Keep "Franchise", "Selbstbehalt", "Prämie", "CHF" recognisable (dialect spelling of Franken, Rechnung, Krankenkasse etc. per profile). Do not add or drop information.
- One sentence in -> one sentence out (keep question marks / punctuation type).
- `confidence`: your honest estimate that a native speaker of <D> would accept the line.
- Work in batches of ~100 lines (append to the file), then validate: one line per input source, ids match, numbers in each line equal the numbers in the source (write a tiny python check; fix mismatches).
- Only write `translation/data_gen/out/<D>.jsonl` (and scratch files in your own temp dir). Do not commit. Do not load ML models.

Final message: line count, number-check result, share of low-confidence lines, 3 example lines, and any systematic doubts.

Round 2 notes: avoid re-using one fixed phrasing for every sentence of a family; vary natural dialect wording where the German varies. Do not copy wording from `translation/data_gen/out/` files of other dialects.
