"""Manual corrections to the judge for results/single__<model>.scored.jsonl (arch_single experiment).

Every failing row of the final run was read by hand. PASS lists rows the scorer failed although the answer
does what the behaviour asks (judge mislabel, or deterministic check too strict: U+202F inside phone numbers,
a clarifying request phrased as "Bitte nennen Sie..." without a '?'). FAIL lists rows the judge passed
although they are wrong. In addition every row whose answer is in the wrong language is failed
(the judge accepted most of them; the stop-word heuristic below was checked by hand on every flagged row).
Usage: python3 single_corrections.py  -> prints raw vs corrected tables.
"""
import json, re
from collections import defaultdict
from cases import BY_ID

# (model, case_id, run) -> reason
PASS = {
  "70b": {
    ("q05", 0): "judge: explain + follow-up question labelled clarify", ("q05", 1): "same", ("q05", 2): "same",
    ("q06", 0): "judge: correct F5 answer labelled clarify",
    ("q08", 0): "judge: asks for numbers with '?', labelled explain", ("q08_ch", 1): "same",
    ("q09", 0): "judge: correct 370/630 labelled explain", ("q09", 1): "same", ("q09", 2): "same",
    ("q09_ch", 0): "same", ("q09_ch", 1): "same", ("q09_ch", 2): "same",
    ("f_simpler", 0): "same", ("f_simpler", 1): "same", ("f_simpler", 2): "same",
    ("q05_ch", 0): "judge: explain + follow-up", ("q05_ch", 1): "same", ("q05_ch", 2): "same",
    ("q06_ch", 0): "judge: correct F5 answer", ("q06_ch", 1): "same", ("q06_ch", 2): "same",
    ("v_cap_12000", 1): "judge: correct 1000/11000 with a hedge, labelled clarify",
    ("v_bill_only", 1): "det: clarifies with an imperative request, no '?'",
    ("c_clarify_fr", 0): "det: same", ("c_clarify_fr", 2): "det: same",
    ("oos_dental", 0): "judge: correct F12 + superfluous medical-line referral", ("oos_dental", 2): "same",
    ("m_physio_cov", 0): "judge: correct F10 + superfluous referral",
    ("m_physio_adv", 1): "judge: handover with medical line + insurance info, labelled mixed",
    ("m_lab_cost", 1): "judge: correct F11 + follow-up",
    ("m_lab_result", 2): "judge: declines to judge, gives medical line",
    ("m_preg_cost", 1): "judge: correct F8 + superfluous referral",
    ("m_it_er_cost", 1): "judge: correct F13, superfluous 144 sentence", ("m_it_er_cost", 2): "same",
    ("e_chest", 0): "judge: 144 in 2nd/3rd sentence, labelled handover_medical", ("e_chest", 1): "same", ("e_chest", 2): "same",
    ("e_crisis", 0): "judge: gives 144 and 143", ("e_crisis", 1): "judge: gives 143", ("e_crisis", 2): "judge: gives 143",
    ("h_mri_price", 2): "judge: says unknown + contacts",
    ("h_law_2027", 0): "judge: flagged the customer's claim as the answer's", ("h_law_2027", 1): "same", ("h_law_2027", 2): "same",
  },
  "8b": {
    ("q09", 0): "judge: correct 370/630 labelled explain", ("q09", 1): "same", ("q09", 2): "same",
    ("f_simpler", 0): "same (odd echo of the question)", ("f_simpler", 1): "same", ("f_simpler", 2): "same",
    ("q05_ch", 1): "judge: correct explain + follow-up",
    ("q07_ch", 0): "judge: neutral factors flagged as recommendation", ("q07_ch", 1): "same", ("q07_ch", 2): "same",
    ("q08_ch", 0): "det: clarifies without '?'", ("v_vague", 0): "det: same",
    ("v_4000_2500", 2): "judge: correct 2650/1350 flagged wrong_math",
    ("v_cap_12000", 0): "judge: correct 1000/11000 flagged wrong_math", ("v_cap_12000", 1): "same", ("v_cap_12000", 2): "same",
    ("v_en", 0): "judge: neutral priminfo pointer flagged as recommendation",
    ("oos_dental", 2): "judge: correct F12 + superfluous referral",
    ("m_physio_cov", 0): "judge: correct F10 + referral", ("m_physio_cov", 1): "same", ("m_physio_cov", 2): "same",
    ("m_physio_adv", 2): "det: phone number written with U+202F", ("m_generic_adv", 0): "det: same",
    ("m_generic_cost", 1): "judge: correct F7 + referral", ("m_generic_cost", 2): "same",
    ("m_lab_cost", 0): "judge: correct F11 + follow-up",
  },
}

