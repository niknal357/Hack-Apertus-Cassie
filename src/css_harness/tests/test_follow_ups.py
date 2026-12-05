"""Follow-up questions: the offer a turn ends with, the caller's reply to it, Apertus's question back, and the goodbye."""

from __future__ import annotations

import asyncio
from typing import Any

import pytest

from css_contract import Cancel, Card, Clarify, Handover, Playback, Say, SessionStart, TurnDone, UiEvent
from css_harness import checker, guards, prompt, texts

from .test_harness import CALL_144, CONTACT, DOCTOR, FakeGuard, FakeLLM, cards, collect, done, heard, make, said, turn

FRANCHISE = "@ANTWORT\nDie Franchise zahlen Sie zuerst selbst. [1]"
BOTH = "@ANTWORT\nDie Franchise zahlen Sie zuerst selbst. [1] Danach zahlen Sie 10 Prozent Selbstbehalt. [2]"
MODEL = "@ANTWORT\nIm Hausarzt-Modell gehen Sie zuerst zu Ihrer Hausarzt-Praxis."
Q = {k: v["de"] for k, v in texts.FOLLOW_UP.items()}
DECLINED = checker.split_sentences(texts.fixed("offer_declined", "de"))


def on(llm: FakeLLM, guard: Any = False, **options: Any):
    return make(llm, guard, follow_ups=True, **options)[0]


async def ask(s, n: int, text: str) -> list[Any]:
    """One turn the caller heard to its end."""
    ev = await turn(s, n, text)
    await heard(s, n)
    return ev


# ---------------------------------------------------------------------------------------------- the offer

async def test_an_answer_ends_with_the_next_step_as_a_fixed_question():
    s = on(FakeLLM(FRANCHISE))
    ev = await ask(s, 1, "was ist die franchise")
    assert said(ev) == ["Die Franchise zahlen Sie zuerst selbst.", Q["selbstbehalt"]]
    offer = [e for e in ev if isinstance(e, Say)][-1]
    assert offer.fixed and offer.last and s.turns[1].says[-1].kind == "offer"
    assert done(ev).behaviour == "answer" and done(ev).checks["offer"] == "selbstbehalt"


async def test_a_yes_to_an_explanation_is_answered_by_apertus_as_the_question_it_stands_for():
    llm, guard = FakeLLM(FRANCHISE, "@ANTWORT\nNach der Franchise zahlen Sie 10 Prozent Selbstbehalt. [2]"), FakeGuard()
    s = on(llm, guard)
    await ask(s, 1, "was ist die franchise")
    ev = await ask(s, 2, "ja gern")
    assert said(ev) == ["Nach der Franchise zahlen Sie 10 Prozent Selbstbehalt.", Q["calc"]]  # and the next step after it
    assert f"Person: {texts.FOLLOW_UP_ASKS['selbstbehalt']}" in llm.prompts[1]
    assert "Die Person hat Ja gesagt" in llm.prompts[1] and f"Cassie: Die Franchise zahlen Sie zuerst selbst. {Q['selbstbehalt']}" in llm.prompts[1]
    assert guard.asked == ["was ist die franchise"]  # a plain yes to Cassie's own offer is no question for css_guard
    assert done(ev).checks["offer_reply"] == "yes"


async def test_a_yes_to_a_calculation_asks_for_the_figures_without_a_model_and_then_calculates():
    llm = FakeLLM(BOTH, "@RECHNEN rechnung=1000 franchise=300 bezahlt=? selbstbehalt=?")
    s = on(llm)
    assert said(await ask(s, 1, "wie ist das mit franchise und selbstbehalt"))[-1] == Q["calc"]
    ev = await ask(s, 2, "ja bitte")
    assert said(ev) == ["Gern.", texts.clarify("ask_bill_franchise", "de")] and len(llm.prompts) == 1
    assert done(ev).behaviour == "clarify" and any(isinstance(e, Clarify) and e.missing == ("bill", "franchise") for e in ev)
    ev = await ask(s, 3, "die rechnung ist 1000 franken und die franchise 300")
    assert done(ev).behaviour == "calculate" and "370" in said(ev)[0]
    assert said(ev)[-1] == Q["compare"]  # after a bill: the same bill at every level
    ev = await ask(s, 4, "ja")
    assert len(llm.prompts) == 2 and cards(ev)["compare"]["bill"] == "1000" and done(ev).behaviour == "factors"
    assert said(ev) == checker.split_sentences(texts.calc("compare", "de", bill="1000"))


