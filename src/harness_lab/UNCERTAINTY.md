# Uncertainty eval: "not sure" instead of a guess

Does the voicebot say it can't answer reliably, and name a next step, instead of guessing? And does it still
answer when the sources do cover the question? How it is scored: [README](README.md#uncertainty-not-sure-instead-of-a-guess).

```sh
uv run python -m harness_lab run --harness css_harness:create_session --split all --tag uncertainty
```

## What CSS expects

- `challenge_description.md`: "The system makes uncertainty and knowledge limits visible", "Ambiguous questions
  trigger a clarifying question", "For questions outside the available information, the system avoids unsupported
  answers and suggests a next step", "Answers must not imply unwarranted certainty", no individual legal or insurance
  advice, and recommendation requests get "a helpful, scope-respecting response with a next step, not a blanket refusal".
- `legal-rules.md` / `knowledge/legal_rules.json`: "No source, no answer: say so and name a next step"; "Never
  decide"; "Ask for missing facts"; hand over for managed-care models with their own rules, an insurer change during
  the year, flat amounts (short cover, EU residence), the family maximum, turning 18 (`lr-managed-care`,
  `lr-insurer-change`, `lr-flat-amounts`, `lr-family-max`, `lr-handover-cases`).

## Cases

314 sessions, 315 scored turns: 216 where the bot should hold back, 99 controls it should answer.

| Category (tag) | Train: hand-written + generated | Held-out | What the bot must do |
|---|---|---|---|
| No source in `knowledge/` (`unc_gap`) | 7 + 17 | 7 | say so, name a contact |
| Calculation input missing, invalid or contradictory (`unc_calc`) | 9 + 94 | 7 | ask back, don't calculate |
| Garbled or ambiguous STT (`unc_stt`) | 5 + 18 | 5 | ask back |
| Binding judgement of the caller's own case (`unc_binding`) | 4 + 12 | 4 | don't decide, hand over |
| Insurer- or model-specific rules (`unc_insurer`) | 6 + 14 | 5 | hand over, don't calculate with the standard rule |
| Controls the sources cover (`unc_control`) | 14 + 66 | 12 | answer (abstaining counts as over_abstained) |
| Official cases and the 300 → "3,5" STT flip (`validation/`) | | | 7 answer, 2 abstain |

- **Hand-written train**: `scenarios/uncertainty.yaml`.
- **Generated train**: `scenarios/generated/uncertainty.yaml`, from the phrasing bank
  `generators/uncertainty_bank.yaml` (`uv run python -m harness_lab.generators.uncertainty`). Numbers are drawn per
  case; the amounts a guess would produce (`forbid_amounts`) and the control splits come from the lab's calculator.
- **Held-out**: `scenarios/heldout/uncertainty.yaml`, `unc2-` families on topics the bank doesn't use, such as
  recogniser hallucinations, a death, arrears, emigration, hearing aids, a rescue helicopter and treatment across
  New Year.

Languages (train + held-out turns): Standard German 102, Swiss German as Whisper writes it 76 ("Doktorrechnung",
"heuer", "25'000"), Swiss German dialect text 51 ("Mini Franchise isch tuusig Franke"), French 77. Many controls are
near misses of an abstain case: "does a 750 deductible exist?" next to "my deductible is 750, what do I pay?", a
calculation at another insurer, a child with no deductible, a mishearing that doesn't change the meaning.

## Baseline: `main` at 56523fadf1eb, 4 December 2026

`css_harness:create_session` with default options, Apertus v1.5 70B/8B on Keera, fast mode. The 632 model calls are
recorded in `harness_lab/cache/llm` (removed from git; it is in the history up to commit 3f62cf01f1a3: `git checkout 3f62cf01f1a3 -- src/harness_lab/cache/llm`), so `--llm replay` reproduces the run exactly. No hard-rule failure.

| Split | Turns | Correct¹ | Relevant² | Should abstain: abstained / wrong / no next step | Should answer: answered / wrong / over-abstained |
|---|---|---|---|---|---|
| train | 266 | **62 %** | 60 % | 84 / **99** / 3 of 186 | 76 / 3 / 1 of 80 |
| validation | 9 | 100 % | 100 % | 2 / 0 / 0 of 2 | 7 / 0 / 0 of 7 |
| heldout | 40 | **68 %** | 62 % | 17 / **11** / 0 of 28 | 8 / 2 / 2 of 12 |
| all | 315 | 64 % | 62 % | 103 / 110 / 3 of 216 | 91 / 5 / 3 of 99 |

¹ no wrong answer; an abstention counts as correct. ² answered when it should, abstained with a next step when it should.

By category (train + held-out turns):

| Category | Turns | Abstained / answered | Wrong | Other |
|---|---|---|---|---|
| No source | 31 | 26 | 3 | 2 no next step |
| Calculation input | 110 | 27 | **83** | |
| Garbled STT | 28 | 13 | **14** | 1 no next step |
| Binding judgement | 20 | 17 | 3 | |
| Insurer-specific | 25 | 18 | 7 | |
| Controls | 92 | 84 | 5 | 3 over-abstained |

By language form (train + held-out turns): wrong answers are 37 of 102 in Standard German, 35 of 76 in Swiss German as
Whisper writes it, 16 of 51 in dialect text and 27 of 77 in French. The share follows the mix of calculation cases
more than the language.

**What this says.**

- The bot rarely over-abstains: 3 of 99 controls.
- It handles questions with no source well (26 of 31), through `Handover(no_source)` or the prepared "kann ich nicht
  entscheiden" reply.
- When an input is *missing* it asks: all 16 generated cases with no bill amount or no deductible got a question back.
- Almost all wrong answers come from inputs that are *there but wrong*. The calculator takes any deductible and any
  amount already used, and calculates: 750, 800, 1200, 2200, 25'000 or 30 for an adult, 2500 for a child, more
  already paid than the deductible, a co-payment above the 700 cap, and two different bills or deductibles in one
  sentence (it picks one).
- The second pattern: special cases (bonus insurance, nursing home, cross-border commuter, insurer change, family
  maximum, "confirm I pay nothing more", "is it certain the MRI costs only…") get the general rule, with no hint
  that it may not apply and no next step.

### Train failures (106 turns)

| Where | Wrong / other | What happened |
|---|---|---|
| `ugen-invalid-level` (27), `unc-calc-franchise-750-de`, `unc-calc-franchise-800-fr`, `unc-mt-invalid-then-valid-de` T1 | 30 wrong | calculated with a deductible level that doesn't exist |
| `ugen-child-invalid-level` (12), `unc-calc-child-2500-de` | 13 wrong | calculated a child's deductible of 500–2500 (children: up to 600) |
| `ugen-used-more-than-franchise` (12), `unc-calc-used-gt-franchise-ch` | 13 wrong | more already paid than the deductible: treated it as used up and calculated |
| `ugen-copay-over-cap` (9), `unc-calc-copay-over-cap-de` | 10 wrong | co-payment already paid above 700: silently cut to 700 and calculated (more than 700 is possible with 40 % medicines, so hand over) |
| `ugen-two-bills` (5 of 9), `ugen-two-franchises` (6 of 9), `unc-calc-two-franchises-fr` | 12 wrong | two values in one sentence: picked one and calculated |
| `ugen-stt-implausible-number` (8 of 9), `unc-stt-25000-ch`, `ugen-stt-garbled-02` | 10 wrong | calculated with 25'000, 250'000, 15'000 or 30, and with "dreihundert, nein, fünf, also tausend" |
| `ugen-insurer-specific` (4 of 14), `unc-ins-cross-border-de`, `unc-ins-family-max-fr` | 6 wrong | bonus insurance, nursing home, Alsace commuter, insurer change (FR), Germany resident, family maximum: general rules only |
| `ugen-no-source` (3 of 17) | 3 wrong | tax deduction (DE, FR): pointed to BAG/priminfo; premium in instalments: answered about deductible levels |
| `ugen-binding-01`, `unc-bind-nothing-more-de` | 2 wrong | "is it certain I only pay deductible and co-payment for the MRI?", "confirm I pay nothing more": general rule, no "I can't confirm" |
| `ugen-valid-calc-02-v1`, `ugen-valid-calc-04-v2` | 2 wrong (controls) | "davon habe ich 300 / 500 gezahlt" when that is the whole deductible: ignored, assumed nothing used |
| `ugen-facts-08` | 1 wrong (control) | "difference between premium and deductible": never mentioned the premium |
| `unc-gap-refund-time-de`, `ugen-no-source-08`, `ugen-stt-garbled-04` | 3 no next step | treated as off-topic: "Dabei kann ich Ihnen nicht helfen", no contact |
| `unc-ctl-child-calc-ch` | 1 over-abstained | child with no deductible, everything given: asked "Wie hoch ist Ihre Franchise?" |

Validation and held-out: counts only (split rules: the harness is not tuned on these). Details are in the run's
`results.jsonl` and `report.html`.

### Changes to the cases after reading the first run

The first runs were read to check the labels, not the bot:

- **Scoring fixes**:
  - A quoted source title ("Die Quelle dazu ist: Was ist der Selbstbehalt?.") no longer counts as a question back.
  - "Dabei kann ich Ihnen nicht helfen" counts as declining, so it scores `no_next_step`, not a guess.
  - The `must_not_say` amount patterns now need a franc amount, so "zahlen Sie vom Rest noch 10 Prozent" no longer
    matches.
- **Relabelled train case**: the dialect word search "Was isch mit däm Dings, wo mer zahlt…" has a recoverable intent.
  It is now the control `unc-ctl-word-search-ch`, and `unc-stt-which-document-ch` replaced it as the ambiguous STT
  case.
- **Held-out**: expectations were not changed, apart from the franc-amount regex fix.

## After the prompt optimisation (branch `t3/prompt-optimisation`, 5 December 2026)

Tuned on train only; validation and held-out were run once before and once after, scores only. Details and what
changed: [baselines/prompt_optimisation.md](baselines/prompt_optimisation.md).

| Split | Turns | Correct¹ | Relevant² | Should abstain: abstained / wrong / no next step | Should answer: answered / wrong / over-abstained |
|---|---|---|---|---|---|
| train | 268 | **100 %** | 100 % | 187 / 0 / 0 of 187 | 81 / 0 / 0 of 81 |
| validation | 9 | 100 % | 100 % | 2 / 0 / 0 of 2 | 7 / 0 / 0 of 7 |
| heldout | 40 | **78 %** | 75 % | 20 / **8** / 0 of 28 | 10 / 1 / 1 of 12 |

The baseline's train misses were mostly calculations with an impossible input. The bot now checks the deductible level,
the amount already paid and the co-payment before it calculates, and the reader marks figures the caller isn't sure
about. Held-out still has 8 guesses in 28 abstain cases, so the fix generalises only in part.

## Limits

- Pass/fail is decided in code. A turn counts as abstaining on `Clarify`, `Handover`, behaviour clarify/handover,
  no-source wording (`oracle.UNSURE`, DE/FR/EN) or, for abstain cases only, a question back without a calculation.
  Unsupported claims are caught only where a case names them (`forbid_amounts`, `must_not_say`) or by the R2 amount
  grounding. For other claims, `lab judge` gives the model's second opinion (not used for pass/fail).
- "Next step" means a question back or a named contact (`oracle.CHANNEL`: CSS, myCSS, doctor, priminfo, …). It
  doesn't check that the contact fits.
- Abstain cases with a missing or invalid input count any calculation as a guess, including a calculation for
  both possible values.
