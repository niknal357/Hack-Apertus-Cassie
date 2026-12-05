"""Review fixes, batch r2-harness, rules and router: collapse and heart-attack rules, a remaining deductible
that contradicts the level, birthday is not a birth, the hospital exemption across bills, copay_used in the
stored open question. The session fixes are in test_r2_session.py. Fake deps only, no network."""

import asyncio
import json

import pytest

from css_harness import guards, reader
from css_harness.state import State
from css_harness.tests.test_calc_cases import turn
from css_harness.tests.test_fast_voice import _session, _timed
from css_harness.tests.test_session import FakeLLM, of, run, text_of


@pytest.fixture(autouse=True)
def _loop():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    yield
    loop.run_until_complete(loop.shutdown_asyncgens())
    loop.close()


# ------------------------------------------------------------------ 1. a person collapsed next to a technical word


@pytest.mark.parametrize("text", [
    "Er ist beim Login zusammengebrochen",
    "Beim Login ist er zusammengebrochen",
    "Sie ist vor dem Computer am Server umgekippt",
    "si isch bim login zämebroche",
    "är isch bim iilogge i d app zämeklappt",
    "äs isch vor em login umkippt",
    "Ihm ist schwindlig geworden, dann beim Login zusammengeklappt",
    "mir isch schwarz worde, bim login zämebroche",
])
def test_a_pronoun_as_subject_makes_a_collapse_an_emergency(text):
    assert guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Die Website ist zusammengebrochen",
    "Können Sie mir helfen, die Website ist zusammengebrochen",
    "Ihre Website ist zusammengebrochen, können Sie das prüfen?",
    "Bei mir ist die App zusammengebrochen",
    "Mir ist die App zusammengebrochen",
    "mir händ es problem, d website isch zämebroche",
    "Haben Sie gesehen, dass das Portal umgekippt ist?",
])
def test_a_pronoun_that_is_not_the_subject_leaves_a_website_collapse_alone(text):
    assert not guards.emergency(text)


def test_gateway_outage_with_a_person_collapsed_at_the_login_names_144():
    out = [e for _, e in run(_timed(_session(FakeLLM(fail=True)), 1, "Er ist beim Login zusammengebrochen"))]
    assert "144" in of(out, "say")[0].text and not of(out, "card")
    assert [h.reason for h in of(out, "handover")] == ["emergency"]
    out = [e for _, e in run(_timed(_session(FakeLLM(fail=True)), 1, "Die Website ist zusammengebrochen"))]
    assert "144" not in text_of(out) and not [h for h in of(out, "handover") if h.reason == "emergency"]


# ------------------------------------------------------------------ 2. heart attack: a person now, not a cost question


@pytest.mark.parametrize("text", [
    "Zahlen Sie bei einem Herzinfarkt die Spitalkosten?",
    "Ich hatte letztes Jahr einen Herzinfarkt, die Rechnung ist 5000 Franken. Was zahle ich?",
    "Am I covered if I have a heart attack?",
    "Est-ce qu'il y a une franchise pour un infarctus?",
    "Was zahle ich, wenn ich einen Herzinfarkt habe?",
    "Falls mein Mann einen Herzinfarkt hat, zahlt die Kasse die Ambulanz?",
    "i ha letscht jahr e herzinfarkt gha, was choschtet das",
    "mi maa isch wäg emne herzinfarkt im spital gsi",
    "Mein Vater war wegen einem Herzinfarkt im Spital",
    "My father had a heart attack two years ago, is the rehab covered?",
    "J'ai eu un infarctus l'année dernière, combien dois-je payer?",
    "Ist meine Franchise bei einem Herzinfarkt gleich hoch?",
    "Si je fais un infarctus, est-ce que la quote-part s'applique?",
    "Was kostet ein Herzinfarkt im Spital?",
    "ich habe einen herzinfarkt gehabt was zahle ich",
])
def test_a_heart_attack_in_the_past_or_in_a_cost_question_is_no_emergency(text):
    assert not guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Ich habe einen Herzinfarkt", "Mis Vater het grad e Herzinfarkt", "I think I'm having a heart attack",
    "Je fais un infarctus", "i ha e herzinfarkt", "Sie hat einen Herzinfarkt", "si het e herzinfarkt",
    "Er hat einen Herzinfarkt", "Il fait un infarctus", "Mon mari fait une crise cardiaque",
    "Ich habe einen Herzinfarkt. Was kostet der Notfall?",
    "Mein Mann hat einen Herzinfarkt, zahlt ihr die Ambulanz?",
    "My husband is having a heart attack", "I think I just had a heart attack",
    "ich habe einen herzinfarkt was kostet der notfall",  # a transcript without punctuation
    "mein mann hat einen herzinfarkt wer zahlt die ambulanz",
])
def test_a_heart_attack_of_a_person_now_is_an_emergency(text):
    assert guards.emergency(text)