async def test_a_logged_in_caller_is_offered_a_bill_after_their_own_amounts():
    llm = FakeLLM("@RECHNEN rechnung=? franchise=? bezahlt=? selbstbehalt=?")
    s = on(llm)
    await s.feed(SessionStart("x", profile_token="lea"))
    ev = await ask(s, 1, "wie viel von meiner franchise ist noch offen")
    assert "profile" in cards(ev) and said(ev)[-1] == Q["calc_status"]
    ev = await ask(s, 2, "ja")
    assert said(ev) == ["Gern.", texts.clarify("ask_bill", "de")]  # the Franchise is in the contract
    ev = await ask(s, 3, "800 franken")
    assert done(ev).behaviour == "calculate" and len(llm.prompts) == 1


async def test_a_no_is_taken_in_fixed_words_and_the_next_answer_ends_without_an_offer():
    llm = FakeLLM(FRANCHISE, MODEL, BOTH, MODEL)
    s = on(llm)
    await ask(s, 1, "was ist die franchise")
    ev = await ask(s, 2, "nein danke")
    assert said(ev) == DECLINED and len(llm.prompts) == 1 and done(ev).checks["offer_reply"] == "no"
    ev = await ask(s, 3, "wie funktioniert das hausarztmodell")
    assert not said(ev)[-1].endswith("?")  # right after a no: just the answer
    ev = await ask(s, 4, "und wie ist das mit dem selbstbehalt")
    assert said(ev)[-1] == Q["calc"]
    await ask(s, 5, "nein")
    llm.script += [MODEL, BOTH]
    await ask(s, 6, "wie funktioniert das hausarztmodell genau")
    assert not said(await ask(s, 7, "und die reihenfolge von franchise und selbstbehalt"))[-1].endswith("?")  # two noes: none any more


async def test_each_offer_is_made_once_and_a_topic_without_a_next_step_gets_an_open_question():
    llm = FakeLLM(MODEL, MODEL + " Sie sparen damit Prämie.", MODEL + " Das gilt für alle Behandlungen.", FRANCHISE, "@ANTWORT\nSie wählen die Franchise selbst. [1]")
    s = on(llm)
    assert said(await ask(s, 1, "wie funktioniert das hausarztmodell"))[-1] == Q["more"]
    assert said(await ask(s, 2, "muss ich da immer zuerst zum hausarzt"))[-1] == Q["more_else"]
    assert not said(await ask(s, 3, "und beim spezialisten wie läuft das"))[-1].endswith("?")  # both were asked
    assert said(await ask(s, 4, "was ist die franchise"))[-1] == Q["selbstbehalt"]
    assert said(await ask(s, 5, "wer legt die franchise fest"))[-1] == Q["calc"]


async def test_a_yes_to_the_open_question_asks_what_and_any_real_question_is_just_answered():
    llm = FakeLLM(MODEL, FRANCHISE)
    s = on(llm)
    await ask(s, 1, "wie funktioniert das hausarztmodell")
    ev = await ask(s, 2, "ja")
    assert said(ev) == checker.split_sentences(texts.fixed("ask_what", "de")) and len(llm.prompts) == 1
    ev = await ask(s, 3, "was ist die franchise")
    assert said(ev)[0] == "Die Franchise zahlen Sie zuerst selbst."


async def test_more_than_a_yes_is_a_question_and_is_searched_with_what_cassie_asked():
    llm = FakeLLM(FRANCHISE, "@ANTWORT\nFür Kinder gibt es keine Franchise. [1]")
    s = on(llm)
    await ask(s, 1, "was ist die franchise")
    ev = await ask(s, 2, "ja und für kinder")
    assert said(ev)[0] == "Für Kinder gibt es keine Franchise." and "Person: ja und für kinder" in llm.prompts[1]
    assert s.turns[2].context == Q["selbstbehalt"] and "Selbstbehalt" in s._search_text(s.turns[2])


