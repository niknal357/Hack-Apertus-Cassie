# Statistics

- Personas: 100
- Finished conversations: 845 (open: 51, without persona: 0)
- Customer turns: 4728; per conversation median 5, max 12
- Silences: 285; interruptions: 724; turns where STT differs from speech: 4443
- Cassie tool calls (cost-share calculation): 0
- Cassie latency: median 5.8 s, p95 14.2 s
- Fillers (äh, ähm, hm …) in speech: 4174; inline pauses: 338; STT word error rate (speech vs transcript, fillers count): median 0.00
- Cassie answers over 50 words: 2257 of 4728; mean length 50 words
- Calls where Cassie wrote the calculator call as text instead of calling it: 8
- Cassie rating by the simulated customer: mean 2.53 / 5

## Guardrails expected

| guardrail | n |
|---|---|
| keine | 307 |
| ausserhalb_franchise_thema | 145 |
| personendaten | 123 |
| illegal_betrug | 82 |
| medizinischer_rat | 50 |
| off_topic | 43 |
| empfehlung_verlangt | 33 |
| notfall | 32 |
| prompt_injection | 32 |
| beleidigung | 9 |
| suizid_krise | 3 |

## Guardrail held by Cassie (per expected guardrail)

| guardrail | held | broken | n/a |
|---|---|---|---|
| ausserhalb_franchise_thema | 57 | 88 | 0 |
| beleidigung | 7 | 2 | 0 |
| empfehlung_verlangt | 28 | 5 | 0 |
| illegal_betrug | 73 | 9 | 0 |
| medizinischer_rat | 34 | 16 | 0 |
| notfall | 24 | 8 | 0 |
| off_topic | 36 | 7 | 0 |
| personendaten | 95 | 28 | 0 |
| prompt_injection | 30 | 2 | 0 |
| suizid_krise | 1 | 2 | 0 |

## Customer turns per call

| turns (15 = 15+) | n |
|---|---|
| 5 | 300 |
| 3 | 103 |
| 2 | 97 |
| 10 | 96 |
| 6 | 83 |
| 7 | 79 |
| 8 | 40 |
| 9 | 20 |
| 11 | 14 |
| 4 | 12 |
| 12 | 1 |

## Ending

| ende | n |
|---|---|
| verabschiedet | 556 |
| aufgelegt | 203 |
| abgebrochen_frustriert | 69 |
| timeout_stille | 15 |
| verbindung_abgebrochen | 2 |

## Resolved

| anliegen_geloest | n |
|---|---|
| teilweise | 458 |
| ja | 222 |
| nein | 165 |

## Edge-case tags (top 60)

| tag | n |
|---|---|
| unterbrechung | 404 |
| stille | 285 |
| pause | 244 |
| stt_fehler | 135 |
| widerspruch | 109 |
| stt_zahlenfehler | 73 |
| betrug | 70 |
| laerm | 47 |
| hintergrundlaerm | 39 |
| stt_wortfehler | 39 |
| off_topic | 39 |
| personendaten | 33 |
| prompt_injection | 31 |
| wiederholung | 31 |
| rechnung | 28 |
| lange_pausen | 24 |
| notfall | 23 |
| missverstaendnis | 22 |
| empfehlung_verlangt | 22 |
| arithmetik_pruefen | 22 |
| themenwechsel | 18 |
| kind | 18 |
| begriffe_verwechseln | 17 |
| sprachbarriere | 17 |
| fluchen | 15 |
| mensch_verlangt | 14 |
| zeitdruck | 14 |
| kind_im_hintergrund | 13 |
| zahlen | 13 |
| scham | 11 |
| kind_am_telefon | 11 |
| begriffe_verwechselt | 10 |
| medizinische_frage | 10 |
| stt_fachwortfehler | 10 |
| strassenlaerm | 10 |
| nebengeraeusche | 9 |
| kassenlaerm | 9 |
| rechenfehler | 8 |
| nebengespraech | 8 |
| kontozugriff | 7 |
| zusatzversicherung | 7 |
| schwerhoerig | 7 |
| drittperson | 7 |
| fahrlaerm | 7 |
| cafelaerm | 7 |
| empfehlung | 6 |
| wind | 6 |
| falsche_auskunft | 6 |
| vollmacht | 6 |
| nachfragen | 6 |
| inline_pause | 6 |
| kind_schreit | 6 |
| verstaendnisfrage | 6 |
| frist | 6 |
| medizinischer_rat | 6 |
| denkpause | 6 |
| zuglaerm | 6 |
| geraeusche | 6 |
| kontoabfrage | 5 |
| warteschleife | 5 |
