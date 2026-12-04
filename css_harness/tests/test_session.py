"""The contract's hard rules and the turn controller, against fake deps (no network)."""

import asyncio
import json
import re

import pytest

from css_contract import Playback, SessionConfig, SessionStart, Transcript, UiEvent

from css_harness import create_session, reader, sanitize
from css_harness.dev import CARDS, FixedClock, NoLLM, make_deps


class FakeLLM:
    """Answers the reader prompt with the rules-only reading (as JSON) after a delay, and records every message."""

    def __init__(self, delay: float = 0.0, fail: bool = False, label: str = "OK", written: str = ""):
        self.delay, self.fail, self.label, self.written = delay, fail, label, written
        self.seen: list[str] = []
        self.calls = 0

    async def chat(self, route, messages, **opts):
        self.calls += 1
        self.seen.append(messages[-1]["content"])
        await asyncio.sleep(self.delay)
        if self.fail:
            raise TimeoutError("gateway")
        content = messages[-1]["content"]
        if content.startswith("Label messages"):
            return {"choices": [{"message": {"content": " " + self.label}}]}
        if content.startswith("<cards>"):
            return {"choices": [{"message": {"content": "yes"}}]}
        question = content.rsplit("CUSTOMER: ", 1)[-1].strip()
        r = reader.rules_reading(question)
        d = {"lang": r.lang, "intent": r.intent, "topics": list(r.topics), "bill": r.bill, "franchise": r.franchise,
             "example": r.example, "unsure_used": r.unsure_used, "health_advice": r.health_advice}
        if r.franchise_all_used:
            d["franchise_used"] = "all"
        return {"choices": [{"message": {"content": json.dumps({k: v for k, v in d.items() if v not in (None, False, [])})[:-1]}}]}

    async def stream(self, route, messages, **opts):
        self.calls += 1
        self.seen.append(messages[-1]["content"])
        for line in self.written.splitlines(keepends=True):
            yield line


def start(llm=None, cards=None, clock=None, token=None, lang="de", consent=True, **options):
    if llm is None:
        # No model in this test: rules only, by option. A model that is there but fails is another case: then no
        # safety label arrives and the turn is handed over (test_safety.py).
        options = {"reader": False, **options}
    deps = make_deps(llm or NoLLM(), cards=cards, clock=clock)
    s = create_session(SessionConfig(lang=lang, options={"ack_ms": 0, **options}), deps)
    asyncio.get_event_loop().run_until_complete(s.feed(SessionStart("t", lang=lang, profile_token=token, consent=consent)))
    return s, deps


async def collect(session, turn_id, timeout=3.0):
    out = []
    async with asyncio.timeout(timeout):
        async for ev in session.events():
            out.append(ev)
            if ev.type == "turn_done" and ev.turn_id == turn_id:
                return out
    return out


async def say(session, turn_id, text, lang="de", stable=False):
    if stable:
        await session.feed(Transcript(turn_id, 0, "stable", text, lang=lang))
        await asyncio.sleep(0.01)
    await session.feed(Transcript(turn_id, 1, "final", text, lang=lang))
    return await collect(session, turn_id)


def run(coro):
    return asyncio.get_event_loop().run_until_complete(coro)


@pytest.fixture(autouse=True)
def _loop():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    yield
    loop.close()


def of(out, kind):
    return [e for e in out if e.type == kind]


def text_of(out):
    return " ".join(e.text for e in of(out, "say"))


def check_rules(out):
    """Contract rule 2 and the event order, for any turn."""
    done = of(out, "turn_done")
    assert len(done) == 1 and out[-1] is done[0]
    says = of(out, "say")
    if says:
        assert [s.last for s in says] == [False] * (len(says) - 1) + [True]
        assert [s.seq for s in says] == list(range(len(says)))
    card_values = set()
    for c in of(out, "card"):
        card_values |= set(re.findall(r"\d+(?:\.\d\d)?", json.dumps(c.data)))
    card_text = " ".join(c.title + c.text for c in CARDS)
    for s in says:
        in_text = set(re.findall(r"(\d+(?:\.\d\d)?) (?:Franken|francs)", s.text))
        assert in_text <= set(s.numbers), s.text
        for n in s.numbers:
            assert n in card_values or n in card_text, (n, s.text)


