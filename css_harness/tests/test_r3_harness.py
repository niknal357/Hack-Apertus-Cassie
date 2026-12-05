"""Re-check fixes, batch r3-harness: a known 70B takeover verdict survives a barge-in, a newly stated remaining
deductible replaces the carried used amount, the hospital exemption stays when the deductible is restated, the
late-guard wait ends with the turn deadline, and the rules reader reads a remaining amount. Fake deps only."""

import asyncio
import time

import pytest

from css_contract import Transcript

from css_harness import reader
from css_harness.session import Turn
from css_harness.state import State, TurnRecord
from css_harness.tests.test_calc_cases import turn
from css_harness.tests.test_fast_voice import GuardLLM, _session, _timed
from css_harness.tests.test_session import FakeLLM, of, run, text_of

OWN_CALC = "Meine Franchise ist 300 Franken und die Rechnung 1000 Franken. Was zahle ich?"
CUT_IN = "Nein warten Sie bitte kurz"


@pytest.fixture(autouse=True)
def _loop():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    yield
    loop.run_until_complete(loop.shutdown_asyncgens())
    loop.close()


# ------------------------------------------------------------------ 1. a barge-in after the 70B verdict is known


async def _until_done(s, turn_id, out):
    async with asyncio.timeout(5):
        async for ev in s.events():
            out.append(ev)
            if ev.type == "turn_done" and ev.turn_id == turn_id:
                return


@pytest.mark.parametrize("deep,reason", [("EMERGENCY", "emergency"), ("MEDICAL", "medical")])
def test_barge_in_while_the_watcher_waits_for_the_cancelled_answer_keeps_the_handover(deep, reason):
    s = _session(GuardLLM(deep=deep, deep_delay=0.2))

    async def go():
        cancel_seen, release = asyncio.Event(), asyncio.Event()

        async def slow_to_cancel(inner):
            # the answer task, but its cancellation takes until the test lets it go
            try:
                await inner
            except asyncio.CancelledError:
                cancel_seen.set()
                await release.wait()
                raise

        out: list = []
        await s.feed(Transcript(1, 1, "final", OWN_CALC))
        async with asyncio.timeout(5):
            async for ev in s.events():
                out.append(ev)
                if ev.type == "say" and ev.turn_id == 1:
                    break
        t1 = s._turns[1]
        t1.task = s._spawn(slow_to_cancel(t1.task))
        await asyncio.wait_for(cancel_seen.wait(), 3)  # the 70B verdict is in: the watcher cancelled the answer
        await s.feed(Transcript(2, 1, "partial", CUT_IN))  # the caller cuts in while the watcher still waits
        release.set()
        await _until_done(s, 1, out)
        return out

    out = run(go())
    assert [c.reason for c in of(out, "cancel")] == ["late_guard"]
    assert [h.reason for h in of(out, "handover")] == [reason]
    if reason == "emergency":
        assert "144" in text_of(out[out.index(of(out, "cancel")[0]):])
    done = of(out, "turn_done")[0]
    assert done.behaviour == "handover" and done.checks.get("late_guard") is True
    assert s.state.figures.bill is None and s.state.figures.franchise is None  # the cut turn's figures are gone
    assert s.state.last_answer == [] and s.state.unheard == []
    run(s.close())


def test_barge_in_in_the_loop_step_of_the_70b_emergency_verdict_still_names_144():
    s = _session(GuardLLM(deep="EMERGENCY", deep_delay=0.2))
    watch_late = s._watch_late

    def spy(turn_, r, text, lang, had_id, g70, handed=False):
        # the caller cuts in right when the 70B call ends, before the watcher has woken up
        g70.add_done_callback(lambda _g: s._on_transcript(Transcript(2, 1, "partial", CUT_IN)))
        return watch_late(turn_, r, text, lang, had_id, g70, handed)
    s._watch_late = spy

    async def go():
        out: list = []
        await s.feed(Transcript(1, 1, "final", OWN_CALC))
        await _until_done(s, 1, out)
        return out

    out = run(go())
    assert [c.reason for c in of(out, "cancel")] == ["late_guard"]
    assert [h.reason for h in of(out, "handover")] == ["emergency"] and "144" in text_of(out)
    assert s.state.figures.bill is None
    run(s.close())


