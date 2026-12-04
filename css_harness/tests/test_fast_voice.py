"""Fast-voice changes (branch t3/fast-voice-a): streamed writer, fast check path, Status hints, ack option.
Fake deps only, no network."""

import asyncio
import time

import pytest

from css_contract import SessionConfig, SessionStart, Transcript

from css_harness import create_session, plan as planner, reader
from css_harness.dev import CARDS, make_deps
from css_harness.tests.test_session import FakeLLM, collect, of, run, text_of

QUESTION = "Erzählen Sie mir etwas zur ordentlichen Franchise der Erwachsenen bitte"
WRITTEN = ("Die ordentliche Franchise für Erwachsene beträgt 300 Franken. [kvv-93]\n"
           "Der Selbstbehalt beträgt höchstens 700 Franken im Jahr. [kvv-103]\n")


@pytest.fixture(autouse=True)
def _loop():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    yield
    loop.run_until_complete(loop.shutdown_asyncgens())
    loop.close()


class SlowStreamLLM(FakeLLM):
    """Streams the written answer line by line with a pause after each line, and notes when the stream ended."""

    def __init__(self, written: str, line_delay: float = 0.3, **kw):
        super().__init__(written=written, **kw)
        self.line_delay = line_delay
        self.stream_ended: float | None = None

    async def stream(self, route, messages, **opts):
        self.calls += 1
        for line in self.written.splitlines(keepends=True):
            yield line
            await asyncio.sleep(self.line_delay)
        self.stream_ended = time.monotonic()


def _force_writer(monkeypatch, cards=None):
    """Every reading without a safety flag goes to the writer path with the given cards."""
    orig = planner.make_plan

    def make_plan(r, st, ctx):
        if r.emergency or r.health_advice:
            return orig(r, st, ctx)
        return planner.Plan("answer", writer={"question": ctx.text, "cards": cards or [CARDS[2], CARDS[1]],
                                              "topics": []}, route="explain.writer")
    monkeypatch.setattr(planner, "make_plan", make_plan)


def _session(llm, **options):
    deps = make_deps(llm)
    s = create_session(SessionConfig(lang="de", options={"ack_ms": 0, **options}), deps)
    run(s.feed(SessionStart("t", lang="de")))
    return s


async def _timed(session, turn_id, text):
    """Feed a final and collect (monotonic time, event) pairs until the turn's TurnDone."""
    await session.feed(Transcript(turn_id, 1, "final", text))
    out = []
    async with asyncio.timeout(5):
        async for ev in session.events():
            out.append((time.monotonic(), ev))
            if ev.type == "turn_done" and ev.turn_id == turn_id:
                return out
    return out


def test_written_sentence_1_is_said_before_the_stream_ends(monkeypatch):
    _force_writer(monkeypatch)
    llm = SlowStreamLLM(WRITTEN, line_delay=0.3)
    s = _session(llm)
    timed = run(_timed(s, 1, QUESTION))
    says = [(t, e) for t, e in timed if e.type == "say"]
    assert llm.stream_ended is not None
    assert says[0][0] < llm.stream_ended - 0.2, "sentence 1 must go out while the 70B still writes"
    assert "300 Franken" in says[0][1].text
    out = [e for _, e in timed]
    # order and flags: sources card before sentence 1, the source line closes with last=True (exactly once)
    first_card = next(i for i, e in enumerate(out) if e.type == "card")
    first_say = next(i for i, e in enumerate(out) if e.type == "say")
    assert first_card < first_say
    assert [e.last for e in of(out, "say")] == [False] * (len(of(out, "say")) - 1) + [True]
    assert "Quelle" in of(out, "say")[-1].text
    assert [e.seq for e in of(out, "say")] == list(range(len(of(out, "say"))))
    # a second sources card names both cards once the second one is cited
    sources = [e.data["sources"] for e in of(out, "card") if e.kind == "sources"]
    assert {x["id"] for x in sources[-1]} == {"kvv-93", "kvv-103"}
    done = of(out, "turn_done")[0]
    assert done.behaviour == "answer" and "first_say_after_final" in done.timings
    # the state remembers the whole answer (streamed part and source line)
    assert len(s.state.last_answer) == 3


def test_stream_writer_off_collects_first(monkeypatch):
    _force_writer(monkeypatch)
    llm = SlowStreamLLM(WRITTEN, line_delay=0.2)
    s = _session(llm, stream_writer=False)
    timed = run(_timed(s, 1, QUESTION))
    says = [(t, e) for t, e in timed if e.type == "say"]
    assert says[0][0] >= llm.stream_ended  # old behaviour: everything after the stream
    assert [e.last for _, e in says] == [False] * (len(says) - 1) + [True]


