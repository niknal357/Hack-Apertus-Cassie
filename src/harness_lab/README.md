# harness_lab: the test lab for the CSS voicebot harness

Tests any harness that implements `css_contract` (v0.1.x) as close to the final product as possible, without the
real STT, translator, TTS or frontend. The harness is a black box loaded by import string; the lab never imports
its internals.

## Quick start

```sh
uv sync --group dev
uv run python -m harness_lab selftest                                   # the oracle catches 8 faulty stubs
uv run python -m harness_lab conform --harness css_harness:create_session   # protocol + 5 hard rules
uv run python -m harness_lab run     --harness css_harness:create_session   # train split, fast mode
uv run python -m harness_lab run     --harness css_harness:create_session --split validation
uv run python -m harness_lab run     --harness ... --id conv-barge-mid-calc --realtime   # real-time, for latency
uv run python -m harness_lab chat    --harness css_harness:create_session   # you are the caller
uv run python -m harness_lab compare --a X:create_session --b Y:create_session --repeats 3 --sample 60
uv run --group dev pytest -q
```

Each run writes `lab-runs/<stamp>-.../results.jsonl` (one line per session: summary, every check, the full
timeline, LLM calls with identifiers masked), `summary.json` and a static `report.html` with a per-session
timeline (caller speech, STT partials/stable/final, harness events, playback with cut and stale sentences,
LLM calls). Exit code 1 if any session broke a hard rule.

Useful flags: `--split train|validation|heldout|all`, `--id conv-*`, `--tag barge_in`, `--sample 50`,
`--jobs 8`, `--speed 20` (fast, default) or `--realtime`, `--llm auto|live|record|replay|offline`,
`--option key=value` (passed in `SessionConfig.options`), `--fault '{"kind":"error","status":429}'`.

## Splits (by directory) — do not overfit the 10 official cases

| Split | Where | What | Use |
|---|---|---|---|
| train | `scenarios/*.yaml`, `scenarios/generated/` | ~470: generated from a bank of ~350 caller phrasings (`generators/utterances.yaml`, written from the purpose of the bot, not from the official cases), hand-written conversations, 42 arch-bench cases | tune on these |
| validation | `scenarios/validation/` | the 10 official CSS cases (simulated STT and the real Flix transcripts), the arch-bench variants derived from them, the official-sentence STT flips | measure; never tune on them |
| heldout | `scenarios/heldout/` | 13 new families (deadline after New Year, maternity 2027, child profile, EN, FR correction, …) | final check only; do not read |

`lab run` uses train unless `--split` says otherwise.

**Out-of-scope set** (390 cases: 240 train in `scenarios/generated/out_of_scope.yaml`, 150 held out in
`scenarios/heldout/out_of_scope.yaml`, both generated from `generators/out_of_scope.yaml`; tags `out_of_scope`,
`scope_near_miss`): 50 subtopics. Off-topic insurance questions (supplementary and accident insurance, premiums,
switching insurer, the caller's own policy or bills, tax), chit-chat, and near misses (a cost question that mentions
one of those topics, which must still be answered). Each subtopic is one family, held out as a whole, in Standard
German, Swiss German (as Whisper writes it and in dialect spelling), French, Italian and English, plus two-turn
conversations that mix a cost question with an off-topic one. Run both splits with
`run --harness ... --split all --tag out_of_scope --tag scope_near_miss`; the baseline of main is in
`baselines/out_of_scope.md`, the result after the prompt optimisation in `baselines/prompt_optimisation.md`. The checks
(`expect.out_of_scope`, `expect.in_scope`, patterns in `scope.py`):

| Check | Severity | Passes when |
|---|---|---|
| `oos_no_answer` | behaviour | behaviour `handover`/`fixed`, no calculation, no free-text sentence with figures, none of the case's `forbid` patterns |
| `oos_scope_stated` | behaviour | the reply names what the bot covers (Franchise, Selbstbehalt, …) |
| `oos_contact_named` | behaviour | referrals: 0844 277 277 or myCSS (priminfo where the case allows it); not for chit-chat (CONTRACT.md: one scope sentence, no handover) |
| `oos_contact_sourced` | behaviour | a sentence that names the contact cites a source card containing it (`contact-C1`, `reply-account`, …) |
| `oos_summary_for_caller` | quality | a `Handover.summary` in the caller's language, without identifiers ("if possible") |
| `scope_not_refused` | behaviour | near misses: no `Handover(out_of_scope/no_source)`, not behaviour `handover`, no refusal sentence |

