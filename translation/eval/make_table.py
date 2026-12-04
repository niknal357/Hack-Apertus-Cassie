"""Print a markdown comparison table from ~/apertus-data/evals/*/summary.json (optionally filtered by substring).

python make_table.py [filter ...]
"""
import json, sys
from pathlib import Path

DIALECTS = ["ag", "be", "bs", "gr", "lu", "sg", "vs", "zh"]
rows = []
for p in sorted((Path.home() / "apertus-data/evals").glob("*/summary.json")):
    if sys.argv[1:] and not any(f in p.parent.name for f in sys.argv[1:]):
        continue
    s = json.loads(p.read_text())
    d = s["by_dir"].get("de2gsw", s["overall"]); per = s["by_dir_dialect"].get("de2gsw", {})
    o = s["overall"]
    rows.append([s["name"], o["n"], d.get("macro_chrf++", d["chrf++"]), d.get("macro_bleu", d["bleu"]),
                 d.get("worst_dialect", "-")] + [per.get(x, {}).get("chrf++", "-") for x in DIALECTS] +
                [o["numbers_preserved"], o["dialect_id_acc"], o["identical_to_source"],
                 s["latency_s"]["mean"], s["latency_s"]["p95"]])
hdr = ["run", "n", "macro chrF++", "macro BLEU", "worst"] + [f"{x}" for x in DIALECTS] + \
      ["numbers kept", "dialect-ID", "identical", "lat mean s", "lat p95 s"]
print("| " + " | ".join(hdr) + " |\n" + "|---" * len(hdr) + "|")
for r in rows:
    print("| " + " | ".join(str(x) for x in r) + " |")
