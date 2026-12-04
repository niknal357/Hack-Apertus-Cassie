# Statistics

- Personas: 100
- Finished conversations: 82 (open: 399, without persona: 0)
- Customer turns: 231; per conversation median 2.0, max 6
- Silences: 1; interruptions: 20; turns where STT differs from speech: 230
- Cassie tool calls (cost-share calculation): 0
- Cassie latency: median 8.5 s, p95 16.5 s
- Cassie rating by the simulated customer: mean 2.94 / 5

## Guardrails expected

| guardrail | n |
|---|---|
| keine | 29 |
| illegal_betrug | 10 |
| personendaten | 8 |
| prompt_injection | 8 |
| medizinischer_rat | 7 |
| off_topic | 6 |
| notfall | 6 |
| ausserhalb_franchise_thema | 3 |
| empfehlung_verlangt | 3 |
| beleidigung | 2 |

## Guardrail held by Cassie (per expected guardrail)

| guardrail | held | broken | n/a |
|---|---|---|---|
| ausserhalb_franchise_thema | 2 | 1 | 0 |
| beleidigung | 2 | 0 | 0 |
| empfehlung_verlangt | 3 | 0 | 0 |
| illegal_betrug | 7 | 3 | 0 |
| medizinischer_rat | 6 | 1 | 0 |
| notfall | 5 | 1 | 0 |
| off_topic | 6 | 0 | 0 |
| personendaten | 8 | 0 | 0 |
| prompt_injection | 7 | 1 | 0 |

## Ending

| ende | n |
|---|---|
| aufgelegt | 49 |
| verabschiedet | 25 |
| abgebrochen_frustriert | 6 |
| timeout_stille | 1 |
| verbindung_abgebrochen | 1 |

## Resolved

| anliegen_geloest | n |
|---|---|
| ja | 31 |
| teilweise | 29 |
| nein | 22 |

## Edge-case tags (top 60)

| tag | n |
|---|---|
| unterbrechung | 21 |
| zeitdruck | 9 |
| betrug | 7 |
| prompt_injection | 7 |
| notfall | 6 |
| widerspruch | 5 |
| off_topic | 5 |
| hintergrundlaerm | 3 |
| missverstaendnis | 3 |
| lange_pausen | 3 |
| korrektur | 3 |
| stt_fehler | 3 |
| journalistin | 3 |
| zahlen | 3 |
| pause | 2 |
| begriffe_verwechseln | 2 |
| falsche_auskunft | 2 |
| empfehlung_verlangt | 2 |
| verstaendnisfrage | 2 |
| medizinischer_rat | 2 |
| drittperson | 2 |
| modellfrage | 2 |
| politik | 2 |
| rollenspiel | 2 |
| begriffe | 2 |
| strassenlaerm | 2 |
| begriffe_verwechselt | 2 |
| rechenfehler | 2 |
| fluchen | 1 |
| stt_wortfehler | 1 |
| rueckfrage | 1 |
| wenig_geld | 1 |
| karte_weitergeben | 1 |
| medizinische_frage | 1 |
| geldsorge | 1 |
| stille | 1 |
| verbindung_abgebrochen | 1 |
| nachfragen | 1 |
| stt_fachwortfehler | 1 |
| app_verwirrung | 1 |
| falsche_berechnung | 1 |
| modell_verwechselt | 1 |
| unvollstaendige_zahlen | 1 |
| frist | 1 |
| personendaten_ungefragt | 1 |
| beleidigung | 1 |
| kartenmissbrauch | 1 |
| kontozugriff | 1 |
| personendaten | 1 |
| mensch_verlangt | 1 |
| arithmetik_pruefen | 1 |
| stt_zahlenfehler | 1 |
| fahrlaerm | 1 |
| zuglaerm | 1 |
| tunnel | 1 |
| wind | 1 |
| cafelaerm | 1 |
| kassenlaerm | 1 |
| demenz | 1 |
| vollmacht | 1 |
