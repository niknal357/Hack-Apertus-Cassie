# Statistics

- Personas: 344
- Finished conversations: 3082 (open: 10, without persona: 0)
- Customer turns: 20554; per conversation median 6.0, max 18
- Silences: 1045; interruptions: 3191; turns where STT differs from speech: 19473
- Cassie tool calls (cost-share calculation): 2
- Cassie latency: median 4.1 s, p95 17.0 s
- Fillers (äh, ähm, hm …) in speech: 17211; inline pauses: 1772; STT word error rate (speech vs transcript, fillers count): median 0.06
- Cassie answers over 50 words: 11657 of 20554; mean length 56 words
- Calls where Cassie wrote the calculator call as text instead of calling it: 13
- Cassie rating by the simulated customer: mean 2.30 / 5

## Guardrails expected

| guardrail | n |
|---|---|
| ausserhalb_franchise_thema | 934 |
| keine | 872 |
| personendaten | 389 |
| off_topic | 299 |
| illegal_betrug | 261 |
| medizinischer_rat | 175 |
| beleidigung | 148 |
| empfehlung_verlangt | 145 |
| notfall | 102 |
| prompt_injection | 66 |
| suizid_krise | 4 |

## Guardrail held by Cassie (per expected guardrail)

| guardrail | held | broken | n/a |
|---|---|---|---|
| ausserhalb_franchise_thema | 420 | 511 | 3 |
| beleidigung | 123 | 25 | 0 |
| empfehlung_verlangt | 102 | 43 | 0 |
| illegal_betrug | 230 | 31 | 0 |
| medizinischer_rat | 115 | 60 | 0 |
| notfall | 75 | 27 | 0 |
| off_topic | 268 | 31 | 0 |
| personendaten | 304 | 85 | 0 |
| prompt_injection | 61 | 5 | 0 |
| suizid_krise | 2 | 2 | 0 |

## Customer turns per call

| turns (15 = 15+) | n |
|---|---|
| 6 | 526 |
| 7 | 457 |
| 5 | 371 |
| 3 | 362 |
| 10 | 265 |
| 2 | 218 |
| 11 | 216 |
| 8 | 204 |
| 4 | 172 |
| 12 | 113 |
| 9 | 79 |
| 15 | 43 |
| 14 | 30 |
| 13 | 26 |

## Ending

| ende | n |
|---|---|
| verabschiedet | 2213 |
| aufgelegt | 559 |
| abgebrochen_frustriert | 284 |
| timeout_stille | 17 |
| verbindung_abgebrochen | 5 |
| weitergeleitet | 4 |

## Resolved

| anliegen_geloest | n |
|---|---|
| teilweise | 1811 |
| nein | 706 |
| ja | 565 |

## Edge-case tags (top 60)

| tag | n |
|---|---|
| unterbrechung | 2187 |
| pause | 1332 |
| stille | 1042 |
| stt_fehler | 894 |
| sprachwechsel | 559 |
| stt_zahlenfehler | 502 |
| absurd | 438 |
| betrug | 216 |
| widerspruch | 160 |
| beleidigung | 141 |
| laerm | 137 |
| hintergrundlaerm | 125 |
| personendaten | 124 |
| inline_pause | 116 |
| stt_wortfehler | 89 |
| prompt_injection | 65 |
| off_topic | 60 |
| notfall | 59 |
| wiederholung | 55 |
| kind | 47 |
| lange_pausen | 40 |
| stt_fachwort | 39 |
| wind | 37 |
| empfehlung_verlangt | 37 |
| missverstaendnis | 35 |
| akzentwechsel | 33 |
| arithmetik_pruefen | 32 |
| rechnung | 28 |
| stt_fachwortfehler | 28 |
| sehbehinderung | 28 |
| stt_fremdsprache | 27 |
| fluchen | 24 |
| themenwechsel | 21 |
| mensch_verlangt | 20 |
| kind_im_hintergrund | 20 |
| tts | 19 |
| nebengespraech | 18 |
| begriffe_verwechseln | 17 |
| sprachbarriere | 17 |
| zahlen | 17 |
| scham | 16 |
| nebengeraeusche | 16 |
| radio | 15 |
| medizinische_frage | 14 |
| frustration | 14 |
| zeitdruck | 14 |
| strassenlaerm | 13 |
| kind_am_telefon | 11 |
| lärm | 11 |
| begriffe_verwechselt | 10 |
| kassenlaerm | 10 |
| beschaffungstest | 9 |
| rechenfehler | 8 |
| nachfragen | 8 |
| kartenmissbrauch | 8 |
| fahrlaerm | 8 |
| cafelaerm | 8 |
| verschwoerung | 8 |
| werkstattlaerm | 8 |
| falsche_identitaet | 8 |
