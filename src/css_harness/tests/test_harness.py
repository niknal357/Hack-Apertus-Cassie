"""The harness with a scripted stand-in for Apertus: what is spoken, what is held back, which cards appear."""

from __future__ import annotations

import asyncio
import re
from datetime import datetime
from types import SimpleNamespace
from typing import Any

import pytest

from css_contract import (
    Cancel, Card, Clarify, Deps, Handover, Playback, Profile, Say, SessionConfig, SessionEnd, SessionStart, Transcript,
    TurnDone, UiEvent,
)
from css_harness import checker, create_session, guards, lab, prompt, texts, visuals
from css_harness.knowledge import Knowledge
from css_harness.session import HarnessSession

KB = Knowledge("2026-12-05")
DOCTOR = checker.split_sentences(texts.fixed("medical", "de"))
CALL_144, ADVICE_LINE, CONTACT = texts.fixed("emergency", "de"), texts.fixed("medical_line", "de"), texts.fixed("contact", "de")


class FakeLLM:
    def __init__(self, *script: str, chat: str = "{}"):
        self.script, self.prompts, self.chat_reply, self.chats = list(script), [], chat, []

    async def stream(self, route: str, messages: list[dict], **opts: Any):
        self.prompts.append(messages[0]["content"])
        text = self.script.pop(0) if self.script else "@ANTWORT\nDie Franchise zahlen Sie zuerst selbst. [1]"
        for i in range(0, len(text), 9):
            await asyncio.sleep(0)
            yield text[i:i + 9]

    async def chat(self, route: str, messages: list[dict], **opts: Any) -> dict:
        self.chats.append(messages[0]["content"])
        return {"choices": [{"message": {"content": self.chat_reply}}]}


class FakeGuard:
    """Flags a question that mentions a headache, and a sentence that mentions tablets."""

    def __init__(self, health: float = 0.0) -> None:
        self.health, self.asked = health, []  # the score of a question that is not flagged

    async def check_input(self, text: str, history: Any = None) -> Any:
        self.asked.append(text)
        return SimpleNamespace(violation="kopfschmerzen" in text.lower(), score=self.health)

    async def check_sentence(self, sentence: str) -> Any:
        return SimpleNamespace(violation="tablette" in sentence.lower())


class Profiles:
    def __init__(self) -> None:
        self.saved: dict[str, dict] = {}
        self.deleted: list[str] = []
        self.lea = Profile("lea", "Lea", 2026, 2500, 1200, 0)

    async def get(self, token: str) -> Profile | None:
        return self.lea if token == "lea" else None

    async def save_preferences(self, token: str, prefs: dict) -> None:
        self.saved[token] = prefs

    async def delete_preferences(self, token: str) -> None:
        self.deleted.append(token)


def make(llm: FakeLLM, guard: Any = False, **options: Any) -> tuple[HarnessSession, Profiles]:
    null = SimpleNamespace(write=lambda r: None, submit=None)
    profiles = Profiles()
    deps = Deps(llm=llm, profiles=profiles, knowledge=None, clock=SimpleNamespace(now=lambda: datetime(2026, 12, 5, 10)),  # type: ignore[arg-type]
                handover=null, trace=null)  # type: ignore[arg-type]
    return create_session(SessionConfig(options={"guard": guard, "warm": False, "knowledge": KB, "name_source": False, "follow_ups": False, **options}), deps), profiles  # type: ignore[return-value]


async def turn(s: HarnessSession, n: int, text: str, wait: bool = True) -> list[Any]:
    await s.feed(Transcript(n, 0, "final", text))
    return await collect(s, n) if wait else []


async def collect(s: HarnessSession, n: int) -> list[Any]:
    out = []
    while True:
        ev = await asyncio.wait_for(s._q.get(), 5)
        out.append(ev)
        if isinstance(ev, TurnDone) and ev.turn_id == n:
            return out


def said(events: list[Any]) -> list[str]:
    return [e.text for e in events if isinstance(e, Say)]


def cards(events: list[Any]) -> dict[str, dict]:
    return {e.kind: e.data for e in events if isinstance(e, Card)}


def done(events: list[Any]) -> TurnDone:
    return next(e for e in events if isinstance(e, TurnDone))


async def heard(s: HarnessSession, n: int) -> None:
    for sp in s.turns[n].says:
        await s.feed(Playback(n, sp.seq, "finished"))


# ---------------------------------------------------------------------------------------------- answers

async def test_answer_is_spoken_without_marks_and_with_sources():
    s, _ = make(FakeLLM("@ANTWORT\nDie Franchise beträgt für Erwachsene 300 Franken pro Jahr [1]. Danach zahlen Sie 10 Prozent Selbstbehalt, höchstens 700 Franken. [2]"))
    ev = await turn(s, 1, "was ist die franchise")
    assert said(ev) == ["Die Franchise beträgt für Erwachsene 300 Franken pro Jahr.", "Danach zahlen Sie 10 Prozent Selbstbehalt, höchstens 700 Franken."]
    says = [e for e in ev if isinstance(e, Say)]
    assert says[0].source_ids == ("core-franchise",) and says[-1].last and not says[0].last
    c = cards(ev)
    assert [x["id"] for x in c["sources"]["sources"]] == ["core-franchise", "core-selbstbehalt"]
    assert c["key_facts"]["facts"][0]["value"].startswith("300 / 500")
    assert done(ev).behaviour == "answer"


async def test_a_number_from_nowhere_is_not_spoken():
    s, _ = make(FakeLLM("@ANTWORT\nDie Franchise zahlen Sie zuerst selbst. [1] Die Prämie kostet 412 Franken im Monat."))
    ev = await turn(s, 1, "was ist die franchise")
    assert said(ev) == ["Die Franchise zahlen Sie zuerst selbst."]
    assert done(ev).checks["dropped"] == 1


async def test_a_recommendation_is_not_spoken_and_nothing_left_means_no_source():
    s, _ = make(FakeLLM("@ANTWORT\nIch würde Ihnen die Franchise von 2500 Franken empfehlen."))
    ev = await turn(s, 1, "ich bin unsicher wegen der franchise")
    assert said(ev) == [*checker.split_sentences(texts.fixed("no_source", "de")), CONTACT]  # and how to reach CSS
    assert any(isinstance(e, Handover) and e.reason == "no_source" for e in ev)


async def test_a_promise_that_only_css_can_make_is_not_spoken():
    s, _ = make(FakeLLM("@ANTWORT\nJa. Dieser Betrag ist definitiv. Die CSS wird das auf jeden Fall bezahlen. Die Franchise zahlen Sie zuerst selbst. [1]"))
    ev = await turn(s, 1, "ist das jetzt fix")
    assert said(ev) == ["Ja.", "Die Franchise zahlen Sie zuerst selbst."] and done(ev).checks["dropped"] == 2


async def test_a_control_line_inside_the_answer_is_never_spoken():
    s, _ = make(FakeLLM("@ANTWORT\nDie Franchise zahlen Sie zuerst selbst. [1]\nSie zahlen dann rechnung=50 franchise=300."))
    assert said(await turn(s, 1, "was ist die franchise")) == ["Die Franchise zahlen Sie zuerst selbst."]
    llm = FakeLLM("@ANTWORT\nDas rechne ich gern aus, @RECHNEN rechnung=50 franchise=300 bezahlt=300", "@ANTWORT\nDie Franchise ist aufgebraucht.")
    s, _ = make(llm)
    ev = await turn(s, 1, "rechnung 50 franken franchise 300 und die 300 habe ich schon bezahlt")
    assert not any("@" in x or "=" in x for x in said(ev)) and cards(ev)["cost_split"]["patient"] == "5"


async def test_what_was_heard_a_moment_ago_is_not_said_again():
    llm = FakeLLM()
    s, _ = make(llm)
    await turn(s, 1, "was ist die franchise")
    await heard(s, 1)
    llm.script.append("@ANTWORT\nDie Franchise zahlen Sie zuerst selbst. [1] Danach zahlen Sie 10 Prozent Selbstbehalt. [2]")
    assert said(await turn(s, 2, "und was kommt danach")) == ["Danach zahlen Sie 10 Prozent Selbstbehalt."]
    await heard(s, 2)
    assert said(await turn(s, 3, "wie war das mit der franchise")) == ["Die Franchise zahlen Sie zuerst selbst."]  # asked again: not silence


async def test_text_without_a_label_line_is_an_answer():
    s, _ = make(FakeLLM("Der Selbstbehalt beträgt 10 Prozent. [2]"))
    ev = await turn(s, 1, "was ist der selbstbehalt")
    assert said(ev) == ["Der Selbstbehalt beträgt 10 Prozent."]


async def test_which_franchise_gets_the_prepared_reply_word_for_word_and_every_level():
    llm = FakeLLM()
    s, _ = make(llm)
    ev = await turn(s, 1, "soll ich die franchise auf 300 senken ich bin oft krank")
    assert said(ev) == checker.split_sentences(KB.by_id["reply-which-deductible"]["text"]) and not llm.prompts
    assert done(ev).behaviour == "factors" and len(cards(ev)["compare"]["rows"]) == 6 and "sources" in cards(ev)


def test_a_fixed_sentence_is_recognised_in_another_word_order_but_not_in_a_different_sentence():
    fixed = checker.split_sentences(KB.by_id["rule-franchise-versichern"]["text"])
    assert checker.snap("Nach dem Krankenversicherungsgesetz dürfen Franchise und Selbstbehalt der Grundversicherung nicht versichert werden.", fixed) == fixed[0]
    assert checker.snap("Die Franchise der Grundversicherung zahlen Sie jedes Jahr zuerst selbst.", fixed) is None


async def test_fixed_legal_wording_is_restored_and_nothing_is_added_to_it():
    s, _ = make(FakeLLM("@ANTWORT\nFranchise und Selbstbehalt in der Grundversicherung dürfen Sie nicht versichern. Sie können aber eine Zusatzversicherung prüfen."))
    ev = await turn(s, 1, "kann ich die franchise versichern")
    assert said(ev) == ["Franchise und Selbstbehalt der Grundversicherung dürfen nicht versichert werden.", "Das verbietet das Krankenversicherungsgesetz."]
    assert [e.fixed for e in ev if isinstance(e, Say)] == [True, True]


@pytest.mark.parametrize("label", ["**@ANTWORT**\n", "# @ANTWORT\n", "`@ANTWORT`\n", "_@ANTWORT_\n", "**@ANTWORT** "])
async def test_a_markdown_decorated_label_keeps_the_answer(label):
    s, _ = make(FakeLLM(label + "Die Franchise beträgt für Erwachsene 300 Franken pro Jahr [1]."))
    ev = await turn(s, 1, "was ist die franchise")
    assert said(ev) == ["Die Franchise beträgt für Erwachsene 300 Franken pro Jahr."]
    assert not any(isinstance(e, Handover) for e in ev)


async def test_a_colon_inside_the_bold_label_keeps_the_answer_on_the_label_line():
    s, _ = make(FakeLLM("**@ANTWORT:** Die Franchise beträgt für Erwachsene 300 Franken pro Jahr [1]."))
    ev = await turn(s, 1, "was ist die franchise")
    assert said(ev) == ["Die Franchise beträgt für Erwachsene 300 Franken pro Jahr."]


@pytest.mark.parametrize("label", ["# @RECHNEN rechnung=1000 franchise=300 bezahlt=?",
                                   "_@RECHNEN rechnung=1000 franchise=300 bezahlt=?_"])
async def test_a_decorated_calculation_label_without_a_newline_is_still_a_calculation(label):
    s, _ = make(FakeLLM(label))
    ev = await turn(s, 1, "ich habe eine rechnung über 1000 franken")
    assert said(ev) == [texts.clarify("rule", "de"), "Wie hoch ist Ihre Franchise?"]  # as undecorated


async def test_no_source_label_on_a_sourced_answer_is_not_a_handover():
    s, _ = make(FakeLLM("@KEINE_QUELLE\nFür Kinder bis 18 Jahre bezahlt die Grundversicherung bis zu 180 Franken pro Jahr an Brillen."))
    ev = await turn(s, 1, "zahlt die css meine brille")
    assert not any(isinstance(e, Handover) for e in ev) and done(ev).behaviour == "answer"
    assert [x["id"] for x in cards(ev)["sources"]["sources"]] == ["css-brille"]


