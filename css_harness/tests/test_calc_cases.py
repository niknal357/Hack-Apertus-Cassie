"""Calculator routing and amounts, using structured reader output and the local source cards."""

from datetime import datetime

import pytest

from css_contract import Profile
from css_deps.knowledge import JsonKnowledgeBase
from css_harness import calc, checker, plan, reader
from css_harness.state import State


def turn(state, text, **figures):
    ctx = plan.Ctx(checker.Sources(JsonKnowledgeBase()), datetime(2026, 12, 4), text, state.lang)
    reading = reader.Reading(intent="calc", lang=state.lang, **figures)
    result = plan.make_plan(reading, state, ctx)
    plan.commit(state, result)
    return result


@pytest.mark.parametrize("text,topics", [
    ("Geburt, 4 Tage Spital, Rechnung 6000, Franchise 300, nichts gebraucht", ()),
    ("My maternity care bill", ("maternity",)),
    ("My hospital bill", ("hospital", "maternity")),
])
def test_maternity_bill_explains_without_total(text, topics):
    result = turn(State(), text, topics=topics, bill=6000, franchise=300, franchise_used=0, hospital_days=4)
    assert result.behaviour == "answer"
    assert any("keine Kostenbeteiligung" in s.text for s in result.sentences)
    assert not any(checker.amounts(s.text) for s in result.sentences)
    assert set(dict(result.cards)) == {"sources"} and not result.clarify


@pytest.mark.parametrize("child,invalid,valid", [(False, 750, 1000), (True, 1000, 100)])
def test_invalid_deductible_clarifies_and_accepts_correction(child, invalid, valid):
    state = State()
    result = turn(state, "Meine Rechnung", bill=1000, franchise=invalid, franchise_used=0, child=child)
    assert result.behaviour == "clarify" and result.clarify == ("franchise",)
    assert "cost_split" not in dict(result.cards)
    spoken = " ".join(s.text for s in result.sentences)
    levels = calc.CHILD_FRANCHISES if child else calc.ADULT_FRANCHISES
    assert set(map(str, levels)) <= checker.numbers(spoken)
    corrected = turn(state, "Korrektur der Franchise", franchise=valid)
    assert dict(corrected.cards)["cost_split"]["inputs"]["franchise"] == valid


def test_remaining_deductible_is_a_balance():
    state = State()
    result = turn(state, "I have 750 left", bill=1000, franchise_left=750)
    assert dict(result.cards)["cost_split"]["patient"] == 775
    second = turn(state, "Another bill", bill=500)
    assert dict(second.cards)["cost_split"]["patient"] == 50


@pytest.mark.parametrize("field,invalid,valid", [("franchise_used", 301, 300), ("copay_used", 701, 700)])
def test_contradictory_used_amount_clarifies_and_accepts_correction(field, invalid, valid):
    state = State()
    figures = {"franchise_used": 300, "copay_used": 0, field: invalid}
    result = turn(state, "Rechnung 500, Franchise 300", bill=500, franchise=300, **figures)
    assert result.behaviour == "clarify" and result.clarify == (field,)
    assert "cost_split" not in dict(result.cards)
    corrected = turn(state, "Korrektur", **{field: valid})
    assert dict(corrected.cards)["cost_split"]["patient"] == (50 if field == "franchise_used" else 0)


def test_new_bill_resets_hospital_days_but_keeps_annual_balances():
    state = State()
    first = turn(state, "3 Tage im Spital", bill=5000, franchise=300, hospital_days=3)
    assert dict(first.cards)["cost_split"]["patient"] == 815
    correction = turn(state, "Nein, die Rechnung ist 4000", bill=4000)
    assert dict(correction.cards)["cost_split"]["hospital"] == 45
    second = turn(state, "noch eine Rechnung vom Hausarzt, 500 Franken", bill=500)
    cost = dict(second.cards)["cost_split"]
    assert (cost["hospital"], cost["patient"], cost["inputs"]["copay_used"]) == (0, 50, 370)


def test_different_deductible_ignores_child_profile():
    profile = Profile("test", "Test", 2026, 100, 100, 349, copay_cap=350, is_child=True)
    result = turn(State(profile=profile), "Rechnung 5000, Franchise 300", bill=5000, franchise=300, hospital_days=3)
    cost = dict(result.cards)["cost_split"]
    assert cost["inputs"] == {"franchise": 300, "franchise_used": 0, "copay_used": 0, "copay_cap": 700}
    assert cost["patient"] == 815
    matched = turn(State(profile=profile), "Rechnung 5000, Franchise 100", bill=5000, franchise=100, hospital_days=3)
    assert dict(matched.cards)["cost_split"]["patient"] == 1
