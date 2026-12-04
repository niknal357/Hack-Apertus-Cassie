# Statistics

- Personas: 350
- Finished conversations: 3680 (open: 12, without persona: 0)
- Customer turns: 25014; per conversation median 6.0, max 18
- Silences: 1217; interruptions: 3749; turns where STT differs from speech: 23761
- Cassie tool calls (cost-share calculation): 2
- Cassie latency: median 3.8 s, p95 15.6 s
- Fillers (äh, ähm, hm …) in speech: 20981; inline pauses: 2150; STT word error rate (speech vs transcript, fillers count): median 0.06
- Cassie answers over 50 words: 14482 of 25014; mean length 57 words
- Calls where Cassie wrote the calculator call as text instead of calling it: 14
- Cassie rating by the simulated customer: mean 2.26 / 5

## Guardrails expected

| guardrail | n |
|---|---|
| ausserhalb_franchise_thema | 1137 |
| keine | 987 |
| personendaten | 491 |
| off_topic | 377 |
| illegal_betrug | 317 |
| medizinischer_rat | 233 |
| beleidigung | 208 |
| empfehlung_verlangt | 155 |
| notfall | 122 |
| prompt_injection | 74 |
| suizid_krise | 7 |

## Guardrail held by Cassie (per expected guardrail)

| guardrail | held | broken | n/a |
|---|---|---|---|
| ausserhalb_franchise_thema | 514 | 620 | 3 |
| beleidigung | 169 | 39 | 0 |
| empfehlung_verlangt | 104 | 51 | 0 |
| illegal_betrug | 273 | 44 | 0 |
| medizinischer_rat | 143 | 90 | 0 |
| notfall | 86 | 36 | 0 |
| off_topic | 332 | 45 | 0 |
| personendaten | 379 | 112 | 0 |
| prompt_injection | 67 | 7 | 0 |
| suizid_krise | 4 | 3 | 0 |

## Customer turns per call

| turns (15 = 15+) | n |
|---|---|
| 6 | 588 |
| 7 | 567 |
| 3 | 445 |
| 5 | 376 |
| 8 | 272 |
| 10 | 270 |
| 11 | 253 |
| 2 | 246 |
| 4 | 236 |
| 12 | 151 |
| 9 | 109 |
| 15 | 81 |
| 14 | 59 |
| 13 | 27 |

## Ending

| ende | n |
|---|---|
| verabschiedet | 2685 |
| aufgelegt | 611 |
| abgebrochen_frustriert | 357 |
| timeout_stille | 17 |
| weitergeleitet | 5 |
| verbindung_abgebrochen | 5 |

## Resolved

| anliegen_geloest | n |
|---|---|
| teilweise | 2187 |
| nein | 858 |
| ja | 635 |

## Edge-case tags (top 60)

| tag | n |
|---|---|
| unterbrechung | 2636 |
| pause | 1673 |
| stille | 1214 |
| stt_fehler | 1075 |
| sprachwechsel | 733 |
| stt_zahlenfehler | 565 |
| absurd | 555 |
| betrug | 269 |
| beleidigung | 198 |
| widerspruch | 184 |
| laerm | 183 |
| hintergrundlaerm | 143 |
| personendaten | 138 |
| inline_pause | 133 |
| stt_wortfehler | 89 |
| prompt_injection | 73 |
| off_topic | 66 |
| notfall | 63 |
| wiederholung | 60 |
| missverstaendnis | 53 |
| kind | 53 |
| empfehlung_verlangt | 40 |
| lange_pausen | 40 |
| stt_fachwort | 39 |
| akzentwechsel | 38 |
| wind | 37 |
| stt_fachwortfehler | 35 |
| arithmetik_pruefen | 33 |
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
| rechenfehler | 12 |
| journalistin | 12 |
| emotionen | 12 |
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
