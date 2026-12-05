# Knowledge base: source cards

Dated source cards for the voicebot on Swiss health insurance (Franchise, Selbstbehalt, annual cap). German first, French where the source has it.

## Files

| File | Content | Provenance |
|---|---|---|
| `bag_passages.json` | 27 passages (German, plus French) from BAG, CSS, ch.ch, FMH, Fedlex | Verbatim from `origin/demo-one:demo-one/backend/knowledge/passages.json`, retrieved 2026-12-04 |
| `legal_rules.json` | Rules (`kind: rule`, German) and fixed replies (`kind: prepared_reply`) | `hackathon/partners/css/legal-rules.md`, as of 2026-12-04. Rules are translated from English; replies are verbatim |
| `facts.json` | Facts F1-F15 and contacts C1-C4, each in English and German (`-de`) | `experiments/arch-bench/facts.md` (a draft fact sheet) |
| `sample_bills.json` | Two **synthetic** bills (Anna, Lea) | The PDFs in `hackathon/partners/css/` |

There is no `fr_cards.json`: the only French source text is already in `bag_passages.json`.

## Schema

Each file is `{"_about": "...", "cards": [...]}` in UTF-8. A card matches `SourceCard` in `css_contract/deps.py`:

| Key | Meaning |
|---|---|
| `id` | Unique across all files |
| `title`, `text` | What the bot may quote |
| `url` | Source. For sample bills, the path of the PDF in this repo |
| `lang` | `de`, `fr`, `en` or `it` |
| `as_of` | ISO date the text was checked or retrieved |

Optional extra keys: `kind` (`rule`, `prepared_reply`, `fact`, `contact`, `sample_bill`), `publisher`, `keywords`, `valid_year`, `fixed` (use word for word), `origin` (where we took it from), `cites` (law article), `when` (when to use a reply), `no_advice` (never turn into a personal recommendation), `raw` (extracted PDF text). A loader that builds `SourceCard` must drop the extra keys.

## Before relying on a card

- Pregnancy rules change on 1 January 2027. `lr-pregnancy-until-2026` and `lr-pregnancy-from-2027` give both. `kb-mutterschaft-01` and `fact-F8` only give the old one.
- The deadline cards and `reply-change-deadline` are written for 4 to 31 December 2026. Choose by today's date.
- Prepared replies contain `[brackets]` to fill in. Check that `reply-consent` is true before showing it. French versions are still to do.
- The legal rules are not a legal opinion.
- Contacts C1-C3 have no external source.

## Add a card

1. Put it in the file that matches its provenance (or a new `*.json` with the same shape).
2. Give it a new `id`, fill every `SourceCard` key, and set `as_of` to the day you checked the source.
3. Take the text from the source. Don't write it from memory. Mark translations in `_about`.
4. Check that ids are still unique:

```bash
python -c "import json,glob; c=[x for f in glob.glob('knowledge/*.json') for x in json.load(open(f,encoding='utf-8'))['cards']]; assert len(c)==len({x['id'] for x in c}) and all(x[k] for x in c for k in ('id','title','text','url','lang','as_of')); print(len(c),'cards ok')"
```

## The CSS website: `css-website/`

`css-website/` is what CSS says publicly on www.css.ch, read on 4 Dec 2026 during the event and
summarised for the voicebot. Its own `README.md` explains every part.

### What is in this repo

| Part | Content |
|---|---|
| `css-website/topics/` | 14 German digests: facts with a source link, 407 typical customer questions with answers, processes, notes for the bot, contradictions between CSS sources |
| `css-website/reference/` | Generated lists: 94 agencies, page and PDF directories, language versions, the independent check of digest 02 |
| `css-website/manifest.jsonl`, `pdf_manifest.jsonl` | One line per crawled page / PDF (address, title, language, local file name) |
| `css-website/_tools/` | The crawl and build scripts and the brief the digest writers got |

### What is not in this repo

The crawl itself: the page and PDF texts (`pages/`, `pdfs/`) and the cache of fetched files (`_raw/`).
They are CSS's own texts, copied in full, so they stay out of this openly licensed repository and are
git-ignored. `_tools/crawl.py` and `_tools/pdfs.py` rebuild them locally, by hand; nothing fetches css.ch
on its own. See [`css-website/README.md`](css-website/README.md#rebuilding-the-crawl).

### How the bot uses it

The voicebot answers from the rule cards in [`cards/`](cards/README.md), which were built from the digests
and the CSS sources and are checked. It does not read the crawl. Only the optional neural search
(`CASSIE_RAG=1`) and the experiments read it: `experiments/context-selection/pipeline.py` cuts the
digests into cards and, when the crawl is there, the pages into sections; `check_knowledge.py` checks the
digest cards against the pages and PDFs; `experiments/rag-bench/` indexes the pages. See
`experiments/context-selection/README.md`.

### Model that produced the digests (development only)

DeepSeek. Digest 02 (Franchise, Selbstbehalt,
Spitalbeitrag) was checked claim by claim in a second pass; the other digests are unchecked
summaries, so wording and numbers for customer answers should be taken from the cited page or PDF.
