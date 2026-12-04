import asyncio
import re

from harness_lab import scenario
from harness_lab.cli import SELFTEST, STUB, caught_by, run_many
from harness_lab.oracle import reference_split

KNOWN_EXPECT = {"behaviour", "calc", "amounts", "forbid_amounts", "no_calculation", "handover", "clarify_missing_any",
                "must_say_all", "must_say_any", "must_not_say", "fixed_only", "lang", "sources", "after_barge",
                "max_first_say_ms", "calc_or_clarify", "while_open", "uncertainty", "allow_calc",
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
                assert ref["patient"] + ref["insurer"] == ref["bill"] + ref["hospital"]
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
