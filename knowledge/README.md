# Knowledge

`css-website/` is what CSS says publicly on www.css.ch, fetched on 4 Dec 2026 during the event and
prepared for the voicebot. Its own `README.md` explains every part (it describes the full crawl;
this repo holds the part listed below).

## What is in this repo

| Part | Content |
|---|---|
| `css-website/topics/` | 14 German digests: facts with a source link, 407 typical customer questions with answers, processes, notes for the bot, contradictions between CSS sources |
| `css-website/pages/de/` | 652 German web pages as Markdown: every page a digest cites, plus the part of the site the bot answers from (`richtig-versichert`, `schnell-erledigt`, `meine-gesundheit/beratung`, `meine-gesundheit/gesundheit-foerdern`). Each file starts with its css.ch address |
| `css-website/pdfs/` | Text of the 354 PDFs the digests cite (conditions, regulations, product sheets, fact sheets) |
| `css-website/reference/` | Generated lists: 94 agencies, page and PDF directories, language versions, the independent check of digest 02 |
| `css-website/manifest.jsonl`, `pdf_manifest.jsonl` | One line per crawled page / PDF (address, title, language, local file). They list the whole crawl, so most file names in them are not in this repo |
| `css-website/_tools/` | The crawl and build scripts and the brief the digest writers got |

The page and PDF texts are CSS's own wording, copied so the bot can quote and cite it. Every file
keeps its source address.

## What is not in this repo

- The French, Italian and English pages and the rest of the German site (about 1,200 pages, mostly
  the health magazine, which the bot must not answer medical questions from).
- PDFs no digest cites.
- The cache of fetched HTML and PDF files (about 800 MB).

`_tools/crawl.py` and `_tools/pdfs.py` rebuild all of it.

## How the bot uses it

`experiments/context-selection/pipeline.py` reads this folder: it cuts the digests into cards and
the pages into sections, and picks the few pieces a spoken question needs.
`check_knowledge.py` checks the digest cards against the pages and PDFs, `run_cards_eval.py` tests
the selection with the real Apertus. See `experiments/context-selection/README.md`.

## Model that produced the digests (development only)

DeepSeek. Digest 02 (Franchise, Selbstbehalt,
Spitalbeitrag) was checked claim by claim in a second pass; the other digests are unchecked
summaries, so wording and numbers for customer answers should be taken from the cited page or PDF.
