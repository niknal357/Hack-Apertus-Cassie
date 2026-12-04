# Brief 02: Translate ONE shard (250 sentences) into ONE Swiss German dialect

Dataset dir (absolute): `/Users/benajaheger/.t3/worktrees/Apertus/t3-98bcbb38-1864856685bd6d24/training-data/de-gsw-parallel-8-dialects` (below `DS/`).
Shared checkout: do not switch branches, do not commit, write only your output file (scratch files in your own temp dir).
Your dialect code `<D>` (ag Aargau, be Bern, bs Basel, gr Graubünden/Chur, lu Luzern, sg St. Gallen, vs Wallis,
zh Zürich) and shard `<S>` are given in your task. Many other agents translate other shards into your dialect and the
same shard into other dialects; consistency comes from the shared profile, so follow it strictly.

Purpose: the pairs train a Standard German -> dialect translator model. What the model sees is what it learns:
a line that is only Standard German with a few dialect words, or generic "Zürich-flavoured" Swiss German, teaches the wrong thing.

## Read first
1. `DS/profiles/<D>.md` and `DS/profiles/README.md`: spelling standard (SwissDial/Dieth style), shibboleths,
   polite form, core verb forms, reference pairs. Follow the profile over your own habits.
2. Skim one neighbouring dialect's profile for contrast, so you do not drift into it.
3. Source: `DS/sources/<S>.jsonl` (`{"id","de","domain"}`).

## Output: `DS/_parts/<D>/<S>.jsonl`, one line per source line, same order
`{"id": "<S>-0001", "gsw": "…", "confidence": "high"}`
- `gsw`: the sentence as a native speaker of **<D>** says it and writes it in dialect (WhatsApp-style dialect spelling
  per profile). Use this dialect's own pronouns, articles, negation, verb endings, vowels, word order and vocabulary.
- `confidence`: honest estimate that a native of <D> accepts the line as authentic: `high`, `medium` or `low`.

## Rules
- Meaning: faithful and complete. Do not add, drop or soften anything (amounts, deadlines, negations, conditions).
- **Digits stay digits, copied exactly** (`300`, `1'200`, `10 %`, `31.12.2026`, `14.30`, `079 555 01 23`). Number words stay words, in dialect.
- Real dialect grammar, not word-by-word substitution: no Präteritum (use Perfekt: `isch gsi`, `het gseit`), no
  genitive (`vom`/`vo de`, possessive dative), relative clauses with `wo`, dialect verb clusters and doubling
  (`gaat go poschte`, `chunnt cho luege`) where natives use them, diminutives in `-li` where natural, dialect
  vocabulary (e.g. `luege`, `schaffe`, `poschte`, `öppis`, `gäll`/`gell`, forms per profile).
- Register: keep `du` as du; translate polite `Sie` with the polite form defined in the profile. Keep sentence type
  and final punctuation. One source line -> one output line.
- Keep proper nouns, brand names and technical insurance terms recognisable (spelling per profile, e.g. `Franchise`,
  `Prämie`). If a word has no dialect form, keep the Standard German word as Swiss speakers pronounce it.
- Keep one spelling per word across your file.
- Translate every sentence yourself, reading it. No rule-based or scripted conversion, no other translation tool,
  no copying from other files in `DS/_parts/`.

## Process
1. Work in batches of ~50 lines, append to the output file.
2. After each batch run `python3 DS/scripts/validate.py part <D> <S>` and fix all errors (missing ids are expected
   until you finish). Look at each warning: it lists Standard German word forms that are usually not dialect; fix
   them unless the form is really correct in <D>.
3. When complete (validator ends with `OK`): self-review pass over all 250 lines against the profile: same word
   spelled two ways, Standard German leftovers, wrong verb endings, neighbouring-dialect forms, wrong polite form.
   Lower `confidence` where you stay unsure.

Final message (short): line count, validator result, confidence distribution, 3 example lines (de -> gsw),
recurring doubts the profile does not resolve.
