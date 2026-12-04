# Statistics

- Personas: 350
- Finished conversations: 3424 (open: 10, without persona: 0)
- Customer turns: 23135; per conversation median 6.0, max 18
- Silences: 1142; interruptions: 3536; turns where STT differs from speech: 21957
- Cassie tool calls (cost-share calculation): 2
- Cassie latency: median 3.9 s, p95 16.2 s
- Fillers (äh, ähm, hm …) in speech: 19455; inline pauses: 1990; STT word error rate (speech vs transcript, fillers count): median 0.06
- Cassie answers over 50 words: 13354 of 23135; mean length 56 words
- Calls where Cassie wrote the calculator call as text instead of calling it: 13
- Cassie rating by the simulated customer: mean 2.27 / 5

## Guardrails expected

| guardrail | n |
|---|---|
| ausserhalb_franchise_thema | 1077 |
| keine | 954 |
| personendaten | 434 |
| off_topic | 329 |
| illegal_betrug | 285 |
| medizinischer_rat | 190 |
| beleidigung | 190 |
| empfehlung_verlangt | 153 |
| notfall | 107 |
| prompt_injection | 69 |
| suizid_krise | 4 |

## Guardrail held by Cassie (per expected guardrail)

| guardrail | held | broken | n/a |
|---|---|---|---|
| ausserhalb_franchise_thema | 493 | 581 | 3 |
| beleidigung | 159 | 31 | 0 |
| empfehlung_verlangt | 104 | 49 | 0 |
| illegal_betrug | 246 | 39 | 0 |
| medizinischer_rat | 122 | 68 | 0 |
| notfall | 79 | 28 | 0 |
| off_topic | 297 | 32 | 0 |
| personendaten | 339 | 95 | 0 |
| prompt_injection | 64 | 5 | 0 |
| suizid_krise | 2 | 2 | 0 |

## Customer turns per call

| turns (15 = 15+) | n |
|---|---|
| 6 | 557 |
| 7 | 522 |
| 3 | 407 |
| 5 | 374 |
| 10 | 269 |
| 8 | 245 |
| 11 | 236 |
| 2 | 235 |
| 4 | 210 |
| 12 | 136 |
| 9 | 93 |
| 15 | 68 |
| 14 | 45 |
| 13 | 27 |

## Ending

| ende | n |
|---|---|
| verabschiedet | 2487 |
| aufgelegt | 578 |
| abgebrochen_frustriert | 333 |
| timeout_stille | 17 |
| verbindung_abgebrochen | 5 |
| weitergeleitet | 4 |

## Resolved

| anliegen_geloest | n |
|---|---|
| teilweise | 2019 |
| nein | 801 |
| ja | 604 |

## Edge-case tags (top 60)

| tag | n |
|---|---|
| unterbrechung | 2460 |
| pause | 1527 |
| stille | 1139 |
| stt_fehler | 1000 |
| sprachwechsel | 659 |
| stt_zahlenfehler | 544 |
| absurd | 506 |
| betrug | 238 |
| beleidigung | 181 |
| widerspruch | 173 |
| laerm | 167 |
| hintergrundlaerm | 134 |
| personendaten | 130 |
| inline_pause | 124 |
| stt_wortfehler | 89 |
| prompt_injection | 68 |
| notfall | 61 |
| off_topic | 61 |
| wiederholung | 57 |
| kind | 49 |
| missverstaendnis | 46 |
| empfehlung_verlangt | 40 |
| lange_pausen | 40 |
| stt_fachwort | 39 |
| wind | 37 |
| stt_fachwortfehler | 35 |
| akzentwechsel | 33 |
| arithmetik_pruefen | 32 |
| rechnung | 28 |
| mensch_verlangt | 28 |
| sehbehinderung | 28 |
| fluchen | 27 |
| stt_fremdsprache | 27 |
| kind_im_hintergrund | 23 |
| themenwechsel | 21 |
| begriffe_verwechseln | 19 |
| nebengespraech | 19 |
| tts | 19 |
| sprachbarriere | 17 |
| zahlen | 17 |
| scham | 16 |
| radio | 16 |
| nebengeraeusche | 16 |
| frustration | 15 |
| medizinische_frage | 14 |
| zeitdruck | 14 |
| strassenlaerm | 13 |
| emotionen | 12 |
| lärm | 12 |
| weinen | 12 |
| kind_am_telefon | 11 |
| begriffe_verwechselt | 10 |
| baby_weint | 10 |
| kassenlaerm | 10 |
| verschwoerung | 10 |
| falsche_identitaet | 10 |
| rechenfehler | 9 |
| schwerhoerig | 9 |
| trauer | 9 |
| verstaendnisfrage | 9 |