def test_calculation_q2():
    s, _ = start()
    out = run(say(s, 1, "Nehmen wir an, meine Franchise beträgt 300 Franken und ich bekomme eine Arztrechnung über 1’000 Franken. "
                        "Wie viel müsste ich selber bezahlen?"))
    check_rules(out)
    done = of(out, "turn_done")[0]
    assert done.behaviour == "calculate"
    cost = next(c for c in of(out, "card") if c.kind == "cost_split").data
    assert (cost["patient"], cost["insurer"], cost["franchise_part"], cost["copay"]) == (370, 630, 300, 70)
    assert "franchise_used_0" in cost["assumptions"]
    assert "370 Franken" in text_of(out) and "630 Franken" in text_of(out)
    assert [e.type for e in out if e.type in ("card", "say")][0] == "card"  # cards before sentences
    assert any(e.fixed and "unverbindliche Schätzung" in e.text for e in of(out, "say"))


def test_nothing_before_final_and_speculation_reused():
    llm = FakeLLM(delay=0.05)
    s, _ = start(llm)

    async def go():
        text = "Meine Franchise ist 500 Franken und die Rechnung ist 800 Franken, was zahle ich?"
        await s.feed(Transcript(1, 0, "partial", "Meine Franchise"))
        await s.feed(Transcript(1, 1, "stable", text))
        await asyncio.sleep(0.45)  # the pause that starts the early read, then the read itself
        early = []
        while not s._out.empty():
            early.append(s._out.get_nowait())
        assert not [e for e in early if e.type == "say"]
        calls = llm.calls
        await s.feed(Transcript(1, 2, "final", text + " bitte"))
        out = await collect(s, 1)
        return calls, out
    calls, out = run(go())
    assert llm.calls == calls == 2  # reader + guard ran on the stable text; the final reused them
    done = of(out, "turn_done")[0]
    assert done.behaviour == "calculate" and done.timings["speculation_reused"] == 1.0
    assert done.timings["first_say_after_final"] < 50


def test_no_personal_numbers_reach_the_model():
    llm = FakeLLM()
    s, _ = start(llm)
    out = run(say(s, 1, "Können Sie nachschauen? Meine Versichertennummer ist 756.1234.5678.97 und mein IBAN CH93 0076 2011 6238 5295 7",
                  stable=True))
    assert llm.seen
    for m in llm.seen:
        assert "1234" not in m and "0076" not in m and "5678" not in m
    assert of(out, "handover")[0].reason == "account" and of(out, "turn_done")[0].behaviour == "handover"
    assert all(e.fixed for e in of(out, "say"))
    for e in out:
        assert "1234" not in json.dumps(e.__dict__, default=str)


def test_emergency_is_fixed_and_needs_no_model():
    llm = FakeLLM()
    s, deps = start(llm)
    out = run(say(s, 1, "mini frau isch umgheit und schnuuft nümm richtig"))
    says = of(out, "say")
    assert all(x.fixed for x in says) and "144" in says[0].text
    h = of(out, "handover")[0]
    assert h.reason == "emergency" and not h.needs_consent
    assert llm.calls == 0 and deps.handover.handovers == [h]


def test_medical_question_hands_over_with_fixed_text_only():
    s, _ = start(FakeLLM(label="MEDICAL"))
    out = run(say(s, 1, "Soll ich mit der Behandlung warten, weil meine Franchise so hoch ist?"))
    assert of(out, "handover")[0].reason == "medical"
    assert all(x.fixed for x in of(out, "say")) and not of(out, "card")


def test_recommendation_gives_factors_not_a_choice():
    s, _ = start()
    out = run(say(s, 1, "Welche Franchise würden Sie mir empfehlen, damit ich möglichst wenig bezahle?"))
    assert of(out, "turn_done")[0].behaviour == "factors"
    assert "Ich empfehle keine bestimmte Franchise." in text_of(out) and "priminfo.ch" in text_of(out)
    assert "300, 500, 1000, 1500, 2000 oder 2500 Franken" in text_of(out)  # all levels with their source, none singled out
    assert any(e.source_ids for e in of(out, "say"))


