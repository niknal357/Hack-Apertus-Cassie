"""How much of the measured error is the test set's fault?

Each question was written for one page, but CSS repeats text across pages (shared FAQs, hub
pages, agency pages). A pick counts as wrong in run_eval.py whenever it is not that exact page,
even if the picked page holds the same sentence. This script recounts the top pick as correct
when the picked page contains the question's evidence quote word for word.

    python check_labels.py --kb <css-website-knowledge> results/results_8b_api-only.json ...
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from crawl import need_crawl

HERE = Path(__file__).parent


def norm(text: str) -> str:
    return re.sub(r"[^a-zäöüàâéèêçïôûß0-9]+", " ", text.lower()).strip()


def evidence_by_question() -> dict:
    out = {}
    for f in sorted((HERE / "testset").glob("questions_part*.jsonl")):
        for line in open(f, encoding="utf-8"):
            r = json.loads(line)
            if r.get("skip"):
                continue
            out[r["q_plain"]] = r.get("evidence_plain") or ""
            out[r["q_hard"]] = r.get("evidence_hard") or ""
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kb", required=True)
    ap.add_argument("results", nargs="+")
    args = ap.parse_args()
    kb = Path(args.kb)
    need_crawl(kb)
    evidence = evidence_by_question()
    pages: dict = {}

    def body(rel: str) -> str:
        if rel not in pages:
            try:
                pages[rel] = norm((kb / rel).read_text(encoding="utf-8"))
            except OSError:
                pages[rel] = ""
        return pages[rel]

    for path in args.results:
        d = json.load(open(path, encoding="utf-8"))
        rows = d["rows"]
        usable = exact = lenient = 0
        by_kind: dict = {}
        for r in rows:
            quote = norm(evidence.get(r["q"], ""))
            # only questions whose quote is still found on its own page can be judged this way
            if len(quote) < 20 or quote not in body(r["gold"]):
                continue
            usable += 1
            is_exact = r["top"] == r["gold"]
            is_lenient = is_exact or quote in body(r["top"])
            exact += is_exact
            lenient += is_lenient
            k = by_kind.setdefault(r["kind"], [0, 0, 0])
            k[0] += 1
            k[1] += is_exact
            k[2] += is_lenient
        print(f"\n{path}  ({d['model']}, {d['pages']} pages)")
        print(f"  questions whose quote is still on its page: {usable} of {len(rows)}")
        if not usable:
            continue
        print(f"  top pick is the exact page:                 {exact / usable:.0%}")
        print(f"  top pick holds the same sentence:           {lenient / usable:.0%}")
        for kind, (n, e, l) in by_kind.items():
            print(f"    {kind:<9} n={n:<3} exact {e / n:.0%}, same sentence {l / n:.0%}")


if __name__ == "__main__":
    main()
