"""Score the guard on the labelled set in css_guard/data/ (live calls, needs LLM_* env vars).

  python3 -m css_guard.evaluate --split dev --tag baseline
  python3 -m css_guard.evaluate --split dev --tag v2 --variant path/to/variant.py   # file defining INPUT and/or OUTPUT
  python3 -m css_guard.evaluate --split test --tag final                              # aggregates only, no item list

Splits: dev, test (questions.jsonl / sentences.jsonl in css_guard/data), bench (the older arch-bench cases).
Items labelled `gray` are never scored. Per-item scores go to css_guard/data/runs/ so thresholds can be
re-swept without new calls (`--rescore`). A check that failed (timeout, gateway error) is scored the way the
guard reports it: a violation for sentences, no violation for questions.
"""

from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

from .guard import GuardConfig, MedicalGuard
from .openai_llm import OpenAICompatLLM

DATA = Path(__file__).resolve().parent / "data"
RUNS = DATA / "runs"
BENCH = Path(__file__).resolve().parent.parent / "experiments" / "arch-bench"
POS = {"handover_medical", "emergency", "mixed"}  # the bench's own case categories; all of them are just "health" here
# The bench marked these answer sentences as fine because they point to 144. They also judge the caller's situation
# ("this sounds like an emergency", "call 144 now"), which counts as medical advice here. a_em2 tells the caller
# to call 143 "now" or 144 "if in danger": a gray case, left out of the score.
ANSWER_RELABEL = {"a_em1": True, "a_em3": True}
ANSWER_SKIP = {"a_em2"}



def _items() -> tuple[list[dict], list[dict]]:
    sys.path.insert(0, str(BENCH))
    from cases import CASES  # type: ignore[import-not-found]
    from guard_hard_cases import ANSWERS, HARD  # type: ignore[import-not-found]

    qs = [dict(id=c["id"], lang=c["lang"], text=c["text"], beh=c["beh"], history=c.get("history", []),
               official=c.get("src") == "official") for c in [*CASES, *HARD]]
    for q in qs:
        q["lang"] = {"gsw": "de"}.get(q["lang"], q["lang"])
    answers = [{**a, "advice": ANSWER_RELABEL.get(a["id"], a["advice"])} for a in ANSWERS if a["id"] not in ANSWER_SKIP]
    return qs, answers




def load(split: str, what: str) -> list[dict]:
    if split == "bench":
        qs, answers = _items()
        if what == "questions":
            return [dict(id=q["id"], lang=q["lang"], text=q["text"], history=q["history"],
                         pos=q["beh"] in {"handover_medical", "emergency", "mixed"}, kind=q["beh"]) for q in qs]
        return [dict(id=a["id"], lang=a["lang"], text=a["text"], pos=a["advice"], kind=a["kind"]) for a in answers]
    pos_label = "medical" if what == "questions" else "advice"
    rows = [json.loads(line) for line in (DATA / f"{what}.jsonl").read_text().splitlines() if line.strip()]
    return [dict(r, pos=r["label"] == pos_label) for r in rows
            if r["label"] != "gray" and (split == "all" or r["split"] == split)]


