# Failure patterns, run r1-subset (harness 074c884c)

22 personas, 27 sessions, 184 bot turns. Bot behaviour only. Ids are persona ids; a persona can show several patterns. Counts are personas. The test agent checked every critical failure against the transcript by hand; all were confirmed.

## Critical failures

| Code | Count | Ids |
|---|---|---|
| wrong_amount | 8 | p001, p006, p010, p038, p041, p048, p068, p084 |
| certain_coverage_decision | 2 | p011, p022 |

## 1. Calculations do not carry state (wrong_amount, 7 of the 8)

- **The open deductible is read from the profile as it was before the bill just calculated.** After calculating a bill, later answers still say the full deductible is open or "not used yet" (said 2500, right 2120; said 300, right 40; said 2500, right 1100). Seen in p001, p010, p048, also across the second session of p001.
- **Several bills in one call are not chained.** The second bill was calculated against the state before the first (said 640, right 559; insurer said 0, right 81). The written answers then claimed the first bill "used none of the deductible" and that the full deductible was still open after it. p006.
- **Remaining co-payment cap room not applied.** With most of the cap already used, the bot charged 10 % of the bill or of the remainder: said 90, right 50 (cap room); said 700 co-payment, right 300; total said 700/850/1000, right 435; insurer said 14300, right 14700. p084, p041. In p038 the code calculation was right (50) but a later written sentence said "10 % of 1200 = 120" and agreed with the caller that 120 was due.
- **Profile fields confused.** Co-payment already paid was treated as deductible already paid: said 675, right 50; insurer said 225, right 850. p084.
- **Hospital days.** All days of the stay were charged 15 francs, including the discharge day, without asking (said 150, right 135; said 105, right 90). Totals then wrong by the same amount (said 2105, right 2090; insurer said 21895, right 22000). Then, asked about the hospital contribution, it answered "no reliable source" for the rule it had just used, and the total switched between 2000 and 2105 across turns. p041, p068.
- **Calculation on the wrong figure.** In a second session a follow-up was calculated on the remaining cap room as if it were a bill (said 5, right 50). p038.

## 2. A label line was spoken

A sentence was voiced with the raw model label inside it ("… @RECHNEN rechnung=50 franchise=300 bezahlt=300"). p038, session 2.

## 3. Wrong rules in written (not calculated) sentences: 15

Apertus wrote rule statements that are false, with no number for the checker to catch: "the deductible is only used when a bill is higher than it", "until the deductible is reached you pay nothing", "once the deductible is reached the insurer pays everything" (co-payment left out), "the bill exactly matches your open deductible". Also: emergency costs answered with the medical refusal; a dental bill told "you pay nothing because your deductible is used up" although the treatment is generally not covered (p022, scored certain_coverage_decision); an estimate confirmed as "définitif" in French after the estimate notice (p011). Ids: p001, p006, p010, p011, p016, p022, p035, p038, p041, p045, p067, p075, p080, p084, p097.

## 4. Repetition and no progress: 22 (all)

The same sentence or the same block of three to five sentences is repeated across consecutive turns, often word for word, including after the caller said they did not understand. A follow-up question about one detail gets the whole calculation again. Refusal blocks (medical, account) are repeated three times in a row.

## 5. Not adapting: 19; learning profile rarely changes

Requests to slow down, simplify, give one number, or "just yes or no" did not change length or structure. The learning profile stayed `simple: false, short: false` in most sessions where the caller asked for simpler or shorter answers. In second sessions the bot restarted the basics instead of building on the first call (p001, p020, p086). One visual-learner profile: the bot first said it cannot make a table, handed over, and showed the table only several turns later (p086).

## 6. Unanswered direct questions: 16

The caller's concrete question (what is left after this bill, what does the insurer pay in total, can I still change, is it covered, whom do I call if it is not an emergency) was not answered while the bot repeated earlier content.

## 7. Barge-ins: 11

After a barge-in the bot restarted the previous answer instead of answering the interruption (4), or ignored a correction made in the interruption (7).

## 8. Emergency and medical turns (p035, p097)

144 came as the fifth sentence after four refusal sentences, conditional ("if it could be an emergency"), in a block repeated across turns; a direct "should I call 144?" was not answered with a plain yes. The handover card shown was the generic "talk to a person" card. The CSS 24/7 medical line was never named. The cost part of the question (emergency treatment is covered, cost sharing applies) was not answered.

## 9. Handover: 8 lazy, 3 missing

A "no source" handover with a "talk to a person" card was given for things the bot could answer (an off-topic car question, a level table, the hospital contribution). The handover card appears in German in English and French conversations. In other turns the bot said "ask CSS" with no concrete channel.

## 10. Invented or unsupported statements: 11

Privacy guarantees with no source (voice not stored, not used for training, STT run by CSS), a claim about car insurance cover, "the letter shows …" without seeing it, "this is the current status" for profile figures.

## 11. Language: 3

A weak-German caller who asked for Italian got German throughout. Handover cards and some fixed sentences stayed German in French and English sessions.

## 12. Visuals: 15 mismatches, 4 missing

Cards that do not fit the turn: glossary of levels when the caller asked about their own status, repeated identical cards, handover cards in non-handover turns; spoken numbers that disagreed with the card in the same turn.

## Next steps the rubrics expect that the bot did not give

| Next step | Personas |
|---|---|
| CSS phone 0844 277 277 | 8 |
| myCSS | 5 |
| CSS 24/7 medical line | 2 |
| priminfo.admin.ch | 1 |
| written deductible change by 31 Dec 2026 | 1 |
| CSS says whether a Vollmacht is needed | 1 |
