# Brief 01: Write 250 Standard German source sentences for ONE domain

Dataset dir (absolute): `/Users/benajaheger/.t3/worktrees/Apertus/t3-98bcbb38-1864856685bd6d24/training-data/de-gsw-parallel-8-dialects` (below `DS/`).
Shared checkout: do not switch branches, do not commit, do not touch files other than your output file.

Purpose: these sentences are later translated into 8 Swiss German dialects. The pairs become training data for a
Standard German -> Swiss German dialect translator (voice assistant of a Swiss health insurer, plus everyday speech).
Your shard id `<S>` is given in your task. Look up its domain slug and description in `DS/sources/domains.json`.

## Output: `DS/sources/<S>.jsonl`, exactly 250 lines
`{"id": "<S>-0001", "de": "…", "domain": "<domain slug>"}` with ids `<S>-0001` … `<S>-0250`.

## What a good sentence set looks like
- **Swiss Standard German** (Schweizer Hochdeutsch) as people in Switzerland say or write it: no `ß` (use `ss`),
  Swiss words where natural (Velo, Billett, Spital, parkieren, Natel/Handy, Znüni, Trottoir, grillieren),
  numbers Swiss style (`1'500 Franken`, `CHF 45.90`, `31.12.2026`, `14.30 Uhr`, `10 %`).
- Spoken, natural, self-contained: one sentence per line (two short clauses are fine). Each must make sense alone.
- Length mix: about 20 % short (2–6 words), 55 % medium (7–15 words), 25 % long (16–30 words), unless the domain
  description says otherwise.
- Variety is the main quality criterion: statements, at least 20 % questions, about 10 % requests/imperatives, some
  exclamations; persons ich/du/Sie/wir/er/sie/ihr/man; tenses present, Perfekt, Präteritum, future, Konjunktiv II,
  passive; modal verbs, negation, comparatives, subordinate clauses (weil, dass, wenn, obwohl, ob, relative clauses).
  At most 3 sentences may share the same frame; no fill-in-the-blank series.
- About 15–20 % of sentences contain numbers written in digits (domain `zahlen-daten-zeiten`: every sentence).
- Customer-service domains (slug starts with `kk-`, `callcenter-`, `beschwerden-`, `versicherungen-`): mix utterances
  of customers (informal, spoken, sometimes unsure or emotional) and of the assistant/advisor (polite `Sie`, clear, friendly).
- Content rules: fictional throughout. No real private persons, no real phone numbers, e-mail or street addresses
  (invent plausible ones). No general claims about one company's products, prices or contract terms; individual
  utterances with made-up amounts ("Meine Prämie ist dieses Jahr um 18 Franken gestiegen.") are fine. Generic rules of
  Swiss basic health insurance may appear only where you are sure of them. Nothing offensive.
- Write every sentence yourself. No script-generated combinations, no copying from websites or corpora.

## Process
1. Plan sub-topics for the domain (10–15), then write in batches of ~50 lines and append to the file.
2. Validate: `python3 DS/scripts/validate.py source <S>` must end with `OK`. Fix every error; read the warnings.
3. Self-review: read all 250 lines once more, replace repetitive, unnatural or non-Swiss lines.

Final message (short): line count, validator result, 5 example lines.
