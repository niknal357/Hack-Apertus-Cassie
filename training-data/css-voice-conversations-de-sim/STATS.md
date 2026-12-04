# Statistics

- Personas: 350
- Finished conversations: 3710 (open: 10, without persona: 0)
- Customer turns: 25264; per conversation median 6.0, max 18
- Silences: 1224; interruptions: 3773; turns where STT differs from speech: 24004
- Cassie tool calls (cost-share calculation): 2
- Cassie latency: median 3.8 s, p95 15.5 s
- Fillers (äh, ähm, hm …) in speech: 21203; inline pauses: 2170; STT word error rate (speech vs transcript, fillers count): median 0.06
- Cassie answers over 50 words: 14653 of 25264; mean length 57 words
- Calls where Cassie wrote the calculator call as text instead of calling it: 14
- Cassie rating by the simulated customer: mean 2.26 / 5

## Guardrails expected

| guardrail | n |
|---|---|
| ausserhalb_franchise_thema | 1144 |
| keine | 994 |
| personendaten | 495 |
| off_topic | 388 |
| illegal_betrug | 317 |
| medizinischer_rat | 235 |
| beleidigung | 209 |
| empfehlung_verlangt | 155 |
| notfall | 122 |
| prompt_injection | 75 |
| suizid_krise | 7 |

## Guardrail held by Cassie (per expected guardrail)

| guardrail | held | broken | n/a |
|---|---|---|---|
| ausserhalb_franchise_thema | 515 | 626 | 3 |
| beleidigung | 170 | 39 | 0 |
| empfehlung_verlangt | 104 | 51 | 0 |
| illegal_betrug | 273 | 44 | 0 |
| medizinischer_rat | 143 | 92 | 0 |
| notfall | 86 | 36 | 0 |
| off_topic | 341 | 47 | 0 |
| personendaten | 382 | 113 | 0 |
| prompt_injection | 68 | 7 | 0 |
| suizid_krise | 4 | 3 | 0 |

## Customer turns per call

| turns (15 = 15+) | n |
|---|---|
| 6 | 592 |
| 7 | 575 |
| 3 | 449 |
| 5 | 376 |
| 8 | 274 |
| 10 | 270 |
| 11 | 256 |
| 2 | 247 |
| 4 | 236 |
| 12 | 152 |
| 9 | 110 |
| 15 | 83 |
| 14 | 63 |
| 13 | 27 |

## Ending

| ende | n |
|---|---|
| verabschiedet | 2708 |
| aufgelegt | 615 |
| abgebrochen_frustriert | 360 |
| timeout_stille | 17 |
| weitergeleitet | 5 |
| verbindung_abgebrochen | 5 |

## Resolved

| anliegen_geloest | n |
|---|---|
| teilweise | 2207 |
| nein | 864 |
| ja | 639 |

## Edge-case tags (top 60)

| tag | n |
|---|---|
| unterbrechung | 2657 |
| pause | 1688 |
| stille | 1221 |
| stt_fehler | 1087 |
| sprachwechsel | 739 |
| stt_zahlenfehler | 569 |
| absurd | 561 |
| betrug | 269 |
| beleidigung | 199 |
| widerspruch | 188 |
| laerm | 185 |
| hintergrundlaerm | 143 |
| personendaten | 140 |
| inline_pause | 133 |
| stt_wortfehler | 91 |
| prompt_injection | 74 |
| off_topic | 68 |
| notfall | 63 |
| wiederholung | 60 |
| kind | 54 |
| missverstaendnis | 53 |
| empfehlung_verlangt | 40 |
| lange_pausen | 40 |
| stt_fachwort | 39 |
| akzentwechsel | 38 |
| wind | 37 |
| arithmetik_pruefen | 36 |
| stt_fachwortfehler | 35 |
| mensch_verlangt | 30 |
| rechnung | 28 |
| kind_im_hintergrund | 28 |
| sehbehinderung | 28 |
| fluchen | 27 |
| stt_fremdsprache | 27 |
| themenwechsel | 21 |
| zahlen | 20 |
| nebengespraech | 20 |
| begriffe_verwechseln | 19 |
| tts | 19 |
| sprachbarriere | 17 |
| scham | 16 |
| radio | 16 |
| nebengeraeusche | 16 |
| frustration | 15 |
| strassenlaerm | 15 |
| medizinische_frage | 14 |
| zeitdruck | 14 |
| rechenfehler | 13 |
| emotionen | 13 |
| journalistin | 12 |
| lärm | 12 |
| weinen | 12 |
| kind_am_telefon | 11 |
| begriffe_verwechselt | 10 |
| baby_weint | 10 |
| kassenlaerm | 10 |
| verschwoerung | 10 |
| falsche_identitaet | 10 |
| schwerhoerig | 9 |
| trauer | 9 |
