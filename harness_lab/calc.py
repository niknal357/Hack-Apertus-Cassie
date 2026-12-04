"""The lab's own reference calculator, written from the rule in hackathon/partners/css/legal-rules.md:

    D          = min(bill, max(0, deductible - deductible already used))
    co-payment = min(10% of (bill - D), max(0, cap - co-payment already used))
    customer pays D + co-payment + 15 per chargeable hospital day

All arithmetic is in integer Rappen. Rounding of the 10 % is half-up to the Rappen (the law sets no rule;
the CSS statement decides, so the oracle accepts +-1 Rappen... in practice inputs are whole francs).
It is deliberately independent of css_harness.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

HOSPITAL_DAY_RP = 1500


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
          copay_cap: float = 700, hospital_days: int = 0) -> Split:
    b, f, fu, cu, cap = (to_rp(x) for x in (bill, franchise, franchise_used, copay_used, copay_cap))
    open_f = max(0, f - fu)
    d = min(b, open_f)
    ten = (b - d) * 10
    co = min(ten // 100 + (1 if ten % 100 >= 50 else 0), max(0, cap - cu))
    hosp = hospital_days * HOSPITAL_DAY_RP
    patient = d + co + hosp
    insurer = b - d - co
    return Split(*(from_rp(x) for x in (b, open_f, d, co, hosp, patient, insurer)))


def split_remaining(bill: float, franchise_open: float, cap_open: float = 700) -> Split:
    """Variant used by the synthesis test vectors: remaining deductible and remaining cap given directly."""
    return split(bill, franchise_open, 0, 0, cap_open)
