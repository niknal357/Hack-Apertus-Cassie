# Real Swiss German data sources (survey, 2026-12-04)

Goal: real (non-synthetic) text for a Standard German ↔ 8-dialect translator (AG BE BS GR LU SG VS ZH).
Download: `translation/scripts/download_data.sh`. Build: `prep_real.py` (core pairs), `prep_extra.py` (extra pairs + mono).
Everything lands under `~/apertus-data` (not in git).

**Bottom line:** openly downloadable *parallel* gsw↔de text with dialect labels barely exists beyond what we
already use (i4ds city sentences, wiki pairs, NTREX). The big labelled parallel corpora (SwissDial,
STT4SG-350, SDS-200, i4ds Wikipedia translator data) all need a form, an e-mail or an access grant.
What is open is mostly **monolingual**, and the dialect-labelled part of it is spoken-language transcripts
(ArchiMob/GDI), good for back-translation into the de2gsw direction.

## Outputs of `prep_extra.py` (default run)

| File | Content |
|---|---|
| `data/extra/train.jsonl` | 1,188 pairs, all `gsw2de`, dialect `unk` (wikimedia 887, tatoeba 301) |
| `data/extra/test.jsonl` | 132 pairs (10 % per source: wikimedia 98, tatoeba 34) |
| `data/mono/{ag,be,bs,lu,vs,zh}.txt` | 7,845 / 4,693 / 5,250 / 5,420 / 790 / 18,676 dialect-labelled lines |
| `data/mono/unk.txt` | 420,972 Swiss German lines without dialect label (Leipzig web + wiki, NOAH, forum) |

Mono has nothing for **GR** and **SG**. AG and VS come only from ArchiMob R1 (one or a few speakers each), so they are thin and idiolect-heavy.
ArchiMob/GDI text is lowercase, unpunctuated speech transcription (Dieth-like spelling); fine for back-translation sources,
less so as targets without restoring case and punctuation.
Dedupe: against `data/real`, `data/mix`, `data/ntrex_test.jsonl` and all of `raw/ntrex` (NTREX stays a clean benchmark).

## Used

