"""Review fixes, batch r2-harness, session: the state survives a barge-in before the 70B verdict (and is rolled
back when the 70B label takes the turn over), and the late guard stays inside the turn budget and does not
outlive a barge-in. Fake deps only, no network."""

import asyncio
import time

import pytest

from css_contract import Transcript

from css_harness.tests.test_fast_voice import GuardLLM, _session, _timed
from css_harness.tests.test_safety import HINT_CALC, failsafe_texts
from css_harness.tests.test_session import of, run, text_of

OWN_CALC = "Meine Franchise ist 300 Franken und die Rechnung 1000 Franken. Was zahle ich?"


@pytest.fixture(autouse=True)
def _loop():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    yield
    loop.run_until_complete(loop.shutdown_asyncgens())
    loop.close()


# ------------------------------------------------------------------ 4. barge-in before the 70B verdict


def test_barge_in_before_the_70b_verdict_keeps_the_figures_of_the_cut_turn():
    s = _session(GuardLLM(deep_delay=0.6))

    async def go():
        await s.feed(Transcript(1, 1, "final", OWN_CALC))
        out, cut = [], False
        async with asyncio.timeout(5):
            async for ev in s.events():
                out.append(ev)
                if ev.type == "say" and ev.turn_id == 1 and not cut:
                    cut = True  # turn 1 speaks on the 8B label; its 70B verdict is still 0.6 s away
                    await s.feed(Transcript(2, 1, "final", "Und wenn die Rechnung 2000 Franken wäre?"))
                if ev.type == "turn_done" and ev.turn_id == 2:
                    return out
        return out
    out = run(go())
    first = [e for e in out if e.type == "turn_done" and e.turn_id == 1]
    assert len(first) == 1 and first[0].checks.get("completed") is False
    second = [e for e in out if getattr(e, "turn_id", None) == 2]
    assert of(second, "turn_done")[0].behaviour == "calculate" and not of(second, "clarify")
    assert "470 Franken" in text_of(second)  # the deductible of 300 from the cut turn
    assert s.state.figures.franchise == 300 and s.state.figures.bill == 2000


def test_late_takeover_after_an_earlier_turn_rolls_back_to_that_turn():
    # turn 1 is committed after a clean verdict; turn 2 is taken over by the 70B label: the state is turn 1's again
    llm = GuardLLM(deep_delay=0.05)
    s = _session(llm)
    run(_timed(s, 1, OWN_CALC))
    before = (s.state.to_dict(), list(s.state.last_answer), list(s.state.last_cards))
    assert before[0]["figures"] == {"bill": 1000.0, "franchise": 300.0} and before[1]
    llm.deep, llm.deep_delay = "MEDICAL", 0.3
    out = [e for _, e in run(_timed(s, 2, "Und wenn die Rechnung 2000 Franken wäre?"))]
    assert [c.reason for c in of(out, "cancel") if c.turn_id == 2] == ["late_guard"]
    assert of(out, "handover")[0].reason == "medical"
    assert s.state.to_dict() == before[0]
    assert s.state.figures.bill == 1000 and s.state.last_answer == before[1] and s.state.last_cards == before[2]


# ------------------------------------------------------------------ 5. the late guard inside the turn budget


class TrackedGuardLLM(GuardLLM):
    """GuardLLM that notes when its 70B guard request was cancelled."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.deep_cancelled_at: float | None = None

    async def chat(self, route, messages, **opts):
        if route != "deep" or not messages[-1]["content"].startswith("Label messages"):
            return await super().chat(route, messages, **opts)
        try:
            return await super().chat(route, messages, **opts)
        except asyncio.CancelledError:
            self.deep_cancelled_at = time.monotonic()
            raise


def test_late_guard_ends_with_the_turn_budget():
    llm = TrackedGuardLLM(deep_delay=3.0)
    s = _session(llm, turn_budget_s=0.5)
    t0 = time.monotonic()
    timed = run(_timed(s, 1, OWN_CALC))
    done_t, done = next((t, e) for t, e in timed if e.type == "turn_done")
    assert done_t - t0 < 1.5, "TurnDone must not wait for the guard beyond the turn budget"
    assert done.behaviour == "calculate" and done.timings["released_on_8b"] == 1.0
    assert llm.deep_cancelled_at is not None and llm.deep_answered_at is None  # the request did not go on


def test_late_guard_without_a_verdict_in_the_budget_applies_the_failsafe():
    llm = TrackedGuardLLM(deep_delay=3.0)
    s = _session(llm, turn_budget_s=0.5)
    t0 = time.monotonic()
    timed = run(_timed(s, 1, HINT_CALC))
    out = [e for _, e in timed]
    assert timed[-1][0] - t0 < 1.5 and of(out, "cancel")[0].reason == "late_guard"
    assert [e.text for e in of(out, "say")][-len(failsafe_texts()):] == failsafe_texts()
    assert of(out, "turn_done")[0].checks.get("failsafe") is True and s.state.figures.bill is None


@pytest.mark.parametrize("wait", [0.0, 0.05])  # in the loop step of the first Say (the watcher has not run yet), and later
def test_barge_in_cancels_the_pending_70b_guard_request(wait):
    llm = TrackedGuardLLM(deep_delay=1.5)
    s = _session(llm)

    async def go():
        await s.feed(Transcript(1, 1, "final", OWN_CALC))
        cut_at = None
        async with asyncio.timeout(5):
            async for ev in s.events():
                if ev.type == "say" and ev.turn_id == 1 and cut_at is None:
                    await asyncio.sleep(wait)
                    cut_at = time.monotonic()
                    await s.feed(Transcript(2, 1, "partial", "Nein warten Sie"))
                    await asyncio.sleep(0.1)
                    return cut_at, llm.deep_cancelled_at, [t for t in s._tasks if not t.done()]
    cut_at, cancelled_at, open_tasks = run(go())
    assert cancelled_at is not None and cancelled_at - cut_at < 0.1  # not left running until its own timeout
    assert llm.deep_answered_at is None and not open_tasks
    run(s.close())