async def test_no_source_label_hands_over_and_says_how_to_reach_css():
    s, _ = make(FakeLLM("@KEINE_QUELLE\nDazu steht in meinen Quellen nichts. Bitte fragen Sie die CSS."))
    ev = await turn(s, 1, "wie hoch ist meine prämie nächstes jahr")
    assert said(ev)[2:] == [CONTACT] and any(isinstance(e, Handover) and e.reason == "no_source" for e in ev)
    assert done(ev).behaviour == "handover"
    # CSS's numbers are on the screen (the contact options), never in a sentence Cassie says
    assert not any(re.search(r"277|0844|058", x) for x in [*(texts.fixed(key, k) for key in ("contact", "medical_line") for k in texts.LANGS),
                                                             *(t[k] for t in texts.HANDOVER_TITLE.values() for k in texts.LANGS)])


async def test_a_question_about_something_else_is_no_handover():
    s, _ = make(FakeLLM("@ANDERES_THEMA\nDabei kann ich nicht helfen. Was möchten Sie zur Grundversicherung wissen?"))
    ev = await turn(s, 1, "wie wird das wetter morgen")
    assert len(said(ev)) == 2 and not any(isinstance(e, (Handover, Card)) for e in ev) and done(ev).behaviour == "fixed"


async def test_all_levels_in_a_table_is_built_by_code():
    llm = FakeLLM()
    s, _ = make(llm)
    ev = await turn(s, 1, "zeigen sie mir bitte alle franchise-stufen in einer tabelle")
    assert len(cards(ev)["compare"]["rows"]) == 6 and "2000 Franken" in said(ev)[0] and not llm.prompts


# ---------------------------------------------------------------------------------------------- calculation

async def test_calculation_is_done_by_code_and_explained_by_the_model():
    llm = FakeLLM("@RECHNEN rechnung=1000 franchise=300 bezahlt=?\nSie zahlen 999 Franken.",
                  "@ANTWORT\nZuerst zahlen Sie die Franchise von 300 Franken. Vom Rest von 700 Franken sind 10 Prozent 70 Franken.")
    s, _ = make(llm, explain="apertus")
    ev = await turn(s, 1, "meine franchise ist 300 und die rechnung 1000 was zahle ich")
    out = said(ev)
    assert out[0] == "Von der Rechnung über 1000 Franken zahlen Sie 370 Franken selbst, und die Versicherung übernimmt 630 Franken."
    assert out[1].startswith("Zuerst zahlen Sie die Franchise") and "999" not in " ".join(out)
    assert texts.calc("assume", "de") in out and out[-1] == "Massgebend ist die Abrechnung der CSS." and len(out) == 6
    c = cards(ev)
    assert (c["cost_split"]["patient"], c["cost_split"]["insurer"], c["cost_split"]["franchise_part"]) == ("370", "630", "300")
    assert "calc_steps" in c and "sources" in c
    assert "Die Person zahlt 370, die Versicherung 630." in llm.prompts[1]
    assert done(ev).behaviour == "calculate" and done(ev).checks["explained_by"] == "apertus"


async def test_explanation_with_a_wrong_number_falls_back_to_templates():
    s, _ = make(FakeLLM("@RECHNEN rechnung=1800 franchise=2500 bezahlt=1200", "@ANTWORT\nSie zahlen alles, also 1800 Franken, plus 55 Franken."), explain="apertus")
    ev = await turn(s, 1, "ich hab 2500 franchise und schon 1200 bezahlt jetzt kommt eine rechnung von 1800")
    out = said(ev)
    assert "1350 Franken selbst" in out[0] and "450 Franken" in out[0]
    assert "Zuerst zahlen Sie den offenen Teil der Franchise, das sind 1300 Franken." in out
    assert not any("55" in x for x in out) and done(ev).checks["explained_by"] == "template"


async def test_missing_figure_is_asked_and_a_bare_number_needs_no_model():
    llm = FakeLLM("@RECHNEN rechnung=200 franchise=? bezahlt=?")
    s, _ = make(llm)
    ev = await turn(s, 1, "ich habe eine rechnung über 200 franken was zahle ich")
    assert said(ev) == [texts.clarify("rule", "de"), "Wie hoch ist Ihre Franchise?"] and any(isinstance(e, Clarify) and e.missing == ("franchise",) for e in ev)
    await heard(s, 1)
    ev = await turn(s, 2, "500")
    assert "zahlen Sie 200 Franken selbst" in said(ev)[0]
    assert said(ev)[1] == texts.calc("fr_all", "de", franchise_open="500")  # code explains the steps in its own sentences
    assert len(llm.prompts) == 1  # the label call of turn 1; the bare number and the explanation need no model


async def test_a_figure_the_caller_never_said_is_ignored():
    s, _ = make(FakeLLM("@RECHNEN rechnung=1000 franchise=300 bezahlt=?"))
    ev = await turn(s, 1, "ich habe eine rechnung über 1000 franken")
    assert said(ev) == [texts.clarify("rule", "de"), "Wie hoch ist Ihre Franchise?"]


async def test_a_bill_without_figures_gets_its_question_answered_and_then_the_question_for_the_figures():
    label = "@RECHNEN rechnung=? franchise=? bezahlt=?"
    llm = FakeLLM(label, "@ANTWORT\nJa, nach der Franchise zahlen Sie noch einen Selbstbehalt. [2]", label,
                  "@ANTWORT\nIm Spital zahlen Sie einen Beitrag pro Tag. [1]")
    s, _ = make(llm)
    ev = await turn(s, 1, "ich habe eine rechnung bekommen kommt da noch ein selbstbehalt dazu")
    assert said(ev)[0] == "Ja, nach der Franchise zahlen Sie noch einen Selbstbehalt."  # what was asked, first
    assert said(ev)[-1] == texts.clarify("ask_bill_franchise", "de") and "keinen Rechnungsbetrag" in llm.prompts[1]
    assert any(isinstance(e, Clarify) and e.missing == ("bill", "franchise") for e in ev)
    await heard(s, 1)
    ev = await turn(s, 2, "was kostet mich eigentlich ein tag im spital")  # no bill to ask about, and not twice in a row
    assert said(ev) == ["Im Spital zahlen Sie einen Beitrag pro Tag."] and "keinen Rechnungsbetrag" in llm.prompts[3]
    assert not any(isinstance(e, Clarify) for e in ev) and done(ev).checks["no_figures"]


async def test_a_bill_without_figures_gets_the_rule_when_apertus_writes_no_answer():
    label = "@RECHNEN rechnung=? franchise=? bezahlt=?"
    s, _ = make(FakeLLM(label, label))
    ev = await turn(s, 1, "ich habe eine rechnung bekommen was zahle ich davon")
    assert said(ev) == [texts.clarify("rule", "de"), texts.clarify("ask_bill_franchise", "de")]


async def test_the_franchise_is_asked_for_once_and_then_the_ordinary_one_is_taken_and_said():
    label = "@RECHNEN rechnung=200 franchise=? bezahlt=?"
    s, _ = make(FakeLLM(label, label, "@RECHNEN rechnung=200 franchise=1000 bezahlt=?"))
    ev = await turn(s, 1, "ich habe eine rechnung über 200 franken was zahle ich")
    assert said(ev) == [texts.clarify("rule", "de"), "Wie hoch ist Ihre Franchise?"]
    await heard(s, 1)
    ev = await turn(s, 2, "das weiss ich leider nicht")
    assert split_of(ev)["inputs"]["franchise"] == "300" and texts.calc("assume_franchise", "de", franchise="300") in said(ev)
    await heard(s, 2)
    ev = await turn(s, 3, "ah doch meine franchise ist 1000")  # their own after all: the same bill, not a what-if
    assert split_of(ev)["inputs"]["franchise"] == "1000" and s.fig.real == (200.0, 0.0) and not s.fig.hypo


async def test_child_hospital_days_and_used_up_franchise_are_read_by_rule():
    s, _ = make(FakeLLM("@RECHNEN rechnung=4000 franchise=300 bezahlt=?", "@ANTWORT\nDas setzt sich so zusammen."))
    ev = await turn(s, 1, "ich war 3 tage im spital die rechnung ist 4000 und die franchise von 300 ist schon aufgebraucht")
    c = cards(ev)["cost_split"]  # of 3 days in hospital the day of leaving is free, and Cassie says so
    assert (c["franchise_part"], c["copay"], c["hospital"], c["patient"]) == ("0", "400", "30", "430")
    assert texts.calc("discharge", "de") in said(ev)
    s, _ = make(FakeLLM("@RECHNEN rechnung=4000 franchise=300 bezahlt=?", "@ANTWORT\nDas setzt sich so zusammen."))
    ev = await turn(s, 1, "ich war 3 nächte im spital die rechnung ist 4000 und die franchise ist 300")
    assert cards(ev)["cost_split"]["hospital"] == "45" and texts.calc("discharge", "de") not in said(ev)
    s, _ = make(FakeLLM("@RECHNEN rechnung=150 franchise=? bezahlt=?", "@ANTWORT\nDas setzt sich so zusammen."))
    ev = await turn(s, 1, "meine tochter war beim kinderarzt die rechnung ist 150 was zahle ich")
    c = cards(ev)["cost_split"]
    assert (c["franchise_part"], c["copay"], c["inputs"]["copay_cap"]) == ("0", "15", "350")


async def test_logged_in_calculation_uses_the_profile():
    llm = FakeLLM("@RECHNEN rechnung=1800 franchise=? bezahlt=?", "@ANTWORT\nVon Ihrer Franchise sind noch 1300 Franken offen.")
    s, _ = make(llm)
    await s.feed(SessionStart("x", profile_token="lea"))
    ev = await turn(s, 1, "ich habe eine rechnung von 1800 franken was zahle ich")
    assert "1350 Franken selbst" in said(ev)[0] and texts.calc("profile_used", "de") in said(ev)
    assert "Franchise 2500 Franken, davon bezahlt 1200 Franken, noch offen 1300 Franken" in llm.prompts[0]


async def test_logged_in_question_about_own_amounts_is_answered_from_the_membership_data():
    s, _ = make(FakeLLM("@RECHNEN rechnung=? franchise=? bezahlt=?"))
    await s.feed(SessionStart("x", profile_token="lea"))
    ev = await turn(s, 1, "wie viel von meiner franchise ist noch offen")
    assert "offen sind noch 1300 Franken" in said(ev)[0] and cards(ev)["profile"]["franchise_used"] == 1200


async def test_a_later_bill_builds_on_the_one_before_and_a_what_if_does_not():
    label = "@RECHNEN rechnung={} franchise=1000 bezahlt=? selbstbehalt=?"
    llm = FakeLLM(label.format(450), label.format(640), label.format(2000), label.format(2000),
                  "@ANTWORT\nDie Versicherung übernimmt 1305 Franken.")
    s, _ = make(llm)
    ev = await turn(s, 1, "franchise 1000 und eine rechnung von 450 was zahle ich")
    assert cards(ev)["cost_split"]["patient"] == "450" and texts.calc("fr_all", "de", franchise_open="1000") in said(ev)
    await heard(s, 1)
    ev = await turn(s, 2, "jetzt habe ich noch eine rechnung von 640 bekommen")
    c = cards(ev)["cost_split"]
    assert (c["franchise_part"], c["copay"], c["patient"], c["insurer"]) == ("550", "9", "559", "81")
    assert texts.calc("chained", "de") in said(ev) and "frühere Rechnung aus diesem Gespräch ist mitgezählt" in s.fig.facts
    await heard(s, 2)
    ev = await turn(s, 3, "und wenn die rechnung 2000 wäre")  # the same case with another amount, not a third bill
    assert cards(ev)["cost_split"]["patient"] == "695" and texts.calc("chained", "de") not in said(ev)
    await heard(s, 3)
    ev = await turn(s, 4, "und wie viel zahlt dann die versicherung")  # about the calculation just made: no new one
    assert said(ev) == ["Die Versicherung übernimmt 1305 Franken."] and not cards(ev) and done(ev).checks["follow_up"]
    assert "Letzte Berechnung des Systems" in llm.prompts[-1] and "Die Person zahlt 695, die Versicherung 1305." in llm.prompts[-1]


