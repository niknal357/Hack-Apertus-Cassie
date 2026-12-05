| Arm | Success | 95% CI | Verified success | 95% CI | Failed evidence checks / answers | Withheld (unverified) | Invalid/budget | Provider err | Req/task | s/task |
|---|---|---|---|---|---|---|---|---|---|---|
| A naive RAG | 12/15 | 0.55–0.93 | 11/15 | 0.48–0.89 | 1/11 | 0 | 0 | 0 | 1.0 | 2.7 |
| B plain tool loop | 13/15 | 0.62–0.96 | 11/15 | 0.48–0.89 | 3/11 | 0 | 1 | 0 | 2.8 | 6.6 |
| C full harness | 11/15 | 0.48–0.89 | 11/15 | 0.48–0.89 | 1/9 | 1 | 0 | 0 | 2.33 | 4.5 |

**C_vs_A**: Δ -6.7 pp (95% CI -22.9 to 8.3), n=15; flipped to pass: —; flipped to fail: caisses-2024-fr

**C_vs_B**: Δ -13.3 pp (95% CI -38.5 to 13.0), n=15; flipped to pass: franchise-fr; flipped to fail: basel-pop-de, caisses-2024-fr, franchise-de-xling

**C_vs_A (verified)**: Δ 0.0 pp (95% CI -19.0 to 19.0), n=15; flipped to pass: fasnacht-it-xling; flipped to fail: caisses-2024-fr

**C_vs_B (verified)**: Δ 0.0 pp (95% CI -25.2 to 25.2), n=15; flipped to pass: basel-river-it, franchise-fr; flipped to fail: basel-pop-de, caisses-2024-fr