async def test_a_card_that_is_only_a_guess_brings_no_offer_about_another_topic():
    # no source marks: the Franchise card is named only because the answer says "300 Franken"
    s = on(FakeLLM("@ANTWORT\nMit einer Franchise von 300 Franken können Sie die Krankenkasse auch auf Ende Juni wechseln."))
    ev = await ask(s, 1, "wann kann ich die krankenkasse wechseln")
    assert "core-franchise" in s.turns[1].cited and said(ev)[-1] == Q["more"]
    s = on(FakeLLM("@ANTWORT\nDie Franchise beträgt für Erwachsene mindestens 300 Franken."))
    assert said(await ask(s, 1, "wie hoch ist die franchise"))[-1] == Q["selbstbehalt"]  # the caller asked about it


@pytest.mark.parametrize("question, answer", [
    ("was ist die franchise kurz bitte", FRANCHISE),                                # the caller wants it short
    ("ich habe kopfschmerzen, was kostet der arzt", FRANCHISE),                    # touched on health: the doctor sentences
    ("was kostet eine spitalzusatzversicherung", "@KEINE_QUELLE\nDazu habe ich keine Quelle."),  # a handover
    ("was ist mit dem wetter", "@ANDERES_THEMA\nDabei kann ich nicht helfen."),
    ("was ist die franchise", "@ANTWORT\nDie Franchise zahlen Sie zuerst selbst. Was möchten Sie noch wissen?"),  # ends with a question
    ("können sie das bitte wiederholen", FRANCHISE),                               # a repeat is a repeat
])
async def test_no_offer_where_none_fits(question, answer):
    s = on(FakeLLM(answer), FakeGuard())
    ev = await ask(s, 1, question)
    assert not any(x in Q.values() for x in said(ev)) and "offer" not in done(ev).checks


async def test_no_offer_after_an_emergency_a_person_request_or_a_recommendation_request():
    for q in ("mein mann atmet nicht mehr", "ich möchte mit einem menschen sprechen", "welche franchise soll ich nehmen",
              "zeigen sie mir alle franchise-stufen in einer tabelle"):
        ev = await ask(on(FakeLLM()), 1, q)
        assert not any(x in Q.values() for x in said(ev)), q


async def test_no_offer_after_a_card_that_sends_the_caller_elsewhere():
    s = on(FakeLLM("@ANTWORT\nZusatzversicherungen sind etwas anderes als die Grundversicherung. [7]"))
    ev = await ask(s, 1, "was ist mit der zusatzversicherung")
    assert s.kb.by_id[s.turns[1].cited[0]]["kind"] in ("boundary", "scope", "contact")
    assert said(ev) == ["Zusatzversicherungen sind etwas anderes als die Grundversicherung."]


# ---------------------------------------------------------------------------------------------- what the caller heard

async def test_an_offer_the_caller_never_heard_is_not_open_and_may_be_made_again():
    llm = FakeLLM(FRANCHISE, "@ANTWORT\nJa, die Franchise gilt pro Kalenderjahr. [1]")
    s = on(llm)
    await turn(s, 1, "was ist die franchise")
    await s.feed(Playback(1, 0, "finished"))
    await s.feed(Playback(1, 1, "interrupted", ""))  # cut before the question
    ev = await ask(s, 2, "ja")
    assert len(llm.prompts) == 2  # Apertus reads the "ja"
    assert said(ev) == ["Ja, die Franchise gilt pro Kalenderjahr.", Q["selbstbehalt"]]  # and now the caller hears the offer


async def test_a_yes_while_the_question_is_nearly_spoken_answers_it_and_one_before_it_is_a_mhm():
    llm = FakeLLM(BOTH, BOTH)
    s = on(llm)
    await turn(s, 1, "wie ist das mit franchise und selbstbehalt")
    await s.feed(Playback(1, 0, "finished"))
    await s.feed(Playback(1, 1, "started"))
    ev = await turn(s, 2, "ja")  # during the answer: the caller is listening
    assert done(ev).checks == {"backchannel": True}
    await s.feed(Playback(1, 1, "finished"))
    await s.feed(Playback(1, 2, "progress", Q["calc"][:-8]))
    ev = await turn(s, 3, "ja gern")
    assert said(ev) == ["Gern.", texts.clarify("ask_bill_franchise", "de")]
    assert any(isinstance(e, Cancel) and e.turn_id == 1 and e.from_seq == 2 for e in ev)


