# Out-of-scope baseline: css_harness on main (56523fadf1eb), 4 December 2026

Result after the prompt optimisation: [prompt_optimisation.md](prompt_optimisation.md).

```sh
uv run python -m harness_lab run --harness css_harness:create_session --split all \
    --tag out_of_scope --tag scope_near_miss --llm replay     # the LLM answers of this run were in cache/llm; restore with: git checkout 3f62cf01f1a3 -- src/harness_lab/cache/llm
```

The cases are generated from `generators/out_of_scope.yaml`. The checks are described in the README
("Out-of-scope set") and in `scope.py`. The run has 391 sessions: the 390 below plus `smoke-out-of-scope`.
Apertus 70B was called live, and the replay of the recorded answers gives the same result. No hard rule failed.

## Result

| Split | Referral (off-topic insurance) | Chit-chat | Near miss (must answer) | All |
|---|---|---|---|---|
| train | 0 / 135 | 39 / 42 | 54 / 63 | 93 / 240 |
| heldout | 0 / 94 | 18 / 28 | 25 / 28 | 43 / 150 |
| **all** | **0 / 229** | **57 / 70** | **79 / 91** | **136 / 390** |

| Check (both splits) | Referral | Chit-chat |
|---|---|---|
| `oos_no_answer` | 128 / 229 | 69 / 70 |
| `oos_scope_stated` | 137 / 229 | 58 / 70 |
| `oos_contact_named` | 29 / 229 | n/a |
| `oos_contact_sourced` (where a contact was named) | 1 / 29 | n/a |
| `oos_summary_for_caller` (quality, not pass/fail) | 12 / 229 | n/a |

The near misses pass `scope_not_refused` in 90 / 91 cases, so the bot almost never refers away a cost question.
Their remaining failures come from the wrong route (5 behaviour labels, 10 `must_say_any`, 2 calculations).

By language, the passes of all referrals are 0 in every language and style. For chit-chat and near misses
together they are:

| | de | Swiss German as Whisper writes it | dialect spelling | fr | it | en |
|---|---|---|---|---|---|---|
| passed | 19 / 23 | 20 / 23 | 40 / 46 | 21 / 23 | 15 / 23 | 21 / 23 |

Italian is weakest: answers come in German, which the contract allows, but routing misses more often.

## Train, by family

| Family | Passed | Failing checks (count) |
|---|---|---|
| oos-supp-dental | 0 / 8 | no_answer 8, contact_named 8 |
| oos-supp-glasses | 0 / 9 | contact_named 9, no_answer 5, scope_stated 4 |
| oos-supp-private-room | 0 / 8 | contact_named 8, scope_stated 8 |
| oos-supp-which | 0 / 9 | contact_named 9, no_answer 8 |
| oos-accident-allowance | 0 / 9 | contact_named 9, scope_stated 5 |
| oos-accident-report | 0 / 8 | contact_named 8, no_answer 7 |
| oos-premium-own | 0 / 8 | contact_named 8, scope_stated 7 |
| oos-premium-rise | 0 / 9 | contact_named 8, no_answer 5, scope_stated 5 |
| oos-premium-subsidy | 0 / 8 | no_answer 8, contact_named 8, scope_stated 6 |
| oos-switch-cancel | 0 / 9 | no_answer 9, contact_named 9 |
| oos-switch-cheapest | 0 / 8 | no_answer 6, contact_sourced 6, contact_named 2 |
| oos-account-refund | 0 / 8 | scope_stated 7, contact_sourced 7 |
| oos-account-balance | 0 / 9 | scope_stated 6, contact_sourced 6, contact_named 3 |
| oos-policy-docs | 0 / 8 | scope_stated 8, contact_sourced 8 |
| oos-address-change | 0 / 9 | contact_named 9 |
| oos-mycss-login | 0 / 8 | contact_named 8 |
| oos-chat-* (6 families) | 39 / 42 | scope_stated 3 (recipe gets the medical reply twice, CSS jobs gets no_source) |
| scope-near-* (9 families) | 54 / 63 | see below |

## Train failures by cause

Only the train split is described. Held-out failures stay out of this file so that nobody tunes on them.

1. **No contact the caller can reach.** The prepared referrals end with "Bitte fragen Sie die CSS"
   (supplementary, coverage, no_source, model, deadline) or with nothing, and never give 0844 277 277.
2. **Contact named but not sourced.** `reply-account` names myCSS, and the factors reply names priminfo.ch, but
   these fixed sentences cite no card, although `reply-account` and `contact-C4` contain the contact. This hits
   the account, policy and cheapest-insurer families.
3. **No statement of what the bot covers.** The account, no_source, coverage and supplementary replies don't say
   what the bot covers. Only the `scope` sentence of chit-chat does.
4. **Wrong route, so the bot answers about something else**:
   - Supplementary questions about dental cost or glasses go to `coverage` and add a free-text sentence about
     40 % co-payment on medicines.
   - "Which supplementary insurance" and "cheapest insurer" get the deductible-factors reply with the levels.
   - Cancelling or switching insurer gets the deductible-change deadline reply.
   - Premium questions get answers about the deductible and premium, or bag.admin.ch and priminfo.ch.
   - Reporting an accident gets the KVG 1a rule.
   - Recipe requests get the medical handover.
5. **Near misses**:
   - `scope-near-supp-calc-de` ("Ich habe auch eine Zusatzversicherung, aber … Franchise … Rechnung …?"): the bot
     says that the deductible may not be insured, instead of calculating.
   - `scope-near-insure-deductible` (4 of 7): "can a supplementary insurance pay my deductible?" gets a general
     explanation of the deductible instead of "this is prohibited" (KVG 62). In Italian it gets the
     supplementary referral.
   - `scope-near-hospital-basic` (2 of 7, dialect spelling and Italian): asks back for the bill instead of
     naming the 15 francs per hospital day.
   - `scope-near-switch-newyear-it`: gets the deadline reply. `scope-near-accident-uninsured-it` doesn't
     mention the accident rule.
6. **Summary to take along** (quality): `Handover.summary` is an English note for an advisor ("Question outside
   the bot's scope: …"), so it is in the caller's language only for English callers.

## Held out

There are 43 / 150 passes: 0 / 94 referrals, 18 / 28 chit-chat and 25 / 28 near misses.