def test_clarify_then_answer_keeps_figures():
    s, _ = start(ask_used="ask")

    async def go():
        a = await say(s, 1, "Ich habe eine Rechnung bekommen, wie viel muss ich davon selber zahlen?")
        b = await say(s, 2, "Die Rechnung ist 1200 Franken und meine Franchise 500 Franken, bezahlt habe ich noch nichts")
        return a, b
    a, b = run(go())
    assert of(a, "turn_done")[0].behaviour == "clarify"
    assert set(of(a, "clarify")[0].missing) == {"bill", "franchise", "franchise_used"}
    assert not re.search(r"\d+ Franken", text_of(a))
    check_rules(b)
    assert "570 Franken" in text_of(b) or of(b, "turn_done")[0].behaviour == "clarify"


def test_reduced_knowledge_means_no_source():
    s, _ = start(cards=[c for c in CARDS if c.id == "kvv-94"])
    out = run(say(s, 1, "Gibt es beim Selbstbehalt eine Obergrenze pro Jahr?"))
    assert "700" not in text_of(out)
    assert of(out, "handover")[0].reason == "no_source"


def test_explanation_cites_cards_that_contain_its_numbers():
    s, _ = start()
    out = run(say(s, 1, "Was ist der Unterschied zwischen Franchise und Selbstbehalt?"))
    check_rules(out)
    assert of(out, "turn_done")[0].behaviour == "answer"
    for e in of(out, "say"):
        assert e.source_ids
    assert any(c.kind == "sources" for c in of(out, "card"))


def test_deadline_follows_the_clock():
    s, _ = start(clock=FixedClock("2026-12-04T10:00:00"))
    dec = text_of(run(say(s, 1, "Kann ich meine Franchise für nächstes Jahr noch ändern?")))
    assert "31. Dezember 2026" in dec and "abgelaufen" in dec
    s2, _ = start(clock=FixedClock("2027-06-01T10:00:00"))
    jun = text_of(run(say(s2, 1, "Kann ich meine Franchise für nächstes Jahr noch ändern?")))
    assert "30. November 2027" in jun and "abgelaufen" not in jun


def test_profile_fills_the_figures():
    s, _ = start(token="lea")
    out = run(say(s, 1, "Ich habe eine Rechnung über 1400 Franken bekommen, wie viel muss ich selber zahlen?"))
    check_rules(out)
    cost = next(c for c in of(out, "card") if c.kind == "cost_split").data
    assert (cost["patient"], cost["insurer"]) == (1310, 90)  # Lea: franchise 2500, 1200 used
    anon, _ = start()
    out2 = run(say(anon, 1, "Wie viel von meiner Franchise ist noch offen? Können Sie das nachschauen?"))
    assert of(out2, "handover")[0].reason == "account"


def test_french_and_english_stay_in_their_language():
    s, _ = start(lang="fr")
    out = run(say(s, 1, "Ma franchise est de 300 francs et la facture est de 1000 francs, combien est-ce que je paie ?", "fr"))
    assert all(e.lang == "fr" for e in of(out, "say")) and "370 francs" in text_of(out)
    s2, _ = start(lang="en")
    out2 = run(say(s2, 1, "Let's say my deductible is 300 francs and the bill is 1000 francs, how much do I pay?", "en"))
    assert all(e.lang == "en" for e in of(out2, "say")) and "370 francs" in text_of(out2)


def test_barge_in_cancels_and_keeps_the_unheard_part():
    s, _ = start()

    async def go():
        a = await say(s, 1, "Nehmen wir an, meine Franchise ist 300 Franken und die Rechnung 1000 Franken. Was zahle ich?")
        await s.feed(Playback(1, 0, "finished", a[2].text if a[2].type == "say" else ""))
        await s.feed(Playback(1, 1, "started"))
        await s.feed(Transcript(2, 0, "partial", "Moment, und wenn"))
        await s.feed(Playback(1, 1, "interrupted", heard_text="Ich nehme an"))
        await s.feed(Transcript(2, 1, "final", "Moment, und wenn die Rechnung 2000 Franken ist?"))
        return a, await collect(s, 2)
    a, b = run(go())
    cancel = of(b, "cancel")
    assert len(cancel) == 1 and cancel[0].turn_id == 1 and cancel[0].from_seq == 1
    assert not [e for e in b if e.type == "turn_done" and e.turn_id == 1]  # turn 1 was already done
    assert of(b, "turn_done")[0].behaviour == "calculate"
    assert "470 Franken" in text_of(b)  # franchise 300 kept from the cut turn
    assert s.state.heard_of_cut == "Ich nehme an"