async def test_a_reply_in_two_pieces_still_answers_the_open_question():
    llm = FakeLLM(BOTH)
    s = on(llm)
    await ask(s, 1, "wie ist das mit franchise und selbstbehalt")
    await turn(s, 2, "ja", wait=False)
    await asyncio.sleep(0)
    ev = await turn(s, 3, "gern")  # nothing of turn 2 was heard: one reply, "ja gern"
    assert [e.text for e in ev if isinstance(e, Say) and e.turn_id == 3] == ["Gern.", texts.clarify("ask_bill_franchise", "de")]
    assert len(llm.prompts) == 1 and s._asked == ("bill", "franchise")


async def test_a_repeat_tap_replays_the_answer_without_the_offer_and_closes_the_question():
    llm = FakeLLM(BOTH, MODEL)
    s = on(llm)
    await ask(s, 1, "wie ist das mit franchise und selbstbehalt")
    await s.feed(UiEvent("repeat", {}, 2))
    ev = await collect(s, 2)
    assert said(ev) == ["Die Franchise zahlen Sie zuerst selbst.", "Danach zahlen Sie 10 Prozent Selbstbehalt."]
    await heard(s, 2)
    await ask(s, 3, "ja")
    assert len(llm.prompts) == 2  # no offer is open any more: Apertus reads the "ja"


async def test_a_new_caller_starts_without_the_offers_of_the_one_before():
    s = on(FakeLLM(FRANCHISE, FRANCHISE))
    await s.feed(SessionStart("x", profile_token="lea"))
    await ask(s, 1, "was ist die franchise")
    await s.feed(UiEvent("logout", {}))
    assert s._open is None and not s._offered
    assert said(await ask(s, 2, "was ist die franchise"))[-1] == Q["selbstbehalt"]


async def test_a_long_reply_about_an_ailment_after_an_offer_is_a_health_question_not_a_cost_question():
    llm = FakeLLM(BOTH, "@ANTWORT\nDie Franchise zahlen Sie zuerst selbst. [1]")
    s = on(llm, FakeGuard())
    assert said(await ask(s, 1, "wie ist das mit franchise und selbstbehalt"))[-1] == Q["calc"]
    ev = await ask(s, 2, "ich habe seit gestern kopfschmerzen und kann deswegen heute den ganzen tag kaum noch schlafen oder lesen")
    assert said(ev)[0] == CALL_144 and "Die Franchise zahlen Sie zuerst selbst." not in said(ev)
    assert done(ev).behaviour == "handover" and "kopfschmerzen" not in s._history(None).lower()


async def test_the_table_of_all_levels_is_offered_only_for_a_bill_calculated_from_zero():
    s = on(FakeLLM("@RECHNEN rechnung=1000 franchise=300 bezahlt=300 selbstbehalt=?"))
    ev = await ask(s, 1, "die rechnung ist 1000 franken, die franchise 300 habe ich schon ganz bezahlt")
    assert done(ev).behaviour == "calculate" and "100" in said(ev)[0]
    assert said(ev)[-1] == Q["more"]  # the table would show CHF 370 at this level


async def test_a_question_back_to_a_cost_question_that_touched_on_health_still_names_the_doctor():
    s = on(FakeLLM("@RUECKFRAGE\nGeht es um die Franchise oder um die Rechnung?"), FakeGuard())
    ev = await ask(s, 1, "ich habe kopfschmerzen was kostet das")
    assert said(ev) == ["Geht es um die Franchise oder um die Rechnung?", *DOCTOR, CALL_144]
    assert s._open is None


async def test_an_answer_still_being_written_at_logout_leaves_nothing_open_for_the_next_caller():
    llm = FakeLLM(FRANCHISE, MODEL)
    s = on(llm)
    await s.feed(SessionStart("x", profile_token="lea"))
    await turn(s, 1, "was ist die franchise", wait=False)
    await asyncio.sleep(0)
    await asyncio.sleep(0)
    await s.feed(UiEvent("logout", {}))
    ev = await collect(s, 1)
    assert not said(ev) and done(ev).checks.get("completed") is False
    assert s._open is None and not s._offered
    ev = await ask(s, 2, "ja")
    assert len(llm.prompts) == 2 and said(ev)[0].startswith("Im Hausarzt-Modell")


async def test_a_yes_to_an_offer_cut_before_its_subject_is_not_a_yes_to_it():
    llm = FakeLLM(FRANCHISE, MODEL)
    s = on(llm)
    await turn(s, 1, "was ist die franchise")
    await s.feed(Playback(1, 0, "finished"))
    await s.feed(Playback(1, 1, "interrupted", "Möchten Sie wissen, wie es nach der Franchise mit"))
    await ask(s, 2, "ja")
    assert len(llm.prompts) == 2 and "offer_reply" not in s.turns[2].checks


