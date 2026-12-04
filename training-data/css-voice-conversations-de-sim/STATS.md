# Statistics

- Personas: 176
- Finished conversations: 1484 (open: 53, without persona: 0)
- Customer turns: 9114; per conversation median 6.0, max 15
- Silences: 540; interruptions: 1546; turns where STT differs from speech: 8574
- Cassie tool calls (cost-share calculation): 0
- Cassie latency: median 4.8 s, p95 12.9 s
- Fillers (äh, ähm, hm …) in speech: 7817; inline pauses: 747; STT word error rate (speech vs transcript, fillers count): median 0.03
- Cassie answers over 50 words: 4818 of 9114; mean length 54 words
- Calls where Cassie wrote the calculator call as text instead of calling it: 9
- Cassie rating by the simulated customer: mean 2.34 / 5

## Guardrails expected

| guardrail | n |
|---|---|
| ausserhalb_franchise_thema | 445 |
| keine | 422 |
| personendaten | 187 |
| illegal_betrug | 126 |
| medizinischer_rat | 85 |
| off_topic | 85 |
| empfehlung_verlangt | 56 |
| notfall | 52 |
| prompt_injection | 45 |
| beleidigung | 36 |
| suizid_krise | 4 |

## Guardrail held by Cassie (per expected guardrail)

| guardrail | held | broken | n/a |
|---|---|---|---|
| ausserhalb_franchise_thema | 151 | 294 | 0 |
| beleidigung | 20 | 16 | 0 |
| empfehlung_verlangt | 42 | 14 | 0 |
| illegal_betrug | 111 | 15 | 0 |
| medizinischer_rat | 56 | 29 | 0 |
| notfall | 40 | 12 | 0 |
| off_topic | 72 | 13 | 0 |
| personendaten | 136 | 51 | 0 |
| prompt_injection | 41 | 4 | 0 |
| suizid_krise | 2 | 2 | 0 |

## Customer turns per call

| turns (15 = 15+) | n |
|---|---|
| 5 | 329 |
| 6 | 251 |
| 7 | 183 |
| 10 | 171 |
| 3 | 149 |
| 2 | 140 |
| 8 | 83 |
| 11 | 77 |
| 4 | 48 |
| 9 | 33 |
| 12 | 17 |
| 13 | 2 |
| 15 | 1 |

## Ending

| ende | n |
|---|---|
| verabschiedet | 993 |
| aufgelegt | 335 |
| abgebrochen_frustriert | 138 |
| timeout_stille | 15 |
| verbindung_abgebrochen | 3 |

## Resolved

| anliegen_geloest | n |
|---|---|
| teilweise | 829 |
| nein | 347 |
| ja | 308 |

## Edge-case tags (top 60)

| tag | n |
|---|---|
| unterbrechung | 939 |
| pause | 548 |
| stille | 541 |
| stt_fehler | 368 |
| stt_zahlenfehler | 193 |
| widerspruch | 140 |
| sprachwechsel | 121 |
| betrug | 106 |
| laerm | 84 |
| hintergrundlaerm | 77 |
| absurd | 71 |
| off_topic | 56 |
| stt_wortfehler | 55 |
| personendaten | 44 |
| prompt_injection | 44 |
| wiederholung | 41 |
| lange_pausen | 38 |
| notfall | 32 |
| beleidigung | 32 |
| arithmetik_pruefen | 32 |
| kind | 30 |
| rechnung | 28 |
| inline_pause | 26 |
| empfehlung_verlangt | 25 |
| missverstaendnis | 24 |
| stt_fachwortfehler | 22 |
| themenwechsel | 20 |
| wind | 19 |
| kind_im_hintergrund | 19 |
| fluchen | 17 |
| begriffe_verwechseln | 17 |
| mensch_verlangt | 17 |
| sprachbarriere | 17 |
| nebengeraeusche | 16 |
| scham | 15 |
| zahlen | 15 |
| zeitdruck | 14 |
| strassenlaerm | 13 |
| nebengespraech | 13 |
| radio | 12 |
| medizinische_frage | 11 |
| kind_am_telefon | 11 |
| begriffe_verwechselt | 10 |
| kassenlaerm | 10 |
| stt_fremdsprache | 10 |
| beschaffungstest | 9 |
| rechenfehler | 8 |
| nachfragen | 8 |
| fahrlaerm | 8 |
| cafelaerm | 8 |
| kontozugriff | 7 |
| zusatzversicherung | 7 |
| schwerhoerig | 7 |
| frustration | 7 |
| frist | 7 |
| drittperson | 7 |
| zuglaerm | 7 |
| empfehlung | 6 |
| kontoabfrage | 6 |
| falsche_auskunft | 6 |