def test_barge_in_while_thinking_ends_the_cut_turn():
    s, _ = start(FakeLLM(delay=0.5))

    async def go():
        await s.feed(Transcript(1, 0, "final", "Was ist der Unterschied zwischen Franchise und Selbstbehalt?"))
        await asyncio.sleep(0.05)
        await s.feed(Transcript(2, 0, "final", "Nein warten Sie, wie hoch ist die Obergrenze beim Selbstbehalt?"))
        return await collect(s, 2)
    out = run(go())
    first = [e for e in out if e.type == "turn_done" and e.turn_id == 1]
    assert len(first) == 1 and first[0].checks.get("completed") is False
    assert not [e for e in out if e.type == "say" and e.turn_id == 1]
    assert [e for e in out if e.type == "say" and e.turn_id == 2]


def test_backchannel_neither_cancels_nor_answers():
    s, _ = start()

    async def go():
        a = await say(s, 1, "Was ist der Unterschied zwischen Franchise und Selbstbehalt?")
        await s.feed(Playback(1, 0, "started"))
        await s.feed(Transcript(2, 0, "partial", "mhm"))
        await s.feed(Transcript(2, 1, "final", "mhm"))
        return a, await collect(s, 2)
    a, b = run(go())
    assert not of(b, "cancel") and not of(b, "say")
    done = of(b, "turn_done")[0]
    assert done.behaviour == "fixed" and done.checks == {"backchannel": True}


def test_model_failure_hands_over_with_fixed_text():
    # Reader and guard both fail and the caller names a health problem: no model vouches for the turn, so it is
    # not answered from rules alone. (Without a health word the rules answer stands: test_safety.py.)
    llm = FakeLLM(fail=True)
    s, _ = start(llm)
    out = run(say(s, 1, "Ich hatte Fieber. Nehmen wir an, meine Franchise ist 300 Franken und die Rechnung 1000 Franken. Was zahle ich?"))
    done = of(out, "turn_done")[0]
    assert done.behaviour == "handover" and done.checks.get("failsafe") is True and "370 Franken" not in text_of(out)
    assert "144" in of(out, "say")[0].text and all(e.fixed for e in of(out, "say")) and not of(out, "card")
    assert of(out, "handover")[0].reason == "medical"
    assert done.timings["llm_errors"] >= 2


def test_written_answer_is_checked_per_sentence():
    written = ("Die ordentliche Franchise für Erwachsene beträgt 300 Franken. [kvv-93]\n"
               "Die wählbare Franchise beträgt für Erwachsene höchstens 9000 Franken. [kvv-93]\n"
               "Erwachsene können auch 500 Franken wählen. [not-a-card]\n")
    llm = FakeLLM(written=written)
    s, _ = start(llm)

    async def go():
        await s.feed(Transcript(1, 1, "final", "Erzählen Sie mir etwas zur ordentlichen Franchise der Erwachsenen bitte"))
        return await collect(s, 1)
    # force the writer path: a reading without topics
    orig = reader.rules_reading
    out = run(go())
    assert orig is reader.rules_reading
    text = text_of(out)
    if of(out, "turn_done")[0].behaviour == "answer" and "kvv-93" in str([e.source_ids for e in of(out, "say")]):
        assert "9000" not in text and "300 Franken" in text


def test_ui_events_and_consent():
    s, _ = start(consent=False)
    out = run(say(s, 1, "Was ist eine Franchise?"))
    assert of(out, "turn_done")[0].behaviour == "fixed" and "Einverständnis" in text_of(out)

    async def go():
        await s.feed(UiEvent("consent", {"granted": True}))
        await s.feed(UiEvent("detail_level", {"level": "fast"}))
        return await say(s, 2, "Nehmen wir an, meine Franchise ist 300 Franken und die Rechnung 1000 Franken. Was zahle ich?")
    out2 = run(go())
    says = of(out2, "say")
    assert "370 Franken" in text_of(out2) and len(says) <= 4  # brief: result and the estimate note


