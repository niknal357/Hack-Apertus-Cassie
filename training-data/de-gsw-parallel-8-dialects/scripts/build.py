#!/usr/bin/env python3
"""Build the labelled training files from sources/ and _parts/. Stdlib only, deterministic.

  python3 scripts/build.py

Per dialect folder it writes
  pairs/{train,valid,test}.jsonl      labelled sentence pairs (one JSON object per line)
  chat/{train,valid,test}.jsonl.gz    chat-format examples for LoRA / fine-tuning (same format as
                                      translation/scripts/prep_real.py: system / user / assistant + meta)
and a dataset-wide stats.json. Parts with errors other than missing lines are skipped; unfinished parts contribute the lines they have.
"""
import gzip
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate import DS, check_part, load  # noqa: E402

DIALECTS = {  # code: (folder, dialect name used in the system prompt, region)
    "ag": ("ag-aargau", "Aargauerdeutsch", "Aargau"),
    "be": ("be-bern", "Berndeutsch", "Bern"),
    "bs": ("bs-basel", "Baseldeutsch", "Basel"),
    "gr": ("gr-graubuenden", "Bündnerdeutsch", "Graubünden (Chur)"),
    "lu": ("lu-luzern", "Luzerndeutsch", "Luzern"),
    "sg": ("sg-st-gallen", "St. Galler Deutsch", "St. Gallen"),
    "vs": ("vs-wallis", "Walliserdeutsch", "Wallis"),
    "zh": ("zh-zuerich", "Zürichdeutsch", "Zürich"),
}
GENERATOR = "DeepSeek"
VERSION = "v1"


def split_of(source_id: str) -> str:
    """Split by source sentence, so the same sentence never sits in train for one dialect and in test for another."""
    h = int(hashlib.sha1(source_id.encode()).hexdigest(), 16) % 100
    return "test" if h < 3 else "valid" if h < 6 else "train"


def chat(direction, name, src, tgt, meta):
    system = f"Übersetze ins {name}." if direction == "de2gsw" else "Übersetze ins Hochdeutsche."
    return {"messages": [{"role": "system", "content": system},
                         {"role": "user", "content": src},
                         {"role": "assistant", "content": tgt}],
            "meta": dict(meta, dir=direction)}


def main():
    reviews = {}  # (dialect, source_id) -> review status, written by scripts/apply_reviews.py
    rv = DS / "qa" / "review_status.json"
    if rv.exists():
        reviews = {tuple(k.split("|")): v for k, v in json.loads(rv.read_text(encoding="utf-8")).items()}
    stats = {"version": VERSION, "dialects": {}, "skipped_parts": []}
    domains = Counter()
    for d, (folder, name, region) in DIALECTS.items():
        rows = defaultdict(list)
        conf = Counter()
        for part in sorted((DS / "_parts" / d).glob("s*.jsonl")):
            shard = part.stem
            errs, _ = check_part(d, shard)
            errs = [e for e in errs if "ids missing" not in e]  # unfinished parts: keep the lines that exist
            if errs:
                stats["skipped_parts"].append(f"{d}/{shard}: {errs[0]}")
                continue
            src = {r["id"]: r for r in load(DS / "sources" / f"{shard}.jsonl", [])}
            for r in load(part, []):
                s = src[r["id"]]
                sp = split_of(r["id"])
                rows[sp].append({
                    "id": f"{d}-{r['id']}", "source_id": r["id"], "split": sp,
                    "src_lang": "de-CH", "tgt_lang": "gsw", "dialect": d, "dialect_name": name, "region": region,
                    "domain": s["domain"], "de": s["de"], "gsw": r["gsw"],
                    "confidence": r["confidence"], "has_numbers": bool(re.search(r"\d", s["de"])),
                    "n_words_de": len(s["de"].split()),
                    "review": reviews.get((d, r["id"]), "not_reviewed"),
                    "origin": "synthetic", "generator": GENERATOR, "dataset_version": VERSION,
                })
                conf[r["confidence"]] += 1
                if d == "zh":
                    domains[s["domain"]] += 1
        if not rows:
            continue
        out = DS / folder
        (out / "pairs").mkdir(parents=True, exist_ok=True)
        (out / "chat").mkdir(parents=True, exist_ok=True)
        for sp in ("train", "valid", "test"):
            rs = rows[sp]
            with open(out / "pairs" / f"{sp}.jsonl", "w", encoding="utf-8") as f:
                for r in rs:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            with gzip.GzipFile(out / "chat" / f"{sp}.jsonl.gz", "w", mtime=0) as g:
                for r in rs:
                    meta = {"id": r["id"], "dialect": d, "domain": r["domain"], "confidence": r["confidence"],
                            "review": r["review"], "source": f"synthetic-deepseek-{VERSION}"}
                    ex = [chat("de2gsw", name, r["de"], r["gsw"], meta)]
                    if sp == "train":  # reverse direction only for training, as in prep_real.py
                        ex.append(chat("gsw2de", name, r["gsw"], r["de"], meta))
                    for e in ex:
                        g.write((json.dumps(e, ensure_ascii=False) + "\n").encode("utf-8"))
        stats["dialects"][d] = {"folder": folder, "name": name, "pairs": sum(len(v) for v in rows.values()),
                                **{sp: len(rows[sp]) for sp in ("train", "valid", "test")},
                                "confidence": dict(conf)}
        print(d, stats["dialects"][d])
    stats["total_pairs"] = sum(v["pairs"] for v in stats["dialects"].values())
    stats["domains_zh"] = dict(sorted(domains.items()))
    (DS / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("total pairs:", stats["total_pairs"], "| skipped parts:", len(stats["skipped_parts"]))


if __name__ == "__main__":
    main()
