# Brief 01: Standard German source dialogues (CSS health-insurance voicebot)

Repo checkout (shared, do not switch branches, do not commit): `/Users/benajaheger/.t3/worktrees/Apertus/t3-875f1237-f6056c248e542728`
Dataset dir: `training-data/css-health-insurance-swiss-german-8-dialects-piper-synthetic/` (below: `DS/`).

## Goal
We are building a parallel dataset: Standard German -> 8 Swiss German dialects (AG, BE, BS, GR, LU, SG, VS, ZH), plus
synthetic dialect speech. Step 1 (your job) is writing the **Standard German source utterances**: realistic short
dialogues between a customer and the voice assistant of **CSS** (a large Swiss health insurer, css.ch) in its myCSS
app / phone hotline. Later workers translate every line into all 8 dialects, so lines must be translatable, natural
spoken language, and **factually correct** for Swiss health insurance.

You get ONE topic block (in your task message) and a target of **~600 utterances** (about 130–170 dialogues of 2–6 turns).

## Output
Write `DS/sources/<TOPIC_ID>.jsonl` (UTF-8, one JSON object per line, no other files except scratch in your own temp dir):

```json
{"id": "T1-d0001-u1", "dialogue_id": "T1-d0001", "turn": 1, "speaker": "customer", "topic": "<TOPIC_ID>", "subtopic": "franchise_change", "scenario": "Customer (35, franchise 300) asks whether switching to 2500 saves money; assistant explains deadline and trade-off.", "de": "Ich möchte meine Franchise für nächstes Jahr auf 2'500 Franken erhöhen. Geht das noch?", "register": "informal_spoken", "has_numbers": true, "fact_refs": ["https://www.bag.admin.ch/..."]}
```

- `id`: `<TOPIC_ID>-dNNNN-uN`, dialogue numbers 4 digits, unique. `speaker`: `customer` or `assistant`.
- `scenario`: one English sentence of context, same for all turns of a dialogue (the "context" field of the dataset).
- `subtopic`: short snake_case label. `register`: `informal_spoken` (customers), `polite_service` (assistant).
- `has_numbers`: true if the line contains any digit. `fact_refs`: URLs that back facts stated in this line (empty list if no factual claim). Put them at least on the assistant lines that state rules, amounts, deadlines.

## Language rules
- **Swiss Standard German** spelling: no ß (use ss), Swiss vocabulary (Velo, Spital, parkieren, Natel/Handy, Billett, Trottoir is fine), amounts like `1'500 Franken`, `CHF 300`, `10 %`, dates `31.12.2026` or `30. November`.
- Customers: natural spoken style, sometimes hesitant, short, sometimes incomplete or emotional ("Ähm, ich hab da eine Rechnung bekommen, die ich nicht verstehe."). Mix ages/life situations (students, parents, retirees, self-employed, newcomers).
- Assistant: polite `Sie`, short spoken sentences (max ~25 words per line; split longer answers into several turns), clear, no markdown, no lists, no URLs read out. It must not give personal medical or individual financial advice; it explains rules, asks clarifying questions, reads back numbers ("Habe ich richtig verstanden: 1'200 Franken?"), and offers a human advisor when needed.
- One utterance = 1–2 sentences, 4–30 words. Vary sentence structure; **no near-duplicate lines** (check yourself before finishing). About 35–50 % of lines should contain numbers (amounts, percentages, dates, times, ages, counts, phone numbers like `0844 277 277`, policy numbers like `12.345.678`).
- Do not invent real personal data. Names, if any, are fictional and common Swiss names.

## Factual accuracy (most important)
- Verify every rule you state with web sources (prefer `css.ch`, `bag.admin.ch`, `priminfo.admin.ch`, `ch.ch`, `fedlex.admin.ch`, `kvg.org`, `comparis.ch` as secondary). Put the URL(s) in `fact_refs`.
- Baseline facts (2026, mandatory basic insurance KVG/OKP; re-verify, correct me if any is outdated): adult franchise options CHF 300/500/1'000/1'500/2'000/2'500; children 0/100/200/300/400/500/600; Selbstbehalt 10 % after the franchise, capped at CHF 700/year adults and CHF 350 children; hospital contribution CHF 15/day for adults (not for children, young adults in education up to 25, or maternity); no cost sharing for maternity benefits; premium notification by end of October, basic-insurance cancellation/switch to reach the insurer by 30 November (for 1 January); franchise increase possible to 1 January, decrease to a lower franchise also only per 1 January (with the 30 November / notice deadline — verify exact rule); accident cover in KVG only if no UVG employer cover (>= 8 h/week employment).
- CSS-specific product names/details (model names like Hausarzt/Telmed/HMO variants, myCSS app features, hotline numbers, opening hours, supplementary products): **only state them if you found them on css.ch**; otherwise keep it generic ("Ihr Versicherungsmodell", "unsere Hotline"). Never invent premiums for specific people; illustrative calculations are fine if arithmetically correct (check every calculation with python).
- Calculation lines (franchise + 10 % Selbstbehalt + cap) must be arithmetically exact.

## Process
1. Research your topic on the web first (15–30 min), write yourself a short fact sheet (scratch only).
2. Generate dialogues in batches of ~25 dialogues, append to the file.
3. Validate with a small python script: valid JSON, unique ids, turns consecutive, `has_numbers` correct, no ß, word counts, near-duplicate check (e.g. normalized-text set + difflib ratio > 0.9 within your file), recompute every calculation.
4. Do not load ML models, do not commit, do not edit files other than your output.

Final message: line count, dialogue count, share with numbers, subtopic counts, list of verified key facts with URLs (max 15 lines), and anything you could not verify.