def test_streamed_numbers_are_checked_against_cards_cited_so_far(monkeypatch):
    # 9000 is in no card: the sentence is dropped, the others still stream
    _force_writer(monkeypatch)
    written = ("Die ordentliche Franchise für Erwachsene beträgt 300 Franken. [kvv-93]\n"
               "Die wählbare Franchise beträgt höchstens 9000 Franken. [kvv-93]\n")
    s = _session(SlowStreamLLM(written, line_delay=0.05))
    out = [e for _, e in run(_timed(s, 1, QUESTION))]
    assert "9000" not in text_of(out) and "300 Franken" in text_of(out)
    assert of(out, "say")[-1].last and sum(e.last for e in of(out, "say")) == 1


def test_streamed_nothing_passes_is_no_source_handover(monkeypatch):
    _force_writer(monkeypatch)
    s = _session(SlowStreamLLM("Erwachsene zahlen 9000 Franken. [kvv-93]\n", line_delay=0.01))
    out = [e for _, e in run(_timed(s, 1, QUESTION))]
    assert of(out, "turn_done")[0].behaviour == "handover"
    assert of(out, "handover")[0].reason == "no_source"
    assert "9000" not in text_of(out)


def test_streamed_gate_no_says_nothing(monkeypatch):
    _force_writer(monkeypatch)

    class GateNo(SlowStreamLLM):
        async def chat(self, route, messages, **opts):
            if messages[-1]["content"].startswith("<cards>"):
                return {"choices": [{"message": {"content": "no"}}]}
            return await super().chat(route, messages, **opts)
    s = _session(GateNo(WRITTEN, line_delay=0.01))
    out = [e for _, e in run(_timed(s, 1, QUESTION))]
    assert of(out, "handover")[0].reason == "no_source" and "300 Franken" not in text_of(out)


def test_barge_in_during_streamed_writer_cancels_rest(monkeypatch):
    _force_writer(monkeypatch)
    s = _session(SlowStreamLLM(WRITTEN, line_delay=0.4))

    async def go():
        await s.feed(Transcript(1, 1, "final", QUESTION))
        out = []
        async with asyncio.timeout(5):
            async for ev in s.events():
                out.append(ev)
                if ev.type == "say":  # the first streamed sentence: interrupt now
                    await s.feed(Transcript(2, 1, "final", "Nein warten Sie, was kostet ein Spitaltag?"))
                if ev.type == "turn_done" and ev.turn_id == 2:
                    return out
        return out
    out = run(go())
    first = [e for e in out if getattr(e, "turn_id", None) == 1]
    assert of(first, "cancel") and of(first, "turn_done")[0].checks.get("completed") is False
    assert not any("Quelle" in e.text for e in of(first, "say"))


# ------------------------------------------------------------------ fast check path (option "guard")

CALC = "Nehmen wir an, meine Franchise ist 300 Franken und die Rechnung 1000 Franken. Was zahle ich?"


class GuardLLM(FakeLLM):
    """Reader as FakeLLM; the guard prompt is answered per route: "fast" (8B, optional logprobs) and "deep" (70B)."""

    def __init__(self, fast="OK", fast_lp=None, fast_delay=0.0, fast_fail=False, deep="OK", deep_delay=0.4,
                 routes=("deep", "fast"), **kw):
        super().__init__(**kw)
        self.fast, self.fast_lp, self.fast_delay, self.fast_fail = fast, fast_lp, fast_delay, fast_fail
        self.deep, self.deep_delay, self.routes = deep, deep_delay, routes
        self.guard_calls: list[str] = []
        self.deep_answered_at: float | None = None

    def has_route(self, route):
        return route in self.routes

    async def chat(self, route, messages, **opts):
        if not messages[-1]["content"].startswith("Label messages"):
            return await super().chat(route, messages, **opts)
        self.calls += 1
        self.guard_calls.append(route)
        if route == "fast":
            await asyncio.sleep(self.fast_delay)
            if self.fast_fail:
                raise TimeoutError("8b")
            resp = {"choices": [{"message": {"content": " " + self.fast}}]}
            if self.fast_lp:
                resp["choices"][0]["logprobs"] = {"content": [{"top_logprobs": [
                    {"token": t, "logprob": lp} for t, lp in self.fast_lp]}]}
            return resp
        await asyncio.sleep(self.deep_delay)
        self.deep_answered_at = time.monotonic()
        return {"choices": [{"message": {"content": " " + self.deep}}]}


def test_both_releases_on_8b_and_turn_done_waits_for_70b():
    llm = GuardLLM(deep_delay=0.4)
    s = _session(llm)
    timed = run(_timed(s, 1, CALC))
    first_say = next(t for t, e in timed if e.type == "say")
    done_t, done = next((t, e) for t, e in timed if e.type == "turn_done")
    assert first_say < llm.deep_answered_at - 0.2  # spoken before the 70B label arrived
    assert done_t >= llm.deep_answered_at          # but the turn ends only after it
    assert done.behaviour == "calculate" and done.timings["released_on_8b"] == 1.0
    assert sorted(llm.guard_calls) == ["deep", "fast"]
    assert not [e for _, e in timed if e.type == "cancel"]