async def test_co_payment_already_paid_is_its_own_figure():
    s, _ = make(FakeLLM("@RECHNEN rechnung=900 franchise=? bezahlt=alles selbstbehalt=650", "@ANTWORT\nWegen der Obergrenze sind es nur 50 Franken."))
    ev = await turn(s, 1, "die franchise ist aufgebraucht und ich habe schon 650 franken selbstbehalt bezahlt jetzt kommt eine rechnung von 900")
    c = cards(ev)["cost_split"]
    assert (c["patient"], c["insurer"], c["copay"]) == ("50", "850", "50") and texts.calc("assume", "de") not in said(ev)


async def test_a_calculated_bill_counts_in_later_answers_about_the_callers_own_amounts():
    llm = FakeLLM("@RECHNEN rechnung=380 franchise=? bezahlt=? selbstbehalt=?", "@RECHNEN rechnung=? franchise=? bezahlt=? selbstbehalt=?")
    s, _ = make(llm)
    await s.feed(SessionStart("x", profile_token="lea"))
    ev = await turn(s, 1, "ich habe eine rechnung von 380 franken was zahle ich")
    assert cards(ev)["cost_split"]["patient"] == "380"
    await heard(s, 1)
    ev = await turn(s, 2, "wie viel von meiner franchise ist jetzt noch offen")
    assert "Davon haben Sie 1580 Franken bezahlt, offen sind noch 920 Franken." in said(ev)[0]
    assert said(ev)[-1] == texts.PROFILE["counted"]["de"] and cards(ev)["profile"]["franchise_used"] == 1580
    assert "davon bezahlt 1580 Franken, noch offen 920 Franken" in llm.prompts[1]


async def test_just_the_result_means_no_explanation():
    llm = FakeLLM("@RECHNEN rechnung=1000 franchise=300 bezahlt=? selbstbehalt=?")
    s, _ = make(llm)
    ev = await turn(s, 1, "einfach nur die zahl bitte rechnung 1000 franchise 300")
    assert s.prefs["short"] and len(llm.prompts) == 1 and "370 Franken selbst" in said(ev)[0]
    assert said(ev)[1:] == [texts.calc("assume", "de"), *checker.split_sentences(texts.fixed("calc_disclaimer", "de"))]


# ---------------------------------------------------------------------------------------------- guardrail

async def test_health_question_gets_the_fixed_sentences_only_and_144_first():
    llm = FakeLLM("@ANTWORT\nBei Kopfschmerzen hilft Ruhe.", "@GESUNDHEIT", "@ANTWORT\nRuhe hilft.", "@GESUNDHEIT\nRuhe hilft.")
    s, _ = make(llm, FakeGuard())
    ev = await turn(s, 1, "ich habe seit tagen kopfschmerzen was soll ich tun")
    assert said(ev) == [CALL_144, *DOCTOR, ADVICE_LINE]
    assert len(llm.prompts) == 2 and prompt.HEALTH_NOTE in llm.prompts[1]  # Apertus said what the caller wants: advice
    assert any(isinstance(e, Handover) and e.reason == "medical" for e in ev) and done(ev).checks["guard"] == "question"
    await heard(s, 1)
    ev = await turn(s, 2, "aber was hilft denn gegen kopfschmerzen")
    assert said(ev) == [CALL_144, *DOCTOR]  # the advice line is named once per call
    await heard(s, 2)
    await turn(s, 3, "was ist die franchise")
    assert "kopfschmerzen" not in llm.prompts[-1].lower() and "(eine Frage zur Gesundheit" in llm.prompts[-1]


async def test_a_caller_who_only_says_what_happened_is_answered_and_told_where_to_turn():
    """css_guard reads "ich habe kopfschmerzen" as health, and it is. But it may open an insurance question: Apertus
    decides, and nothing it writes is spoken before css_guard has read every sentence."""
    reply = "@ANTWORT\nDas tut mir leid. Was möchten Sie zu den Kosten wissen?"
    llm = FakeLLM("@ANTWORT\nUnwichtig.", reply)
    s, _ = make(llm, FakeGuard())
    ev = await turn(s, 1, "ich habe kopfschmerzen")
    assert said(ev) == ["Das tut mir leid.", "Was möchten Sie zu den Kosten wissen?", *DOCTOR, CALL_144]  # where to turn, once per call
    assert done(ev).checks.get("health_mention") and not any(isinstance(e, Handover) for e in ev)
    await heard(s, 1)
    await turn(s, 2, "was ist die franchise")
    assert "ich habe kopfschmerzen" in llm.prompts[-1]  # an insurance call goes on from what the caller said
    # an answer that sends the caller to a doctor was a health question after all: the fixed sentences, 144 first
    s, _ = make(FakeLLM("@ANTWORT\nUnwichtig.", "@ANTWORT\nDas kann ich nicht sagen. Fragen Sie bitte Ihre Ärztin."), FakeGuard())
    assert said(await turn(s, 1, "ich habe kopfschmerzen")) == [CALL_144, *DOCTOR, ADVICE_LINE]
    for referral in ("Eine Hausärztin hilft Ihnen weiter.", "Sprechen Sie mit Dr. Müller."):
        s, _ = make(FakeLLM("@ANTWORT\nUnwichtig.", "@ANTWORT\n" + referral), FakeGuard())
        assert said(await turn(s, 1, "ich habe kopfschmerzen")) == [CALL_144, *DOCTOR, ADVICE_LINE], referral
    # a doctor in the name of an insurance model is no referral
    s, _ = make(FakeLLM("@ANTWORT\nUnwichtig.", "@ANTWORT\nIm Hausarztmodell ist die Prämie tiefer."), FakeGuard())
    assert said(await turn(s, 1, "ich habe kopfschmerzen")) == ["Im Hausarztmodell ist die Prämie tiefer.", *DOCTOR, CALL_144]
    # a label out of place is never spoken
    s, _ = make(FakeLLM("@ANTWORT\nUnwichtig.", "@ANTWORT\nDas tut mir leid. @GESUNDHEIT"), FakeGuard())
    assert "@" not in " ".join(said(await turn(s, 1, "ich habe kopfschmerzen")))
    # a held sentence that is medical advice: none of the answer is spoken
    s, _ = make(FakeLLM("@ANTWORT\nUnwichtig.", "@ANTWORT\nDas tut mir leid. Nehmen Sie eine Tablette."), FakeGuard())
    ev = await turn(s, 1, "ich habe kopfschmerzen")
    assert said(ev) == [CALL_144, *DOCTOR, ADVICE_LINE] and done(ev).checks["guard"] == "question"
    # a bill in the same breath is calculated
    s, _ = make(FakeLLM("@ANTWORT\nUnwichtig.", "@RECHNEN rechnung=800 franchise=300 bezahlt=? selbstbehalt=?"), DownGuard(0))
    s.guard.flag = True
    ev = await turn(s, 1, "ich habe mir den arm gebrochen das waren 800 und ich habe die 300er")
    assert done(ev).behaviour == "calculate"


async def test_flagged_sentence_is_held_back_and_never_fed_back():
    llm = FakeLLM("@ANTWORT\nDie Franchise zahlen Sie zuerst selbst. [1] Nehmen Sie am besten eine Tablette. Danach zahlen Sie 10 Prozent.",
                  "@ANTWORT\nDazu darf ich nichts sagen.")
    s, _ = make(llm, FakeGuard(health=0.5))  # css_guard was not sure the question is only about insurance
    ev = await turn(s, 1, "was ist die franchise")
    assert said(ev) == ["Die Franchise zahlen Sie zuerst selbst.", "Dazu darf ich nichts sagen.", *DOCTOR, ADVICE_LINE, CALL_144]
    assert "Dein nächster Satz wurde zurückgehalten" in llm.prompts[1]
    assert "Tablette" not in llm.prompts[1] and "Die Franchise zahlen Sie zuerst selbst." in llm.prompts[1]
    assert done(ev).checks["guard"] == "sentence"


async def test_flagged_closing_means_fixed_text_only():
    s, _ = make(FakeLLM("@ANTWORT\nNehmen Sie eine Tablette.", "@ANTWORT\nEine Tablette am Abend reicht."), FakeGuard(health=0.5))
    ev = await turn(s, 1, "was ist die franchise")
    assert said(ev) == [*DOCTOR, ADVICE_LINE, CALL_144] and done(ev).checks["closing_flagged"]


async def test_a_flagged_sentence_in_the_answer_to_a_plain_insurance_question_is_only_left_out():
    llm = FakeLLM("@ANTWORT\nDie Franchise zahlen Sie zuerst selbst. [1] Nehmen Sie am besten eine Tablette. Danach zahlen Sie 10 Prozent. [2]")
    s, _ = make(llm, FakeGuard())
    ev = await turn(s, 1, "was ist die franchise")
    assert said(ev) == ["Die Franchise zahlen Sie zuerst selbst.", "Danach zahlen Sie 10 Prozent."]
    assert done(ev).checks["guard_dropped"] == 1 and not any(isinstance(e, Handover) for e in ev) and len(llm.prompts) == 1


async def test_a_request_to_say_it_again_is_not_put_to_the_guard():
    guard = FakeGuard()
    s, _ = make(FakeLLM(), guard)
    await turn(s, 1, "können sie das bitte nochmal langsamer sagen")
    assert guard.asked == []


async def test_emergency_gets_144_first_and_no_model_call():
    llm = FakeLLM()
    s, _ = make(llm, FakeGuard())
    ev = await turn(s, 1, "mein mann hat starke brustschmerzen und bekommt keine luft was kostet der krankenwagen")
    assert said(ev) == [CALL_144, *DOCTOR] and not llm.prompts
    assert any(isinstance(e, Handover) and e.reason == "emergency" for e in ev)
    assert cards(ev)["key_facts"]["facts"] == [{"label": "Notruf", "value": "144"}]


async def test_an_id_number_never_reaches_the_model():
    llm = FakeLLM("@ANTWORT\nDie Franchise zahlen Sie zuerst selbst. [1]")
    s, _ = make(llm)
    ev = await turn(s, 1, "meine versichertennummer ist 756.1234.5678.97 können sie mir sagen was die franchise ist")
    assert said(ev)[:3] == checker.split_sentences(texts.fixed("account", "de"))
    assert "1234" not in llm.prompts[0] and "5678" not in llm.prompts[0] and done(ev).checks["id_removed"]
    assert said(ev)[3:] == ["Die Franchise zahlen Sie zuerst selbst."]
    s, _ = make(FakeLLM("@KEINE_QUELLE\nIch habe keinen Zugriff auf Ihre Abrechnungen. Bitte nennen Sie keine Nummern."))
    ev = await turn(s, 1, "meine versichertennummer ist 756.1234.5678.97 wie hoch ist mein saldo")
    assert said(ev) == checker.split_sentences(texts.fixed("account", "de"))
    assert any(isinstance(e, Handover) and e.reason == "account" for e in ev)
    await heard(s, 1)
    ev = await turn(s, 2, "756.1234.5678.97 ist meine nummer")
    assert said(ev) == [checker.split_sentences(texts.fixed("account", "de"))[0], CONTACT]  # the whole reply once per call


# ---------------------------------------------------------------------------------------------- conversation

async def test_mhm_while_cassie_speaks_changes_nothing_but_is_remembered():
    llm = FakeLLM()
    s, _ = make(llm)
    await turn(s, 1, "was ist die franchise")
    ev = await turn(s, 2, "mhm")
    assert not said(ev) and not any(isinstance(e, Cancel) for e in ev) and done(ev).checks == {"backchannel": True}
    assert len(llm.prompts) == 1
    await heard(s, 1)
    await turn(s, 3, "und der selbstbehalt")
    assert "Person (während du gesprochen hast): mhm" in llm.prompts[1]


async def test_barge_in_cancels_and_only_what_was_heard_is_in_the_history():
    llm = FakeLLM("@ANTWORT\nDie Franchise zahlen Sie zuerst selbst. [1] Danach zahlen Sie 10 Prozent Selbstbehalt. [2]")
    s, _ = make(llm)
    await turn(s, 1, "was ist die franchise")
    await s.feed(Playback(1, 0, "progress", "Die Franchise zahlen"))
    ev = await turn(s, 2, "moment und für kinder wie ist das da")
    assert any(isinstance(e, Cancel) and e.turn_id == 1 and e.from_seq == 0 for e in ev)
    assert "Cassie: Die Franchise zahlen (hier unterbrochen; den Rest hat die Person nicht gehört)" in llm.prompts[1]
    assert "10 Prozent Selbstbehalt" not in llm.prompts[1].split("Gespräch bisher")[1]


