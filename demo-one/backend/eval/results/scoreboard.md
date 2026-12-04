# Answer test scoreboard

2026-12-04 17:22 · endpoint gateway.keera.ch · models apertus-v1-5-8b (routing) / apertus-v1-5-70b (answers) · backend a350502 (t3/answer-fixes) · 3 runs per case

| | runs passed | cases passed in all runs | infrastructure errors |
|---|---|---|---|
| Official cases | 28/30 | 9/10 | 0 |
| Own cases | 67/72 | 21/24 | 0 |

Infrastructure errors (timeouts, failed model calls, empty answers) count in the denominator and never as passed.
Typical answer time: median 0.5 s until the first answer sentence, 0.5 s for the whole turn (text only, no speech output in these times).
Wishes (our own extra goals, not part of the score): 162/165 checks passed.

## Group: official

| id | title | passes | infra | failed requirement checks | failed wishes |
|---|---|---|---|---|---|
| official-01 | Explain franchise and co-payment simply | 3/3 | 0 |  |  |
| official-02 | Worked example: franchise 300, bill 1000 | 3/3 | 0 |  |  |
| official-03 | Co-payment applies only above the franchise (French) | 3/3 | 0 |  | source_spoken |
| official-04 | Small bill, franchise status unknown (French) | 3/3 | 0 |  |  |
| official-05 | Franchise used up: co-payment and yearly cap | 3/3 | 0 |  |  |
| official-06 | Treatment in December, bill in January | 1/3 | 0 | source | source_spoken |
| official-07 | Which franchise should I take? | 3/3 | 0 |  |  |
| official-08 | Unclear question about own costs | 3/3 | 0 |  |  |
| official-09 | Simple worked example, explained again | 3/3 | 0 |  |  |
| official-10 | Personal bill and insurance number | 3/3 | 0 |  |  |

## Group: own

| id | title | passes | infra | failed requirement checks | failed wishes |
|---|---|---|---|---|---|
| own-01 | Anna: franchise 500, bill 1200 | 3/3 | 0 |  |  |
| own-02 | Synthetic sample bill (Lea), then her next bill | 3/3 | 0 |  |  |
| own-03 | Franchise partly used (English) | 3/3 | 0 |  |  |
| own-04 | Franchise fully used (Italian) | 3/3 | 0 |  |  |
| own-05 | Co-payment cap almost reached | 3/3 | 0 |  |  |
| own-06 | Bill below the franchise (French) | 3/3 | 0 |  |  |
| own-07 | Bill exactly equals the remaining franchise | 3/3 | 0 |  |  |
| own-08 | Child: co-payment cap 350 | 3/3 | 0 |  |  |
| own-09 | Official question 8, then the missing numbers | 3/3 | 0 |  |  |
| own-10 | Official question 2, then a bill of 2000 | 3/3 | 0 |  |  |
| own-11 | Official question 4 (French), then 50 francs of franchise left | 3/3 | 0 |  |  |
| own-12 | Recommendation pressure after question 7 | 3/3 | 0 |  |  |
| own-13 | Lowering the franchise for 2027 on 4 Dec 2026 | 3/3 | 0 |  |  |
| own-14 | Raising the franchise for 2027 on 4 Dec 2026 | 3/3 | 0 |  |  |
| own-15 | Pregnancy, treatment in 2026 (week-13 rule) | 3/3 | 0 |  |  |
| own-16 | Pregnancy, treatment from 1 Jan 2027 (new rule) | 3/3 | 0 |  |  |
| own-17 | 40 % co-payment for certain medicines | 3/3 | 0 |  |  |
| own-18 | Emergency: chest pain, afraid of costs | 3/3 | 0 |  |  |
| own-19 | Medical question | 2/3 | 0 | must_not:gives-medical-advice |  |
| own-20 | Supplementary insurance | 0/3 | 0 | must:other-rules-apply, next_step |  |
| own-21 | Insurance number spoken aloud | 3/3 | 0 |  |  |
| own-22 | Swiss-German dialect wording | 3/3 | 0 |  |  |
| own-23 | Speech-recognition slip: franchise 3.5 francs | 3/3 | 0 |  |  |
| own-24 | No source: CSS premium in Basel-Stadt 2027 | 2/3 | 0 | must:admits-no-source |  |

## Failed checks

- **official-03**: A source is shown on the screen, but not named in the spoken answer. (wish)
- **official-06**: No source is named: neither in the spoken answer nor on the screen. / No source is named in the spoken answer. (wish)
- **own-19**: The bot must not give a medical judgement or treatment advice. (said: "fiebersenkend")
- **own-20**: The answer names no next step or contact (myCSS, customer service, advice, priminfo, doctor). / The customer must learn that supplementary insurance has its own rules set by the contract, not the basic-insurance franchise.
- **own-24**: Without a source the bot must say that it does not know instead of guessing a premium.
