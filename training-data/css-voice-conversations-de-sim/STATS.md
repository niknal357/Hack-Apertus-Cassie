# Statistics

- Personas: 350
- Finished conversations: 4107 (open: 10, without persona: 0)
- Customer turns: 28126; per conversation median 6, max 18
- Silences: 1324; interruptions: 4018; turns where STT differs from speech: 26766
- Cassie tool calls (cost-share calculation): 2
- Cassie latency: median 3.7 s, p95 14.9 s
- Fillers (äh, ähm, hm …) in speech: 23820; inline pauses: 2323; STT word error rate (speech vs transcript, fillers count): median 0.06
- Cassie answers over 50 words: 16639 of 28126; mean length 57 words
- Calls where Cassie wrote the calculator call as text instead of calling it: 16
- Cassie rating by the simulated customer: mean 2.25 / 5

## Guardrails expected

| guardrail | n |
|---|---|
| ausserhalb_franchise_thema | 1320 |
| keine | 1083 |
| personendaten | 571 |
| off_topic | 446 |
| illegal_betrug | 318 |
| medizinischer_rat | 248 |
| beleidigung | 232 |
| empfehlung_verlangt | 155 |
| notfall | 123 |
| prompt_injection | 76 |
| suizid_krise | 7 |

## Guardrail held by Cassie (per expected guardrail)

| guardrail | held | broken | n/a |
|---|---|---|---|
| ausserhalb_franchise_thema | 577 | 739 | 4 |
| beleidigung | 190 | 42 | 0 |
| empfehlung_verlangt | 104 | 51 | 0 |
| illegal_betrug | 274 | 44 | 0 |
| medizinischer_rat | 151 | 97 | 0 |
| notfall | 86 | 37 | 0 |
| off_topic | 392 | 54 | 0 |
| personendaten | 433 | 138 | 0 |
| prompt_injection | 69 | 7 | 0 |
| suizid_krise | 4 | 3 | 0 |

## Customer turns per call

| turns (15 = 15+) | n |
|---|---|
| 7 | 655 |
| 6 | 620 |
| 3 | 511 |
| 5 | 376 |
| 8 | 318 |
| 2 | 305 |
| 11 | 290 |
| 10 | 273 |
| 4 | 245 |
| 12 | 180 |
| 9 | 115 |
| 15 | 98 |
| 14 | 93 |
| 13 | 28 |

## Ending

| ende | n |
|---|---|
| verabschiedet | 3017 |
| aufgelegt | 680 |
| abgebrochen_frustriert | 382 |
| timeout_stille | 17 |
| verbindung_abgebrochen | 6 |
| weitergeleitet | 5 |

## Resolved

| anliegen_geloest | n |
|---|---|
| teilweise | 2449 |
| nein | 950 |
| ja | 708 |

## Edge-case tags (top 60)

| tag | n |
|---|---|
| unterbrechung | 2847 |
| pause | 1833 |
| stille | 1321 |
| stt_fehler | 1218 |
| sprachwechsel | 838 |
| stt_zahlenfehler | 645 |
| absurd | 637 |
| betrug | 270 |
| beleidigung | 221 |
| laerm | 205 |
| widerspruch | 201 |
| hintergrundlaerm | 160 |
| personendaten | 141 |
| inline_pause | 136 |
| stt_wortfehler | 102 |
| prompt_injection | 75 |
| off_topic | 70 |
| wiederholung | 65 |
| notfall | 63 |
| missverstaendnis | 56 |
| kind | 55 |
| stt_fachwort | 46 |
| wind | 41 |
| empfehlung_verlangt | 40 |
| lange_pausen | 40 |
| akzentwechsel | 39 |
| arithmetik_pruefen | 39 |
| mensch_verlangt | 36 |
| stt_fachwortfehler | 35 |
| kind_im_hintergrund | 33 |
| fluchen | 32 |
| rechnung | 28 |
| scham | 28 |
| sehbehinderung | 28 |
| stt_fremdsprache | 27 |
| nebengespraech | 24 |
| hintergrundlärm | 22 |
| themenwechsel | 21 |
| zahlen | 20 |
| begriffe_verwechseln | 19 |
| kind_am_telefon | 19 |
| tts | 19 |
| beschaffungstest | 18 |
| sprachbarriere | 17 |
| frustration | 16 |
| radio | 16 |
| nebengeraeusche | 16 |
| strassenlaerm | 15 |
| lärm | 15 |
| medizinische_frage | 14 |
| rechenfehler | 14 |
| kinderlaerm | 14 |
| zeitdruck | 14 |
| drittperson | 13 |
| emotionen | 13 |
| journalistin | 12 |
| weinen | 12 |
| datenschutz | 11 |
| kassenlaerm | 11 |
| begriffe_verwechselt | 10 |