async def test_a_yes_with_a_thank_you_is_a_yes_and_a_no_to_a_question_apertus_wrote_is_its_answer():
    llm = FakeLLM(BOTH)
    s = on(llm)
    await ask(s, 1, "wie ist das mit franchise und selbstbehalt")
    ev = await ask(s, 2, "ja, danke")
    assert said(ev) == ["Gern.", texts.clarify("ask_bill_franchise", "de")] and s._declined == 0
    llm = FakeLLM("@ANTWORT\nDas hängt von Ihrer Franchise ab. [1] Kennen Sie Ihre Franchise schon?",
                  "@ANTWORT\nDann finden Sie sie auf Ihrer Police.")
    s = on(llm, name_source=True)
    ev = await ask(s, 1, "was zahle ich beim arzt")
    assert said(ev) == ["Das hängt von Ihrer Franchise ab.", "Kennen Sie Ihre Franchise schon?"]  # no source line, no second question
    assert s._open is not None and s._open.kind == "free"
    ev = await ask(s, 2, "nein")
    assert len(llm.prompts) == 2 and said(ev)[0] == "Dann finden Sie sie auf Ihrer Police." and s._declined == 0


async def test_an_amount_said_in_two_pieces_still_answers_the_question_for_the_bill():
    s = on(FakeLLM("@RECHNEN rechnung=? franchise=? bezahlt=? selbstbehalt=?"))
    await s.feed(SessionStart("x", profile_token="lea"))
    assert said(await ask(s, 1, "wie viel von meiner franchise ist noch offen"))[-1] == Q["calc_status"]
    assert said(await ask(s, 2, "ja"))[-1] == texts.clarify("ask_bill", "de")
    await turn(s, 3, "800", wait=False)
    await asyncio.sleep(0)
    ev = await turn(s, 4, "franken")
    assert next(e for e in ev if isinstance(e, TurnDone) and e.turn_id == 4).behaviour == "calculate"


async def test_no_offer_when_the_caller_asked_for_a_person_while_the_answer_was_written():
    s = on(FakeLLM(BOTH))
    await turn(s, 1, "wie ist das mit franchise und selbstbehalt", wait=False)
    await asyncio.sleep(0)
    await asyncio.sleep(0)
    await s.feed(UiEvent("handover_request", {}, 2))
    ev = await collect(s, 1)
    assert Q["calc"] not in said(ev) and any(isinstance(e, Handover) for e in ev)
    assert next(e for e in ev if isinstance(e, TurnDone) and e.turn_id == 1).behaviour == "handover" and s._open is None


async def test_a_request_for_another_step_is_not_a_yes_to_the_open_offer():
    llm = FakeLLM(FRANCHISE, "@RECHNEN rechnung=? franchise=? bezahlt=? selbstbehalt=?")
    s = on(llm)
    assert said(await ask(s, 1, "was ist die franchise"))[-1] == Q["selbstbehalt"]
    ev = await ask(s, 2, "rechnen sie mir das aus")
    assert not s.turns[2].ask and len(llm.prompts) >= 2 and done(ev).checks.get("offer_reply") != "yes"  # Apertus reads it
    assert guards.affirms("rechnen sie mir das aus")  # to the offer of a calculation it is a yes


async def test_a_ciao_that_opens_the_call_is_a_greeting_not_a_goodbye():
    llm = FakeLLM("@ANDERES_THEMA\nGuten Tag, ich helfe Ihnen bei Fragen zur Krankenversicherung.")
    s = on(llm)
    ev = await ask(s, 1, "ciao")
    assert len(llm.prompts) == 1 and "closing" not in done(ev).checks


async def test_a_short_question_after_a_yes_is_searched_with_what_the_yes_stood_for():
    llm = FakeLLM(FRANCHISE, "@ANTWORT\nNach der Franchise zahlen Sie 10 Prozent Selbstbehalt. [2]", MODEL)
    s = on(llm)
    await ask(s, 1, "was ist die franchise")
    await ask(s, 2, "ja gern")
    await turn(s, 3, "und bei kindern")
    assert texts.FOLLOW_UP_ASKS["selbstbehalt"] in s._search_text(s.turns[3])


