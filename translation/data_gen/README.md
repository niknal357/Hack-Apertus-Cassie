# data_gen: synthetic DE -> dialect pipeline, step 1 (sources)

- `sources_de.jsonl` (900 lines): Standard German source sentences `{"id","de","domain","has_numbers"}`, Swiss spelling (no ß).
  Mix: css 405 (45 %), smalltalk/voicebot turns 180 (20 %), filler 90 (10 %), general 225 (25 %); 336 contain digits.
- `make_sources.py`: deterministic generator (seed 7). ~620 hand-written sentences + number templates (franchise x bill
  calculations in the simplified KVG model: franchise, then 10 % Selbstbehalt capped at CHF 700; premiums; dates).
- Domain facts in the sources are for translation practice only, not a fact base for the bot (e.g. hotline hours are illustrative).
- `../profiles/{ag,be,bs,gr,lu,sg,vs,zh}.md`: per-dialect profile cards (orthography, shibboleths, polite form, insurance
  terms, 6 shared example pairs) for the next step: prompting a dev-time LLM to translate each source into all 8 dialects.
- Spelling calibrated on the ETH SwissDial public samples (https://gitlab.inf.ethz.ch/ou-mtc-public/swiss-dial-samples, README
  examples for all 8 dialects) and spelling patterns of `i4ds/swiss-german-city-sentences_val` (no sentences copied: test set).
- Next: generate pairs, filter by number-multiset check + dialect-ID, disclose as synthetic (rules 2/6).

## Round 2: `sources_de_2.jsonl` (more diverse sources)

- 2,000 Standard German sentences (Swiss spelling, no ß, "Franken"), ids `n0001`..`n2000`,
  fields `{"id","de","domain","family","has_numbers"}`. Written one by one (DeepSeek, dev-time, disclosed), **no fill-in
  templates**: the first 900 were ~25 % number templates and too uniform.
- Mix: css 800 (40 %), smalltalk 500 (25 %, phone-voicebot turns: greetings, readbacks "Habe ich richtig verstanden, dass…?",
  confirmations, repair, waiting, closing), general 700 (35 %, everyday Swiss life). 252 contain digits (times, dates, prices,
  ages, amounts in natural use). Length 2-33 words; css 8-33 (72 sentences with 20+ words, subordinate clauses).
- CSS topics beyond franchise/Selbstbehalt: Prämien, Prämienverbilligung, Grund- vs Zusatzversicherung, Hausarzt/Telmed/HMO,
  Spital, Notfall, Unfall, Mutterschaft, Medikamente/Generika (40 %), Physio, Zahnarzt, Brille, Spitex, Ausland,
  Kündigung/Wechsel, Tiers garant/payant, Rückerstattung, Kostengutsprache, Datenschutz, Übergabe, clarifying questions,
  polite refusals of personal recommendations. Facts are for translation practice only, not a fact base for the bot.
- `family`: sentence-pattern id, unique per sentence except 5 deliberately reused frames (2-3 sentences each, different
  values). **Split train/test by `family`**, not by id. 1,993 families.
- Deduplicated against `sources_de.jsonl` by normalized text (lowercase, punctuation stripped); validated: unique ids/text,
  `has_numbers` == contains a digit, max 3 per family.
- Next: translate into the 8 dialects with the same `TRANSLATOR_BRIEF.md`, then the same number/dialect-ID filter.
