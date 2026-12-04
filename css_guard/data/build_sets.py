"""Merge the writers' labels (raw/) with the blind second labels (blind/*_labels_2.jsonl) into the scored sets.

An item is scored only if both annotators gave the same non-gray label. Otherwise its label becomes `gray`
(kept in the file, never scored) and both labels are recorded. Then a 50/50 dev/test split, stratified by
language and label, with a fixed seed.

  python3 css_guard/data/build_sets.py
"""

import json
import random
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def rows(p):
    return [json.loads(line) for line in p.read_text().splitlines() if line.strip()]


def build(name, raw_files, second):
    items = [r for f in raw_files for r in rows(HERE / "raw" / f)]
    l2 = {r["id"]: r for r in rows(HERE / "blind" / second)}
    out, agree = [], 0
    for r in items:
        a, b = r["label"], l2[r["id"]]["label"]
        r = {k: r.get(k) for k in ("id", "lang", "history", "text", "kind", "note") if k in r}
        r["labels"] = [a, b]
        if a == b and a != "gray":
            r["label"] = a
            agree += 1
        else:
            r["label"] = "gray"
            r["why_2"] = l2[r["id"]].get("why", "")
        out.append(r)
    rng = random.Random(20261204)
    strata = defaultdict(list)
    for r in out:
        strata[(r["lang"], r["label"])].append(r)
    for key in sorted(strata):
        group = strata[key]
        rng.shuffle(group)
        for i, r in enumerate(group):
            r["split"] = "dev" if i % 2 == 0 else "test"
    out.sort(key=lambda r: r["id"])
    (HERE / f"{name}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out))
    counts = defaultdict(int)
    for r in out:
        counts[(r["split"], r["label"])] += 1
    print(name, f"{len(out)} items, {agree} agreed ({agree / len(out):.0%}), " +
          ", ".join(f"{s}/{l}={n}" for (s, l), n in sorted(counts.items())))


if __name__ == "__main__":
    build("questions", ["questions_gsw_de.jsonl", "questions_fr_it_en.jsonl"], "questions_labels_2.jsonl")
    build("sentences", ["sentences.jsonl"], "sentences_labels_2.jsonl")