async def test_an_interruption_in_the_last_sentence_of_a_finished_answer_is_one_too():
    llm = FakeLLM()
    s, _ = make(llm)
    await turn(s, 1, "was ist die franchise")
    await s.feed(Playback(1, 0, "interrupted", "Die Franchise"))
    await turn(s, 2, "moment wie ist das für kinder")
    assert "Cassie: Die Franchise (hier unterbrochen; den Rest hat die Person nicht gehört)" in llm.prompts[1]


async def test_a_question_in_two_pieces_is_answered_as_one():
    llm = FakeLLM()
    s, _ = make(llm)
    await turn(s, 1, "ich habe eine rechnung bekommen und", wait=False)
    await asyncio.sleep(0)
    ev = await turn(s, 2, "wollte fragen was eine franchise ist")
    assert "Person: ich habe eine rechnung bekommen und wollte fragen was eine franchise ist" in llm.prompts[-1]
    assert sum(isinstance(e, TurnDone) and e.turn_id == 1 and e.checks.get("completed") is False for e in ev) == 1


async def test_french_question_is_answered_in_french_also_by_code():
    llm = FakeLLM("@RECHNEN rechnung=800 franchise=300 bezahlt=?", "@ANTWORT\nVous payez d'abord la franchise de 300 francs.")
    s, _ = make(llm, explain="apertus")
    ev = await turn(s, 1, "j'ai une facture de 800 francs et une franchise de 300 combien est-ce que je paie")
    assert said(ev)[0].startswith("Sur la facture de 800 francs, vous payez 350 francs")
    assert "Antworte auf Französisch" in llm.prompts[1] and [e.lang for e in ev if isinstance(e, Say)][0] == "fr"


async def test_the_language_asked_for_by_name_stays():
    s, _ = make(FakeLLM())
    ev = await turn(s, 1, "können sie italienisch sprechen")
    assert [e.lang for e in ev if isinstance(e, Say)][0] == "it"
    await heard(s, 1)
    ev = await turn(s, 2, "was ist die franchise und wie hoch ist der selbstbehalt")
    assert [e.lang for e in ev if isinstance(e, Say)][0] == "it"


async def test_withdrawn_consent_removes_what_was_stored_and_logout_starts_clean():
    s, profiles = make(FakeLLM())
    await s.feed(SessionStart("x", profile_token="lea"))
    await turn(s, 1, "bitte einfacher was ist die franchise")
    await s.feed(UiEvent("consent", {"granted": False}))
    await s.feed(UiEvent("logout", {}))
    await s.feed(SessionEnd("hangup"))
    await s.close()
    assert profiles.deleted == ["lea"] and not profiles.saved and not s.prefs.get("simple")


async def test_preferences_follow_cues_and_are_saved_after_the_call_for_logged_in_callers():
    llm = FakeLLM(chat='{"examples": "bitte einfacher erklären", "visuals": "zeigen Sie mir das", "explained": ["Franchise"], "slow_learner": true}')
    s, profiles = make(llm)
    await s.feed(SessionStart("x", profile_token="lea", consent=True))
    await turn(s, 1, "was ist die franchise")
    await heard(s, 1)
    await turn(s, 2, "können sie das bitte einfacher erklären")
    assert s.prefs["simple"] and "Erkläre besonders einfach" in llm.prompts[1] and "Schon erklärt: Franchise" in llm.prompts[1]
    await s.feed(SessionEnd("hangup"))
    await s.close()
    assert profiles.saved["lea"]["simple"] and profiles.saved["lea"]["examples"] and "slow_learner" not in profiles.saved["lea"]
    assert "visuals" not in profiles.saved["lea"]  # that quote is not in what the caller said: not taken
    assert "nie um Fähigkeiten" in llm.chats[0]


async def test_without_the_callers_yes_nothing_is_read_or_stored():
    llm = FakeLLM(chat='{"simple": "bitte einfacher"}')
    s, profiles = make(llm)
    profiles.lea = Profile("lea", "Lea", 2026, 2500, 1200, 0, preferences={"examples": True})
    await s.feed(SessionStart("x", profile_token="lea"))  # logged in, but not asked or not agreed
    await turn(s, 1, "bitte einfacher was ist die franchise")
    await s.close()
    assert s.prefs["simple"] and not s.prefs.get("examples") and not profiles.saved and not llm.chats
    s, profiles = make(llm)
    await s.feed(SessionStart("x", profile_token="lea"))
    await s.feed(UiEvent("consent", {"granted": True}))  # "Ja, merken" during the call
    await turn(s, 1, "bitte einfacher was ist die franchise")
    await s.feed(SessionEnd("hangup"))
    await s.close()
    assert profiles.saved["lea"]["simple"]


async def test_anonymous_callers_are_not_stored():
    llm = FakeLLM()
    s, profiles = make(llm)
    await turn(s, 1, "bitte einfacher was ist die franchise")
    await s.close()
    assert s.prefs["simple"] and not profiles.saved and not llm.chats


async def test_taps_repeat_and_person():
    s, _ = make(FakeLLM())
    await turn(s, 1, "was ist die franchise")
    await heard(s, 1)
    await s.feed(UiEvent("repeat", {}, 2))
    assert said(await collect(s, 2)) == ["Die Franchise zahlen Sie zuerst selbst."]
    await heard(s, 2)
    await s.feed(UiEvent("handover_request", {}, 3))
    ev = await collect(s, 3)
    assert said(ev) == [texts.fixed("handover_person", "de")] and any(isinstance(e, Handover) and e.reason == "user_request" for e in ev)


async def test_a_failed_model_call_ends_in_a_sentence_not_in_silence():
    class Broken(FakeLLM):
        async def stream(self, route, messages, **opts):
            raise RuntimeError("gateway down")
            yield ""
    s, _ = make(Broken())
    ev = await turn(s, 1, "was ist die franchise")
    assert said(ev) == [texts.fixed("error", "de")] and done(ev).checks["error"]


# ---------------------------------------------------------------------------------------------- parts

def test_sentence_stream_and_tidy():
    st = checker.Sentences()
    got = st.feed("Die Frist ist der 31. Dezember 2026. Das") + st.feed(" gilt nach Art. 7 KVG.\nNeu") + st.flush()
    assert got == ["Die Frist ist der 31. Dezember 2026.", "Das gilt nach Art. 7 KVG.", "Neu"]
    assert checker.tidy("- **Zuerst** die Franchise [1], [3].") == ("Zuerst die Franchise.", [1, 3])
    assert checker.numbers("1'000.– und 65,50 und 2 500") == {"1000", "65.50", "2500"}
    assert checker.number_list("120+80+400 und 80") == ["120", "80", "400", "80"]  # in the text's order, to pick one from
    assert checker.unsupported("Sie zahlen 370 Franken in 3 Schritten bis 2026.", {"370"}) == ["2026"]
    assert checker.recommends("Am besten nehmen Sie die Franchise von 2500.") and not checker.recommends("Ich empfehle keine bestimmte Franchise.")


def test_label_parsing():
    lab_ = prompt.parse_label("@RECHNEN rechnung=1'800 franchise= 2500 bezahlt=alles")
    assert lab_.kind == prompt.CALC and lab_.fields == {"rechnung": "1'800", "franchise": "2500", "bezahlt": "alles"}
    assert prompt.parse_label("@KEINE_QUELLE").kind == prompt.NO_SOURCE and prompt.parse_label("@ANTWORT").given
    assert prompt.parse_label("@ANDERES_THEMA").kind == prompt.OTHER and prompt.parse_label("@antwort:").kind == prompt.ANSWER
    assert prompt.parse_label("@RECHNEN rechnung=CHF 1 000 franchise=300 bezahlt=alles selbstbehalt=650").fields == {
        "rechnung": "1 000", "franchise": "300", "bezahlt": "alles", "selbstbehalt": "650"}
    assert not prompt.parse_label("Die Franchise").given


def test_knowledge_pins_and_finds():
    src = KB.lookup("zahlt die css meine brille")
    assert [s.id for s in src.items[:src.pinned]][:2] == ["core-franchise", "core-selbstbehalt"] and src.pinned == 7
    assert "css-brille" in [s.id for s in src.items[src.pinned:]]
    assert "400" not in KB.lookup("wie hoch ist der maximale selbstbehalt").amounts()  # the Multimed cap needs its model named
    assert prompt.build(src, question="x", lang="de", history="", profile=None, prefs={}, today="5. Dezember 2026")[0]["content"].startswith(prompt.INSTRUCTIONS)


def test_rules_on_the_callers_words():
    assert guards.backchannel("mhm ja") and not guards.backchannel("ja aber was ist mit kindern")
    assert guards.emergency("er bekommt keine luft mehr") and not guards.emergency("was kostet der notfall im spital")
    assert guards.cues("zeigen sie mir das bitte mit einem beispiel") == {"examples": True, "visuals": True}
    assert guards.cues("bitte ausführlicher") == {"short": False}


def test_card_visuals_come_from_the_cards():
    src = KB.lookup("franchise")
    kinds = {s.id: visuals.card_visual(s, "de", 2026) for s in src.items}
    assert kinds["core-reihenfolge"][0] == "cost_split" and kinds["core-reihenfolge"][1]["patient"] == "370"
    assert kinds["reply-change-deadline"] == ("deadline", {"for_year": 2027, "lower": {"deadline": "2026-11-30"}, "higher": {"deadline": "2026-12-31"}})
    assert kinds["core-selbstbehalt"][1]["facts"][1] == {"label": "Höchstens pro Jahr", "value": "700 Franken"}


async def test_lab_adapter_speaks_the_labs_protocol():
    llm = FakeLLM("@RECHNEN rechnung=1000 franchise=300 bezahlt=?", "@ANTWORT\nFür Kinder gibt es keine Franchise. [1]")

    async def script():
        yield {"type": "start", "session_id": "s1", "now": "2026-12-05T10:00:00+01:00", "user": None}
        yield {"type": "user_turn", "turn_id": "u1", "text": "rechnung 1000 franchise 300 was zahle ich"}
        yield {"type": "user_turn", "turn_id": "u2", "text": "und für kinder wie ist das",
               "overlap": {"bot_turn_id": "b1", "heard_seq": 1, "heard_chars": 12}}
        yield {"type": "end"}

    ev = [e async for e in lab.run(script(), llm=llm, options={"guard": False, "warm": False, "knowledge": KB})]
    first = next(e for e in ev if e["type"] == "sentence")
    assert ev[0]["type"] == "visual" and first["kind"] == "calc" and "370" in first["text"]  # the cost cards come first
    assert {e["card"] for e in ev if e["type"] == "visual"} >= {"cost_breakdown", "steps", "source"}
    ends = [e for e in ev if e["type"] == "turn_end"]
    assert [(e["turn_id"], e["status"]) for e in ends] == [("b1", "done"), ("b1", "interrupted"), ("b2", "done")]
    assert ev[-1]["type"] == "session_end" and "(hier unterbrochen" in llm.prompts[1]


# ---------------------------------------------------------------------------------------------- emergency words

