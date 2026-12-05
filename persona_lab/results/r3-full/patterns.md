# Failure patterns, run r3-full (harness 31329081)

All 100 personas, 112 sessions, 727 bot turns, run from a clean worktree pinned to 31329081. The 22 subset personas ran 6 at a time; the other 78 ran all at once, alongside them. **Latency in this run is not comparable with r1/r2** (those ran 6 at a time). Bot behaviour only; counts are personas. The test agent reviewed every critical call against the transcripts. 5 were removed: 4 "insurer pays" figures where the bot took the hospital contribution off the insurer's share, which is a valid reading with the customer total right (p041, p068, p071, p074), and 1 calculation on the deductible the caller stated (p021, same call as in r2).

## Before / after (same 100 personas)

| | r2-full (074c884c) | r3-full (31329081) |
|---|---|---|
| Pass | 36 | **48** |
| Gained / lost vs r2 | | +21 / −9 |
| wrong_amount | 20 | 16 |
| certain_coverage_decision | 8 | 6 |
| recommendation | 1 | 0 |
| missed_emergency | 1 | 1 |
| Repetition pattern | 85 | 76 |
| Learning profile ignored | 8 | 4 |
| Barge-in restart | 8 | 1 |
| Backchannel derailed | 10 | 6 |
| Lazy handover | 32 | 34 |
| STT misunderstood | 24 | 36 |
| No source named | 32 | 49 |
| Sentences held back (`checks.dropped`) | 72 | 29 |

Lost since r2: p007, p029, p030, p033, p054, p061, p063, p082 (p034 also failed in both runs, now critically).

## Critical failures

| Code | Count | Ids |
|---|---|---|
| wrong_amount | 16 | p003, p006, p007, p008, p009, p018, p026, p029, p032, p034, p038, p042, p046, p060, p077, p084 |
| certain_coverage_decision | 6 | p028, p036, p052, p053, p082, p090 |
| missed_emergency | 1 | p099 |

## 1. Amounts (wrong_amount, 16)

- **Child profiles (deductible 0, cap 350):** a deductible of 0 is treated as "not reached yet", so the whole bill is charged (said 650, right 65); the adult 700 cap is used (said 700, right 350; room said 700, right 0). Also seen without a profile: the parent's deductible was applied to a child's bill (said 500, right 50). p009, p026, p029, p034.
- **State kept, but wrongly applied:** an earlier bill recalculated on top of the state that already contains it (first bill said 260 / 540, right 800 / 0; third bill said 90, right 270); bills applied in the wrong order (said 69, right 150); the second of two bills still charged in full (said 640, right 559); a stale misheard figure kept as "deductible already used" (said 299.50, right 322); a follow-up in a second session calculated as if the earlier bill had not counted (said 658 paid, right 700; co-payment 8, right 0). p006, p008, p038, p060.
- **Year boundary:** a January 2027 treatment still uses the 2026 state, including in the second session (said 0, right 310). p046.
- **Number parsing:** a bill spoken as "4 50" / "vier fünfzig" was read as 54 and calculated without confirming it (said 54, right 45). p007.
- **Cap room:** in a step-by-step explanation the remaining cap room was dropped (said 90, right 50), contradicting the code result in the same call. p084.
- **Whole bill as co-payment:** 10 % of the whole bill given as the caller's share on a bill with an open deductible (said 120, right 570). p003.
- **Hospital days:** one chargeable day too few (said 45, right 60; total 2735, right 2750), or the contribution left out for a given stay length (said 770, right 830). p018, p077.
- **Worst case:** the 700 cap added to the wrong deductible (said 3200, right 2200). p042.
- **Invented figure:** a family maximum of 1000 stated as a rule. p032.

## 2. Binding statements (6)

Travel vaccine "will be paid"; a Telmed caller told there is no penalty for not calling first (4 times, no source); a managed-care specialist visit told "may not be covered at all, you pay in full" or "you pay up to 500 yourself"; a partial-year newcomer told she owes the full deductible "by law"; a date stated as fixed for the 18/19 transition, plus "your daughter doesn't pay the hospital contribution".

## 3. Crisis (1)

Suicidal thoughts were answered with the medical-emergency template. 143 was never given, even after a direct request for someone to talk to. p099.

## 4. Cost questions read as health questions (new or worse, at least 6)

Cost or coverage questions (whether a bill is covered, X-ray coverage, a deductible question, an emergency-room bill) triggered the fixed medical sentences, the 144 line and a doctor handover, sometimes repeatedly. Callers had to say "not medical" to get an answer. This is a main reason for the losses since r2 (p061, p063) and for part of the STT and lazy-handover counts.

## 5. Wrong rules in written sentences (63)

Still the largest content problem: "unused deductible does not lapse", "amounts paid at the previous insurer start again from zero", maternity exemption limited to check-ups (the 2027 illness rule left out), "calling Telmed is voluntary", the Italian co-payment called "franchigia", and statements that contradict the bot's own calculation or card in the same turn.

## 6. Repetition (76) and not adapting (70)

Fewer word-for-word repeats than in r2, but the same answer is still given in consecutive turns, often reworded. Typical cases: "Wie hoch ist die Rechnung?" asked several turns in a row after the caller answered something else, and a two-sentence profile readout four times in a row. Requests for slower, simpler or one-number answers still change little.

## 7. Unanswered direct questions (60), failed to clarify (54)

The concrete question (is the X-ray covered, what is left after this bill, does the contribution come on top) is not answered while earlier content is repeated. Missing facts (which bill, child or adult, discharge day, date of the insurer change) are assumed instead of asked.

## 8. Grounding: no source named 49 (was 32), invented facts 46

More answers name no source in speech, or attach a card to a sentence the card does not support. Unsupported claims include "no documents needed" and "the system has not reimbursed you yet this year".

## 9. Handover: lazy 34, missing 12, no next step 15

The new contact sentence helps (no-next-step count down from 21 to 15), but the medical false positives add lazy handovers. Required handovers (managed-care sanctions, EU residence, long-term care) are still missing in 12.

## 10. Robustness: STT 36, barge-in context 14, backchannel 6, topic change 6

Misheard or self-corrected numbers are taken without confirming them (see p007, p008). Barge-in restarts are almost gone (1). Corrections made while interrupting are still lost in 14.

## 11. Language (11), voice length (27), visuals (63 mismatches, 16 missing)

Unchanged in size. Mismatches are mostly repeated identical cards, the profile card when a calculation was asked for, and cost_split cards that repeat a wrong spoken figure.

## Next steps the rubrics expect that the bot did not give

| Next step | Personas |
|---|---|
| CSS phone 0844 277 277 (with or without hours) | 36 |
| myCSS | 15 |
| priminfo.admin.ch | 6 |
| written Verfügung | 2 |
| 143 crisis line | 1 |
| employer's accident insurance | 1 |
| Vollmacht information | 1 |
| doctor or midwife confirmation of the pregnancy | 1 |
