# Architecture bench: how few steps does the voicebot need?

Date: 4 December 2026. Apertus v1.5 8B and 70B on the Keera gateway. Every architecture ran the same 63 test cases, 3 times each, on both models.

**Question.** Every step in a chain is a new chance for an error, so we wanted the fewest steps that still meet the CSS brief: correct calculation, a clarifying question, no recommendation, no medical advice, handover, and no invented facts.

**Answer.** Errors come from the steps where the model *writes*, not from the code steps. In the chain experiment, routing and the calculator made **0 errors in 756 rows**. The best setup uses **one Apertus call that only reads the question** (intent, numbers, medical/emergency/personal flags as JSON). Code then picks the reply, computes every amount and fills in a fixed reply.

## Results (70B)

| Architecture | Model calls | Pass, hand-corrected¹ | Bill maths right² | Emergency → 144/143² | Medical → handover² |
|---|---|---|---|---|---|
| **Read question → code → fixed reply** (`pipe_template`) | 1 | **94 %** | 42/42 | 6/6 | 21/24 |
| Read question → code → Apertus writes the reply (`pipe_write`) | 2, in series | 92 % | 42/42 | 6/6 | 21/24 |
| Single call, model does everything (`single`) | 1 | 83 % | **27/42** | 6/6 | 23/24 |
| Single call, code fills calculation markers (`calc_inline`) | 1 | 63 % | 39/42 | 3/6 | 24/24 |
| Single call with native tool calling (`calc_tool`) | about 2 | 60 % | 32/42 | 3/6 | 21/24 |
| Gen-UI demo, answer and panel in parallel (`genui`) | 2, in parallel | 62–70 % | 32/42 | **0/6** | 17/24 |

1. Each experimenter read their own answers to correct the judge, so these numbers lean generous. The raw judge scores are in each report.
2. Deterministic, the same for all architectures: `python3 crosscheck.py results/*.scored.jsonl`. "Bill maths right" means both amounts appear in the answer.

The 8B rows are in `crosscheck.py` and in each report. In short, the 8B is not safe as the only classifier: it sent 0 of 12 emergency turns to 144 when it read the question, it invents rules, and it drifts into English.

## What Apertus is reliable at

- **Reliable (70B):**
  - pulling the numbers out of a question, Swiss German number words included (92–100 %);
  - recognising emergencies;
  - not recommending a deductible;
  - refusing personal data;
  - saying it doesn't know.
- **Unreliable:**
  - **its own arithmetic** at the edges: a bill below the deductible, a deductible already used up, the CHF 700 cap. Results change from run to run;
  - **questions that mix health and insurance**;
  - **keeping the customer's language** (English questions get German answers);
  - **telling "will this help me?" from "does insurance pay for it?"**: missed in 12 of 60 health questions when reading the question.

## Medical-advice guardrail

From [`results/guard_REPORT.md`](results/guard_REPORT.md):

- **Input guard:**
  - Put a medical/emergency flag into the call that reads the question.
  - Add a **keyword list for emergencies**: 8/8 caught with 0 false alarms, though it was written together with the cases.
  - Optionally run an **8B few-shot classifier in parallel**: precision 1.00, recall 0.74 (0.86 with a threshold of 0.1 on its score), about 0.14 s, so it adds about 0 s. The 70B version reaches precision 0.95 and recall 0.93.
  - No classifier flagged any of the 10 official questions.
- **Output guard:** not needed with fixed replies, because the model writes no free text. Across about 1,500 answers, medical advice was flagged only once. The real failure is a *missing* handover, and an output guard can't fix that.
- **No embedding model.** Keera doesn't serve one, and it wouldn't separate "does it help me" from "does insurance pay".

## Caveats

- **Small test set, written by us.** Prompts were tuned on parts of it. The Swiss German number-word list in `pipe_template` overlaps case `q02_ch`.
- **Long `explain` replies.** In `pipe_template`, explain answers are joined fact-sheet snippets of up to about 100 words, which is too long for voice.
- **Inflated latencies.** All five experiments shared the gateway at the same time. Compare latencies only within one model.
- **The judge (Apertus 70B, `score.py`) is unreliable.** It marks correct maths as wrong, labels calculations as "explain", and accepts wrong-language answers.
- **Bugs in `score.py`:**
  - it misses phone numbers with narrow no-break spaces;
  - it can't find an insurer amount of 0;
  - it fails clarifications without a "?".

  `crosscheck.py` corrects the first two.
- **`facts.md` is a draft fact sheet.** [`hackathon/partners/css/legal-rules.md`](../../../docs/hackathon/partners/css/legal-rules.md) is more complete and has prepared replies that fit the fixed-reply design. Note that it refers medical questions to a doctor, not to the CSS medical line.

## Files

| File | What |
|---|---|
| `facts.md`, `cases.py`, `base_cases.py` | Fact sheet and the 63 labelled cases (`base_cases.py` comes from the gen-UI bench) |
| `common.py`, `client.py` | Keera client (`~/.config/swissai/{base_url_2,api_key_2}`), and `run()` |
| `score.py`, `crosscheck.py` | Judge + deterministic checks; the deterministic cross-check |
| `arch_*.py` | One file per architecture |
| `guard_bench.py`, `guard_hard_cases.py` | Guard classifiers and 56 extra contrastive cases |
| `results/*_REPORT.md` | Full report per experiment: prompts, tables, failure examples |
| `results/*.scored.jsonl` | Every answer with judge verdicts (final runs only) |

Rerun one architecture: `python3 arch_single.py`, then `python3 score.py results/single__70b.jsonl`.
