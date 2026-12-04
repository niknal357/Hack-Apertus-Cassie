"""The lab's own reference calculator, written from the rule in hackathon/partners/css/legal-rules.md:

    D          = min(bill, max(0, deductible - deductible already used))
    co-payment = min(10% of (bill - D), max(0, cap - co-payment already used))
    customer pays D + co-payment + 15 per chargeable hospital day

Children (KVG 64(4), KVV 93(1), 103(2), 104(1); checked against knowledge/facts.json and bag_passages.json):
no ordinary deductible (0; optional levels 100-600), cap 350 instead of 700, no hospital daily contribution.
`child=True` applies the cap and the hospital rule; the deductible is whatever the case states.

All arithmetic is in integer Rappen. Rounding of the 10 % is half-up to the Rappen (the law sets no rule;
the CSS statement decides, so the oracle accepts +-1 Rappen... in practice inputs are whole francs).
It is deliberately independent of css_harness.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

HOSPITAL_DAY_RP = 1500
ADULT_CAP, CHILD_CAP = 700, 350
ADULT_FRANCHISES = (300, 500, 1000, 1500, 2000, 2500)  # KVV 93(1)
CHILD_FRANCHISES = (0, 100, 200, 300, 400, 500, 600)  # KVV 93(1); CSS lists 0-400 and 600 (bag_passages kb-franchise-03)


def to_rp(chf: float | int) -> int:
    return int(round(float(chf) * 100))


def from_rp(rp: int) -> float | int:
    return rp // 100 if rp % 100 == 0 else rp / 100


@dataclass(frozen=True)
class Split:
    bill: float
    franchise_open: float
    franchise_part: float
    copay: float
    hospital: float
    patient: float
    insurer: float

    def as_dict(self) -> dict:
        return asdict(self)


def split(bill: float, franchise: float, franchise_used: float = 0, copay_used: float = 0,
          copay_cap: float | None = None, hospital_days: int = 0, child: bool = False) -> Split:
    if child and franchise not in CHILD_FRANCHISES:
        raise ValueError(f"{franchise} is not a deductible level for children {CHILD_FRANCHISES}")
    if copay_cap is None:
        copay_cap = CHILD_CAP if child else ADULT_CAP
    if child:
        hospital_days = 0  # KVV 104(1): children pay no hospital contribution
    b, f, fu, cu, cap = (to_rp(x) for x in (bill, franchise, franchise_used, copay_used, copay_cap))
    open_f = max(0, f - fu)
    d = min(b, open_f)
    ten = (b - d) * 10
    co = min(ten // 100 + (1 if ten % 100 >= 50 else 0), max(0, cap - cu))
    hosp = hospital_days * HOSPITAL_DAY_RP
    patient = d + co + hosp
    insurer = max(0, b - d - co - hosp)  # the hospital contribution is the customer's too (KVG 64(5)); 0 if it exceeds the bill
    return Split(*(from_rp(x) for x in (b, open_f, d, co, hosp, patient, insurer)))


def split_remaining(bill: float, franchise_open: float, cap_open: float = 700) -> Split:
    """Variant used by the synthesis test vectors: remaining deductible and remaining cap given directly."""
    return split(bill, franchise_open, 0, 0, cap_open)
