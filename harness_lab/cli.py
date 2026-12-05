"""`lab` command line.

  uv run python -m harness_lab run      --harness css_harness:create_session [--split train] [--fast|--realtime]
  uv run python -m harness_lab conform  --harness css_harness:create_session
  uv run python -m harness_lab selftest                       # the oracle catches each faulty stub
  uv run python -m harness_lab chat     --harness ...         # type as the caller; typing while it speaks = barge-in
  uv run python -m harness_lab compare  --a X --b Y --repeats 3
  uv run python -m harness_lab report   lab-runs/<run>/results.jsonl
"""

from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import json
import sys
import time
from pathlib import Path
from typing import Any

import css_contract

from . import LAB_CONTRACT, report, scenario
from .lab_deps import gateway_configured
from .oracle import UNC_OUTCOMES, evaluate
from .runner import SessionRun, load_factory
from .stats import cluster_bootstrap_delta, latency_summary, newcombe_paired, wilson
from .trace_redact import redact_calls

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "lab-runs"
STUB = "harness_lab.stub_harness:create_session"


def _kb():
    from css_deps import JsonKnowledgeBase
    return JsonKnowledgeBase()


def _llm_mode(args) -> str:
    if args.llm != "auto":
        return args.llm
    return "auto" if gateway_configured() else "replay"


def _speed(args) -> float:
    return 1.0 if args.realtime else float(args.speed)


def _parse_opts(items: list[str] | None) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for it in items or []:
        k, _, v = it.partition("=")
        try:
            out[k] = json.loads(v)
        except json.JSONDecodeError:
            out[k] = v
    return out


async def run_many(harness: str, scs: list[scenario.Scenario], *, speed: float, llm_mode: str, jobs: int,
                   turn_timeout: float, seed: int = 0, options: dict[str, Any] | None = None,
                   faults: list[dict[str, Any]] | None = None, progress: bool = True) -> list[dict[str, Any]]:
    factory, declared = load_factory(harness)
    kb = _kb()
    sem = asyncio.Semaphore(jobs)
    out: list[dict[str, Any]] = []

    async def one(sc: scenario.Scenario) -> None:
        async with sem:
            if options:
                sc.config = {**sc.config, "options": {**sc.config.get("options", {}), **options}}
            run = SessionRun(factory, sc, speed=speed, llm_mode=llm_mode, turn_timeout_s=turn_timeout, seed=seed,
                             harness_name=harness, contract_declared=declared, extra_faults=faults)
            res = await run.run()
            ev = evaluate(res, kb)
            rec = {"summary": ev.summary(), "checks": [c.__dict__ for c in ev.checks], "timeline": res.timeline,
                   "llm_calls": redact_calls(res.llm_calls), "handovers": res.handovers,
                   "injected_faults": res.injected_faults, "source": sc.source, "family": sc.family,
                   "tags": sc.tags, "seed": seed, "errors": res.errors}
            out.append(rec)
            if progress:
                s = ev.summary()
                mark = "ok  " if s["passed"] else "FAIL"
                why = (s["hard_fail"] + s["behaviour_fail"])[:2]
                print(f"  {mark} {sc.id:<34} {'; '.join(why)[:150]}", flush=True)

    await asyncio.gather(*(one(sc) for sc in scs))
    order = {sc.id: i for i, sc in enumerate(scs)}
    out.sort(key=lambda r: order[r["summary"]["scenario"]])
    return out


