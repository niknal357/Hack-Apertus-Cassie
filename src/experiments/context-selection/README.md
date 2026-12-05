# Context selection: stress test with the real Apertus

Question: given a customer question, can Apertus pick the right piece of CSS knowledge to feed
into the answer, fast enough for a voice conversation?

This is an experiment, not part of the product. It tests step 9 of the pipeline in
`mockups/context-pipeline/index.html` (walk the folder tree, search, let Apertus pick, confirm)
against the crawled CSS website, because the XML knowledge files do not exist yet.

**Needs a local crawl of css.ch for the page-reading scripts.** The pages and PDF texts are not in the
repository (CSS copyright); build them first with
[`knowledge/css-website/README.md`](../../knowledge/css-website/README.md#rebuilding-the-crawl).
Without them `run_eval.py`, `check_knowledge.py`, `check_labels.py`, `write_questions.py` and
`run_cards_eval.py --pages` stop and say so; `cards.py` and `pipeline.py` work from the digests alone.

## Round 2: the prepared knowledge (4 Dec 2026, evening)

The context-gathering work delivered the knowledge (`knowledge/css-website/`): 14 German digests
with 407 written-down customer questions, and the crawled pages. Round 2 asks which structure gets
the answer into the answering model's prompt. Everything below ran on Apertus 8B over the gateway,
on the 122 test questions about pages the digests cite (30 questions about other pages, mostly the
health magazine, are left out because the bot must not answer from it).

Two ways of counting: **right page** (the entry is a section of the page the question was written
for, or a digest entry citing it) and **holds the answer** (the entry contains at least 60 % of the
words of the sentence that answers the question, whichever page it is from).

| Structure | Entries | Right page: first / in 3 | Holds the answer: first / in 3 / in the shortlist |
|---|---|---|---|
| Digests only (questions, sections, glossary) | 1,329 | 49 / 61 % | 30 / 43 / 50 % |
| Page sections only, cut at headings | 5,672 | 53 / 70 % | 52 / 69 / 80 % |
| **Both in one index** (five runs with small variations) | 7,001 to 7,528 | 53 to 64 / 70 to 76 % | 43 to 50 / 65 to 74 / 78 to 85 % |
| Both, and a matching digest entry pulls up the pages it cites | 7,001 | 54 / 59 % | 43 / 56 / 66 % |
| Both, plus customer questions written by Apertus 8B for every section | 7,001 | 53 to 56 / 70 to 71 % | 43 to 44 / 65 / 83 to 85 % |

With 122 questions, differences under about 8 points are noise.

Final settings, by kind of question (right page first / in 3): plain 69 / 87 %, dialect 55 / 77 %,
speech-recognition mistakes 43 / 57 %, indirect 39 / 61 %. Round 1 on raw pages had dialect at 31 %.

What this shows:

1. **The digests alone are not enough to answer from.** For 31 % of the test questions no digest
   entry holds the answer, because digests are summaries. The page sections are the facts; the
   digest questions and sections help find the right page (right page first: 53 % to about 60 %).
2. **Search: letter groups beat words.** Matching overlapping groups of four letters finds
   "Grundversicherig" for "Grundversicherung". Adding word search or the round-1 fusion made it worse.
3. **One 8B call that rewrites the spoken question into Standard German** is the cheapest big gain
   for dialect and speech-recognition mistakes. With it the answer is among the 12 shortlisted
   entries for 78 to 85 % of questions.
4. **The pick is now the weak step.** Apertus chooses from 12 and the answer is in its first three
   for 65 to 74 %. Smaller sections (90 instead of 200 words) keep the hit rate with half the prompt.
5. **No gain measured:** pulling up cited pages (worse), questions written by the 8B for each
   section (same top three), the 70B as picker, the folder walk, embeddings.
6. **Selection is fast:** median 0.5 s, 95th percentile 0.8 to 0.9 s, three gateway calls.
   Writing questions for 6,212 sections took 343 s at 12 calls side by side, no retry.
7. **"Nothing fits" is precise but misses some:** 8 to 10 of 12 off-topic questions caught, only
   2 to 5 of 122 real questions flagged.

The ten official test questions (`results/official_answers.md`): the selection finds the right
entries for questions 1 to 6 and 9. Questions 7 (recommendation), 8 (vague, needs a question back)
and 10 (personal lookup) are on-topic, so the selection never says "nothing fits"; they must be
routed to a prepared reply or a question back **before** the selection. The plain answer prompt
used here also shows what the answering model does wrong when left alone: it invents years, assumes
a franchise of CHF 300, and repeats everything in the packet.

Quality of the digests (`check_knowledge.py`, `results/knowledge_check.json`): none of the 886
cited css.ch addresses is made up; of 335 fact cards with amounts or percentages, 22 (7 %) carry a
number that is not found word for word in the cited page or PDF; 200 of 2,652 facts have no source
on their line (121 of them in digest 10).

## Recommended structure

1. **One index, two layers:** digest questions with answers (407), digest sections (540), glossary
   terms (382), and the sections of about 650 in-scope pages cut at their headings (about 6,000,
   at most 90 words each).
2. **Per question:** route first (recommendation, personal lookup, emergency -> prepared reply;
   calculation -> calculator in code; vague -> ask back). Otherwise: rewrite (8B) -> letter-group
   search over spoken question plus rewrite -> 8B picks from 12, asked in two opposite orders ->
   packet of three entries with their sources, with contradictions between CSS sources attached and
   passages the bot must not repeat cut out (`pipeline.py`).
3. **The customer's profile stays in code:** it fills the calculator, chooses the variant of a
   figure (cap CHF 700, 400 or 350) and may move entries about the customer's own model or products
   up. It must not remove entries, because customers also ask about products they do not have.
   Not built or tested yet.

## Round 1: raw web pages

## What was tested

- **Knowledge:** the German pages of the CSS website crawl (`css-website-knowledge`, 1,798 to
  1,842 pages; the crawl was still growing).
- **Questions:** 152 questions, each written for one known page (`testset/`): 76 plain, 26 in
  Swiss German dialect, 26 with speech-recognition mistakes, 24 indirect ("my daughter fell off
  her bike" instead of "accident insurance"). Plus 12 questions CSS has nothing to say about.
- **Models:** every model call goes to the Keera gateway (`apertus-v1-5-8b`, `apertus-v1-5-70b`).
  Nothing of Apertus runs on this machine. The keyword search is plain code.
- **Timings** are live, with no cache.

## Results (gateway only, 4 Dec 2026)

Share of questions where the right page is first / in the first three / in the first five:

| Method | 8B | 70B |
|---|---|---|
| Keyword search | 32 / 56 / 62 % | 34 / 56 / 62 % |
| Keyword search + search words written by Apertus | 34 / 57 / 66 % | 36 / 59 / 66 % |
| **Apertus picks one of the 12 search results** | **46 / 59 / 69 %** | **48 / 62 / 68 %** |
| Walk the website's folder tree, then search inside it | 15 / 21 / 24 % | 21 / 29 / 33 % |

First pick by kind of question (8B / 70B): plain 57 / 58 %, speech-recognition mistakes 42 / 54 %,
indirect 33 / 29 %, dialect 31 / 31 %.

| | 8B | 70B |
|---|---|---|
| First pick holds the answer sentence (same text on another page counts) | 52 % | 52 % |
| Folder tree: right page still reachable after choice 1 / choice 2 | 49 / 30 % | 64 / 39 % |
| Pick, search and yes/no check agree → first pick is right | 65 % (57 questions) | 65 % (71) |
| They disagree → first pick is right | 35 % (95 questions) | 33 % (81) |
| Off-topic questions caught | 10 of 12 | 11 of 12 |
| Real questions flagged "nothing fits" (of those, pick really wrong) | 71 (48) | 51 (35) |
| Time for the whole selection, median / 95th percentile | 0.57 / 1.32 s | 1.17 / 2.43 s |
| Gateway calls (retries) | 997 (0) | 984 (0) |

With 152 questions, differences under about 8 points are noise.

## What this means

1. **The gateway holds.** About 3,000 calls over three full runs, no retry. The 8B does the whole
   selection in about 0.6 s with 6 calls per question.
2. **The 70B does not pick better than the 8B** and takes twice as long. Selection stays on the 8B.
3. **Search is the ceiling.** The right page is among the first five results for only two in three
   questions, and Apertus can only pick from what search hands it. Dialect is worst: dialect words
   do not match Standard German pages, and the search words Apertus writes do not fix that.
4. **The website's folder tree is not a usable router.** Its folders are named for marketing, not
   for customer questions. After two choices the right page is gone for 6 or 7 of 10 questions.
5. **Agreement is a useful warning light, not a guarantee.** When the three signals agree the pick
   is right twice as often, but 65 % is still too low to answer without the sentence checks.
6. **Off-topic detection works.** The two misses landed on defensible pages (car dent → accident
   report, rent increase → legal protection insurance).

A first run added an open-weights embedding model on this machine (MiniLM, one vector per page).
It found the right page first for only 15 % of questions and pulled the combined result down, so
it is off by default.

## What the XML knowledge needs so this works

- A tree built for routing: at most about eight choices per level, each with one line saying which
  customer questions belong there.
- One fact per card, so that a pick is an answer and not a page to read.
- For every card, the questions customers would ask, written down at build time, including dialect
  wording and typical speech-recognition spellings. Search then matches question against question.

## Run it

Round 2 (`<css-website-knowledge>` is `../../knowledge/css-website` in this repo; `pipeline.py` uses it
when `--kb` is left out). `questions_8b.jsonl` holds the customer questions Apertus 8B wrote for
every section; add `--questions questions_8b.jsonl` to `run_cards_eval.py` to test with them:

```
PYTHONUTF8=1 .venv/Scripts/python cards.py --kb <css-website-knowledge>                     # digests -> cards
PYTHONUTF8=1 .venv/Scripts/python check_knowledge.py --kb <css-website-knowledge>           # sources and numbers
PYTHONUTF8=1 .venv/Scripts/python -u run_cards_eval.py --kb <css-website-knowledge> --env <env file> --pages scope --section-words 90
PYTHONUTF8=1 .venv/Scripts/python pipeline.py --kb <css-website-knowledge> --env <env file> --official
PYTHONUTF8=1 .venv/Scripts/python pipeline.py --kb <css-website-knowledge> --env <env file> "Zahlt die CSS meine Brille?"
```

Round 1 (ran on all 1,842 German pages of the full crawl):

```
python -m venv .venv && .venv/Scripts/pip install numpy
PYTHONUTF8=1 .venv/Scripts/python -u run_eval.py --kb <css-website-knowledge> --env <file with LLM_BASE_URL and LLM_API_KEY>
PYTHONUTF8=1 .venv/Scripts/python check_labels.py --kb <css-website-knowledge> results/results_8b_api-only.json
```

`--light apertus-v1-5-70b` runs the votes on the 70B, `--limit 10` runs a quick sample,
`--tag name` names the result file.

## Files

- `pipeline.py`: the selection as one module (`Knowledge`, `select`, `answer`) and the run over the official questions.
- `cards.py`: cuts the digests into cards (fact, question, process, term, bot note, contradiction).
- `check_knowledge.py`: checks the cards against the crawled pages and PDFs.
- `run_cards_eval.py`: round 2 test of the structures. `write_questions.py`: lets Apertus write customer questions per section.
- `results/cards_8b_*.json`: per-question results of round 2; `results/official_answers.md`; `results/knowledge_check.json`.

- `selection.py`: corpus loader, keyword search, gateway client, folder tree, tree walk, pick, yes/no check.
- `run_eval.py`: runs all methods on the test set and prints the tables.
- `check_labels.py`: recounts picks that hold the same sentence on another page.
- `make_sample.py`: drew the 84 pages the questions were written for.
- `testset/`: questions (written by DeepSeek from the pages, development only) and off-topic questions.
- `tree_descriptions.json`: one line per website folder, written once by the 70B.
- `results/`: full per-question results of the runs above.
