# Brief 02: Evidence-based dialect profile (one dialect per worker)

Repo checkout (shared, do not switch branches, do not commit): `/Users/benajaheger/.t3/worktrees/Apertus/t3-875f1237-f6056c248e542728`
Dataset dir: `training-data/css-health-insurance-swiss-german-8-dialects-piper-synthetic/` (below: `DS/`).

## Goal
Later, ~6 different translator agents will each translate ~600 Standard German lines (health-insurance customer
service dialogues) into YOUR dialect. They must all write the **same, authentic** variety with **consistent
spelling**. Your job: write the reference profile they will follow, built on **evidence**, not guesses.

Dialect codes: `ag` Aargau, `be` Bern (Stadt/Mittelland), `bs` Basel-Stadt (Baseldytsch), `gr` Graubünden (Chur Rhine-valley German, not Walser/Romansh), `lu` Luzern/Innerschweiz, `sg` St. Gallen, `vs` Oberwallis (Walliserdeutsch), `zh` Zürich.
These are the 8 SwissDial dialects; the speech will be synthesized with the Piper voices trained on ETH SwissDial
(`d41k4n/piper-swissdial`), so the **spelling must follow SwissDial conventions** (Dieth-like, phonetic, WhatsApp-style
dialect writing, no ß, numbers as digits in the `gsw` field).

## Inputs
- Existing short card: `DS/profiles/v1_<D>.md` and `DS/profiles/v1_README.md` (good start, partly marked `(?)` = unverified). Check every `(?)`.
- Web (search actively, cite URLs): ETH SwissDial samples https://gitlab.inf.ethz.ch/ou-mtc-public/swiss-dial-samples and the SwissDial paper (arXiv 2103.11401); Alemannic Wikipedia (als.wikipedia.org) articles on the dialect and articles written in it; Wikipedia (de) dialect articles (e.g. "Berndeutsch", "Baseldeutsch", "Zürichdeutsch", "Walliserdeutsch", "Bündnerdeutsch", "Luzerndeutsch", "St. Galler Dialekt", "Aargauer Dialekt"); Schweizerisches Idiotikon (idiotikon.ch); Kleiner Sprachatlas der deutschen Schweiz / SADS summaries; dialect dictionaries and grammars (e.g. Marti "Bärndütschi Schrybwys", Suter "Baseldeutsch-Grammatik", Weber "Zürichdeutsche Grammatik", Bossard/Fischer for Luzern, Wipf/Bohnenberger for Wallis); dialect writing guides (Dieth-Schreibung); radio/podcast transcripts and dialect websites; Glossaries of Swiss German health/insurance words.
- Local corpora (read-only; good for frequency evidence; quote short forms, do not copy whole sentences into the profile examples):
  - `~/apertus-data/raw/sgtext.parquet` (cols text, source, license, region, de_aligned, meta) — filter by `region`.
  - `~/apertus-data/raw/wikipairs.parquet` (source, gsw_text, de_text, dialect).
  - `~/apertus-data/raw/statworx.parquet` (sentence, label), `~/apertus-data/raw/did_ch/train.parquet`, `~/apertus-data/raw/archimob_r1/` (ArchiMob XML transcripts with speaker regions), `~/apertus-data/raw/ntrex/newstest2019-ref.gsw-BE.txt` and `gsw-ZH.txt` (professional BE/ZH translations).
  - `~/apertus-data/raw/city.parquet` = held-out TEST set: spelling evidence only, never copy sentences.
  Use `~/apertus-data/.venv/bin/python` (pandas available). Grep for competing variants (e.g. `nid` vs `nit`, `Rächnig` vs `Rechnig`) and report counts.

