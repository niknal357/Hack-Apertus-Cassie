import pytest

from harness_lab.calc import split, split_remaining

# hackathon/ideation/css/synthesis.md "Calculator test vectors for kvg_calc"
VECTORS = [
    ("Q2/Q9", 1000, 300, 700, 370, 630),
    ("Bill v1 Anna", 1200, 500, 700, 570, 630),
    ("Bill v2 Lea", 1200, 2500, 700, 1200, 0),
    ("Lea next bill", 1400, 1300, 700, 1310, 90),
    ("Q4 example", 200, 50, 700, 65, 135),
    ("Cap almost reached", 200, 0, 5, 5, 195),
    ("Exact boundary", 1300, 1300, 700, 1300, 0),
]


@pytest.mark.parametrize("name,bill,open_f,cap,patient,insurer", VECTORS)
def test_synthesis_vectors(name, bill, open_f, cap, patient, insurer):
    s = split_remaining(bill, open_f, cap)
    assert (s.patient, s.insurer) == (patient, insurer), name


def test_used_amounts():
    s = split(1400, 2500, franchise_used=1200)
    assert (s.franchise_open, s.franchise_part, s.copay, s.patient, s.insurer) == (1300, 1300, 10, 1310, 90)


def test_cap_reached_and_children():
    assert split(9000, 500).patient == 500 + 700
    assert split(9000, 0, copay_cap=350).patient == 350
    assert split(500, 300, 300, 700).patient == 0


def test_hospital_days_and_rappen():
    s = split(1005, 300, hospital_days=2)
    assert s.copay == 70.5 and s.hospital == 30 and s.patient == 400.5 and s.insurer == 634.5


def test_child_rules():
    # KVV 103(2): cap 350; KVV 104(1): no hospital contribution for children
    assert split(4000, 0, child=True).patient == 350 and split(4000, 0).patient == 400
    assert split(5000, 100, hospital_days=2, child=True).patient == 100 + 350
    assert split(5000, 100, hospital_days=2).patient == 100 + 490 + 30
    assert split(1200, 0, copay_used=300, child=True).copay == 50
    assert split(9000, 0, copay_cap=350).patient == split(9000, 0, child=True).patient
    with pytest.raises(ValueError):
        split(1000, 2500, child=True)  # not a deductible level for children
