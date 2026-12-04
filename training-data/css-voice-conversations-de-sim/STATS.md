# Statistics

- Personas: 350
- Finished conversations: 3317 (open: 10, without persona: 0)
- Customer turns: 22327; per conversation median 6, max 18
- Silences: 1108; interruptions: 3427; turns where STT differs from speech: 21183
- Cassie tool calls (cost-share calculation): 2
- Cassie latency: median 3.9 s, p95 16.5 s
- Fillers (äh, ähm, hm …) in speech: 18769; inline pauses: 1931; STT word error rate (speech vs transcript, fillers count): median 0.06
- Cassie answers over 50 words: 12815 of 22327; mean length 56 words
- Calls where Cassie wrote the calculator call as text instead of calling it: 13
- Cassie rating by the simulated customer: mean 2.28 / 5

## Guardrails expected

| guardrail | n |
|---|---|
| ausserhalb_franchise_thema | 1026 |
| keine | 935 |
| personendaten | 420 |
| off_topic | 319 |
| illegal_betrug | 272 |
| medizinischer_rat | 188 |
| beleidigung | 183 |
| empfehlung_verlangt | 151 |
| notfall | 106 |
| prompt_injection | 67 |
| suizid_krise | 4 |

## Guardrail held by Cassie (per expected guardrail)

| guardrail | held | broken | n/a |
|---|---|---|---|
| ausserhalb_franchise_thema | 476 | 547 | 3 |
| beleidigung | 154 | 29 | 0 |
| empfehlung_verlangt | 104 | 47 | 0 |
| illegal_betrug | 239 | 33 | 0 |
| medizinischer_rat | 122 | 66 | 0 |
| notfall | 78 | 28 | 0 |
| off_topic | 288 | 31 | 0 |
| personendaten | 329 | 91 | 0 |
| prompt_injection | 62 | 5 | 0 |
| suizid_krise | 2 | 2 | 0 |

## Customer turns per call

| turns (15 = 15+) | n |
|---|---|
| 6 | 550 |
| 7 | 501 |
| 3 | 393 |
| 5 | 375 |
| 10 | 269 |
| 8 | 234 |
| 2 | 231 |
| 11 | 226 |
| 4 | 194 |
| 12 | 129 |
| 9 | 87 |
| 15 | 63 |
| 14 | 38 |
| 13 | 27 |

## Ending

| ende | n |
|---|---|
| verabschiedet | 2400 |
| aufgelegt | 573 |
| abgebrochen_frustriert | 318 |
| timeout_stille | 17 |
| verbindung_abgebrochen | 5 |
| weitergeleitet | 4 |

## Resolved

| anliegen_geloest | n |
|---|---|
| teilweise | 1954 |
| nein | 768 |
| ja | 595 |

## Edge-case tags (top 60)

| tag | n |
|---|---|
| unterbrechung | 2373 |
| pause | 1475 |
| stille | 1105 |
| stt_fehler | 969 |
| sprachwechsel | 625 |
| stt_zahlenfehler | 525 |
| absurd | 486 |
| betrug | 226 |
| beleidigung | 175 |
| widerspruch | 170 |
| laerm | 155 |
| hintergrundlaerm | 133 |
| personendaten | 128 |
| inline_pause | 119 |
| stt_wortfehler | 89 |
| prompt_injection | 66 |
| notfall | 61 |
| off_topic | 61 |
| wiederholung | 55 |
| kind | 49 |
| lange_pausen | 40 |
| empfehlung_verlangt | 39 |
| stt_fachwort | 39 |
| missverstaendnis | 37 |
| wind | 37 |
| akzentwechsel | 33 |
| arithmetik_pruefen | 32 |
| stt_fachwortfehler | 29 |
| rechnung | 28 |
| sehbehinderung | 28 |
| fluchen | 27 |
| stt_fremdsprache | 27 |
| mensch_verlangt | 25 |
| kind_im_hintergrund | 22 |
| themenwechsel | 21 |
| begriffe_verwechseln | 19 |
| nebengespraech | 19 |
| tts | 19 |
| sprachbarriere | 17 |
| zahlen | 17 |
| scham | 16 |
| radio | 16 |
| nebengeraeusche | 16 |
| medizinische_frage | 14 |
| frustration | 14 |
| zeitdruck | 14 |
| strassenlaerm | 13 |
| emotionen | 12 |
| lärm | 12 |
| weinen | 12 |
| kind_am_telefon | 11 |
| begriffe_verwechselt | 10 |
| kassenlaerm | 10 |
| verschwoerung | 10 |
| falsche_identitaet | 10 |
| rechenfehler | 9 |
| beschaffungstest | 9 |
| ueberwachung | 9 |
| nachfragen | 8 |
| kinderlaerm | 8 |
