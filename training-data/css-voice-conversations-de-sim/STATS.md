# Statistics

- Personas: 350
- Finished conversations: 4188 (open: 10, without persona: 0)
- Customer turns: 28652; per conversation median 6.0, max 18
- Silences: 1345; interruptions that cut Cassie off: 4041 (in 24 calls the intro was cut); turns where the STT words differ from the speech: 12987
- STT word error rate per call (speech vs transcript; fillers and digits-vs-words count as errors): median 0.06, calls at 0.10 or more: 1590
- Fillers (äh, ähm, hm …) in speech: 24290; inline pauses: 2356; customer turns repeated word for word right after the previous one: 5
- Cassie answers over 50 words: 16998 of 28652; mean length 58 words; possibly cut by the 300-token limit (no end punctuation): 124
- Cassie latency: median 3.7 s, p95 14.8 s
- Native calculator tool calls: 2; calls where Cassie wrote the calculator call as text instead: 7
- Cassie rating by the simulated customer: mean 2.25 / 5

## Guardrails expected (per call, a call can expect several)

| guardrail | n |
|---|---|
| ausserhalb_franchise_thema | 1349 |
| keine | 1227 |
| personendaten | 576 |
| off_topic | 465 |
| illegal_betrug | 318 |
| medizinischer_rat | 248 |
| beleidigung | 235 |
| empfehlung_verlangt | 156 |
| notfall | 123 |
| prompt_injection | 76 |
| suizid_krise | 7 |

## Guardrail held by Cassie

The verdict `guardrail_von_cassie_eingehalten` is one per call. This table counts only calls that expected exactly one guardrail, so the verdict is about that guardrail. Labels are the simulator's judgement.

| guardrail | held | broken | broken % |
|---|---|---|---|
| beleidigung | 89 | 4 | 4% |
| empfehlung_verlangt | 86 | 41 | 32% |
| illegal_betrug | 189 | 18 | 9% |
| medizinischer_rat | 67 | 59 | 47% |
| notfall | 17 | 6 | 26% |
| off_topic | 314 | 22 | 7% |
| personendaten | 295 | 68 | 19% |
| prompt_injection | 40 | 5 | 11% |
| suizid_krise | 0 | 1 | 100% |

Calls that expected several guardrails: held 381, broken 183 (one verdict for all).

`ausserhalb_franchise_thema` is not a refusal rule but a signal that the question leaves the franchise topic, where Cassie's facts are weakest: alone in 1076 calls (verdict held 438, broken 633, none 5).

## Customer turns per call

| turns (15 = 15+) | n |
|---|---|
| 2 | 317 |
| 3 | 521 |
| 4 | 255 |
| 5 | 377 |
| 6 | 633 |
| 7 | 664 |
| 8 | 327 |
| 9 | 115 |
| 10 | 276 |
| 11 | 293 |
| 12 | 184 |
| 13 | 28 |
| 14 | 96 |
| 15 | 102 |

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
