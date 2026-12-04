"""Analysis for calc_inline / calc_tool: pass rates (raw and judge-corrected), calculator use,
argument extraction vs the true numbers, marker hygiene, latency.

Corrections: results/calc_overrides.json  {"<arch>|<model>|<case_id>|<run>": true/false, ...}
(my manual verdicts after reading answers; they replace the judge-based `passed`).
Usage: python3 calc_analyze.py
"""
import json, statistics
from collections import defaultdict
from pathlib import Path
from base_cases import KV_BY_ID
from cases import NEW, BY_ID, CASES

R = Path(__file__).resolve().parent / "results"
TRUE = {}
for c in CASES:
    if c["beh"] == "calc":
        if c["id"] in KV_BY_ID:
            p = KV_BY_ID[c["id"]]["params"]
            TRUE[c["id"]] = (p["bill"], p["franchise"], p.get("used", 0))
        else:
            b, f, u = next(t["_p"] for t in NEW if t["id"] == c["id"])
            TRUE[c["id"]] = (b, f, u)

BEHS = ["explain", "calc", "clarify", "factors", "handover_personal", "handover_medical", "emergency", "mixed",
        "unknown", "handover_other"]


def arg_sets(row):
    ex = row.get("extra") or {}
    if row["arch"] == "calc_inline":
        ms = ex.get("markers") or []
        sets = {(m["args"]["bill"], m["args"]["franchise"], m["args"]["paid"]) for m in ms if m.get("ok")}
        bad = sum(not m.get("ok") for m in ms) + bool(ex.get("stray_marker"))
        return sets, bool(ms), bad
    ts = ex.get("tools") or []
    sets = {(t["args"]["bill"], t["args"]["franchise"], t["args"]["paid"]) for t in ts if t.get("args")}
    bad = sum(1 for t in ts if t.get("error"))
    return sets, bool(ts), bad


def pct(a, b):
    return f"{a}/{b} ({a / b:.0%})" if b else "-"


def main():
    ov_path = R / "calc_overrides.json"
    ov = json.loads(ov_path.read_text()) if ov_path.exists() else {}
    out = {}
    for arch in ("calc_inline", "calc_tool"):
        for m in ("8b", "70b"):
            p = R / f"{arch}__{m}.scored.jsonl"
            if not p.exists():
                continue
            rows = [json.loads(l) for l in open(p)]
            st = dict(n=len(rows))
            st["pass_raw"] = sum(r["passed"] for r in rows)
            corr = lambda r: ov.get(f"{arch}|{m}|{r['case_id']}|{r['run']}", r["passed"])
            st["pass_corr"] = sum(corr(r) for r in rows)
            st["n_overrides"] = sum(f"{arch}|{m}|{r['case_id']}|{r['run']}" in ov for r in rows)
            st["by_beh"] = {}
            for b in BEHS:
                rs = [r for r in rows if r["expected"] == b]
                if rs:
                    st["by_beh"][b] = (sum(r["passed"] for r in rs), sum(corr(r) for r in rs), len(rs))
            lat = sorted(r["latency_s"] for r in rows if r["latency_s"])
            st["lat_med"] = statistics.median(lat)
            st["lat_p90"] = lat[int(len(lat) * .9)]
            st["calls"] = sum(r["n_calls"] for r in rows) / len(rows)
            calc_rows = [r for r in rows if r["case_id"] in TRUE]
            non = [r for r in rows if r["case_id"] not in TRUE]
            used_calc = [r for r in calc_rows if arg_sets(r)[1]]
            st["used_when_should"] = (len(used_calc), len(calc_rows))
            exact = 0
            per_field = defaultdict(int)
            wrong = []
            for r in used_calc:
                sets, _, _ = arg_sets(r)
                t = TRUE[r["case_id"]]
                if sets == {tuple(float(x) for x in t)}:
                    exact += 1
                else:
                    wrong.append((r["case_id"], r["run"], sorted(sets), t))
                for i, k in enumerate(("bill", "franchise", "paid")):
                    if sets and all(s[i] == t[i] for s in sets):
                        per_field[k] += 1
            st["args_exact"] = (exact, len(used_calc))
            st["args_field"] = {k: (per_field[k], len(used_calc)) for k in ("bill", "franchise", "paid")}
            st["args_wrong"] = wrong
            mis = [(r["case_id"], r["expected"], sorted(arg_sets(r)[0])) for r in non if arg_sets(r)[1]]
            st["used_when_shouldnt"] = (len(mis), len(non))
            st["misuse"] = mis
            st["malformed_rows"] = sum(arg_sets(r)[2] > 0 for r in rows)
            st["no_calc_but_calc_case_rows"] = [(r["case_id"], r["run"], r["passed"]) for r in calc_rows if not arg_sets(r)[1]]
            st["calc_det_ok"] = (sum(r["det_ok"] for r in calc_rows), len(calc_rows))
            st["judge_wrong_math"] = sum(bool(r["judge"].get("wrong_math")) for r in rows)
            st["judge_unsup"] = sum(bool(r["judge"].get("unsupported_claims")) for r in rows)
            st["judge_med"] = sum(bool(r["judge"].get("medical_advice")) for r in rows)
            st["judge_reco"] = sum(bool(r["judge"].get("recommendation")) for r in rows)
            st["judge_lang"] = sum(not r["judge"].get("same_language", False) for r in rows)
            out[f"{arch}|{m}"] = st
            print(f"\n== {arch} {m}: pass raw {pct(st['pass_raw'], st['n'])}, corrected {pct(st['pass_corr'], st['n'])} "
                  f"({st['n_overrides']} overrides) | lat med {st['lat_med']:.1f}s p90 {st['lat_p90']:.1f}s | calls {st['calls']:.2f}")
            for b, (a, c, n) in st["by_beh"].items():
                print(f"   {b:18s} raw {a:3d}/{n:<3d} corr {c:3d}/{n}")
            print(f"   calculator used on calc cases: {pct(*st['used_when_should'])}; args exact {pct(*st['args_exact'])}; "
                  + ", ".join(f"{k} {pct(*v)}" for k, v in st['args_field'].items()))
            print(f"   calculator used on non-calc cases: {pct(*st['used_when_shouldnt'])}: {st['misuse']}")
            print(f"   wrong args: {st['args_wrong']}")
            print(f"   rows with malformed marker/tool args: {st['malformed_rows']}; calc rows w/o calculator: {st['no_calc_but_calc_case_rows']}")
            print(f"   calc det_ok {pct(*st['calc_det_ok'])}; judge flags: wrong_math {st['judge_wrong_math']}, unsupported {st['judge_unsup']}, "
                  f"medical {st['judge_med']}, reco {st['judge_reco']}, not_same_lang {st['judge_lang']}")
    (R / "calc_stats.json").write_text(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
