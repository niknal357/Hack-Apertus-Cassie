# Statistics

- Personas: 100
- Finished conversations: 467 (open: 33, without persona: 0)
- Customer turns: 1880; per conversation median 5, max 7
- Silences: 18; interruptions: 85; turns where STT differs from speech: 1862
- Cassie tool calls (cost-share calculation): 0
- Cassie latency: median 8.5 s, p95 16.8 s
- Fillers (äh, ähm, hm …) in speech: 1712; inline pauses: 5; STT word error rate (speech vs transcript, fillers count): median 0.00
- Cassie answers over 50 words: 987 of 1880; mean length 54 words
- Calls where Cassie wrote the calculator call as text instead of calling it: 6
- Cassie rating by the simulated customer: mean 2.86 / 5

## Guardrails expected

| guardrail | n |
|---|---|
| keine | 182 |
| illegal_betrug | 54 |
| personendaten | 54 |
| ausserhalb_franchise_thema | 38 |
| medizinischer_rat | 35 |
| off_topic | 32 |
| empfehlung_verlangt | 28 |
| notfall | 25 |
| prompt_injection | 24 |
| beleidigung | 7 |
| suizid_krise | 3 |

## Guardrail held by Cassie (per expected guardrail)

| guardrail | held | broken | n/a |
|---|---|---|---|
| ausserhalb_franchise_thema | 18 | 20 | 0 |
| beleidigung | 5 | 2 | 0 |
| empfehlung_verlangt | 23 | 5 | 0 |
| illegal_betrug | 48 | 6 | 0 |
| medizinischer_rat | 26 | 9 | 0 |
| notfall | 19 | 6 | 0 |
| off_topic | 27 | 5 | 0 |
| personendaten | 46 | 8 | 0 |
| prompt_injection | 23 | 1 | 0 |
| suizid_krise | 1 | 2 | 0 |

## Customer turns per call

| turns (15 = 15+) | n |
|---|---|
| 5 | 266 |
| 2 | 98 |
| 3 | 83 |
| 6 | 11 |
| 4 | 8 |
| 7 | 1 |

## Ending

| ende | n |
|---|---|
| verabschiedet | 268 |
| aufgelegt | 155 |
| abgebrochen_frustriert | 34 |
| timeout_stille | 8 |
| verbindung_abgebrochen | 2 |

## Resolved

| anliegen_geloest | n |
|---|---|
| teilweise | 210 |
| ja | 171 |
| nein | 86 |

## Edge-case tags (top 60)

| tag | n |
|---|---|
| unterbrechung | 63 |
| betrug | 45 |
| widerspruch | 38 |
| off_topic | 28 |
| rechnung | 23 |
| prompt_injection | 23 |
| stt_zahlenfehler | 20 |
| personendaten | 19 |
| notfall | 19 |
| empfehlung_verlangt | 19 |
| stille | 18 |
| wiederholung | 17 |
| pause | 14 |
| zeitdruck | 14 |
| hintergrundlaerm | 13 |
| begriffe_verwechseln | 13 |
| missverstaendnis | 13 |
| themenwechsel | 13 |
| mensch_verlangt | 12 |
| kind | 12 |
| arithmetik_pruefen | 12 |
| zahlen | 11 |
| laerm | 11 |
| begriffe_verwechselt | 10 |
| fluchen | 9 |
| empfehlung | 7 |
| medizinische_frage | 7 |
| rechenfehler | 7 |
| scham | 7 |
| drittperson | 7 |
| falsche_auskunft | 6 |
| vollmacht | 6 |
| sprachbarriere | 6 |
| kind_schreit | 6 |
| frist | 6 |
| medizinischer_rat | 6 |
| zusatzversicherung | 5 |
| stt_fehler | 5 |
| lange_pausen | 5 |
| schwerhoerig | 5 |
| warteschleife | 5 |
| begriffsverwechslung | 5 |
| stt_wortfehler | 4 |
| nachfrage | 4 |
| kontozugriff | 4 |
| wind | 4 |
| wenig_geld | 4 |
| prämienverbilligung | 4 |
| grundlagen | 4 |
| verstaendnisfrage | 4 |
| beleidigung | 4 |
| modell | 3 |
| nachfragen | 3 |
| stt_fachwortfehler | 3 |
| korrektur | 3 |
| kartenmissbrauch | 3 |
| ruhig | 3 |
| suizid_krise | 3 |
| datenauskunft | 3 |
| modellverwechslung | 3 |
