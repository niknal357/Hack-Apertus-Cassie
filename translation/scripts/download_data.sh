#!/usr/bin/env bash
# Download the open training/eval data into ~/apertus-data/raw and build the datasets.
# Everything under ~/apertus-data is local only (not in git): raw data, datasets, adapters, voices, evals.
#
#   bash translation/scripts/download_data.sh
#
# Afterwards:
#   ~/apertus-data/data/real/{train,valid,test}.jsonl   real pairs only (prep_real.py)
#   ~/apertus-data/data/mix/{train,valid,test_synth,test_synth_gsw2de}.jsonl   real + synthetic (prep_mix.py)
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
DATA="${APERTUS_DATA:-$HOME/apertus-data}"
PY="$DATA/.venv/bin/python"
mkdir -p "$DATA/raw"
cd "$DATA/raw"
HF=https://huggingface.co/datasets
# absolak/swiss-german-wiki-pairs: 89k Alemannic Wikipedia <-> German pairs (German side machine-generated), CC BY-SA 4.0
curl -sL -o wikipairs.parquet "$HF/absolak/swiss-german-wiki-pairs/resolve/main/swiss_german_de_pairs.parquet"
# i4ds/swiss-german-city-sentences_val: 960 sentences, German + all 8 dialects (licence not stated on the card)
curl -sL -o city.parquet "$HF/i4ds/swiss-german-city-sentences_val/resolve/main/data/train-00000-of-00001.parquet"
# statworx/swiss-dialects: ArchiMob dialect sentences labelled BE/BS/LU/ZH (dialect-ID training only), CC BY-NC 4.0
curl -sL -o statworx.parquet "$HF/statworx/swiss-dialects/resolve/main/data/train-00000-of-00001-70a98163b61f1b71.parquet"
# mischeiwiller/swiss-german-text: 103k gsw texts (Leipzig web 100k, als-wiki, Tatoeba), CC BY-SA 4.0 (mono only)
curl -sL -o sgtext.parquet "$HF/mischeiwiller/swiss-german-text/resolve/main/data/swiss-german-text.parquet"

# ---- extra real sources (prep_extra.py; details + licences in translation/data_gen/DATA_SOURCES.md) ----
OPUS=https://object.pouta.csc.fi
mkdir -p opus_tatoeba opus_wikimedia opus_wikimedia_2021 gsw_eval noah kenshiii did_ch leipzig_hf gdi2017 archimob_r1 ortschaften
# OPUS Tatoeba v2023-04-12 de-gsw: 96 human pairs, no dialect label, CC BY 2.0 FR
curl -sL -o opus_tatoeba/de-gsw.zip "$OPUS/OPUS-Tatoeba/v2023-04-12/moses/de-gsw.txt.zip"
# OPUS wikimedia (Wikipedia ContentTranslation) de-gsw: 1149 (v20230407) + 996 (v20210402) pairs, mostly overlapping, CC BY-SA
curl -sL -o opus_wikimedia/de-gsw.zip "$OPUS/OPUS-wikimedia/v20230407/moses/de-gsw.txt.zip"
curl -sL -o opus_wikimedia_2021/de-gsw.zip "$OPUS/OPUS-wikimedia/v20210402/moses/de-gsw.txt.zip"
for d in opus_tatoeba opus_wikimedia opus_wikimedia_2021; do (cd "$d" && unzip -oq de-gsw.zip); done
# mischeiwiller/gsw-eval: probe_gsw_de.jsonl = 334 newer Tatoeba gsw-de pairs (+ LID splits), CC BY-SA 4.0 (Tatoeba: CC BY 2.0 FR)
for f in probe_gsw_de.jsonl lid_train.jsonl lid_test.jsonl; do curl -sL -o "gsw_eval/$f" "$HF/mischeiwiller/gsw-eval/resolve/main/$f"; done
# jvamvas/noah-corpus: NOAH's Corpus, 7.3k gsw sentences (blick/blog/swatch/schobinger=ZH/wiki); "all rights reserved by the authors" -> research use, mono only
curl -sL -o noah/dataset.jsonl "$HF/jvamvas/noah-corpus/resolve/main/dataset.jsonl"
# Kenshiii/swiss-german-dialect: 100 forum Q&A entries in gsw, MIT, mono only
curl -sL -o kenshiii/swiss-german-dialect.jsonl "$HF/Kenshiii/swiss-german-dialect/resolve/main/swiss-german-dialect.jsonl"
# ashabrawy/did-ch_DE: 1047 gsw/de news-style pairs, NO licence / provenance stated -> only with prep_extra.py --include-unlicensed
curl -sL -o did_ch/train.parquet "$HF/ashabrawy/did-ch_DE/resolve/main/data/train-00000-of-00001.parquet"
# statworx/leipzip-swiss: Leipzig gsw_wikipedia_2021 sentences (600k rows, 46 MB), CC BY-NC, mono only
curl -sL -o leipzig_hf/train.parquet "$HF/statworx/leipzip-swiss/resolve/main/data/train-00000-of-00001-0d60107f007bed33.parquet"
# VarDial 2017 GDI training data (ArchiMob utterances, 14.5k, labels BE/BS/LU/ZH), repo MIT, data from ArchiMob (CC BY-NC-SA)
curl -sL -o gdi2017/GDI-TRAIN.txt.gz https://raw.githubusercontent.com/simon-clematide/GDI-task-2017/master/GDI-official-training-data/GDI-TRAIN.txt.gz
# ArchiMob Release 1 (Zenodo 1158572): 43 transcribed interviews, 528k tokens, speaker canton -> dialect, CC BY-NC-ND 4.0, 5.5 MB
curl -sL -o archimob_r1/ArchiMob_Release1_160812.zip "https://zenodo.org/api/records/1158572/files/ArchiMob_Release1_160812.zip/content"
(cd archimob_r1 && unzip -oq ArchiMob_Release1_160812.zip)
# i4ds/ortschaften_per_dialect: place names per dialect region (helper for mapping locations -> dialect), licence not stated
curl -sL -o ortschaften/ortschaften_per_dialect.json "$HF/i4ds/ortschaften_per_dialect/resolve/main/ortschaften_per_dialect.json"

ls -la "$DATA/raw"
cd "$DATA"
"$PY" "$REPO/translation/scripts/prep_real.py" raw data/real
"$PY" "$REPO/translation/scripts/prep_mix.py" "$REPO/translation" data/real data/mix
# extra pairs -> data/extra/{train,test}.jsonl, dialect mono -> data/mono/<dialect>.txt (needs data/real + data/mix for dedupe)
"$PY" -I "$REPO/translation/scripts/prep_extra.py" "$DATA"
# dialect-ID classifier used by eval/run_eval.py -> ~/apertus-data/models/dialect_id.joblib
"$PY" "$REPO/translation/eval/dialect_id.py" train