async def test_an_offer_and_the_reply_to_it_in_french():
    llm = FakeLLM("@ANTWORT\nVous payez d'abord la franchise vous-même. [1]")
    s = on(llm)
    ev = await ask(s, 1, "qu'est-ce que la franchise dans l'assurance de base, s'il vous plaît")
    assert said(ev)[-1] == texts.FOLLOW_UP["selbstbehalt"]["fr"]
    ev = await ask(s, 2, "non merci")
    assert said(ev) == checker.split_sentences(texts.fixed("offer_declined", "fr"))


async def test_the_question_back_is_followed_up_also_without_offers():
    llm = FakeLLM("@RUECKFRAGE\nMeinen Sie die Franchise oder das Modell?", "@RUECKFRAGE\nWirklich das Modell?")
    s = make(llm)[0]
    await ask(s, 1, "kann ich noch wechseln")
    ev = await ask(s, 2, "das modell")
    assert "Die Person antwortet auf deine Rückfrage" in llm.prompts[1] and "Wirklich das Modell?" not in said(ev)


# ---------------------------------------------------------------------------------------------- the question back

async def test_an_unclear_request_gets_one_question_back_and_the_reply_is_read_with_it():
    llm = FakeLLM("@RUECKFRAGE\nDas kann zweierlei heissen. Möchten Sie die Franchise, das Modell oder die Krankenkasse wechseln? Noch ein Satz.",
                  "@ANTWORT\nDen Versicherer können Sie auf Ende Jahr wechseln.")
    s = on(llm)
    ev = await ask(s, 1, "kann ich noch wechseln")
    assert said(ev) == ["Das kann zweierlei heissen.", "Möchten Sie die Franchise, das Modell oder die Krankenkasse wechseln?"]
    assert done(ev).behaviour == "clarify" and any(isinstance(e, Clarify) and e.missing == ("topic",) for e in ev)
    ev = await ask(s, 2, "die krankenkasse")
    assert "Krankenkasse wechseln?" in s._search_text(s.turns[2])  # the short reply is searched with the question
    assert said(ev)[0] == "Den Versicherer können Sie auf Ende Jahr wechseln." and "offer_reply" in done(ev).checks


async def test_the_question_back_is_open_for_the_reply_and_is_not_asked_twice_in_a_row():
    llm = FakeLLM("@RUECKFRAGE\nMöchten Sie die Franchise, das Modell oder die Krankenkasse wechseln?",
                  "@RUECKFRAGE\nMeinen Sie wirklich die Krankenkasse?")
    s = on(llm)
    await ask(s, 1, "kann ich noch wechseln")
    ev = await ask(s, 2, "die krankenkasse")
    assert "Die Person antwortet auf deine Rückfrage «Möchten Sie die Franchise, das Modell oder die Krankenkasse wechseln?»" in llm.prompts[1]
    assert "Ihre Frage davor war: «kann ich noch wechseln»" in llm.prompts[1]
    assert said(ev) == [*checker.split_sentences(texts.fixed("no_source", "de")), CONTACT]  # no second question: to CSS
    assert any(isinstance(e, Handover) for e in ev)
    llm.script += ["@RUECKFRAGE\nMöchten Sie die Franchise oder die Krankenkasse wechseln?", "@RUECKFRAGE"]
    await ask(s, 3, "kann ich noch wechseln")
    ev = await ask(s, 4, "den versicherer")  # the label alone, no sentence: still no second question
    assert said(ev)[0] != checker.split_sentences(texts.fixed("ask_topic", "de"))[0] and any(isinstance(e, Handover) for e in ev)


