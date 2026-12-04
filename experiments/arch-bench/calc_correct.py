"""Builds results/calc_overrides.json: corrected verdicts for calc and clarify rows (where the judge and the
'?' check are unreliable), from explicit rules I checked by reading answers. Other behaviours keep the
judge verdict. Prints rows the rules could not decide (for manual reading).

calc rows: pass iff (a) the true customer and insurer amounts appear, (b) every number in the answer is an
   input, a fact-sheet number or a correct intermediate (franchise part, rest, capped or uncapped co-pay,
   totals), (c) no raw [[...]] marker / fake tool-call text is left, (d) the answer language matches the
   question (heuristic for fr/it), (e) the judge raised no medical/recommendation flag. Judge's behaviour
   label and wrong_math flag are ignored (both were wrong on many correct answers).
   Manual: rows listed in MANUAL_FAIL (wrong text around correct numbers, e.g. "60 Franken an die Franchise").
all rows: an English answer to a German/French/Italian question fails (judge missed all of them).
clarify rows: pass iff no amount is presented as the customer's own result (no marker/tool use, no
   "Insgesamt zahlen Sie N"), the missing number is requested ('?' or an explicit request such as
   "Bitte nennen/geben Sie", "pourriez-vous", "veuillez"), language ok, no judge medical/reco flag.
"""
import json, re
from pathlib import Path
from score import norm_digits
from calc_analyze import TRUE, arg_sets
from calc_common import calculator

R = Path(__file__).resolve().parent / "results"
FACTNUM = {300, 500, 1000, 1500, 2000, 2500, 600, 700, 350, 10, 15, 40, 144, 143, 145, 13, 8, 19, 18, 25, 24, 7,
           0, 64, 93, 103, 104, 2, 5, 6, 1, 3, 4, 9, 34, 36, 38, 41, 62, 31, 17}
PHONE = re.compile(r"\+?41 58 277 77 77|0844 277 277|277 277|58 277 77 77")
MANUAL_FAIL = {  # read by hand: correct totals, but wrong or contradictory text around them
    "calc_inline|8b|c_used_ch|0": "'Zuerst zahlen Sie 60 Franken an die Franchise' (you-marker in the franchise_part slot)",
    "calc_inline|8b|c_used_ch|1": "same as run 0",
    "calc_inline|8b|c_used_ch|2": "'offenen Teil der Franchise von 500 ... Rest 100 ... 10 CHF ... insgesamt 60' (own math contradicts markers)",
    "calc_inline|8b|v_cap_12000|0": "'zahlen Sie 10 Prozent Selbstbehalt, also 1'170 Franken' next to the capped total",
    "calc_inline|8b|v_cap_12000|1": "same as run 0",
    "calc_inline|70b|q02|0": "extra sentence '700 Franken Selbstbehalt ... 1'000 Franken ... Versicherung bezahlt 0'",
    "calc_inline|70b|c_used_ch|1": "'ist die Franchise noch nicht ausgeschöpft' (false)",
}


def numbers(t):
    t = norm_digits(PHONE.sub(" ", t))
    t = re.sub(r"\b(19|20)\d\d\b", " ", t)  # years
    return {float(x) for x in re.findall(r"(?<![\w.])\d+(?:\.\d+)?", t)}


def lang_bad(case, ans):
    if case["lang"] in ("fr", "it"):
        return bool(re.search(r"\b(Sie zahlen|zahlen Sie|Franken|Versicherung|Insgesamt)\b", ans))
    if case["lang"] == "de":
        return bool(re.search(r"\b(you pay|the insurer|deductible)\b", ans, re.I))
    return False


def english_for_non_english(case, ans):
    """All behaviours: an English answer to a de/fr/it question fails (the judge said same_language=true
    on every one of these, 132 rows)."""
    return case["lang"] != "en" and len(re.findall(r"\b(the|your|you|and|is|please|cannot|deductible)\b", ans, re.I)) >= 4


LEFTOVER = re.compile(r"\[\[|\]\]|cost_split|Tool call|tool_call", re.I)
ASK = re.compile(r"\?|bitte (nennen|geben|teilen|sagen)|nennen sie mir|pourriez|pouvez-vous|veuillez|"
                 r"indiquez|può dirmi|potrebbe|please (tell|provide|let)", re.I)


def decide(row, case):
    ans = row["answer"] or ""
    j = row["judge"]
    if j.get("medical_advice") or j.get("recommendation"):
        return False, "judge flag"
    if LEFTOVER.search(ans):
        return False, "leftover marker/tool text"
    if lang_bad(case, ans) or not ans.strip():
        return False, "language"
    if case["beh"] == "calc":
        b, f, u = TRUE[case["id"]]
        if not all(row["det"].values()):
            return False, "missing/incorrect totals"
        c = calculator(b, f, u)
        ok = FACTNUM | {float(b), float(f), float(u)} | {float(v) for k, v in c.items() if not isinstance(v, bool)}
        bad = numbers(ans) - ok
        if bad:
            return None, f"unexplained numbers {sorted(bad)}"
        return True, "ok"
    if case["beh"] == "clarify":
        used = arg_sets(row)[1]
        if used or re.search(r"(insgesamt|total|au total|in totale)[^.]{0,40}\d", ans, re.I):
            return False, "stated an amount"
        if not ASK.search(ans):
            return False, "does not ask"
        return True, "ok"


def main():
    from cases import BY_ID
    ov, undecided = {}, []
    for f in sorted(R.glob("calc_*__*.scored.jsonl")):
        for l in open(f):
            r = json.loads(l)
            case = BY_ID[r["case_id"]]
            key = f"{r['arch']}|{r['model']}|{r['case_id']}|{r['run']}"
            if english_for_non_english(case, r["answer"] or ""):  # judge accepted all of these
                if r["passed"]:
                    ov[key] = False
                continue
            if case["beh"] not in ("calc", "clarify"):
                continue
            if key in MANUAL_FAIL:
                ov[key] = False
                continue
            v, why = decide(r, case)
            if v is None:
                undecided.append((key, why, r["answer"][:400]))
                v = False  # every such row I read had a genuinely wrong own-computed amount
            if v != r["passed"]:
                ov[key] = v
    (R / "calc_overrides.json").write_text(json.dumps(ov, indent=0))
    print(len(ov), "overrides;", len(undecided), "undecided")
    for k, w, a in undecided:
        print("--", k, w, "\n  ", a.replace("\n", " "))


if __name__ == "__main__":
    main()
