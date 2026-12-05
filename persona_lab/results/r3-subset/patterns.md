# Failure patterns, run r3-subset (harness 31329081)

The same 22 personas as r1-subset, taken from the r3-full conversations. They ran 6 at a time, alongside the other 78 personas running all at once, so latency is not comparable with r1. Bot behaviour only. Details for every pattern are in `../r3-full/patterns.md`.

## Before / after (same 22 personas)

| | r1-subset (074c884c) | r2-full on these 22 (074c884c) | r3-subset (31329081) |
|---|---|---|---|
| Pass | 6 | 6 | **13** |
| wrong_amount | 8 | | 3 |
| certain_coverage_decision | 2 | | 0 |
| Handover turns / bot turns | 24 / 184 | | 8 / 168 |
| checks.dropped | 17 | | 4 |

Pass changes from r1: gained p001, p010, p011, p022, p023, p035, p068; none lost.

## Critical failures

| Code | Count | Ids |
|---|---|---|
| wrong_amount | 3 | p006 (second bill still charged in full: said 640, right 559; bill order reversed: said 69, right 150), p038 (second session forgot the earlier bill: said 658 paid, right 700; co-payment 8, right 0), p084 (step-by-step dropped the cap room: said 90, right 50) |

Two "insurer pays" figures net of the hospital contribution (p041, p068) were judged correct by the test agent; the customer totals were right.

## Still failing (9): p006, p016, p019, p020, p038, p041, p048, p080, p084

The main causes in this group:
- calculation state (see the critical failures above);
- weak-German and English sessions: German answers after a request for another language, and dense multi-fact turns;
- unsupported privacy statements;
- a stale profile figure stated as "the current status";
- other-person letters treated as the caller's own;
- repetition of the same answer across turns.
