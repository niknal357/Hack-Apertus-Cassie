"""Draw a fixed, stratified sample of crawled German pages to write test questions for.

Usage: python make_sample.py <path to css-website-knowledge>
Writes testset/sample_part{1,2,3}.txt (one page file per line, relative to the knowledge folder).
"""
import json, random, sys
from pathlib import Path

kb = Path(sys.argv[1])
rows = [json.loads(l) for l in open(kb / "manifest.jsonl", encoding="utf-8")]
de = [r for r in rows if r["lang"] == "de" and r["words"] >= 150]

def stratum(r):
    f = r["file"]
    if "/schnell-erledigt/agenturen/" in f:
        return "agency"
    if "/privatkunden/richtig-versichert/" in f:
        return "insurance"
    if "/privatkunden/schnell-erledigt/" in f:
        return "service"
    if "/meine-gesundheit/autor/" in f:
        return "author"
    if "/privatkunden/meine-gesundheit/" in f:
        return "health"
    return "other"

quota = {"insurance": 39, "service": 21, "health": 18, "other": 6, "agency": 0, "author": 0}
rng = random.Random(20261204)
picked = []
for name, n in quota.items():
    pool = sorted(r["file"] for r in de if stratum(r) == name)
    picked += rng.sample(pool, min(n, len(pool)))
    print(name, len(pool), "->", min(n, len(pool)))
rng.shuffle(picked)
out = Path(__file__).parent / "testset"
for i in range(3):
    part = picked[i::3]
    (out / f"sample_part{i + 1}.txt").write_text("\n".join(part) + "\n", encoding="utf-8")
    print("part", i + 1, len(part))