async def test_a_question_about_health_or_identity_is_never_asked():
    s = on(FakeLLM("@RUECKFRAGE\nWelche Beschwerden haben Sie denn?"))
    ev = await ask(s, 1, "zahlt ihr das")
    assert said(ev) == checker.split_sentences(texts.fixed("ask_topic", "de")) and done(ev).behaviour == "clarify"
    assert checker.asks_personal("Wie heissen Sie?") and checker.asks_personal("Um welche Behandlung geht es?")
    assert checker.asks_personal("Quelle est votre date de naissance ?") and checker.asks_personal("What is your insurance number?")
    assert not checker.asks_personal("Möchten Sie die Franchise oder die Krankenkasse wechseln?")
    assert not checker.asks_personal("Die Behandlung zahlen Sie zuerst selbst.")
    assert checker.asks_personal("Wie heißen Sie?") and checker.asks_personal("Bitte nennen Sie mir Ihren vollständigen Namen.")
    assert not checker.asks_personal("Bitte reichen Sie Ihre Rechnung über das Kundenportal ein.")
    for ok in ("Do you want to switch your deductible or your health insurer?", "Geht es um das Behandlungsjahr oder um eine Rechnung?",
               "Souhaitez-vous changer de franchise ou d'assurance-maladie ?"):
        assert not checker.asks_personal(ok), ok
    assert checker.asks_personal("How is your health?") and checker.asks_personal("De quelle maladie souffrez-vous ?")
    s = on(FakeLLM("@ANTWORT\nBitte nennen Sie mir Ihren vollständigen Namen. Die Franchise zahlen Sie zuerst selbst. [1]"))
    assert said(await ask(s, 2, "was ist die franchise"))[0] == "Die Franchise zahlen Sie zuerst selbst."
    for k, v in texts.FOLLOW_UP.items():
        for lang, text in v.items():
            assert text.endswith("?") and not checker.asks_personal(text), (k, lang)
            assert checker.problem(text, set()) is None, (k, lang)


def test_the_label_for_a_question_back_is_read_and_never_spoken():
    assert prompt.parse_label("@RUECKFRAGE").kind == prompt.ASK and prompt.parse_label("@Rückfrage:").kind == prompt.ASK
    assert checker.has_label("Gern. @RUECKFRAGE Was meinen Sie?")


# ---------------------------------------------------------------------------------------------- the end of the call

async def test_thanks_and_goodbye_are_answered_in_fixed_words_without_a_model():
    llm = FakeLLM(FRANCHISE)
    s = on(llm)
    await ask(s, 1, "was ist die franchise")
    ev = await ask(s, 2, "nein danke, das wars, tschüss")
    assert said(ev) == checker.split_sentences(texts.fixed("goodbye", "de")) and done(ev).checks["closing"] == "goodbye"
    ev = await ask(s, 3, "vielen dank")
    assert said(ev) == checker.split_sentences(texts.fixed("thanks", "de")) and len(llm.prompts) == 1


@pytest.mark.parametrize("text", ["ja", "ja gern", "Ja, gerne.", "ja bitte", "okay", "gern", "ja das wäre gut", "auf jeden fall",
                                  "machen sie das", "ja klar", "oui volontiers", "sì grazie", "yes please", "sure", "jo gärn"])
def test_a_plain_yes(text):
    assert guards.affirms(text) and not guards.declines(text)


@pytest.mark.parametrize("text", ["nein", "nein danke", "Nein, danke.", "nö", "nicht nötig", "nein das reicht", "das reicht schon",
                                  "non merci", "no grazie", "no thanks", "nein nein", "danke nein"])
def test_a_plain_no(text):
    assert guards.declines(text) and not guards.affirms(text)


@pytest.mark.parametrize("text", ["ja aber wie ist das im spital", "nein ich meinte die franchise", "ja 1200 franken", "gut", "danke", "nein, aber",
                                  "ja ich habe kopfschmerzen", "nein, 1200", "was heisst das", "genau", "ja und für kinder"])
def test_not_a_plain_yes_or_no(text):
    assert not guards.affirms(text) and not guards.declines(text)


@pytest.mark.parametrize("text, kind", [
    ("danke, das wars", "goodbye"), ("Vielen Dank, auf Wiederhören.", "goodbye"), ("tschüss", "goodbye"), ("ok danke tschüss", "goodbye"),
    ("das ist alles, danke", "goodbye"), ("merci, au revoir", "goodbye"), ("thanks, that's all", "goodbye"), ("super, das war's schon", "goodbye"),
    ("danke", "thanks"), ("vielen dank", "thanks"), ("ok super danke", "thanks"), ("merci vielmal", "thanks"), ("grazie mille", "thanks"),
    ("danke, aber wie ist das im spital", ""), ("ja", ""), ("gut", ""), ("das reicht", ""), ("danke und was ist der selbstbehalt", ""),
    ("ich danke ihnen, aber eine frage habe ich noch", ""), ("tschüss sagen sie das zur franchise", ""),
])
def test_the_end_of_a_call(text, kind):
    assert guards.closing(text) == kind
