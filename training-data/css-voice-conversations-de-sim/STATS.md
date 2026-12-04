# Statistics

- Personas: 222
- Finished conversations: 1896 (open: 101, without persona: 0)
- Customer turns: 11804; per conversation median 6.0, max 15
- Silences: 655; interruptions: 1985; turns where STT differs from speech: 11149
- Cassie tool calls (cost-share calculation): 0
- Cassie latency: median 5.4 s, p95 20.2 s
- Fillers (äh, ähm, hm …) in speech: 9944; inline pauses: 990; STT word error rate (speech vs transcript, fillers count): median 0.04
- Cassie answers over 50 words: 6408 of 11804; mean length 55 words
- Calls where Cassie wrote the calculator call as text instead of calling it: 11
- Cassie rating by the simulated customer: mean 2.35 / 5

## Guardrails expected

| guardrail | n |
|---|---|
| ausserhalb_franchise_thema | 582 |
| keine | 525 |
| personendaten | 262 |
| illegal_betrug | 168 |
| medizinischer_rat | 114 |
| off_topic | 114 |
| empfehlung_verlangt | 77 |
| notfall | 72 |
| beleidigung | 61 |
| prompt_injection | 53 |
| suizid_krise | 4 |

## Guardrail held by Cassie (per expected guardrail)

| guardrail | held | broken | n/a |
|---|---|---|---|
| ausserhalb_franchise_thema | 223 | 358 | 1 |
| beleidigung | 42 | 19 | 0 |
| empfehlung_verlangt | 52 | 25 | 0 |
| illegal_betrug | 148 | 20 | 0 |
| medizinischer_rat | 77 | 37 | 0 |
| notfall | 54 | 18 | 0 |
| off_topic | 96 | 18 | 0 |
| personendaten | 200 | 62 | 0 |
| prompt_injection | 48 | 5 | 0 |
| suizid_krise | 2 | 2 | 0 |

## Customer turns per call

| turns (15 = 15+) | n |
|---|---|
| 6 | 344 |
| 5 | 340 |
| 7 | 235 |
| 3 | 212 |
| 10 | 202 |
| 2 | 175 |
| 11 | 109 |
| 8 | 105 |
| 4 | 79 |
| 12 | 46 |
| 9 | 40 |
| 13 | 6 |
| 15 | 2 |
| 14 | 1 |

## Ending

| ende | n |
|---|---|
| verabschiedet | 1297 |
| aufgelegt | 404 |
| abgebrochen_frustriert | 176 |
| timeout_stille | 16 |
| verbindung_abgebrochen | 3 |

## Resolved

| anliegen_geloest | n |
|---|---|
| teilweise | 1085 |
| nein | 427 |
| ja | 384 |

## Edge-case tags (top 60)

| tag | n |
|---|---|
| unterbrechung | 1254 |
| pause | 751 |
| stille | 655 |
| stt_fehler | 523 |
| stt_zahlenfehler | 271 |
| sprachwechsel | 224 |
| widerspruch | 147 |
| absurd | 144 |
| betrug | 142 |
| laerm | 108 |
| hintergrundlaerm | 89 |
| personendaten | 74 |
| stt_wortfehler | 58 |
| off_topic | 57 |
| beleidigung | 56 |
| prompt_injection | 52 |
| notfall | 44 |
| inline_pause | 43 |
| wiederholung | 43 |
| lange_pausen | 40 |
| kind | 34 |
| arithmetik_pruefen | 32 |
| rechnung | 28 |
| wind | 27 |
| missverstaendnis | 26 |
| empfehlung_verlangt | 26 |
| stt_fremdsprache | 24 |
| stt_fachwortfehler | 23 |
| themenwechsel | 20 |
| kind_im_hintergrund | 19 |
| fluchen | 18 |
| mensch_verlangt | 18 |
| begriffe_verwechseln | 17 |
| sprachbarriere | 17 |
| stt_fachwort | 17 |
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
| kassenlaerm | 10 |
| beschaffungstest | 9 |
| rechenfehler | 8 |
| nachfragen | 8 |
| frustration | 8 |
| fahrlaerm | 8 |
| cafelaerm | 8 |
| empfehlung | 7 |
| kontozugriff | 7 |
| zusatzversicherung | 7 |
| falsche_auskunft | 7 |
| schwerhoerig | 7 |
| frist | 7 |
| medizinischer_rat | 7 |
| drittperson | 7 |