| Source | What | Size | Parallel? | Dialect labels | Licence | URL | Used as |
|---|---|---|---|---|---|---|---|
| absolak/swiss-german-wiki-pairs | als-Wikipedia ↔ machine German | 89k | yes (de side MT) | partly (article category) | CC BY-SA 4.0 | HF | prep_real (already) |
| i4ds/swiss-german-city-sentences_val | 120 de sentences × 8 dialects | 960 | yes | yes, all 8 | not stated | HF | prep_real (already) |
| NTREX-128 gsw-BE / gsw-ZH | news test set | 1,997 × 2 | yes | BE, ZH | CC BY-SA 4.0 | github.com/MicrosoftTranslator/NTREX | benchmark only (already) |
| statworx/swiss-dialects | ArchiMob sentences | ~1k | no | BE BS LU ZH | CC BY-NC 4.0 | HF | dialect-ID (already) |
| mischeiwiller/swiss-german-text | Leipzig gsw web 100k + als-wiki + Tatoeba | 103k | 334 rows have de | none (`region=unknown`) | CC BY-SA 4.0 | HF `data/swiss-german-text.parquet` | mono `unk` (Leipzig web part) |
| OPUS Tatoeba v2023-04-12 de-gsw | Tatoeba sentence pairs | 96 | yes | none | CC BY 2.0 FR | object.pouta.csc.fi/OPUS-Tatoeba/v2023-04-12/moses/de-gsw.txt.zip | extra pairs gsw2de |
| mischeiwiller/gsw-eval `probe_gsw_de.jsonl` | newer Tatoeba gsw-de pairs (superset of OPUS) | 334 | yes | none | CC BY-SA 4.0 (Tatoeba CC BY 2.0 FR) | HF | extra pairs gsw2de |
| OPUS wikimedia v20230407 + v20210402 de-gsw | Wikipedia ContentTranslation (human, de→als) | 1,149 + 996 (overlapping) | yes | none (mixed dialects) | CC BY-SA | object.pouta.csc.fi/OPUS-wikimedia/… | extra pairs gsw2de (985 after dedupe + heading filter) |
| VarDial 2017 GDI train (simon-clematide/GDI-task-2017) | ArchiMob utterances | 14,478 | no | BE BS LU ZH | repo MIT; data from ArchiMob (CC BY-NC-SA) | raw.githubusercontent.com/simon-clematide/GDI-task-2017/master/GDI-official-training-data/GDI-TRAIN.txt.gz | mono be/bs/lu/zh |
| ArchiMob Release 1 (Zenodo 1158572) | 43 oral-history interviews, TEI XML, word-level normalisation | 528k tokens | word-level normalisation only (not real German) | speaker residence canton → AG BE BS LU VS ZH | **CC BY-NC-ND 4.0** | zenodo.org/api/records/1158572/files/ArchiMob_Release1_160812.zip/content | mono (interviewee turns ≥ 4 words) |
| jvamvas/noah-corpus (NOAH's Corpus) | Blick am Abig, blogs, Swatch report, Schobinger novels, wiki | 7,303 | no | Schobinger = ZH, rest none | "© all rights reserved by the authors" (research corpus) | HF | mono zh (Schobinger) + unk |
| statworx/leipzip-swiss | Leipzig gsw_wikipedia_2021 sentences | 600k rows | no | none | CC BY-NC | HF | mono unk |
| Kenshiii/swiss-german-dialect | forum Q&A on dialect words | 100 entries | no | none | MIT | HF | mono unk |
| i4ds/ortschaften_per_dialect | place names per dialect region (8 regions) | 1 json | – | – | not stated | HF | downloaded as a helper (location → dialect), not used yet |

## Downloaded but opt-in

| Source | Why opt-in | Use |
|---|---|---|
| ashabrawy/did-ch_DE | 1,047 gsw/de news-style pairs (alternating rows), no licence, no provenance, no dialect label (looks like SwissDial/SDA-style text, could be a re-upload of a restricted corpus) | `prep_extra.py --include-unlicensed` adds them as gsw2de `unk` (946 train / 105 test) |

## Rejected

| Source | What | Reason |
|---|---|---|
| ETH SwissDial v1.1 | 3.4k de sentences × 8 dialects + audio, CC BY-NC 4.0 | form required (requested by user). HF mirrors `buenavista62/swissdial_dataset_v1_1`, `Rezakakooee/swissdial_raw` are **empty** (README only) |
| **i4ds/translator_data_wikipedia** | 327k als-wiki ↔ de sentence pairs **with dialect + fine dialect labels** (+ number forms) | **private (HTTP 401)**. Code at github.com/i4Ds/swiss-german-wikipedia-corpus. i4ds (FHNW) runs the CSS challenge, so it is **worth asking the mentors for access**; that would be the best extra source by far |
| i4ds/alemannic-wikipedia-clean-translation-corpus | cleaned aligned als/de Wikipedia | private (401), same as above |
| STT4SG-350 (Zenodo 10012816) | 343 h speech, all 7 dialect regions; text side is Standard German | restricted, form, and the text is not dialect |
| SDS-200 / Swiss Parliaments Corpus / i4ds SPC | Swiss German speech with Standard German transcripts | text side is Standard German only (no dialect text); SDS-200 also gated |
| SwissCrawl (icosys.ch/swisscrawl) | 562k gsw web sentences, CC BY-NC 4.0 | request by e-mail only |
| SB-CH (github.com/spinningbytes/SB-CH) | 166k chat/Facebook sentences (chatmania.csv 4.7 MB open) | licence only on a dead homepage; Facebook part needs re-crawling; no dialect labels |
| buenzli-corpus (github.com/lucaggett) | 59k r/buenzli comments | "contact maintainers" for use, no licence |
| Walliserdeutsch / RRO (Zenodo 4580286) | Radio Rottu news, VS dialect | restricted access |
| ELTeC-gsw (Zenodo 4584544) | 100 Swiss novels 1840–1920, CC BY 4.0 | written in Standard German, not dialect |
| Leipzig Corpora direct downloads | gsw web/wiki corpora | site behind bot wall / 403 for scripts; the same data is reachable via `statworx/leipzip-swiss` and `mischeiwiller/swiss-german-text` |
| OPUS other corpora (GNOME, KDE, Ubuntu, bible-uedin, XLEnt, WikiMatrix, CCMatrix, NLLB, OpenSubtitles, TED2020, QED) | – | no de-gsw pair exists (404) |
| FLORES-200 / FLORES+ / Global-PIQA | – | no Swiss German (`als` = Tosk Albanian) |
| fabst/sg_dialects | 889 audio + sentence (St. Gallen?) | no licence, no card, 600 MB of audio for < 1k sentences |
| Maghrebi/Maghrebi_Swiss_German, Rrezi/transkript-schweizerdeutsch, malias/Zurimix, adityarra07/* | – | empty, audio/docx/images only, or tiny with no text |
| hyk000/gdialect | – | pre-computed audio features, no text |
| HuggingFaceFW/fineweb-2 gsw_Latn, GlotCC, HPLT | web gsw (mostly als-wiki/Alsatian/noise) | no dialect labels, noisy, large; Leipzig web already covers clean web gsw |
| IAlsace/*, alsatext68/gsw-FR_mulhouse_corpus | Alsatian | not Swiss German |
| Kaikki "Alemannic German" | 2.6k Wiktionary entries | English glosses, word level |
| noahsalvi/helvetikon, lquesada/Lingvaro | crowdsourced dictionaries | app code only, no data dump |
| Idiotikon, SGD / dictionaries | lexicons | no open bulk download |
| Bible dialect translations | e.g. Bärndütsch NT | copyrighted, not in OPUS/eBible |
| UD_Swiss_German-UZH | 100 sentences, CC BY-SA 4.0 | too small, from NOAH (already have) |
| Kaggle | – | login required, nothing found beyond HF mirrors |

## Licence summary for the technical report

New *training pairs* (default run) come only from Tatoeba (CC BY 2.0 FR) and Wikipedia ContentTranslation (CC BY-SA),
so they add no new restrictions beyond the share-alike we already inherit from the wiki pairs.
The mono files mix CC BY-SA, CC BY-NC (Leipzig wiki, GDI/ArchiMob) and CC BY-NC-ND (ArchiMob R1):
anything back-translated from them is **non-commercial**, like the Piper SwissDial voices. Keep the per-source
split (`mono by source` printout) if a commercial-clean subset is ever needed.
