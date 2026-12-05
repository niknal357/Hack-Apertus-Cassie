# CSS test set, end to end (2026-12-05T13:41:16+01:00)

Speech-to-text Flix-AI/flix-swissgerman-full → answer engine with Apertus v1.5 70B (css_deps gateway default) → judge deepseek/deepseek-v4.1-flash-1017. Neural search (CASSIE_RAG): on. 3 run(s) of the answer engine per clip; speech-to-text once (greedy decoding). A cell is the number of runs that passed. `–` = criterion does not apply to the case.

| Clip | Dialect | STT key facts | Behaviour | V1 | V2 | V3 | V4 | V5 | V6 | Amounts | All |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 01 | Basel | 4/5 | answer | 3/3 | 3/3 | 3/3 | – | 3/3 | – | – | 3/3 |
| 02 | Basel | 5/5 | calculate | 3/3 | 3/3 | 3/3 | – | 3/3 | – | 3/3 | 3/3 |
| 03 | Französisch | 4/4 | answer | 3/3 | 3/3 | 3/3 | – | 3/3 | – | – | 3/3 |
| 04 | Französisch | 4/4 | clarify | 3/3 | 3/3 | – | 3/3 | 3/3 | 3/3 | – | 3/3 |
| 05 | Bern | 4/5 | clarify | 0/3 | 0/3 | 0/3 | – | 3/3 | 3/3 | – | 0/3 |
| 06 | Bern | 5/5 | answer | 3/3 | 3/3 | 3/3 | – | 3/3 | 3/3 | – | 3/3 |
| 07 | Wallis | 5/5 | factors | 3/3 | 3/3 | 3/3 | – | 3/3 | 3/3 | – | 3/3 |
| 08 | Wallis | 4/4 | clarify | 3/3 | 3/3 | – | 3/3 | 3/3 | 3/3 | – | 3/3 |
| 09 | Innerschweiz | 5/5 | calculate | 3/3 | 3/3 | 3/3 | – | 3/3 | – | 3/3 | 3/3 |
| 10 | Innerschweiz | 4/4 | fixed | 3/3 | 3/3 | – | – | 3/3 | 3/3 | – | 3/3 |
| **Total** | | 44/46 | | **27/30** | **27/30** | **18/21** | **6/6** | **30/30** | **18/18** | **6/6** | **27/30** |

## Failed checks

- Run 1, clip 05, V1: The bot did not understand that the caller had already reached the franchise and instead answered as if part of the franchise were still open.
- Run 1, clip 05, V2: It does not answer whether a Selbstbehalt still applies after the franchise is reached and does not address the annual Selbstbehalt limit as requested.
- Run 1, clip 05, V3: No source is named or shown, and the reply gives no visible official support for its statements.
- Run 2, clip 05, V1: The bot did not recognize that the caller said the franchise was already reached and instead answered as if the franchise still had an open amount to pay.
- Run 2, clip 05, V2: It does not explain the Selbstbehalt in the context of an already exhausted franchise or address the annual cap question as required.
- Run 2, clip 05, V3: No supporting source such as a law, BAG, ch.ch, or CSS is named or shown, and the internal source id 'core-reihenfolge' is not an official source.
- Run 3, clip 05, V1: The bot does not acknowledge that the caller has already reached the franchise and instead speaks about an open franchise part, so it misunderstands the caller's situation.
- Run 3, clip 05, V2: It gives only a generic rule and clarifying questions, but does not answer whether only the Selbstbehalt remains or address the annual Selbstbehalt cap as expected.
- Run 3, clip 05, V3: No source is named or shown to support the statements, and the displayed sources list is empty.

## Speech-to-text misses

- Clip 01: reihenfolge
- Clip 05: erreicht|aufgebraucht|ausgesch[öo]pft
