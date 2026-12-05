"""Findings of the two reviews of the merge of main into the scalability review (b6617fc9b)."""

from __future__ import annotations

import pytest

from css_harness import guards

# ------------------------------------------------------------------ 1. ongoing chest pain, said with "had"


@pytest.mark.parametrize("text", [
    "I have had chest pain for an hour",
    "I've had chest pain since this morning and it is getting worse",
    "My husband has had chest pain for twenty minutes",
    "I have chest pain",
])
def test_ongoing_chest_pain_in_english_is_an_emergency(text):
    assert guards.emergency(text)


def test_chest_pain_is_not_read_as_a_heart_attack_pattern():
    chest = [rx for rx in guards._EMERG if "chest" in rx.pattern]
    assert chest and not set(chest) & guards._HEART_RX
    assert not guards.emergency("I had chest pain last year, what does the bill cost?")


# ------------------------------------------------------------------ 2. "does not react" without a person word next to it


@pytest.mark.parametrize("text", [
    "Mein Vater ist gestürzt, reagiert nicht mehr",
    "Mis Mami lit am Bode, reagiert nüm",
    "Er liegt am Boden. Reagiert nicht mehr.",
    "Mein Mann ist gestürzt. Reagiert nicht mehr.",
    "My grandma is on the floor, unresponsive",
    "Reagiert nicht mehr",
    "er reagiert nicht mehr", "she is unresponsive", "Min Vater isch umgkippt und reagiert nüm",
    "Mein Mann sass am Computer, er reagiert nicht mehr",
    "Mein Mann ist bei der CSS versichert und reagiert nicht mehr",
])
def test_not_reacting_is_an_emergency_without_a_person_word_next_to_it(text):
    assert guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Die App reagiert nicht",
    "Das Portal reagiert nicht mehr",
    "The website is unresponsive",
    "My login is unresponsive",
    "Die App ist abgestürzt, sie reagiert nicht mehr",
    "Die CSS reagiert nicht auf meine E-Mail",
    "Meine Krankenkasse reagiert nicht auf meinen Brief",
    "Der Kundendienst reagiert nicht",
])
def test_a_thing_or_an_office_that_does_not_react_is_no_emergency(text):
    assert not guards.emergency(text)


# ------------------------------------------------------------------ 3. a billing word in an earlier clause, no comma


@pytest.mark.parametrize("text", [
    "I missed the bill but now I think I'm having a heart attack",
    "Ich habe die Rechnung verpasst aber jetzt habe ich einen Herzinfarkt",
    "I paid the bill and now I am having a heart attack",
    "J'ai payé la facture mais je fais un infarctus",
    "Ich zahle die Rechnung später aber ich habe einen Herzinfarkt",
])
def test_a_billing_word_in_an_earlier_clause_does_not_hide_a_heart_attack(text):
    assert guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Was zahle ich, wenn ich jetzt einen Herzinfarkt habe?",
    "Am I covered if I have a heart attack?",
    "I am covered but what do I pay if I have a heart attack?",
    "Ich bin versichert, aber was zahle ich, wenn ich einen Herzinfarkt habe?",
])
def test_a_hypothetical_heart_attack_stays_a_question(text):
    assert not guards.emergency(text)


# ------------------------------------------------------------------ 4. two false alarms


@pytest.mark.parametrize("text", [
    "My husband says the website collapsed",
    "Mein Mann sagt, die Website ist zusammengebrochen",
    "I am not having a heart attack now",
    "I'm not having a heart attack right now",
])
def test_no_alarm_for_a_collapsed_website_or_a_negated_heart_attack(text):
    assert not guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Mein Mann ist vor dem Computer am Server zusammengebrochen",
    "In front of the computer my wife collapsed",
    "The website said my husband collapsed",
    "I'm not joking I'm having a heart attack now",
    "I don't know what to do I think I'm having a heart attack right now",
    "Mein Mann atmet nicht richtig und hat einen Herzinfarkt",
    "No I'm having a heart attack now",
])
def test_a_person_near_a_thing_or_a_negation_in_another_clause_stays_an_emergency(text):
    assert guards.emergency(text)


# ------------------------------------------------------------------ 5. one decision on whose bill it is

from css_contract import Profile  # noqa: E402
from css_harness.dev import Profiles  # noqa: E402
from css_harness.state import State  # noqa: E402
from css_harness.tests.test_calc_cases import turn  # noqa: E402


def _profile(token):
    return Profiles.PEOPLE[token]


def test_adult_signed_in_childs_bill_with_an_adult_deductible_asks_for_a_child_level():
    lea = _profile("lea")
    assert lea.franchise == 2500 and not lea.is_child
    result = turn(State(profile=lea), "Rechnung 1000 für meine Tochter, Franchise 2500, 300 gebraucht",
                  bill=1000, franchise=2500, franchise_used=300, child=True)
    assert result.behaviour == "clarify" and result.clarify == ("franchise",)
    assert result.route == "clarify.invalid_franchise" and "cost_split" not in dict(result.cards)
    assert any("600" in s.text for s in result.sentences)  # the child levels, not Lea's 2500


def test_adult_signed_in_childs_remaining_amount_is_checked_against_child_levels():
    anna = _profile("anna")
    assert anna.franchise == 500
    state = State(profile=anna)
    turn(state, "Die Rechnung von 1000 Franken ist für meine Tochter", bill=1000, child=True)
    result = turn(state, "Es sind noch 600 übrig", franchise_left=600)
    assert result.behaviour == "calculate", result.route
    cost = dict(result.cards)["cost_split"]
    assert (cost["franchise_part"], cost["copay"], cost["patient"]) == (600, 40, 640)
    # her own bill is still checked against her own 500
    own = turn(State(profile=anna), "Rechnung 1000, noch 600 übrig", bill=1000, franchise_left=600)
    assert own.behaviour == "clarify" and own.route == "clarify.contradictory_left"


def test_child_profile_accepts_a_child_deductible_level():
    child = Profile("kid", "Kind Muster", 2026, 100, 0.0, 0.0, copay_cap=350, is_child=True)
    result = turn(State(profile=child), "Rechnung 400, Franchise 200", bill=400, franchise=200, franchise_used=0)
    assert result.behaviour == "calculate", result.route
    cost = dict(result.cards)["cost_split"]
    assert (cost["franchise_part"], cost["copay"], cost["patient"]) == (200, 20, 220)
    assert cost["inputs"]["copay_cap"] == 350
    left = turn(State(profile=child), "Rechnung 400, noch 600 übrig", bill=400, franchise_left=600)
    assert left.route == "clarify.contradictory_left"  # more than this child's 100
