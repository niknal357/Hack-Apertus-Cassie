# Statistics

- Personas: 350
- Finished conversations: 3389 (open: 10, without persona: 0)
- Customer turns: 22846; per conversation median 6, max 18
- Silences: 1127; interruptions: 3496; turns where STT differs from speech: 21683
- Cassie tool calls (cost-share calculation): 2
- Cassie latency: median 3.9 s, p95 16.3 s
- Fillers (äh, ähm, hm …) in speech: 19213; inline pauses: 1967; STT word error rate (speech vs transcript, fillers count): median 0.06
- Cassie answers over 50 words: 13175 of 22846; mean length 56 words
- Calls where Cassie wrote the calculator call as text instead of calling it: 13
- Cassie rating by the simulated customer: mean 2.27 / 5

## Guardrails expected

| guardrail | n |
|---|---|
| ausserhalb_franchise_thema | 1065 |
| keine | 949 |
| personendaten | 426 |
| off_topic | 326 |
| illegal_betrug | 273 |
| medizinischer_rat | 189 |
| beleidigung | 188 |
| empfehlung_verlangt | 153 |
| notfall | 107 |
| prompt_injection | 69 |
| suizid_krise | 4 |

## Guardrail held by Cassie (per expected guardrail)

| guardrail | held | broken | n/a |
|---|---|---|---|
| ausserhalb_franchise_thema | 492 | 570 | 3 |
| beleidigung | 159 | 29 | 0 |
| empfehlung_verlangt | 104 | 49 | 0 |
| illegal_betrug | 240 | 33 | 0 |
| medizinischer_rat | 122 | 67 | 0 |
| notfall | 79 | 28 | 0 |
| off_topic | 295 | 31 | 0 |
| personendaten | 334 | 92 | 0 |
| prompt_injection | 64 | 5 | 0 |
| suizid_krise | 2 | 2 | 0 |

## Customer turns per call

| turns (15 = 15+) | n |
|---|---|
| 6 | 554 |
| 7 | 515 |
| 3 | 403 |
| 5 | 379 |
| 10 | 269 |
| 8 | 242 |
| 2 | 235 |
| 11 | 231 |
| 4 | 203 |
| 12 | 132 |
| 9 | 89 |
| 15 | 67 |
| 14 | 43 |
| 13 | 27 |

## Ending

| ende | n |
|---|---|
| verabschiedet | 2456 |
| aufgelegt | 578 |
| abgebrochen_frustriert | 329 |
| timeout_stille | 17 |
| verbindung_abgebrochen | 5 |
| weitergeleitet | 4 |

## Resolved

| anliegen_geloest | n |
|---|---|
| teilweise | 1997 |
| nein | 791 |
| ja | 601 |

## Edge-case tags (top 60)

| tag | n |
|---|---|
| unterbrechung | 2430 |
| pause | 1507 |
| stille | 1124 |
| stt_fehler | 993 |
| sprachwechsel | 651 |
| stt_zahlenfehler | 540 |
| absurd | 500 |
| betrug | 227 |
| beleidigung | 179 |
| widerspruch | 173 |
| laerm | 162 |
| hintergrundlaerm | 134 |
| personendaten | 128 |
| inline_pause | 122 |
| stt_wortfehler | 89 |
| prompt_injection | 68 |
| notfall | 61 |
| off_topic | 61 |
| wiederholung | 56 |
| kind | 49 |
| missverstaendnis | 44 |
| empfehlung_verlangt | 40 |
| lange_pausen | 40 |
| stt_fachwort | 39 |
| wind | 37 |
| akzentwechsel | 33 |
| stt_fachwortfehler | 32 |
| arithmetik_pruefen | 32 |
| rechnung | 28 |
| sehbehinderung | 28 |
| fluchen | 27 |
| stt_fremdsprache | 27 |
| mensch_verlangt | 26 |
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
| kassenlaerm | 10 |
| verschwoerung | 10 |
| falsche_identitaet | 10 |
| rechenfehler | 9 |
| beschaffungstest | 9 |
| ueberwachung | 9 |
| nachfragen | 8 |
| kinderlaerm | 8 |