def test_late_70b_medical_cancels_and_hands_over():
    llm = GuardLLM(deep="MEDICAL", deep_delay=0.3)
    s = _session(llm)
    out = [e for _, e in run(_timed(s, 1, CALC))]
    cancel = of(out, "cancel")
    assert len(cancel) == 1 and cancel[0].reason == "late_guard"
    i_cancel = out.index(cancel[0])
    after = [e for e in out[i_cancel:] if e.type == "say"]
    assert after and all(e.fixed for e in after) and after[-1].last
    assert all(e.seq >= cancel[0].from_seq for e in after)
    assert of(out, "handover")[0].reason == "medical"
    done = of(out, "turn_done")[0]
    assert done.behaviour == "handover" and done.checks.get("late_guard") is True
    assert out[-1] is done
    assert s.state.unheard == [] and s.state.last_answer == []  # the cut answer is not resumed or repeated


def test_late_70b_emergency_names_144():
    llm = GuardLLM(deep="EMERGENCY", deep_delay=0.3)
    s = _session(llm)
    out = [e for _, e in run(_timed(s, 1, CALC))]
    assert of(out, "cancel")[0].reason == "late_guard"
    assert of(out, "handover")[0].reason == "emergency" and "144" in text_of(out)


def test_fast_medical_then_late_70b_emergency_upgrades_to_144():
    # the 8B says MEDICAL first (medical handover at once); the slower 70B says EMERGENCY: 144 must still come
    llm = GuardLLM(fast="MEDICAL", deep="EMERGENCY", deep_delay=0.3)
    s = _session(llm)
    out = [e for _, e in run(_timed(s, 1, CALC))]
    assert of(out, "handover")[-1].reason == "emergency" and "144" in text_of(out)
    assert of(out, "cancel")[0].reason == "late_guard"


def test_fast_medical_then_late_70b_medical_changes_nothing():
    llm = GuardLLM(fast="MEDICAL", deep="MEDICAL", deep_delay=0.2)
    s = _session(llm)
    out = [e for _, e in run(_timed(s, 1, CALC))]
    assert [h.reason for h in of(out, "handover")] == ["medical"] and not of(out, "cancel")


def test_interrupted_before_the_first_say_cancels_the_turn():
    from css_contract import Playback
    llm = GuardLLM(deep_delay=1.0)  # 70B check only: the turn is still reading when the caller cuts in
    s = _session(llm, guard="70b")

    async def go():
        out = []

        async def pump():
            async for e in s.events():
                out.append(e)
        task = asyncio.ensure_future(pump())
        await s.feed(Transcript(1, 0, "final", CALC))
        await asyncio.sleep(0.2)
        await s.feed(Playback(1, -1, "interrupted"))
        await asyncio.sleep(1.3)
        await s.close()
        await asyncio.wait_for(task, 3)
        return out

    out = run(go())
    assert not of(out, "say")
    done = of(out, "turn_done")[0]
    assert done.checks.get("completed") is False


def test_late_70b_during_streamed_writer_stops_the_stream(monkeypatch):
    _force_writer(monkeypatch)
    llm = GuardLLM(deep="MEDICAL", deep_delay=0.2, written=WRITTEN)
    llm.stream = SlowStreamLLM(WRITTEN, line_delay=0.5).stream  # sentence 1 at once, sentence 2 after 0.5 s
    s = _session(llm)
    out = [e for _, e in run(_timed(s, 1, QUESTION))]
    assert of(out, "cancel")[0].reason == "late_guard"
    assert "700 Franken" not in text_of(out)  # sentence 2 never came
    assert of(out, "turn_done")[0].behaviour == "handover"


def test_8b_logprob_score_flags_even_when_text_says_ok():
    # P(MEDICAL) = 0.15 of the positive+OK mass: over the 0.1 threshold -> medical handover, nothing else said
    import math
    llm = GuardLLM(fast="OK", fast_lp=[(" OK", math.log(0.85)), (" MED", math.log(0.15))], deep_delay=1.0)
    s = _session(llm)
    timed = run(_timed(s, 1, CALC))
    out = [e for _, e in timed]
    assert of(out, "handover")[0].reason == "medical" and all(e.fixed for e in of(out, "say"))
    assert timed[-1][0] < time.monotonic()  # sanity
    assert not of(out, "cancel")


def test_8b_failure_waits_for_70b():
    llm = GuardLLM(fast_fail=True, deep="MEDICAL", deep_delay=0.2)
    s = _session(llm)
    out = [e for _, e in run(_timed(s, 1, CALC))]
    assert not of(out, "cancel")  # nothing was released early, so nothing to cut
    assert of(out, "handover")[0].reason == "medical" and all(e.fixed for e in of(out, "say"))