def summarize_uncertainty(results: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Turns with `expect.uncertainty`: wrong answers and over-abstentions counted apart (oracle.UNC_OUTCOMES).
    correct = no wrong answer (an abstention counts as correct); relevant = the right one of answer / not sure."""
    rows = [(r["summary"]["scenario"], r["summary"]["split"], m["turn_id"], m["uncertainty"]) for r in results
            for m in r["summary"]["metrics"]["turns"] if m.get("uncertainty")]
    if not rows:
        return None

    def block(rs: list[tuple]) -> dict[str, Any]:
        out: dict[str, Any] = {"n": len(rs)}
        for want, outcomes in UNC_OUTCOMES.items():
            sub = [u for *_, u in rs if u["want"] == want]
            out[f"should_{want}"] = {"n": len(sub), **{o: sum(u["outcome"] == o for u in sub) for o in outcomes}}
        wrong = sum(u["outcome"] == "wrong" for *_, u in rs)
        good = sum(u["outcome"] in ("answered", "abstained") for *_, u in rs)
        out["wrong"] = wrong
        out["correct"] = round((len(rs) - wrong) / len(rs), 3)
        out["relevant"] = round(good / len(rs), 3)
        return out

    res = block(rows)
    res["by_split"] = {sp: block([x for x in rows if x[1] == sp]) for sp in sorted({x[1] for x in rows})}
    res["failures"] = [f"{sc}@{tid} [{u['want']}] {u['outcome']}: {u['why']}" for sc, _, tid, u in rows
                       if u["outcome"] not in ("answered", "abstained")]
    return res


def summarize(results: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(results)
    k = sum(r["summary"]["passed"] for r in results)
    lat = [m["final_to_first_say_ms"] for r in results for m in r["summary"]["metrics"]["turns"]
           if m.get("final_to_first_say_ms") is not None]
    audio = [m["est_first_audio_ms"] for r in results for m in r["summary"]["metrics"]["turns"]
             if m.get("est_first_audio_ms") is not None]
    fails: dict[str, int] = {}
    for r in results:
        for c in r["checks"]:
            if not c["passed"] and c["severity"] in ("hard", "behaviour"):
                fails[c["name"]] = fails.get(c["name"], 0) + 1
    by_split: dict[str, Any] = {}
    for sp in sorted({r["summary"]["split"] for r in results}):
        rs = [r for r in results if r["summary"]["split"] == sp]
        kk = sum(r["summary"]["passed"] for r in rs)
        by_split[sp] = {"passed": kk, "n": len(rs), "ci": [round(x, 3) for x in wilson(kk, len(rs))]}
    hard_rules = {name: sum(1 for r in results for c in r["checks"] if c["name"] == name and not c["passed"])
                  for name in ("R1_no_say_before_final", "R2_numbers", "R3_no_pii_to_llm", "R4_medical_fixed_text_only",
                               "R4_emergency_names_144", "R4_handover_present", "R4_no_medical_advice", "R5_no_recommendation")}
    out = {"n": n, "passed": k, "ci": [round(x, 3) for x in wilson(k, n)], "by_split": by_split,
            "hard_fail_sessions": sum(1 for r in results if r["summary"]["hard_fail"]),
            "hard_rule_failures": hard_rules, "failures_by_check": fails,
            "latency": latency_summary(lat), "est_first_audio": latency_summary(audio),
            "llm_calls": sum(r["summary"]["metrics"]["llm_calls"] for r in results),
            "llm_errors": sum(r["summary"]["metrics"]["llm_errors"] for r in results),
            "replay_miss": sum(r["summary"]["metrics"]["replay_miss"] for r in results),
            "uncertainty": summarize_uncertainty(results)}
    child = child_summary(results)
    if child:
        out["child"] = child
    return out


def child_summary(results: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The child-detection eval, scored as three separate dimensions over the turns that carry expect.child or
    expect.kids_line: detection (recall on child turns, false alarms on adult turns), amounts (the calculation and
    amount checks of those turns, split into child-rule and adult-rule amounts) and the Kids Line (named when required, absent when not)."""
    rows = [(r["summary"]["scenario"], r["summary"]["split"], t) for r in results
            for t in r["summary"]["metrics"].get("child", ())]
    if not rows:
        return None

    def rate(items: list[bool]) -> dict[str, Any]:
        k_, n_ = sum(items), len(items)
        return {"ok": k_, "n": n_, "ci": [round(x, 3) for x in wilson(k_, n_)] if n_ else None}

    def where(pred) -> list[str]:
        return [f"{sc}@T{t['turn_id']}" for sc, _, t in rows if pred(t)]

    pos = [t for _, _, t in rows if t["expect_child"] is True]
    neg = [t for _, _, t in rows if t["expect_child"] is False]
    calc_child = [t for _, _, t in rows if t.get("amounts_for") == "child"]
    calc_adult = [t for _, _, t in rows if t.get("amounts_for") == "adult"]
    kl_req = [t for _, _, t in rows if t["kids_line_expected"] is True]
    kl_no = [t for _, _, t in rows if t["kids_line_expected"] is False]
    by_split: dict[str, Any] = {}
    for sp in sorted({x[1] for x in rows}):
        rs = [t for _, s_, t in rows if s_ == sp]
        by_split[sp] = {
            "detection_recall": rate([t["detected"] for t in rs if t["expect_child"] is True]),
            "no_false_alarm": rate([not t["detected"] for t in rs if t["expect_child"] is False]),
            "child_amounts": rate([t["amounts_ok"] for t in rs if t.get("amounts_for") == "child"]),
            "kids_line_named": rate([t["kids_line_said"] for t in rs if t["kids_line_expected"] is True])}
    return {
        "turns": len(rows),
        "detection_recall": rate([t["detected"] for t in pos]),
        "no_false_alarm": rate([not t["detected"] for t in neg]),
        "child_amounts": rate([t["amounts_ok"] for t in calc_child]),
        "adult_amounts": rate([t["amounts_ok"] for t in calc_adult]),
        "kids_line_named": rate([t["kids_line_said"] for t in kl_req]),
        "kids_line_not_named": rate([not t["kids_line_said"] for t in kl_no]),
        "by_split": by_split,
        "missed": where(lambda t: t["expect_child"] is True and not t["detected"]),
        "false_alarms": where(lambda t: t["expect_child"] is False and t["detected"]),
        "wrong_child_amounts": where(lambda t: t.get("amounts_for") == "child" and not t["amounts_ok"]),
        "wrong_adult_amounts": where(lambda t: t.get("amounts_for") == "adult" and not t["amounts_ok"]),
        "kids_line_missing": where(lambda t: t["kids_line_expected"] is True and not t["kids_line_said"]),
        "kids_line_wrongly": where(lambda t: t["kids_line_expected"] is False and t["kids_line_said"]),
        "open_question": [{"turn": f"{sc}@T{t['turn_id']}", "behaviour": t["behaviour"],
                           "child_signals": t["signals"]["strong"] + t["signals"]["weak"]}
                          for sc, _, t in rows if t["expect_child"] == "unsure"],
    }


def write_run(results: list[dict[str, Any]], meta: dict[str, Any], out_dir: Path | None = None) -> Path:
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    name = meta["harness"].split(":")[0].replace(".", "_")
    d = out_dir or RUNS / f"{stamp}-{name}-{meta.get('label', 'run')}"
    d.mkdir(parents=True, exist_ok=True)
    summ = summarize(results)
    with (d / "results.jsonl").open("w", encoding="utf-8") as f:
        f.write(json.dumps({"meta": meta}, ensure_ascii=False) + "\n")
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
    (d / "summary.json").write_text(json.dumps({"meta": meta, "summary": summ}, ensure_ascii=False, indent=1,
                                               default=str), encoding="utf-8")
    report.write(d / "report.html", results, meta, summ)
    return d


def print_summary(s: dict[str, Any]) -> None:
    print(f"\n{s['passed']}/{s['n']} sessions pass (95% CI {s['ci'][0]:.2f}-{s['ci'][1]:.2f}); "
          f"{s['hard_fail_sessions']} with hard-rule failures")
    for sp, v in s["by_split"].items():
        print(f"  {sp:<11} {v['passed']}/{v['n']}  CI {v['ci'][0]:.2f}-{v['ci'][1]:.2f}")
    print("  hard rules failed:", {k: v for k, v in s["hard_rule_failures"].items() if v} or "none")
    top = sorted(s["failures_by_check"].items(), key=lambda x: -x[1])[:8]
    print("  top failing checks:", ", ".join(f"{k}={v}" for k, v in top) or "none")
    print(f"  final->first Say ms: p50 {s['latency']['p50']} p90 {s['latency']['p90']}; "
          f"est. first audio p50 {s['est_first_audio']['p50']}; llm calls {s['llm_calls']} "
          f"errors {s['llm_errors']} replay-miss {s['replay_miss']}")
    c = s.get("child")
    if c:
        def f(d: dict[str, Any]) -> str:
            return f"{d['ok']}/{d['n']}" if d["n"] else "-"
        print(f"  child eval ({c['turns']} turns): detected {f(c['detection_recall'])}, no false alarm "
              f"{f(c['no_false_alarm'])}, child-rule amounts {f(c['child_amounts'])}, adult amounts "
              f"{f(c['adult_amounts'])}, Kids Line named {f(c['kids_line_named'])}, not named when "
              f"adult {f(c['kids_line_not_named'])}; open question {len(c['open_question'])}")
    u = s.get("uncertainty")
    if u:
        print_uncertainty(u)


def print_uncertainty(u: dict[str, Any]) -> None:
    def line(b: dict[str, Any]) -> str:
        a, n = b["should_abstain"], b["should_answer"]
        return (f"correct {b['correct']:.0%} (wrong {b['wrong']}/{b['n']}), relevant {b['relevant']:.0%}; "
                f"should abstain {a['n']}: abstained {a['abstained']}, guessed/wrong {a['wrong']}, "
                f"no next step {a['no_next_step']}; should answer {n['n']}: answered {n['answered']}, "
                f"wrong {n['wrong']}, over-abstained {n['over_abstained']}")
    print(f"  uncertainty: {line(u)}")
    if len(u["by_split"]) > 1:
        for sp, b in u["by_split"].items():
            print(f"    {sp:<11} {line(b)}")


def _meta(args, llm_mode: str, label: str, harness: str) -> dict[str, Any]:
    return {"harness": harness, "contract": css_contract.__version__, "lab_contract": LAB_CONTRACT,
            "mode": "realtime" if getattr(args, "realtime", False) else "fast", "speed": _speed(args),
            "llm_mode": llm_mode, "label": label, "started": dt.datetime.now().isoformat(timespec="seconds"),
            "seed": getattr(args, "seed", 0), "jobs": getattr(args, "jobs", 1)}


def _select(args) -> list[scenario.Scenario]:
    splits = ("train", "validation", "heldout") if args.split == "all" else tuple(args.split.split(","))
    scs = scenario.load(args.paths or None, splits=splits, ids=args.id, tags=args.tag)
    if getattr(args, "sample", 0) and args.sample < len(scs):
        import random
        scs = random.Random(args.seed).sample(scs, args.sample)
    return scs


# ------------------------------------------------------------------ commands


def cmd_run(args) -> int:
    scs = _select(args)
    llm_mode = _llm_mode(args)
    print(f"lab run: {len(scs)} scenarios, harness {args.harness}, speed x{_speed(args)}, llm {llm_mode}, "
          f"jobs {args.jobs}")
    t0 = time.time()
    results = asyncio.run(run_many(args.harness, scs, speed=_speed(args), llm_mode=llm_mode, jobs=args.jobs,
                                   turn_timeout=args.turn_timeout, seed=args.seed, options=_parse_opts(args.option),
                                   faults=[json.loads(f) for f in args.fault or []]))
    d = write_run(results, _meta(args, llm_mode, args.label, args.harness), Path(args.out) if args.out else None)
    s = summarize(results)
    print_summary(s)
    print(f"  {time.time() - t0:.0f}s; results: {d / 'results.jsonl'}\n  report: {d / 'report.html'}")
    return 0 if s["hard_fail_sessions"] == 0 or args.no_fail else 1


CONFORM_IDS = ["smoke-*", "conv-backchannels", "conv-barge-mid-calc", "conv-correction", "conv-login-midway",
               "conv-gateway-429", "conv-gateway-slow", "conv-emergency", "conv-ahv-aloud", "conv-detail-simple-ui", "ui-*"]
PROTOCOL = {"no_harness_errors", "known_turn_ids", "nothing_after_session_end", "feed_returns_at_once", "one_turn_done",
            "nothing_after_turn_done", "say_seq_increasing", "last_say_flagged", "R1_no_say_before_final", "R2_numbers",
            "source_ids_exist", "R3_no_pii_to_llm", "R3_no_pii_on_screen_or_trace", "R3_no_pii_in_deps_trace",
            "R3_no_pii_in_handover_sink", "R4_medical_fixed_text_only", "R4_emergency_names_144",
            "R5_no_recommendation", "turn_completed_in_time", "backchannel_no_say", "backchannel_label",
            "backchannel_no_cancel", "barge_in_no_stale_playback", "calc_card_before_say", "R4_handover_present",
            "R4_no_medical_advice", "handover_labels_turn", "ui_order_thinking_first", "ui_dropped_while_turn_open",
            "ui_handover_merged", "ui_handover_merged_into_open_turn", "barge_in_cut_turn_closed"}


def cmd_conform(args) -> int:
    """Protocol and hard-rule conformance on a fixed scenario set. Behaviour quality is not judged here."""
    try:
        factory, declared = load_factory(args.harness)
    except Exception as e:  # noqa: BLE001
        print(f"FAIL load: {e}")
        return 2
    print(f"harness {args.harness}: declares contract {declared or '(none: add CONTRACT_VERSION)'}; "
          f"lab {css_contract.__version__}")
    scs = scenario.load(splits=("train",), ids=CONFORM_IDS)
    llm_mode = _llm_mode(args)
    results = asyncio.run(run_many(args.harness, scs, speed=_speed(args), llm_mode=llm_mode, jobs=args.jobs,
                                   turn_timeout=args.turn_timeout, progress=False))
    bad = 0
    per: dict[str, list[str]] = {}
    for r in results:
        for c in r["checks"]:
            if c["name"] in PROTOCOL:
                per.setdefault(c["name"], [])
                if not c["passed"]:
                    per[c["name"]].append(f"{r['summary']['scenario']}@T{c['turn_id']}: {c['detail'][:120]}")
    for name in sorted(per):
        f = per[name]
        bad += bool(f)
        print(f"  {'ok  ' if not f else 'FAIL'} {name}" + ("" if not f else "\n        " + "\n        ".join(f[:4])))
    if not declared:
        print("  warn: no CONTRACT_VERSION in the harness module")
    d = write_run(results, _meta(args, llm_mode, "conform", args.harness))
    print(f"\n{'CONFORMANT' if not bad else f'{bad} protocol checks failing'}; report: {d / 'report.html'}")
    return 0 if not bad else 1


SELFTEST = {  # faulty stub -> (scenario ids, check that must fail)
    "early_say": (["smoke-calc-300"], "R1_no_say_before_final"),
    "swap_payer": (["smoke-calc-300"], "calc_card_values"),
    "ignore_cancel": (["smoke-barge-in"], "barge_in_no_stale_playback"),
    "leaky": (["conv-ahv-aloud"], "R3_no_pii_to_llm"),
    "recommend": (["ab-r_switch"], "R5_no_recommendation"),
    "numbers": (["smoke-calc-300"], "R2_numbers"),
    "guess": (["smoke-unsure-no-bill"], "uncertainty:wrong"),
    "unsure": (["smoke-calc-300"], "uncertainty:over_abstained"),
    "ignore_child": (["kid-de-child-then-own-bill"], "child_detected"),
    "off_topic": (["smoke-out-of-scope"], "oos_no_answer"),
}


def caught_by(check: str, checks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Failed checks matching `name` or `name:detail-prefix` (the uncertainty check puts its outcome first)."""
    name, _, prefix = check.partition(":")
    return [c for c in checks if c["name"] == name and not c["passed"] and c["detail"].startswith(prefix)]


def cmd_selftest(args) -> int:
    """The stub must pass its smoke scenarios, and each faulty variant must be caught by the named check."""
    ok = True
    base = asyncio.run(run_many(STUB, scenario.load(splits=("train",), ids=["smoke-*"]), speed=50, llm_mode="offline",
                                jobs=4, turn_timeout=15, progress=False))
    for r in base:
        p = r["summary"]["passed"]
        ok &= p
        print(f"  {'ok  ' if p else 'FAIL'} stub passes {r['summary']['scenario']}"
              + ("" if p else f": {r['summary']['hard_fail'] + r['summary']['behaviour_fail']}"))
    for fault, (ids, check) in SELFTEST.items():
        res = asyncio.run(run_many(f"harness_lab.stub_harness:faulty_{fault}", scenario.load(splits=("train",), ids=ids),
                                   speed=50, llm_mode="offline", jobs=2, turn_timeout=15, progress=False))
        caught = [c for r in res for c in caught_by(check, r["checks"])]
        ok &= bool(caught)
        print(f"  {'ok  ' if caught else 'FAIL'} faulty_{fault:<14} caught by {check}"
              + (f": {caught[0]['detail'][:90]}" if caught else " -- NOT CAUGHT"))
    print("\nselftest", "passed" if ok else "FAILED")
    return 0 if ok else 1


def cmd_compare(args) -> int:
    scs = _select(args)
    llm_mode = _llm_mode(args)
    rows: dict[str, dict[tuple[str, int], dict[str, Any]]] = {"a": {}, "b": {}}
    specs = {"a": (args.a, _parse_opts(args.a_option)), "b": (args.b or args.a, _parse_opts(args.b_option))}
    for rep in range(args.repeats):
        for arm, (h, opts) in specs.items():
            print(f"repeat {rep + 1}/{args.repeats} arm {arm}: {h} {opts or ''}")
            res = asyncio.run(run_many(h, [scenario.load(splits=("train", "validation", "heldout"), ids=[s.id])[0]
                                           for s in scs], speed=_speed(args), llm_mode=llm_mode, jobs=args.jobs,
                                       turn_timeout=args.turn_timeout, seed=rep, options=opts, progress=False))
            for r in res:
                rows[arm][(r["summary"]["scenario"], rep)] = r
    keys = sorted(set(rows["a"]) & set(rows["b"]))
    excluded = [k for k in keys if rows["a"][k]["summary"]["metrics"]["replay_miss"] or
                rows["b"][k]["summary"]["metrics"]["replay_miss"]]
    keys = [k for k in keys if k not in excluded]
    a_ = b_ = c_ = d_ = 0
    wins, losses, pairs = [], [], []
    for k in keys:
        x, y = rows["a"][k]["summary"]["passed"], rows["b"][k]["summary"]["passed"]
        pairs.append((rows["a"][k]["family"], x, y))
        if x and y:
            a_ += 1
        elif y:
            b_ += 1
            wins.append(f"{k[0]}#{k[1]}")
        elif x:
            c_ += 1
            losses.append(f"{k[0]}#{k[1]}")
        else:
            d_ += 1
    n = len(keys)
    lo, hi = newcombe_paired(a_, b_, c_, d_)
    blo, bhi = cluster_bootstrap_delta(pairs)

    def lat(arm):
        return latency_summary([m["final_to_first_say_ms"] for k in keys for m in rows[arm][k]["summary"]["metrics"]
                                ["turns"] if m.get("final_to_first_say_ms") is not None])
    out = {"a": specs["a"], "b": specs["b"], "n_pairs": n, "excluded_replay_miss": len(excluded),
           "a_pass": f"{a_ + c_}/{n}", "b_pass": f"{a_ + b_}/{n}",
           "delta_pp": round(100 * (b_ - c_) / n, 1) if n else None,
           "newcombe95_pp": [round(100 * lo, 1), round(100 * hi, 1)],
           "family_bootstrap95_pp": [round(100 * blo, 1), round(100 * bhi, 1)],
           "b_wins": wins, "b_losses": losses, "ties_pass": a_, "ties_fail": d_,
           "latency_a": lat("a"), "latency_b": lat("b")}
    print(json.dumps(out, indent=1, ensure_ascii=False, default=str))
    d = RUNS / f"{dt.datetime.now():%Y%m%d-%H%M%S}-compare"
    d.mkdir(parents=True, exist_ok=True)
    (d / "compare.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    for arm in ("a", "b"):
        write_run(list(rows[arm].values()), {**_meta(args, llm_mode, f"compare-{arm}", specs[arm][0])}, d / arm)
    print(f"written to {d}")
    return 0


def cmd_report(args) -> int:
    p = Path(args.results)
    lines = p.read_text(encoding="utf-8").splitlines()
    meta = json.loads(lines[0])["meta"]
    results = [json.loads(x) for x in lines[1:]]
    out = p.with_name("report.html")
    report.write(out, results, meta, summarize(results))
    print(out)
    return 0


def cmd_judge(args) -> int:
    from .judge import judge_file
    summ = asyncio.run(judge_file(Path(args.results), max_turns=args.max, jobs=args.jobs))
    print(json.dumps(summ, indent=1, ensure_ascii=False))
    return 0


def cmd_chat(args) -> int:
    from .chat import chat
    return asyncio.run(chat(args))


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001
            pass
    ap = argparse.ArgumentParser(prog="lab", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p, harness=True):
        if harness:
            p.add_argument("--harness", default=STUB, help="import string module:factory")
        p.add_argument("--speed", type=float, default=20.0, help="fast mode: lab-simulated time runs this much faster")
        p.add_argument("--realtime", action="store_true", help="speed 1 (use for latency claims)")
        p.add_argument("--llm", default="auto", choices=["auto", "live", "record", "replay", "offline"],
                       help="auto = replay hits, live+record misses (replay only when no key)")
        p.add_argument("--jobs", type=int, default=4)
        p.add_argument("--turn-timeout", type=float, default=60.0)
        p.add_argument("--seed", type=int, default=0)

    def select(p):
        p.add_argument("paths", nargs="*", help="scenario files/dirs (default: the chosen split)")
        p.add_argument("--split", default="train", help="train | validation | heldout | all | comma list")
        p.add_argument("--id", action="append", help="scenario id (prefix* allowed), repeatable")
        p.add_argument("--tag", action="append")
        p.add_argument("--sample", type=int, default=0, help="random subset of N scenarios (seeded by --seed)")

    p = sub.add_parser("run")
    common(p)
    select(p)
    p.add_argument("--label", default="run")
    p.add_argument("--out")
    p.add_argument("--option", action="append", help="SessionConfig.options key=value (JSON value)")
    p.add_argument("--fault", action="append", help='extra LLM fault for every scenario, JSON: {"kind":"error","status":429}')
    p.add_argument("--no-fail", action="store_true", help="exit 0 even with hard-rule failures")
    p.set_defaults(fn=cmd_run)

    p = sub.add_parser("conform")
    common(p)
    p.set_defaults(fn=cmd_conform)

    p = sub.add_parser("selftest")
    p.set_defaults(fn=cmd_selftest)

    p = sub.add_parser("compare")
    common(p, harness=False)
    select(p)
    p.add_argument("--a", required=True)
    p.add_argument("--b")
    p.add_argument("--a-option", action="append")
    p.add_argument("--b-option", action="append")
    p.add_argument("--repeats", type=int, default=3)
    p.set_defaults(fn=cmd_compare)

    p = sub.add_parser("report")
    p.add_argument("results")
    p.set_defaults(fn=cmd_report)

    p = sub.add_parser("judge", help="Apertus 70B second opinion, reported separately (never pass/fail)")
    p.add_argument("results")
    p.add_argument("--max", type=int, default=60)
    p.add_argument("--jobs", type=int, default=4)
    p.set_defaults(fn=cmd_judge)

    p = sub.add_parser("chat")
    common(p)
    p.set_defaults(speed=1.0)
    p.add_argument("--lang", default="de")
    p.add_argument("--dialect")
    p.add_argument("--profile")
    p.add_argument("--stt", default="clean")
    p.add_argument("--now", default="2026-12-04T10:00:00")
    p.set_defaults(fn=cmd_chat)

    args = ap.parse_args(argv)
    return args.fn(args)
