"""Is the digest knowledge good enough to answer customers from?

Checks that need no model:
  1. Does every fact, question and process carry a source of its own?
  2. Do the cited css.ch addresses exist in the crawl (or are they made up)?
  3. Is every amount (CHF) and percentage on a card found in the page or PDF it cites?

    python check_knowledge.py --kb <css-website-knowledge> [--cards cards.jsonl] [--out report.json]
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import cards as C
from crawl import need_crawl

AMOUNT = re.compile(r"chf\s?([\d'’]+(?:\.\d+)?)|(\d+(?:[.,]\d+)?)\s?%", re.I)


def norm_url(u: str) -> str:
    return re.sub(r"[#?].*$", "", u.strip()).rstrip("/").lower().replace("http://", "https://")


def norm_text(t: str) -> str:
    t = t.lower().replace(" ", " ").replace(" ", " ").replace(" ", " ")
    t = re.sub(r"(?<=\d)['’`´′ ](?=\d{3}(?!\d))", "", t)       # 2'500 and 2 500 -> 2500
    return re.sub(r"(?<=\d),(?=\d)", ".", t)                    # 10,5 -> 10.5


def numbers_of(text: str) -> list:
    out = []
    for chf, pct in AMOUNT.findall(text):
        if chf:
            v = re.sub(r"['’]", "", chf).rstrip(".")
            if v:
                out.append(("chf", v))
        else:
            out.append(("pct", pct.replace(",", ".")))
    return out


def found(kind: str, value: str, source: str) -> bool:
    v = re.escape(value)
    if kind == "chf":
        # 300 also matches 300.00 / 300.– ; 70.80 must match exactly
        return re.search(rf"(?<![\d.]){v}(?:\.00|\.–|\.-)?(?![\d])", source) is not None
    return re.search(rf"(?<![\d.]){v}(?:\.0)?\s?(?:%|prozent|percent)", source) is not None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kb", required=True)
    ap.add_argument("--cards", default=None, help="cards.jsonl; built from the digests if left out")
    ap.add_argument("--out", default=None)
    ap.add_argument("--examples", type=int, default=3)
    args = ap.parse_args()
    kb = Path(args.kb)
    need_crawl(kb)
    cards = ([json.loads(l) for l in open(args.cards, encoding="utf-8")] if args.cards else C.build(kb))

    local = {}
    for name in ("manifest.jsonl", "pdf_manifest.jsonl"):
        for line in open(kb / name, encoding="utf-8"):
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            local[norm_url(r["url"])] = r["file"].replace("\\", "/")
    texts: dict = {}

    def text_of(url: str):
        f = local.get(norm_url(url))
        if f is None:
            return None
        if f not in texts:
            try:
                texts[f] = norm_text((kb / f).read_text(encoding="utf-8"))
            except OSError:
                texts[f] = None
        return texts[f]

    spoken = [c for c in cards if c["kind"] in ("fact", "qa", "process")]
    per = defaultdict(Counter)
    unknown_urls, examples = Counter(), defaultdict(list)
    for c in spoken:
        t = per[c["topic"][:2]]
        t["cards"] += 1
        t["own source"] += bool(c["sources"]) and not c.get("source_inherited")
        t["source from the line before"] += bool(c.get("source_inherited"))
        t["no source"] += not c["sources"]
        for s in c["sources"]:
            u = norm_url(s["url"])
            if "css.ch" in u and u not in local and re.search(r"www\.css\.ch/(de|fr|it|en|content)/", u):
                unknown_urls[(c["topic"][:2], s["url"])] += 1
        nums = numbers_of(norm_text(c["text"]))
        if not nums or not c["sources"] or c.get("source_inherited"):
            continue
        srcs = [text_of(s["url"]) for s in c["sources"]]
        srcs = [s for s in srcs if s]
        if not srcs:
            continue
        missing = [(k, v) for k, v in nums if not any(found(k, v, s) for s in srcs)]
        key = "qa" if c["kind"] == "qa" else "fact"
        t[f"{key} cards with numbers, checked"] += 1
        t[f"{key} numbers"] += len(nums)
        t[f"{key} numbers not in the cited source"] += len(missing)
        if missing:
            t[f"{key} cards with a number not in the cited source"] += 1
            examples[(c["topic"][:2], key)].append(
                {"id": c["id"], "missing": [f"{'CHF ' if k == 'chf' else ''}{v}{'%' if k == 'pct' else ''}" for k, v in missing],
                 "text": c["text"][:260], "sources": [s["url"] for s in c["sources"]][:2]})

    cols = ["cards", "own source", "source from the line before", "no source",
            "fact cards with numbers, checked", "fact cards with a number not in the cited source",
            "qa cards with numbers, checked", "qa cards with a number not in the cited source"]
    short = ["cards", "own src", "prev src", "no src", "facts chk", "facts bad", "qa chk", "qa bad"]
    print("digest " + " ".join(f"{s:>9}" for s in short))
    total = Counter()
    for d in sorted(per):
        total.update(per[d])
        print(f"{d:<6} " + " ".join(f"{per[d][c]:>9}" for c in cols))
    print(f"{'all':<6} " + " ".join(f"{total[c]:>9}" for c in cols))
    fb, fc = total[cols[5]], total[cols[4]]
    qb, qc = total[cols[7]], total[cols[6]]
    print(f"\nfact and process cards with a number that is not in the cited page or PDF: {fb} of {fc} ({fb / max(fc, 1):.0%})")
    print(f"question cards with a number that is not in the cited page or PDF:         {qb} of {qc} ({qb / max(qc, 1):.0%})")
    print(f"css.ch addresses cited but not in the crawl: {len(unknown_urls)}")
    for (d, u), n in unknown_urls.most_common(8):
        print(f"   digest {d}: {u} ({n}x)")
    for (d, key), ex in sorted(examples.items()):
        for e in ex[: args.examples]:
            print(f"\n[{d} {key}] {e['id']} missing {e['missing']}\n   {e['text']}\n   {e['sources']}")
    if args.out:
        json.dump({"per_digest": {d: dict(per[d]) for d in per}, "unknown_urls": [u for (_, u) in unknown_urls],
                   "examples": {f"{d} {k}": v for (d, k), v in examples.items()}},
                  open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
