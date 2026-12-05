# Brief for the people writing the RAG test questions

We are building retrieval (RAG) for a voicebot of the Swiss health insurer CSS. A customer speaks a
question; speech recognition turns it into text; retrieval must find the few passages of the CSS
website that answer it; Apertus then answers from those passages only. This test set decides which
retrieval design we ship, so it must look like what real callers say, not like the website.

## The knowledge

`knowledge/css-website/` (paths in the test set are relative to this folder; `pages/` and `pdfs/` are a
local crawl that is no longer in the repository, see its README):
- `pages/de/...md`: 652 German css.ch pages, Markdown with a YAML header (url, title).
- `pdfs/...md`: text of 354 PDFs (insurance conditions, product sheets, regulations, reports).
- `topics/*.md`: 14 summaries written by models. **Do not use them as sources**; they are part of
  what we test. You may read them to find where things are.

## What a good question is

- Something a CSS customer (or prospective customer) would plausibly ask a phone/voice assistant.
- **Answerable from one short passage** (one to three sentences, or a short list) of one source file.
- Written in the customer's words. Customers often do not know the terms ("Franchise",
  "Selbstbehalt", "Komplementärmedizin", "Telmed"). Do **not** copy distinctive phrases from the
  page into the question; paraphrase the need the way a layperson would.
- Spread across the files you were given. At most 3 questions per source file, except core
  cost-sharing pages (Franchise, Selbstbehalt, Kostenbeteiligung, Prämien, Modelle), which may have more.
- Avoid questions whose answer depends on the caller's personal contract or data (those go in the
  unanswerable set, if you were asked to write it).

## Styles (field `style`), mix per file roughly

| style | share | what it looks like |
|---|---|---|
| `plain` | 35 % | Standard German, as typed or cleanly transcribed |
| `dialect` | 20 % | Swiss German written as people write it in chats (Zürich, Bern, Basel, Wallis, Innerschweiz, St. Gallen; vary them), e.g. "Wie vill mues i sälber zale wenn i is Spital mues?" |
| `asr` | 15 % | Speech-recognition output: lowercase, no punctuation, filler words, misheard terms ("franchiese", "selbst behalt", "zusatz versicherig", "telemet"), numbers as words |
| `indirect` | 15 % | Describes a situation instead of naming the topic ("My daughter broke her tooth at football, who pays?" in German), may include irrelevant detail, may be two sentences |
| `fr` | 15 % | French, as asked by a Romand customer (the knowledge is German; the question is French anyway) |

Vary length: some 5-word questions, some rambling 40-word ones.

## Output format

One JSON object per line (JSONL), UTF-8, no trailing commas:

```json
{"id": "P1-001", "q": "Muss ich die zehn Prozent auf die ganze Rechnung zahlen?", "style": "plain",
 "topic": "selbstbehalt", "sources": ["pages/de/privatkunden/.../kostenbeteiligung.md"],
 "evidence": ["exact contiguous passage from the source that contains the answer"],
 "answer": "Nein, der Selbstbehalt von 10 % fällt erst auf die Kosten über der Franchise an."}
```

- `evidence`: 1 to 3 quotes, each **copied verbatim** from the source file (you may drop Markdown
  markup such as `**`, `#` and link URLs; keep the link text). At least 6 words each, ideally one
  or two full sentences that a reader would need to answer. The checker matches them exactly after
  normalising whitespace, quotes and case, so do not fix typos or shorten in the middle.
- `answer`: the correct short answer in German, 1 to 2 sentences, from the evidence only.
- `topic`: a short lowercase tag of your choice (e.g. `franchise`, `zahnversicherung`, `mycss`).

Unanswerable rows (only if your assignment asks for them):

```json
{"id": "U-001", "q": "...", "style": "dialect", "answerable": false, "why": "personal premium; not on the website"}
```

Before you call an unanswerable question unanswerable, grep `knowledge/css-website/pages` and
`pdfs` for its key words to make sure the answer really is not there.

## Done means

`python3 experiments/rag-bench/validate_testset.py <your file>` prints `0 with problems`, and the
file has the number of rows and style mix you were asked for.
