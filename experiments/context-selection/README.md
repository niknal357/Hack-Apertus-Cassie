# Context selection: stress test with the real Apertus

Question: given a customer question, can Apertus pick the right piece of CSS knowledge to feed
into the answer, fast enough for a voice conversation?

This is an experiment, not part of the product. It tests step 9 of the pipeline in
`mockups/context-pipeline/index.html` (walk the folder tree, search, let Apertus pick, confirm)
against the crawled CSS website, because the XML knowledge files do not exist yet.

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

```
python -m venv .venv && .venv/Scripts/pip install numpy
PYTHONUTF8=1 .venv/Scripts/python -u run_eval.py --kb <css-website-knowledge> --env <file with LLM_BASE_URL and LLM_API_KEY>
PYTHONUTF8=1 .venv/Scripts/python check_labels.py --kb <css-website-knowledge> results/results_8b_api-only.json
```

`--light apertus-v1-5-70b` runs the votes on the 70B, `--limit 10` runs a quick sample,
`--tag name` names the result file.

## Files

- `selection.py`: corpus loader, keyword search, gateway client, folder tree, tree walk, pick, yes/no check.
- `run_eval.py`: runs all methods on the test set and prints the tables.
- `check_labels.py`: recounts picks that hold the same sentence on another page.
- `make_sample.py`: drew the 84 pages the questions were written for.
- `testset/`: questions (written by DeepSeek from the pages, development only) and off-topic questions.
- `tree_descriptions.json`: one line per website folder, written once by the 70B.
- `results/`: full per-question results of the runs above.
