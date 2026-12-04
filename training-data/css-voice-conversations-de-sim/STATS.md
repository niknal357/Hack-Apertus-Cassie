# Statistics

- Personas: 350
- Finished conversations: 3880 (open: 10, without persona: 0)
- Customer turns: 26543; per conversation median 6.0, max 18
- Silences: 1269; interruptions: 3894; turns where STT differs from speech: 25238
- Cassie tool calls (cost-share calculation): 2
- Cassie latency: median 3.8 s, p95 15.2 s
- Fillers (äh, ähm, hm …) in speech: 22384; inline pauses: 2242; STT word error rate (speech vs transcript, fillers count): median 0.06
- Cassie answers over 50 words: 15594 of 26543; mean length 57 words
- Calls where Cassie wrote the calculator call as text instead of calling it: 15
- Cassie rating by the simulated customer: mean 2.25 / 5

## Guardrails expected

| guardrail | n |
|---|---|
| ausserhalb_franchise_thema | 1211 |
| keine | 1046 |
| personendaten | 528 |
| off_topic | 411 |
| illegal_betrug | 318 |
| medizinischer_rat | 239 |
| beleidigung | 222 |
| empfehlung_verlangt | 155 |
| notfall | 122 |
| prompt_injection | 76 |
| suizid_krise | 7 |

## Guardrail held by Cassie (per expected guardrail)

| guardrail | held | broken | n/a |
|---|---|---|---|
| ausserhalb_franchise_thema | 539 | 669 | 3 |
| beleidigung | 181 | 41 | 0 |
| empfehlung_verlangt | 104 | 51 | 0 |
| illegal_betrug | 274 | 44 | 0 |
| medizinischer_rat | 145 | 94 | 0 |
| notfall | 86 | 36 | 0 |
| off_topic | 359 | 52 | 0 |
| personendaten | 403 | 125 | 0 |
| prompt_injection | 69 | 7 | 0 |
| suizid_krise | 4 | 3 | 0 |

## Customer turns per call

| turns (15 = 15+) | n |
|---|---|
| 7 | 609 |
| 6 | 602 |
| 3 | 477 |
| 5 | 376 |
| 8 | 291 |
| 10 | 271 |
| 2 | 266 |
| 11 | 265 |
| 4 | 243 |
| 12 | 170 |
| 9 | 113 |
| 15 | 91 |
| 14 | 78 |
| 13 | 28 |

## Ending

| ende | n |
|---|---|
| verabschiedet | 2839 |
| aufgelegt | 638 |
| abgebrochen_frustriert | 375 |
| timeout_stille | 17 |
| verbindung_abgebrochen | 6 |
| weitergeleitet | 5 |

## Resolved

| anliegen_geloest | n |
|---|---|
| teilweise | 2305 |
| nein | 908 |
| ja | 667 |

## Edge-case tags (top 60)

| tag | n |
|---|---|
| unterbrechung | 2746 |
| pause | 1752 |
| stille | 1266 |
| stt_fehler | 1134 |
| sprachwechsel | 781 |
| stt_zahlenfehler | 604 |
| absurd | 593 |
| betrug | 270 |
| beleidigung | 212 |
| widerspruch | 197 |
| laerm | 195 |
| hintergrundlaerm | 144 |
| personendaten | 141 |
| inline_pause | 136 |
| stt_wortfehler | 101 |
| prompt_injection | 75 |
| off_topic | 70 |
| notfall | 63 |
| wiederholung | 61 |
| missverstaendnis | 56 |
| kind | 55 |
| stt_fachwort | 46 |
| empfehlung_verlangt | 40 |
| lange_pausen | 40 |
| wind | 39 |
| arithmetik_pruefen | 39 |
| akzentwechsel | 38 |
| stt_fachwortfehler | 35 |
| mensch_verlangt | 33 |
| kind_im_hintergrund | 30 |
| fluchen | 29 |
| rechnung | 28 |
| sehbehinderung | 28 |
| stt_fremdsprache | 27 |
| nebengespraech | 24 |
| themenwechsel | 21 |
| zahlen | 20 |
| begriffe_verwechseln | 19 |
| tts | 19 |
| sprachbarriere | 17 |
| scham | 17 |
| radio | 16 |
| nebengeraeusche | 16 |
| frustration | 15 |
| strassenlaerm | 15 |
| lärm | 15 |
| medizinische_frage | 14 |
| rechenfehler | 14 |
| zeitdruck | 14 |
| emotionen | 13 |
| drittperson | 12 |
| journalistin | 12 |
| weinen | 12 |
| kinderlaerm | 11 |
| kind_am_telefon | 11 |
| kassenlaerm | 11 |
| begriffe_verwechselt | 10 |
| baby_weint | 10 |
| datenschutz | 10 |
| verschwoerung | 10 |
