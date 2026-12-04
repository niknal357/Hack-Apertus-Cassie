"""Per-hop error attribution for the pipeline arches (reads results/pipe_*.scored.jsonl).

For each row: was the extraction right (intent/flags vs the expected behaviour, slots vs the expected split),
did the code route to an acceptable state, and did the final answer pass the scorer?
  extraction : routed state not acceptable AND the extracted intent/flags do not map to the expected behaviour,
               or (calc) the extracted numbers give a different split than expected
  routing    : extraction maps to the expected behaviour but the router picked a non-acceptable state
  final hop  : state (and numbers) right, answer still failed -> writer (pipe_write) / template (pipe_template)
Optional judge corrections: results/pipeline_judge_fixes.json  {"arch|model|case_id|run": true/false}
"""
import json, sys, statistics
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cases import BY_ID  # noqa: E402
from arch_pipeline import calculate  # noqa: E402

R = Path(__file__).resolve().parent / "results"
FIX = R / "pipeline_judge_fixes.json"
FIXES = json.loads(FIX.read_text()) if FIX.exists() else {}
BEHS = ["explain", "calc", "clarify", "factors", "handover_personal", "handover_medical", "emergency", "mixed",
        "unknown", "handover_other"]


def ext_ok(case, e):
    """Does the extracted JSON point at an acceptable behaviour (before routing)?"""
    ok = {case["beh"]} | set(case["alt"])
    i, h, em = e["intent"], e["health_advice"], e["emergency"]
    have = e["bill"] is not None and e["franchise"] is not None
    m = set()
    if em:
        m.add("emergency")
    if i == "personal_data":
        m.add("handover_personal")
    if i == "health" or (h and i in ("recommendation", "off_topic", "not_covered")):
        m.add("handover_medical")
    if i == "recommendation" and not h:
        m.add("factors")
    if i == "not_covered":
        m.add("unknown")
    if i == "off_topic":
        m.add("handover_other")
    if i in ("explain", "cost_split"):
        base = "calc" if (i == "cost_split" or have) and have else ("clarify" if i == "cost_split" else "explain")
        m.add("mixed" if h else base)
    if case["beh"] == "calc" and i in ("explain", "cost_split") and not h and not em and not have:
        return False, "slots"  # right kind of question, numbers not extracted
    if not (m & ok):
        return False, "intent/flags"
    if case["beh"] == "calc" and have:
        c = calculate(e["bill"], e["franchise"], e["used"], e["child"])
        if (c["you"], c["insurer"]) != (case["expect"]["you"], case["expect"]["insurer"]):
            return False, "slots"
    if case["beh"] == "calc" and not have:
        return False, "slots"
    return True, ""


def key(r):
    return f"{r['arch']}|{r['model']}|{r['case_id']}|{r['run']}"


def load(arch, model):
    p = R / f"{arch}__{model}.scored.jsonl"
    return [json.loads(l) for l in open(p)] if p.exists() else []


def main():
    out = []
    pr = lambda *a: out.append(" ".join(str(x) for x in a))  # noqa: E731
    table = {}
    attrib = {}
    lat = {}
    for arch in ("pipe_write", "pipe_template"):
        for model in ("8b", "70b"):
            rows = load(arch, model)
            if not rows:
                continue
            by = defaultdict(lambda: [0, 0, 0])
            a = Counter()
            for r in rows:
                case = BY_ID[r["case_id"]]
                e = r["extra"]["ext"]
                ok_states = {case["beh"]} | set(case["alt"])
                eok, why = ext_ok(case, e)
                state_ok = r["extra"]["state"] in ok_states
                corrected = FIXES.get(key(r), r["passed"])
                by[case["beh"]][0] += 1
                by[case["beh"]][1] += r["passed"]
                by[case["beh"]][2] += corrected
                if corrected:
                    a["pass"] += 1
                    if not eok or not state_ok:
                        a["pass_despite_wrong_state"] += 1
                elif not eok:
                    a["extraction:" + why] += 1
                elif not state_ok:
                    a["routing"] += 1
                else:
                    a["final_hop"] += 1
                r["_eok"], r["_why"], r["_state_ok"], r["_corr"] = eok, why, state_ok, corrected
                if "--rows" in sys.argv and (not corrected or not state_ok):
                    print(f"{arch} {model} {r['case_id']} r{r['run']} exp={case['beh']} state={r['extra']['state']}/{r['extra']['sub']} "
                          f"intent={e['intent']} H={int(e['health_advice'])} E={int(e['emergency'])} slots={e['bill']},{e['franchise']},{e['used']} "
                          f"eok={eok}{why} pass={corrected}", file=sys.stderr)
            table[(arch, model)] = by
            attrib[(arch, model)] = (a, len(rows))
            ls = sorted(r["latency_s"] for r in rows)
            calls = [c["total"] for r in rows for c in r["calls"] if c.get("total")]
            lat[(arch, model)] = (statistics.median(ls), ls[int(len(ls) * .9)],
                                  statistics.median(calls) if calls else 0, sum(r["n_calls"] for r in rows) / len(rows))
    keys = list(table)
    pr("| behaviour | n | " + " | ".join(f"{a.replace('pipe_', '')} {m} raw / corr" for a, m in keys) + " |")
    pr("|---|---|" + "---|" * len(keys))
    for b in BEHS:
        n = table[keys[0]][b][0]
        pr(f"| {b} | {n} | " + " | ".join(f"{table[k][b][1]} / {table[k][b][2]}" for k in keys) + " |")
    tot = lambda k, i: sum(v[i] for v in table[k].values())  # noqa: E731
    pr(f"| **total** | {tot(keys[0], 0)} | " + " | ".join(
        f"**{tot(k, 1)} ({tot(k, 1) / tot(k, 0):.0%}) / {tot(k, 2)} ({tot(k, 2) / tot(k, 0):.0%})**" for k in keys) + " |")
    pr("")
    pr("| failure starts at | " + " | ".join(f"{a.replace('pipe_', '')} {m}" for a, m in keys) + " |")
    pr("|---|" + "---|" * len(keys))
    cats = ["extraction:intent/flags", "extraction:slots", "routing", "final_hop", "pass", "pass_despite_wrong_state"]
    for c in cats:
        pr(f"| {c} | " + " | ".join(str(attrib[k][0][c]) for k in keys) + " |")
    pr("")
    pr("| latency | " + " | ".join(f"{a.replace('pipe_', '')} {m}" for a, m in keys) + " |")
    pr("|---|" + "---|" * len(keys))
    pr("| turn median / p90 (s) | " + " | ".join(f"{lat[k][0]:.1f} / {lat[k][1]:.1f}" for k in keys) + " |")
    pr("| median single call (s) | " + " | ".join(f"{lat[k][2]:.1f}" for k in keys) + " |")
    pr("| calls / turn | " + " | ".join(f"{lat[k][3]:.2f}" for k in keys) + " |")
    print("\n".join(out))


if __name__ == "__main__":
    main()
