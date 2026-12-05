# Rule cards for Cassie

`cards.json` holds 53 German cards. Each card is the single owner of a set of facts: the amounts, dates and conditions of
Swiss basic health insurance that Cassie may say, and the fixed texts from CSS's legal rules. Every card quotes its source
word for word. `validate.py` checks the set and must pass. The old 99 cards in `knowledge/*.json` stay where they are
(other code loads them). `eval/` measures old against new; see `eval/results/results.md`.

| Kind | Count | What it is |
|---|---|---|
| rule | 32 | One topic, its amounts and conditions. 5 of them are pinned (Franchise, Selbstbehalt, order, calendar year, hospital contribution). 17 more come from the law, BAG and ch.ch (`rule-*`), 10 from the CSS website (`css-*`: models, glasses, bills, accident cover) |
| reply | 5 | Fixed wording from `legal-rules.md` that Cassie says verbatim (deadline for changing the Franchise, insuring the Franchise is forbidden, objection, estimate notice, consent notice). The last two are screen texts that are not searched |
| boundary | 11 | What Cassie does not answer, and where to go instead: 8 fixed replies from `legal-rules.md`, plus premiums and insurer comparison, special cases, and supplementary insurance |
| scope | 1 | Pinned list of everything outside Cassie's scope, with the handover for each |
| contact | 2 | CSS contact details; emergency centre abroad |
| example | 2 | The two synthetic sample bills (Anna, Lea), recomputed |

**Pinned** (always in the prompt, about 700 Apertus tokens, an identical prefix every turn so the gateway can cache it):
`core-franchise`, `core-selbstbehalt`, `core-reihenfolge`, `core-kalenderjahr`, `core-spitalbeitrag`,
`reply-change-deadline` (valid 4–31 Dec 2026 only) and `scope-grenzen`. Everything else is searched: the 3 best search hits
are added each turn.

## Frozen snapshot

Results count only for this snapshot. Hashes are sha256 with line endings normalised to LF, first 16 hex digits; `eval/run_eval.py` prints the same hashes and writes them to `snapshot.json` next to its results.

| File | Hash |
|---|---|
| `cards.json` | `15723ff72232cbd0` |
| `build/asks.json` | `0225d24717f2fe11` |
| `eval/questions.jsonl` | `ff313455360e1b75` |
| `eval/blind/questions_blind.jsonl` | `865b18e97b781e0c` (blind held-out set, committed before its only run) |

Any later change to a card, an ask or a question means a new snapshot (new hashes here) and a rerun. Never edit silently.

The repository migration changed only repository source URLs in `cards.json`; its current SHA-256 prefix is `1481ea01a499ef83`. The table above records the evaluated snapshot, not a new run. All other card fields are unchanged; no evaluation was rerun for this metadata update.

## Why 53 cards and not 99

The aim was not a lower number. It was one owner per fact, no contradictions, and better answers. Of the 99 old cards:
- 38 were English/German pairs of the same 19 facts;
- 5 were French copies;
- several stated one fact twice with different status: the 400-franc minimum Franchise had two stages, and maternity had an undated 13-week rule next to the 2027 rule.

Merging those gives about 40 topics. Added topics bring the total to 53:
- models;
- transport;
- glasses;
- emergencies abroad;
- premium reduction;
- accident cover;
- bills and statements;
- physiotherapy and lab;
- screening;
- boundary cards.

`replaces` on each card lists the old ids it takes over; all 99 are covered. Answers in fr, it and en come from the German
cards: the model answers in the caller's language. Questions in those languages find the cards through `asks` and `aliases`.

## Schema

| Field | Seen by | Meaning |
|---|---|---|
| `id` | code | stable id; prefix shows origin (`core-`, `rule-`, `css-`, `reply-`, `boundary-`, `beispiel-`) |
| `kind` | code | rule, reply, boundary, scope, contact, example |
| `pinned` | code | always in the prompt |
| `title` | **model** | shown as `[n] title (source; validity)` |
| `text` | **model** | at most 75 words (95 for replies and scope), spoken German, Sie-form |
| `limits` | **model** | at most 30 words: what the card does not cover, who decides |
| `owns` | code | fact keys this card is the only owner of (checked unique across the set) |
| `amounts` | code | every CHF amount in the visible text, with a key (`what`); `derived` gives the arithmetic for computed amounts (e.g. `"1000-370"`) |
| `other_numbers` | code | numbers in the text that are not CHF amounts (ages, days, weeks) |
| `valid` | code | `from`, `to`, `basis`: `treatment_date` (the text names the dates; card always searchable) or `today` (card only exists in that window) |
| `sources` | code + screen | `file` (saved text, relative to this folder; `file#card.field` reads a JSON field), `url`, `label` (publisher and version or retrieval date), `quote` (verbatim), `cites` (article) |
| `fixed` | code | text is verbatim from `legal-rules.md`; must not be paraphrased |
| `when` | code | for fixed replies: the situation that triggers it |
| `handover` | code + screen | where the caller goes next |
| `only_if` | code | search may return the card only when the question contains one of these words (used for the Multimed cap, so 400 never reaches a general question) |
| `search` | code | `false` for screen-only texts |
| `visual` | code | the explanatory graphic the screen shows when the card is cited |
| `asks`, `aliases` | search | real questions and terms in de, Swiss German, fr, it, en and speech-recognition error forms; indexed, never shown to the model |
| `checked`, `replaces` | people | date verified; old ids merged into this card |

