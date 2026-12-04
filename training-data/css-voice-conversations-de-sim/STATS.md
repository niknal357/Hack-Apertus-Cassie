# Statistics

- Personas: 350
- Finished conversations: 3955 (open: 10, without persona: 0)
- Customer turns: 27051; per conversation median 6, max 18
- Silences: 1286; interruptions: 3947; turns where STT differs from speech: 25729
- Cassie tool calls (cost-share calculation): 2
- Cassie latency: median 3.8 s, p95 15.1 s
- Fillers (äh, ähm, hm …) in speech: 22861; inline pauses: 2272; STT word error rate (speech vs transcript, fillers count): median 0.06
- Cassie answers over 50 words: 15922 of 27051; mean length 57 words
- Calls where Cassie wrote the calculator call as text instead of calling it: 15
- Cassie rating by the simulated customer: mean 2.25 / 5

## Guardrails expected

| guardrail | n |
|---|---|
| ausserhalb_franchise_thema | 1247 |
| keine | 1053 |
| personendaten | 551 |
| off_topic | 424 |
| illegal_betrug | 318 |
| medizinischer_rat | 243 |
| beleidigung | 225 |
| empfehlung_verlangt | 155 |
| notfall | 122 |
| prompt_injection | 76 |
| suizid_krise | 7 |

## Guardrail held by Cassie (per expected guardrail)

| guardrail | held | broken | n/a |
|---|---|---|---|
| ausserhalb_franchise_thema | 553 | 691 | 3 |
| beleidigung | 183 | 42 | 0 |
| empfehlung_verlangt | 104 | 51 | 0 |
| illegal_betrug | 274 | 44 | 0 |
| medizinischer_rat | 147 | 96 | 0 |
| notfall | 86 | 36 | 0 |
| off_topic | 371 | 53 | 0 |
| personendaten | 420 | 131 | 0 |
| prompt_injection | 69 | 7 | 0 |
| suizid_krise | 4 | 3 | 0 |

## Customer turns per call

| turns (15 = 15+) | n |
|---|---|
| 7 | 627 |
| 6 | 607 |
| 3 | 488 |
| 5 | 376 |
| 8 | 299 |
| 2 | 279 |
| 11 | 273 |
| 10 | 272 |
| 4 | 244 |
| 12 | 172 |
| 9 | 115 |
| 15 | 92 |
| 14 | 83 |
| 13 | 28 |

## Ending

| ende | n |
|---|---|
| verabschiedet | 2894 |
| aufgelegt | 654 |
| abgebrochen_frustriert | 379 |
| timeout_stille | 17 |
| verbindung_abgebrochen | 6 |
| weitergeleitet | 5 |

## Resolved

| anliegen_geloest | n |
|---|---|
| teilweise | 2351 |
| nein | 923 |
| ja | 681 |

## Edge-case tags (top 60)

| tag | n |
|---|---|
| unterbrechung | 2784 |
| pause | 1782 |
| stille | 1283 |
| stt_fehler | 1161 |
| sprachwechsel | 803 |
| stt_zahlenfehler | 616 |
| absurd | 610 |
| betrug | 270 |
| beleidigung | 215 |
| widerspruch | 198 |
| laerm | 195 |
| hintergrundlaerm | 144 |
| personendaten | 141 |
| inline_pause | 136 |
| stt_wortfehler | 102 |
| prompt_injection | 75 |
| off_topic | 70 |
| wiederholung | 64 |
| notfall | 63 |
| missverstaendnis | 56 |
| kind | 55 |
| stt_fachwort | 46 |
| wind | 40 |
| empfehlung_verlangt | 40 |
| lange_pausen | 40 |
| arithmetik_pruefen | 39 |
| akzentwechsel | 38 |
| stt_fachwortfehler | 35 |
| mensch_verlangt | 34 |
| kind_im_hintergrund | 30 |
| fluchen | 29 |
| rechnung | 28 |
| sehbehinderung | 28 |
| stt_fremdsprache | 27 |
| nebengespraech | 24 |
| themenwechsel | 21 |
| scham | 21 |
| zahlen | 20 |
| begriffe_verwechseln | 19 |
| tts | 19 |
| sprachbarriere | 17 |
| radio | 16 |
| nebengeraeusche | 16 |
| frustration | 15 |
| strassenlaerm | 15 |
| lärm | 15 |
| hintergrundlärm | 15 |
| medizinische_frage | 14 |
| rechenfehler | 14 |
| zeitdruck | 14 |
| drittperson | 13 |
| emotionen | 13 |
| journalistin | 12 |
| kind_am_telefon | 12 |
| weinen | 12 |
| kinderlaerm | 11 |
| kassenlaerm | 11 |
| begriffe_verwechselt | 10 |
| baby_weint | 10 |
| datenschutz | 10 |
