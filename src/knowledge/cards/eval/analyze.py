"""Paired comparison of each arm against `old` (same retriever, same question): wins, losses, exact two-sided sign test.

    python knowledge/cards/eval/analyze.py results          # original set: all, cleaned, core only
    python knowledge/cards/eval/analyze.py results_blind    # blind held-out set

"Cleaned" drops the new_topic group and every question that is a near-copy of a card `asks` line (word-set Jaccard
>= 0.5), because the same pipeline wrote both. Writes <dir>/paired.md. Standard library only.
"""
from __future__ import annotations

import json
import re
import sys
from math import comb
from pathlib import Path
from typing import Callable

HERE = Path(__file__).resolve().parent


def sign_p(w: int, l: int) -> float:
    """Exact two-sided binomial test of w wins vs l losses (ties dropped), p = 0.5."""
    n = w + l
    if n == 0:
        return 1.0
    k = min(w, l)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def words(s: str) -> set[str]:
    return set(re.findall(r"\w+", s.lower()))


def near_copies(qs: list[dict], thr: float = 0.5) -> set[str]:
    asks = [words(a) for c in json.loads((HERE.parent / "cards.json").read_text(encoding="utf-8"))["cards"]
            for a in c.get("asks", [])]
    out = set()
    for q in qs:
        w = words(q["q"])
        if any(len(w & a) / len(w | a) >= thr for a in asks if w | a):
            out.add(q["id"])
    return out


def main() -> None:
    d = HERE / (sys.argv[1] if len(sys.argv) > 1 else "results")
    summary = json.loads((d / "summary.json").read_text(encoding="utf-8"))
    qfile = HERE / ("blind/questions_blind.jsonl" if "blind" in d.name else "questions.jsonl")
    qs = [json.loads(l) for l in qfile.read_text(encoding="utf-8").splitlines() if l.strip()]
    near = near_copies(qs)
    subsets: dict[str, Callable[[dict], bool]] = {"all": lambda _q: True}
    if "blind" not in d.name:
        subsets["cleaned (no new_topic, no near-copy of an ask)"] = lambda q: q["group"] != "new_topic" and q["id"] not in near
        subsets["core only, cleaned"] = lambda q: q["group"] == "core" and q["id"] not in near
    qmap = {q["id"]: q for q in qs}
    lines = [f"# Paired comparison against `old` ({d.name})", "",
             f"Near-copies of an `asks` line (Jaccard >= 0.5): {len(near)} of {len(qs)}.", "",
             "Wins = new arm judged correct where old was not; losses = the reverse; p = exact two-sided sign test.", ""]
    for name, keep in subsets.items():
        lines += [f"## {name}", "", "| retriever / arm | n | correct old | correct arm | wins | losses | p | "
                  "CHF not in cards (old → arm) | wrong CHF (old → arm) | prompts w/ conflict (old → arm) |",
                  "|---|---|---|---|---|---|---|---|---|---|"]
        for key, v in summary.items():
            row, arm = key.split("/")
            if arm == "old":
                continue
            old = {r["id"]: r for r in summary[f"{row}/old"]["rows"]}
            rows = [r for r in v["rows"] if keep(qmap[r["id"]])]
            o = [old[r["id"]] for r in rows]
            w = sum(1 for r, x in zip(rows, o) if r["ok"] and not x["ok"])
            l_ = sum(1 for r, x in zip(rows, o) if x["ok"] and not r["ok"])
            cnt = lambda rs, f: sum(1 for r in rs if r[f])  # noqa: E731
            lines.append(
                f"| {row} / {arm} | {len(rows)} | {sum(bool(x['ok']) for x in o) / len(o):.3f} | "
                f"{sum(bool(r['ok']) for r in rows) / len(rows):.3f} | {w} | {l_} | {sign_p(w, l_):.2f} | "
                f"{cnt(o, 'unsupported_chf')} → {cnt(rows, 'unsupported_chf')} | {cnt(o, 'wrong_chf')} → {cnt(rows, 'wrong_chf')} | "
                f"{cnt(o, 'conflicts')} → {cnt(rows, 'conflicts')} |")
        lines.append("")
    (d / "paired.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