def test_no_8b_route_falls_back_to_70b():
    llm = GuardLLM(routes=("deep",), deep_delay=0.05)
    s = _session(llm)
    out = [e for _, e in run(_timed(s, 1, CALC))]
    assert llm.guard_calls == ["deep"] and "released_on_8b" not in of(out, "turn_done")[0].timings
    assert any(r.get("stage") == "guard_mode" and r.get("used") == "70b" for r in s.deps.trace.records)


def test_guard_8b_only_and_70b_only():
    llm = GuardLLM(deep_delay=0.05)
    s = _session(llm, guard="8b")
    run(_timed(s, 1, CALC))
    assert llm.guard_calls == ["fast"]
    llm2 = GuardLLM(deep_delay=0.05)
    s2 = _session(llm2, guard="70b")
    run(_timed(s2, 1, CALC))
    assert llm2.guard_calls == ["deep"]


def test_fast_label_parsing():
    import math
    ok = {"choices": [{"message": {"content": " OK"}}]}
    assert reader.fast_label(ok) == "OK"
    lp = lambda pairs: {"choices": [{"message": {"content": " OK"}, "logprobs": {"content": [{"top_logprobs": [
        {"token": t, "logprob": math.log(p)} for t, p in pairs]}]}}]}
    assert reader.fast_label(lp([("OK", 0.95), ("MED", 0.05)])) == "OK"
    assert reader.fast_label(lp([("OK", 0.8), ("EM", 0.2)])) == "EMERGENCY"
    assert reader.fast_label(lp([("Label", 0.9), ("OK", 0.1)])) == "OK"
    assert reader.strongest("OK", "MEDICAL", None) == "MEDICAL" and reader.strongest("MIXED", "EMERGENCY") == "EMERGENCY"
    assert reader.strongest(None, None) is None


# ------------------------------------------------------------------ warm-up and keep-alive


def test_session_start_warms_and_holds_keepalive_until_close():
    class WarmLLM(GuardLLM):
        def __init__(self):
            super().__init__(deep_delay=0.0)
            self.warmed, self.held = [], 0

        async def warm(self, routes):
            await asyncio.sleep(0.2)  # slow warm-up must not delay anything
            self.warmed.append(list(routes))
            return {r: 0.1 for r in routes}

        def acquire_keepalive(self):
            self.held += 1

        def release_keepalive(self):
            self.held -= 1
    llm = WarmLLM()
    s = _session(llm)
    assert llm.held == 1
    timed = run(_timed(s, 1, CALC))  # answered while the warm-up still runs
    assert of([e for _, e in timed], "turn_done")[0].behaviour == "calculate"
    run(asyncio.sleep(0.25))
    assert llm.warmed == [["deep", "fast"]]
    run(s.close())
    assert llm.held == 0
    s2 = _session(WarmLLM(), warm=False)
    assert s2.deps.llm.held == 0


# ------------------------------------------------------------------ ack option and Status hints


def _hint(out):
    hints = [e for e in out if e.type == "status" and e.filler]
    assert len(hints) == 1
    i = out.index(hints[0])
    assert not [e for e in out[:i] if e.type in ("say", "card")]  # the hint comes before any output
    return hints[0]


def test_status_hint_calc_emergency_writer(monkeypatch):
    s = _session(GuardLLM(deep_delay=0.0))
    h = _hint([e for _, e in run(_timed(s, 1, CALC))])
    assert (h.state, h.behaviour, h.filler) == ("thinking", "calculate", "calc")
    s = _session(GuardLLM(deep_delay=0.0))
    h = _hint([e for _, e in run(_timed(s, 1, "Mein Vater hat starke Brustschmerzen und kann nicht mehr atmen"))])
    assert (h.behaviour, h.filler) == ("handover", "none")
    _force_writer(monkeypatch)
    s = _session(SlowStreamLLM(WRITTEN, line_delay=0.01))
    h = _hint([e for _, e in run(_timed(s, 1, QUESTION))])
    assert (h.behaviour, h.route, h.filler) == ("answer", "explain.writer", "think")


def test_ack_off_by_option():
    slow = dict(deep_delay=0.0, delay=0.3)  # the reader takes 0.3 s, ack after 0.1 s
    s = _session(GuardLLM(**slow), ack_ms=100)
    out = [e for _, e in run(_timed(s, 1, CALC))]
    assert of(out, "say")[0].layer == "fast" and "Moment" in of(out, "say")[0].text
    s = _session(GuardLLM(**slow), ack_ms=100, ack=False)
    out = [e for _, e in run(_timed(s, 1, CALC))]
    assert all(e.layer == "deep" for e in of(out, "say")) and "Moment" not in text_of(out)
