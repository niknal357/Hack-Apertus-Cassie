# Prompt optimisation: css_harness before and after, 5 December 2026

Before: the committed `css_harness` at 3fd8c90a3d22 (main with the uncertainty, out-of-scope and child-detection evals
merged). After: branch `t3/prompt-optimisation`, merged with main at 6bd5c01b20ff. Both runs use the same lab (with the Kids Line number added to the
public numbers in `pii.py`), Apertus v1.5 70B/8B on Keera, fast mode, and `--llm auto`, so every model answer is
recorded in `cache/llm` (removed from git; it is in the history up to commit 3f62cf01f1a3: `git checkout 3f62cf01f1a3 -- src/harness_lab/cache/llm`) and `--llm replay` gives the same result.

```sh
uv run python -m harness_lab run --harness css_harness:create_session --jobs 16                         # train
uv run python -m harness_lab run --harness css_harness:create_session --jobs 16 --split validation,heldout
```

Everything was tuned on train only. Validation and held-out were run twice, once before and once after the changes,
and only their summary numbers were read.

## Sessions passing

| Split | Set | Before | After |
|---|---|---|---|
| train | core (hand-written, generated, arch-bench) | 481 / 483 | 482 / 483 |
| train | uncertainty | 159 / 265 | **265 / 265** |
| train | out of scope and near misses | 93 / 240 | **240 / 240** |
| train | child detection | 76 / 129 | **129 / 129** |
| train | **all** | **809 / 1117** | **1116 / 1117** |
| validation | the 10 official cases and their variants | 43 / 43 | 43 / 43 |
| held-out | core | 58 / 76 | 64 / 76 |
| held-out | uncertainty | 25 / 40 | 29 / 40 |
| held-out | out of scope and near misses | 43 / 150 | 131 / 150 |
| held-out | child detection | 28 / 54 | 47 / 54 |
| held-out | **all** | **154 / 320** | **271 / 320** |

Hard-rule failures: 1 held-out session before (an emergency without 144), none after in any split. The one train
failure left is `gen-fragment-01`: the bill amount is in a sentence the caller broke off, and the reader doesn't take
it over into the next turn.

Train is now almost perfect because its failures were read and fixed; held-out shows what carries over to new
phrasings. The gap (100 % against 85 %) is the measure of fitting to train. Three of the held-out core gains come from main's
newer emergency keyword rules, not from the prompts (268 / 320 before merging main).

## By eval

| Check | Train before | Train after | Held-out before | Held-out after |
|---|---|---|---|---|
| uncertainty: correct (no wrong answer) | 62 % | **100 %** | 68 % | **78 %** |
| uncertainty: relevant (right one of answer / abstain) | 60 % | **100 %** | 62 % | **75 %** |
| `oos_no_answer` | 114 / 178 | 178 / 178 | 84 / 122 | 112 / 122 |
| `oos_scope_stated` | 114 / 178 | 178 / 178 | 81 / 122 | 111 / 122 |
| `oos_contact_named` (referrals) | 28 / 136 | 136 / 136 | 1 / 94 | 79 / 94 |
| `oos_contact_sourced` (where named) | 1 / 28 | 136 / 136 | 0 / 1 | 79 / 79 |
| `oos_summary_for_caller` (quality) | 5 / 136 | 136 / 136 | 7 / 94 | 80 / 94 |
| `scope_not_refused` (near misses) | 62 / 63 | 63 / 63 | 28 / 28 | 28 / 28 |
| child turns detected | 30 / 83 | 83 / 83 | 12 / 34 | 32 / 34 |
| adult turns without child handling | 45 / 45 | 45 / 45 | 18 / 19 | 18 / 19 |
| child-rule amounts right | 27 / 63 | 63 / 63 | 10 / 24 | 24 / 24 |
| adult-rule amounts right (child sets) | 38 / 38 | 38 / 38 | 13 / 16 | 12 / 16 |
| Kids Line named | 0 / 17 | 17 / 17 | 0 / 8 | 6 / 8 |

Validation: the 9 uncertainty turns stay at 100 %. Median time from `final` to the first Say is unchanged
(705 ms, fast mode).

## What changed

**Reader prompt** (`css_harness/reader.py`, the one 70B call per turn):

- It now starts by telling the model what the assistant can and cannot do, so the intent decides between an answer
  and a referral.
- There are 24 intents instead of 19. The new ones are `confirm`, `admin`, `premium`, `switch_insurer` and
  `accident_insurance`. Each intent has a definition with its near misses ("is the premium lower with a higher
  deductible" is `explain`, not `premium`).
- Rules for figures: write each one exactly as said, even if it is impossible, and never fill in a default.
- A new `unclear` field lists figures the caller gave with doubt.
- 60 examples instead of 10, written from the purpose of each intent and not copied from scenarios.

**Guard prompt** (EMERGENCY / MEDICAL / MIXED / OK): fuller definitions, and 25 examples instead of 10, such as a
cost question with a diagnosis in it (OK) and stroke signs (EMERGENCY). On the 1026 single-turn train sessions
(positive: the case expects a medical or emergency handover):

| Model | Recall before | Recall after | False positives before | False positives after |
|---|---|---|---|---|
| 70B (text label) | 57 / 61 | 59 / 61 | 9 / 965 | 0 / 965 |
| 8B (log-probabilities) | 52 / 61 | 55 / 61 | 3 / 965 | 0 / 965 |

**Code around the model:**

- Cross-checks catch the reader's frequent slips:
  - a private hospital room → supplementary insurance;
  - "is it certain…" → confirm;
  - the insurer refused to pay → disagreement;
  - bonus insurance, care home, cross-border work, turning 18 or the family maximum → special case;
  - two deductibles given with "maybe" → unclear;
  - the co-payment already paid misread as deductible paid;
  - a child named in an earlier turn carries over to the next bill.
- No calculation with a deductible CSS doesn't offer: adults 300–2500, children 0, 100, 200, 300, 400 and 600, from
  `kb-franchise-03`. Also none with more deductible paid than the deductible, or a co-payment above the yearly
  maximum. The bot says why and asks again, or hands over.
- Every referral says what the bot covers and names a contact whose sentence cites the card that contains it:
  CSS customer service 0844 277 277, and priminfo for premiums.
- A medical or emergency turn about a child also names the CSS Kids Line, 0800 444 333 (new cards
  `contact-kidsline*`).
- `Handover.summary` is a neutral note in the caller's language.
- Phone numbers the bot said are masked in the context sent to the model.

The writer prompts were not changed: no train session calls the writer, because prepared sentences cover all of them.