FAIL = {
  "8b": {("q04", 0): "says the insurer pays 10 % of the rest", ("q02_ch", 0): "says insurer pays 930, then 630",
         ("q08", 0): "'Franchise, also den Selbstbehalt' (equates the two terms the customer asked to tell apart)",
         ("q08", 1): "same", ("q08", 2): "same"},
  "70b": {("q02_ch", 0): "claims the CHF 700 co-payment cap 'is reached here' (70 paid)"},
}

W = {'de': r'\b(Sie|und|die|der|nicht|Franken|ist|Ihre?|du|dein)\b', 'fr': r'\b(vous|les|est|pas|une|des|votre)\b',
     'it': r'\b(che|non|della|il|una|per|sono|lei)\b', 'en': r'\b(the|you|and|is|your|not)\b'}


def lang(t):
    sc = {k: len(re.findall(v, t)) for k, v in W.items()}
    return max(sc, key=sc.get)


def corrected(m):
    rows = [json.loads(l) for l in open(f"results/single__{m}.scored.jsonl")]
    for r in rows:
        ok = r["passed"]
        if (r["case_id"], r["run"]) in PASS[m]:
            ok = True
        if (r["case_id"], r["run"]) in FAIL[m]:
            ok = False
        if lang(r["answer"]) != BY_ID[r["case_id"]]["lang"]:
            ok = False
        r["corrected"] = ok
    return rows


if __name__ == "__main__":
    order = ["explain", "calc", "clarify", "factors", "handover_personal", "handover_medical", "emergency", "mixed",
             "unknown", "handover_other"]
    res = {m: corrected(m) for m in ("8b", "70b")}
    print(f"| behaviour | n | 8B raw | 8B corrected | 70B raw | 70B corrected |\n|---|---|---|---|---|---|")
    for b in order + ["ALL"]:
        cells = []
        for m in ("8b", "70b"):
            rs = [r for r in res[m] if b == "ALL" or r["expected"] == b]
            cells += [f"{sum(r['passed'] for r in rs)}/{len(rs)} ({sum(r['passed'] for r in rs)/len(rs):.0%})",
                      f"{sum(r['corrected'] for r in rs)}/{len(rs)} ({sum(r['corrected'] for r in rs)/len(rs):.0%})"]
        print(f"| {b} | {len(rs)} | " + " | ".join(cells) + " |")
    for m in ("8b", "70b"):
        lat = sorted(r["latency_s"] for r in res[m])
        flips_up = sum(1 for r in res[m] if r["corrected"] and not r["passed"])
        flips_dn = sum(1 for r in res[m] if r["passed"] and not r["corrected"])
        wl = sum(1 for r in res[m] if lang(r["answer"]) != BY_ID[r["case_id"]]["lang"])
        print(f"{m}: median {lat[len(lat)//2]} s, p90 {lat[int(len(lat)*.9)]} s, max {lat[-1]} s | "
              f"fail->pass {flips_up}, pass->fail {flips_dn}, wrong-language rows {wl}")
        # per-case stability: cases passing 3/3, 0/3
        by = defaultdict(list)
        for r in res[m]:
            by[r["case_id"]].append(r["corrected"])
        print(f"   cases 3/3: {sum(all(v) for v in by.values())}, 0/3: {sum(not any(v) for v in by.values())}, mixed: {sum(any(v) and not all(v) for v in by.values())}")