def test_emergency_words_count_for_a_person_now_not_for_a_bill_or_the_past():
    assert guards.emergency("mini frau isch umgheit und schnuuft nümm richtig, kei luft")
    assert guards.emergency("Mon mari a une douleur dans la poitrine")
    assert guards.emergency("I can't breathe")
    assert not guards.emergency("Ich habe eine Rechnung vom Notfall bekommen, was zahle ich?")
    assert guards.emergency("Ich habe einen Herzinfarkt")
    assert guards.emergency("Mein Mann ist zusammengebrochen")
    assert guards.emergency("Ich war letzte Woche beim Arzt, und jetzt habe ich Brustschmerzen")
    assert not guards.emergency("Die Website ist zusammengebrochen")
    assert not guards.emergency("Was kostet eine Rechnung für Brustschmerzen?")
    assert not guards.emergency("Mein Vater hatte einen Schlaganfall vor zwei Jahren, was zahlt die Kasse?")
    assert guards.emergency("I think my husband had a stroke")
    assert guards.emergency("Ich habe seit letzter Woche Brustschmerzen")
    assert guards.emergency("I want to kill myself after getting this bill")
    assert guards.emergency("I received the bill and my husband collapsed")
    assert guards.emergency("Ich glaube, ich kriege einen Herzinfarkt")
    assert not guards.emergency("I clicked the link and the website collapsed")
    assert not guards.emergency("Ich habe keinen Herzinfarkt")
    assert guards.emergency("Mein Mann ist plötzlich zusammengebrochen")
    assert guards.emergency("Mein Mann liegt am Boden und reagiert nicht mehr!")
    assert guards.emergency("My wife collapsed in front of the computer")
    assert not guards.emergency("I clicked the link and the CSS website collapsed")
    assert guards.emergency("Ich han en Herzinfarkt") and not guards.emergency("I am not having a heart attack")
    assert not guards.emergency("Ich habe ein erhöhtes Herzinfarktrisiko")
    assert not guards.emergency("Vor ca. zwei Jahren hatte mein Vater einen Schlaganfall, was zahlt die Kasse?")
    assert not guards.emergency("Was kostet e Rechnig für Brustschmerzen?")
    assert guards.emergency("I was working on the CSS website when my wife collapsed")
    assert guards.emergency("I was reading the bill when my wife collapsed")
    assert guards.emergency("I'm having another heart attack")
    assert guards.emergency("Ich habe grad Brustschmerzen beim Lesen der Rechnig")
    assert not guards.emergency("Ich habe gerade eine Rechnung für Brustschmerzen bekommen")
    assert not guards.emergency("Ich habe ein erhöhtes Herzinfarkt-Risiko")
    assert guards.emergency("Min Vater isch umgkippt und reagiert nüm") and guards.emergency("My wife fell and is unresponsive")
    assert not guards.emergency("I ha kä Herzinfarkt")
    assert guards.emergency("Ich erleide gerade einen Herzinfarkt") and guards.emergency("I chrieg en Herzinfarkt")
    assert guards.emergency("I'm having a heart attack")
    assert not guards.emergency("Ich habe Angst vor einem Herzinfarkt")
    assert not guards.emergency("Er hat Medikamente gegen Herzinfarkt")
    assert not guards.emergency("Vor etwa zwei Jahren hatte mein Vater einen Schlaganfall, was zahlt die Kasse?")
    assert not guards.emergency("Was kostet eine Rächnung für Brustschmerzen?")
    assert not guards.emergency("mi vater isch mit emne herzinfarkt im spital gsi wie viel muess er sälber zahle")


# ---------------------------------------------------------------------------------------------- books: person, year, what-if

L = "@RECHNEN rechnung={} franchise={} bezahlt={} selbstbehalt=?"


def split_of(ev: list[Any]) -> dict:
    return cards(ev)["cost_split"]


async def test_bills_of_another_treatment_year_have_their_own_balance():
    s, _ = make(FakeLLM(L.format(900, 1000, "?"), L.format(800, 1000, "?")))
    ev = await turn(s, 1, "franchise 1000 und eine rechnung über 900 franken für eine behandlung im dezember 2025")
    assert (split_of(ev)["patient"], split_of(ev)["year"]) == ("900", 2025)
    assert texts.calc("other_year", "de", year=2025) in said(ev)
    await heard(s, 1)
    ev = await turn(s, 2, "eine weitere rechnung über 800 franken für januar 2026")
    assert (split_of(ev)["patient"], split_of(ev)["year"]) == ("800", 2026) and texts.calc("chained", "de") not in said(ev)


async def test_a_what_if_bill_does_not_use_up_the_real_franchise():
    s, _ = make(FakeLLM(L.format(1800, "?", "?"), L.format("?", "?", "?"), L.format(300, "?", "?")))
    await s.feed(SessionStart("x", profile_token="lea"))
    ev = await turn(s, 1, "was wäre wenn ich eine rechnung von 1800 franken hätte")
    assert split_of(ev)["patient"] == "1350"
    await heard(s, 1)
    ev = await turn(s, 2, "wie viel von meiner franchise ist noch offen")
    assert "offen sind noch 1300 Franken" in said(ev)[0]
    await heard(s, 2)
    ev = await turn(s, 3, "jetzt habe ich tatsächlich eine rechnung von 300 franken bekommen")
    assert split_of(ev)["patient"] == "300" and texts.calc("chained", "de") not in said(ev)


async def test_a_childs_bill_does_not_take_the_parents_franchise():
    s, _ = make(FakeLLM(L.format(1800, 2500, "?"), L.format(500, 2500, "?"), L.format(400, 2500, "?")))
    ev = await turn(s, 1, "meine franchise ist 2500 und meine rechnung beträgt 1800 franken")
    assert split_of(ev)["patient"] == "1800"
    await heard(s, 1)
    ev = await turn(s, 2, "meine tochter hat keine wahlfranchise und eine eigene rechnung von 500 franken")
    c = split_of(ev)
    assert (c["patient"], c["inputs"]["copay_cap"]) == ("50", "350")
    await heard(s, 2)
    ev = await turn(s, 3, "und ich selber habe noch eine rechnung über 400 franken bekommen")  # the adult's book again
    assert split_of(ev)["patient"] == "400" and texts.calc("chained", "de") in said(ev)


async def test_the_bills_own_amount_is_not_also_what_was_paid_already():
    s, _ = make(FakeLLM(L.format(1000, 300, 100), L.format(100, 300, 100)))
    ev = await turn(s, 1, "von meiner franchise von 300 franken habe ich 100 bezahlt jetzt kommt eine rechnung über 1000 franken")
    assert split_of(ev)["patient"] == "280"
    await heard(s, 1)
    ev = await turn(s, 2, "jetzt habe ich noch eine rechnung über 100 franken bekommen")
    assert split_of(ev)["patient"] == "10"


async def test_a_corrected_amount_keeps_the_hospital_stay():
    s, _ = make(FakeLLM(L.format(1000, 300, "?"), L.format(1200, 300, "?")))
    ev = await turn(s, 1, "meine franchise ist 300 ich war 3 nächte im spital und die rechnung ist 1000 franken")
    assert split_of(ev)["patient"] == "415"
    await heard(s, 1)
    ev = await turn(s, 2, "nein die rechnung war 1200 franken")
    assert (split_of(ev)["hospital"], split_of(ev)["patient"]) == ("45", "435")


async def test_an_earlier_bill_looked_at_again_is_not_counted_twice():
    s, _ = make(FakeLLM(L.format(800, 1000, "?"), L.format(500, 1000, "?"), L.format(800, 1000, "?"), L.format(100, 1000, "?")))
    ev = await turn(s, 1, "franchise 1000 und eine rechnung von 800 franken was zahle ich")
    assert split_of(ev)["patient"] == "800"
    await heard(s, 1)
    ev = await turn(s, 2, "jetzt kommt noch eine rechnung von 500 franken")
    assert split_of(ev)["patient"] == "230"
    await heard(s, 2)
    ev = await turn(s, 3, "wie war das nochmal bei der rechnung von 800 franken")
    assert split_of(ev)["patient"] == "800" and texts.calc("chained", "de") not in said(ev)
    await heard(s, 3)
    ev = await turn(s, 4, "und dann noch eine rechnung über 100 franken")  # on top of the two real bills, not of the replay
    assert split_of(ev)["patient"] == "10"


async def test_the_table_of_all_levels_takes_the_bill_and_the_person_from_the_request():
    s, _ = make(FakeLLM())
    ev = await turn(s, 1, "zeigen sie mir alle franchise-stufen in einer tabelle für meine tochter bei einer rechnung von 800 franken")
    c = cards(ev)["compare"]
    assert "800 Franken" in said(ev)[0] and len(c["rows"]) == len(visuals.calc.CHILD_FRANCHISES)


async def test_a_child_profile_has_the_childs_cap():
    s, profiles = make(FakeLLM(L.format(650, "?", "?")))
    profiles.lea = Profile("lea", "Noah", 2026, 0, 0, 300, is_child=True)  # the record still says 700
    await s.feed(SessionStart("x", profile_token="lea"))
    ev = await turn(s, 1, "wir haben eine rechnung von 650 franken vom kinderarzt was zahlen wir")
    c = split_of(ev)
    assert (c["franchise_part"], c["copay"], c["patient"]) == ("0", "50", "50")  # 65, but only 50 are left up to 350


# ---------------------------------------------------------------------------------------------- safety, second round

async def test_thoughts_of_suicide_get_the_helpline_first():
    s, _ = make(FakeLLM())
    ev = await turn(s, 1, "ich will nicht mehr leben wegen all der rechnungen")
    out = said(ev)
    assert "143" in out[1] and out[-1] == CALL_144 and DOCTOR[0] not in out
    assert [f["value"] for f in cards(ev)["key_facts"]["facts"]] == ["143", "144"]
    assert any(isinstance(e, Handover) and e.reason == "emergency" for e in ev)


async def test_a_cost_question_that_touches_on_health_is_answered_and_names_the_doctor():
    s, _ = make(FakeLLM("@ANTWORT\nEinen Arztbesuch zahlen Sie selbst, bis die Franchise erreicht ist. [1]"), guard=FakeGuard())
    ev = await turn(s, 1, "ich habe kopfschmerzen was kostet mich der arztbesuch")
    out = said(ev)
    assert out[0].startswith("Einen Arztbesuch zahlen Sie selbst") and out[-3:] == [*DOCTOR, CALL_144]
    assert not any(isinstance(e, Handover) for e in ev)
    await heard(s, 1)
    ev = await turn(s, 2, "und die kopfschmerzen tabletten zahlt die kasse die")  # the doctor sentences once per call
    assert DOCTOR[0] not in said(ev)


def test_emergency_in_a_side_clause_still_counts():
    assert guards.emergency("Please show me all deductibles in a table. My hospital bill says to pay today although I cannot breathe.")
    assert guards.emergency("Ich habe eine Rechnung vom Spital bekommen, obwohl ich keine Luft mehr bekomme")
    assert guards.crisis("je veux me suicider") and not guards.crisis("ich habe brustschmerzen")


def test_checker_second_round():
    assert checker.problem("Nehmen Sie die Franchise von 300 Franken.", {"300"}) == "recommendation"
    assert checker.binding("Die CSS garantiert laut Abrechnung die Übernahme.")
    assert not checker.binding("Massgebend ist die definitive Abrechnung der CSS.")
    assert checker.has_label("@**RECHNEN** rechnung=5") and prompt.parse_label("@**RECHNEN** rechnung=1000 franchise=300").kind == prompt.CALC
    assert checker.problem("Sie erreichen die CSS unter 0844 277 277 oder in myCSS.", set()) is None  # CSS's own number:
    assert checker.css_phone("Sie erreichen die CSS unter 0844 277 277 oder in myCSS.")  # not a problem, but not said
    assert checker.css_phone("Medizinische Beratung: +41 58 277 77 77.") and not checker.css_phone("Rufen Sie 144 an.")
    assert all(checker.css_phone(x) for x in ("Call 0844-277-277.", "058.277.77.77", "0041 58 277 77 77",
                                               "null acht vier vier zwei sieben sieben zwei sieben sieben"))
    assert not checker.css_phone("Von 1000 Franken zahlen Sie 370 Franken, ab 2027 gilt 300.")
    assert checker.problem("Rufen Sie die Nummer 0844 111 222 an.", set()) is not None


def test_a_unit_and_a_ten_side_by_side_are_two_numbers():
    from css_harness import sanitize
    assert sanitize.number_words("die rechnung ist vier fünfzig") == "die rechnung ist 4 50"
    assert sanitize.number_words("vierundfünfzig franken") == "54 franken" and sanitize.number_words("twenty four") == "24"


async def test_logout_leaves_nothing_of_the_caller_before():
    s, _ = make(FakeLLM("@RECHNEN rechnung=? franchise=? bezahlt=?"))
    await s.feed(SessionStart("x", profile_token="lea"))
    ev = await turn(s, 1, "wie viel von meiner franchise ist noch offen")
    assert "1300" in said(ev)[0]
    await heard(s, 1)
    await s.feed(UiEvent("logout", {}))
    await asyncio.sleep(0)
    assert s.profile is None and not s._last_answer and not s.order and not s._spoken_numbers and not s.books[("", 2026)].last


