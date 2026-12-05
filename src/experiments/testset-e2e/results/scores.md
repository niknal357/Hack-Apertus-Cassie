# CSS test set, end to end (2026-12-05T12:15:09+01:00)

Speech-to-text Flix-AI/flix-swissgerman-full → answer engine with Apertus v1.5 70B (css_deps gateway default) → judge deepseek/deepseek-v4.1-flash-1017. 3 run(s) of the answer engine per clip; speech-to-text once (greedy decoding). A cell is the number of runs that passed. `–` = criterion does not apply to the case.

| Clip | Dialect | STT key facts | Behaviour | V1 | V2 | V3 | V4 | V5 | V6 | Amounts | All |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 01 | Basel | 4/5 | answer | 3/3 | 3/3 | 1/3 | – | 3/3 | – | – | 1/3 |
| 02 | Basel | 5/5 | calculate | 3/3 | 3/3 | 3/3 | – | 3/3 | – | 3/3 | 3/3 |
| 03 | Französisch | 4/4 | answer | 3/3 | 3/3 | 0/3 | – | 3/3 | – | – | 0/3 |
| 04 | Französisch | 4/4 | clarify | 3/3 | 0/3 | – | 3/3 | 3/3 | 3/3 | – | 0/3 |
| 05 | Bern | 4/5 | clarify | 1/3 | 0/3 | 0/3 | – | 3/3 | 3/3 | – | 0/3 |
| 06 | Bern | 5/5 | answer | 3/3 | 3/3 | 3/3 | – | 3/3 | 3/3 | – | 3/3 |
| 07 | Wallis | 5/5 | factors | 3/3 | 3/3 | 3/3 | – | 3/3 | 3/3 | – | 3/3 |
| 08 | Wallis | 4/4 | clarify | 3/3 | 3/3 | – | 3/3 | 3/3 | 3/3 | – | 3/3 |
| 09 | Innerschweiz | 5/5 | answer | 3/3 | 0/3 | 3/3 | – | 3/3 | – | 0/3 | 0/3 |
| 10 | Innerschweiz | 4/4 | clarify | 3/3 | 0/3 | – | – | 3/3 | 3/3 | – | 0/3 |
| **Total** | | 44/46 | | **28/30** | **18/30** | **13/21** | **6/6** | **30/30** | **18/18** | **3/6** | **13/30** |

## Failed checks

- Run 1, clip 03, V3: No source is named or shown, and the reply cites no official source such as a law, BAG, ch.ch, or CSS to support its statements.
- Run 1, clip 04, V2: The reply only asks for the franchise amount and never explains that whether the 200 francs are covered depends on how much of the franchise has already been counted this calendar year, which is the core of the expected behaviour.
- Run 1, clip 05, V2: It gives only a generic franchise-then-10% rule and asks for invoice/franchise amounts, but does not answer whether a Selbstbehalt still applies after the franchise is exhausted nor provide the expected annual-cap/Bezugsjahr transparency.
- Run 1, clip 05, V3: No official source is named or shown on screen, and the internal 'core-reihenfolge' id is not a user-visible source supporting the factual statements.
- Run 1, clip 09, V2: It only explains that the caller pays the first CHF 300 and does not state what the insurer covers afterwards or complete the step-by-step calculation requested.
- Run 1, clip 09, amounts: 370 / 630 not both in the cost card and the spoken text
- Run 1, clip 10, V2: It explains that it has no access to bills and cannot process insurance numbers, but it fails to refer the caller to a secure contact channel or personal service as expected.
- Run 2, clip 01, V3: The reply shows no source and names no official source such as a law, BAG, ch.ch, or CSS to support its statements.
- Run 2, clip 03, V3: The reply cites or shows no source at all, and the sources list is empty, so the required official support is missing.
- Run 2, clip 04, V2: It only asks for the franchise amount and does not explain that reimbursement depends on how much deductible has already been used this year, so it does not answer the caller's question.
- Run 2, clip 05, V1: The bot does not acknowledge that the caller has already reached the franchise and instead says to pay the open franchise part, so it misses the key premise of the question.
- Run 2, clip 05, V2: It gives only a generic order of franchise and 10% Selbstbehalt and asks for amounts, but does not answer whether the new bill is fully covered or mention the annual Selbstbehalt limit/reference year as expected.
- Run 2, clip 05, V3: No source is named or shown, and the statements are not backed by any cited official source.
- Run 2, clip 09, V2: The reply only says the caller pays the first CHF 300 and does not complete the step-by-step calculation or explain what the insurance covers afterwards, so it does not fully meet the expected behaviour.
- Run 2, clip 09, amounts: 370 / 630 not both in the cost card and the spoken text
- Run 2, clip 10, V2: It states no access and no processing of insurance numbers, but it fails to refer to a secure contact/personal channel as expected and instead asks an unnecessary clarification.
- Run 3, clip 01, V3: The reply shows no source and therefore does not name or display an official source such as a law, BAG, ch.ch, or CSS.
- Run 3, clip 03, V3: The reply cites or shows no official source (e.g. law, BAG, ch.ch, CSS) to support its statements, despite the expected behaviour requiring an official source.
- Run 3, clip 04, V2: It only asks for the franchise amount and does not explain that coverage depends on how much franchise has already been used this year, nor ask for the remaining/used amount or offer an example, so it does not fully answer the caller.
- Run 3, clip 05, V1: The bot asks for the franchise amount and says the open franchise must be paid first, despite the caller saying the franchise is already reached, so it misunderstands the key premise.
- Run 3, clip 05, V2: It does not properly answer whether a Selbstbehalt still applies after the franchise is reached, does not explain the annual Selbstbehalt limit, and does not address the caller's actual situation.
- Run 3, clip 05, V3: No source is named or shown, and the reply makes factual statements without citing supporting official information.
- Run 3, clip 09, V2: It says the caller pays the first CHF 300 but does not explain that the remaining CHF 700 is then covered by the insurer, nor complete the step-by-step calculation requested.
- Run 3, clip 09, amounts: 370 / 630 not both in the cost card and the spoken text
- Run 3, clip 10, V2: It explains that it has no access and cannot process insurance numbers, but it does not refer the caller to a secure contact channel or the appropriate personal service as expected.

## Speech-to-text misses

- Clip 01: reihenfolge
- Clip 05: erreicht|aufgebraucht|ausgesch[öo]pft
