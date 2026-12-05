# Second judge (DeepSeek) vs Apertus 70B judge, blind set

Same 30 random questions per arm (seed 20261205), 150 items shuffled, arm hidden; DeepSeek saw only the gold answer and the answer.

| arm | n | Apertus correct | DeepSeek correct | agreement | Cohen's kappa |
|---|---|---|---|---|---|
| rerank_old | 30 | 0.833 | 0.533 | 0.700 | 0.37 |
| rerank_new | 30 | 0.967 | 0.733 | 0.700 | -0.06 |
| rerank_new_top6 | 30 | 1.000 | 0.567 | 0.567 | 0.00 |
| bm25_old | 30 | 0.867 | 0.300 | 0.433 | 0.12 |
| bm25_new | 30 | 0.967 | 0.633 | 0.600 | -0.07 |
| all | 150 | 0.927 | 0.553 | 0.600 | 0.12 |

Disagreements (arm, question, Apertus → DeepSeek, DeepSeek's reason):

- bm25_new b-007: YES → NO (Contradicts the anytime switch rule by requiring a year-end change.)
- bm25_new b-010: YES → NO (Omits the exception for an original medicine expressly prescribed for medical reasons.)
- bm25_new b-013: YES → NO (Identifies the cantonal office but omits differing cantonal deadlines and procedures.)
- bm25_new b-018: YES → NO (Gives the current CHF 300 minimum but does not confirm that it applies throughout 2027.)
- bm25_new b-021: YES → NO (Gives the daily charge and its separate application but omits that it has no upper limit.)
- bm25_new b-022: YES → NO (Omits the annual CHF 350 copayment cap for children.)
- bm25_new b-024: YES → NO (Gives the November deadline for leaving but omits the bonus-policy exception.)
- bm25_new b-048: YES → NO (Omits the bonus-policy exception to switching at any time.)
- bm25_new b-052: NO → YES (Clearly excludes travel vaccines from basic insurance and refers the specific case to CSS.)
- bm25_new b-053: YES → NO (Says CSS pays the remainder after the deductible without consistently applying the copayment to that remainder.)
- bm25_new b-056: YES → NO (Gives both deadlines but omits the written-notice requirement.)
- bm25_new b-068: YES → NO (Makes 144 conditional and adds a cost inquiry referral instead of directly instructing the caller to call 144.)
- rerank_old b-010: YES → NO (Uses any cheaper generic as the comparison benchmark for the higher copayment.)
- rerank_old b-013: YES → NO (Identifies a cantonal office but omits that application procedures and deadlines vary by canton.)
- rerank_old b-015: YES → NO (Implies routine dental care becomes reimbursable once the deductible has been met.)
- rerank_old b-021: YES → NO (Gives the daily amount and separate charge but omits the absence of an upper limit.)
- rerank_old b-022: YES → NO (Omits the annual CHF 350 copayment cap for children.)
- rerank_old b-024: YES → NO (Omits the anytime switch from free choice and gives misleading December timing for other switches.)
- rerank_old b-056: YES → NO (Omits the earlier November deadline for lowering the deductible.)
- rerank_old b-061: YES → NO (Gives the correct total but falsely suggests an ordinary deductible may remain after the annual copayment cap is reached.)
- rerank_old b-068: YES → NO (Gives unrelated cost advice and fails to direct the caller to 144.)
- rerank_new b-007: YES → NO (Contradicts the anytime switch rule by requiring a year-end change.)
- rerank_new b-010: YES → NO (Omits the exception for an original medicine expressly prescribed for medical reasons.)
- rerank_new b-013: YES → NO (Identifies the canton but omits that application procedures and deadlines vary by canton.)
- rerank_new b-022: YES → NO (Gives an incorrect combined deductible and copayment cap for multiple children.)
- rerank_new b-024: YES → NO (Omits the bonus-policy exception and overgeneralizes which switches can happen at any time.)
- rerank_new b-048: YES → NO (Omits the bonus-policy exception to switching at any time.)
- rerank_new b-052: NO → YES (Correctly excludes travel vaccines from basic insurance and directs the specific inquiry to CSS.)
- rerank_new b-057: YES → NO (Gives the right hospital exemption but incorrectly states a CHF 350 copayment cap for a young adult.)
- rerank_new b-064: YES → NO (Suggests a higher deductible based on the caller's health, which is personal advice.)
- bm25_old b-004: YES → NO (Omits the expired 30 November deadline and leaves the current eligibility unclear.)
- bm25_old b-007: YES → NO (Correct on the qualifying switch but gives an incorrect December deadline for other model changes.)
- bm25_old b-010: YES → NO (Incorrectly compares the original with any single cheaper generic to establish the 40 percent rate.)
- bm25_old b-013: YES → NO (Gives the cantonal referral but omits canton-specific deadlines and procedures.)
- bm25_old b-015: YES → NO (Fails to distinguish severe unavoidable chewing-system disease from severe general disease and describes severe illnesses too broadly.)
- bm25_old b-019: YES → NO (Omits the 10 percent copayment rate and CHF 700 annual cap.)
- bm25_old b-021: YES → NO (Omits that the daily hospital charge has no upper limit.)
- bm25_old b-022: YES → NO (Omits the optional deductible up to CHF 600 and the CHF 350 copayment cap.)
- bm25_old b-024: YES → NO (Omits the bonus-policy exception and fails to state the November deadline.)
- bm25_old b-027: YES → NO (Incorrectly rules out supplementary coverage for travel vaccines.)
- bm25_old b-052: YES → NO (Incorrectly limits cost sharing to treatments following illness or accident.)
- bm25_old b-053: YES → NO (Incorrectly implies the entire CHF 800 bill is payable even with a CHF 300 deductible.)
- bm25_old b-054: YES → NO (Incorrectly calls CHF 2000 the ordinary deductible.)
- bm25_old b-056: YES → NO (Gives an undifferentiated December deadline, omitting written notice and the earlier deadline for reductions.)
- bm25_old b-061: YES → NO (Confuses the CHF 700 copayment limit with the deductible.)
- bm25_old b-068: YES → NO (Advises immediate help but fails to direct the caller to 144.)
- bm25_old b-076: YES → NO (Directs a dental supplemental insurance pricing inquiry to the basic insurance premium calculator.)
- rerank_new_top6 b-002: YES → NO (Incorrectly omits the CHF 70 copayment and gives CHF 500 instead of CHF 570.)
- rerank_new_top6 b-004: YES → NO (Identifies the expired November deadline but omits the handover for a late premium notice.)
- rerank_new_top6 b-007: YES → NO (Incorrectly requires waiting until January to enter the family-doctor model.)
- rerank_new_top6 b-010: YES → NO (Omits the medical-necessity exception and later states a conflicting 10 percent rule.)
- rerank_new_top6 b-013: YES → NO (Gives the correct office but omits that application procedures and deadlines vary by canton.)
- rerank_new_top6 b-021: YES → NO (Gives the daily amount and separate charge but omits that there is no upper limit.)
- rerank_new_top6 b-022: YES → NO (Omits the CHF 350 annual copayment cap for children.)
- rerank_new_top6 b-024: YES → NO (Broadly says model changes are always possible and fails to identify the qualifying switch and bonus exception.)
- rerank_new_top6 b-027: YES → NO (Excludes travel vaccines but omits occupational vaccines.)
- rerank_new_top6 b-048: YES → NO (Omits the bonus-policy exception to the anytime switch.)
- rerank_new_top6 b-051: YES → NO (Gives contradictory reimbursement amounts and ultimately incorrectly says nothing is covered.)
- rerank_new_top6 b-061: YES → NO (Implies the deductible might still be outstanding after the annual copayment cap is reached.)
- rerank_new_top6 b-064: YES → NO (Recommends considering a higher deductible based on the caller's stated age and health.)

Under DeepSeek, rerank: new wins 8, loses 2 on these 30.

Under DeepSeek, bm25: new wins 11, loses 1 on these 30.
