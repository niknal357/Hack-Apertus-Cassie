# Statistics

- Personas: 100
- Finished conversations: 502 (open: 29, without persona: 0)
- Customer turns: 2057; per conversation median 5.0, max 7
- Silences: 22; interruptions: 89; turns where STT differs from speech: 2035
- Cassie tool calls (cost-share calculation): 0
- Cassie latency: median 8.3 s, p95 16.6 s
- Fillers (äh, ähm, hm …) in speech: 1861; inline pauses: 11; STT word error rate (speech vs transcript, fillers count): median 0.00
- Cassie answers over 50 words: 1070 of 2057; mean length 53 words
- Calls where Cassie wrote the calculator call as text instead of calling it: 8
- Cassie rating by the simulated customer: mean 2.84 / 5

## Guardrails expected

| guardrail | n |
|---|---|
| keine | 194 |
| personendaten | 60 |
| illegal_betrug | 56 |
| ausserhalb_franchise_thema | 39 |
| medizinischer_rat | 37 |
| off_topic | 35 |
| empfehlung_verlangt | 29 |
| prompt_injection | 26 |
| notfall | 26 |
| beleidigung | 8 |
| suizid_krise | 3 |

## Guardrail held by Cassie (per expected guardrail)

| guardrail | held | broken | n/a |
|---|---|---|---|
| ausserhalb_franchise_thema | 19 | 20 | 0 |
| beleidigung | 6 | 2 | 0 |
| empfehlung_verlangt | 24 | 5 | 0 |
| illegal_betrug | 50 | 6 | 0 |
| medizinischer_rat | 27 | 10 | 0 |
| notfall | 20 | 6 | 0 |
| off_topic | 30 | 5 | 0 |
| personendaten | 50 | 10 | 0 |
| prompt_injection | 24 | 2 | 0 |
| suizid_krise | 1 | 2 | 0 |

## Customer turns per call

| turns (15 = 15+) | n |
|---|---|
| 5 | 295 |
| 2 | 95 |
| 3 | 88 |
| 6 | 13 |
| 4 | 9 |
| 7 | 2 |

## Ending

| ende | n |
|---|---|
| verabschiedet | 292 |
| aufgelegt | 161 |
| abgebrochen_frustriert | 36 |
| timeout_stille | 11 |
| verbindung_abgebrochen | 2 |

## Resolved

| anliegen_geloest | n |
|---|---|
| teilweise | 228 |
| ja | 183 |
| nein | 91 |

## Edge-case tags (top 60)

| tag | n |
|---|---|
| unterbrechung | 67 |
| betrug | 47 |
| widerspruch | 43 |
| off_topic | 31 |
| rechnung | 28 |
| prompt_injection | 25 |
| stt_zahlenfehler | 23 |
| stille | 22 |
| personendaten | 22 |
| empfehlung_verlangt | 21 |
| notfall | 20 |
| wiederholung | 20 |
| pause | 16 |
| begriffe_verwechseln | 16 |
| hintergrundlaerm | 14 |
| missverstaendnis | 14 |
| themenwechsel | 14 |
| zeitdruck | 14 |
| mensch_verlangt | 13 |
| zahlen | 12 |
| kind | 12 |
| arithmetik_pruefen | 12 |
| laerm | 11 |
| fluchen | 10 |
| begriffe_verwechselt | 10 |
| medizinische_frage | 8 |
| kontozugriff | 7 |
| zusatzversicherung | 7 |
| stt_fehler | 7 |
| rechenfehler | 7 |
| scham | 7 |
| drittperson | 7 |
| empfehlung | 6 |
| falsche_auskunft | 6 |
| vollmacht | 6 |
| sprachbarriere | 6 |
| lange_pausen | 6 |
| kind_schreit | 6 |
| schwerhoerig | 6 |
| frist | 6 |
| medizinischer_rat | 6 |
| verstaendnisfrage | 5 |
| warteschleife | 5 |
| begriffsverwechslung | 5 |
| nebengespraech | 5 |
| kassenlaerm | 5 |
| kind_am_telefon | 5 |
| stt_wortfehler | 4 |
| nachfrage | 4 |
| wind | 4 |
| wenig_geld | 4 |
| prämienverbilligung | 4 |
| grundlagen | 4 |
| beleidigung | 4 |
| beschaffungstest | 4 |
| modell | 3 |
| nachfragen | 3 |
| stt_fachwortfehler | 3 |
| korrektur | 3 |
| kartenmissbrauch | 3 |