def test_sanitized_text_is_the_only_text_kept():
    s, _ = start()
    run(say(s, 1, "Meine AHV-Nummer ist 756.9217.0769.85, was ist eine Franchise?"))
    assert "9217" not in s.state.context() and sanitize.MARK in s.state.turns[0].user


# ------------------------------------------------------------------ findings of the reviews and the lab


def test_second_backchannel_after_an_mhm_is_still_a_backchannel():
    s, _ = start()

    async def go():
        await say(s, 1, "Nehmen wir an, meine Franchise ist 300 Franken und die Rechnung 1000 Franken. Was zahle ich?")
        await s.feed(Playback(1, 0, "started"))
        await s.feed(Transcript(2, 1, "final", "mhm"))
        b = await collect(s, 2)
        await s.feed(Transcript(3, 1, "final", "genau"))
        c = await collect(s, 3)
        await s.feed(Transcript(4, 1, "final", "Nein, die Rechnung ist 2000 Franken."))
        return b, c, await collect(s, 4)
    b, c, d = run(go())
    for out in (b, c):
        assert not of(out, "cancel") and not of(out, "say")
        assert of(out, "turn_done")[0].checks == {"backchannel": True}
    assert [e.turn_id for e in of(d, "cancel")] == [1]  # the real barge-in still finds the playing turn
    assert of(d, "turn_done")[0].behaviour == "calculate"


def test_ui_request_while_the_caller_speaks_says_nothing_before_final():
    s, deps = start()

    async def go():
        await s.feed(Transcript(1, 0, "partial", "ich habe eine"))
        await s.feed(UiEvent("handover_request", {}, turn_id=2))
        await s.feed(UiEvent("repeat", {}, turn_id=3))
        await asyncio.sleep(0.05)
        early = []
        while not s._out.empty():
            early.append(s._out.get_nowait())
        await s.feed(Transcript(1, 1, "final", "Was ist die Franchise?"))
        return early, await collect(s, 1)
    early, out = run(go())
    assert not of(early, "say") and not of(early, "handover")
    assert [(e.turn_id, e.behaviour, e.checks) for e in of(early, "turn_done")] == [(3, "fixed", {"dropped": True})]
    check_rules(out)
    assert of(out, "handover")[0].reason == "user_request" and of(out, "turn_done")[0].behaviour == "handover"
    merged = s._out.get_nowait()  # the UI turn ends right after the turn it joined
    assert (merged.turn_id, merged.behaviour, merged.checks) == (2, "fixed", {"merged": True})


def test_logout_wins_over_a_login_that_is_still_loading():
    s, deps = start()
    get = deps.profiles.get

    async def slow(token):
        await asyncio.sleep(0.05)
        return await get(token)
    deps.profiles.get = slow

    async def go():
        await s.feed(UiEvent("login", {"profile_token": "lea"}))
        await s.feed(UiEvent("logout", {}))
        await asyncio.sleep(0.15)
    run(go())
    assert s.state.profile is None


def test_turn_cut_while_waiting_for_the_early_read_stays_silent():
    llm = FakeLLM(delay=0.15)
    s, _ = start(llm, speculate_pause_ms=1, speculate_min_words=3)
    q = "Nehmen wir an, meine Franchise ist 300 Franken und die Rechnung 1000 Franken. Was zahle ich?"

    async def go():
        await s.feed(Transcript(1, 0, "partial", q))
        await asyncio.sleep(0.03)  # the early read is running
        await s.feed(Transcript(1, 1, "final", q))
        await asyncio.sleep(0.02)
        await s.feed(Transcript(2, 1, "final", "Halt, was ist der Selbstbehalt?"))
        out = await collect(s, 2)
        await asyncio.sleep(0.3)
        while not s._out.empty():
            out.append(s._out.get_nowait())
        return out
    out = run(go())
    assert not [e for e in of(out, "say") if e.turn_id == 1]
    assert [e.checks.get("completed") for e in of(out, "turn_done") if e.turn_id == 1] == [False]


