#!/usr/bin/env python3
"""Draw a random review sample from the translated parts.

  python3 scripts/sample_for_review.py NAME SEED N_PER_DIALECT [dialect ...]

Writes qa/samples/NAME.jsonl with {"id","dialect","domain","de","gsw","confidence"}; ids are "<dialect>-<source_id>".
Stratified: N_PER_DIALECT lines per dialect, spread over all available shards.
"""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate import DIALECTS, DS, load  # noqa: E402


def main(name, seed, n, dialects):
    rng = random.Random(int(seed))
    out = []
    for d in dialects or DIALECTS:
        pool = []
        for part in sorted((DS / "_parts" / d).glob("s*.jsonl")):
            src = {r["id"]: r for r in load(DS / "sources" / f"{part.stem}.jsonl", [])}
            rows = [r for r in load(part, []) if r.get("id") in src]
            rng.shuffle(rows)
            pool.append([(src[r["id"]], r) for r in rows])
        picked = []
        while len(picked) < int(n) and any(pool):
            for p in pool:  # round-robin over shards
                if p and len(picked) < int(n):
                    picked.append(p.pop())
        for s, r in picked:
            out.append({"id": f"{d}-{r['id']}", "dialect": d, "domain": s["domain"], "de": s["de"],
                        "gsw": r["gsw"], "confidence": r.get("confidence")})
    path = DS / "qa" / "samples" / f"{name}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out), encoding="utf-8")
    print(path, len(out), "lines")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:])
