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
    """Every reading goes to the writer path with the given cards."""
    def make_plan(r, st, ctx):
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
    assert done.behaviour == "answer" and done.timings["first_say_after_final"] < 250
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