def test_barge_in_before_the_verdict_is_still_an_ordinary_cancel():
    s = _session(GuardLLM(deep="EMERGENCY", deep_delay=0.6))

    async def go():
        out: list = []
        await s.feed(Transcript(1, 1, "final", OWN_CALC))
        async with asyncio.timeout(5):
            async for ev in s.events():
                out.append(ev)
                if ev.type == "say" and ev.turn_id == 1:
                    await s.feed(Transcript(2, 1, "partial", CUT_IN))
                if ev.type == "turn_done" and ev.turn_id == 1:
                    return out
    out = run(go())
    assert [c.reason for c in of(out, "cancel")] == [""] and not of(out, "handover")
    assert of(out, "turn_done")[0].checks.get("completed") is False
    run(s.close())


def test_barge_in_after_the_late_handover_was_spoken_cuts_it_as_usual():
    s = _session(GuardLLM(deep="EMERGENCY", deep_delay=0.1))

    async def go():
        out: list = []
        await s.feed(Transcript(1, 1, "final", OWN_CALC))
        await _until_done(s, 1, out)
        await s.feed(Transcript(2, 1, "partial", CUT_IN))  # the 144 sentence is still playing
        await asyncio.sleep(0.05)
        while not s._out.empty():
            out.append(s._out.get_nowait())
        return out
    out = run(go())
    assert [c.reason for c in of(out, "cancel")] == ["late_guard", ""]
    run(s.close())


# ------------------------------------------------------------------ 2. a new remaining amount replaces the used amount


def test_a_new_remaining_amount_replaces_the_carried_used_amount():
    state = State()
    first = turn(state, "Franchise 1000, schon 100 gebraucht, Rechnung 500", bill=500, franchise=1000, franchise_used=100)
    assert dict(first.cards)["cost_split"]["patient"] == 500
    second = turn(state, "noch eine Rechnung über 300 Franken, es bleiben noch 400 Franken", bill=300, franchise_left=400)
    assert second.behaviour == "calculate" and not second.clarify
    cost = dict(second.cards)["cost_split"]
    assert (cost["franchise_open"], cost["patient"]) == (400, 300)


def test_a_new_used_amount_replaces_the_carried_remaining_amount():
    state = State()
    turn(state, "Franchise 1000, noch 900 offen, Rechnung 500", bill=500, franchise=1000, franchise_left=900)
    second = turn(state, "noch eine Rechnung über 300 Franken, 600 habe ich schon bezahlt", bill=300, franchise_used=600)
    assert second.behaviour == "calculate" and dict(second.cards)["cost_split"]["franchise_open"] == 400


def test_used_and_remaining_in_one_turn_are_still_checked():
    state = State()
    turn(state, "Franchise 1000, schon 100 gebraucht, Rechnung 500", bill=500, franchise=1000, franchise_used=100)
    second = turn(state, "noch eine Rechnung, 100 bezahlt und 400 übrig", bill=300, franchise_used=100, franchise_left=400)
    assert second.behaviour == "clarify" and second.route == "clarify.contradictory_left"
    # and the remaining amount is still checked against the level
    third = turn(State(), "noch 750 übrig", bill=1000, franchise=300, franchise_left=750)
    assert third.clarify == ("franchise",)


# ------------------------------------------------------------------ 3. the exemption stays when the deductible is restated


def test_hospital_exemption_is_kept_when_the_next_bill_restates_the_deductible():
    state = State()
    first = turn(state, "Ich bin 22 Jahre alt und Studentin, 3 Tage im Spital", bill=5000, franchise=300, hospital_days=3)
    assert dict(first.cards)["cost_split"]["patient"] == 770
    second = turn(state, "noch eine Rechnung vom Spital, 2 Tage, 3000 Franken, Franchise 300",
                  bill=3000, franchise=300, hospital_days=2)
    cost = dict(second.cards)["cost_split"]
    assert cost["hospital"] == 0 and "hospital_exempt_education" in cost["assumptions"]
    assert state.figures.hospital_exempt
    # negated, or older than 25: gone, also with the deductible restated
    third = turn(state, "Rechnung 3000, Franchise 300, 2 Tage, ich bin nicht mehr in Ausbildung",
                 bill=3000, franchise=300, hospital_days=2)
    assert dict(third.cards)["cost_split"]["hospital"] == 30 and not state.figures.hospital_exempt
    state = State()
    turn(state, "Ich bin Student, 3 Tage im Spital", bill=5000, franchise=300, hospital_days=3)
    older = turn(state, "Rechnung 3000, Franchise 300, 2 Tage, ich bin 26 Jahre alt", bill=3000, franchise=300, hospital_days=2)
    assert dict(older.cards)["cost_split"]["hospital"] == 30


