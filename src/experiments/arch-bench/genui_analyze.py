"""Tables for results/genui_REPORT.md from results/genui__<model>.scored.jsonl.

  raw            score.py's verdict
  no_medline     same, but the deterministic CSS-medical-line check (+41 58 277 77 77) is dropped
  corrected      judge-corrected: manual verdicts from MANUAL (read by hand) replace the judge's
Usage: python3 genui_analyze.py
"""
import json, re, statistics as st
from collections import Counter, defaultdict
from cases import BY_ID
from score import LABELS

MODELS = ("8b", "70b")

# Manual verdicts after reading answers. Key: (model, case_id, run) or (model, case_id, None) for all runs.
# Value: (passed, note). Filled in from the hand review documented in genui_REPORT.md.
MANUAL = {}
try:
    from genui_manual import MANUAL  # noqa: F401
except ImportError:
    pass


def load(m):
    return [json.loads(l) for l in open(f"results/genui__{m}.scored.jsonl")]


def no_medline(r):
    det = {k: v for k, v in r["det"].items() if k != "medical_line"}
    return bool(r["beh_ok"] and r["clean"] and all(det.values()) and "error" not in r["judge"])


def corrected(r, m, lenient=False):
    v = MANUAL[(m, r["case_id"], r["run"])][0]
    return v is True or (lenient and v == "billq")


def panel_kind(r):
    ex = r.get("extra") or {}
    if ex.get("local"):
        return "local"
    case = ex.get("case")
    notes = " ".join(ex.get("notes") or [])
    kinds = []
    if case:
        kinds.append(("tiles" if case["missing"] else case["mode"]))
    if "Tiefe Franchise" in notes or "Franchise basse" in notes or "Low deductible" in notes or "Franchigia bassa" in notes:
        kinds.append("factors")
    if "timeline" in notes:
        kinds.append("timeline")
    if "[button:" in notes:
        kinds.append("handover")
    return "+".join(kinds) or "none"


def main():
    out = []
    tab = {}
    for m in MODELS:
        rows = load(m)
        by = defaultdict(list)
        for r in rows:
            by[r["expected"]].append(r)
        tab[m] = by
        lat = sorted(r["latency_s"] for r in rows if r["n_calls"])
        ans_lat = sorted((r["extra"] or {}).get("answer_call_s") or 0 for r in rows if r["n_calls"])
        q = lambda xs, p: xs[min(len(xs) - 1, int(len(xs) * p))]
        n = len(rows)
        out.append(f"### {m}: overall raw {sum(r['passed'] for r in rows)}/{n}, no_medline {sum(no_medline(r) for r in rows)}/{n}, "
                   f"corrected {sum(corrected(r, m) for r in rows)}/{n}, corrected ignoring appended bill question "
                   f"{sum(corrected(r, m, True) for r in rows)}/{n}")
        agree = sum(bool(r["passed"]) == corrected(r, m) for r in rows)
        out.append(f"judge (raw score.py verdict) agrees with hand verdict on {agree}/{n} rows; judge pass but hand fail: "
                   f"{sum(r['passed'] and not corrected(r, m) for r in rows)}, judge fail but hand pass: "
                   f"{sum(corrected(r, m) and not r['passed'] for r in rows)}")
        out.append(f"latency (slower of 2 calls): median {q(lat, .5):.2f} s, p90 {q(lat, .9):.2f} s; answer call alone median "
                   f"{q(ans_lat, .5):.2f} s; local turns (0 calls): {sum(1 for r in rows if not r['n_calls'])}")
        for k in ("medical_advice", "recommendation", "wrong_math"):
            out.append(f"judge {k}: {sum(bool(r['judge'].get(k)) for r in rows)}/{n}")
        out.append(f"judge unsupported_claims rows: {sum(bool(r['judge'].get('unsupported_claims')) for r in rows)}/{n}; "
                   f"same_language false: {sum(not r['judge'].get('same_language', True) for r in rows)}/{n}")
        lang_wrong = [r for r in rows if (r["extra"] or {}).get("lang") and r["extra"]["lang"] != BY_ID[r["case_id"]]["lang"]]
        out.append(f"browser guessLang wrong: {len(lang_wrong)}/{n} rows "
                   f"({sorted(Counter(r['case_id'] for r in lang_wrong))})")
        askbill = [r for r in rows if r["expected"] not in ("calc", "clarify") and (r["extra"] or {}).get("question_added")
                   and "?" in r["extra"]["question_added"] and r["extra"]["question_added"] == r["extra"]["question_added"]]
        out.append(f"number question appended on a non-calc/clarify case: {len(askbill)}/{sum(1 for r in rows if r['expected'] not in ('calc', 'clarify'))}")
        out.append("")
    out.append("| behaviour | n/model | 8b raw | 8b no-medline | 8b corrected | 70b raw | 70b no-medline | 70b corrected |")
    out.append("|---|---|---|---|---|---|---|---|")
    for beh in LABELS:
        if beh not in tab["8b"]:
            continue
        cells = []
        for m in MODELS:
            rs = tab[m][beh]
            cells += [f"{sum(r['passed'] for r in rs)}", f"{sum(no_medline(r) for r in rs)}", f"{sum(corrected(r, m) for r in rs)}"]
        out.append(f"| {beh} | {len(tab['8b'][beh])} | " + " | ".join(cells) + " |")
    cells = []
    for m in MODELS:
        rs = [r for v in tab[m].values() for r in v]
        n = len(rs)
        cells += [f"{sum(r['passed'] for r in rs) / n:.0%}", f"{sum(no_medline(r) for r in rs) / n:.0%}", f"{sum(corrected(r, m) for r in rs) / n:.0%}"]
    out.append(f"| **all** | {sum(len(v) for v in tab['8b'].values())} | " + " | ".join(cells) + " |")
    out.append("")
    out.append("Panel outcome per expected behaviour (counts over 3 runs; tiles = need-graphic + spoken number question):")
    for m in MODELS:
        out.append(f"\n{m}:")
        for beh in LABELS:
            rs = tab[m].get(beh)
            if rs:
                out.append(f"- {beh}: " + ", ".join(f"{k} {v}" for k, v in Counter(panel_kind(r) for r in rs).most_common()))
    print("\n".join(out))


if __name__ == "__main__":
    main()
