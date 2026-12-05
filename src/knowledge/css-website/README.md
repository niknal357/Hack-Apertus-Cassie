# CSS website knowledge

What CSS says publicly on www.css.ch, read on 4 Dec 2026 during Hack Apertus Basel and summarised for the
voicebot. This folder holds our own work: the digests, the reference lists, the manifests and the scripts.
The crawl itself (`pages/`, `pdfs/`: CSS's texts, copied in full) is not in the repository, because it is
CSS's copyright. Anyone can rebuild it locally with the scripts in `_tools/` (see
[Rebuilding the crawl](#rebuilding-the-crawl)). Only the optional neural search (`CASSIE_RAG=1`) and some
experiments need it; the voicebot itself does not.

The CSS content is kept in its original languages. The digests are written in German. Only this
README and the inventory are in English, like the other project notes.

## Start here

| If you want to | Open |
|---|---|
| Read what CSS says about a topic | `topics/` (German digests) |
| Find the original wording | the source link on each line of a digest, or `pages/de/…` and `pdfs/de/…` after [rebuilding the crawl](#rebuilding-the-crawl) |
| See what we had before today | `00_vorhandenes-material.md` |

## What is here

| Folder / file | Content | Size |
|---|---|---|
| `topics/` | 14 German digests, one per topic. Each has: facts with a source link on every line, typical customer questions with answers, processes, guardrail notes for the bot, contradictions found on css.ch, list of sources | about 143,000 words, 407 customer questions |
| `pages/` (local only, git-ignored) | The website: one Markdown file per page, same folders as the site. Front matter: `url`, `title`, `breadcrumb`, `description`, `lastmod`, `alternates` (other languages), `pdfs`, `words` | 7,217 pages (de 1,842 · fr 1,827 · it 1,814 · en 1,734), 4.17 million words |
| `pdfs/` (local only, git-ignored) | Text of every PDF on www.css.ch that the pages link to: conditions (AVB, ZB), regulations, product sheets, fact sheets, forms, annual reports | 1,238 PDFs (de 353 · fr 333 · it 321 · en 227), 7,629 pages, 2.6 million words |
| `reference/` | Lists generated from the crawl: `agenturen.md` / `.json` (94 agencies: address, phone, hours), `seitenverzeichnis-de.md`, `sprachversionen.md` (same page in four languages), `aktualitaet.md` (how old the pages are), `pdf-verzeichnis.md`, `gesundheitsmagazin-index.md`, `externe-links.md`, `pruefung-02-kostenbeteiligung.md` (independent check of digest 02) | |
| `manifest.jsonl`, `pdf_manifest.jsonl` | One JSON line per page / PDF, for loading into the product | |
| `_tools/` | The scripts: `crawl.py`, `pdfs.py`, `build_reference.py`, and `digest-brief.md` (the instructions the digest writers got) | |
| `_raw/` (local only, git-ignored) | Cache of the fetched HTML and PDFs (about 800 MB). Lets you rebuild the Markdown without fetching again | |

### The digests

| File | Topic | Written by |
|---|---|---|
| `01_grundversicherung-und-modelle.md` | Basic insurance, the five models and their rules, health networks | DeepSeek |
| `02_kostenbeteiligung-franchise-selbstbehalt.md` | Franchise, Selbstbehalt, Spitalbeitrag, worked examples. **The core of the challenge** | DeepSeek, checked in a second pass |
| `03_praemien-sparen-wechsel-vertrag.md` | Premiums, discounts, Prämienverbilligung, switching, cancelling, contract | DeepSeek |
| `04_zusatzversicherungen.md` | Supplementary health insurance (myFlex, Livo, dental, Taggeld …) | DeepSeek |
| `05_weitere-versicherungen.md` | Household, liability, legal, travel, life and pension products | DeepSeek |
| `06_rechnung-zahlung-leistungen.md` | Bills, payment, reminders, and "what does CSS pay for …" | DeepSeek |
| `07_selber-erledigen-mycss-kontakt.md` | Contact channels, myCSS portal and app, every self-service task | DeepSeek |
| `08_lebenssituationen.md` | Turning 18, moving, baby, abroad, military, death in the family … | DeepSeek |
| `09_ueber-css.md` | The company: structure, figures, management, innovation, media releases | DeepSeek |
| `10_leistungserbringer-und-ventures.md` | What CSS tells doctors and therapists; SwissHealth Ventures | DeepSeek |
| `11_gesundheitsangebote-und-beratung.md` | Medical advice lines, Well, health coaches, Gesundheitskonto, active365 | DeepSeek |
| `12_pdf-bibliothek.md` | Which document applies to what; the binding rules from the conditions (AVB, ZB) and regulations; changes from 1.1.2027; annual report 2025 figures; forms; catalogue of all 354 German PDFs | DeepSeek |
| `13_glossar-de-fr-it-en.md` | 382 terms in German, French, Italian, English, in CSS's own wording | DeepSeek |
| `14_digitale-kanaele-ausserhalb-css-ch.md` | Premium calculator, myCSS login and app, other CSS apps, existing CSS chatbots, open premium data | DeepSeek (with web access) |

## What matters most for the bot

1. **CSS's own pages contradict each other in places, and the conditions outrank the web pages.**
   Examples: maximum saving for franchise CHF 1'500 (CHF 70.80 per month on the page, CHF 70.00 in
   the PDF); Selbstbehalt cap for children in Multimed (CHF 350 on the page, CHF 200 in the PDF);
   the penalty for breaking model rules is described three ways. Every digest ends with a section
   listing these. The bot should cite the page it used and name the year.
2. **CSS recommends franchises and models on its own pages** ("Unter CHF 2'000? Wählen Sie
   Franchise CHF 2'500", "perfekt für Sie"). The challenge forbids our bot to do that. The quotes
   are collected under "Hinweise für den Bot" in each digest, so those passages can be tagged and
   kept out of answers.
3. **Things the site does not say**, where the bot must hand over instead of guessing: a deadline
   for submitting bills, how long a refund takes, discounts for yearly payment, any 2027 values for
   Franchise or Selbstbehalt.
4. **The conditions change on 1.1.2027, and css.ch links old and new editions side by side.**
   26 sets of supplementary-insurance conditions get a 25-day right to cancel after a premium
   increase caused by moving house, and a stricter duty to call the emergency centre abroad. The
   new editions sit under `pran/anpassungen/`; the `avb/` and `zb/` folders mostly still hold the
   older ones. Before quoting a condition, check the edition date. Details: digest 12.
5. **New since our earlier research:** vaccinations are exempt from the franchise since 1.1.2026;
   TARMED ended on 31.12.2025; the Italian page now says 40% (not 20%) for the higher medicine
   co-payment; residents of canton Zug get at most 2% back for emergencies outside EU/EFTA/UK in
   2026 and 2027.
6. **CSS already has AI assistants:** a chatbot inside myCSS that explains benefit statements
   ("Rechnung einfach erklärt"), a website helper called "Sia", and "Schwiizerdütsch" as an
   interface language in myCSS. None of them takes speech or answers in the customer's regional
   dialect. Details and what could not be verified: digest 14.
7. **Handover is well documented:** one table in digest 07 maps each kind of personal request (my
   bill, my refund, my policy, my address) to the CSS channel that handles it; `reference/agenturen.json`
   has the agencies.
8. **About 1,150 German pages are health-magazine and lexicon articles** (illnesses, home remedies,
   nutrition). They are in the crawl because they are on the site, but the bot must not answer
   medical questions from them. Digest 11 says which CSS service to refer to instead.

## How to use it in the product

- **Retrieval corpus** (needs the local crawl). A sensible first index is the German insurance and service pages plus the
  health-services pages: `pages/de/privatkunden/richtig-versichert`, `…/schnell-erledigt` (without
  `agenturen/`), `…/meine-gesundheit/beratung`, `…/meine-gesundheit/gesundheit-foerdern`. That is
  355 pages and about 171,000 words. Add the same folders in `pages/fr` for French.
- **Chunking.** Split at `##` and `###` headings. FAQ blocks are `###` question headings followed by
  the answer (514 of them in the German insurance and service pages). Keep `url`, `title`, `lang`
  and `lastmod` from the front matter with each chunk; show the year in the citation.
- **Guardrails.** Tag the passages quoted under "Hinweise für den Bot" as advice or advertising.
- **Evaluation.** The 407 "Typische Kundenfragen" with sourced answers can serve as a test set next
  to the 10 official clips.
- **Wording.** `topics/13_glossar-de-fr-it-en.md` and `reference/sprachversionen.md` give the CSS
  term in each language.

## How it was made

1. **Crawl** (`_tools/crawl.py`): the four sitemaps of css.ch (de, fr, it, en) plus two rounds of
   links found on the pages themselves (718 pages are not in any sitemap). `robots.txt` was
   respected (it only excludes `/content/css/*`). Four requests in parallel, about three per second.
   Public pages only: no login, no form was submitted, no personal data sent. 19 linked URLs
   returned 404.
2. **Markdown**: the main content of each page, with tables, FAQ accordions, product comparison
   grids and the labels of online forms. Left out: navigation, footer, images, share and feedback
   widgets, the premium-calculator form.
3. **PDFs** (`_tools/pdfs.py`): every PDF on www.css.ch that a page links to, read with PyMuPDF.
   No OCR: 10 PDFs are scans or empty forms and have almost no text.
4. **Digests**: language models read the local files (no web access, except digest 14) and wrote
   one file per topic following `_tools/digest-brief.md`. Digest 02 was then checked claim by claim
   against the sources in a separate pass (185 claims, 45 findings) and corrected; the report is
   `reference/pruefung-02-kostenbeteiligung.md`.
5. **Reference lists**: generated by script from the crawl.

Models used (development only; none of this runs in the product): Claude Fable 5.2 (crawler,
conversion, reference lists, this README) and DeepSeek (digests 01 through 14 and the check of digest 02). These belong in the model list of the technical report.

## Rebuilding the crawl

Nothing fetches css.ch on its own: not the voicebot, not `start.sh`, not the tests. Run these steps by hand,
from this folder, when you want the pages (Python 3.11 or newer; about an hour at three requests per second,
and about 800 MB in `_raw/`):

```sh
pip install requests beautifulsoup4 lxml markdownify pymupdf pymupdf4llm
mkdir -p _raw/sitemaps
for l in de fr it en; do curl -sf -o _raw/sitemaps/$l.sitemap.xml https://www.css.ch/$l.sitemap.xml; done
python _tools/crawl.py fetch      # sitemaps -> _raw/html (resumable)
python _tools/crawl.py extract    # -> pages/ and manifest.jsonl, plus _raw/pdf_links.json and _raw/discovered_links.txt
python _tools/crawl.py fetch --extra _raw/discovered_links.txt && python _tools/crawl.py extract   # pages linked but not in a sitemap (twice on 4 Dec)
python _tools/pdfs.py fetch       # _raw/pdf_links.json -> _raw/pdf
python _tools/pdfs.py extract     # -> pdfs/ and pdf_manifest.jsonl
```

`pages/`, `pdfs/` and `_raw/` are git-ignored, so the crawl cannot be committed by accident. The two extract
steps rewrite `manifest.jsonl` and `pdf_manifest.jsonl`; `git checkout -- manifest.jsonl pdf_manifest.jsonl`
puts back the committed snapshot of 4 Dec 2026. The site changes, so a new crawl will differ in places from the
one the digests were written from. `python _tools/build_reference.py` regenerates `reference/` from it.

What needs the crawl: the neural search in the harness (`CASSIE_RAG=1`, see
[`css_harness/README.md`](../../css_harness/README.md)), `experiments/rag-bench/`, and the page-reading scripts of
`experiments/context-selection/`. Without it they say so and stop, or, for the harness, fall back to BM25 over
the rule cards, which is the default anyway.

## Limits

- **The digests are summaries written by models.** Only digest 02 was checked against the sources by
  a second model. For anything the bot shows a customer, take the wording and the numbers from
  the CSS source (the link on each line), not from a digest. The voicebot takes them from the
  checked rule cards in [`knowledge/cards`](../cards/README.md).
- **Snapshot of 4 Dec 2026.** Amounts and deadlines change with the year; `lastmod` in each file
  says when CSS last touched the page.
- **Not captured**, because it is not static page content: premiums (the calculator at
  calculator.css.ch), the doctor, hospital and therapist search, the agency search by postcode,
  everything behind the myCSS login. Official premiums are open data from the BAG (see digest 14).
- **Left out on purpose:** the names, direct numbers and e-mail addresses of the advisors listed on
  the agency pages. The agency itself (address, phone, opening hours) is kept.
- **PDF text** loses some table layout; check the original PDF (link in each file) before quoting a
  table.

## Why the crawl is not in the repository

The submission repository is public and licensed Apache-2.0 / CC-BY-4.0. The challenge allows using
public CSS information, but publishing a full copy of the website under an open licence is a different
thing. So the repository holds only our own work: `topics/`, `reference/`, the manifests, `_tools/` and
this README, with links to the sources. The digests summarise and cite; they quote CSS only in short,
attributed passages (checked on 5 Dec 2026: at most 17 % of any digest's words are in a verbatim run of
eight or more words from the crawl, mostly tables of amounts and the advice sentences quoted under
"Hinweise für den Bot").
