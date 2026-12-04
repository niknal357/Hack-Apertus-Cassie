# Brief 03: Translate one topic file into ONE Swiss German dialect

Repo checkout (shared, do not switch branches, do not commit): `/Users/benajaheger/.t3/worktrees/Apertus/t3-875f1237-f6056c248e542728`
Dataset dir (below written as `DS/`, it is NOT a folder named DS): `/Users/benajaheger/.t3/worktrees/Apertus/t3-875f1237-f6056c248e542728/training-data/css-health-insurance-swiss-german-8-dialects-piper-synthetic/`
Your dialect `<D>` and topic `<T>` are given in your task. Other agents translate the same topic into the other
7 dialects and other topics into your dialect; consistency comes from the shared profile, so follow it strictly.

## Read first (mandatory)
1. `DS/profiles/<D>.md` — the evidence-based profile for your dialect: orthography, morphology, numbers, lexicon,
   pitfalls, reference pairs. **This is the spelling and grammar standard. Follow it over your own habits.**
2. `DS/profiles/<D>_lexicon.tsv` and `DS/profiles/<D>_checks.json` (forms that must never appear).
3. Skim one neighbouring dialect's profile for contrast, so you do not drift into it.
4. Source: `DS/sources/<T>.jsonl` — Standard German lines grouped in dialogues (`dialogue_id`, `turn`, `speaker`, `scenario`).
   Translate **dialogue by dialogue** (read the whole dialogue + scenario first, so pronouns, tense and register fit).

## Output: `DS/text/parts/<D>_<T>.jsonl` (same lines, same order as the source)
```json
{"id": "T1-d0001-u2", "dialect": "<D>", "gsw": "…dialect with digits exactly as in source…", "gsw_spoken": "…same sentence with every number, %, CHF, date, time, abbreviation written out in dialect words, exactly as a speaker of <D> says it…", "confidence": "high", "notes": ""}
```
- `gsw`: natural spoken **<D>** as a native from that region writes it (SwissDial/Dieth style per profile).
  **Every number copied exactly as digits** (same digits as the source; `1'500`, `10 %`, `31.12.2026`, `0844 277 277`).
- `gsw_spoken`: identical wording to `gsw`, but numbers verbalised in <D> (`1'500 Franke` -> e.g. `tuusigföifhundert Franke`
  per the profile's number section; `10 %` -> `zäh Prozänt`; `31.12.2026` -> `am einedrissigschte Dezämber zwöituusigsächsezwänzg`
  in your dialect's forms; phone numbers digit by digit as people say them; `CHF 300` -> `drüühundert Franke`;
  `z.B.` -> words). No digits, `%`, `CHF`, `Fr.` left. This field is the transcript of the synthetic audio, so it must be
  exactly what is spoken. Keep `CSS`, `myCSS`, `App`, `Franchise` as written (the pipeline handles pronunciation).
- `confidence`: honest estimate that a native speaker of <D> accepts the `gsw` line as authentic (`high|medium|low`).
- `notes`: empty, or short English note on any doubt (word you are unsure of, ambiguity in the source).

## Rules
- Translate meaning faithfully: do not add, drop or soften information (amounts, deadlines, negations, conditions).
  A wrong negation or number makes the line useless.
- Keep speaker register: customers informal/spoken (may use `du` only if the source does; normally they address the
  assistant neutrally), assistant uses the polite form exactly as defined in the profile.
- Keep insurance terms recognisable as in the profile (e.g. `Franchise`, `Prämie`, `Selbstbehalt` spelled per profile).
- One source line -> one output line; keep sentence type and final punctuation (? . !).
- Do not "normalise" into generic Swiss German or into Zürich forms. Use your dialect's pronouns, negation, verb endings,
  vowels and vocabulary. Re-check the profile's pitfalls list every ~100 lines.
- If a word has no dialect form, use the Standard German word as Swiss speakers say it (spelled per profile).

## Process
1. Work in batches of ~40–60 lines (whole dialogues), append to the output file.
2. After every batch run: `~/apertus-data/.venv/bin/python DS/scripts/validate_translation.py <D> <T>`
   (it checks ids, digit equality gsw vs. source, no digits in gsw_spoken, forbidden forms) and fix all errors.
   Errors about missing ids are expected until you finish.
3. When complete: run the validator (must show 0 errors), then do a **self-review pass**: read all lines again
   against the profile's pitfalls and morphology tables; fix inconsistencies (same word spelled two ways, wrong verb
   ending, neighbouring-dialect forms). Lower `confidence` where you remain unsure, do not hide doubts.
4. Do not load ML models. Do not commit. Only write your output file (scratch files in your own temp dir).

Final message: line count, validator result, confidence distribution, 5 example lines (de -> gsw -> gsw_spoken),
and recurring doubts that the profile does not resolve (these feed the QA step).
