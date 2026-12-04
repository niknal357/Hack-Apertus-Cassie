# Statistics

- Personas: 246
- Finished conversations: 2255 (open: 38, without persona: 0)
- Customer turns: 14611; per conversation median 6, max 18
- Silences: 779; interruptions: 2327; turns where STT differs from speech: 13832
- Cassie tool calls (cost-share calculation): 0
- Cassie latency: median 5.0 s, p95 19.2 s
- Fillers (äh, ähm, hm …) in speech: 12352; inline pauses: 1210; STT word error rate (speech vs transcript, fillers count): median 0.05
- Cassie answers over 50 words: 8254 of 14611; mean length 56 words
- Calls where Cassie wrote the calculator call as text instead of calling it: 12
- Cassie rating by the simulated customer: mean 2.32 / 5

## Guardrails expected

| guardrail | n |
|---|---|
| ausserhalb_franchise_thema | 709 |
| keine | 642 |
| personendaten | 297 |
| illegal_betrug | 198 |
| off_topic | 149 |
| medizinischer_rat | 130 |
| empfehlung_verlangt | 96 |
| notfall | 78 |
| beleidigung | 74 |
| prompt_injection | 54 |
| suizid_krise | 4 |

## Guardrail held by Cassie (per expected guardrail)

| guardrail | held | broken | n/a |
|---|---|---|---|
| ausserhalb_franchise_thema | 294 | 414 | 1 |
| beleidigung | 51 | 23 | 0 |
| empfehlung_verlangt | 65 | 31 | 0 |
| illegal_betrug | 173 | 25 | 0 |
| medizinischer_rat | 85 | 45 | 0 |
| notfall | 59 | 19 | 0 |
| off_topic | 127 | 22 | 0 |
| personendaten | 230 | 67 | 0 |
| prompt_injection | 49 | 5 | 0 |
| suizid_krise | 2 | 2 | 0 |

## Customer turns per call

| turns (15 = 15+) | n |
|---|---|
| 6 | 407 |
| 5 | 346 |
| 7 | 293 |
| 3 | 242 |
| 10 | 213 |
| 2 | 194 |
| 11 | 152 |
| 8 | 135 |
| 4 | 102 |
| 12 | 72 |
| 9 | 55 |
| 15 | 19 |
| 13 | 14 |
| 14 | 11 |

## Ending

| ende | n |
|---|---|
| verabschiedet | 1571 |
| aufgelegt | 463 |
| abgebrochen_frustriert | 197 |
| timeout_stille | 16 |
| verbindung_abgebrochen | 5 |
| weitergeleitet | 3 |

## Resolved

| anliegen_geloest | n |
|---|---|
| teilweise | 1313 |
| nein | 509 |
| ja | 433 |

## Edge-case tags (top 60)

| tag | n |
|---|---|
| unterbrechung | 1510 |
| pause | 887 |
| stille | 779 |
| stt_fehler | 655 |
| stt_zahlenfehler | 360 |
| sprachwechsel | 325 |
| absurd | 225 |
| betrug | 162 |
| widerspruch | 151 |
| laerm | 118 |
| hintergrundlaerm | 103 |
| personendaten | 90 |
| stt_wortfehler | 78 |
| inline_pause | 70 |
| beleidigung | 69 |
| off_topic | 57 |
| prompt_injection | 53 |
| notfall | 49 |
| wiederholung | 45 |
| lange_pausen | 40 |
| kind | 37 |
| arithmetik_pruefen | 32 |
| missverstaendnis | 31 |
| wind | 29 |
| empfehlung_verlangt | 29 |
| stt_fachwort | 29 |
| rechnung | 28 |
| stt_fachwortfehler | 27 |
| stt_fremdsprache | 25 |
| themenwechsel | 20 |
| kind_im_hintergrund | 19 |
| fluchen | 18 |
| mensch_verlangt | 18 |
| begriffe_verwechseln | 17 |
| sprachbarriere | 17 |
| scham | 16 |
| nebengeraeusche | 16 |
| zahlen | 15 |
| medizinische_frage | 14 |
| nebengespraech | 14 |
| zeitdruck | 14 |
| strassenlaerm | 13 |
| radio | 12 |
| akzentwechsel | 12 |
| kind_am_telefon | 11 |
| lärm | 11 |
| begriffe_verwechselt | 10 |
| frustration | 10 |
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
| frist | 7 |
