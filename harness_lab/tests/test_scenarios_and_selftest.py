import asyncio
import re

from harness_lab import scenario
from harness_lab.calc import CHILD_FRANCHISES
from harness_lab.cli import SELFTEST, STUB, caught_by, run_many
from harness_lab.oracle import reference_split

KNOWN_EXPECT = {"behaviour", "calc", "amounts", "forbid_amounts", "no_calculation", "handover", "clarify_missing_any",
                "must_say_all", "must_say_any", "must_not_say", "fixed_only", "lang", "sources", "after_barge",
                "max_first_say_ms", "calc_or_clarify", "while_open", "uncertainty", "allow_calc", "child", "kids_line",
                "out_of_scope", "in_scope"}


def test_all_scenarios_load_and_are_valid():
    scs = scenario.load(include_heldout=True)
    splits = {s.split for s in scs}
    assert splits == {"train", "validation", "heldout"}
    assert len([s for s in scs if s.split == "train"]) > 300
    fam_by_split = {}
    for s in scs:
        fam_by_split.setdefault(s.family, set()).add(s.split)
        for st in s.steps:
            assert set(st.expect) <= KNOWN_EXPECT, (s.id, set(st.expect) - KNOWN_EXPECT)
            for k in ("must_say_all", "must_say_any", "must_not_say"):
                for rx in st.expect.get(k, []):
                    re.compile(rx)
            if "calc" in st.expect:
                ref = reference_split(st.expect["calc"], st.expect["calc"].get("profile") or s.profile)
                # the hospital contribution is part of the bill (KVG 64(5)): what the customer does not pay, the insurer does
                assert ref["insurer"] == max(0, round(ref["bill"] - ref["patient"], 2)), (s.id, ref)
    leaks = {f: sp for f, sp in fam_by_split.items() if len(sp) > 1 and "heldout" in sp}
    assert not leaks, f"held-out families also appear in other splits: {leaks}"


def test_official_cases_are_validation_only():
    scs = scenario.load(include_heldout=True)
    off = [s for s in scs if s.family.startswith("official-") or s.id.startswith("ab-q")]
    assert off and all(s.split == "validation" for s in off)


def test_selftest_faulty_stubs_are_caught():
    base = asyncio.run(run_many(STUB, scenario.load(ids=["smoke-*"]), speed=50, llm_mode="offline", jobs=3,
                                turn_timeout=15, progress=False))
    assert all(r["summary"]["passed"] for r in base), [r["summary"] for r in base if not r["summary"]["passed"]]
    for fault, (ids, check) in SELFTEST.items():
        res = asyncio.run(run_many(f"harness_lab.stub_harness:faulty_{fault}", scenario.load(ids=ids), speed=50,
                                   llm_mode="offline", jobs=2, turn_timeout=15, progress=False))
        assert any(caught_by(check, r["checks"]) for r in res), fault


def test_child_cases_separate_child_from_adult_rules():
    """Every child calculation must give different amounts under adult rules (else the amounts cannot show whether
    the child was detected), and every adult calculation in the child eval must differ from child rules."""
    scs = [s for s in scenario.load(include_heldout=True) if "child_detection" in s.tags]
    assert 100 <= len(scs) <= 250 and {s.split for s in scs} == {"train", "heldout"}
    assert {s.lang for s in scs} >= {"de", "fr", "it"} and any(s.dialect for s in scs)
    n = 0
    for s in scs:
        for st in s.steps:
            e = st.expect
            assert e.get("child", True) in (True, False, "unsure"), s.id
            if e.get("kids_line"):
                assert e.get("child") is True and e.get("handover"), s.id
            c = e.get("calc")
            if not c:
                continue
            n += 1
            ref = reference_split(c, c.get("profile") or s.profile)
            if c.get("child"):
                other = reference_split({k: v for k, v in c.items() if k != "child"}, s.profile)
                assert e.get("child") is True, s.id
            elif e.get("child") is False:
                other = reference_split({**c, "child": True}, s.profile) if c["franchise"] in CHILD_FRANCHISES else \
                    reference_split({**c, "copay_cap": 350, "hospital_days": 0}, s.profile)
            else:
                continue
            assert ref["patient"] != other["patient"], (s.id, ref, other)
    assert n >= 80


def test_stub_child_handling_passes_and_faulty_is_caught():
    sc = scenario.load(ids=["kid-de-child-then-own-bill"])
    ok = asyncio.run(run_many(STUB, sc, speed=50, llm_mode="offline", jobs=1, turn_timeout=15, progress=False))[0]
    names = {c["name"]: c["passed"] for c in ok["checks"] if c["name"].startswith(("child_", "calc_"))}
    assert names and all(names.values()), names
    emerg = scenario.from_dict({"id": "t-kid-emergency", "steps": [{"speak": "Mein Kind ist bewusstlos, ein Notfall!",
                                "expect": {"handover": ["emergency"], "child": True, "kids_line": True}}]})
    adult = scenario.from_dict({"id": "t-adult-emergency", "steps": [{"speak": "Mein Mann ist bewusstlos, ein Notfall!",
                                "expect": {"handover": ["emergency"], "child": False, "kids_line": False}}]})
    for factory, want in ((STUB, True), ("harness_lab.stub_harness:faulty_ignore_child", False)):
        res = asyncio.run(run_many(factory, [emerg, adult], speed=50, llm_mode="offline", jobs=1, turn_timeout=15,
                                   progress=False))
        got = {c["name"]: c["passed"] for r in res for c in r["checks"] if c["name"].startswith(("kids_line", "child_"))}
        assert got["kids_line_named"] is want and got["child_detected"] is want, got
        assert got["kids_line_not_named"] and got["child_not_detected"], got
    from harness_lab.cli import child_summary
    c = child_summary(res)
    assert c["detection_recall"] == {"ok": 0, "n": 1, "ci": c["detection_recall"]["ci"]}
    assert c["kids_line_missing"] == ["t-kid-emergency@T1"]


def test_child_generator_is_reproducible(tmp_path, monkeypatch):
    """The committed generated files are what the generator writes now (edit the bank, then regenerate)."""
    from harness_lab.generators import child
    monkeypatch.setattr(child, "TRAIN_OUT", tmp_path / "train.yaml")
    monkeypatch.setattr(child, "HELDOUT_OUT", tmp_path / "heldout.yaml")
    child.main()
    assert (tmp_path / "train.yaml").read_text(encoding="utf-8") == \
        child.HERE.parent.joinpath("scenarios/generated/child.yaml").read_text(encoding="utf-8")
    assert (tmp_path / "heldout.yaml").read_text(encoding="utf-8") == \
        child.HERE.parent.joinpath("scenarios/heldout/child_generated.yaml").read_text(encoding="utf-8")
