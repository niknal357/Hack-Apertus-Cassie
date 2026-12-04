"""Check a translated part file against its source.

Usage: python scripts/validate_translation.py <dialect> <topic>      e.g.  be T1
Checks: same ids/order as sources/<topic>.jsonl, required fields, digits of `de` == digits of `gsw` (as multiset),
no digits / %, CHF, Fr. in `gsw_spoken`, no ß, dialect blacklist regexes from profiles/<d>_checks.json,
gsw not identical to de, length ratio sanity. Prints problems; exit code 1 if any hard error.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

DS = Path(__file__).resolve().parent.parent
REQ = ("id", "dialect", "gsw", "gsw_spoken", "confidence")


def nums(s: str) -> Counter:
    s = re.sub(r"(?<=\d)['’ ](?=\d{3}\b)", "", s)  # 1'500 / 1 500 -> 1500
    return Counter(re.findall(r"\d+", s))


def main(d: str, topic: str) -> int:
    src = [json.loads(l) for l in (DS / "sources" / f"{topic}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    part = DS / "text" / "parts" / f"{d}_{topic}.jsonl"
    out = [json.loads(l) for l in part.read_text(encoding="utf-8").splitlines() if l.strip()]
    checks = {}
    cp = DS / "profiles" / f"{d}_checks.json"
    if cp.exists():
        checks = json.loads(cp.read_text(encoding="utf-8"))
    bad = [re.compile(p) for p in checks.get("must_not_contain_regex", [])]
    errs, warns = [], []
    if [r["id"] for r in src] != [r.get("id") for r in out]:
        missing = {r["id"] for r in src} - {r.get("id") for r in out}
        errs.append(f"id list differs from source (source {len(src)}, part {len(out)}, missing {sorted(missing)[:10]})")
    by_id = {r["id"]: r for r in src}
    for r in out:
        i = r.get("id")
        s = by_id.get(i)
        for k in REQ:
            if not r.get(k):
                errs.append(f"{i}: missing {k}")
        if not s or any(not r.get(k) for k in REQ):
            continue
        if r["dialect"] != d:
            errs.append(f"{i}: dialect field {r['dialect']!r}")
        if nums(s["de"]) != nums(r["gsw"]):
            errs.append(f"{i}: numbers differ de={dict(nums(s['de']))} gsw={dict(nums(r['gsw']))}")
        if re.search(r"\d|%|\bCHF\b|\bFr\.", r["gsw_spoken"]):
            errs.append(f"{i}: gsw_spoken still has digits/symbols: {r['gsw_spoken']}")
        if "ß" in r["gsw"] + r["gsw_spoken"]:
            errs.append(f"{i}: contains ß")
        if r["confidence"] not in ("high", "medium", "low"):
            errs.append(f"{i}: confidence {r['confidence']!r}")
        if r["gsw"].strip().lower() == s["de"].strip().lower() and len(s["de"].split()) > 3:
            warns.append(f"{i}: gsw identical to Standard German")
        for p in bad:
            for f in ("gsw", "gsw_spoken"):
                m = p.search(r[f])
                if m:
                    errs.append(f"{i}: {f} has non-{d} form {m.group(0)!r} (/{p.pattern}/)")
        lr = len(r["gsw"]) / max(1, len(s["de"]))
        if not 0.6 <= lr <= 1.6:
            warns.append(f"{i}: length ratio {lr:.2f}")
    conf = Counter(r.get("confidence") for r in out)
    print(f"{d}_{topic}: {len(out)} lines, confidence {dict(conf)}, {len(errs)} errors, {len(warns)} warnings")
    for e in errs[:200]:
        print("ERR ", e)
    for w in warns[:50]:
        print("WARN", w)
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