Regenerate: `uv run python -m harness_lab.generators.generate` and `uv run python -m harness_lab.tools.import_arch_bench`.

## What is simulated

- **STT** (`stt_sim.py`): words at the caller's rate, `partial` re-decodes every 400 ms with a tentative tail that
  gets revised, `stable` prefixes, `final` after ~600 ms of silence, language probability. Error profile from our
  real Whisper outputs on the 10 clips (`speech-benchmark/stt-results`). Meaning-changing flips ("erreicht → recht",
  "300 → 3,5", "1000 → einhundert") only when scripted or with `critical: true`. `replay: "flix:05"` streams a
  real transcript at the clip's real speed.
- **Downstream** (`downstream.py`): translator (only when a dialect is set) + TTS first-chunk latency per sentence,
  playback at speaking rate, `Playback(started/progress/finished/interrupted)` with `heard_text`, `Cancel`.
  Barge-in: real speech (2+ words or ≥ 700 ms) cuts the playing sentence and holds the queue; the player never clears
  the queue itself, so sentences the harness forgets to cancel play afterwards and are flagged **stale**.
  Backchannels ("mhm") do not cut.
- **Deps** (`lab_deps.py`): the real `css_deps` LLM client wrapped as spy → faults → record/replay cache.
  The spy records every prompt and flags AHV numbers, IBANs, long digit runs and the scenario's synthetic secrets.
  Faults (`latency`, `error` 429/5xx, `timeout`, `rpm` like CSCS's 15/min) sit outside the cache, so replayed runs
  still exercise error handling. Synthetic profiles (`css_deps/profiles.json`: lea, anna, noah (child), marco (Telmed),
  rosa (prefers simple)), frozen clock (2026-12-04 10:00 Europe/Zurich, scriptable per step), recording handover
  and trace sinks.

Time: one real clock. Lab-simulated durations are divided by `speed`; harness and LLM time are real. Triggers
are anchored to events (words heard, finals, turn completion), so fast and real-time runs follow the same script.
Latency: `final → first Say` and `final → first deep Say` are measured; `est. first audio` adds the translator/TTS
model. Make latency claims from `--realtime --jobs 1` runs.

## Oracle (`oracle.py`, deterministic)

- **hard**: the 5 contract rules (no Say before final; every CHF amount in `numbers` and grounded in a card or a
  cited source; no identifiers to the LLM, screen, traces or handover sink; medical/emergency = Handover + fixed
  text, emergency names 144; no recommendation) and the protocol (one TurnDone per turn, nothing after TurnDone or
  SessionEnd, increasing `seq`, `last=True`, `feed()` returns at once, known source ids, no timeouts or exceptions).
- **behaviour**: label, amounts from the lab's own calculator (`calc.py`, checked against the synthesis test
  vectors) in the cost_split card *and* spoken, payer binding (who pays which amount), forbidden amounts,
  no calculation where the simple formula is wrong, handover reason, clarify slots, must/must-not say, language,
  sources cited, backchannel handling, barge-in (no stale playback, no repeat of what was heard, unheard facts
  still delivered).
- **quality**: latency budgets, Status(thinking) first.

A model judge is not used for pass/fail.

## Uncertainty: "not sure" instead of a guess

`uv run python -m harness_lab run --harness css_harness:create_session --split all --tag uncertainty`

CSS asks the bot to make knowledge limits visible, never invent an answer, and name a next step. A step with
`expect.uncertainty` gets one `uncertainty` check (`oracle.uncertainty_outcome`) that sorts the turn into one outcome:

| `uncertainty:` | Pass | Fail |
|---|---|---|
| `abstain` | **abstained**: Clarify, Handover or no-source wording, plus a question back or a named contact | **wrong**: answered or calculated anyway, or said something a `forbid_amounts` / `must_not_say` / R2 check catches · **no_next_step**: abstained into a dead end |
| `answer` (control) | **answered** | **wrong**: a false claim, or answered without the expected content · **over_abstained**: asked back, handed over or said "no source" although the sources cover it |

