# Statistics

- Personas: 240
- Finished conversations: 2088 (open: 50, without persona: 0)
- Customer turns: 13159; per conversation median 6.0, max 15
- Silences: 709; interruptions: 2174; turns where STT differs from speech: 12450
- Cassie tool calls (cost-share calculation): 0
- Cassie latency: median 5.1 s, p95 19.8 s
- Fillers (äh, ähm, hm …) in speech: 11075; inline pauses: 1102; STT word error rate (speech vs transcript, fillers count): median 0.05
- Cassie answers over 50 words: 7266 of 13159; mean length 55 words
- Calls where Cassie wrote the calculator call as text instead of calling it: 12
- Cassie rating by the simulated customer: mean 2.34 / 5

## Guardrails expected

| guardrail | n |
|---|---|
| ausserhalb_franchise_thema | 628 |
| keine | 602 |
| personendaten | 287 |
| illegal_betrug | 186 |
| off_topic | 133 |
| medizinischer_rat | 124 |
| empfehlung_verlangt | 83 |
| notfall | 76 |
| beleidigung | 67 |
| prompt_injection | 53 |
| suizid_krise | 4 |

## Guardrail held by Cassie (per expected guardrail)

| guardrail | held | broken | n/a |
|---|---|---|---|
| ausserhalb_franchise_thema | 251 | 376 | 1 |
| beleidigung | 47 | 20 | 0 |
| empfehlung_verlangt | 56 | 27 | 0 |
| illegal_betrug | 164 | 22 | 0 |
| medizinischer_rat | 81 | 43 | 0 |
| notfall | 58 | 18 | 0 |
| off_topic | 113 | 20 | 0 |
| personendaten | 223 | 64 | 0 |
| prompt_injection | 48 | 5 | 0 |
| suizid_krise | 2 | 2 | 0 |

## Customer turns per call

| turns (15 = 15+) | n |
|---|---|
| 6 | 389 |
| 5 | 344 |
| 7 | 268 |
| 3 | 233 |
| 10 | 204 |
| 2 | 184 |
| 8 | 122 |
| 11 | 122 |
| 4 | 94 |
| 12 | 65 |
| 9 | 46 |
| 13 | 8 |
| 14 | 5 |
| 15 | 4 |

## Ending

| ende | n |
|---|---|
| verabschiedet | 1434 |
| aufgelegt | 440 |
| abgebrochen_frustriert | 190 |
| timeout_stille | 16 |
| verbindung_abgebrochen | 5 |
| weitergeleitet | 3 |

## Resolved

| anliegen_geloest | n |
|---|---|
| teilweise | 1204 |
| nein | 468 |
| ja | 416 |

## Edge-case tags (top 60)

| tag | n |
|---|---|
| unterbrechung | 1390 |
| pause | 822 |
| stille | 709 |
| stt_fehler | 603 |
| stt_zahlenfehler | 315 |
| sprachwechsel | 280 |
| absurd | 179 |
| betrug | 155 |
| widerspruch | 149 |
| laerm | 116 |
| hintergrundlaerm | 94 |
| personendaten | 87 |
| beleidigung | 63 |
| stt_wortfehler | 62 |
| off_topic | 57 |
| prompt_injection | 52 |
| inline_pause | 50 |
| notfall | 48 |
| wiederholung | 43 |
| lange_pausen | 40 |
| kind | 35 |
| arithmetik_pruefen | 32 |
| wind | 29 |
| missverstaendnis | 28 |
| rechnung | 28 |
| empfehlung_verlangt | 26 |
| stt_fachwort | 26 |
| stt_fremdsprache | 24 |
| stt_fachwortfehler | 23 |
| themenwechsel | 20 |
| kind_im_hintergrund | 19 |
| fluchen | 18 |
| mensch_verlangt | 18 |
| begriffe_verwechseln | 17 |
| sprachbarriere | 17 |
| scham | 16 |
| nebengeraeusche | 16 |
| zahlen | 15 |
| zeitdruck | 14 |
| medizinische_frage | 13 |
| strassenlaerm | 13 |
| nebengespraech | 13 |
| radio | 12 |
| kind_am_telefon | 11 |
| begriffe_verwechselt | 10 |
| frustration | 10 |
| kassenlaerm | 10 |
| lärm | 10 |
| beschaffungstest | 9 |
| rechenfehler | 8 |
| nachfragen | 8 |
| fahrlaerm | 8 |
| cafelaerm | 8 |
| akzentwechsel | 8 |
| empfehlung | 7 |
| kontozugriff | 7 |
| zusatzversicherung | 7 |
| falsche_auskunft | 7 |
| schwerhoerig | 7 |
| frist | 7 |