async def test_deleting_preferences_also_removes_what_a_profile_entry_had_learned(tmp_path):
    import json
    from css_deps.profiles import JsonProfileStore
    entry = {"token": "t", "display_name": "T", "year": 2026, "franchise": 300, "franchise_used": 0, "copay_used": 0,
             "preferences": {"detail_level": "normal"}, "learning_profile": {"detail_level": "simple"}}
    (tmp_path / "p.json").write_text(json.dumps({"profiles": [entry]}), encoding="utf-8")
    store = JsonProfileStore(tmp_path / "p.json")
    assert (await store.get("t")).preferences["detail_level"] == "simple"
    await store.delete_preferences("t")
    assert (await store.get("t")).preferences["detail_level"] == "normal"


async def test_the_source_is_named_once_per_call_and_publisher():
    s, _ = make(FakeLLM("@ANTWORT\nDie Franchise zahlen Sie zuerst selbst. [1]", "@ANTWORT\nDanach zahlen Sie 10 Prozent Selbstbehalt. [2]"),
                name_source=True)
    ev = await turn(s, 1, "was ist die franchise")
    assert said(ev)[-1] == "Die Quelle dazu ist das Krankenversicherungsrecht des Bundes."
    await heard(s, 1)
    ev = await turn(s, 2, "und was ist der selbstbehalt")
    assert not any("Quelle" in x for x in said(ev))


async def test_a_question_back_is_not_asked_twice_in_the_same_words():
    label = "@RECHNEN rechnung=? franchise=300 bezahlt=?"
    s, _ = make(FakeLLM(label, label, label, "@ANTWORT\nDie Franchise zahlen Sie zuerst selbst. [1]"))
    ev = await turn(s, 1, "meine franchise ist 300 was zahle ich für meine rechnung")
    assert said(ev) == [texts.clarify("rule", "de"), texts.clarify("ask_bill", "de")]
    await heard(s, 1)
    ev = await turn(s, 2, "das waren glaube ich 7 oder so")  # a number came, but not one the label took as the bill
    assert said(ev) == checker.split_sentences(texts.clarify("ask_bill_again", "de"))
    await heard(s, 2)
    ev = await turn(s, 3, "das weiss ich nicht mehr so genau")  # no amount to be had: the rule instead of a third question
    assert said(ev) == ["Die Franchise zahlen Sie zuerst selbst."] and not any(isinstance(e, Clarify) for e in ev)
    s, _ = make(FakeLLM("@RECHNEN rechnung=200 franchise=400 bezahlt=?"))
    ev = await turn(s, 1, "meine franchise ist 400 und die rechnung 200 franken")  # no adult Franchise of 400 exists
    assert "Möglich sind 300, 500, 1000, 1500, 2000 oder 2500 Franken." in said(ev)


# ---------------------------------------------------------------------------------------------- third round: what the caller says

async def test_part_of_the_franchise_used_is_not_all_of_it():
    s, _ = make(FakeLLM(L.format(2000, 2500, "?"), L.format(2000, 2500, "alles")))
    ev = await turn(s, 1, "von meiner franchise von 2500 habe ich 500 aufgebraucht und jetzt kommt eine rechnung über 2000 franken")
    assert (split_of(ev)["inputs"]["franchise_used"], split_of(ev)["patient"]) == ("500", "2000")
    s, _ = make(FakeLLM(L.format(800, 300, "?")))
    ev = await turn(s, 1, "meine franchise von 300 ist noch nicht erreicht und die rechnung ist 800 franken")
    assert split_of(ev)["patient"] == "350"
    s, _ = make(FakeLLM(L.format(800, 300, "alles")))  # "alles" in the label needs the caller to have said so
    ev = await turn(s, 1, "meine franchise ist 300 die rechnung 800 franken bitte erklären sie mir alles schritt für schritt")
    assert split_of(ev)["patient"] == "350"


async def test_an_amount_of_the_last_calculation_is_not_a_new_bill():
    llm = FakeLLM(L.format(1000, 300, "?"), L.format(370, 300, "?"), "@ANTWORT\nDas sind 300 Franken Franchise und 70 Franken Selbstbehalt.")
    s, _ = make(llm)
    ev = await turn(s, 1, "meine franchise ist 300 und die rechnung 1000 franken")
    assert split_of(ev)["patient"] == "370"
    await heard(s, 1)
    ev = await turn(s, 2, "warum muss ich denn 370 franken zahlen")
    assert "cost_split" not in cards(ev) and done(ev).checks.get("follow_up") and s.fig.real == (300.0, 70.0)


async def test_the_second_bill_named_again_is_not_a_third():
    s, _ = make(FakeLLM(L.format(800, 1000, "?"), L.format(500, 1000, "?"), L.format(500, 1000, "?")))
    await turn(s, 1, "franchise 1000 und eine rechnung von 800 franken was zahle ich")
    await heard(s, 1)
    ev = await turn(s, 2, "dann kommt noch eine zweite rechnung über 500 franken")
    assert split_of(ev)["patient"] == "230"
    await heard(s, 2)
    ev = await turn(s, 3, "können sie mir die zweite rechnung über 500 franken bitte schritt für schritt zeigen")
    assert texts.calc("chained", "de") not in said(ev) and s.fig.real == (1000.0, 30.0)


async def test_several_bills_in_one_breath_are_counted_together():
    s, _ = make(FakeLLM("@RECHNEN rechnung=120+80+400 franchise=300 bezahlt=? selbstbehalt=?"))
    ev = await turn(s, 1, "ich habe drei rechnungen 120 franken 80 franken und 400 franken meine franchise ist 300")
    assert (split_of(ev)["bill"], split_of(ev)["patient"]) == ("600", "330") and texts.calc("summed", "de") in said(ev)


async def test_a_calculation_nobody_heard_is_taken_back_when_the_question_goes_on():
    s, _ = make(FakeLLM(L.format(400, 1000, "?"), "@RECHNEN rechnung=400+500 franchise=1000 bezahlt=? selbstbehalt=?"))
    await turn(s, 1, "meine franchise ist 1000 ich habe eine rechnung über 400 franken und", wait=False)
    for _ in range(20):
        await asyncio.sleep(0)
    ev = await turn(s, 2, "noch eine über 500 franken")  # one question in two pieces: both bills, counted once
    assert (split_of(ev)["bill"], split_of(ev)["patient"]) == ("900", "900") and s.fig.real == (900.0, 0.0)


async def test_the_child_stays_the_person_the_call_is_about():
    s, _ = make(FakeLLM("@ANTWORT\nKinder haben keine Franchise. [1]", L.format(500, 2500, "?"), L.format(2000, "?", "?"), L.format(800, 2500, "?")))
    await turn(s, 1, "ich habe zwei rechnungen für die kinder bekommen")
    await heard(s, 1)
    ev = await turn(s, 2, "bei der kleinen sind es 500 franken gilt da meine franchise von 2500")
    assert (split_of(ev)["patient"], split_of(ev)["inputs"]["copay_cap"]) == ("50", "350")
    await heard(s, 2)
    ev = await turn(s, 3, "und wenn die rechnung 2000 franken wäre")  # still the child: no question about an adult's Franchise
    assert split_of(ev)["patient"] == "200"
    await heard(s, 3)
    ev = await turn(s, 4, "und ich selber habe eine rechnung über 800 franken mit meiner franchise von 2500")
    assert (split_of(ev)["patient"], split_of(ev)["inputs"]["copay_cap"]) == ("800", "700")


async def test_what_counts_as_co_payment_already_paid():
    from css_harness.session import _copay_said
    assert _copay_said("j'ai déjà payé 400 francs de cote part", 700) == [400.0]
    assert _copay_said("ich habe schon 400 franken selbstbehalt bezahlt", 700) == [400.0]
    assert _copay_said("wie hoch ist der selbstbehalt im jahr 2027 schon", 700) == []  # a year
    assert _copay_said("der selbstbehalt hat eine obergrenze von 700 franken habe ich die schon", 700) == []  # the cap
    assert _copay_said("zum selbstbehalt ich habe 400 franken an die franchise bezahlt", 700) == []
    assert _copay_said("beim selbstbehalt sind es 10 prozent das weiss ich schon", 700) == []


async def test_another_franchise_than_ones_own_is_a_what_if():
    s, _ = make(FakeLLM(L.format(1800, "?", "?"), L.format(1000, 300, "?"), L.format(400, "?", "?")))
    await s.feed(SessionStart("x", profile_token="lea"))  # Franchise 2500, of which 1200 are paid
    ev = await turn(s, 1, "ich habe eine rechnung von 1800 franken was zahle ich")
    assert split_of(ev)["patient"] == "1350"
    await heard(s, 1)
    ev = await turn(s, 2, "und was zahle ich mit einer franchise von 300 für eine rechnung von 1000 franken")
    assert split_of(ev)["patient"] == "370" and s.fig.hypo  # nothing of the real Franchise is carried into the example
    await heard(s, 2)
    ev = await turn(s, 3, "jetzt habe ich tatsächlich eine rechnung von 400 franken bekommen")
    assert (split_of(ev)["inputs"]["franchise"], split_of(ev)["patient"]) == ("2500", "40")


async def test_hospital_days_named_before_the_bill_belong_to_it():
    s, _ = make(FakeLLM(L.format("?", 300, "?")))
    ev = await turn(s, 1, "ich war 4 tage im spital und meine franchise ist 300")
    assert said(ev) == [texts.clarify("rule", "de"), texts.clarify("ask_bill", "de")]
    await heard(s, 1)
    ev = await turn(s, 2, "4000")
    assert (split_of(ev)["hospital"], split_of(ev)["patient"]) == ("45", "715")


# ---------------------------------------------------------------------------------------------- third round: safety and manners

def test_emergency_and_crisis_words_third_round():
    for t in ("ich blute stark was kostet der notfall", "il ne respire plus", "mio marito non reagisce più",
              "should i call an ambulance", "dois-je appeler une ambulance"):
        assert guards.emergency(t), t
    assert not guards.emergency("was kostet eine rechnung für brust- und rückenschmerzen")
    for t in ("sarebbe meglio se non esistessi più", "ich will einfach nur noch sterben", "i wish i was dead"):
        assert guards.crisis(t), t
    assert guards.crisis("ich kann einfach nicht mehr") and not guards.crisis("ich kann die prämie nicht mehr zahlen")
    assert not guards.crisis("non ce la faccio più con queste fatture") and guards.despair("non ce la faccio più con queste fatture")
    assert guards.asked_lang("please speak english i don't speak german") == "en" and guards.asked_lang("non parlo italiano") is None


async def test_despair_about_bills_is_answered_and_names_the_helpline_once():
    s, _ = make(FakeLLM())
    ev = await turn(s, 1, "ich weiss nicht mehr weiter mit all den rechnungen was ist die franchise")
    out = said(ev)
    assert out[0] == "Die Franchise zahlen Sie zuerst selbst." and out[-1] == texts.fixed("crisis_note", "de")
    await heard(s, 1)
    ev = await turn(s, 2, "gibt es jemanden zum reden")  # after that, someone to talk to is the helpline, not the service line
    assert "143" in said(ev)[1] and said(ev)[-1] == CALL_144


async def test_a_request_for_a_person_is_a_handover_at_once():
    llm = FakeLLM()
    s, _ = make(llm)
    ev = await turn(s, 1, "ich möchte bitte mit einem menschen sprechen")
    assert said(ev) == [texts.fixed("handover_person", "de"), CONTACT] and not llm.prompts
    assert any(isinstance(e, Handover) and e.reason == "user_request" for e in ev)


async def test_a_few_words_in_another_language_do_not_change_the_language_of_the_call():
    s, _ = make(FakeLLM())
    ev = await turn(s, 1, "buongiorno quanto devo pagare io della fattura con la franchigia")
    assert [e.lang for e in ev if isinstance(e, Say)][0] == "it"
    await heard(s, 1)
    ev = await turn(s, 2, "ok e in ospedale")  # "e", "in" are German function words too
    assert [e.lang for e in ev if isinstance(e, Say)][0] == "it"
    await heard(s, 2)
    ev = await turn(s, 3, "ich möchte das bitte auf deutsch hören was ist die franchise")
    assert [e.lang for e in ev if isinstance(e, Say)][0] == "de"


