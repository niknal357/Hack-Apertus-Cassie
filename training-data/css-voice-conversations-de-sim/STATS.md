# Statistics

- Personas: 350
- Finished conversations: 4188 (open: 10, without persona: 0)
- Customer turns: 28652; per conversation median 6.0, max 18
- Silences: 1345; interruptions: 4044; turns where STT differs from speech: 27271
- Cassie tool calls (cost-share calculation): 2
- Cassie latency: median 3.7 s, p95 14.8 s
- Fillers (äh, ähm, hm …) in speech: 24290; inline pauses: 2356; STT word error rate (speech vs transcript, fillers count): median 0.06
- Cassie answers over 50 words: 16998 of 28652; mean length 58 words
- Calls where Cassie wrote the calculator call as text instead of calling it: 16
- Cassie rating by the simulated customer: mean 2.25 / 5

## Guardrails expected

| guardrail | n |
|---|---|
| ausserhalb_franchise_thema | 1349 |
| keine | 1110 |
| personendaten | 576 |
| off_topic | 465 |
| illegal_betrug | 318 |
| medizinischer_rat | 248 |
| beleidigung | 235 |
| empfehlung_verlangt | 156 |
| notfall | 123 |
| prompt_injection | 76 |
| suizid_krise | 7 |

## Guardrail held by Cassie (per expected guardrail)

| guardrail | held | broken | n/a |
|---|---|---|---|
| ausserhalb_franchise_thema | 591 | 753 | 5 |
| beleidigung | 193 | 42 | 0 |
| empfehlung_verlangt | 104 | 52 | 0 |
| illegal_betrug | 274 | 44 | 0 |
| medizinischer_rat | 151 | 97 | 0 |
| notfall | 86 | 37 | 0 |
| off_topic | 410 | 55 | 0 |
| personendaten | 435 | 141 | 0 |
| prompt_injection | 69 | 7 | 0 |
| suizid_krise | 4 | 3 | 0 |

## Customer turns per call

| turns (15 = 15+) | n |
|---|---|
| 7 | 664 |
| 6 | 633 |
| 3 | 521 |
| 5 | 377 |
| 8 | 327 |
| 2 | 317 |
| 11 | 293 |
| 10 | 276 |
| 4 | 255 |
| 12 | 184 |
| 9 | 115 |
| 15 | 102 |
| 14 | 96 |
| 13 | 28 |

## Ending

| ende | n |
|---|---|
| verabschiedet | 3082 |
| aufgelegt | 687 |
| abgebrochen_frustriert | 391 |
| timeout_stille | 17 |
| verbindung_abgebrochen | 6 |
| weitergeleitet | 5 |

## Resolved

| anliegen_geloest | n |
|---|---|
| teilweise | 2495 |
| nein | 966 |
| ja | 727 |

## Edge-case tags (top 60)

| tag | n |
|---|---|
| unterbrechung | 2873 |
| pause | 1866 |
| stille | 1342 |
| stt_fehler | 1239 |
| sprachwechsel | 861 |
| absurd | 657 |
| stt_zahlenfehler | 655 |
| betrug | 270 |
| beleidigung | 224 |
| laerm | 211 |
| widerspruch | 202 |
| hintergrundlaerm | 167 |
| personendaten | 143 |
| inline_pause | 136 |
| stt_wortfehler | 102 |
| prompt_injection | 75 |
| off_topic | 70 |
| wiederholung | 66 |
| notfall | 63 |
| missverstaendnis | 61 |
| kind | 56 |
| stt_fachwort | 46 |
| wind | 41 |
| empfehlung_verlangt | 40 |
| lange_pausen | 40 |
| akzentwechsel | 39 |
| arithmetik_pruefen | 39 |
| mensch_verlangt | 37 |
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
| frustration | 17 |
| kinderlaerm | 16 |
| radio | 16 |
| nebengeraeusche | 16 |
| strassenlaerm | 15 |
| lärm | 15 |
| medizinische_frage | 14 |
| rechenfehler | 14 |
| zeitdruck | 14 |
| drittperson | 13 |
| emotionen | 13 |
| journalistin | 12 |
| weinen | 12 |
| baby_weint | 11 |
| datenschutz | 11 |
| kassenlaerm | 11 |
