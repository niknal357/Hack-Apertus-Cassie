#!/usr/bin/env python3
"""Validate source shards and dialect translation parts. Stdlib only.

  python3 validate.py source s01        # sources/s01.jsonl
  python3 validate.py part be s01       # _parts/be/s01.jsonl against sources/s01.jsonl
  python3 validate.py all               # every source and every part that exists (summary)
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

DS = Path(__file__).resolve().parent.parent
DIALECTS = ["ag", "be", "bs", "gr", "lu", "sg", "vs", "zh"]
N = 250
# Standard German word forms that are normally not Swiss German dialect (warning only).
STD = {"nicht", "ist", "sind", "haben", "hatte", "hatten", "war", "waren", "wurde", "wurden", "gewesen",
       "etwas", "nichts", "auch", "kann", "kommt", "heute", "wir", "können", "möchte", "gibt", "nein",
       "schon", "habe", "bin", "meine", "einen", "keine"}
# forms that do exist in some dialects, so they are not flagged there
STD_OK = {"vs": {"wir", "sind"}, "bs": {"sind"}, "gr": {"sind"}}


def digits(s):
    return Counter(re.findall(r"\d+", s))


def norm(s):
    return re.sub(r"[^a-zäöüéèà0-9 ]", "", s.lower()).strip()


def load(path, errs):
    rows = []
    if not path.exists():
        errs.append(f"missing file {path}")
        return rows
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as e:
            errs.append(f"line {n}: invalid JSON ({e})")
    return rows


def check_source(shard):
    errs, warns = [], []
    slug = json.loads((DS / "sources" / "domains.json").read_text(encoding="utf-8"))[shard][0]
    rows = load(DS / "sources" / f"{shard}.jsonl", errs)
    want = [f"{shard}-{i:04d}" for i in range(1, N + 1)]
    got = [r.get("id") for r in rows]
    if got != want:
        missing = [i for i in want if i not in set(got)]
        errs.append(f"ids: expected {N} sequential ids {want[0]}..{want[-1]}, got {len(got)}; "
                    f"first missing: {missing[:3]}")
    seen = {}
    lens = []
    for r in rows:
        de = r.get("de", "")
        i = r.get("id")
        if not isinstance(de, str) or not de.strip():
            errs.append(f"{i}: empty de")
            continue
        if r.get("domain") != slug:
            errs.append(f"{i}: domain must be '{slug}'")
        if "ß" in de:
            errs.append(f"{i}: contains ß (Swiss spelling uses ss)")
        if de != de.strip() or "\n" in de:
            errs.append(f"{i}: leading/trailing whitespace or newline")
        w = len(de.split())
        lens.append(w)
        if w < 1 or w > 36:
            errs.append(f"{i}: {w} words (allowed 1-36)")
        k = norm(de)
        if k in seen:
            errs.append(f"{i}: duplicate of {seen[k]}")
        seen[k] = i
    if rows:
        q = sum(r.get("de", "").rstrip().endswith("?") for r in rows) / len(rows)
        num = sum(bool(digits(r.get("de", ""))) for r in rows) / len(rows)
        starts = Counter(" ".join(r.get("de", "").split()[:3]).lower() for r in rows)
        for s, c in starts.items():
            if c > 6:
                warns.append(f"{c} sentences start with '{s}' (vary the frames)")
        print(f"  lines={len(rows)} questions={q:.0%} with_digits={num:.0%} "
              f"short<=6w={sum(x <= 6 for x in lens) / len(lens):.0%} long>=16w={sum(x >= 16 for x in lens) / len(lens):.0%}")
        if q < 0.12 and shard not in ("s24",):
            warns.append(f"only {q:.0%} questions (target about 20 %)")
    return errs, warns


def check_part(d, shard):
    errs, warns = [], []
    src = load(DS / "sources" / f"{shard}.jsonl", errs)
    rows = load(DS / "_parts" / d / f"{shard}.jsonl", errs)
    by = {}
    for r in rows:
        if r.get("id") in by:
            errs.append(f"{r.get('id')}: duplicate id")
        by[r.get("id")] = r
    src_ids = [s["id"] for s in src]
    unknown = [i for i in by if i not in set(src_ids)]
    if unknown:
        errs.append(f"unknown ids: {unknown[:5]}")
    missing = [i for i in src_ids if i not in by]
    if missing:
        errs.append(f"{len(missing)} ids missing, first: {missing[:3]}")
    elif [r.get("id") for r in rows] != src_ids:
        errs.append("order differs from source")
    okstd = STD - STD_OK.get(d, set())
    stdhits = Counter()
    same = 0
    for s in src:
        r = by.get(s["id"])
        if not r:
            continue
        g = r.get("gsw", "")
        i = s["id"]
        if not isinstance(g, str) or not g.strip():
            errs.append(f"{i}: empty gsw")
            continue
        if r.get("confidence") not in ("high", "medium", "low"):
            errs.append(f"{i}: confidence must be high|medium|low")
        if digits(g) != digits(s["de"]):
            errs.append(f"{i}: digits differ from source ({dict(digits(s['de']))} vs {dict(digits(g))})")
        if "ß" in g:
            errs.append(f"{i}: contains ß")
        if g != g.strip() or "\n" in g:
            errs.append(f"{i}: leading/trailing whitespace or newline")
        if s["de"].rstrip()[-1:] in "?!" and g.rstrip()[-1:] != s["de"].rstrip()[-1:]:
            errs.append(f"{i}: final punctuation differs from source")
        ratio = len(g) / max(1, len(s["de"]))
        if len(s["de"]) > 25 and not 0.5 <= ratio <= 1.7:
            warns.append(f"{i}: length ratio {ratio:.2f}, check for dropped or added content")
        if norm(g) == norm(s["de"]) and len(g.split()) > 3:
            same += 1
            warns.append(f"{i}: identical to the Standard German source")
        hits = [w for w in re.findall(r"[a-zäöü]+", g.lower()) if w in okstd]
        if hits:
            stdhits.update(hits)
            if len(hits) >= 2:
                warns.append(f"{i}: Standard German forms {sorted(set(hits))}: {g}")
    if stdhits:
        warns.append("Standard German word forms in file: " + ", ".join(f"{w}×{c}" for w, c in stdhits.most_common(15)))
    if rows:
        c = Counter(r.get("confidence") for r in rows)
        print(f"  lines={len(rows)}/{len(src)} confidence={dict(c)}")
    return errs, warns


def report(name, errs, warns, quiet=False):
    if not quiet:
        for w in warns[:40]:
            print("  WARN", w)
        for e in errs[:60]:
            print("  ERROR", e)
    print(f"{name}: {'OK' if not errs else 'FAILED'} ({len(errs)} errors, {len(warns)} warnings)")
    return not errs


def main(a):
    if len(a) == 2 and a[0] == "source":
        return report(f"source {a[1]}", *check_source(a[1]))
    if len(a) == 3 and a[0] == "part":
        return report(f"part {a[1]} {a[2]}", *check_part(a[1], a[2]))
    if a == ["all"]:
        ok = True
        for p in sorted((DS / "sources").glob("s*.jsonl")):
            ok &= report(f"source {p.stem}", *check_source(p.stem), quiet=True)
        for d in DIALECTS:
            for p in sorted((DS / "_parts" / d).glob("s*.jsonl")):
                ok &= report(f"part {d} {p.stem}", *check_part(d, p.stem), quiet=True)
        return ok
    print(__doc__)
    return False


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1:]) else 1)