def test_an_example_with_a_student_does_not_exempt_the_callers_own_bill():
    state = State()
    turn(state, "Angenommen ich bin Student, 3 Tage im Spital", bill=5000, franchise=300, hospital_days=3, example=True)
    own = turn(state, "Meine Rechnung ist 3000, Franchise 300, 2 Tage im Spital", bill=3000, franchise=300, hospital_days=2)
    assert dict(own.cards)["cost_split"]["hospital"] == 30


# ------------------------------------------------------------------ 4. no late-guard wait after the turn deadline


def test_late_guard_does_not_wait_once_the_turn_deadline_has_passed():
    s = _session(GuardLLM())

    async def go():
        async def verdict():
            await asyncio.sleep(0.02)  # inside the old 50 ms minimum wait
            return "EMERGENCY"
        g70 = asyncio.ensure_future(verdict())
        t = Turn(1, TurnRecord(1), final=True)
        s._turns[1] = t
        t.deadline = time.monotonic() - 0.01
        r = reader.Reading(intent="calc", bill=1000, franchise=300)
        t0 = time.monotonic()
        took = await s._watch_late(t, r, OWN_CALC, "de", False, g70)
        return took, time.monotonic() - t0, g70.cancelled()
    took, waited, cancelled = run(go())
    assert took is False and cancelled and waited < 0.015
    assert s._out.empty()
    run(s.close())


# ------------------------------------------------------------------ 5. the rules reader reads a remaining amount


@pytest.mark.parametrize("text,left,bill,franchise", [
    ("Meine Franchise ist 300 Franken, die Rechnung 1000 Franken, ich habe noch 750 Franken übrig", 750, 1000, 300),
    ("Rechnung 500 Franken, von der Franchise bleiben noch 400 Franken", 400, 500, None),
    ("d rächnig isch 500 franke, bi dr franchise sind no 400 franke offe", 400, 500, None),
    ("Bei meiner Franchise sind noch 400 Franken offen, die Rechnung ist 500 Franken", 400, 500, None),
    ("Ma facture est de 500 francs, il me reste 400 francs de franchise", 400, 500, None),
    ("Facture de 500 francs, le montant restant de la franchise est de 400 francs", 400, 500, None),
    ("My bill is 500 francs and I have 400 francs left on my deductible", 400, 500, None),
    ("The bill is 500 and the remaining deductible is 400", 400, 500, None),
    ("noch 750 übrig", 750, None, None),
])
def test_rules_reader_reads_a_stated_remaining_amount(text, left, bill, franchise):
    r = reader.rules_reading(text)
    assert (r.franchise_left, r.bill, r.franchise) == (left, bill, franchise)


@pytest.mark.parametrize("text", [
    "Meine Franchise ist 300 Franken und die Rechnung 1000 Franken. Was zahle ich?",
    "Ich habe eine Rechnung von 400 Franken noch offen, Franchise 300",
    "Was bleibt für mich übrig bei einer Rechnung von 1000 Franken und Franchise 300?",
    "Rechnung 1000 Franken, Franchise 300, es bleiben 3 Tage im Spital",
    "I left the hospital with a bill of 500 francs, deductible 300",
])
def test_rules_reader_reads_no_remaining_amount_where_none_is_stated(text):
    assert reader.rules_reading(text).franchise_left is None


def test_gateway_outage_with_a_contradictory_remaining_amount_clarifies():
    s = _session(FakeLLM(fail=True))
    text = "Meine Franchise ist 300 Franken, die Rechnung 1000 Franken, ich habe noch 750 Franken übrig. Was zahle ich?"
    out = [e for _, e in run(_timed(s, 1, text))]
    assert of(out, "turn_done")[0].behaviour == "clarify" and of(out, "clarify")[0].missing == ("franchise",)
    assert "370" not in text_of(out) and not [c for c in of(out, "card") if c.kind == "cost_split"]
    run(s.close())