# ------------------------------------------------------------------ 3. remaining deductible against level and used


def test_remaining_above_the_level_asks_which_deductible_is_right():
    state = State()
    result = turn(state, "Ich habe noch 750 Franken übrig", bill=1000, franchise=300, franchise_left=750)
    assert result.behaviour == "clarify" and result.clarify == ("franchise",)
    assert result.route == "clarify.contradictory_left" and "cost_split" not in dict(result.cards)
    assert not any("370" in s.text for s in result.sentences)
    corrected = turn(state, "Die Franchise ist 1000", franchise=1000)
    cost = dict(corrected.cards)["cost_split"]
    assert (cost["franchise_open"], cost["patient"]) == (750, 775)


def test_remaining_above_the_level_accepts_a_corrected_remaining_amount():
    state = State()
    assert turn(state, "noch 750 übrig", bill=1000, franchise=300, franchise_left=750).behaviour == "clarify"
    corrected = turn(state, "Ich meinte 250 übrig", franchise_left=250)
    assert dict(corrected.cards)["cost_split"]["patient"] == 325


def test_remaining_above_every_level_is_not_a_balance():
    result = turn(State(), "noch 3000 übrig", bill=5000, franchise_left=3000)
    assert result.behaviour == "clarify" and result.clarify == ("franchise",)


def test_level_used_and_remaining_that_do_not_add_up_ask_for_the_used_amount():
    state = State()
    result = turn(state, "100 bezahlt, 100 übrig", bill=1000, franchise=300, franchise_used=100, franchise_left=100)
    assert result.behaviour == "clarify" and result.clarify == ("franchise_used",)
    assert result.route == "clarify.contradictory_left" and "cost_split" not in dict(result.cards)
    corrected = turn(state, "200 habe ich bezahlt", franchise_used=200)
    assert dict(corrected.cards)["cost_split"]["patient"] == 190


def test_level_used_and_remaining_that_add_up_are_calculated():
    result = turn(State(), "200 bezahlt, 100 übrig", bill=1000, franchise=300, franchise_used=200, franchise_left=100)
    assert dict(result.cards)["cost_split"]["patient"] == 190
    result = turn(State(), "noch 300 übrig", bill=1000, franchise=300, franchise_left=300)
    assert dict(result.cards)["cost_split"]["patient"] == 370


# ------------------------------------------------------------------ 6. a birthday is not a birth


@pytest.mark.parametrize("text", [
    "Ich hatte am Geburtstag einen Arzttermin, die Rechnung ist 1000 Franken",
    "Mein Geburtsdatum ist im März, die Rechnung ist 1000 Franken",
    "Die Rechnung wegen einem Geburtsgebrechen ist 1000 Franken",
])
def test_birthday_words_are_not_maternity(text):
    assert not reader.re.search(guards.TOPIC_WORDS["maternity"], text, reader.re.I)
    result = turn(State(), text, bill=1000, franchise=300, franchise_used=0)
    assert result.behaviour == "calculate" and dict(result.cards)["cost_split"]["patient"] == 370
    assert "maternity" not in reader.rules_reading(text + " Was zahle ich?").topics


