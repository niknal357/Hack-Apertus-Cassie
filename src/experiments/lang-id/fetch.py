"""Fetch / sample the audio for the language-ID benchmark. Writes a manifest; no audio goes into the repo.

Usage:  python fetch.py            (from anywhere; see LANG_ID_ROOT below)
Output: research/lang-id/data/manifest.jsonl  (one line per clip: clip, set, true, dialect, speaker, path)
        research/lang-id/data/fleurs/<lang>/*.wav  (60 FLEURS test clips per language, CC-BY-4.0)

Sets:
  css    10 CSS recordings (research/challenge-repos/basel-css/data/*.wav): 8 Swiss German, 2 French (03, 04)
  fhnw   FHNW All Swiss German Dialects Test Set (MIT), 25 clips per dialect region, distinct speakers first, seed 0
  fleurs google/fleurs test split, de_de fr_fr it_it en_us, 60 clips each (seed 0), from data/<lang>/audio/test.tar.gz
"""
import csv
import io
import json
import os
import random
import tarfile
from collections import defaultdict
from pathlib import Path

import numpy as np
import soundfile as sf

# The data and the models are not in the repository. LANG_ID_ROOT: the folder that holds research/
# (default: the folder the repository lies in).
ROOT = Path(os.environ.get("LANG_ID_ROOT", Path(__file__).resolve().parents[4]))
DATA = ROOT / "research" / "lang-id" / "data"
CSS = ROOT / "research" / "challenge-repos" / "basel-css" / "data"
FHNW = ROOT / "research" / "dialect-id" / "data" / "asgdts" / "Clickworker_Test_Set"
PER_REGION, PER_LANG = 25, 60

# canton -> dialect region (BS speakers are labelled BL in this set)
REGION = {"BL": "Basel", "BE": "Bern", "FR": "Bern", "SO": "Bern", "ZH": "Zuerich", "SH": "Zuerich",
          "SG": "Ostschweiz", "TG": "Ostschweiz", "GL": "Ostschweiz", "LU": "Innerschweiz", "ZG": "Innerschweiz",
          "SZ": "Innerschweiz", "UR": "Innerschweiz", "NW": "Innerschweiz", "VS": "Wallis", "GR": "Graubuenden",
          "AG": "Aargau"}


def css_rows():
    for wav in sorted(CSS.glob("*.wav")):
        region = wav.stem.split("_")[1]
        lang = "fr" if region == "french" else "de"
        yield {"clip": wav.stem, "set": "css", "true": lang, "dialect": None if lang == "fr" else region,
               "speaker": wav.stem, "path": str(wav)}


def fhnw_rows():
    rng = random.Random(0)
    by_region = defaultdict(list)
    with open(FHNW / "all.tsv", encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            by_region[REGION[r["accent"]]].append(r)
    for region in sorted(by_region):
        rows = by_region[region]
        rng.shuffle(rows)
        picked, seen = [], set()
        for r in rows:  # one clip per speaker first
            if r["client_id"] not in seen:
                picked.append(r); seen.add(r["client_id"])
        picked += [r for r in rows if r not in picked]
        for r in picked[:PER_REGION]:
            yield {"clip": r["path"].rsplit(".", 1)[0], "set": "fhnw", "true": "de", "dialect": region,
                   "speaker": r["client_id"], "path": str(FHNW / "clips" / r["path"])}


def fleurs_rows():
    from huggingface_hub import hf_hub_download
    for code, lang in (("de_de", "de"), ("fr_fr", "fr"), ("it_it", "it"), ("en_us", "en")):
        out = DATA / "fleurs" / lang
        out.mkdir(parents=True, exist_ok=True)
        tsv = hf_hub_download("google/fleurs", f"data/{code}/test.tsv", repo_type="dataset")
        names = sorted({line.split("\t")[1] for line in open(tsv, encoding="utf-8") if line.strip()})
        want = set(random.Random(0).sample(names, PER_LANG))
        if len(list(out.glob("*.wav"))) < PER_LANG:
            tar = hf_hub_download("google/fleurs", f"data/{code}/audio/test.tar.gz", repo_type="dataset")
            with tarfile.open(tar) as t:
                for m in t:
                    name = m.name.rsplit("/", 1)[-1]
                    if m.isfile() and name in want:
                        x, sr = sf.read(io.BytesIO(t.extractfile(m).read()), dtype="float32")
                        sf.write(out / (Path(name).stem + ".wav"), x, sr)
        for wav in sorted(out.glob("*.wav")):
            yield {"clip": f"fleurs_{lang}_{wav.stem}", "set": "fleurs", "true": lang, "dialect": None,
                   "speaker": None, "path": str(wav)}


if __name__ == "__main__":
    DATA.mkdir(parents=True, exist_ok=True)
    rows = list(css_rows()) + list(fhnw_rows()) + list(fleurs_rows())
    with open(DATA / "manifest.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    counts = defaultdict(int)
    for r in rows:
        counts[(r["set"], r["true"])] += 1
    print(dict(counts))