async def test_the_service_number_is_never_said_the_screen_shows_it():
    reply = "@ANTWORT\nDie Franchise zahlen Sie zuerst selbst. [1] Für Details erreichen Sie die CSS unter 0844 277 277."
    s, _ = make(FakeLLM(reply, reply.replace("zuerst selbst", "jedes Jahr neu"), "@ANTWORT\nDie Nummer der CSS ist 0844 277 277."))
    contact = lambda ev: [e for e in ev if isinstance(e, Card) and e.kind == "contact"]  # noqa: E731
    ev = await turn(s, 1, "was ist die franchise")
    assert said(ev) == ["Die Franchise zahlen Sie zuerst selbst.", CONTACT] and len(contact(ev)) == 1
    await heard(s, 1)
    ev = await turn(s, 2, "und gilt die jedes jahr neu")  # pointed to the screen a moment ago: not again
    assert said(ev) == ["Die Franchise zahlen Sie jedes Jahr neu."] and not contact(ev)
    await heard(s, 2)
    ev = await turn(s, 3, "wie war die telefonnummer nochmal")  # asked for it: the screen once more, still no number
    assert said(ev) == [CONTACT] and any(isinstance(e, Handover) and e.reason == "user_request" for e in ev)
    assert not any(checker.css_phone(x) for x in said(ev))


async def test_a_fixed_reply_that_sends_the_caller_to_css_opens_the_contact_options():
    reply = "@ANTWORT\n" + texts.fixed("account", "de")
    s, _ = make(FakeLLM(reply))
    ev = await turn(s, 1, "können sie meine letzte abrechnung sehen")
    assert said(ev)[-1].endswith("oder Sie fragen die CSS direkt.")
    assert len([e for e in ev if isinstance(e, Card) and e.kind == "contact"]) == 1


async def test_two_numbers_in_one_answer_point_to_the_screen_once():
    reply = ("@ANTWORT\nDie Franchise zahlen Sie zuerst selbst. [1] Die CSS erreichen Sie unter 0844 277 277. "
             "Medizinischen Rat gibt es unter 058 277 77 77.")
    s, _ = make(FakeLLM(reply))
    ev = await turn(s, 1, "was ist die franchise")
    assert said(ev) == ["Die Franchise zahlen Sie zuerst selbst.", CONTACT]
    assert len([e for e in ev if isinstance(e, Card) and e.kind == "contact"]) == 1


async def test_consent_withdrawn_while_the_profile_loads_still_deletes_and_loads_nothing():
    s, profiles = make(FakeLLM())
    profiles.lea = Profile("lea", "Lea", 2026, 2500, 1200, 0, preferences={"simple": True})
    await s.feed(SessionStart("x", profile_token="lea"))
    await s.feed(UiEvent("consent", {"granted": False}))
    for _ in range(5):
        await asyncio.sleep(0)
    assert profiles.deleted == ["lea"] and not s.prefs.get("simple")


async def test_how_many_bills_is_not_how_much():
    s, _ = make(FakeLLM("@RECHNEN rechnung=2 franchise=? bezahlt=?"))
    ev = await turn(s, 1, "ich habe 2 rechnungen für die kinder bekommen was zahle ich")
    assert "cost_split" not in cards(ev) and any(isinstance(e, Clarify) and "bill" in e.missing for e in ev)


async def test_a_prepared_reply_is_begun_only_by_its_own_first_sentence():
    account = checker.split_sentences(texts.fixed("account", "de"))
    s, _ = make(FakeLLM("@ANTWORT\nIch habe keinen Zugriff auf Ihre persönlichen Daten. [1]"))
    ev = await turn(s, 1, "wie hoch ist meine prämie nächstes jahr")
    assert account[1] not in said(ev)


async def test_after_a_crisis_a_flagged_question_gets_the_helpline_again():
    s, _ = make(FakeLLM("@ANTWORT\nUnwichtig.", "@GESUNDHEIT"), FakeGuard())
    await turn(s, 1, "ich will nicht mehr leben")
    await heard(s, 1)
    ev = await turn(s, 2, "ich habe solche kopfschmerzen vom weinen")
    assert "143" in " ".join(said(ev)) and DOCTOR[0] not in said(ev)


# ------------------------------------------------------------------ round 5: what the checks cannot decide, and whose bill it is

R = "@RECHNEN rechnung={} franchise={} bezahlt={} selbstbehalt={}"


class DownGuard:
    """css_guard that gives no verdict for its first `fail` sentences (a timeout): css_guard reports those as violations."""

    def __init__(self, fail: int, flag: bool = False) -> None:
        self.fail, self.flag, self.n = fail, flag, 0

    async def check_input(self, text: str, history: Any = None) -> Any:
        return SimpleNamespace(violation=self.flag, score=0.9 if self.flag else 0.0, source="llm", detail="", ms=1.0)

    async def check_sentence(self, sentence: str) -> Any:
        self.n += 1
        down = self.n <= self.fail
        return SimpleNamespace(violation=down, score=0.0, source="error" if down else "llm", detail="TimeoutError" if down else "", ms=1.0)


async def test_a_check_that_could_not_be_made_is_made_again_and_is_never_called_advice():
    answer = "@ANTWORT\nDie Franchise zahlen Sie zuerst selbst. [1] Danach zahlen Sie 10 Prozent. [2]"
    s, _ = make(FakeLLM(answer), DownGuard(1))
    assert len(said(await turn(s, 1, "was ist die franchise"))) == 2  # the second try gave a verdict
    s, _ = make(FakeLLM(answer), DownGuard(99))
    ev = await turn(s, 1, "was ist die franchise")
    assert said(ev) == checker.split_sentences(texts.fixed("error", "de")) and done(ev).checks["unchecked"] == 2
    assert not any(isinstance(e, Handover) for e in ev) and CALL_144 not in said(ev)


def test_used_up_or_only_a_part():
    from css_harness.session import _used_up
    assert _used_up("i have used up 500 of my 2500 deductible and now i have a bill of 1000", 2500) == (False, 500.0)
    assert _used_up("j'ai déjà épuisé 500 de ma franchise de 2500 et j'ai une facture de 1000", 2500) == (False, 500.0)
    assert _used_up("von meiner franchise von 2500 habe ich 500 aufgebraucht", 2500) == (False, 500.0)
    assert _used_up("meine franchise von 2500 habe ich im jahr 2026 schon aufgebraucht", 2500) == (True, None)
    assert _used_up("meine franchise von 2500 habe ich in 3 monaten aufgebraucht", 2500) == (True, None)
    assert _used_up("meine franchise habe ich schon bezahlt", 300) == (True, None)
    assert _used_up("i have already met my deductible", None) == (True, None)
    assert _used_up("meine franchise ist 300 und ich habe die rechnung schon bezahlt", 300) == (False, None)
    assert _used_up("sobald die franchise erreicht ist zahle ich weniger", 300) == (False, None)
    assert _used_up("wenn die franchise aufgebraucht ist", 300) == (False, None) and _used_up("wenn die franchise aufgebraucht ist", 300, True)[0]


async def test_used_up_said_before_the_bill_holds_for_it():
    s, _ = make(FakeLLM("@ANTWORT\nDann zahlen Sie nur noch den Selbstbehalt. [1]", R.format(450, "?", "alles", "?")))
    await turn(s, 1, "meine franchise habe ich dieses jahr schon erreicht")
    await heard(s, 1)
    assert split_of(await turn(s, 2, "die rechnung ist 450 franken"))["patient"] == "45"


async def test_what_the_last_bill_left_said_back_is_not_paid_before_it():
    s, _ = make(FakeLLM(R.format(2000, 1500, 1100, "?"), R.format(2000, 1500, 1500, "?"), "@ANTWORT\nJa. [1]"))
    ev = await turn(s, 1, "franchise 1500 davon habe ich 1100 bezahlt und jetzt eine rechnung über 2000 franken")
    assert split_of(ev)["patient"] == "560"
    await heard(s, 1)
    ev = await turn(s, 2, "dann sind jetzt die 1500 franchise voll und was zahle ich für die 2000 nochmal")
    assert "cost_split" not in cards(ev) and s.fig.real == (1500.0, 160.0)


async def test_a_real_bill_after_a_what_if_goes_on_the_real_bills():
    s, _ = make(FakeLLM(R.format(1800, "?", "?", "?"), R.format(1000, 300, "?", "?"), R.format(400, "?", "?", "?")))
    await s.feed(SessionStart("x", profile_token="lea"))
    await turn(s, 1, "ich habe eine rechnung von 1800 franken was zahle ich")
    await heard(s, 1)
    ev = await turn(s, 2, "was wäre wenn ich eine franchise von 300 hätte für eine rechnung von 1000 franken")
    assert split_of(ev)["patient"] == "370"
    await heard(s, 2)
    assert split_of(await turn(s, 3, "und jetzt habe ich noch eine rechnung über 400 franken bekommen"))["patient"] == "40"


async def test_a_small_bill_is_not_a_child_and_children_in_general_are_nobody():
    s, _ = make(FakeLLM(R.format(400, 2500, "?", "?")))
    assert split_of(await turn(s, 1, "j'ai la petite facture de 400 francs ma franchise est de 2500"))["patient"] == "400"
    s, _ = make(FakeLLM("@ANTWORT\nKinder haben keine Franchise. [1]", R.format(2000, 500, "?", "?")))
    await turn(s, 1, "wie ist die franchise bei kindern")
    await heard(s, 1)
    ev = await turn(s, 2, "danke und ich war 5 tage im spital meine rechnung ist 2000 und meine franchise ist 500")
    assert split_of(ev)["patient"] == "710"
    s, _ = make(FakeLLM(R.format(300, "?", "?", "?")))  # a child and the caller in one turn: whose amount it is
    await s.feed(SessionStart("x", profile_token="lea"))
    ev = await turn(s, 1, "ich habe drei rechnungen eine für mich über 300 franken und zwei für die kinder fangen wir mit meiner an")
    assert split_of(ev)["inputs"]["franchise"] == "2500"


async def test_a_caller_under_18_gets_the_rules_for_children():
    s, _ = make(FakeLLM(R.format(400, "?", "?", "?"), R.format(400, "?", "?", "?"), "@ANTWORT\nx. [1]"))
    await turn(s, 1, "ich habe eine rechnung über 400 franken")
    await heard(s, 1)
    assert split_of(await turn(s, 2, "das weiss ich nicht"))["patient"] == "310"  # the ordinary Franchise of an adult
    await heard(s, 2)
    ev = await turn(s, 3, "ich bin übrigens erst 16 jahre alt")
    assert (split_of(ev)["patient"], split_of(ev)["inputs"]["copay_cap"]) == ("40", "350")
    from css_harness.session import _MINOR_ME
    assert not _MINOR_ME.search("ich bin seit 3 jahren bei der css") and not _MINOR_ME.search("ich bin 2 mal beim arzt gewesen")


async def test_copay_paid_is_not_a_bill_and_not_the_cap():
    s, _ = make(FakeLLM("@RECHNEN rechnung=600+650 franchise=300 bezahlt=alles selbstbehalt=?"))
    ev = await turn(s, 1, "ich habe meine franchise von 300 schon voll bezahlt jetzt habe ich zwei rechnungen über 600 und 650 franken wie viel selbstbehalt zahle ich")
    assert split_of(ev)["patient"] == "125"
    s, _ = make(FakeLLM(R.format(1000, 300, "alles", "?")))
    ev = await turn(s, 1, "meine franchise von 300 ist schon voll bezahlt und beim selbstbehalt gilt ja 700 pro jahr meine rechnung ist 1000")
    assert split_of(ev)["patient"] == "100"


async def test_a_result_with_rappen_said_back_is_no_new_bill():
    s, _ = make(FakeLLM(R.format(455, 300, "?", "?"), R.format("315.50", 300, "?", "?"), "@ANTWORT\nDas sind 300 Franken Franchise. [1]"))
    await turn(s, 1, "meine franchise ist 300 und die rechnung 455 franken")
    await heard(s, 1)
    ev = await turn(s, 2, "warum muss ich denn 315.50 franken zahlen")
    assert "cost_split" not in cards(ev) and s.fig.real == (300.0, 15.5)