@pytest.mark.parametrize("text", [
    "Die Geburt hat 6000 Franken gekostet", "Geburtskosten von 6000 Franken", "Rechnung für die Entbindung",
    "Rechnung aus der Schwangerschaft", "Hausgeburt, Rechnung 6000", "d geburt vo mim chind",
])
def test_birth_words_stay_maternity(text):
    assert reader.re.search(guards.TOPIC_WORDS["maternity"], text, reader.re.I)
    result = turn(State(), text, bill=6000, franchise=300, franchise_used=0)
    assert result.behaviour == "answer" and "cost_split" not in dict(result.cards)


# ------------------------------------------------------------------ 7. the hospital exemption belongs to the caller


def test_hospital_exemption_is_kept_for_the_next_bill():
    state = State()
    first = turn(state, "Ich bin 22 Jahre alt und Studentin, 3 Tage im Spital", bill=5000, franchise=300, hospital_days=3)
    assert dict(first.cards)["cost_split"]["patient"] == 770
    second = turn(state, "noch eine Rechnung vom Spital, 2 Tage, 3000 Franken", bill=3000, hospital_days=2)
    cost = dict(second.cards)["cost_split"]
    assert cost["hospital"] == 0 and "hospital_exempt_education" in cost["assumptions"]
    assert any(s.kind == "calc.hospital_exempt" for s in second.sentences) and state.figures.hospital_exempt
    assert State.from_dict(json.loads(json.dumps(state.to_dict()))).figures.hospital_exempt
    # the caller can still take it back
    third = turn(state, "noch eine Rechnung, 2 Tage, ich bin nicht mehr in Ausbildung", bill=3000, hospital_days=2)
    assert dict(third.cards)["cost_split"]["hospital"] == 30 and not state.figures.hospital_exempt


# ------------------------------------------------------------------ 8. copay_used in the stored open question


def test_open_question_for_the_copayment_survives_the_round_trip():
    state = State()
    result = turn(state, "Rechnung 500, Franchise 300", bill=500, franchise=300, franchise_used=300, copay_used=701)
    assert result.clarify == ("copay_used",) and state.open_question == ("copay_used",)
    back = State.from_dict(json.loads(json.dumps(state.to_dict())))
    assert back.open_question == ("copay_used",) and back.to_dict() == state.to_dict()
    corrected = turn(back, "Korrektur", copay_used=700)
    assert dict(corrected.cards)["cost_split"]["patient"] == 0


# ------------------------------------------------------------------ re-check: a clause boundary, cover words in statements


@pytest.mark.parametrize("text", [
    "Wer bezahlt das, mein Vater hat einen Herzinfarkt",
    "Mein Vater war beim Joggen, er hat einen Herzinfarkt",
    "Ich bin bei Ihnen versichert, mein Mann hat einen Herzinfarkt",
    "Ich bin bei der CSS versichert und ich habe einen Herzinfarkt",
    "Meine Franchise ist 300 Franken, mein Mann hat einen Herzinfarkt!",
    "Ich war letzte Woche beim Arzt, mein Mann hat einen Herzinfarkt",
])
def test_a_cost_or_past_word_in_an_earlier_clause_does_not_hide_a_heart_attack(text):
    assert guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Bin ich versichert, wenn ich einen Herzinfarkt habe?",
    "Ist das gedeckt, mein Vater hat einen Herzinfarkt gehabt?",
    "Was zahle ich, wenn ich jetzt einen Herzinfarkt habe?",
    "Falls mein Mann jetzt einen Herzinfarkt hätte, wer zahlt?",
])
def test_a_cover_question_about_a_heart_attack_is_no_emergency(text):
    assert not guards.emergency(text)


@pytest.mark.parametrize("text", [
    "Die App ist abgestürzt, sie ist komplett zusammengebrochen",
    "Der Server war langsam, er ist zusammengebrochen",
    "Die Webseite war langsam, sie ist zusammengebrochen",
    "Die App ist abgestürzt. Sie ist komplett zusammengebrochen.",
])
def test_a_pronoun_for_an_earlier_technical_noun_is_no_emergency(text):
    assert not guards.emergency(text)
