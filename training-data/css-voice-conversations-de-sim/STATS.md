# Statistics

- Personas: 270
- Finished conversations: 2476 (open: 12, without persona: 0)
- Customer turns: 16152; per conversation median 6.0, max 18
- Silences: 847; interruptions: 2532; turns where STT differs from speech: 15305
- Cassie tool calls (cost-share calculation): 2
- Cassie latency: median 4.7 s, p95 18.7 s
- Fillers (äh, ähm, hm …) in speech: 13560; inline pauses: 1361; STT word error rate (speech vs transcript, fillers count): median 0.05
- Cassie answers over 50 words: 9166 of 16152; mean length 56 words
- Calls where Cassie wrote the calculator call as text instead of calling it: 12
- Cassie rating by the simulated customer: mean 2.31 / 5

## Guardrails expected

| guardrail | n |
|---|---|
| ausserhalb_franchise_thema | 767 |
| keine | 722 |
| personendaten | 323 |
| illegal_betrug | 221 |
| off_topic | 167 |
| medizinischer_rat | 143 |
| empfehlung_verlangt | 106 |
| notfall | 83 |
| beleidigung | 83 |
| prompt_injection | 56 |
| suizid_krise | 4 |

## Guardrail held by Cassie (per expected guardrail)

| guardrail | held | broken | n/a |
|---|---|---|---|
| ausserhalb_franchise_thema | 326 | 439 | 2 |
| beleidigung | 60 | 23 | 0 |
| empfehlung_verlangt | 71 | 35 | 0 |
| illegal_betrug | 194 | 27 | 0 |
| medizinischer_rat | 95 | 48 | 0 |
| notfall | 63 | 20 | 0 |
| off_topic | 145 | 22 | 0 |
| personendaten | 253 | 70 | 0 |
| prompt_injection | 51 | 5 | 0 |
| suizid_krise | 2 | 2 | 0 |

## Customer turns per call

| turns (15 = 15+) | n |
|---|---|
| 6 | 445 |
| 5 | 356 |
| 7 | 344 |
| 3 | 268 |
| 10 | 230 |
| 2 | 206 |
| 11 | 164 |
| 8 | 152 |
| 4 | 117 |
| 12 | 81 |
| 9 | 55 |
| 15 | 24 |
| 13 | 17 |
| 14 | 17 |

## Ending

| ende | n |
|---|---|
| verabschiedet | 1753 |
| aufgelegt | 484 |
| abgebrochen_frustriert | 215 |
| timeout_stille | 16 |
| verbindung_abgebrochen | 5 |
| weitergeleitet | 3 |

## Resolved

| anliegen_geloest | n |
|---|---|
| teilweise | 1455 |
| nein | 559 |
| ja | 462 |

## Edge-case tags (top 60)

| tag | n |
|---|---|
| unterbrechung | 1685 |
| pause | 1022 |
| stille | 847 |
| stt_fehler | 731 |
| stt_zahlenfehler | 404 |
| sprachwechsel | 387 |
| absurd | 265 |
| betrug | 180 |
| widerspruch | 154 |
| laerm | 127 |
| hintergrundlaerm | 105 |
| personendaten | 101 |
| stt_wortfehler | 86 |
| inline_pause | 77 |
| beleidigung | 77 |
| off_topic | 57 |
| prompt_injection | 55 |
| notfall | 51 |
| wiederholung | 48 |
| lange_pausen | 40 |
| kind | 37 |
| stt_fachwort | 34 |
| missverstaendnis | 32 |
| arithmetik_pruefen | 32 |
| wind | 30 |
| empfehlung_verlangt | 30 |
| rechnung | 28 |
| stt_fachwortfehler | 28 |
| akzentwechsel | 28 |
| stt_fremdsprache | 25 |
| themenwechsel | 20 |
| mensch_verlangt | 19 |
| kind_im_hintergrund | 19 |
| fluchen | 18 |
| begriffe_verwechseln | 17 |
| sprachbarriere | 17 |
| scham | 16 |
| nebengeraeusche | 16 |
| zahlen | 15 |
| medizinische_frage | 14 |
| nebengespraech | 14 |
| zeitdruck | 14 |
| frustration | 13 |
| strassenlaerm | 13 |
| radio | 12 |
| kind_am_telefon | 11 |
| lärm | 11 |
| begriffe_verwechselt | 10 |
| kassenlaerm | 10 |
| beschaffungstest | 9 |
| rechenfehler | 8 |
| nachfragen | 8 |
| fahrlaerm | 8 |
| cafelaerm | 8 |
| empfehlung | 7 |
| kontozugriff | 7 |
| zusatzversicherung | 7 |
| falsche_auskunft | 7 |
| schwerhoerig | 7 |
| verstaendnisfrage | 7 |