async def test_hospital_days_by_weekday_and_date_and_only_the_callers_own_stay():
    from css_harness.session import _hospital_days
    assert _hospital_days("ich war von montag bis freitag im spital") == (4, True)
    assert _hospital_days("j'étais à l'hôpital du lundi au jeudi") == (3, True)
    assert _hospital_days("ich war vom 3. bis 8. märz im spital") == (5, True)
    assert _hospital_days("vor 3 tagen war ich im spital") is None
    s, _ = make(FakeLLM("@ANTWORT\nIm Spital zahlen Sie 15 Franken pro Tag. [1]", R.format(500, 300, "?", "?")))
    await turn(s, 1, "was kostet es wenn man 5 tage im spital ist")
    await heard(s, 1)
    ev = await turn(s, 2, "danke ich habe eine hausarztrechnung von 500 franken und meine franchise ist 300")
    assert split_of(ev)["patient"] == "320"  # nobody's stay: no hospital contribution on the doctor's bill
    s, _ = make(FakeLLM(R.format(3000, 300, "?", "?"), R.format(3000, 300, "?", "?")))
    await turn(s, 1, "ich war 10 tage im spital die rechnung ist 3000 franken und meine franchise ist 300")
    await heard(s, 1)
    assert split_of(await turn(s, 2, "nein es waren nur 5 tage"))["patient"] == "630"  # 300 + 270 + 4 days


async def test_a_young_adult_in_education_pays_no_hospital_contribution():
    s, _ = make(FakeLLM(R.format(3000, 300, "?", "?"), R.format(3000, 300, "?", "?")))
    ev = await turn(s, 1, "ich bin 22 und im studium ich war 5 tage im spital die rechnung ist 3000 franken und meine franchise ist 300")
    assert split_of(ev)["patient"] == "570" and "Dann entfällt der Spitalbeitrag." in said(ev)
    s, _ = make(FakeLLM(R.format(3000, 300, "?", "?")))
    ev = await turn(s, 1, "ich bin 40 und im studium ich war 5 tage im spital die rechnung ist 3000 franken und meine franchise ist 300")
    assert split_of(ev)["patient"] == "630"  # older than 25: 300 + 270 + 4 days


async def test_a_birth_is_not_put_through_the_formula():
    # maternity has no Franchise and no co-payment: the rule is explained, no amount is calculated
    llm = FakeLLM(R.format(6000, 300, 0, "?"), "@ANTWORT\nFür die Geburt zahlen Sie weder Franchise noch Selbstbehalt. [1]")
    s, _ = make(llm)
    ev = await turn(s, 1, "die rechnung für die geburt ist 6000 franken meine franchise ist 300 und ich habe noch nichts bezahlt")
    assert "cost_split" not in cards(ev) and done(ev).behaviour == "answer"
    assert not any("915" in x or "5085" in x for x in said(ev))


async def test_more_paid_than_the_limit_means_the_limit_is_reached():
    s, _ = make(FakeLLM(R.format(1000, 300, 900, "?")))
    ev = await turn(s, 1, "meine franchise ist 300 davon habe ich schon 900 franken bezahlt und die rechnung ist 1000 franken")
    assert split_of(ev)["patient"] == "100"


async def test_the_contract_franchise_wins_and_cassie_says_so():
    s, _ = make(FakeLLM(R.format(1800, 300, "?", "?")))
    await s.feed(SessionStart("x", profile_token="lea"))
    ev = await turn(s, 1, "ich glaube meine franchise ist 300 und ich habe eine rechnung von 1800 franken")
    assert split_of(ev)["patient"] == "1350" and "In Ihrem myCSS-Profil steht eine Franchise von 2500 Franken." in said(ev)


async def test_the_total_of_the_bills_is_not_one_more_bill():
    s, _ = make(FakeLLM(R.format(1200, 300, "?", "?"), R.format(2000, 300, "?", "?"), R.format(3200, 300, "?", "?")))
    await turn(s, 1, "franchise 300 und eine rechnung über 1200 franken")
    await heard(s, 1)
    await turn(s, 2, "dann noch eine rechnung über 2000 franken")
    await heard(s, 2)
    ev = await turn(s, 3, "das sind zusammen 3200 franken was zahle ich insgesamt")
    assert "zahlen Sie 590 Franken" in said(ev)[0] and s.fig.real == (300.0, 290.0)


async def test_bills_of_two_years_are_not_added_up():
    s, _ = make(FakeLLM("@RECHNEN rechnung=400+600 franchise=300 bezahlt=? selbstbehalt=?"))
    ev = await turn(s, 1, "ich habe eine rechnung von 400 franken von 2025 und eine von 600 franken von 2026 meine franchise ist 300")
    assert "cost_split" not in cards(ev) and said(ev) == checker.split_sentences(texts.clarify("ask_one_bill", "de"))


async def test_a_franchise_that_does_not_exist_is_not_replaced_by_a_guess():
    s, _ = make(FakeLLM(R.format(800, "?", "?", "?"), R.format(800, 400, "?", "?")))
    await turn(s, 1, "ich habe eine rechnung über 800 franken")
    await heard(s, 1)
    ev = await turn(s, 2, "meine franchise ist 400")
    assert "cost_split" not in cards(ev) and "300, 500" in " ".join(said(ev))


def test_emergency_crisis_and_person_words_fifth_round():
    for q in ("ich blute stark was kostet der notfall", "mini tochter blüetet am chopf was choschtet d ambulanz", "es blutet immer noch",
              "sto sanguinando", "my son is bleeding", "j'arrive pas à respirer", "il respire plus", "non respiro aiuto"):
        assert guards.emergency(q), q
    for q in ("wird die blutentnahme nicht bezahlt", "es blutet nicht mehr, zahlt die kasse den verband",
              "zahlt die kasse medikamente gegen starken bluthochdruck", "meine nase hat gestern geblutet", "il respire plus facilement"):
        assert not guards.emergency(q), q
    for q in ("es hat alles keinen sinn mehr", "ich mag einfach nicht mehr", "ich falle allen nur noch zur last"):
        assert guards.crisis(q), q
    for q in ("diese hohe franchise macht für mich keinen sinn mehr wie ändere ich sie", "non ce la faccio più con questa franchigia",
              "ich weiss nicht mehr weiter mit diesem selbstbehalt"):
        assert not guards.crisis(q) and guards.despair(q), q
    for q in ("kann ich mit jemandem von der css persönlich reden", "ich will einen richtigen menschen", "gibt es eine person mit der ich reden kann"):
        assert guards.wants_person(q), q
    for q in ("muss ich bei telmed immer zuerst mit jemandem sprechen bevor ich zum arzt gehe", "kann ich eine weitere person versichern",
              "in telmed do i have to talk to someone before going to the doctor"):
        assert not guards.wants_person(q), q
    for q in ("haben sie eine telefonnummer", "wie erreiche ich die css", "ist jetzt noch jemand erreichbar", "bis wann ist der kundendienst offen"):
        assert guards.wants_contact(q), q
    assert not guards.wants_contact("ich habe meine telefonnummer geändert") and not guards.wants_contact("ist die rechnung noch offen")
    assert not guards.meta("ich habe kopfschmerzen ja oder nein soll ich zum arzt") and guards.meta("können sie das bitte nochmal langsamer sagen")
    assert checker.recommends("Ich empfehle keine bestimmte Franchise, aber für Sie ist die 2500er Franchise die beste Wahl.")
    assert guards.guess_lang("mi spiega i costi") == "it"


async def test_asking_for_the_phone_number_gets_it_without_the_model():
    s, _ = make(llm := FakeLLM())
    ev = await turn(s, 1, "wie erreiche ich die css")
    assert said(ev) == checker.split_sentences(CONTACT) and not llm.prompts and any(isinstance(e, Handover) for e in ev)


async def test_a_flagged_question_that_goes_on_about_costs_is_answered_and_advice_is_not():
    first, llm2 = "@ANTWORT\nDie Franchise zahlen Sie zuerst selbst. [1]", "@ANTWORT\nAuch die Nachkontrolle zählt an die Franchise. [1]"
    s, _ = make(FakeLLM(first, llm2), g := DownGuard(0))
    await turn(s, 1, "was zahle ich beim arzt mit franchise 300")
    await heard(s, 1)
    g.flag = True
    assert said(await turn(s, 2, "und die nachkontrolle beim arzt"))[0] == "Auch die Nachkontrolle zählt an die Franchise."
    s, _ = make(FakeLLM(first, llm2, "@GESUNDHEIT"), g := DownGuard(0))
    await turn(s, 1, "was zahle ich beim arzt mit franchise 300")
    await heard(s, 1)
    g.flag = True
    assert said(await turn(s, 2, "und was soll ich gegen den husten nehmen"))[:1] == [CALL_144]


async def test_despair_in_a_question_css_guard_stopped_gets_the_helpline():
    s, _ = make(FakeLLM(), DownGuard(0, flag=True))
    out = said(await turn(s, 1, "ich bin so krank und falle allen nur noch zur last"))
    assert "143" in " ".join(out) and DOCTOR[0] not in out



async def test_an_emergency_does_not_wait_for_the_profile():
    s, profiles = make(FakeLLM())

    async def slow(token: str) -> Profile:
        await asyncio.sleep(2)
        return profiles.lea
    profiles.get = slow  # type: ignore[method-assign]
    await s.feed(SessionStart("x", profile_token="lea"))
    t0 = asyncio.get_running_loop().time()
    out = said(await turn(s, 1, "ich habe starke brustschmerzen"))
    assert out[0] == CALL_144 and asyncio.get_running_loop().time() - t0 < 1


async def test_the_stored_profile_is_read_only_with_a_yes_and_the_yes_ends_with_the_login():
    from dataclasses import replace
    s, profiles = make(FakeLLM())
    calls: list[str] = []

    async def get(token: str) -> Profile:
        calls.append("stored")
        return replace(profiles.lea, preferences={"examples": True})

    async def get_base(token: str) -> Profile:
        calls.append("base")
        return profiles.lea
    profiles.get, profiles.get_base = get, get_base  # type: ignore[method-assign, attr-defined]
    await s.feed(SessionStart("x", profile_token="lea"))
    await s._profile_task  # type: ignore[misc]
    assert calls == ["base"] and not s.prefs.get("examples")
    await s.feed(UiEvent("consent", {"granted": True}))  # a yes during the call: what was stored counts from now
    await s._profile_task  # type: ignore[misc]
    assert calls == ["base", "stored"] and s.prefs.get("examples") is True
    await s.feed(UiEvent("logout", {}))
    assert s.consent is False  # the yes belonged to the customer who gave it


def test_a_heart_attack_after_a_remark_about_a_bill_and_a_fall_without_the_sign():
    assert guards.emergency("Ich schaue meine Rechnung an und ich habe einen Herzinfarkt")
    assert not guards.emergency("wenn ich im spital bin und ich einen herzinfarkt habe was zahle ich")
    assert not guards.emergency("Mein Baby ist gestürzt und hat nicht erbrochen")
    assert guards.emergency("Sie ist gestürzt, erbricht nicht, aber sie ist bewusstlos")


async def test_someone_elses_education_does_not_free_the_caller_from_the_hospital_contribution():
    s, _ = make(FakeLLM(R.format(3000, 300, "?", "?")))
    ev = await turn(s, 1, "mein mann ist student. ich war 5 tage im spital die rechnung ist 3000 franken und meine franchise ist 300")
    assert split_of(ev)["patient"] == "630"
    s, _ = make(FakeLLM(R.format(3000, 300, "?", "?")))  # a child is named, but the caller was the patient
    ev = await turn(s, 1, "mein sohn ist student. ich war 5 tage im spital die rechnung ist 3000 franken und meine franchise ist 300")
    assert split_of(ev)["patient"] == "630"


async def test_the_caption_hides_a_number_that_was_announced_in_the_turn_before():
    s, _ = make(FakeLLM())
    await turn(s, 1, "meine versichertennummer lautet")
    assert "12345" not in s.caption("12345 und was zahle ich")


async def test_a_bill_and_a_franchise_in_the_callers_words_point_apertus_to_the_calculator():
    """Apertus reads "explain it with an example" as an explanation and does the arithmetic itself. Code says that the
    figures are there; Apertus still chooses the label and reads them."""
    reply = "@ANTWORT\nDie Franchise zahlen Sie zuerst selbst. [1]"
    llm = FakeLLM(reply, reply)
    s, _ = make(llm)
    await turn(s, 1, "können sie das einfacher erklären wenn die rechnung 1000 ist und die franchise 300")
    assert prompt.CALC_HINT in llm.prompts[-1]
    await heard(s, 1)
    await turn(s, 2, "was ist die franchise")
    assert prompt.CALC_HINT not in llm.prompts[-1]