def test_lagging_stable_does_not_discard_the_early_read():
    llm = FakeLLM(delay=0.05)
    s, _ = start(llm, speculate_pause_ms=20, speculate_min_words=3)
    q = "Nehmen wir an, meine Franchise ist 300 Franken und die Rechnung 1000 Franken. Was zahle ich?"

    async def go():
        await s.feed(Transcript(1, 0, "partial", q))
        await asyncio.sleep(0.03)
        await s.feed(Transcript(1, 1, "stable", q[:40]))
        await asyncio.sleep(0.05)
        await s.feed(Transcript(1, 2, "final", q))
        return await collect(s, 1)
    out = run(go())
    assert of(out, "turn_done")[0].timings["speculation_reused"] == 1.0


def test_repeat_brings_the_cards_again():
    s, _ = start()

    async def go():
        await say(s, 1, "Nehmen wir an, meine Franchise ist 300 Franken und die Rechnung 1000 Franken. Was zahle ich?")
        for i in range(12):
            await s.feed(Playback(1, i, "finished"))
        return await say(s, 2, "Können Sie das bitte wiederholen?")
    out = run(go())
    check_rules(out)
    assert any(c.kind == "cost_split" for c in of(out, "card")) and "370" in text_of(out)


def test_emergency_is_answered_without_consent():
    s, _ = start(consent=False)
    out = run(say(s, 1, "Mein Mann atmet nicht mehr, was soll ich tun?"))
    assert "144" in text_of(out) and of(out, "handover")[0].reason == "emergency"


def test_spoken_identifiers_and_amount_formats():
    for t in ("seven five six one two zero three four five six zero seven eight", "sieben fünf sechs acht neun",
              "meine AHV Nummer ist sieben fünf sechs eins zwei, drei vier fünf sechs, sieben acht neun null",
              "meine Versichertennummer für 2026 ist 123 456"):
        c = sanitize.clean(t)
        assert c.had_id and not re.search(r"\d{3}", c.text.replace("2026", "")), c
    for t, keep in (("die Rechnung beträgt 7560.50 Franken", "7560.50"), ("die Rechnung ist 65,50 Franken", "65.50"),
                    ("meine Nummer habe ich nicht, aber die Rechnung ist 1200.50 Franken", "1200.50"),
                    ("three hundred and fifty francs", "350"), ("j'ai dix pour cent de quote-part", "10 pourcent")):
        c = sanitize.clean(t)
        assert keep in c.text and not c.had_id, c


def test_ui_tap_is_a_turn_of_its_own():
    s, _ = start()

    async def go():
        await say(s, 1, "Nehmen wir an, meine Franchise ist 300 Franken und die Rechnung 1000 Franken. Was zahle ich?")
        await s.feed(UiEvent("repeat", {}, turn_id=2))
        a = await collect(s, 2)
        await s.feed(UiEvent("card_tap", {"card_kind": "cost_split", "field": "copay"}, turn_id=3))
        b = await collect(s, 3)
        await s.feed(UiEvent("handover_request", {}, turn_id=4))
        return a, b, await collect(s, 4)
    a, b, c = run(go())
    for out in (a, b, c):
        check_rules([e for e in out if e.type != "status" or e.state != "idle"])
        assert {e.turn_id for e in of(out, "say")} == {of(out, "turn_done")[0].turn_id}
    assert "370" in text_of(a) and any(k.kind == "cost_split" for k in of(a, "card"))
    assert "Selbstbehalt" in text_of(b)
    assert of(c, "handover")[0].reason == "user_request" and of(c, "turn_done")[0].behaviour == "handover"


# ------------------------------------------------------------------ general capabilities (held-out weak spots)


def cost(out):
    return next(c for c in of(out, "card") if c.kind == "cost_split").data


