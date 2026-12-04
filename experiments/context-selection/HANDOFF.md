# Handoff: choosing the knowledge for each question (context selection)

Written 4 Dec 2026, evening, for whoever continues this work. Branch `user-customization` of the
team repo, folder `experiments/context-selection/`. Results and tables: `README.md` in the same folder.

## What this is

A module that takes one spoken customer question and returns the small packet of CSS knowledge the
answering model should get. It exists because Apertus cannot be given everything at once.

```
spoken question
  -> Apertus 8B rewrites it into Standard German              about 0.2 s, one call
  -> letter-group search over question + rewrite              code, 0.03 s
  -> Apertus 8B picks from the best 12, or says "none"        about 0.2 s, two calls side by side
  -> packet: three entries with their sources (about 300 words)
```

Whole selection: median 0.5 s, 95th percentile about 0.9 s. Only Apertus over the gateway and plain
code; no embedding model, nothing closed at runtime.

## State

- **Works:** `pipeline.py` (`Knowledge`, `select`, `answer`), tested with the real Apertus on 122
  questions and the ten official test questions.
- **How good:** the three entries handed over hold the answer for 65 to 74 % of test questions
  (plain 74 %, dialect 73 %, speech-recognition mistakes 57 %, indirect 50 %); the answer is among
  the 12 shortlisted entries for 78 to 85 %. Half of the test questions are deliberately hard.
- **Official questions:** right entries for questions 1 to 6 and 9. Questions 7, 8 and 10 need
  routing before the selection (see "Not done").
- **Not wired into a backend yet.** Nothing in `demo-one` or `css-stack` calls it.

## Run it

```
cd experiments/context-selection
python -m venv .venv && .venv/Scripts/pip install numpy
# env file with LLM_BASE_URL and LLM_API_KEY (the same one demo-one uses)
PYTHONUTF8=1 .venv/Scripts/python pipeline.py --kb <css-website-knowledge> --env <env file> "Was isch dr Unterschied zwüsche Franchise und Selbschtbhalt?"
PYTHONUTF8=1 .venv/Scripts/python pipeline.py --kb <css-website-knowledge> --env <env file> --official
PYTHONUTF8=1 .venv/Scripts/python -u run_cards_eval.py --kb <css-website-knowledge> --env <env file> --pages scope --section-words 90
```

`<css-website-knowledge>` must be the folder **with** `pages/`. The copy in the repo
(`knowledge/css-website`) has the digests only and gives clearly worse results (answer in the first
three entries for 43 % instead of about 70 %). The handoff zip contains a working copy.

## Use it from the backend

```python
import pipeline
kn = pipeline.Knowledge("path/to/css-website-knowledge")   # once at start, about 3 s
llm = pipeline.gateway("path/to/.env")
sel = pipeline.select(kn, llm, question)
if sel["nothing_fits"]:
    ...                    # hand over or ask back; do not answer from the packet
else:
    sel["packet"]          # German text block for the answering model's prompt
    sel["sources"]         # labels and css.ch addresses to cite
    sel["rewrite"]         # the question in Standard German
```

It is Python with numpy only, so it belongs in the Python ML service (CSS stack rule: everything
that runs a model lives there; the Java backend calls it).

## Not done, in the order I would do it

1. **Route before selecting.** Recommendation ("welche Franchise empfehlen Sie"), personal lookup
   ("können Sie nachschauen"), emergency -> prepared reply. Calculation -> calculator in code plus
   the cost-sharing entries. Vague cost question -> ask back. `demo-one/backend` has this routing;
   the selection belongs behind it, for the "explain" turns. Without it, official question 7 gets
   an answer that leans towards a recommendation.
2. **Wire `select()` into the answer step** of the backend the team ships, and replace its fixed
   list of passages with the packet.
3. **Use the customer's profile.** Planned, not built: the profile stays in code, fills the
   calculator, picks the right variant of a figure (Selbstbehalt cap CHF 700, Multimed 400, child
   350) and moves entries about the customer's own model up. It must not remove entries. Cards
   already carry `mentions` (models, age groups, products) for this. Test with scripted cases
   (same question, three profiles).
4. **Check the answers, not only the packet.** So far only "does the packet hold the answer" is
   measured. Seen on the official questions: the 70B invents years, assumes a franchise of CHF 300,
   and repeats everything in the packet. The number check in `pipeline.answer` covers CHF and %,
   not dates.
5. **Improve the pick.** It is now the weakest step (answer in the shortlist for about 80 %, in the
   first three for about 70 %). Ideas not tried: show Apertus the best-matching sentence of each
   entry instead of its first words; hand over five short entries instead of three.
6. **Speech recognition:** pass the insurance terms as hints to the speech-to-text step.

## Tried and dropped (measured, see README)

Walking the website's folder tree, an embedding model, the 70B as picker, word search fused with
letter groups, pulling up the pages a digest entry cites, customer questions written by the 8B for
every section. None of them improved the first three entries.

## Open decisions for ktr0a

- **May the crawled CSS pages go into the public repo?** The selection needs them. They are CSS's
  own texts, so only the digests are committed so far.
- Whether the assistant may use account data at all (official question 10 forbids personal lookups).

## Where things are

| Path | What |
|---|---|
| `experiments/context-selection/pipeline.py` | the module to plug in |
| `experiments/context-selection/cards.py`, `check_knowledge.py` | digests -> cards; quality check against the crawl |
| `experiments/context-selection/run_cards_eval.py`, `run_eval.py` | the tests (round 2 and round 1) |
| `experiments/context-selection/testset/` | 152 questions with the answering sentence, 12 off-topic questions |
| `experiments/context-selection/results/` | per-question results, `official_answers.md`, `knowledge_check.json` |
| `knowledge/css-website/` | digests, reference lists, manifests, crawl scripts |
| `mockups/account-history/`, `mockups/context-pipeline/` | screens for login, profile and history; the first pipeline diagram (now outdated in parts) |

## Models

Runtime: Apertus v1.5 8B (rewrite, pick) and 70B (answer), over the Keera gateway. Development
only: Claude Fable 5.2 and Claude Opus 5.5 (code, design reviews); the test questions and digests were
written by DeepSeek.