`view.py` renders the model view (`model_view`), the search document (`search_doc`), the cards valid on a date (`load`)
and the `only_if` gate (`eligible`). Standard library only.

Changes from the schema proposed in the design round, and why:
- `other_numbers` was added so the "every number is explained" check has no false alarms.
- `derived` was added because computed amounts have no quote of their own.
- `file#card.field` was added because the sample bills live inside JSON.
- `search: false` was added for screen texts.
- `only_if` was added after the eval showed the Multimed card in 16 prompts for general cap questions.
- Fixed replies that hand over are `boundary` cards, so the "must name a next step" check applies to them.
- `reply-change-deadline` doubles as the pinned deadline card, because its fixed wording already holds the dates.

## How to add or change a card

1. Save the source as text: add it to `sources/fetch_sources.py` (Fedlex article list or web page) and run
   `python knowledge/cards/sources/fetch_sources.py --only <key>`. CSS pages come from the local css.ch crawl, which is not in the repository: build it first
   (`knowledge/css-website/README.md`); without it `validate.py` checks every quote except those from css.ch.
2. Write the card in `build/build_cards.py`, following the existing cards:
   - copy the quote from the saved text;
   - list every CHF amount in `amounts`;
   - give the card `owns` keys no other card has.

   Search phrases go in `build/asks.json`: at least 5 asks and 3 aliases.
3. `python knowledge/cards/build/build_cards.py && python knowledge/cards/validate.py` (add `--online` to check links).
   Fix everything it reports; it exits non-zero on any problem.
4. Rerun `eval/run_eval.py` if the change touches retrieval.

## Sources (all public)

| Source | Version |
|---|---|
| KVG SR 832.10 (Art. 1a, 7, 25, 29, 31, 34, 41, 62, 64, 65) | Fedlex, Fassung 1.7.2026 |
| KVV SR 832.102 (Art. 36, 93–95, 99–105) | Fedlex, Fassung 22.10.2026 |
| KLV SR 832.112.31 (Art. 5, 12a, 12e, 13–20a, 26, 27, 38a) | Fedlex, Fassung 1.8.2026 |
| UVV SR 832.202 (Art. 13) | Fedlex, Fassung 1.1.2026 |
| ATSG SR 830.1 (Art. 49, 51, 52) | Fedlex, Fassung 1.1.2024 |
| AS 2026 294 (maternity cost sharing) | Fedlex |
| BAG: Kostenbeteiligung, Wahlfranchisen, Anpassung der Franchise, Impfungen; press release 25.11.2026 | retrieved 4.12.2026 |
| ch.ch Prämien Krankenkasse; priminfo.admin.ch | retrieved 4.12.2026 |
| css.ch pages (local crawl of 4.12.2026, see `knowledge/css-website/`) | each page's `lastmod`, 2025-05-06 to 2026-11-30; one PDF (Multimed, valid from 2023) |
| `hackathon/partners/css/legal-rules.md`, `data_description.md`; `knowledge/sample_bills.json` | challenge material, 4.12.2026 |

Each file under `sources/` begins with its URL, version and retrieval date.

## How every card was verified

- **Quote check (code)**: `validate.py` finds each of the 150 quotes word for word in its saved source. It also checks that every amount in the text is backed by a quote or recomputed from `derived`.
- **Blind re-derivation (separate pass)**: DeepSeek saw the topics and source files but not the cards. It re-derived every amount, date and condition from the source text alone. The comparison found no amount mismatch. It found three real errors, all fixed: the accident-insurance threshold, the family cap for several children, and a vague medicine threshold. Two open points were left as handovers. Details: `verify/README.md`.
- **What was cut for lack of a public source**:
  - the crisis and poison numbers 143 and 145, whose only source was a team note;
  - CSS's own Franchise levels for children, which appear only as PDF table cells;
  - the CHF 450 / 315 example from the CSS PDF, for the same reason.

  Also cut: the old "which Franchise suits you" factor list (`kb-wahl-01`), which leaned towards advice. The fixed reply `reply-which-deductible` replaces it.

## AI drafting (build time only; nothing here calls a closed model at runtime)

- Claude Opus 5.5 designed the schema and wrote the validator.
- DeepSeek wrote the card texts and settled conflicting statements against the sources.
- DeepSeek:
  - extracted the CSS website quotes (`build/css_quotes.json`);
  - drafted `build/asks.json` and the eval questions.

  Every quote it supplied is machine-checked.
- DeepSeek: the blind re-derivation (`verify/derived_deepseek.json`).
- GPT-6.2 Astra, Gemini 4 Neon and Claude Fable 5.2: challenged the design beforehand.
- Apertus v1.5 70B: answers and judges in the eval. Runtime retrieval uses the open-weights bge-m3 and bge-reranker-v2-m3.
