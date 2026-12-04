"""Cost-sharing calculator (KVG Art. 64, KVV Art. 103). Integer Rappen, no model involved.

    D          = min(bill, max(0, franchise - franchise already used))
    co-payment = min(10% of (bill - D), max(0, cap - co-payment already used))
    customer pays D + co-payment + 15 per chargeable hospital day

Source of the formula and its limits: hackathon/partners/css/legal-rules.md.
Test vectors: hackathon/ideation/css/synthesis.md.
"""

from __future__ import annotations

from dataclasses import dataclass

ADULT_CAP = 700
CHILD_CAP = 350
# fact-F1 and KVV Art. 93: ordinary and optional annual deductible levels.
ADULT_FRANCHISES = (300, 500, 1000, 1500, 2000, 2500)
CHILD_FRANCHISES = (0, 100, 200, 300, 400, 500, 600)
HOSPITAL_DAY = 15


def rappen(chf: float | int) -> int:
    return int(round(float(chf) * 100))


def fmt(rp: int) -> str:
    """Rappen -> the one number format used in every sentence and card: "1000", "65.50"."""
    whole, cents = divmod(abs(int(rp)), 100)
    s = f"{whole}" if cents == 0 else f"{whole}.{cents:02d}"
    return "-" + s if rp < 0 else s


@dataclass(frozen=True)
class Split:
    """All amounts in Rappen."""

    bill: int
    franchise: int
    franchise_used: int
    copay_used: int
    cap: int
    franchise_open: int  # before this bill
    franchise_part: int  # of this bill
    rest: int  # bill minus franchise part
    copay_raw: int  # 10 % of rest, before the cap
    copay: int
    capped: bool
    hospital_days: int
    hospital: int
    patient: int
    insurer: int
    assumed_franchise_used: bool  # the caller did not say what was already used
    assumed_copay_used: bool
    hospital_exempt: bool = False

    def amounts(self) -> dict[str, str]:
        """Every amount as it may appear in a sentence."""
        keys = ("bill", "franchise", "franchise_used", "copay_used", "cap", "franchise_open", "franchise_part",
                "rest", "copay_raw", "copay", "hospital", "patient", "insurer")
        return {k: fmt(getattr(self, k)) for k in keys}

    def card(self) -> dict:
        d = self.amounts()
        d.update(capped=self.capped, hospital_days=self.hospital_days, currency="CHF",
                 assumptions=self.assumptions())
        return d

    def assumptions(self) -> list[str]:
        a = ["covered_by_basic_insurance", "one_person_one_calendar_year"]
        if self.assumed_franchise_used:
            a.append("franchise_used_0")
        if self.assumed_copay_used:
            a.append("copay_used_0")
        if self.hospital_exempt:
            a.append("hospital_exempt_education")
        return a

    def steps(self) -> list[dict]:
        d = self.amounts()
        steps = [
            {"step": "franchise_open", "formula": f"max(0, {d['franchise']} - {d['franchise_used']})",
             "value": d["franchise_open"]},
            {"step": "franchise_part", "formula": f"min({d['bill']}, {d['franchise_open']})",
             "value": d["franchise_part"]},
            {"step": "rest", "formula": f"{d['bill']} - {d['franchise_part']}", "value": d["rest"]},
            {"step": "copay_raw", "formula": f"10% * {d['rest']}", "value": d["copay_raw"]},
            {"step": "copay", "formula": f"min({d['copay_raw']}, max(0, {d['cap']} - {d['copay_used']}))",
             "value": d["copay"]},
        ]
        if self.hospital_days:
            steps.append({"step": "hospital", "formula": f"{self.hospital_days} * {HOSPITAL_DAY}",
                          "value": d["hospital"]})
        steps.append({"step": "patient", "formula": " + ".join(
            [d["franchise_part"], d["copay"]] + ([d["hospital"]] if self.hospital_days else [])),
            "value": d["patient"]})
        steps.append({"step": "insurer", "formula": f"{d['bill']} - {d['patient']}",
                      "value": d["insurer"]})
        return steps


class UsedAmountError(ValueError):
    def __init__(self, field: str):
        self.field = field
        super().__init__(f"{field} exceeds its annual limit")


def split(bill: float, franchise: float, franchise_used: float | None = None, copay_used: float | None = None,
          cap: float | None = None, child: bool = False, hospital_days: int = 0, hospital_exempt: bool = False) -> Split:
    """All inputs in CHF. `None` for the used amounts means "not stated", calculated as 0 and flagged."""
    b, f = rappen(bill), rappen(franchise)
    if b < 0 or f < 0:
        raise ValueError("negative amount")
    fu = max(0, rappen(franchise_used or 0))
    cap_rp = rappen(cap if cap is not None else (CHILD_CAP if child else ADULT_CAP))
    cu = max(0, rappen(copay_used or 0))
    # fact-F1 and fact-F3: neither annual balance can have used more than its limit.
    if fu > f:
        raise UsedAmountError("franchise_used")
    if cu > cap_rp:
        raise UsedAmountError("copay_used")
    f_open = max(0, f - fu)
    f_part = min(b, f_open)
    rest = b - f_part
    co_raw = (rest + 5) // 10  # 10 %, half a Rappen rounds up
    co = min(co_raw, max(0, cap_rp - cu))
    # fact-F6 (KVV Art. 104): children and young adults in education pay no daily contribution.
    days = 0 if child or hospital_exempt else max(0, int(hospital_days))
    hosp = days * HOSPITAL_DAY * 100
    return Split(bill=b, franchise=f, franchise_used=fu, copay_used=cu, cap=cap_rp, franchise_open=f_open,
                 franchise_part=f_part, rest=rest, copay_raw=co_raw, copay=co, capped=co < co_raw,
                 hospital_days=days, hospital=hosp, patient=f_part + co + hosp, insurer=max(0, b - f_part - co - hosp),
                 assumed_franchise_used=franchise_used is None, assumed_copay_used=copay_used is None,
                 hospital_exempt=hospital_exempt and hospital_days > 0 and not child)


def compare(bill: float, child: bool = False, franchise_used: float | None = None,
            copay_used: float | None = None) -> list[dict]:
    """The same bill at every franchise level, calculated the same way. No ranking, no recommendation."""
    rows = []
    for level in (CHILD_FRANCHISES if child else ADULT_FRANCHISES):
        s = split(bill, level, franchise_used, copay_used, child=child)
        rows.append({"franchise": fmt(s.franchise), "patient": fmt(s.patient), "insurer": fmt(s.insurer)})
    return rows
