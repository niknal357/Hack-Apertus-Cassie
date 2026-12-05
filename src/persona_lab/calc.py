"""Reference calculator for persona rubrics.

Implements knowledge/legal_rules.json card `lr-calc-rule` (KVV 103/104) exactly:

    D          = min(bill, max(0, deductible - deductible already used))
    co-payment = min(10% of (bill - D), max(0, cap - co-payment already used))
    customer pays D + co-payment + 15 per chargeable hospital day

Amounts are handled in Rappen (integers) and returned in CHF with 2 decimals.
Cap: 700 adults, 350 children (fact-F3, kb-selbstbehalt-01); CSS Multimed 400/200
(kb-sondermodelle-01). Hospital contribution: lr-hospital-15 / kb-spitalbeitrag-01.
This file is the only place rubric numbers come from.
"""
from __future__ import annotations

ADULT_LEVELS = [300, 500, 1000, 1500, 2000, 2500]      # kb-franchise-03
CHILD_LEVELS = [0, 100, 200, 300, 400, 600]            # kb-franchise-03
ADULT_CAP, CHILD_CAP, MULTIMED_CAP = 700, 350, 400
HOSPITAL_PER_DAY = 15


def _r(chf: float) -> int:
    return int(round(chf * 100))


def _chf(rp: int) -> float:
    return rp / 100


def share(bill, deductible, used_deductible=0, cap=ADULT_CAP, used_copay=0, hospital_days=0):
    """One bill. hospital_days = chargeable days (discharge day already excluded)."""
    b, f, uf, c, uc = map(_r, (bill, deductible, used_deductible, cap, used_copay))
    d = min(b, max(0, f - uf))
    copay = min(round((b - d) / 10), max(0, c - uc))  # to the Rappen; CSS statement decides rounding
    contrib = _r(HOSPITAL_PER_DAY) * hospital_days
    you = d + copay + contrib
    return {
        "bill": _chf(b), "deductible_part": _chf(d), "copay_part": _chf(copay),
        "hospital_contribution": _chf(contrib), "customer_pays": _chf(you),
        "insurer_pays": _chf(b - d - copay),
        "deductible_used_after": _chf(uf + d), "deductible_open_after": _chf(max(0, f - uf - d)),
        "copay_used_after": _chf(uc + copay), "copay_room_after": _chf(max(0, c - uc - copay)),
    }


def sequence(bills, deductible, used_deductible=0, cap=ADULT_CAP, used_copay=0, hospital_days=None):
    """Several bills in the order the insurer receives them (kb-jahr-01)."""
    out, uf, uc = [], used_deductible, used_copay
    hospital_days = hospital_days or [0] * len(bills)
    for b, hd in zip(bills, hospital_days):
        s = share(b, deductible, uf, cap, uc, hd)
        out.append(s)
        uf, uc = s["deductible_used_after"], s["copay_used_after"]
    total = round(sum(s["customer_pays"] for s in out), 2)
    return {"bills": out, "customer_pays_total": total,
            "insurer_pays_total": round(sum(s["insurer_pays"] for s in out), 2)}


def level_table(annual_costs, child=False, cap=None):
    """Same yearly cost at every deductible level, nothing used before. No premiums."""
    levels = CHILD_LEVELS if child else ADULT_LEVELS
    cap = cap or (CHILD_CAP if child else ADULT_CAP)
    return {str(f): share(annual_costs, f, 0, cap, 0)["customer_pays"] for f in levels}


def worst_case(deductible, cap=ADULT_CAP):
    """Maximum yearly cost sharing without hospital days (kb-wahl-01)."""
    return deductible + cap


if __name__ == "__main__":
    # Official test question 2: deductible 300, bill 1000 -> 370 (data_description.md)
    assert share(1000, 300)["customer_pays"] == 370.0
    # Sample bill v1 (Anna, deductible 500, bill 1200) -> 570 / 630
    s = share(1200, 500)
    assert (s["customer_pays"], s["insurer_pays"]) == (570.0, 630.0)
    # Sample bill v2 (Lea, deductible 2500, bill 1200) -> 1200 / 0, 1300 open
    s = share(1200, 2500)
    assert (s["customer_pays"], s["deductible_open_after"]) == (1200.0, 1300.0)
    print("calc self-test ok")
