# Knowledge

`css-website/` is what CSS says publicly on www.css.ch, fetched on 4 Dec 2026 during the event and
prepared for the voicebot. Its own `README.md` explains every part.

## What is in this repo

| Part | Content |
|---|---|
| `css-website/topics/` | 14 German digests: facts with a source link, 407 typical customer questions with answers, processes, notes for the bot, contradictions between CSS sources |
| `css-website/reference/` | Generated lists: 94 agencies, page and PDF directories, language versions, the independent check of digest 02 |
| `css-website/manifest.jsonl`, `pdf_manifest.jsonl` | One line per crawled page / PDF (address, title, language, local file) |
| `css-website/_tools/` | The crawl and build scripts and the brief the digest writers got |

## What is not in this repo

The crawled pages (`pages/`, 7,217 files) and PDF texts (`pdfs/`, 1,238 files) are CSS's own texts
copied in full. They are kept on the team's machines and are not published here until the team has
decided whether a full copy may go into a public repository. The scripts in `_tools/` rebuild them.
The file names in the manifests point to that local copy.

## How the bot uses it

`experiments/context-selection/cards.py` cuts the digests into small cards (one fact, one question
with its answer, one process, one glossary term). `check_knowledge.py` checks the cards against the
crawled pages and PDFs, `run_cards_eval.py` tests with the real Apertus whether the right card is
found for a spoken question. See `experiments/context-selection/README.md`.

## Model that produced the digests (development only)

DeepSeek. Digest 02 (Franchise, Selbstbehalt,
Spitalbeitrag) was checked claim by claim in a second pass; the other digests are unchecked
summaries, so wording and numbers for customer answers should be taken from the cited page or PDF.