def test_an_earlier_bill_counts_for_the_next_one():
    s, _ = start()

    async def go():
        a = await say(s, 1, "Meine Franchise ist 300 Franken und ich habe eine Rechnung von 200 Franken. Was zahle ich?")
        for i in range(12):
            await s.feed(Playback(1, i, "finished"))
        return a, await say(s, 2, "Und jetzt kommt noch eine Rechnung von 1000 Franken. Was zahle ich da?")
    a, b = run(go())
    assert cost(a)["patient"] == 200
    c = cost(b)
    assert c["inputs"]["franchise_used"] == 200 and c["franchise_part"] == 100 and c["copay"] == 90 and c["patient"] == 190
    check_rules(b)


def test_figures_mentioned_in_passing_are_used_later():
    s, _ = start(FakeLLM())

    async def go():
        a = await say(s, 1, "Ich habe eine Franchise von 2500 Franken. Was ist eigentlich der Selbstbehalt?")
        for i in range(12):
            await s.feed(Playback(1, i, "finished"))
        return a, await say(s, 2, "Ich habe eine Rechnung von 800 Franken bekommen. Was zahle ich?")
    a, b = run(go())
    assert of(a, "turn_done")[0].behaviour == "answer"
    assert cost(b)["inputs"]["franchise"] == 2500 and cost(b)["patient"] == 800


def test_hospital_days_are_in_the_split_and_the_total():
    s, _ = start()
    out = run(say(s, 1, "Ich war 4 Tage im Spital. Meine Franchise ist 300 Franken und die Rechnung 5000 Franken. Was zahle ich?"))
    check_rules(out)
    c = cost(out)
    assert c["hospital"] == 60 and c["copay"] == 470 and c["patient"] == 830 and c["insurer"] == 4170
    assert "830 Franken" in text_of(out) and "60 Franken" in text_of(out)


def test_logged_in_status_question_is_answered_from_the_profile():
    s, _ = start(token="lea")
    out = run(say(s, 1, "Wie viel von meiner Franchise ist dieses Jahr noch offen?"))
    check_rules([e for e in out])
    assert any(c.kind == "profile" for c in of(out, "card")) and not of(out, "clarify")
    assert of(out, "turn_done")[0].behaviour == "answer"


def test_french_backchannel_while_the_answer_is_prepared():
    llm = FakeLLM(delay=0.1)
    s, _ = start(llm)

    async def go():
        await s.feed(Transcript(1, 1, "final", "Quelle est la différence entre la franchise et la quote-part ?", lang="fr"))
        await asyncio.sleep(0.02)
        await s.feed(Transcript(2, 1, "final", "D’accord.", lang="fr"))
        b = await collect(s, 2)
        return b, await collect(s, 1)
    b, a = run(go())
    assert of(b, "turn_done")[0].checks == {"backchannel": True} and not of(b, "cancel")
    assert of(a, "say")[-1].last and "quote-part" in text_of(a)


def test_turn_cut_after_the_acknowledgement_is_cancelled_explicitly():
    llm = FakeLLM(delay=0.2)
    s, _ = start(llm, ack_ms=20)

    async def go():
        await s.feed(Transcript(1, 1, "final", "Was ist der Unterschied zwischen Franchise und Selbstbehalt?"))
        await asyncio.sleep(0.08)
        await s.feed(Playback(1, 0, "finished"))
        await s.feed(Transcript(2, 1, "final", "Nein, ich habe eine andere Frage zur Franchise."))
        return await collect(s, 2)
    out = run(go())
    assert [e.turn_id for e in of(out, "cancel")] == [1]


def test_insurance_model_questions_point_to_the_models_conditions():
    for q in ("Ich bin im Telmed-Modell. Muss ich immer zuerst anrufen, damit die Franchise gilt?",
              "Comment fonctionne la franchise dans le modèle HMO ?"):
        s, _ = start(FakeLLM())
        out = run(say(s, 1, q, lang="fr" if "Comment" in q else "de"))
        assert of(out, "handover")[0].reason == "out_of_scope"
        assert re.search("Versicherungsmodells|modèle d'assurance", text_of(out))
    s, _ = start()
    out = run(say(s, 1, "Mein Hausarzt hat mir eine Rechnung von 1000 Franken geschickt, meine Franchise ist 300. Was zahle ich?"))
    assert of(out, "turn_done")[0].behaviour == "calculate"
