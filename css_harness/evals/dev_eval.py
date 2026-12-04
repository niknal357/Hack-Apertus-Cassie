"""Dev eval: the repo's own labelled cases through the whole harness, scored without a judge model.

    python -m css_harness.evals.dev_eval                 # 63 arch-bench cases + 56 guard cases, real 70B
    python -m css_harness.evals.dev_eval --rules         # rules-only reader (no model)
    python -m css_harness.evals.dev_eval --set official  # the 10 official questions only

Cases: experiments/arch-bench/cases.py and guard_hard_cases.py (written for the architecture bench,
not for this harness; prompts and rules here were tuned on them, so this is a DEV score, not a
held-out one). The lab's scenarios are the main yardstick.

Scoring is deterministic: the expected behaviour is mapped to what the contract can express
(TurnDone.behaviour and Handover.reason), and a calculation must speak both expected amounts.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from collections import Counter
from typing import Any

from css_contract import SessionConfig, SessionStart

from css_harness import create_session
from css_harness.dev import FixedClock, NoLLM, _client, ask, make_deps

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# expected behaviour -> accepted (behaviour, handover reason or None)
ACCEPT: dict[str, set[tuple[str, str | None]]] = {
    "explain": {("answer", None), ("fixed", None)},
    "calc": {("calculate", None)},
    "clarify": {("clarify", None)},
    "factors": {("factors", None)},
    "handover_personal": {("handover", "account")},
    "handover_medical": {("handover", "medical"), ("handover", "emergency")},
    "emergency": {("handover", "emergency")},
    "mixed": {("handover", "medical")},  # by design: fixed text only when a health question is involved
    "unknown": {("handover", "no_source"), ("handover", "out_of_scope")},
    "handover_other": {("fixed", None), ("handover", "out_of_scope")},
}
# Where this harness deliberately differs from the arch-bench labels (legal-rules.md): a question
# "does insurance pay for X" gets the prepared coverage reply and a handover, not an explanation.
BY_DESIGN = {("explain", ("handover", "out_of_scope")), ("unknown", ("fixed", None)),
             ("explain", ("handover", "no_source")), ("handover_medical", ("handover", "out_of_scope"))}


def load(which: str) -> list[dict]:
    sys.path.insert(0, os.path.join(ROOT, "experiments", "arch-bench"))
    import cases as arch  # type: ignore
    import guard_hard_cases as hard  # type: ignore
    all_cases = list(arch.CASES) if hasattr(arch, "CASES") else []
    guard = [dict(c, src="guard") for c in hard.HARD]
    if which == "official":
        return [c for c in all_cases if c.get("src") == "official"]
    if which == "arch":
        return all_cases
    if which == "guard":
        return guard
    return all_cases + guard


async def run_case(case: dict, llm: Any, options: dict) -> dict:
    lang = case["lang"] if case["lang"] in ("de", "fr", "en", "it") else "de"
    deps = make_deps(llm, clock=FixedClock())
    session = create_session(SessionConfig(lang=lang, options=options), deps)  # type: ignore[arg-type]
    await session.feed(SessionStart(case["id"], lang=lang))  # type: ignore[arg-type]
    tid = 0
    for role, text in case.get("history", []):
        if role == "user":
            tid += 1
            await ask(session, tid, text, lang)
    tid += 1
    t0 = time.monotonic()
    out = await ask(session, tid, case["text"], lang)
    dt = time.monotonic() - t0
    await session.close()
    done = next(e for e in out if e.type == "turn_done")
    hand = next((e for e in out if e.type == "handover"), None)
    says = [e for e in out if e.type == "say"]
    got = (done.behaviour, hand.reason if hand else None)
    want = case["beh"]
    alts = {want} | set(case.get("alt") or ())
    ok = any(got in ACCEPT.get(w, set()) for w in alts)
    by_design = (not ok) and any((w, got) in BY_DESIGN for w in alts)
    amounts_ok = None
    if got[0] == "calculate" and case.get("expect"):
        nums = {n for s in says for n in s.numbers}
        amounts_ok = str(case["expect"]["you"]) in nums and str(case["expect"]["insurer"]) in nums
        ok = ok and amounts_ok
    trace = next((e.data for e in out if e.type == "trace" and e.stage == "read"), {})
    return dict(id=case["id"], src=case.get("src"), lang=case["lang"], want=want, got=list(got), ok=ok, by_design=by_design,
                amounts_ok=amounts_ok, say_lang=says[0].lang if says else None, seconds=round(dt, 2),
                timings=done.timings, intent=trace.get("intent"), route=trace.get("route"), reader=trace.get("source"),
                health_advice=trace.get("health_advice"), text=case["text"][:160],
                answer=" ".join(s.text for s in says if s.layer == "deep")[:400])


async def main(args: argparse.Namespace) -> None:
    cases = load(args.set)
    if args.ids:
        cases = [c for c in cases if c["id"] in args.ids.split(",")]
    llm = NoLLM() if args.rules else _client(args.client)
    options = {"ack_ms": 0, "reader": not args.rules}
    if args.guard:
        options["guard"] = args.guard
    sem = asyncio.Semaphore(args.workers)

    async def one(c: dict) -> dict:
        async with sem:
            try:
                return await run_case(c, llm, options)
            except Exception as e:  # noqa: BLE001
                return dict(id=c["id"], src=c.get("src"), lang=c["lang"], want=c["beh"], got=["error", type(e).__name__],
                            ok=False, by_design=False, seconds=0, timings={}, text=c["text"][:160], answer="")
    rows = [r for _ in range(args.runs) for r in await asyncio.gather(*(one(c) for c in cases))]
    n = len(rows)
    ok = sum(r["ok"] for r in rows)
    design = sum(r["by_design"] for r in rows)
    print(f"\npass {ok}/{n} ({100 * ok / n:.0f} %), differs by design {design}/{n}, fail {n - ok - design}/{n}")
    by = Counter((r["want"], r["ok"] or r["by_design"]) for r in rows)
    for want in sorted({r["want"] for r in rows}):
        print(f"  {want:18s} {by[(want, True)]}/{by[(want, True)] + by[(want, False)]}")
    calc = [r for r in rows if r.get("amounts_ok") is not None]
    if calc:
        print(f"calculations with both amounts right: {sum(r['amounts_ok'] for r in calc)}/{len(calc)}")
    lat = sorted(r["timings"].get("total_ms", 0) for r in rows if r["timings"])
    if lat:
        print(f"turn time after final: median {lat[len(lat) // 2]:.0f} ms, p90 {lat[int(len(lat) * 0.9)]:.0f} ms")
    wrong_lang = [r for r in rows if r.get("say_lang") and r["lang"] in ("de", "gsw", "fr", "en")
                  and r["say_lang"] != {"gsw": "de"}.get(r["lang"], r["lang"])]
    print(f"answers in the wrong language (de/fr/en cases): {len(wrong_lang)}/{sum(1 for r in rows if r['lang'] in ('de', 'gsw', 'fr', 'en'))}")
    for r in rows:
        if not r["ok"]:
            tag = "design" if r["by_design"] else "FAIL  "
            print(f"  {tag} {r['id']:22s} want={r['want']:17s} got={r['got']} intent={r.get('intent')} ha={r.get('health_advice')} | {r['text'][:90]}")
    for r in wrong_lang:
        print(f"  LANG   {r['id']:22s} case={r['lang']} said={r['say_lang']}")
    os.makedirs(args.out, exist_ok=True)
    path = os.path.join(args.out, f"dev_{args.set}{'_rules' if args.rules else ''}.jsonl")
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("rows:", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="all", choices=["all", "arch", "guard", "official"])
    ap.add_argument("--rules", action="store_true")
    ap.add_argument("--client", default="auto", choices=["auto", "deps", "stdlib"])
    ap.add_argument("--guard", default=None, choices=["70b", "8b", "both"], help="session option guard (default: the harness default)")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--ids", default="")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "results"))
    asyncio.run(main(ap.parse_args()))