## Output: `DS/profiles/<D>.md` (Markdown, ~250–450 lines)
1. **Scope**: which local variety exactly (e.g. city vs. regional), and how we handle internal variation (pick ONE variant, say why).
2. **Orthography rules for this dataset**: vowel length doubling, ä/e, ie/ue/üe diphthongs, l-vocalisation (BE), k->ch, st/sp -> scht/schp spelling choice (`Selbschtbehalt` vs `Selbstbehalt`: decide and be consistent), article clitics (`d`, `s`, `ds`, `D'`), n-insertion (`wo-n-i`), capitalization, punctuation. Align with SwissDial; where SwissDial is inconsistent pick the majority form and say so.
3. **Morphology tables**: personal pronouns (incl. polite form and its verb agreement), articles, verb paradigms for at least: sein, haben, werden, können, müssen, wollen, sollen, dürfen, gehen, kommen, geben, nehmen, sagen, machen, zahlen, schicken, bekommen, wissen, sehen/luege, tun; past participles; infinitive endings; plural verb ending; subjunctive forms used in polite requests (`chönnted Si`, `wäred`, `hätt`); diminutives; negation; question words; prepositions/conjunctions (weil, dass, wenn, ob, damit, aber, oder, also).
4. **Numbers and units as spoken** (needed for the `gsw_spoken` field): 0–20, tens, hundreds, thousands (e.g. 1'500, 2'500), 10 %, `CHF 300`, `Fr. 15.50` (Franke/Rappe), ordinals for dates (`am 30. Novämber`), years (2026), times (`am halbi nüüni`, `8 Uhr`), phone numbers digit by digit, month and weekday names.
5. **Lexicon (≥ 200 entries)** Standard German -> dialect, focusing on this domain: Krankenkasse, Versicherung, Grundversicherung, Zusatzversicherung, Prämie, Franchise, Selbstbehalt, Kostenbeteiligung, Rechnung, Leistungsabrechnung, Rückerstattung, Arzt, Hausarzt, Spital, Notfall, Apotheke, Medikament, Rezept, Unfall, Schwangerschaft, Brille, Zahnarzt, Physiotherapie, Kündigung, Frist, Vertrag, Konto, Adresse, Umzug, Kind, Geburt, Formular, App, Termin, Brief, Post, E-Mail, Telefon, warten, verstehen, erklären, helfen, fragen, Antwort, richtig, falsch, genau, ungefähr, natürlich, leider, gern, danke, bitte, Entschuldigung, Moment, nächstes Jahr, letzten Monat, heute, morgen, gestern, schon, noch, nur, auch, immer, nie, etwas, nichts, viel, wenig, mehr, weniger, etc. Mark for each: evidence (URL / corpus count / SwissDial) or `(inferred)`. Note which Standard-German loanwords stay unchanged in natural speech (e.g. `Franchise`, `Prämie`, `App`).
6. **Shibboleths & pitfalls**: forms that distinguish this dialect from its neighbours, and typical errors an LLM makes (e.g. using Zürich `nöd`/`gsi` patterns everywhere, `Grüezi` in Bern, generic `-ed` plural). Give "wrong -> right" pairs.
7. **Customer-service phrases (≥ 40)**: greetings, closing, "einen Moment bitte", "habe ich richtig verstanden", "können Sie das wiederholen", "ich verbinde Sie mit einer Beraterin", "das darf ich Ihnen nicht persönlich empfehlen", "gibt es sonst noch etwas", etc., in the agreed form.
8. **Reference sentence pairs (≥ 60)**: Standard German -> dialect, health-insurance customer-service context, mixed customer/assistant, ~30 % with numbers. Each written following your rules; prefer pairs adapted from attested material (cite) where possible.
9. **Confidence notes**: what you are unsure about and why; disagreements between sources.
10. **Sources**: numbered list of all URLs and corpus queries used.

Also write `DS/profiles/<D>_lexicon.tsv` (columns: `de`, `gsw`, `pos`, `evidence`, `note`) with the lexicon from section 5 (machine-readable for automatic checks later), and `DS/profiles/<D>_checks.json`:
`{"must_not_contain_regex": ["\\bnöd\\b", ...], "expected_markers": ["\\bnid\\b", ...], "notes": "..."}` with forms that should never appear in your dialect (neighbouring-dialect forms) and frequent markers that should appear — only include patterns you are confident in (these will auto-flag translator output).

Rules: be concrete, evidence first; when evidence is thin, say so, do not invent. Do not load ML models. Do not commit. Only write the three output files (scratch in your own temp dir).

Final message: summary of the variant choice, the 10 most important rules, number of lexicon entries with evidence vs inferred, and your remaining doubts.