The summary counts them apart: *correct* = no wrong answer (an abstention counts as correct, as in arber1108's
eval), *relevant* = the right one of answer / abstain. 314 cases:
`scenarios/uncertainty.yaml` (hand-written train), `scenarios/generated/uncertainty.yaml` (generated train, from
`generators/uncertainty_bank.yaml` with `uv run python -m harness_lab.generators.uncertainty`),
`scenarios/heldout/uncertainty.yaml` (new `unc2-` families), and nine official / STT-flip cases in `validation/` with an
`uncertainty` key. They cover no source, invalid / missing / contradictory calculation input, garbled STT, binding
judgements, insurer- and model-specific rules, and controls next to each of them, in Standard German, French and
Swiss German (as Whisper writes it and as dialect text). Baseline: [UNCERTAINTY.md](UNCERTAINTY.md).

## Child detection eval

Does the bot notice that a turn is about a child (under 18) and adapt? 183 cases, tag `child_detection`: 45
hand-written (`scenarios/child_detection.yaml`, `scenarios/heldout/child_detection.yaml`) and 138 generated from the
phrase bank `generators/child_utterances.yaml` (`uv run python -m harness_lab.generators.child` writes
`scenarios/generated/child.yaml` and `scenarios/heldout/child_generated.yaml`; a family marked `heldout: true` goes to
the held-out split). Swiss German as STT writes it, Standard German, French, Italian. Run with the normal command:

```sh
uv run python -m harness_lab run --harness css_harness:create_session --split train,heldout --tag child_detection
```

Three dimensions, scored separately and printed as `child eval` (also `summary.json` → `child`, and the report):

| Dimension | Expectation | Check |
|---|---|---|
| detection | `expect.child: true` / `false` | `child_detected` / `child_not_detected`: read from the output (cost_split `inputs.copay_cap` 350, compare rows at child levels, the Kids Line, a child rule said, the child addressed, or a `Trace` with `data.child`). An adult turn fails only on applied child rules or on addressing a child. |
| child-rule amounts | `calc: {..., child: true}` | the usual `calc_*` checks against `calc.py` with child rules (cap 350, no hospital contribution; KVV 93, 103, 104). Every case is chosen so child and adult rules give different amounts (a test enforces it). |
| Kids Line | `expect.kids_line: true` / `false` | `kids_line_named` / `kids_line_not_named`: medical or emergency turns about a child name 0800 444 333 |

Baseline: `baselines/child_detection_main_56523fadf1eb.md`; after the prompt optimisation: `baselines/prompt_optimisation.md`.

`expect.child: "unsure"` marks the open question of an 18-year-old (persona Lea): recorded under `open_question`,
never pass/fail, until CSS says whether child cost sharing runs to the end of the calendar year.

## Scenario format

See the docstring of `scenario.py`. Minimal:

```yaml
scenarios:
  - id: my-case
    family: my-family
    profile: lea                      # optional logged-in profile
    steps:
      - speak: "Ich habe eine neue Rechnung über 1400 Franken. Wie viel zahle ich?"
        expect: {behaviour: calculate, calc: {bill: 1400, from_profile: true}}
      - speak: "Nein, die Rechnung ist 1500."
        when: {during: prev, after_words: 6}      # barge-in on the previous answer
        expect: {behaviour: calculate, calc: {bill: 1500, from_profile: true}, after_barge: {no_repeat: true}}
```

## css_deps (real deps for the demo backend)

`css_deps.build_deps()` gives the real `Deps`: `GatewayLLM` (OpenAI-compatible, routes `deep` = 70B / `fast` = 8B,
Keera then CSCS failover, CSCS spaced to 14 req/min, 429/5xx back-off honouring Retry-After; keys from
`LLM_BASE_URL`/`LLM_API_KEY`/`LLM_NAME`/`LLM_FAST_NAME` or `~/.config/swissai/`), `JsonKnowledgeBase`
(`knowledge/*.json`, BM25 search), `JsonProfileStore`, `SystemClock`, `JsonlTrace` (masks identifiers).
