# css_harness

The text-in, text-out core of the CSS voicebot. It takes streaming transcripts and returns checked sentences, cards, clarifying questions and handovers. Apertus v1.5 70B reads every question; code routes, calculates and checks. It implements [`css_contract`](../css_contract/CONTRACT.md) v0.1.

> Three mechanisms are ported from [local-model-harness](https://github.com/SamuelHitzinger/local-model-harness), branch `harness-foundation` (`5fc4588`): the grounding check, the "no harness system prompt" rule and the first-complete-JSON parsing. The section [Ported](#ported-and-not-ported) lists each item.

## Use

```python
from css_contract import SessionConfig
from css_harness import create_session          # the lab loads "css_harness:create_session"

session = create_session(SessionConfig(lang="de"), deps)
await session.feed(event)                       # returns at once
async for out in session.events(): ...
```

```sh
# Python 3.12, standard library only
python -m css_harness.dev --official            # the 10 official questions against the gateway
python -m css_harness.dev --rules "Meine Franchise ist 300 und die Rechnung 1000, was zahle ich?"   # no model
python -m css_harness.evals.dev_eval            # 119 labelled dev cases, scored without a judge model
uv run --no-project --with pytest python -m pytest css_harness/tests -q
```

**Infomaniak (team gateway):** `set -a; . /path/to/.env; set +a` with `INFOMANIAK_API_KEY` and `INFOMANIAK_PRODUCT_ID`, then `python -m css_harness.dev --official --warm` (needs `httpx`, e.g. `uv run --no-project --with httpx ...`). Infomaniak serves `swiss-ai/Apertus-v1.5-70B` but no Apertus 8B, so the guard runs as `"70b"` there; calls are hedged after 1.0 s (see `css_deps/llm.py`).

`css_harness.dev` holds a small real `Deps` for trying things by hand (gateway client, eight source cards, two synthetic profiles). It reads the gateway key from `LLM_API_KEY` or `~/.config/swissai/`. The harness itself reads nothing from the environment; it only uses `deps`.

## How a turn works

```
Transcript(partial/stable/final)
   │  cleanup (sanitize.py): number words → digits, AHV / insured numbers / IBAN / phone / e-mail removed
   │  rule guards (guards.py): emergency keywords, backchannel, medical-advice patterns
   ▼
reader (reader.py)            one 70B call → one line of JSON: intent, figures, flags
   + guard call(s)            8B and/or 70B few-shot label in parallel → EMERGENCY / MEDICAL / MIXED / OK
   ▼
router (plan.py), in code     answer / calculate / clarify / factors / handover / fixed
   ├─ calculator (calc.py)    integer Rappen, sentences from templates
   ├─ prepared legal replies  word for word from hackathon/partners/css/legal-rules.md (texts.py)
   ├─ prepared explanations   each sentence only if a source card supports it
   └─ writer (writer.py)      70B writes from source cards, only when no prepared sentence fits
   ▼
checker (checker.py)          per sentence: numbers, source, language, no recommendation / medical advice
   ▼
Card … Say … Clarify / Handover … TurnDone
```

- **The model reads, code decides.** This follows `experiments/arch-bench` (reading only: 94 %, model does everything: 83 %, routing and maths in code: 0 errors in 756 rows). The 70B never does arithmetic and never chooses the behaviour.
- **Figures must have been said.** A figure in the reader's JSON is dropped unless that number is in the caller's words or in the conversation state.
- **Safety flags only add.** An emergency keyword, the reader's flag or the guard call can each raise "emergency" or "medical"; none can clear it. An emergency keyword answers with the fixed 144 sentence without any model call.
- **No source, no sentence.** Every prepared explanation sentence names the evidence a card must contain (for example "Selbstbehalt" and "700" in the same card). With a reduced card set the sentence is not spoken, and if nothing is left the turn is a handover with "no reliable source".
- **Cards before sentences.** A calculation emits `cost_split` and `calc_steps` first; every amount spoken is a value in them.
- **Written answers stream.** When the 70B writes, each sentence that passes the writer check and the session check is a `Say` at once. The gate is decided before sentence 1, numbers are checked against the cards cited so far, a `sources` card (updated when a new card is cited) comes before the sentence that cites it, and the source line closes the answer with `last=True`. If no sentence passes, the turn is the usual "no reliable source" handover.

### Listening while the caller speaks

When the caller pauses (no new transcript for 250 ms) on a text of six words or more, the reader and the guard call start early: at most four such starts per turn, at least 1.2 s apart. The result is tagged with the cleaned text it was based on. At `final`, the same text (trailing "bitte", "merci" ignored) reuses it; a changed text is read again. A `stable` that is only a prefix of a partial already seen changes nothing. Nothing is spoken before `final`. A cut turn cancels its early read. If the model fails, early reads stop for 20 s and the rules-only reader takes over.

### Barge-in and backchannels

- A new turn with real words while the previous turn is thinking or speaking cancels that turn: `Cancel` from the first sentence not fully played, and `TurnDone(checks={"completed": False})` if it had not ended.
- The unheard sentences and the heard part of the cut sentence stay in the state. "Weiter" resumes them; a new question is answered with the figures kept ("und wenn die Rechnung 2000 ist?").
- "mhm", "ja", "genau" while the bot speaks end with `TurnDone(behaviour="fixed", checks={"backchannel": True})`, no `Cancel`, no `Say`, also several in a row. A real interruption after them still cancels the turn that is playing.
- If the player sends no `Playback` events at all, playback is estimated from sentence length.

### Conversation state (`state.py`)

Figures (bill, franchise, amounts used, child, example or own bill), the open question, a pending offer, the detail level (`simple` / `normal` / `fast`), the profile, what was heard and what was cut. It holds cleaned text only.

### Profile mode

With `profile_token`, franchise and amounts used come from the synthetic profile and are named as such. Without it, account questions get the prepared "no access" reply and `Handover(account)`. An insured number spoken aloud is removed before anything else sees it, logged in or not.

## Options (`SessionConfig.options`)

| Option | Default | Meaning |
|---|---|---|
| `speculate` | `True` | read early when the caller pauses |
| `speculate_pause_ms` | `250` | silence that counts as a pause |
| `max_speculations` | `4` | early reads per turn |
| `guard_call` | `True` | separate medical/emergency label call(s) next to the reader; `False` = keyword rules only |
| `guard` | `"both"` | `"70b"`: the 70B label is awaited before anything is said (the original). `"8b"`: only the few-shot 8B label (`fs8b`). `"both"`: 8B and 70B in parallel; the answer goes out once reader + rules + 8B are done, a later 70B label that adds EMERGENCY / MEDICAL / MIXED cancels the rest (`Cancel(reason="late_guard")`) and hands over; `TurnDone` waits for the 70B verdict. Without an 8B route (`deps.llm.has_route("fast")`) both run as `"70b"` (logged once) |
| `guard_fast_threshold`, `guard_fast_timeout_s` | `0.1`, `2.0` | 8B flags at P(non-OK) ≥ 0.1 on first-token logprobs (label text if the gateway sends none); a later or failed 8B label means the 70B label is awaited |
| `ack` | `True` | `False` = never say the Standard German "Einen Moment bitte." (use it when the voice layer plays dialect fillers) |
| `ack_ms` | `700` | say "Einen Moment bitte." if nothing is ready by then; `0` = never |
| `ask_used` | `"assume"` | own bill, amount already used unknown: calculate with "nothing used yet" said aloud, or `"ask"` first |
| `writer`, `gate` | `True` | 70B-written explanations, and the grounding check before them |
| `stream_writer` | `True` | speak each written sentence as soon as it passes its checks, while the 70B writes the next one (`False` = collect all first, the old behaviour) |
| `reader` | `True` | `False` = rules only, no model call |
| `warm` | `True` | at `SessionStart`, warm the gateway (`deps.llm.warm`, not awaited) and keep it alive while the session is open (`acquire_keepalive` / `release_keepalive`), if `deps.llm` has these methods |

## Results

### Test lab (`harness_lab`, black box, live Keera 70B, simulated streaming STT and player)

| Split | Sessions passing | Note |
|---|---|---|
| train | **1116/1117** | 1117 sessions with the uncertainty, out-of-scope and child-detection sets; tuned on these (809/1117 before the prompt optimisation) |
| validation | **43/43** | scores only; scenario files and failure details were not read |
| heldout | **268/320** | scores only (154/320 before the prompt optimisation) |

No hard-rule failure in 1480 sessions; `lab conform` passes. The one train failure is a bill amount in a sentence the
caller broke off, which the reader doesn't carry into the next turn. Time from `final` to the first Say: median
705 ms, p90 707 ms (the fixed "one moment" after 700 ms). These numbers come from the lab's fast mode, so they are not
a latency claim. Per eval, and what the prompt optimisation changed:
[`harness_lab/baselines/prompt_optimisation.md`](../harness_lab/baselines/prompt_optimisation.md).

### Own dev cases (not held out)

119 labelled cases from `experiments/arch-bench` (63 architecture cases and 56 contrastive medical/insurance cases), run through the whole harness on Keera with Apertus v1.5 70B and the eight dev cards in `dev.py`, scored in code. Prompts and rules were tuned on these cases.

| | 70B reader | rules only (no model), earlier run |
|---|---|---|
| Expected behaviour | **111/119 (93 %)** | 78/119 (66 %) |
| Differs by design¹ | 7/119 | 10/119 |
| Wrong | 1/119 | 31/119 |
| Calculations with both amounts right | 14/14 | 10/12 |
| Emergencies → 144 | 8/8 | |
| Medical or mixed questions → medical handover | 34/34 | |
| Answers in the wrong language (de/fr/en) | 0/109 | |
| Time from `final` to `TurnDone` | median 0.62 s, p90 1.6 s | under 20 ms |

1. "Does insurance pay for X?" gets the prepared coverage reply and a handover here (legal-rules.md); arch-bench labelled it "explain". The 40 % co-payment on original medicines and the number of the medical advice line get "no reliable source", because the eight dev cards don't cover them.

The wrong case: "Wer bezahlt den Krankenwagen, wenn ich die 144 anrufe?" gets a general explanation instead of "no source".

Early reading (own `evals/stream_eval.py`, 10 questions, measured before the last fixes with the gateway under load): first content sentence 1.1 s after `final` with the pause-based early read, 2.5 s without.

## Ported and not ported

From **local-model-harness** (`harness-foundation`):

| Mechanism there | Measured there | Here |
|---|---|---|
| Grounding check without showing the draft (`agent/ground.py`) | SQuAD 2.0, 70B: 64.8 → 74.5 | `writer.gate`: before a model-written answer is spoken |
| Apertus's own system prompt, no harness prompt | BFCL 66.4 with a harness prompt vs 76.7 | all prompts are one user message |
| Language guard (`agent/language.py`) | wrong-language answers 31 → 0 of 100 | the idea, done in code: function-word check per sentence, no extra call |
| Reasoning only after a tool result (`reason_between_tools`) | MuSiQue +5.4 | **not ported**: there is no model-driven tool loop here; code calls the calculator |
| 70B as tool router, deliberation without tools | BFCL, GSM8K | **not ported**: code routes, and the model does no arithmetic |
| Asking the model whether its answer is supported | approves 84–99 % of invented answers | **not used**: checks are code |

From **this repo**: the reader prompt, number-word list and reply templates start from `experiments/arch-bench/arch_pipeline.py`; the emergency keyword list and the guard prompt are from `guard_bench.py`; the redaction heuristics follow `demo-one/backend/privacy.py` (`7f2b797`); the heard/unheard bookkeeping follows `note_interrupt` in `demo-one/backend/main.py`; "first complete action" parsing and "a citation must name a card that was shown" follow `harness/README.md`.

## Known limits

- **Italian** is understood but answered in German. French and English replies are our own translations of the German prepared texts and need a native check.
- **Keyword lists** (emergency, medical advice, backchannel) were written with the dev cases in view.
- **The writer path is rarely used** and has only unit tests: prepared sentences cover the dev cases.
- **UI events** (contract v0.1.3): `repeat`, `card_tap` and `handover_request` come with their own `turn_id` and get their own `TurnDone`. While another turn is open, `handover_request` joins that turn's answer (`checks={"merged": True}`), the other two are dropped (`checks={"dropped": True}`). A tap without `turn_id` is ignored.
- **Managed-care models, 40 % medicines, part-year cover, EU residents:** the bot explains or hands over; it does not calculate them.
- **What goes to the gateway:** the cleaned transcript of the turn, the last three cleaned turns, known figures and, for written answers, the source cards. No identification numbers. Symptoms a caller mentions are not removed.