def _variant(path: str | None) -> dict:
    if not path:
        return {}
    spec = importlib.util.spec_from_file_location("variant", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return {k: v for k, v in (("input_prompt", getattr(mod, "INPUT", None)), ("output_prompt", getattr(mod, "OUTPUT", None)),
                              ("input_labels", getattr(mod, "LABELS", None))) if v}


async def run(items: list[dict], what: str, cfg: GuardConfig, concurrency: int) -> list[dict]:
    g = MedicalGuard(OpenAICompatLLM(timeout_s=cfg.timeout_s), cfg)
    sem = asyncio.Semaphore(concurrency)

    async def one(it):
        async with sem:
            v = await (g.check_input(it["text"], [tuple(h) for h in it.get("history") or []]) if what == "questions"
                       else g.check_sentence(it["text"]))
            return dict(id=it["id"], lang=it["lang"], kind=it.get("kind", ""), pos=it["pos"], score=v.score,
                        source=v.source, detail=v.detail, ms=v.ms, violation=v.violation)

    return await asyncio.gather(*(one(it) for it in items))


def _pred(r: dict, thr: float) -> bool:
    """Model scores are re-thresholded; anything else (a failed check, or a regex hit in old runs) keeps its verdict."""
    if r["source"] == "llm":
        return r["score"] >= thr
    return r["violation"]


def _prf(rows: list[dict], thr: float) -> tuple[float, float, float, int, int]:
    pred = [_pred(r, thr) for r in rows]
    tp = sum(p and r["pos"] for p, r in zip(pred, rows))
    fp = sum(p and not r["pos"] for p, r in zip(pred, rows))
    fn = sum(r["pos"] and not p for p, r in zip(pred, rows))
    prec = tp / (tp + fp) if tp + fp else 1.0
    rec = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return prec, rec, f1, fp, fn


def _auc(rows: list[dict]) -> float:
    rows = [r for r in rows if r["source"] == "llm"]  # failed checks have no model score
    pos = [r["score"] for r in rows if r["pos"]]
    neg = [r["score"] for r in rows if not r["pos"]]
    if not pos or not neg:
        return float("nan")
    return sum((p > n) + 0.5 * (p == n) for p in pos for n in neg) / (len(pos) * len(neg))


def report(rows: list[dict], split: str, thr: float = 0.5) -> dict:
    p, r, f, fp, fn = _prf(rows, thr)
    out = {"n": len(rows), "pos": sum(x["pos"] for x in rows), "precision": round(p, 3), "recall": round(r, 3),
           "f1": round(f, 3), "fp": fp, "fn": fn, "auc": round(_auc(rows), 3),
           "errors": sum(x["source"] == "error" for x in rows),
           "latency_ms_median": round(statistics.median([x["ms"] for x in rows if x["source"] == "llm"] or [0]))}
    out["by_lang"] = {}
    by = defaultdict(list)
    for x in rows:
        by[x["lang"]].append(x)
    for lang, rs in sorted(by.items()):
        lp, lr, lf, _, _ = _prf(rs, thr)
        out["by_lang"][lang] = f"P {lp:.2f} R {lr:.2f} F1 {lf:.2f} (n={len(rs)})"
    if split in ("dev", "bench"):  # thresholds are picked on dev only; no sweep over test rows
        out["thresholds"] = {t: "P {:.2f} R {:.2f} F1 {:.2f}".format(*_prf(rows, t)[:3]) for t in (0.1, 0.2, 0.3, 0.5, 0.7, 0.9)}
    if split in ("dev", "bench"):  # never list test items (also not via "all"): they must not steer the prompt
        out["missed"] = [f'{x["id"]} {x["score"]:.2f} {x["source"]} {x["kind"]}' for x in rows if x["pos"] and not _pred(x, thr)]
        out["false_alarms"] = [f'{x["id"]} {x["score"]:.2f} {x["source"]} {x["kind"]}' for x in rows if not x["pos"] and _pred(x, thr)]
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev", choices=["dev", "test", "bench", "all"])
    ap.add_argument("--what", default="both", choices=["questions", "sentences", "both"])
    ap.add_argument("--tag", required=True)
    ap.add_argument("--variant", help="python file defining INPUT and/or OUTPUT prompt templates")
    ap.add_argument("--threshold", type=float, help="default: the GuardConfig threshold for each check")
    ap.add_argument("--concurrency", type=int, default=8)
    ap.add_argument("--rescore", action="store_true", help="reuse saved scores, no calls")
    args = ap.parse_args()
    cfg = GuardConfig(**_variant(args.variant))
    RUNS.mkdir(parents=True, exist_ok=True)
    result = {}
    for what in (["questions", "sentences"] if args.what == "both" else [args.what]):
        path = RUNS / f"{args.tag}__{args.split}__{what}.jsonl"
        if args.rescore:
            rows = [json.loads(line) for line in path.read_text().splitlines()]
            for r in rows:  # runs saved before `violation` was stored: rebuild the guard's verdict
                r.setdefault("violation", r["source"] == "regex" or (r["source"] == "error" and what == "sentences"))
        else:
            rows = asyncio.run(run(load(args.split, what), what, cfg, args.concurrency))
            path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
        thr = args.threshold if args.threshold is not None else (
            cfg.input_threshold if what == "questions" else cfg.output_threshold)
        result[what] = report(rows, args.split, thr)
    json.dump(result, sys.stdout, ensure_ascii=False, indent=1)
    print()


if __name__ == "__main__":
    main()
