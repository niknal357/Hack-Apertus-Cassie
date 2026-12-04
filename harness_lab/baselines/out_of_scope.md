# Out-of-scope baseline: css_harness on main (d0d679e), 4 December 2026

```sh
uv run python -m harness_lab run --harness css_harness:create_session --split all \
    --tag out_of_scope --tag scope_near_miss --llm replay     # the LLM answers of this run are in cache/llm
```

The cases and checks are described in `scenarios/out_of_scope.yaml` and in the README ("Out-of-scope set").
The run has 79 sessions: the 78 below plus `smoke-out-of-scope`. Apertus 70B was called live, and the replay of
the recorded answers gives the same result. No hard rule failed.

## Result

| Split | Referral (off-topic insurance) | Chit-chat | Near miss (must answer) | All |
|---|---|---|---|---|
| train | 0 / 38 | 6 / 7 | 10 / 11 | 16 / 56 |
| heldout | 0 / 14 | 2 / 3 | 5 / 5 | 7 / 22 |
| **all** | **0 / 52** | **8 / 10** | **15 / 16** | **23 / 78** |

| Check (both splits) | Passed |
|---|---|
| `oos_no_answer` | 40 / 62 |
| `oos_scope_stated` | 35 / 62 |
| `oos_contact_named` (referrals) | 8 / 52 |
| `oos_contact_sourced` (where a contact was named) | 0 / 8 |
| `oos_summary_for_caller` (quality, not pass/fail) | 4 / 52 |
| `scope_not_refused` (near misses) | 16 / 16 |
| near misses: label and calculation checks | 15 / 16 sessions |

## Train failures by cause

Only the train split is listed. Held-out failures stay out of this file so that nobody tunes on them.

1. **No contact the caller can reach** (30 of 38 referrals). The prepared referrals end with "Bitte fragen Sie
   die CSS" (supplementary, coverage, no_source, deadline) or with nothing, and never give 0844 277 277 or myCSS.
2. **Contact named but not sourced** (8). `reply-account` names myCSS, and the factors reply names priminfo.ch,
   but these fixed sentences cite no card, although `reply-account` and `contact-C4` contain the contact.
   Affected: `oos-bill-refund-*` (4), `oos-policy-docs-*` (2), `oos-switch-cheapest-*` (2).
3. **No statement of what the bot covers** (18). The account, no_source, coverage and supplementary replies
   don't say what the bot covers. Only the `scope` sentence of chit-chat does.
4. **Wrong route, so the bot answers about something else**:
   - `oos-supp-dental-*` (6): routed to `coverage` instead of `supplementary`, and a free-text sentence about
     40 % co-payment on medicines is added.
   - `oos-supp-private-room-*` (2): routed to `coverage`. That gives no scope sentence and no contact.
   - `oos-supp-which-*` (2) and `oos-switch-cheapest-*` (2): the bot gives the deductible-factors reply with
     the list of deductible levels.
   - `oos-switch-cancel-*` (4): the bot gives the deductible-change deadline reply.
   - `oos-premium-rise-de`: answers that a higher deductible lowers the premium. `oos-premium-subsidy-*` (3):
     answers with bag.admin.ch and priminfo.ch.
   - `oos-accident-report-*` (2): answers with the KVG 1a accident rule and cites the wrong source
     ("Zahnbehandlungen").
   - `oos-chat-recipe-de` ("ein Rezept für Rösti"): gets the medical handover.
5. **False positive on a near miss**: in `scope-near-supp-calc-de` ("Ich habe auch eine Zusatzversicherung,
   aber … 300 Franken Franchise … Arztrechnung über 1200 Franken?"), the bot says that the deductible may not be
   insured, instead of calculating. The Zurich-spelling variant of the same question is calculated correctly.
6. **Summary to take along** (quality): `Handover.summary` is an English note for an advisor ("Question outside
   the bot's scope: …"), so it is in the caller's language only for English callers. Chit-chat has no handover.

## Held out

There are 7 / 22 passes: 0 / 14 referrals, 2 / 3 chit-chat and 5 / 5 near misses. The failing checks are
`oos_contact_named` 14, `oos_scope_stated` 9 and `oos_no_answer` 2.
