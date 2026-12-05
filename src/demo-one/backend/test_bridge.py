"""Tests for bridge.HarnessEngine. No model, no network, no audio device.

    python test_bridge.py            # or: python -m pytest test_bridge.py
    BRIDGE_LIVE=1 python test_bridge.py   # also the live test: real harness + Infomaniak 70B

The fake harness session replays scripted `css_contract` events; the fake voice "translates" by prefixing
"Dialäkt:" and the fake TTS returns silent WAVs, recording every text it was asked to speak, so the tests can
check that no Standard German sentence ever reaches the voice.
"""
from __future__ import annotations

import asyncio
import base64
import contextlib
import io
import os
import sys
import threading
import time
import types
import wave
from dataclasses import dataclass
from pathlib import Path

import httpx

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bridge  # noqa: E402
import dialect  # noqa: E402

bridge.TTS_BUSY_WAIT_S = 0.0  # a busy css-tts is not asked again here, except in the test of exactly that
from main import web_link as main_web_link  # noqa: E402
from bridge import DialectVoice, HarnessEngine, map_card, short_source, source_name, web_link  # noqa: E402
from css_contract import (  # noqa: E402
    Cancel, Card, Handover, Playback, Say, Status, Trace, Transcript, TurnDone,
)

DE0 = "Ihre Franchise beträgt 300 Franken."
DE1 = "Vom Rest zahlen Sie 10 Prozent, also 70 Franken."
DE2 = "Die CSS übernimmt 630 Franken."


# ---------------------------------------------------------------------- fakes

def silent_wav(seconds: float, rate: int = 16000) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(b"\x00\x00" * int(rate * seconds))
    return out.getvalue()


class FakeTTS:
    def __init__(self, seconds_per_word: float = 0.05, delays: dict[str, float] | None = None):
        self.texts: list[str] = []
        self.asked: list[str] = []
        self.spw = seconds_per_word
        self.delays = delays or {}

    def __call__(self, text: str, dialect: str) -> bytes:
        for key, d in self.delays.items():
            if key in text:
                time.sleep(d)
        self.texts.append(text)
        return silent_wav(self.spw * max(1, len(text.split())))

    def ask(self, text: str, dialect: str, seed: int | None = None, background: bool = False) -> bytes:
        """The fillers (`own_filler_pack`) and English: kept apart from `texts`, the answers' sentences."""
        self.asked.append(text)
        return silent_wav(0.3)


class FakeTranslator:
    name = "fake"

    def __init__(self, mode: str = "ok"):
        self.mode = mode
        self.calls: list[str] = []

    def __call__(self, text: str, dialect: str) -> str:
        self.calls.append(text)
        if self.mode == "raise":
            raise RuntimeError("down")
        if self.mode == "bad_numbers":
            return "Dialäkt: " + "".join(c for c in text if not c.isdigit())
        return "Dialäkt: " + text


@dataclass
class Prepared:
    text: str
    source: str = "fixed:test"


class FakePrepared:
    def __init__(self, dialect: str, table: dict[str, Prepared] | None = None):
        self.dialect = dialect
        self.table = table or {}

    def lookup(self, text: str):
        return self.table.get(text)

    def filler_texts(self):
        return {"ack": [("bs-mhm", "Mhm, jo.")], "think": [("bs-luege", "Momänt.")]}


class FakeHarness:
    """`script(h, ev)` is called for every fed event and may `emit` output events."""

    def __init__(self, script=None):
        self.fed: list = []
        self.q: asyncio.Queue = asyncio.Queue()
        self.script = script
        self.closed = False

    async def feed(self, ev) -> None:
        self.fed.append(ev)
        if self.script is not None:
            await self.script(self, ev)

    def emit(self, *evs) -> None:
        for ev in evs:
            self.q.put_nowait(ev)

    async def events(self):
        while True:
            ev = await self.q.get()
            if ev is None:
                return
            yield ev

    async def close(self) -> None:
        if not self.closed:
            self.closed = True
            self.q.put_nowait(None)


class Browser:
    def __init__(self):
        self.msgs: list[dict] = []
        self.t0 = time.monotonic()

    async def send(self, **msg) -> None:
        msg["_t"] = time.monotonic()
        self.msgs.append(msg)

    def types(self) -> list[str]:
        return [m["type"] for m in self.msgs]

    def of(self, kind: str) -> list[dict]:
        return [m for m in self.msgs if m["type"] == kind]

    async def wait_for(self, kind: str, timeout: float = 5.0, **match) -> dict:
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            for m in self.msgs:
                if m["type"] == kind and all(m.get(k) == v for k, v in match.items()):
                    return m
            await asyncio.sleep(0.01)
        raise AssertionError(f"no {kind} {match} in {self.types()}")


def make(script=None, translator=None, tts=None, prepared_table=None, filler_after_s=0.1):
    b = Browser()
    h = FakeHarness(script)
    voice = DialectVoice(translators=[translator or FakeTranslator()], tts=tts or FakeTTS(),
                         prepared=lambda d: FakePrepared(d, prepared_table))
    eng = HarnessEngine(b.send, dialect="bs", session_factory=lambda cfg, deps: h, deps=types.SimpleNamespace(),
                        voice=voice, filler_after_s=filler_after_s)
    return eng, h, b, voice


def answer_script(says=(DE0, DE1, DE2), route="calculate", delay=0.0, cards=True):
    async def script(h: FakeHarness, ev) -> None:
        if isinstance(ev, Transcript) and ev.kind == "final":
            tid = ev.turn_id

            async def go():
                h.emit(Status(tid, "thinking"), Trace(tid, "read", {"route": route, "emergency": route == "emergency"}))
                if delay:
                    await asyncio.sleep(delay)
                if cards:
                    h.emit(Card(tid, "cost_split", {"bill": 1000, "franchise_open": 300, "franchise_part": 300, "copay": 70,
                                                    "hospital": 0, "patient": 370, "insurer": 630, "year": 2026,
                                                    "assumptions": [], "inputs": {"franchise": 300, "franchise_used": 0,
                                                                                  "copay_used": 0, "copay_cap": 700}}))
                for i, s in enumerate(says):
                    h.emit(Say(tid, i, s, numbers=(), last=i == len(says) - 1))
                h.emit(TurnDone(tid, "calculate", {"completed": True}))
            asyncio.ensure_future(go())
    return script


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, 20))


# ---------------------------------------------------------------------- tests

def test_flow_ui_before_say_and_order():
    async def main():
        eng, h, b, voice = make(answer_script(), filler_after_s=1.0)
        await eng.start()
        await b.wait_for("fillers")  # voiced by the voice first (css-tts), then sent
        await eng.on_transcript(1, "Franchise 300, Rechnung 1000, was zahle ich", "de", final=False)
        await eng.on_commit(1)
        await b.wait_for("done", turn=1)
        await eng.close()
        t = b.types()
        assert t[0] == "fillers" and b.msgs[0]["dialect"] == "bs" and "ack" in b.msgs[0]["clips"]
        assert t.index("ui") < t.index("say"), t
        ui = b.of("ui")[0]
        assert ui["replace"] is True and [c["type"] for c in ui["cards"]] == ["cost_split", "progress"]
        says = b.of("say")
        assert [s["seq"] for s in says] == [0, 1, 2]
        assert [s["text_de"] for s in says] == [DE0, DE1, DE2]
        assert all(s["text"].startswith("Dialäkt:") and s["mime"] == "audio/wav" for s in says)
        assert all(base64.b64decode(s["audio"])[:4] == b"RIFF" for s in says)
        assert [s["last"] for s in says] == [False, False, True]
        assert t[-1] == "done" and "filler" not in t  # the answer came before the filler hint
        # harness input: SessionStart, then only the final (the snapshot is not fed as `stable`)
        kinds = [(type(e).__name__, getattr(e, "kind", "")) for e in h.fed if not isinstance(e, Playback)]
        assert kinds[:2] == [("SessionStart", ""), ("Transcript", "final")], kinds
        assert h.fed[1].text == "Franchise 300, Rechnung 1000, was zahle ich"
        assert h.fed[0].dialect == "bs"
    run(main())


def test_filler_hint_timing_and_kind():
    async def main():
        eng, h, b, _ = make(answer_script(delay=0.4), filler_after_s=0.15)
        await eng.start()
        await eng.on_text(1, "Franchise 300 und Rechnung 1000?")
        t_commit = time.monotonic()
        f = await b.wait_for("filler", turn=1)
        assert f["kind"] == "calc"
        assert 0.12 <= f["_t"] - t_commit <= 0.38, f["_t"] - t_commit  # before the say at 0.4 s
        await b.wait_for("done", turn=1)
        assert len(b.of("filler")) == 1
        assert b.types().index("filler") < b.types().index("say")
        await eng.close()
    run(main())


def test_no_filler_for_emergency():
    async def main():
        eng, h, b, _ = make(answer_script(says=("Rufen Sie sofort 144 an.",), route="emergency", delay=0.3, cards=False),
                            filler_after_s=0.1)
        await eng.start()
        await eng.on_text(1, "Mein Vater hat Brustschmerzen und bekommt keine Luft")
        await b.wait_for("done", turn=1)
        assert "filler" not in b.types()
        await eng.close()
    run(main())


def test_status_mapping():
    async def main():
        eng, h, b, _ = make(answer_script())
        await eng.start()
        await eng.on_text(1, "Franchise 300 und Rechnung 1000?")
        await b.wait_for("done", turn=1)
        steps = [m["step"] for m in b.of("status")]
        assert "calc" in steps and all(s in ("listen", "search", "calc", "answer") for s in steps)
        await eng.close()
    run(main())


def test_cancel_drops_unsent_sentences():
    async def script(h, ev):
        if isinstance(ev, Transcript) and ev.kind == "final":
            async def go():
                h.emit(Say(1, 0, DE0), Say(1, 1, DE1), Say(1, 2, DE2, last=True))
                await asyncio.sleep(0.15)
                h.emit(Cancel(1, 1), TurnDone(1, "calculate", {"completed": False}))
            asyncio.ensure_future(go())

    async def main():
        tts = FakeTTS(delays={"Rest": 0.5, "CSS": 0.5})  # sentences 1 and 2 are slow to render
        eng, h, b, _ = make(script, tts=tts)
        await eng.start()
        await eng.on_text(1, "Was zahle ich?")
        await b.wait_for("done", turn=1)
        await asyncio.sleep(0.6)  # the slow renders finish after the cancel: still nothing is sent
        assert [s["seq"] for s in b.of("say")] == [0]
        assert b.of("cancel") == [{"type": "cancel", "turn": 1, "from_seq": 1, "reason": "",
                                   "_t": b.of("cancel")[0]["_t"]}]
        assert b.types().index("cancel") < b.types().index("done")
        await eng.close()
    run(main())


def test_late_guard_cancel_then_handover_says_are_sent():
    """Contract v0.1.4: Cancel(reason="late_guard") cuts the answer; the handover Says after it still go out."""
    async def script(h, ev):
        if isinstance(ev, Transcript) and ev.kind == "final":
            async def go():
                h.emit(Say(1, 0, DE0), Say(1, 1, DE1))
                await asyncio.sleep(0.15)
                h.emit(Cancel(1, 1, reason="late_guard"), Say(1, 2, DE2, last=True),
                       TurnDone(1, "handover", {"completed": True}))
            asyncio.ensure_future(go())

    async def main():
        tts = FakeTTS(delays={"Rest": 0.5})  # sentence 1 is still rendering when the cancel comes
        eng, h, b, _ = make(script, tts=tts)
        await eng.start()
        await eng.on_text(1, "Was zahle ich?")
        await b.wait_for("done", turn=1)
        assert [s["seq"] for s in b.of("say")] == [0, 2]
        c = b.of("cancel")[0]
        assert (c["from_seq"], c["reason"]) == (1, "late_guard")
        assert b.types().index("cancel") < [i for i, m in enumerate(b.msgs) if m["type"] == "say"][1]
        await eng.close()
    run(main())


def test_harness_filler_hint_think_sends_filler_at_once():
    async def script(h, ev):
        if isinstance(ev, Transcript) and ev.kind == "final":
            async def go():
                h.emit(Status(1, "thinking", behaviour="answer", route="explain.writer", filler="think"))
                await asyncio.sleep(0.4)
                h.emit(Say(1, 0, DE0, last=True), TurnDone(1, "answer", {"completed": True}))
            asyncio.ensure_future(go())

    async def main():
        eng, h, b, _ = make(script)
        await eng.start()
        await eng.on_text(1, "Erklären Sie mir das?")
        f = await b.wait_for("filler", turn=1, timeout=0.3)  # well before the 1.0 s timer
        assert f["kind"] == "think"
        await b.wait_for("done", turn=1)
        assert len(b.of("filler")) == 1
        await eng.close()
    run(main())


def test_harness_filler_hint_none_sends_no_filler():
    async def script(h, ev):
        if isinstance(ev, Transcript) and ev.kind == "final":
            async def go():
                h.emit(Status(1, "thinking", behaviour="handover", route="emergency", filler="none"))
                await asyncio.sleep(1.3)
                h.emit(Say(1, 0, DE0, last=True), TurnDone(1, "handover", {"completed": True}))
            asyncio.ensure_future(go())

    async def main():
        eng, h, b, _ = make(script)
        await eng.start()
        await eng.on_text(1, "Was zahle ich?")
        await b.wait_for("done", turn=1, timeout=4)
        assert not b.of("filler")
        await eng.close()
    run(main())


def test_interrupt_maps_heard_dialect_words_back_to_standard_german():
    async def main():
        tts = FakeTTS(seconds_per_word=2.0)  # long audio: the playback estimate has not finished anything yet
        eng, h, b, _ = make(answer_script(says=(DE0, DE1)), tts=tts)
        await eng.start()
        await eng.on_text(1, "Was zahle ich?")
        await b.wait_for("done", turn=1)
        s0, s1 = b.of("say")
        heard = s0["text"] + " " + " ".join(s1["text"].split()[:3])
        await eng.on_interrupt({"type": "interrupt", "turn": 1, "heard": heard, "spoken_ms": 4000})
        pb = [e for e in h.fed if isinstance(e, Playback)]
        fin = [e for e in pb if e.kind == "finished"]
        cut = [e for e in pb if e.kind == "interrupted"]
        assert [(e.say_seq, e.heard_text) for e in fin] == [(0, DE0)], pb
        n_gsw, de = len(s1["text"].split()), DE1.split()
        assert [(e.say_seq, e.heard_text) for e in cut] == [(1, " ".join(de[:round(len(de) * 3 / n_gsw)]))], pb
        await asyncio.sleep(0.3)
        assert not [e for e in h.fed if isinstance(e, Playback) and e.say_seq == 1 and e.kind == "finished"]
        await eng.close()
    run(main())


def test_interrupt_before_a_sentence_was_sent_cancels_the_rest():
    async def script(h, ev):
        if isinstance(ev, Transcript) and ev.kind == "final":
            h.emit(Say(1, 0, DE0), Say(1, 1, DE1, last=True))
        if isinstance(ev, Playback) and ev.kind == "interrupted":
            h.emit(Cancel(1, ev.say_seq), TurnDone(1, "calculate", {"completed": False}))

    async def main():
        tts = FakeTTS(seconds_per_word=1.0, delays={"Rest": 0.6})
        eng, h, b, _ = make(script, tts=tts)
        await eng.start()
        await eng.on_text(1, "Was zahle ich?")
        s0 = await b.wait_for("say", turn=1)
        await eng.on_interrupt({"turn": 1, "heard": s0["text"], "spoken_ms": 2000})
        await b.wait_for("done", turn=1)
        await asyncio.sleep(0.7)
        assert [s["seq"] for s in b.of("say")] == [0]
        cut = [e for e in h.fed if isinstance(e, Playback) and e.kind == "interrupted"]
        assert [(e.say_seq, e.heard_text) for e in cut] == [(1, "")]
        await eng.close()
    run(main())


def test_playback_estimate_reports_finished_sentences():
    async def main():
        eng, h, b, _ = make(answer_script(says=(DE0, DE1)), tts=FakeTTS(seconds_per_word=0.01))
        await eng.start()
        await eng.on_text(1, "Was zahle ich?")
        await b.wait_for("done", turn=1)
        fin: list = []
        for _ in range(60):  # ~0.6 s of audio + slack; polled, so a loaded machine does not fail it
            await asyncio.sleep(0.05)
            fin = sorted(e.say_seq for e in h.fed if isinstance(e, Playback) and e.kind == "finished")
            if fin == [0, 1]:
                break
        assert fin == [0, 1], fin
        await eng.close()
    run(main())


def test_no_playback_estimate_for_a_browser_that_reports_playback():
    """`config.playback`: the browser may hold the first sentence while the caller goes on after a commit. Nothing
    counts as heard before the browser says so, so the empty interrupt that follows finds nothing heard."""
    async def main():
        eng, h, b, _ = make(answer_script(says=(DE0, DE1)), tts=FakeTTS(seconds_per_word=0.01))
        eng.browser_reports_playback()
        await eng.start()
        await eng.on_text(1, "Was zahle ich?")
        await b.wait_for("done", turn=1)
        await asyncio.sleep(0.8)  # the estimate would have reported both sentences as finished (~0.6 s)
        assert [e for e in h.fed if isinstance(e, Playback)] == [], h.fed
        # the browser's own report still counts
        await eng.on_playback({"type": "playback", "turn": 1, "seq": 0, "kind": "started"})
        assert [(e.say_seq, e.kind) for e in h.fed if isinstance(e, Playback)] == [(0, "started")]
        await eng.close()
    run(main())


def test_no_standard_german_audio_when_translation_fails():
    for mode in ("raise", "bad_numbers"):
        async def main():
            tts = FakeTTS()
            eng, h, b, _ = make(answer_script(says=(DE0, DE1)), translator=FakeTranslator(mode), tts=tts)
            await eng.start()
            await eng.on_text(1, "Was zahle ich?")
            await b.wait_for("done", turn=1)
            s0, s1 = b.of("say")
            assert s0["text"] == bridge.FALLBACK_SCREEN["bs"] and s0["text_de"] == DE0 and s0["audio"]
            assert s1["text"] == "" and s1["audio"] is None and s1["text_de"] == DE1  # caption only
            assert tts.texts == [bridge.FALLBACK_SCREEN["bs"]] * 2 or tts.texts == [bridge.FALLBACK_SCREEN["bs"]]
            assert not any(de in t for t in tts.texts for de in (DE0, DE1))
            await eng.close()
        run(main())


def test_echoed_standard_german_counts_as_failure():
    class Echo(FakeTranslator):
        def __call__(self, text, dialect):
            return text

    async def main():
        tts = FakeTTS()
        eng, h, b, _ = make(answer_script(says=(DE1,)), translator=Echo(), tts=tts)
        await eng.start()
        await eng.on_text(1, "Was zahle ich?")
        await b.wait_for("done", turn=1)
        assert b.of("say")[0]["text"] == bridge.FALLBACK_SCREEN["bs"]
        assert DE1 not in tts.texts
        await eng.close()
    run(main())


class _EchoOnce(FakeTranslator):
    """Echoes the Standard German on the first try; the second try after an echo (`echoed=True`) gives dialect,
    or echoes again with `always`."""
    echo_retry = True

    def __init__(self, always: bool = False):
        super().__init__()
        self.always = always
        self.retries = 0

    def __call__(self, text, dialect, echoed=False):
        self.calls.append(text)
        self.retries += echoed
        if echoed and not self.always:
            return "Vom Räscht zahlsch 10 Prozänt, also 70 Franke."
        return text


def test_an_echo_gets_one_more_try_and_its_dialect_is_spoken():
    async def main():
        tr, tts = _EchoOnce(), FakeTTS()
        eng, h, b, _ = make(answer_script(says=(DE1,)), translator=tr, tts=tts)
        await eng.start()
        await eng.on_text(1, "Was zahle ich?")
        await b.wait_for("done", turn=1)
        s = b.of("say")[0]
        assert s["text"] == "Vom Räscht zahlsch 10 Prozänt, also 70 Franke." and s["text_de"] == DE1 and s["audio"]
        assert tr.retries == 1 and bridge.FALLBACK_SCREEN["bs"] not in tts.texts
        await eng.close()
    run(main())


def test_two_echoes_still_give_the_fallback():
    async def main():
        tr, tts = _EchoOnce(always=True), FakeTTS()
        eng, h, b, _ = make(answer_script(says=(DE1,)), translator=tr, tts=tts)
        await eng.start()
        await eng.on_text(1, "Was zahle ich?")
        await b.wait_for("done", turn=1)
        assert b.of("say")[0]["text"] == bridge.FALLBACK_SCREEN["bs"]
        assert tr.retries == 1 and len(tr.calls) == 2 and DE1 not in tts.texts  # one more try, not a loop
        await eng.close()
    run(main())


def test_the_echo_retry_keeps_the_number_guard():
    """The second try goes through the same guard: a dialect reply that loses a number is not spoken."""
    class LosesNumbers(_EchoOnce):
        def __call__(self, text, dialect, echoed=False):
            self.calls.append(text)
            return "Vom Räscht zahlsch e paar Prozänt." if echoed else text

    voice = DialectVoice(translators=[LosesNumbers()], tts=FakeTTS(), prepared=lambda d: FakePrepared(d))
    assert voice._translate(DE1, "vs") is None


class _GatewayClient:
    """The gateway: echoes the sentence unless the system prompt asks for no copy (the second try)."""
    def __init__(self):
        self.bodies: list[dict] = []

    def post(self, url, json=None, **k):
        self.bodies.append(json)
        system, text = json["messages"][0]["content"], json["messages"][-1]["content"]
        out = "Iri Franchise isch 300 Franke." if bridge.GatewayTranslator.NO_COPY in system else text
        return types.SimpleNamespace(status_code=200, json=lambda: {"choices": [{"message": {"content": out}}]})


def test_the_gateway_translator_retries_an_echo_with_other_examples():
    tr = bridge.GatewayTranslator(settings=("https://x.test/v1", "k", "m"), client=_GatewayClient())
    tr._shots_for = lambda d: [(f"Ihre Franchise ist Satz {i}.", f"Iri Franchise isch Satz {i}.",
                                {"ihre", "franchise", "ist", "satz", str(i)}) for i in range(6)]
    first, again = tr.messages(DE0, "vs"), tr.messages(DE0, "vs", echoed=True)
    users = lambda m: [x["content"] for x in m[1:-1] if x["role"] == "user"]
    assert not set(users(first)) & set(users(again)) and len(users(again)) == 3  # other examples
    assert tr.NO_COPY in again[0]["content"] and tr.NO_COPY not in first[0]["content"]
    voice = DialectVoice(translators=[tr], tts=FakeTTS(), prepared=lambda d: FakePrepared(d))
    assert voice._translate(DE0, "vs") == ("Iri Franchise isch 300 Franke.", "api")
    assert len(tr._client.bodies) == 2


def test_the_echo_retry_needs_a_second_of_the_sentence_left():
    tr = _EchoOnce()
    voice = DialectVoice(translators=[tr], tts=FakeTTS(), prepared=lambda d: FakePrepared(d))
    assert voice._translate_one(tr, DE1, "vs", time.monotonic() + 0.5) is None and tr.retries == 0  # nearly used up
    assert voice._translate_one(tr, DE1, "vs", time.monotonic() + 5.0)[0].startswith("Vom Räscht") and tr.retries == 1


def test_the_gateway_reply_loses_its_outer_quotation_marks():
    class Quoting(_GatewayClient):
        def __init__(self, out):
            super().__init__()
            self.out = out

        def post(self, url, json=None, **k):
            self.bodies.append(json)
            return types.SimpleNamespace(status_code=200, json=lambda: {"choices": [{"message": {"content": self.out}}]})

    for out in ('"Iri Franchise isch 300 Franke."', "„Iri Franchise isch 300 Franke.“", "«Iri Franchise isch 300 Franke.»",
                "'Iri Franchise isch 300 Franke.'"):
        tr = bridge.GatewayTranslator(settings=("https://x.test/v1", "k", "m"), client=Quoting(out))
        assert tr(DE0, "vs") == "Iri Franchise isch 300 Franke.", out
    tr = bridge.GatewayTranslator(settings=("https://x.test/v1", "k", "m"), client=Quoting('"Iri" Franchise isch 300.'))
    assert tr(DE0, "vs") == '"Iri" Franchise isch 300.'  # not a pair around the whole reply: left alone
    # a quoted echo is an echo, so it gets the second try
    tr = bridge.GatewayTranslator(settings=("https://x.test/v1", "k", "m"), client=Quoting(f'"{DE0}"'))
    voice = DialectVoice(translators=[tr], tts=FakeTTS(), prepared=lambda d: FakePrepared(d))
    assert voice._translate(DE0, "vs") is None and len(tr._client.bodies) == 2


def test_the_echo_retry_without_any_examples_still_asks_differently():
    """No few-shot pool on this machine (the usual case): both requests are system + sentence, and only the
    no-copy instruction tells them apart."""
    tr = bridge.GatewayTranslator(settings=("https://x.test/v1", "k", "m"), client=_GatewayClient())
    tr.POOL = Path("/nonexistent/train.jsonl")
    first, again = tr.messages(DE0, "vs"), tr.messages(DE0, "vs", echoed=True)
    assert [m["role"] for m in first] == [m["role"] for m in again] == ["system", "user"]
    assert first[1] == again[1] == {"role": "user", "content": DE0}
    assert again[0]["content"] == first[0]["content"] + tr.NO_COPY
    assert "ohne Anführungszeichen" in again[0]["content"] and "ohne Kommentar" in again[0]["content"]
    voice = DialectVoice(translators=[tr], tts=FakeTTS(), prepared=lambda d: FakePrepared(d))
    assert voice._translate(DE0, "vs") == ("Iri Franchise isch 300 Franke.", "api")
    assert [b["messages"] for b in tr._client.bodies] == [first, again]


def test_prepared_hit_skips_translator():
    table = {DE0: Prepared("Iri Franchise isch 300 Franke."), DE2: Prepared("D CSS zahlt 630 Franke.")}

    async def main():
        tr, tts = FakeTranslator(), FakeTTS()
        eng, h, b, _ = make(answer_script(says=(DE0, DE1, DE2)), translator=tr, tts=tts, prepared_table=table)
        await eng.start()
        await eng.on_text(1, "Was zahle ich?")
        await b.wait_for("done", turn=1)
        s0, s1, s2 = b.of("say")
        assert s0["text"] == "Iri Franchise isch 300 Franke." and s0["audio"]
        assert s2["text"] == "D CSS zahlt 630 Franke."
        assert tr.calls == [DE1]
        assert tts.texts == ["Iri Franchise isch 300 Franke.", "Dialäkt: " + DE1, "D CSS zahlt 630 Franke."]  # all voiced
        await eng.close()
    run(main())


def test_resume_keeps_listening_and_commit_uses_last_snapshot():
    async def main():
        eng, h, b, _ = make(answer_script())
        await eng.start()
        await eng.on_transcript(1, "Meine Franchise ist 300", "de", final=False)
        await eng.on_resume(1)
        await eng.on_transcript(1, "Meine Franchise ist 300 und die Rechnung 1000", "de", final=False)
        await asyncio.sleep(0.2)
        assert "say" not in b.types() and "filler" not in b.types()  # nothing before commit
        await eng.on_commit(1)
        await b.wait_for("done", turn=1)
        tr = [e for e in h.fed if isinstance(e, Transcript)]
        assert [e.kind for e in tr] == ["final"]  # no speculative read per pause
        assert tr[-1].text == "Meine Franchise ist 300 und die Rechnung 1000"
        await eng.close()
    run(main())


def test_harness_ack_is_never_spoken():
    async def script(h, ev):
        if isinstance(ev, Transcript) and ev.kind == "final":
            h.emit(Say(1, 0, "Einen Moment bitte.", fixed=True, layer="fast"), Say(1, 1, DE0, last=True),
                   TurnDone(1, "answer", {}))

    async def main():
        tts = FakeTTS()
        eng, h, b, _ = make(script, tts=tts)
        await eng.start()
        await eng.on_text(1, "Was ist die Franchise?")
        await b.wait_for("done", turn=1)
        assert [s["text_de"] for s in b.of("say")] == [DE0]
        assert b.of("filler")[0]["kind"] == "think"
        await eng.close()
    run(main())


def test_handover_card_and_empty_commit():
    async def script(h, ev):
        if isinstance(ev, Transcript) and ev.kind == "final":
            h.emit(Say(1, 0, "Ich verbinde Sie mit einer Fachperson.", fixed=True, last=True),
                   Handover(1, "medical", "", True), TurnDone(1, "handover", {}))

    async def main():
        eng, h, b, _ = make(script)
        await eng.start()
        await eng.on_text(1, "Ich habe Bauchschmerzen, was soll ich nehmen?")
        await b.wait_for("done", turn=1)
        assert [c["type"] for m in b.of("ui") for c in m["cards"]] == ["handover"]
        await eng.on_transcript(2, "", "de", final=True)  # STT heard nothing
        await b.wait_for("done", turn=2)
        await eng.close()
    run(main())


def test_commit_without_a_transcript_ends_the_turn():
    """The snapshot's STT failed (no on_transcript): the commit must still end the turn, and not silently: an
    `error` the client can show ("please say it again") comes before the `done`."""
    async def main():
        eng, h, b, _ = make(answer_script())
        await eng.start()
        await eng.on_commit(7)
        await b.wait_for("done", turn=7)
        assert not [e for e in h.fed if isinstance(e, Transcript)]
        err = b.of("error")
        assert len(err) == 1 and (err[0]["turn"], err[0]["code"]) == (7, "stt_failed") and "noch einmal" in err[0]["message"]
        assert b.types().index("error") < b.types().index("done")
        # speech-to-text ran and found no speech (noise): nothing to answer and nothing to report
        await eng.on_transcript(8, "", "de", final=False)
        await eng.on_commit(8)
        await b.wait_for("done", turn=8)
        assert len(b.of("error")) == 1
        await eng.close()

        fr = HarnessEngine(b.send, dialect="bs", lang="fr", session_factory=lambda cfg, deps: FakeHarness(),
                           deps=types.SimpleNamespace(), voice=make()[3])
        await fr.start()
        await fr.on_commit(1)
        assert "répéter" in b.of("error")[-1]["message"]
        await fr.close()
    run(main())


def test_late_guard_drops_an_unsent_sentence_below_from_seq():
    """The harness estimated sentence 0 as played and cancels from 1, but sentence 0 is still rendering."""
    async def script(h, ev):
        if isinstance(ev, Transcript) and ev.kind == "final":
            async def go():
                h.emit(Say(1, 0, DE0))
                await asyncio.sleep(0.1)
                h.emit(Cancel(1, 1, reason="late_guard"), Say(1, 1, DE2, last=True),
                       TurnDone(1, "handover", {"completed": True}))
            asyncio.ensure_future(go())

    async def main():
        tts = FakeTTS(delays={"Franchise": 0.5})  # sentence 0 renders slowly
        eng, h, b, _ = make(script, tts=tts)
        await eng.start()
        await eng.on_text(1, "Was zahle ich?")
        await b.wait_for("done", turn=1)
        await asyncio.sleep(0.6)
        assert [s["text_de"] for s in b.of("say")] == [DE2]  # only the handover sentence
        await eng.close()
    run(main())


def test_browser_playback_interrupted_then_interrupt_keeps_the_heard_words():
    """The browser sends playback(interrupted) just before interrupt(heard): the heard words must reach the harness."""
    async def main():
        tts = FakeTTS(seconds_per_word=2.0)
        eng, h, b, _ = make(answer_script(says=(DE0, DE1)), tts=tts)
        await eng.start()
        await eng.on_text(1, "Was zahle ich?")
        await b.wait_for("done", turn=1)
        s0, s1 = b.of("say")
        await eng.on_playback({"type": "playback", "turn": 1, "seq": 0, "kind": "finished"})
        await eng.on_playback({"type": "playback", "turn": 1, "seq": 1, "kind": "interrupted"})
        heard = s0["text"] + " " + " ".join(s1["text"].split()[:3])
        await eng.on_interrupt({"type": "interrupt", "turn": 1, "heard": heard, "spoken_ms": 4000})
        cut = [e for e in h.fed if isinstance(e, Playback) and e.kind == "interrupted"]
        assert len(cut) == 1 and cut[0].say_seq == 1 and cut[0].heard_text, cut
        await eng.close()
    run(main())


def test_interrupt_before_any_sentence_tells_the_harness():
    async def main():
        eng, h, b, _ = make(answer_script(delay=1.0))  # the harness is still reading
        await eng.start()
        await eng.on_text(1, "Was zahle ich?")
        await asyncio.sleep(0.1)
        await eng.on_interrupt({"type": "interrupt", "turn": 1, "heard": "", "spoken_ms": 0})
        pb = [e for e in h.fed if isinstance(e, Playback)]
        assert [(e.say_seq, e.kind) for e in pb] == [(-1, "interrupted")]
        await asyncio.sleep(1.2)
        assert not b.of("say")  # nothing of the withdrawn turn is sent
        await eng.close()
    run(main())


def test_short_echo_is_never_spoken():
    class Echo(FakeTranslator):
        def __call__(self, text, dialect):
            return text

    async def main():
        tts = FakeTTS()
        eng, h, b, _ = make(answer_script(says=("Wie bitte?",)), translator=Echo(), tts=tts)
        await eng.start()
        await eng.on_text(1, "Hm?")
        await b.wait_for("done", turn=1)
        assert "Wie bitte?" not in tts.texts
        await eng.close()
    run(main())


def test_infomaniak_gateway_listed_once(monkeypatch=None):
    from css_deps import llm as llm_mod
    base = "https://api.example.test/2/ai/1/openai/v1"
    orig = (bridge.infomaniak_settings, llm_mod.default_gateways, bridge._DEPS)
    try:
        bridge.infomaniak_settings = lambda: (base, "k", "m")
        llm_mod.default_gateways = lambda *a, **k: [
            llm_mod.Gateway("infomaniak", base + "/", lambda: "k", {"deep": "m", "fast": ""}),
            llm_mod.Gateway("keera", "https://keera.example.test/v1", lambda: None, {"deep": "d", "fast": "f"})]
        bridge._DEPS = None
        deps = bridge.build_deps()
        names = [g.name for g in deps.llm.gateways] if hasattr(deps.llm, "gateways") else list(deps.llm.status())
        assert names.count("infomaniak") == 1 and "keera" in names, names
    finally:
        bridge.infomaniak_settings, llm_mod.default_gateways, bridge._DEPS = orig


class _Env:
    """Sets and removes environment variables for one test, and puts back what was there."""

    def __init__(self, **values: str | None):
        self.values, self.old = values, {}

    def __enter__(self):
        for k, v in self.values.items():
            self.old[k] = os.environ.get(k)
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        return self

    def __exit__(self, *exc):
        for k, v in self.old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def test_llm_endpoint_answers_first_and_infomaniak_gets_no_foreign_model():
    """The LLM_* endpoint (the hackathon template's names) is first, Infomaniak the failover; BRIDGE_GATEWAY turns
    it around. LLM_FAST_NAME is a model of the LLM_* endpoint and is never sent to Infomaniak."""
    from css_deps import llm as llm_mod
    inf, env_base = "https://api.example.test/2/ai/1/openai/v1", "https://gateway.example.test/api/v1"
    orig = (bridge.infomaniak_settings, llm_mod.default_gateways, bridge._DEPS)
    rest = lambda *a, **k: [  # noqa: E731
        llm_mod.Gateway("env", env_base, lambda: "k", {"deep": "apertus-v1-5-70b", "fast": "apertus-v1-5-8b"}),
        llm_mod.Gateway("cscs", "https://cscs.example.test/v1", lambda: None, {"deep": "", "fast": ""})]
    try:
        bridge.infomaniak_settings = lambda: (inf, "k", "m")
        llm_mod.default_gateways = rest
        for first, want in (("env", ["env", "infomaniak", "cscs"]), ("infomaniak", ["infomaniak", "env", "cscs"]),
                            (None, ["env", "infomaniak", "cscs"])):
            with _Env(LLM_BASE_URL=env_base + "/", LLM_API_KEY="k", LLM_NAME="apertus-v1-5-70b",
                      LLM_FAST_NAME="apertus-v1-5-8b", BRIDGE_GATEWAY=first, INFOMANIAK_FAST_MODEL=None):
                bridge._DEPS = None
                gws = bridge.build_deps().llm.gateways
                assert [g.name for g in gws] == want, (first, [g.name for g in gws])
                assert next(g for g in gws if g.name == "infomaniak").models == {"deep": "m", "fast": ""}
                assert [u for u, _, _ in bridge.translator_settings()] == [
                    {"env": env_base, "infomaniak": inf}[n] for n in want if n != "cscs"]
        with _Env(LLM_BASE_URL=None, LLM_API_KEY=None, BRIDGE_GATEWAY=None):  # no LLM_* endpoint: Infomaniak leads
            bridge._DEPS = None
            assert [g.name for g in bridge.build_deps().llm.gateways][0] == "infomaniak"
            assert [u for u, _, _ in bridge.translator_settings()] == [inf]
        bridge.infomaniak_settings = lambda: None
        with _Env(LLM_BASE_URL=env_base, LLM_API_KEY="k", LLM_NAME=None, BRIDGE_GATEWAY=None):
            assert bridge.translator_settings() == [(env_base, "k", "apertus-v1-5-70b")]  # a translator without Infomaniak
            assert bridge.GatewayTranslator().ready
        with _Env(LLM_BASE_URL=None, LLM_API_KEY=None):
            assert bridge.translator_settings() == [] and not bridge.GatewayTranslator().ready
    finally:
        bridge.infomaniak_settings, llm_mod.default_gateways, bridge._DEPS = orig


class _Reply:
    def __init__(self, status: int, content: bytes = b"", data: dict | None = None, headers: dict | None = None):
        self.status_code, self.content, self._data, self.headers = status, content, data, headers or {}

    def json(self):
        return self._data


def test_an_llm_endpoint_that_is_infomaniak_is_one_entry_with_its_own_settings():
    """LLM_BASE_URL pointing at Infomaniak itself: the entry with the key and models given there is used, once."""
    from css_deps import llm as llm_mod
    inf = "https://api.example.test/2/ai/1/openai/v1"
    env_gw = llm_mod.Gateway("env", inf + "/", lambda: "k", {"deep": "named-here", "fast": ""})
    cscs = llm_mod.Gateway("cscs", "https://cscs.example.test/v1", lambda: None, {"deep": "", "fast": ""})
    inf_gw = llm_mod.Gateway("infomaniak", inf, lambda: "k2", {"deep": "m", "fast": ""})
    assert [g.name for g in bridge.order_gateways(inf_gw, [env_gw, cscs], inf, "env")] == ["env", "cscs"]
    assert [g.name for g in bridge.order_gateways(inf_gw, [env_gw, cscs], inf, "infomaniak")] == ["infomaniak", "cscs"]


def test_own_fillers_come_from_the_text_table_and_an_empty_pack_is_not_kept():
    """css-tts speaks the filler texts of the prepared table."""
    class Texts(FakePrepared):
        def filler_texts(self):
            return {"ack": [("mhm", "Mhm.")], "think": [("luege", "Ich lueg grad.")]}

    class Voice:
        away = False

        def __init__(self):
            self.asked: list[str] = []

        def ask(self, text, dialect, seed=None, background=False):
            self.asked.append(text)
            return silent_wav(0.2)

    tts = Voice()
    voice = bridge.DialectVoice(translators=[], tts=tts, prepared=lambda d: Texts({}))
    pack = voice.own_filler_pack("bs")
    assert pack and [i for i, _, _ in pack["ack"]] == ["mhm"] and tts.asked == ["Mhm.", "Ich lueg grad."]
    assert voice.own_filler_pack("bs") is pack and len(tts.asked) == 2  # kept

    class NoTexts(FakePrepared):
        def filler_texts(self):
            return {"ack": []}

    empty = bridge.DialectVoice(translators=[], tts=Voice(), prepared=lambda d: NoTexts({}))
    assert empty.own_filler_pack("bs") is None and "bs" not in empty._own_fillers


def test_gateway_translator_tries_the_next_endpoint():
    class Client:
        def __init__(self):
            self.urls: list[str] = []

        def post(self, url, json=None, headers=None):
            self.urls.append(url)
            if "first" in url:
                return _Reply(429)
            assert json["model"] == "m2" and headers == {"Authorization": "Bearer k2"}
            return _Reply(200, data={"choices": [{"message": {"content": "Iri Franchise isch 300 Franke.\nmehr"}}]})

    client = Client()
    first = bridge.GatewayTranslator(("https://first.test/v1", "k1", "m1"), client=client, name="api")
    second = bridge.GatewayTranslator(("https://second.test/v1", "k2", "m2"), client=client, name="api-2")
    first._pool = second._pool = {"bs": []}
    try:
        first(DE0, "bs")
    except RuntimeError as e:
        assert "429" in str(e)
    else:
        raise AssertionError("a failed request must raise, so the next translator or the fallback takes over")
    voice = bridge.DialectVoice(translators=[first, second], tts=FakeTTS(), prepared=lambda d: FakePrepared({}))
    client.urls.clear()
    assert voice._translate(DE0, "bs") == ("Iri Franchise isch 300 Franke.", "api-2")
    assert client.urls == ["https://first.test/v1/chat/completions", "https://second.test/v1/chat/completions"]


def test_the_medical_guard_withdraws_a_written_sentence_and_what_follows():
    """BRIDGE_GUARD: css_guard reads what the model wrote. A sentence it flags is not spoken, nor what the model
    wrote after it; the harness's fixed "I cannot judge that medically" takes its place, once. Fixed texts (the
    emergency sentence among them) are not put to the guard, and without the guard nothing changes."""
    from css_harness import texts
    advice0, advice1 = "Nehmen Sie zweimal täglich eine Tablette.", "Bei Fieber hilft Ruhe."
    refusal = texts.fixed("medical", "de")

    class Guard:
        def __init__(self):
            self.sentences: list[str] = []
            self.questions: list[str] = []

        async def check_input(self, text, history=None):
            self.questions.append(text)
            return types.SimpleNamespace(violation=True, score=0.9, source="llm", detail="HEALTH", ms=1)

        async def check_sentence(self, sentence):
            self.sentences.append(sentence)
            bad = sentence in (advice0, advice1)
            return types.SimpleNamespace(violation=bad, score=float(bad), source="llm",
                                         detail="advice" if bad else "ok", ms=1)

    def script(h, ev):
        async def go():
            if isinstance(ev, Transcript) and ev.kind == "final":
                tid = ev.turn_id
                h.emit(Say(tid, 0, texts.fixed("emergency", "de"), fixed=True), Say(tid, 1, DE0), Say(tid, 2, advice0),
                       Say(tid, 3, advice1), Say(tid, 4, DE1, last=True), TurnDone(tid, "explain", {"completed": True}))
        return go()

    async def main(guard):
        eng, h, b, voice = make(script)
        eng.guard = guard
        await eng.start()
        await eng.on_text(1, "Was soll ich nehmen?")
        await b.wait_for("done", turn=1)
        await eng.close()
        return [m["text_de"] for m in b.of("say")], b

    guard = Guard()
    said, b = run(main(guard))
    assert said == [texts.fixed("emergency", "de"), DE0, refusal], said
    assert texts.fixed("emergency", "de") not in guard.sentences and guard.questions == ["Was soll ich nehmen?"]
    assert any(c["type"] == "handover" for m in b.of("ui") for c in m["cards"])
    assert all(m["audio"] for m in b.of("say"))
    said, _ = run(main(None))
    assert said == [texts.fixed("emergency", "de"), DE0, advice0, advice1, DE1], said
    with _Env(BRIDGE_GUARD=None):
        assert not bridge.guard_wanted()
    with _Env(BRIDGE_GUARD="1"):
        assert bridge.guard_wanted()


def test_an_endpoint_that_does_not_answer_is_left_out_for_a_while():
    """A hanging endpoint costs its timeout once, not once per sentence; a quick HTTP "no" is asked again."""
    class Hanging:
        calls = 0

        def post(self, url, json=None, headers=None):
            self.calls += 1
            raise httpx.ReadTimeout("no answer")

    class Refusing:
        def post(self, url, json=None, headers=None):
            return _Reply(503)

    client = Hanging()
    tr = bridge.GatewayTranslator(("https://first.test/v1", "k1", "m1"), client=client)
    tr._pool = {"bs": []}
    voice = bridge.DialectVoice(translators=[tr], tts=FakeTTS(), prepared=lambda d: FakePrepared(d))
    assert voice._translate(DE0, "bs") is None and voice._translate(DE0, "bs") is None
    assert client.calls == 1 and not tr.ready
    tr._down_until = 0.0
    assert tr.ready
    no = bridge.GatewayTranslator(("https://first.test/v1", "k1", "m1"), client=Refusing())
    no._pool = {"bs": []}
    assert voice.__class__(translators=[no], tts=FakeTTS(), prepared=lambda d: FakePrepared(d))._translate(DE0, "bs") is None
    assert no.ready


def test_without_a_voice_the_harness_engine_does_not_start():
    """Only css-tts speaks for the harness engine. Another `TTS` (`elevenlabs` is the legacy engine's): start raises,
    and main.py then answers with the legacy engine and says so, instead of captions nobody hears."""
    orig = bridge.TTS
    sent: list[dict] = []

    async def send(**m):
        sent.append(m)

    async def main():
        eng = bridge.HarnessEngine(send, dialect="bs", voice=bridge.DialectVoice(translators=[], tts=None,
                                                                                  prepared=lambda d: FakePrepared(d)))
        try:
            await eng.start()
        except RuntimeError as e:
            assert "voice" in str(e)
        else:
            raise AssertionError("start must raise without a voice")

    try:
        bridge.TTS = "elevenlabs"
        assert bridge.voice_installed() is False
        asyncio.run(main())
        bridge.TTS = "css-tts"
        assert bridge.voice_installed() is True
    finally:
        bridge.TTS = orig


def test_a_translation_with_a_wrong_number_goes_to_the_next_endpoint():
    """The number guard runs per endpoint: a first gateway that changes an amount does not end the search."""
    class Client:
        def post(self, url, json=None, headers=None):
            text = "Iri Franchise isch 400 Franke." if "first" in url else "Iri Franchise isch 300 Franke."
            return _Reply(200, data={"choices": [{"message": {"content": text}}]})

    class Empty:
        def post(self, url, json=None, headers=None):
            return _Reply(200, data={"choices": [{"message": {"content": "  "}}]})

    client = Client()
    first = bridge.GatewayTranslator(("https://first.test/v1", "k1", "m1"), client=client, name="api")
    second = bridge.GatewayTranslator(("https://second.test/v1", "k2", "m2"), client=client, name="api-2")
    first._pool = second._pool = {"bs": []}
    voice = bridge.DialectVoice(translators=[first, second], tts=FakeTTS(), prepared=lambda d: FakePrepared({}))
    assert voice._translate(DE0, "bs") == ("Iri Franchise isch 300 Franke.", "api-2")
    silent = bridge.GatewayTranslator(("https://first.test/v1", "k1", "m1"), client=Empty())
    silent._pool = {"bs": []}
    try:
        silent(DE0, "bs")
    except RuntimeError:
        pass
    else:
        raise AssertionError("an empty reply is a failure, not a sentence")


def test_local_translator_uses_the_adapter_named_by_the_environment(tmp_path=None):
    import tempfile
    d = Path(tmp_path or tempfile.mkdtemp())
    with _Env(BRIDGE_ADAPTER=str(d)):
        assert bridge.LocalTranslator.adapter() == str(d)
        assert not bridge.LocalTranslator.available()  # a folder without weights is no translator
    with _Env(BRIDGE_ADAPTER=None):
        from dialect_voice.translator import DEFAULT_ADAPTER
        assert bridge.LocalTranslator.adapter() == DEFAULT_ADAPTER


class FakeLlamaClient:
    """Stands in for `dialect_voice.server_translator.LlamaServerTranslator`: `up` False = the server is away."""

    def __init__(self, up: bool = True, text: str = "Iri Franchise isch 300 Franke."):
        self.up, self.text, self.calls = up, text, []

    def health(self, timeout: float = 2.0) -> str:
        return "ok" if self.up else "down"

    def translate_ex(self, text, dialect, timeout=None):
        from dialect_voice.server_translator import ServerUnavailable
        from dialect_voice.translator import TranslationResult
        self.calls.append((text, dialect, timeout))
        if not self.up:
            raise ServerUnavailable("translator server unreachable: URLError")
        return TranslationResult(self.text, 0.01, 60, 8, True, "stop")


def test_the_translator_server_is_asked_first_when_it_is_set():
    with _Env(TRANSLATOR_URL="http://127.0.0.1:8091", BRIDGE_TRANSLATOR=None, LLM_BASE_URL="https://llm.test/v1",
              LLM_API_KEY="k", LLM_NAME="m", VOICEBOT_NO_DOTENV="1", APERTUS_ENV_FILE=None,
              INFOMANIAK_API_KEY=None, INFOMANIAK_PRODUCT_ID=None):
        names = [t.name for t in DialectVoice._default_translators()]
        assert names[0] == "server" and names[-1] == "api", names
        with _Env(BRIDGE_TRANSLATOR="api"):
            assert "server" not in [t.name for t in DialectVoice._default_translators()]
        with _Env(BRIDGE_TRANSLATOR="server"):
            assert [t.name for t in DialectVoice._default_translators()] == ["server"]
    with _Env(TRANSLATOR_URL=None, BRIDGE_TRANSLATOR=None):
        assert "server" not in [t.name for t in DialectVoice._default_translators()]  # nothing changes without it
    with _Env(TRANSLATOR_URL=None, BRIDGE_TRANSLATOR="server"):
        (only,) = DialectVoice._default_translators()
        assert not only.configured and not only.ready  # asked for, not set: readiness says no translator


def test_the_translator_server_translates_and_the_next_one_takes_over_while_it_is_away():
    client = FakeLlamaClient()
    server = bridge.ServerTranslator("http://127.0.0.1:8091", client=client)
    backup = FakeTranslator()
    voice = DialectVoice(translators=[server, backup], tts=FakeTTS(), prepared=lambda d: FakePrepared({}))
    assert voice._translate(DE0, "zh") == ("Iri Franchise isch 300 Franke.", "server")
    client.up = False
    got = voice._translate(DE0, "zh")
    assert got is not None and got[1] == backup.name  # the sentence is not lost
    assert not server.ready  # left out for a moment, not asked for every sentence
    calls = len(client.calls)
    voice._translate(DE1, "zh")
    assert len(client.calls) == calls
    client.up = True
    server.ping()  # the keep-alive finds it back at once
    assert server.ready and voice._translate(DE0, "zh")[1] == "server"


def test_the_translator_server_gets_the_sentences_time_left():
    client = FakeLlamaClient()
    server = bridge.ServerTranslator("http://127.0.0.1:8091", client=client)
    voice = DialectVoice(translators=[server], tts=FakeTTS(), prepared=lambda d: FakePrepared({}))

    async def main():
        return await voice._translate_live(DE0, "be", budget_s=3.0)
    assert run(main()) == ("Iri Franchise isch 300 Franke.", "server")
    timeout = client.calls[-1][2]
    assert timeout is not None and 0 < timeout <= 3.0


def test_the_translator_server_warms_up_once_and_says_when_it_is_away():
    client = FakeLlamaClient()
    server = bridge.ServerTranslator("http://127.0.0.1:8091", client=client)
    server.load("be")
    server.load("zh")
    assert [c[0] for c in client.calls] == [bridge.ServerTranslator.WARM_TEXT]
    away = bridge.ServerTranslator("http://127.0.0.1:8091", client=FakeLlamaClient(up=False))
    away.load("be")  # no exception: the next translator speaks
    assert not away.ready
    with _Settings(_VOICE=DialectVoice(translators=[away, FakeTranslator()], tts=FakeTTS(),
                                       prepared=lambda d: FakePrepared({}))):
        r = bridge.readiness()
        assert r["translator"][0] == "server" and r["translator_server"] is False and r["translator_ready"]


def test_a_translator_server_that_outlives_the_wait_is_left_out():
    server = bridge.ServerTranslator("http://127.0.0.1:8091", client=FakeLlamaClient())
    server.timed_out(0.5)  # a short step says nothing about the server
    assert server.ready
    server.timed_out(4.0)
    assert not server.ready


def test_an_untranslated_german_sentence_from_a_translator_is_not_spoken():
    src = "Die Franchise ist der Betrag, den Sie jedes Jahr selbst an die Arztkosten bezahlen."
    client = FakeLlamaClient(text="D Franchise isch dr Betrag, den Sie jedes Jahr selbst an die Arztkosten bezahlen.")
    server = bridge.ServerTranslator("http://127.0.0.1:8091", client=client)
    voice = DialectVoice(translators=[server], tts=FakeTTS(), prepared=lambda d: FakePrepared({}))
    assert voice._translate(src, "zh") is None


class FakeCssTts:
    """The css-tts service: records what it was asked to say; `down` makes every request fail."""

    def __init__(self, langs: tuple[str, ...] = ("de", "en", "fr", "it")):
        self.bodies: list[dict] = []
        self.down = False
        self.langs = langs  # (): a service from before the `lang` field

    def post(self, url, json=None):
        assert url == "http://tts.test/speak", url
        if self.down:
            raise ConnectionError("refused")
        self.bodies.append(json)
        if self.langs and json.get("lang", "de") not in self.langs:
            return _Reply(422, content=b"{}")
        return _Reply(200, content=silent_wav(0.1, 24000),
                      headers={"content-language": json.get("lang", "de")} if self.langs else {})


async def no_audio(speak) -> bool:
    """True when `CssTTS.speak` gave no audio: the engine then sends the sentence as caption only."""
    try:
        await speak
    except Exception:
        return True
    return False


def test_css_tts_voices_everything_and_while_it_is_away_the_caller_reads():
    """css-tts is the one voice: answers, prepared sentences and fillers. The caller still sees the dialect sentence,
    only the service gets the spelling for the voice. While it is away the sentences go out as captions (no other
    voice), and no fillers stand in for its own."""
    prepared_text = "Für Chind und für mich isch d Franchise 300 Franke."
    table = {DE0: Prepared(prepared_text)}
    service = FakeCssTts()

    async def main():
        tts = bridge.CssTTS(url="http://tts.test/", client=service, retry_after_s=60)
        eng, h, b, voice = make(answer_script(says=(DE0, DE1)), tts=tts, prepared_table=table)
        await eng.start()
        fillers = await b.wait_for("fillers")  # once css-tts has voiced them, and only then
        assert len(b.of("fillers")) == 1 and sorted(fillers["clips"]) == ["ack", "think"]
        assert base64.b64decode(fillers["clips"]["ack"][0]["audio"])[24:28] == (24000).to_bytes(4, "little")  # its voice
        assert [x for x in service.bodies if x.get("seed") == 0 and x["text"] == "Mhm, jo."], service.bodies
        before = len(service.bodies)  # the notice and the fillers were voiced by the service too
        assert before > 2 and (bridge.DEFAULT_DIALECT, bridge.INTRO_DE, "css-tts") in bridge._INTRO
        await eng.on_text(1, "Was zahle ich?")
        await b.wait_for("done", turn=1)
        s0, s1 = b.of("say")
        assert s0["text"] == prepared_text and s0["text_de"] == DE0  # the screen keeps the dialect sentence
        assert base64.b64decode(s0["audio"])[24:28] == (24000).to_bytes(4, "little")
        spoken = [x for x in service.bodies[before:] if "seed" not in x]
        assert spoken[0] == {"text": bridge.CssTTS.spoken(prepared_text, "bs"), "dialect": True, "stream": False,
                             "numbers": dialect.voice_numbers("bs")}  # css-tts spells dates, Rappen, % in Basel words
        assert spoken[0]["numbers"]["ones"][16] == "sähхzäh"  # the voice spelling the words of spell_numbers get too
        assert spoken[0]["text"] != prepared_text and "chind" in spoken[0]["text"] and "300" not in spoken[0]["text"]
        assert s1["text"] == "Dialäkt: " + DE1 and s1["audio"]
        service.down = True  # the service goes away: captions only, and after two failures it is not asked for a while
        await eng.on_text(2, "Und jetzt?")
        await b.wait_for("done", turn=2)
        later = b.of("say")[2:]
        assert tts.away and len(later) == 2 and all(m["audio"] is None and m["text"] for m in later)
        await eng.close()
    run(main())

    async def away_from_the_start():
        service.down = True
        tts = bridge.CssTTS(url="http://tts.test", client=service)
        eng, h, b, voice = make(answer_script(says=(DE1,)), tts=tts)
        for away in (False, True):  # one failed request can be chance, two in a row: away for a while
            try:
                tts.ask(DE1, "bs")
            except ConnectionError:
                pass
            assert tts.away is away
        await eng.start()
        await eng.on_text(1, "Was zahle ich?")
        await b.wait_for("done", turn=1)
        assert b.of("say")[0]["text"] == "Dialäkt: " + DE1 and b.of("say")[0]["audio"] is None
        assert not b.of("fillers")  # nothing stands in for css-tts's own
        await eng.close()
    run(away_from_the_start())

    with _Env():
        orig = bridge.TTS
        try:
            bridge.TTS = "css-tts"
            assert isinstance(bridge.default_tts(), bridge.CssTTS)
        finally:
            bridge.TTS = orig


def test_one_calls_sentences_reach_css_tts_one_at_a_time_in_order():
    """css-tts generates one answer and lets only a few wait: one call's sentences go to it one after the other,
    in sentence order, even when a later one (prepared) is ready first. Another call is not held up by them."""
    says = ("Satz eins.", "Satz zwei.", "Satz drei.", "Satz vier.", "Satz fünf.", "Satz sechs.")
    table = {says[3]: Prepared("Vier, vorbereitet.")}  # no translator: ready before the ones in front of it
    lock = threading.Lock()
    at_once = {"now": 0, "most": 0}
    heard: list[str] = []

    class SlowCssTts(FakeCssTts):
        def post(self, url, json=None):
            with lock:
                at_once["now"] += 1
                at_once["most"] = max(at_once["most"], at_once["now"])
                heard.append(json["text"])
            time.sleep(0.03)
            try:
                return super().post(url, json)
            finally:
                with lock:
                    at_once["now"] -= 1

    async def main():
        tts = bridge.CssTTS(url="http://tts.test", client=SlowCssTts())
        voice = DialectVoice(translators=[FakeTranslator()], tts=tts, prepared=lambda d: FakePrepared(d, table))
        queue = bridge.SpeakQueue()
        got = await asyncio.gather(*(voice.render(s, "de", "bs", queue=queue) for s in says))
        assert all(r.wav for r in got) and at_once["most"] == 1, at_once
        assert heard == [bridge.CssTTS.spoken(r.text, "bs") for r in got]  # sentence order
        # a dropped sentence does not let the next one past the one still speaking
        heard.clear()
        tasks = [asyncio.ensure_future(voice.render(s, "de", "bs", queue=queue)) for s in says[:3]]
        await asyncio.sleep(0.01)
        tasks[1].cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        assert at_once["most"] == 1 and len(heard) == 2
        # two calls: one queue each, so they speak side by side
        at_once["most"] = 0
        await asyncio.gather(*(voice.render(s, "de", "bs", queue=q) for q in (bridge.SpeakQueue(), bridge.SpeakQueue())
                               for s in says[:2]))
        assert at_once["most"] == 2
    run(main())


def test_css_tts_asks_for_the_bernese_voice_and_falls_back_without_it():
    """`be` asks for css-tts's Bernese voice (dialect.VOICE), other dialects for none; a service without that
    voice answers 404 and is asked again without one (its default voice)."""
    service = FakeCssTts()
    tts = bridge.CssTTS(url="http://tts.test", client=service)
    tts.ask("Für Ching.", "be", seed=0)
    tts.ask("Für Chind.", "zh")
    be = dialect.voice_numbers("be")  # Bern's number words go along; Zurich has none, css-tts's own are Zurich's
    assert service.bodies == [{"text": "Für chind.", "dialect": True, "stream": False, "seed": 0, "numbers": be, "voice": "css-be"},
                              {"text": "Für chind.", "dialect": True, "stream": False}], service.bodies
    post = service.post
    service.post = lambda url, json=None: _Reply(404) if json.get("voice") else post(url, json)
    service.bodies.clear()
    assert tts.ask("Für Ching.", "be")
    assert service.bodies == [{"text": "Für chind.", "dialect": True, "stream": False, "numbers": be}], service.bodies  # kept on the retry


def test_css_tts_logs_when_the_dialect_voice_is_missing():
    """Bern falling back to the default (Lucerne) voice must show in the log, every time."""
    service = FakeCssTts()
    post = service.post
    service.post = lambda url, json=None: _Reply(404) if json.get("voice") else post(url, json)
    tts = bridge.CssTTS(url="http://tts.test", client=service)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        assert tts.ask("Für Ching.", "be") and tts.ask("Für Ching.", "be")
    assert service.bodies == [{"text": "Für chind.", "dialect": True, "stream": False, "numbers": dialect.voice_numbers("be")}] * 2, service.bodies
    lines = [l for l in out.getvalue().splitlines() if "is not installed on css-tts" in l]
    assert len(lines) == 2 and "'css-be'" in lines[0] and "'be'" in lines[0], lines


def test_english_is_spoken_by_css_tts_only_and_with_english_fillers():
    _foreign_voice("en", "In total you pay 370 francs.", "How much do I pay?", old=())


def test_french_is_spoken_by_css_tts_only_and_with_french_fillers():
    _foreign_voice("fr", "Au total, vous payez 370 francs.", "Combien est-ce que je paie ?", old=("de", "en", "it"))


def _foreign_voice(lang: str, answer: str, question: str, old: tuple[str, ...]):
    async def script(h, ev):
        if isinstance(ev, Transcript) and ev.kind == "final":
            h.emit(Trace(ev.turn_id, "read", {"route": "calculate", "lang": ev.lang}),
                   Say(ev.turn_id, 0, answer if ev.lang == lang else DE1, lang=ev.lang, numbers=(), last=True),
                   TurnDone(ev.turn_id, "calculate", {"completed": True}))

    def kinds(m):
        return {clip["id"][:3] == f"{lang}-" for clips in m["clips"].values() for clip in clips}

    async def main():
        service = FakeCssTts()
        # away_after=1: one failed request marks the service away here (the default waits for two in a row)
        tts = bridge.CssTTS(url="http://tts.test", client=service, retry_after_s=60, away_after=1)
        eng, h, b, voice = make(script, tts=tts)
        await eng.start()
        for _ in range(300):
            if lang in voice._own_fillers:
                break
            await asyncio.sleep(0.01)
        await asyncio.sleep(0.02)
        assert b.of("fillers") and all(kinds(m) == {False} for m in b.of("fillers"))  # only German so far
        await eng.on_transcript(1, question, lang, final=True)
        await b.wait_for("done", turn=1)
        assert kinds(b.of("fillers")[-1]) == {True}
        assert b.of("say")[0]["text"] == answer and b.of("say")[0]["audio"]
        assert service.bodies[-1] == {"text": answer, "lang": lang, "stream": False}  # no translator, no dialect spelling
        await eng.on_transcript(2, "Und auf Deutsch?", "de", final=True)
        await b.wait_for("done", turn=2)
        for _ in range(100):  # the dialect's fillers are back
            if kinds(b.of("fillers")[-1]) == {False}:
                break
            await asyncio.sleep(0.01)
        assert kinds(b.of("fillers")[-1]) == {False}
        service.down = True
        await eng.on_transcript(3, question, lang, final=True)
        await b.wait_for("done", turn=3)
        assert b.of("say")[-1]["audio"] is None and tts.away  # caption only, never another voice
        await eng.close()

        # a service too old for the language says German numbers or refuses: no audio, and German goes on as before
        tts = bridge.CssTTS(url="http://tts.test", client=FakeCssTts(old), retry_after_s=60)
        eng, h, b, voice = make(script, tts=tts)
        await eng.start()
        await eng.on_transcript(1, question, lang, final=True)
        await b.wait_for("done", turn=1)
        assert b.of("say")[0]["audio"] is None and not tts.away
        assert not b.of("fillers")[-1]["clips"]  # and no "Mhm, jo" either
        await eng.close()
    run(main())


def test_a_long_french_answer_never_fills_the_queue_of_css_tts():
    """The service refuses a request when four others wait: one call's sentences go to it one at a time."""
    says = tuple(f"Phrase numéro {i}." for i in range(8))

    class Busy(FakeCssTts):
        running = most = 0

        def post(self, url, json=None):
            self.running += 1
            self.most = max(self.most, self.running)
            time.sleep(0.01)
            self.running -= 1
            return super().post(url, json)

    async def script(h, ev):
        if isinstance(ev, Transcript) and ev.kind == "final":
            h.emit(*[Say(ev.turn_id, i, s, lang="fr", numbers=(), last=i == 7) for i, s in enumerate(says)],
                   TurnDone(ev.turn_id, "explain", {"completed": True}))

    async def main():
        service = Busy()
        eng, h, b, voice = make(script, tts=bridge.CssTTS(url="http://tts.test", client=service))
        await eng.start()
        for _ in range(300):
            if "fr" in voice._own_fillers:
                break
            await asyncio.sleep(0.01)
        service.most, before = 0, len(service.bodies)
        await eng.on_transcript(1, "Combien est-ce que je paie ?", "fr", final=True)
        await b.wait_for("done", turn=1)
        await eng.close()
        assert service.most == 1 and tuple(x["text"] for x in service.bodies[before:]) == says
        assert all(m["audio"] for m in b.of("say"))
    run(main())


def test_css_tts_speaks_italian_text_in_italian():
    """An Italian sentence goes to css-tts as written with `lang: it` (its Italian voice and number words); a
    service from before Italian would say German numbers, so its answer is dropped."""
    async def main():
        for service, voiced in ((FakeCssTts(), True), (FakeCssTts(()), False)):
            tts = bridge.CssTTS(url="http://tts.test", client=service, retry_after_s=60)
            _, _, _, voice = make(tts=tts)
            r = await voice.render("Paga 45 franchi.", "it", "zh")
            assert service.bodies[-1] == {"text": "Paga 45 franchi.", "lang": "it", "stream": False}
            assert bool(r.wav) == voiced  # an old service's answer is dropped, not spoken
    run(main())


def test_profile_change_starts_the_conversation_anew():
    from css_contract import SessionStart

    async def main():
        sessions: list[FakeHarness] = []

        def factory(cfg, deps):
            sessions.append(FakeHarness(answer_script(says=(DE0,))))
            return sessions[-1]

        b = Browser()
        voice = DialectVoice(translators=[FakeTranslator()], tts=FakeTTS(), prepared=lambda d: FakePrepared(d))
        eng = HarnessEngine(b.send, dialect="bs", session_factory=factory, deps=types.SimpleNamespace(), voice=voice)
        await eng.start()
        starts = lambda: [e.profile_token for x in sessions for e in x.fed if isinstance(e, SessionStart)]  # noqa: E731
        assert starts() == [None]
        await eng.set_profile("lea")
        assert starts() == [None, "lea"] and len(sessions) == 2 and sessions[0].closed
        await eng.set_profile("lea")  # the same customer: nothing happens
        assert len(sessions) == 2
        await eng.on_text(1, "Wie viel Franchise habe ich schon bezahlt?")
        await b.wait_for("done", turn=1)
        await eng.set_profile(None)  # logged out: nothing of the customer's conversation is kept
        assert starts() == [None, "lea", None] and len(sessions) == 3
        await eng.reset()
        assert starts()[-1] is None
        await eng.close()

        early = HarnessEngine(b.send, dialect="bs", session_factory=factory, deps=types.SimpleNamespace(), voice=voice)
        await early.set_profile("anna")  # before the session exists: it starts with the profile
        await early.start()
        assert starts()[-1] == "anna"
        await early.close()
    run(main())


def test_an_explanation_gets_the_picture_of_its_topic():
    """An answer that explains a rule carries sources only; the bridge adds the pictures of the source cards it rests
    on, each one only once Cassie has said its number or its words."""
    t = bridge.topic_cards
    assert t(["fact-F1"], "en") == []  # nothing said yet: no picture
    cards = t(["fact-F1"], "en", "The ordinary deductible is CHF 300. After it comes the co-payment.")
    assert [c["type"] for c in cards] == ["key_facts", "flow"]
    assert cards[0]["facts"] == [dict(label="Ordinary deductible, adults", value="CHF 300")] and cards[0]["icon"] == "wallet"
    assert [n["kind"] for n in cards[1]["nodes"]] == ["franchise", "copay", "insurer"]
    # a number she did not say is not shown, also as a part of another number
    assert t(["fact-F1"], "de", "Die Franchise ist der feste Betrag pro Jahr.") == []
    assert t(["fact-F1"], "de", "Mit der Franchise 2'300 oder 1300 oder 300.50 Franken.") == []
    # the language ending of a card id does not matter; the cards are in the order of the sources
    said = "Vom Rest zahlen Sie 10 Prozent Selbstbehalt, höchstens 700 Franken. Die Franchise ist 300 Franken."
    assert [(c.get("facts") or [{}])[0].get("value", c["type"]) for c in t(["contact-C4-de", "fact-F2-de", "fact-F1-de"], "de", said)] \
        == ["10 %", "CHF 700", "flow"]
    assert [c["facts"][0]["value"] for c in t(["fact-F1-de", "fact-F3"], "de", said) if "facts" in c] == ["CHF 300", "CHF 700"]
    assert len(t(["fact-F2", "fact-F1", "fact-F6"], "de", said + " Im Spital 15 Franken pro Tag.")) == 3  # three at most
    # a child: never the amounts that hold for adults, and the child's cap only when it is said
    child = "Kinder bis 18 Jahre haben keine ordentliche Franchise. Erwachsene zahlen 300 Franken, höchstens 700 Franken Selbstbehalt."
    assert [c["type"] for c in t(["kb-franchise-01", "kb-selbstbehalt-01"], "de", child, child=True)] == ["flow"]
    assert t(["kb-selbstbehalt-01"], "de", "Der Selbstbehalt für Kinder beträgt höchstens 350 Franken.", child=True)[0]["facts"] \
        == [dict(label="Selbstbehalt höchstens, Kinder", value="CHF 350")]
    assert t(["kb-selbstbehalt-01"], "de", "Für Kinder höchstens 350 Franken.") == []  # 350 is not the adults' amount
    assert t(["fact-F6"], "en", "The hospital contribution is CHF 15 per day, but not for children.", child=True) == []
    # the French card on both parts: the picture of what is said
    fr = t(["kb-fr-franchise-01"], "fr", "La quote-part est de 10 pour cent, au maximum 700 francs par an.")
    assert [c["facts"][0]["value"] for c in fr] == ["10 %", "CHF 700"]
    assert t(["fact-F5"], "fr", "La date du traitement compte.")[0]["nodes"][1] == dict(label="détermine l'année", value="", kind="other", icon="calendar")
    assert t(["fact-F15"], "de", "Zum Beispiel das Hausarzt-Modell.")[0]["arrows"] is False
    assert t(["contact-C1-de"], "it", "Rufen Sie 0844 277 277 an.")[0]["facts"][0] == dict(label="CSS Kundenservice", value="0844 277 277")
    assert t(["fact-F14", "reply-no-source", None, "kb-kontakt-01"], "de", "0844 277 277, 300 Franken Franchise") == []  # no picture for these
    # every number shown stands in a source card of its topic
    import json, pathlib
    facts = {c["id"]: c["text"] for c in json.loads((pathlib.Path(bridge.__file__).resolve().parents[2] / "knowledge" / "facts.json").read_text())["cards"]}
    for card_id, shown, say in (("fact-F1", "300", "deductible of CHF 300"), ("fact-F2", "10 %", "10 %"), ("fact-F3", "700", "CHF 700"),
                                ("fact-F6", "15", "CHF 15"), ("fact-F7", "40 %", "40 %"), ("contact-C1", "0844 277 277", "0844 277 277")):
        assert shown in facts[card_id], card_id
        assert any(shown in f["value"] for c in t([card_id], "en", say) for f in c.get("facts", [])), card_id
    assert "350" in facts["fact-F3"]


def test_the_pictures_of_an_explanation_come_with_its_sentences():
    """The source card comes before the sentences; each picture goes out with the sentence that says it, never one for
    a number that is not said, none next to a calculation, and none for a caller who asked about a child."""
    sources = {"title": "Quellen", "sources": [{"id": "kb-selbstbehalt-01", "title": "Was ist der Selbstbehalt?"}]}

    def script_for(says, calc=False):
        async def script(h: FakeHarness, ev) -> None:
            if isinstance(ev, Transcript) and ev.kind == "final":
                tid = ev.turn_id
                h.emit(Status(tid, "thinking"), Trace(tid, "read", {"route": "explain"}))
                if calc:
                    h.emit(Card(tid, "cost_split", {"bill": 1000, "franchise_open": 300, "franchise_part": 300, "copay": 70,
                                                    "hospital": 0, "patient": 370, "insurer": 630, "year": 2026, "assumptions": [],
                                                    "inputs": {"franchise": 300, "franchise_used": 0, "copay_used": 0, "copay_cap": 700}}))
                h.emit(Card(tid, "sources", sources))
                for i, text in enumerate(says):
                    h.emit(Say(tid, i, text, lang="de", layer="deep", last=i == len(says) - 1))
                h.emit(TurnDone(tid, "explain", {}))
        return script

    async def ask(says, question, calc=False):
        eng, h, b, voice = make(script_for(says, calc), filler_after_s=5.0)
        await eng.start()
        await eng.on_transcript(1, question, "de", final=False)
        await eng.on_commit(1)
        await b.wait_for("done", turn=1)
        await eng.close()
        return b

    adult = ["Die Franchise zahlen Sie zuerst selbst.", "Vom Rest zahlen Sie 10 Prozent Selbstbehalt.",
             "Der Selbstbehalt beträgt für Erwachsene höchstens 700 Franken pro Jahr."]

    async def main():
        b = await ask(adult, "Was ist der Selbstbehalt?")
        log = [(m["type"], [c["type"] + ":" + (c.get("facts") or [{}])[0].get("value", "") for c in m["cards"]] if m["type"] == "ui" else m["seq"])
               for m in b.msgs if m["type"] in ("ui", "say")]
        assert log == [("ui", ["sources:"]), ("say", 0), ("ui", ["key_facts:10 %", "flow:"]), ("say", 1),
                       ("ui", ["key_facts:CHF 700"]), ("say", 2)], log
        assert [m["replace"] for m in b.of("ui")] == [True, False, False]
        # a child's answer: its own amount, never 700
        b = await ask(["Vom Rest zahlen Sie 10 Prozent.", "Für Kinder höchstens 350 Franken, für Erwachsene 700 Franken."],
                      "Wie hoch ist der Selbstbehalt für mein Kind?")
        shown = [f["value"] for m in b.of("ui") for c in m["cards"] for f in c.get("facts", [])]
        assert shown == ["10 %", "CHF 350"], shown
        # a calculation has its own pictures: none added
        b = await ask(adult, "Rechnung 1000, was zahle ich?", calc=True)
        kinds = [c["type"] for m in b.of("ui") for c in m["cards"]]
        assert kinds[0] == "cost_split" and "key_facts" not in kinds and kinds.count("flow") <= 1, kinds
    run(main())


def test_the_rule_cards_of_the_harness_get_the_pictures_of_their_topic():
    """css_harness names its rule cards `core-...`, `rule-...`, `css-...`; each sentence carries the cards it cites,
    and the `sources` card comes when the whole answer is written, often after the first sentence was spoken. The
    pictures still come with the sentences, the harness's own list of facts gives way to them, and a rule without a
    topic keeps the harness's picture."""
    says = [("Der Selbstbehalt ist Ihr Anteil nach der Franchise.", ("core-selbstbehalt",)),
            ("Sie bezahlen 10 Prozent der Kosten, höchstens 700 Franken pro Jahr.", ("core-selbstbehalt",)),
            ("Danach übernimmt die Versicherung die Kosten.", ())]
    facts = {"title": "Selbstbehalt", "facts": [{"label": "Selbstbehalt", "value": "10 %"},
                                                {"label": "Höchstens pro Jahr", "value": "700 Franken"},
                                                {"label": "Kinder, höchstens pro Jahr", "value": "350 Franken"}]}

    def script_for(ids, wait=0.0, emergency=False):
        async def script(h: FakeHarness, ev) -> None:
            if isinstance(ev, Transcript) and ev.kind == "final":
                tid = ev.turn_id
                h.emit(Status(tid, "thinking"), Trace(tid, "read", {"route": "answer"}))
                for i, (text, cites) in enumerate(says):
                    h.emit(Say(tid, i, text, lang="de", layer="deep", source_ids=cites if ids[0].startswith("core") else (),
                               last=i == len(says) - 1))
                if wait:
                    await asyncio.sleep(wait)  # the answer is spoken while the harness finishes it
                h.emit(Card(tid, "key_facts", {"title": "Notfall", "facts": [{"label": "Notruf", "value": "144"}]} if emergency else facts))
                h.emit(Card(tid, "sources", {"sources": [{"id": i, "title": "KVG Art. 64 Abs. 2 Bst. b",
                                                          "url": "https://www.fedlex.admin.ch/eli/cc/1995/1328_1328_1328/de"}
                                                         for i in ids]}))
                h.emit(TurnDone(tid, "answer", {}))
        return script

    async def ask(*a, **kw):
        eng, h, b, voice = make(script_for(*a, **kw), filler_after_s=5.0)
        await eng.start()
        await eng.on_transcript(1, "Was ist der Selbstbehalt?", "de", final=False)
        await eng.on_commit(1)
        await b.wait_for("done", turn=1)
        await eng.close()
        return [c for m in b.of("ui") for c in m["cards"]]

    def values(cards):
        return [(c.get("facts") or [{}])[0].get("value", c["type"]) for c in cards if c["type"] != "sources"]

    async def main():
        for wait in (0.0, 0.3):  # the sources before the sentences are spoken, and after
            cards = await ask(["core-selbstbehalt"], wait)
            assert sorted(values(cards)) == ["10 %", "CHF 700", "flow"], (wait, values(cards))
            assert [c["items"] for c in cards if c["type"] == "sources"] == [
                [{"title": "KVG Art. 64", "url": "https://www.fedlex.admin.ch/eli/cc/1995/1328_1328_1328/de"}]]
        # a rule without a topic of its own: the harness's picture is shown, nothing is added
        assert values(await ask(["rule-transport"])) == ["10 %"]
        # the emergency number is never held back
        assert values(await ask(["rule-transport"], emergency=True)) == ["144"]
    run(main())
    assert source_name("KVG Art. 64 Abs. 2 Bst. b", None) == "KVG Art. 64" and source_name("KLV Art. 38a Abs. 1", None) == "KLV Art. 38a"
    assert short_source("KVV Art. 95 Abs. 2bis") == "KVV Art. 95"


def test_intro_in_dialect_or_text_only():
    async def main():
        bridge._INTRO.clear()
        eng, h, b, voice = make(answer_script())
        await eng.start()
        audio = await eng.intro_audio("Ich bin ein KI-Assistent der CSS, kein Mensch. Wie kann ich Ihnen helfen?")
        assert audio and base64.b64decode(audio)[:4] == b"RIFF"
        await eng.close()
        bridge._INTRO.clear()

        class Echo(FakeTranslator):
            def __call__(self, text, dialect):
                return text
        tts = FakeTTS()
        eng2, h2, b2, _ = make(answer_script(), translator=Echo(), tts=tts)
        await eng2.start()
        assert await eng2.intro_audio("Wie kann ich Ihnen helfen?") is None  # no dialect: text only, no audio
        assert eng2.intro_said("Wie kann ich Ihnen helfen?") is None  # no sound, so no spoken words either
        assert "Wie kann ich Ihnen helfen?" not in tts.texts
        await eng2.close()
        bridge._INTRO.clear()
    run(main())


def test_the_legal_notice_is_spoken_from_the_dialect_files_without_a_model():
    """The disclosure of main.py's `hello` is written out per dialect (dialects/<code>.json): the harness engine
    speaks that text, so the notice is heard even when no translator answers."""
    import main as backend  # the text main.py passes on `hello`
    notice = backend.INTRO_SPOKEN
    assert notice == bridge.INTRO_DE

    async def run_it():
        bridge._INTRO.clear()
        tr, tts = FakeTranslator("raise"), FakeTTS()
        b = Browser()
        voice = DialectVoice(translators=[tr], tts=tts, prepared=lambda d: FakePrepared(d))
        for d in bridge.DIALECTS:
            eng = HarnessEngine(b.send, dialect=d, session_factory=lambda cfg, deps: FakeHarness(), deps=types.SimpleNamespace(),
                                voice=voice)
            audio = await eng.intro_audio(notice)
            assert audio and base64.b64decode(audio)[:4] == b"RIFF", d
            # The captions show the words that are heard: the dialect text of the files, not the Standard German.
            said = eng.intro_said(notice)
            assert said and said != notice and len(said.split()) >= 8, (d, said)
            eng.dialect = "zh" if d != "zh" else "be"  # a chip changed the dialect after the sound was made
            assert eng.intro_said(notice) == said  # the caption still shows the words of the sound that plays
        assert not tr.calls  # no translator was asked
        assert len(tts.texts) == 2 * len(bridge.DIALECTS) and "Hey, ich bi Cassie, de KI-Assischtänt vo de CSS." in tts.texts
        assert not any(t.startswith(("Grüezi", "Grüessech")) for t in tts.texts)  # the greeting as main.py asks for it, nothing added
        assert not any("ich bin Cassie" in t for t in tts.texts)  # never the Standard German text
        bridge._INTRO.clear()
    run(run_it())
    assert bridge.fixed_intro(["Etwas ganz anderes."], "be") is None


def test_resume_drops_the_partial_text():
    async def main():
        eng, h, b, _ = make(answer_script())
        await eng.start()
        await eng.on_transcript(1, "Meine Franchise ist", "de", final=False)
        await eng.on_resume(1)  # the caller goes on; the next snapshot never got a transcript
        await eng.on_commit(1)
        await b.wait_for("done", turn=1)
        assert not [e for e in h.fed if isinstance(e, Transcript)]  # half a question is never answered
        assert b.of("error")[0]["code"] == "stt_failed"  # ... and the caller is asked to say it again
        await eng.close()
    run(main())


def test_cancel_while_a_say_is_sent_schedules_no_playback():
    async def main():
        eng, h, b, _ = make(answer_script(), tts=FakeTTS(seconds_per_word=0.01))
        await eng.start()
        plain = eng.send

        async def send(**msg):
            await plain(**msg)
            if msg["type"] == "say" and msg["seq"] == 0:  # the late label lands while the say is on its way
                await eng._on_event(Cancel(1, 0, reason="late_guard"))
        eng.send = send
        await eng.on_text(1, "Was zahle ich?")
        await b.wait_for("done", turn=1)
        await asyncio.sleep(0.5)
        heard = [e for e in h.fed if isinstance(e, Playback) and e.kind in ("started", "finished")]
        assert heard == [], heard  # the withdrawn sentence never counts as heard
        assert [m["seq"] for m in b.of("say")] == [0]
        await eng.close()
    run(main())


def test_say_with_nothing_to_play_or_show_is_finished_at_once():
    async def main():
        eng, h, b, _ = make()
        await eng.start()
        eng._real_playback = True  # the browser reports playback, but it skips an empty say
        t = eng._turn(1)
        o = bridge._Out(0, "", "deep", True)
        o.rendered = bridge.Rendered("", None, 0.0, "error", numbers_ok=False)
        t.outs.append(o)
        await eng._send_say(t, o)
        assert [(e.say_seq, e.kind) for e in h.fed if isinstance(e, Playback)] == [(0, "finished")]
        await eng.close()
    run(main())


def test_cut_off_turn_shows_no_late_card_but_a_handover():
    async def main():
        eng, h, b, _ = make()
        await eng.start()
        await eng.on_text(1, "Was zahle ich?")
        await eng.on_interrupt({"turn": 1, "heard": ""})
        await eng._on_event(Status(1, "thinking"))
        await eng._on_event(Card(1, "cost_split", {"bill": 1000}))
        assert not b.of("ui") and not b.of("status")
        await eng._on_event(Handover(1, "emergency"))
        assert len(b.of("ui")) == 1
        await eng.close()
    run(main())


def test_translator_chat_warm_up_once_per_process():
    class Client:
        def __init__(self):
            self.posts, self.gets = 0, 0

        def post(self, *a, **k):
            self.posts += 1
            return types.SimpleNamespace(status_code=200, json=lambda: {"choices": [{"message": {"content": "Grüessech."}}]})

        def get(self, *a, **k):
            self.gets += 1
            return types.SimpleNamespace(status_code=200)

    old = bridge.GatewayTranslator._chat_warmed
    try:
        bridge.GatewayTranslator._chat_warmed = False
        c = Client()
        tr = bridge.GatewayTranslator(settings=("https://x.test/v1", "k", "m"), client=c)
        tr.POOL = Path("/nonexistent")
        tr.load("bs")
        bridge.GatewayTranslator(settings=("https://x.test/v1", "k", "m"), client=c).load("be")
        assert (c.posts, c.gets) == (1, 1)  # the second connection only pings: no tokens
    finally:
        bridge.GatewayTranslator._chat_warmed = old


def test_card_mapping():
    cs = map_card("cost_split", {"bill": 1000, "franchise_open": 300, "franchise_part": 300, "copay": 70, "hospital": 30,
                                 "patient": 400, "insurer": 600, "year": 2026, "assumptions": [],
                                 "inputs": {"franchise": 300, "franchise_used": 0, "copay_used": 0, "copay_cap": 700}})
    assert [c["type"] for c in cs] == ["cost_split", "progress"]
    assert [p["kind"] for p in cs[0]["parts"]] == ["franchise", "copay", "other", "insurer"]
    assert cs[0]["total"] == 1000 and cs[0]["note"] == "Sie zahlen: CHF 400"
    assert cs[1]["items"][0] == {"label": "Franchise", "value": 300, "max": 300, "unit": "CHF"}
    fl = map_card("calc_steps", {"steps": [{"step": "franchise_part", "value": "300"}, {"step": "copay", "value": "70"},
                                           {"step": "insurer", "value": "630"}]})
    assert fl[0]["type"] == "flow" and [n["value"] for n in fl[0]["nodes"]] == ["CHF 300", "CHF 70", "CHF 630"]
    src = map_card("sources", {"sources": [
        {"id": "kvg-64", "title": "Krankenversicherungsgesetz (KVG) Art. 64, Kostenbeteiligung",
         "url": "https://www.fedlex.admin.ch/eli/cc/1995/1328_1328_1328/de"},
        {"id": "kvv-94", "title": "KVV Art. 94 und BAG-Faktenblatt 2027, Wechsel der Franchise",
         "url": "docs/hackathon/partners/css/legal-rules.md"},
        {"id": "bag", "title": "Bundesamt für Gesundheit (BAG), Krankenversicherung: Franchise und Selbstbehalt"}]})
    assert [i["title"] for i in src[0]["items"]] == ["KVG Art. 64", "KVV Art. 94", "BAG"]
    # Each source carries the page it can be read on; a file in the repo or no address gives no link.
    assert src[0]["items"][0]["url"] == "https://www.fedlex.admin.ch/eli/cc/1995/1328_1328_1328/de"
    assert "url" not in src[0]["items"][1] and "url" not in src[0]["items"][2]
    # A topic's title is no name for a source: the publisher is, and two passages of one publisher are one source.
    topics = map_card("sources", {"sources": [
        {"title": "Was ist die Franchise?", "url": "https://www.bag.admin.ch/de/krankenversicherung-wahlfranchisen"},
        {"title": "Was ist der Selbstbehalt?", "url": "https://www.bag.admin.ch/de/other"},
        {"title": "Franchisestufen bei der CSS", "url": "https://www.css.ch/de/privatkunden.html"},
        {"title": "Prämien", "url": "https://www.priminfo.admin.ch"}]})
    assert topics[0]["items"] == [
        {"title": "BAG", "url": "https://www.bag.admin.ch/de/krankenversicherung-wahlfranchisen"},
        {"title": "CSS", "url": "https://www.css.ch/de/privatkunden.html"},
        {"title": "priminfo.admin.ch", "url": "https://www.priminfo.admin.ch"}]
    # A law on Fedlex is named as the law: KVG and KVV are two sources with two pages, not one "Fedlex".
    laws = map_card("sources", {"sources": [
        {"title": "Franchise pro Kalenderjahr", "url": "https://www.fedlex.admin.ch/eli/cc/1995/1328_1328_1328/de"},
        {"title": "Selbstbehalt 10 Prozent", "url": "https://www.fedlex.admin.ch/eli/cc/1995/3867_3867_3867/de"},
        {"title": "Physiotherapie", "url": "https://www.fedlex.admin.ch/eli/cc/1995/4964_4964_4964/de"}]})
    assert laws[0]["items"] == [
        {"title": "KVG", "url": "https://www.fedlex.admin.ch/eli/cc/1995/1328_1328_1328/de"},
        {"title": "KVV", "url": "https://www.fedlex.admin.ch/eli/cc/1995/3867_3867_3867/de"},
        {"title": "KLV", "url": "https://www.fedlex.admin.ch/eli/cc/1995/4964_4964_4964/de"}]
    # Named twice, first without a page: the page of the second mention is its link. What is no source is skipped.
    twice = map_card("sources", {"sources": [
        {"title": "KVG Art. 64", "url": "knowledge/kvg.md"}, None, {"title": None, "url": None},
        {"title": "KVG Art. 64", "url": "https://www.fedlex.admin.ch/eli/cc/1995/1328_1328_1328/de#art_64"}]})
    assert twice[0]["items"] == [
        {"title": "KVG Art. 64", "url": "https://www.fedlex.admin.ch/eli/cc/1995/1328_1328_1328/de#art_64"}]
    assert source_name("Verfügung verlangen", "https://www.fedlex.admin.ch/eli/cc/2002/510/de") == "Fedlex"
    assert source_name("KVV Art. 94 und BAG-Faktenblatt 2027", "https://www.fedlex.admin.ch/eli/cc/1995/3867_3867_3867/de") == "KVV Art. 94"
    # The publisher is read from the host of the address, not from anything after it.
    for trick in ("https://example.org#.css.ch", "https://example.org/?x=.bag.admin.ch", "https://css.ch@example.org/a",
                  "https://example.org/css.ch"):
        assert source_name("Hinweis", trick) == "Hinweis", trick
    assert source_name("Wahlfranchisen", "https://www.bag.admin.ch?lang=de") == "BAG"
    assert web_link("https://x") is None and main_web_link("https://x") is None
    assert web_link("https://www.css.ch:port/a") is None and main_web_link("https://www.css.ch:99999/a") is None
    assert main_web_link(" https://www.css.ch/a ") == "https://www.css.ch/a" and main_web_link("javascript:alert(1)") is None
    assert source_name("Krankenversicherungsgesetz (KVG) Art. 64", "https://www.fedlex.admin.ch/x") == "KVG Art. 64"
    assert source_name("Notfallnummern", "https://github.com/x/y") == "Notfallnummern"       # no known publisher
    assert source_name("Rechnung", "https://notcss.ch/x") == "Rechnung" and source_name("Tarif", None) == "Tarif"
    assert web_link(" https://www.bag.admin.ch/de/x ") == "https://www.bag.admin.ch/de/x"
    for bad in (None, "", 7, "javascript:alert(1)", "ftp://x.ch/a", "https://", "https://a b.ch", "//x.ch", "x.ch/a"):
        assert web_link(bad) is None, bad
    dl = map_card("deadline", {"for_year": 2027, "lower": {"deadline": "2026-11-30"}, "higher": {"deadline": "2026-12-31"}})
    assert [f["value"] for f in dl[0]["facts"]] == ["30.11.2026", "31.12.2026"]
    cmp = map_card("compare", {"bill": 1000, "rows": [{"franchise": "300", "patient": "370", "insurer": "630"},
                                                      {"franchise": "2500", "patient": "1000", "insurer": "0"}]})
    assert cmp[0]["type"] == "line_chart" and cmp[0]["x"] == [300, 2500] and len(cmp[0]["series"]) == 2
    pr = map_card("profile", {"year": 2026, "franchise": 2500, "franchise_used": 1200, "copay_used": 0, "copay_cap": 700})
    assert pr[0]["type"] == "progress" and pr[0]["items"][0]["value"] == 1200
    assert map_card("cost_split", cs and {"bill": 1, "patient": 1, "insurer": 0}, "fr")[0]["title"] == "Qui paie quoi ?"
    assert short_source("Loi sur l'assurance-maladie (LAMal) art. 64, participation aux coûts") == "LAMal art. 64"


def test_real_harness_with_a_scripted_model():
    """The real css_harness with a scripted stand-in for Apertus: a calculation turn end to end through the bridge."""
    from css_harness.lab import lab_deps

    class Scripted:
        def __init__(self, *texts):
            self.texts = list(texts)

        async def stream(self, route, messages, **opts):
            text = self.texts.pop(0) if self.texts else "@ANTWORT\nDas erkläre ich Ihnen gern."
            for i in range(0, len(text), 12):
                await asyncio.sleep(0)
                yield text[i:i + 12]

        async def chat(self, route, messages, **opts):
            return {"choices": [{"message": {"content": "{}"}}]}

    llm = Scripted("@RECHNEN rechnung=1000 franchise=300 bezahlt=?",
                   "Sie zahlen zuerst die Franchise von 300 Franken. Vom Rest von 700 Franken zahlen Sie 10 Prozent, also 70 Franken.",
                   "@RECHNEN rechnung=2000 franchise=? bezahlt=?",
                   "Sie zahlen zuerst die Franchise von 300 Franken. Vom Rest von 1700 Franken zahlen Sie 10 Prozent, also 170 Franken.")

    async def main():
        b = Browser()
        tts = FakeTTS()
        voice = DialectVoice(translators=[FakeTranslator()], tts=tts, prepared=lambda d: FakePrepared(d))
        eng = HarnessEngine(b.send, dialect="be", deps=lab_deps(llm=llm), voice=voice, filler_after_s=5,
                            harness_options={"guard": False, "warm": False})
        await eng.start()
        q = "Meine Franchise ist 300 Franken und die Arztrechnung 1000 Franken. Wie viel muss ich selber bezahlen?"
        await eng.on_transcript(1, q, "de", final=False)
        await eng.on_commit(1)
        await b.wait_for("done", turn=1, timeout=15)
        t = b.types()
        assert "ui" in t and "say" in t and t.index("ui") < t.index("say"), t
        cards = [c["type"] for m in b.of("ui") for c in m["cards"]]
        assert "cost_split" in cards, cards
        assert any("370" in s["text_de"] for s in b.of("say")), [s["text_de"] for s in b.of("say")]
        assert all(s["text"].startswith("Dialäkt:") for s in b.of("say"))
        assert not any(s["text_de"] == t for s in b.of("say") for t in tts.texts)  # no German into the voice
        # a second, real question after an interrupt is answered (not swallowed as a backchannel)
        await eng.on_interrupt({"turn": 1, "heard": b.of("say")[0]["text"], "spoken_ms": 1500})
        await eng.on_text(2, "Und wenn die Rechnung 2000 Franken ist?")
        await b.wait_for("done", turn=2, timeout=15)
        assert any(s["turn"] == 2 for s in b.of("say")), b.types()
        await eng.close()
    run(main())


def test_a_call_that_opens_with_bonjour_is_french_and_a_later_merci_changes_nothing():
    from css_harness.lab import lab_deps

    class Model:  # any answer will do: the test is about the language the harness answers in
        async def stream(self, route, messages, **opts):
            yield "@ANTWORT\nD'accord."

        async def chat(self, route, messages, **opts):
            return {"choices": [{"message": {"content": "{}"}}]}

    async def main():
        for turns, want in (((("Bonjour", "fr"), ("300 francs", "fr")), "fr"),
                            ((("Was ist die Franchise?", "de"), ("Merci", "fr")), "de")):
            b = Browser()
            voice = DialectVoice(translators=[FakeTranslator()], tts=FakeTTS(), prepared=lambda d: FakePrepared(d))
            eng = HarnessEngine(b.send, dialect="be", deps=lab_deps(llm=Model()), voice=voice, filler_after_s=5,
                                harness_options={"guard": False, "warm": False})
            await eng.start()
            for n, (text, lang) in enumerate(turns, 1):
                await eng.on_transcript(n, text, lang, final=True)
                await b.wait_for("done", turn=n, timeout=15)
                said = [s["text"] for s in b.of("say") if s["turn"] == n]
                assert said and all(s.startswith("Dialäkt:") == (want == "de") for s in said), (text, said)
            await eng.close()
    run(main())


def test_live_infomaniak():
    """BRIDGE_LIVE=1: real deps (Infomaniak 70B), real gateway translator, a fake voice."""
    if os.environ.get("BRIDGE_LIVE") != "1":
        print("  (skipped: set BRIDGE_LIVE=1)")
        return
    assert bridge.infomaniak_settings() is not None, "INFOMANIAK_API_KEY / INFOMANIAK_PRODUCT_ID not found"

    async def main():
        b = Browser()
        voice = DialectVoice(translators=[bridge.GatewayTranslator()], tts=FakeTTS(), prepared=bridge.prepared_voice)
        eng = HarnessEngine(b.send, dialect="bs", voice=voice)
        await eng.start()
        q = ("Nehmen wir an, meine Franchise beträgt 300 Franken und ich bekomme eine anerkannte Arztrechnung über "
             "1000 Franken. Wie viel müsste ich selber bezahlen und wie viel würde die Versicherung übernehmen?")
        await eng.on_transcript(1, q, "de", final=False)
        await asyncio.sleep(0.3)
        t0 = time.monotonic()
        await eng.on_commit(1)
        await b.wait_for("done", turn=1, timeout=90)
        says = [m for m in b.msgs if m["type"] == "say" and m["turn"] == 1]
        first = says[0]["_t"] - t0 if says else None
        print(f"  live: {len(says)} sentences, first say {first:.2f} s after commit" if first else "  live: no say")
        for s in says:
            print("   ", s["text"], "|", s["text_de"], "| audio" if s["audio"] else "| no audio")
        assert says and b.types().index("ui") < b.types().index("say")
        assert all(s["text"] != s["text_de"] for s in says)
        # warm: a second question once the first answer has played
        await asyncio.sleep(2)
        t0 = time.monotonic()
        await eng.on_text(2, "Und wenn die Rechnung 2000 Franken ist?")
        s2 = await b.wait_for("say", turn=2, timeout=60)
        print(f"  live, warm: first say {s2['_t'] - t0:.2f} s after commit: {s2['text']} | {s2['text_de']}")
        await b.wait_for("done", turn=2, timeout=60)
        await eng.close()
    asyncio.run(main())



# ---------------------------------------------------------------------- many callers at once

class SlowFor(FakeTranslator):
    """Blocks on sentences that contain `word` (until `release` is set, at most `seconds`), like a gateway that
    hangs. Counts how many translations run at once."""

    def __init__(self, word: str = "langsam", seconds: float = 5.0, every: float = 0.0):
        super().__init__()
        import threading
        self.word, self.seconds, self.every = word, seconds, every
        self.release = threading.Event()
        self._count = threading.Lock()
        self.active = self.peak = 0

    def __call__(self, text: str, dialect: str) -> str:
        with self._count:
            self.active += 1
            self.peak = max(self.peak, self.active)
        try:
            if self.word in text:
                self.release.wait(self.seconds)
            if self.every:
                time.sleep(self.every)
            return super().__call__(text, dialect)
        finally:
            with self._count:
                self.active -= 1


def engine_on(voice, script=None, **kw):
    """One more call on a voice that other calls use too."""
    b, h = Browser(), FakeHarness(script)
    eng = HarnessEngine(b.send, dialect="bs", session_factory=lambda cfg, deps: h, deps=types.SimpleNamespace(),
                        voice=voice, filler_after_s=5, **kw)
    return eng, h, b


class _Settings:
    """Sets module settings of bridge.py for one test, and puts back what was there."""

    def __init__(self, **values):
        self.values, self.old = values, {}

    def __enter__(self):
        for k, v in self.values.items():
            self.old[k] = getattr(bridge, k)
            setattr(bridge, k, v)
        return self

    def __exit__(self, *exc):
        for k, v in self.old.items():
            setattr(bridge, k, v)


SLOW = "Das ist eine langsame freie Antwort."


def test_one_callers_slow_translation_does_not_delay_another_callers_sentences(tmp_path=None):
    """Two calls on the one voice of the process. Caller A's sentence hangs at the translator for 5 s. Caller B's
    prepared emergency sentence is out in under 200 ms, and B's own translated sentence does not wait either."""
    import tempfile
    from css_harness import texts
    d = Path(tmp_path or tempfile.mkdtemp())
    (d / "144.wav").write_bytes(silent_wav(0.4))
    emergency = texts.fixed("emergency", "de")
    table = {emergency: Prepared("Wenn s e Notfall chönnt sii, lüüte Si sofort am 144 aa.", d / "144.wav")}

    async def main():
        tr = SlowFor()
        voice = DialectVoice(translators=[tr], tts=FakeTTS(), prepared=lambda dialect: FakePrepared(dialect, table))
        a, _, ba = engine_on(voice, answer_script(says=(SLOW,), cards=False))
        e, _, bb = engine_on(voice, answer_script(says=(emergency, DE2), route="emergency", cards=False))
        await a.start()
        await e.start()
        await a.on_text(1, "Eine freie Frage?")
        for _ in range(100):  # A's sentence is at the translator
            if tr.active:
                break
            await asyncio.sleep(0.01)
        assert tr.active == 1
        t0 = time.monotonic()
        await e.on_text(1, "Mein Vater bekommt keine Luft")
        s0 = await bb.wait_for("say", seq=0)
        assert s0["_t"] - t0 < 0.2, s0["_t"] - t0
        assert s0["text"].endswith("144 aa.") and s0["audio"] and "144" in s0["text_de"]
        s1 = await bb.wait_for("say", seq=1)  # written freely, so translated: a slot of its own, no queue behind A
        assert s1["_t"] - t0 < 0.5 and s1["text"] == "Dialäkt: " + DE2, s1["_t"] - t0
        await bb.wait_for("done", turn=1)
        assert not ba.of("say") and emergency not in tr.calls  # A still waits; the prepared sentence met no translator
        tr.release.set()
        await ba.wait_for("say", seq=0)
        await a.close()
        await e.close()
    run(main())



def test_the_fixed_safety_texts_meet_no_translator_while_every_translator_hangs():
    """The real prepared table (`dialect_voice.prepared`): every fixed text of the harness, the emergency, medical
    and handover sentences among them, is prepared in all 8 dialects. So with a translator that hangs for every
    caller, the 144 sentence is still out at once and the translator is never asked for it."""
    from css_harness import texts
    if isinstance(bridge.prepared_voice("bs"), bridge._NoPrepared):
        print("  (skipped: no prepared table here)")
        return
    table = DialectVoice(translators=[], tts=FakeTTS())
    missing = [(name, d) for name in texts.FIXED for d in bridge.DIALECTS
               if not table._prepared_hit(texts.fixed(name, "de"), d)[0]]
    assert not missing, missing
    emergency = texts.fixed("emergency", "de")

    async def main():
        hanging = SlowFor(word="", seconds=5.0)
        voice = DialectVoice(translators=[hanging], tts=FakeTTS())  # the real table
        await asyncio.to_thread(voice.prepared, "bs")  # read at a call's start (`warm`), not in the first answer
        busy = [engine_on(voice, answer_script(says=(SLOW,), cards=False)) for _ in range(3)]
        e, _, b = engine_on(voice, answer_script(says=(emergency,), route="emergency", cards=False))
        for eng, _, _ in busy:
            await eng.start()
            await eng.on_text(1, "Eine freie Frage?")
        await e.start()
        for _ in range(100):
            if hanging.active == 3:
                break
            await asyncio.sleep(0.01)
        assert hanging.active == 3
        t0 = time.monotonic()
        await e.on_text(1, "Mein Vater bekommt keine Luft")
        say = await b.wait_for("say", seq=0)
        assert say["_t"] - t0 < 0.2 and "144" in say["text"] and say["text"] != emergency and say["audio"], say["_t"] - t0
        assert emergency not in hanging.calls
        hanging.release.set()
        for eng, _, _ in busy + [(e, None, None)]:
            await eng.close()
    run(main())


def test_a_sentence_is_translated_within_its_time_or_the_screen_sentence_is_spoken():
    """A translator that hangs costs a sentence its budget, not 20 s per endpoint: then the prepared "see the
    screen" sentence is spoken. An endpoint behind the hanging one still gets its try within the same budget."""
    async def main():
        hanging = SlowFor(word="", seconds=3.0)  # every sentence hangs
        voice = DialectVoice(translators=[hanging], tts=FakeTTS(), prepared=lambda d: FakePrepared(d))
        eng, _, b = engine_on(voice, answer_script(says=(DE0,), cards=False))
        await eng.start()
        t0 = time.monotonic()
        await eng.on_text(1, "Was zahle ich?")
        say = await b.wait_for("say", seq=0)
        assert 0.5 < say["_t"] - t0 < 1.2, say["_t"] - t0
        assert say["text"] == bridge.FALLBACK_SCREEN["bs"] and say["text_de"] == DE0 and say["audio"]
        await eng.close()

        second = FakeTranslator()
        voice2 = DialectVoice(translators=[hanging, second], tts=FakeTTS(), prepared=lambda d: FakePrepared(d))
        eng2, _, b2 = engine_on(voice2, answer_script(says=(DE0,), cards=False))
        await eng2.start()
        t0 = time.monotonic()
        await eng2.on_text(1, "Was zahle ich?")
        say = await b2.wait_for("say", seq=0)
        assert say["text"] == "Dialäkt: " + DE0 and say["_t"] - t0 < 1.2, (say["text"], say["_t"] - t0)
        await eng2.close()
        hanging.release.set()

    with _Settings(TRANSLATE_BUDGET_S=0.9):
        run(main())


def test_live_translations_are_limited_for_the_whole_process():
    """BRIDGE_TRANSLATE_CONC: six calls translate at once, two translations run at a time, all six are answered."""
    async def main():
        tr = SlowFor(word="nie", every=0.1)
        voice = DialectVoice(translators=[tr], tts=FakeTTS(), prepared=lambda d: FakePrepared(d))
        calls = [engine_on(voice, answer_script(says=(DE0,), cards=False)) for _ in range(6)]
        for eng, _, _ in calls:
            await eng.start()
        await asyncio.gather(*(eng.on_text(1, "Was zahle ich?") for eng, _, _ in calls))
        for _, _, b in calls:
            assert (await b.wait_for("say", seq=0))["text"] == "Dialäkt: " + DE0
        assert tr.peak == 2, tr.peak
        for eng, _, _ in calls:
            await eng.close()

    with _Settings(TRANSLATE_CONC=2, _SLOTS=None, TRANSLATE_BUDGET_S=5.0):
        run(main())
    bridge._SLOTS = None


def test_the_gateway_request_gives_up_when_the_sentence_has_no_time_left():
    """The translator's HTTP request gets what is left of the sentence's budget as its timeout, so its thread is
    free again in time. A request cut short by a nearly used-up budget says nothing about the endpoint."""
    class Client:
        def __init__(self, fail=False):
            self.timeouts: list = []
            self.fail = fail

        def post(self, url, json=None, headers=None, **kw):
            self.timeouts.append(kw.get("timeout"))
            if self.fail:
                raise httpx.ReadTimeout("no answer")
            return _Reply(200, data={"choices": [{"message": {"content": "Iri Franchise isch 300 Franke."}}]})

    client = Client()
    tr = bridge.GatewayTranslator(("https://first.test/v1", "k1", "m1"), client=client)
    tr._pool = {"bs": []}
    voice = bridge.DialectVoice(translators=[tr], tts=FakeTTS(), prepared=lambda d: FakePrepared(d))
    assert voice._translate_one(tr, DE0, "bs", time.monotonic() + 4.0) == ("Iri Franchise isch 300 Franke.", "api")
    assert 3.5 < client.timeouts[0] <= 4.0
    assert voice._translate(DE0, "bs") is not None and client.timeouts[1] is None  # no budget: the client's own 20 s
    assert voice._translate_one(tr, DE0, "bs", time.monotonic() - 1.0) is None and len(client.timeouts) == 2  # not asked
    assert tr.ready

    late = bridge.GatewayTranslator(("https://first.test/v1", "k1", "m1"), client=Client(fail=True))
    late._pool = {"bs": []}
    assert voice._translate_one(late, DE0, "bs", time.monotonic() + 0.5) is None and late.ready  # cut short by us
    assert voice._translate_one(late, DE0, "bs", time.monotonic() + 4.0) is None and late.ready  # still our sentence budget


def test_a_gateway_that_times_out_again_and_again_is_left_out():
    """A request cut short by the sentence's budget says little; the same timeout again and again, with time
    enough each time, is an endpoint that hangs: it is left out like one that does not answer at all."""
    class Client:
        fail = True

        def post(self, url, json=None, headers=None, **kw):
            if self.fail:
                raise httpx.ReadTimeout("no answer")
            return _Reply(200, data={"choices": [{"message": {"content": "Iri Franchise isch 300 Franke."}}]})

    client = Client()
    tr = bridge.GatewayTranslator(("https://first.test/v1", "k1", "m1"), client=client)
    tr._pool = {"bs": []}
    voice = bridge.DialectVoice(translators=[tr], tts=FakeTTS(), prepared=lambda d: FakePrepared(d))
    for _ in range(5):
        assert voice._translate_one(tr, DE0, "bs", time.monotonic() + 0.5) is None and tr.ready  # too short to tell
    for _ in range(tr.DOWN_AFTER - 1):
        assert voice._translate_one(tr, DE0, "bs", time.monotonic() + 4.0) is None and tr.ready
    client.fail = False
    assert voice._translate_one(tr, DE0, "bs", time.monotonic() + 4.0) is not None  # an answer starts the count again
    client.fail = True
    for _ in range(tr.DOWN_AFTER):
        assert voice._translate_one(tr, DE0, "bs", time.monotonic() + 4.0) is None
    assert not tr.ready


def test_local_translation_skips_an_expired_job():
    tr = FakeTranslator()
    voice = DialectVoice(translators=[tr], tts=FakeTTS(), prepared=FakePrepared)
    assert voice._translate_one(tr, DE0, "bs", time.monotonic() - 1) is None
    assert tr.calls == []


def test_css_tts_read_timeout_leaves_the_service_available():
    class Slow(BusyCssTts):
        def post(self, url, json=None):
            if self.status == 408:
                raise httpx.ReadTimeout("still generating")
            return super().post(url, json=json)

    async def main():
        service = Slow()
        tts = bridge.CssTTS(url="http://tts.test", client=service)
        for _ in range(2):
            service.status = 408
            assert await no_audio(tts.speak(DE0, "bs"))
            assert not tts.away
        service.status = 200
        assert (await tts.speak(DE1, "be"))[1] == "css-tts"

    run(main())


def test_a_css_tts_that_times_out_again_and_again_is_away():
    """Busy once is normal; a service that hangs times out every time and then counts as away, so the callers get
    captions at once instead of waiting for the read timeout each sentence."""
    class Slow(BusyCssTts):
        def post(self, url, json=None):
            if self.status == 408:
                raise httpx.ReadTimeout("still generating")
            return super().post(url, json=json)

    async def main():
        service = Slow()
        tts = bridge.CssTTS(url="http://tts.test", client=service, retry_after_s=60)
        service.status = 408
        for _ in range(bridge.TTS_SLOW_AWAY_AFTER - 1):
            assert await no_audio(tts.speak(DE0, "bs")) and not tts.away
        service.status = 200
        assert (await tts.speak(DE1, "be"))[1] == "css-tts"  # an answer starts the count again
        service.status = 408
        for _ in range(bridge.TTS_SLOW_AWAY_AFTER):
            assert await no_audio(tts.speak(DE0, "bs"))
        assert tts.away

    run(main())


def test_blocking_work_stays_out_of_the_default_executor():
    """main.py's speech-to-text uses asyncio's default thread pool: nothing of the bridge may fill it (a start, the
    fillers, the notice, a turn with a prepared and a translated sentence, the keep-alive)."""
    from concurrent.futures import ThreadPoolExecutor

    class Spy(ThreadPoolExecutor):
        used = 0

        def submit(self, *a, **k):
            Spy.used += 1
            return super().submit(*a, **k)

    class Pinged(FakeTranslator):
        pings = 0

        def ping(self):
            Pinged.pings += 1

    async def main():
        asyncio.get_running_loop().set_default_executor(Spy(2))
        bridge._INTRO.clear()
        table = {DE0: Prepared("Iri Franchise isch 300 Franke.")}
        voice = DialectVoice(translators=[Pinged()], tts=FakeTTS(), prepared=lambda d: FakePrepared(d, table))
        voice.KEEPALIVE_S = 0.05
        eng, _, b = engine_on(voice, answer_script(says=(DE0, DE1), cards=False))
        await eng.start()
        assert await eng.intro_audio("Wie kann ich Ihnen helfen?")
        await eng.on_text(1, "Was zahle ich?")
        await b.wait_for("done", turn=1)
        await eng.set_dialect("be")
        await asyncio.sleep(0.2)
        assert [s["text"] for s in b.of("say")] == ["Iri Franchise isch 300 Franke.", "Dialäkt: " + DE1]
        assert Pinged.pings >= 1
        await eng.close()
        bridge._INTRO.clear()
        assert Spy.used == 0, Spy.used
    run(main())


def test_1000_calls_share_one_keepalive_task():
    """The translator's keep-alive is one task for the process: 1000 open calls ping as often as one, and the
    task ends with the last call."""
    class Pinged(FakeTranslator):
        pings = 0

        def ping(self):
            Pinged.pings += 1

    def keepalives():
        return [t for t in asyncio.all_tasks() if "keepalive" in getattr(t.get_coro(), "__qualname__", "")]

    async def main():
        voice = DialectVoice(translators=[Pinged()], tts=FakeTTS(), prepared=lambda d: FakePrepared(d))
        voice.KEEPALIVE_S = 0.1
        calls = [engine_on(voice)[0] for _ in range(1000)]
        for eng in calls:
            await eng.start()
        await eng.start()  # a second start of the same call holds nothing twice
        assert len(keepalives()) == 1 and voice._keepalive_users == 1000
        before = Pinged.pings
        await asyncio.sleep(0.35)
        assert 1 <= Pinged.pings - before <= 4, Pinged.pings - before  # as often as for one call
        for eng in calls:
            await eng.close()
        await eng.close()  # closing twice releases once
        await asyncio.sleep(0)
        assert not keepalives() and voice._keepalive_users == 0 and voice._keepalive_task is None

        seen = 0
        for _ in range(1000):  # one call after another: never more than one task
            eng = engine_on(voice)[0]
            await eng.start()
            seen = max(seen, len(keepalives()))
            await eng.close()
            await asyncio.sleep(0)
        assert seen == 1 and not keepalives() and voice._keepalive_users == 0
    asyncio.run(asyncio.wait_for(main(), 60))


def test_sent_audio_is_not_kept_and_old_turns_are_dropped():
    """A long call: the WAV of a sentence is dropped once it went to the browser (text and length stay, an
    interrupt still maps the heard words), and only the last finished turns are remembered."""
    async def main():
        eng, h, b, _ = make(answer_script(says=(DE0, DE1), cards=False))
        await eng.start()
        await eng.on_text(1, "Was zahle ich?")
        await b.wait_for("done", turn=1)
        outs = eng._turns[1].outs
        assert len(outs) == 2 and all(o.sent and o.rendered.wav is None for o in outs)
        assert all(o.rendered.text.startswith("Dialäkt:") and o.rendered.duration > 0 for o in outs)
        assert all(m["audio"] for m in b.of("say"))  # the browser got it
        await eng.on_interrupt({"turn": 1, "heard": "Dialäkt: Ihre Franchise"})
        cut = [e for e in h.fed if isinstance(e, Playback) and e.kind == "interrupted"]
        assert cut and cut[0].heard_text == "Ihre Franchise", cut
        for turn in range(2, 2 + 3 * bridge.KEEP_TURNS):
            await eng.on_text(turn, "Und jetzt?")
            await b.wait_for("done", turn=turn)
        assert len(eng._turns) == bridge.KEEP_TURNS and max(eng._turns) == turn and 1 not in eng._turns
        assert not [o for t in eng._turns.values() for o in t.outs if o.rendered and o.rendered.wav]
        await eng.close()
    run(main())


def test_interrupt_finds_the_speaking_turn_after_many_empty_turns():
    async def main():
        eng, h, b, _ = make(answer_script(says=(DE0,), cards=False))
        await eng.start()
        await eng.on_text(1, "Was zahle ich?")
        await b.wait_for("done", turn=1)
        for turn in range(2, 2 + 2 * bridge.KEEP_TURNS):
            await eng.on_text(turn, "")
        await eng.on_interrupt({"turn": 1, "heard": "Dialäkt: Ihre Franchise"})
        assert any(isinstance(e, Playback) and e.turn_id == 1 and e.kind == "interrupted" for e in h.fed)
        assert len(eng._turns) <= bridge.KEEP_TURNS + 1
        await eng.close()

    run(main())


def test_audio_that_was_never_sent_is_not_kept_either():
    async def script(h, ev):
        if isinstance(ev, Transcript) and ev.kind == "final":
            async def go():
                h.emit(Say(1, 0, DE0), Say(1, 1, DE1), Say(1, 2, DE2, last=True))
                await asyncio.sleep(0.15)  # all three are rendered, the first one is being played
                h.emit(Cancel(1, 1), TurnDone(1, "calculate", {"completed": False}))
            asyncio.ensure_future(go())

    async def main():
        eng, h, b, _ = make(script)
        await eng.start()
        await eng.on_text(1, "Was zahle ich?")
        await b.wait_for("done", turn=1)
        assert [o.rendered is not None and o.rendered.wav is None for o in eng._turns[1].outs] == [True] * 3
        await eng.close()
    run(main())


class BusyCssTts(FakeCssTts):
    """Answers with the HTTP status in `status` (200: audio), or does not answer at all when `down`."""

    def __init__(self):
        super().__init__()
        self.status = 200
        self.asked = 0

    def post(self, url, json=None):
        self.asked += 1
        if self.status != 200 and not self.down:
            return _Reply(self.status)
        return super().post(url, json=json)


def test_an_answer_asks_a_busy_css_tts_again_and_the_fillers_wait_for_answers():
    """css-tts generates one text at a time and there is no other voice: an answer sentence that finds it busy asks
    again for a short while instead of going out without sound. The fillers are asked in the background: they
    wait while an answer is voiced and do not ask a busy service twice."""
    class BusyTwice(FakeCssTts):
        busy = 2

        def post(self, url, json=None):
            if self.busy:
                self.busy -= 1
                return _Reply(503, headers={"retry-after": "2"})
            return super().post(url, json)

    class Loading(FakeCssTts):
        asked = 0

        def post(self, url, json=None):
            self.asked += 1
            return _Reply(503, headers={"retry-after": "10"})

    async def main():
        service = BusyTwice()
        tts = bridge.CssTTS(url="http://tts.test", client=service, busy_wait_s=2.0)
        tts.busy_pause_s = 0.01
        wav, by = await tts.speak(DE0, "bs")
        assert wav and by == "css-tts" and service.busy == 0 and not tts.away and tts._answers == 0

        service.busy = 1  # a filler gives up at the first "busy": it is asked for again later
        try:
            tts.ask("Mhm.", "bs", seed=0, background=True)
            raise AssertionError("the filler was asked twice")
        except bridge.TtsBusy:
            assert service.busy == 0

        loading = Loading()  # "the model is still loading" is not over in time: not asked again
        slow = bridge.CssTTS(url="http://tts.test", client=loading, busy_wait_s=2.0)
        slow.busy_pause_s = 0.01
        assert await no_audio(slow.speak(DE0, "bs")) and loading.asked == 1

        tts._answers = 1  # an answer sentence is being voiced: the filler waits for it
        task = asyncio.get_running_loop().run_in_executor(None, lambda: tts.ask("Mhm.", "bs", seed=0, background=True))
        await asyncio.sleep(0.3)
        asked = len(service.bodies)
        assert not task.done()
        tts._answers = 0
        assert await task and len(service.bodies) == asked + 1
    run(main())


def test_without_translator_and_without_voice_the_caller_reads_the_answer_itself():
    """Every translator failed and css-tts is not there: "I'll show you that on the screen" without sound would hide
    the answer, twice. The `say` then has no dialect text, so the caption is the answer (`text_de`)."""
    async def main():
        service = FakeCssTts()
        service.down = True
        tts = bridge.CssTTS(url="http://tts.test", client=service, retry_after_s=60)
        eng, h, b, _ = make(answer_script(says=(DE0, DE1), cards=False), translator=FakeTranslator("raise"), tts=tts)
        await eng.start()
        await eng.on_text(1, "Was zahle ich?")
        await b.wait_for("done", turn=1)
        says = b.of("say")
        assert [s["text_de"] for s in says] == [DE0, DE1]
        assert all(s["text"] == "" and s["audio"] is None for s in says)
        await eng.close()
    run(main())


def test_a_reply_that_is_not_a_wav_is_a_failure_and_one_good_answer_ends_the_away_time():
    """A 200 with something else than a WAV in it (an error page of a proxy) is not speech: it counts towards
    "away". And a request that comes back with speech ends the away time that failures beside it started."""
    class Page(FakeCssTts):
        page = True

        def post(self, url, json=None):
            if self.page:
                return _Reply(200, content=b"<html>502 Bad Gateway</html>")
            return super().post(url, json)

    async def main():
        service = Page()
        tts = bridge.CssTTS(url="http://tts.test", client=service, retry_after_s=60)
        assert await no_audio(tts.speak(DE0, "bs")) and not tts.away
        assert await no_audio(tts.speak(DE0, "bs")) and tts.away  # two in a row
        service.page = False
        assert tts._ask_once(DE0, "bs")[:4] == b"RIFF" and not tts.away  # one that was under way came back fine
        assert (await tts.speak(DE0, "bs"))[1] == "css-tts"
    run(main())


def test_after_a_dialect_change_the_browser_does_not_keep_the_other_dialects_fillers():
    """The fillers of the new dialect are voiced in the background. Until they are there the browser gets an empty
    pack, or a Bernese call would go on with Basel "Mhm, jo"."""
    import threading
    gate = threading.Event()

    class SlowBern(FakeTTS):
        def ask(self, text, dialect, seed=None, background=False):
            if dialect == "be":
                gate.wait(5)
            return self(text, dialect)

    async def main():
        bridge._INTRO.clear()
        eng, h, b, _ = make(tts=SlowBern())
        await eng.start()
        for _ in range(300):
            if b.of("fillers") and b.of("fillers")[0]["clips"]:
                break
            await asyncio.sleep(0.01)
        assert b.of("fillers")[0]["dialect"] == "bs" and b.of("fillers")[0]["clips"]
        await eng.set_dialect("be")
        last = b.of("fillers")[-1]
        assert last["dialect"] == "be" and last["clips"] == {}  # at once, not after the voice
        gate.set()
        for _ in range(300):
            if b.of("fillers")[-1]["clips"] and b.of("fillers")[-1]["dialect"] == "be":
                break
            await asyncio.sleep(0.01)
        assert b.of("fillers")[-1]["dialect"] == "be" and b.of("fillers")[-1]["clips"]
        await eng.close()
    run(main())


def test_one_busy_answer_or_one_failure_does_not_take_css_tts_away_from_everyone():
    """css-tts generates one answer at a time. "Busy" (503) means no audio for that sentence, nothing more; the
    service counts as away only after failures in a row, and one good answer starts the count again."""
    rate = lambda wav: int.from_bytes(wav[24:28], "little")  # noqa: E731

    async def main():
        service = BusyCssTts()
        tts = bridge.CssTTS(url="http://tts.test", client=service, retry_after_s=60)
        assert tts.timeout_s == bridge.TTS_TIMEOUT_S and tts.timeout_s >= 8 + 3
        assert tts.away_after == bridge.TTS_AWAY_AFTER == 2
        service.status = 503
        for _ in range(5):
            assert await no_audio(tts.speak(DE0, "bs")) and not tts.away
        assert service.asked == 5  # asked every time: busy is not away
        service.status = 200
        wav, by = await tts.speak(DE0, "bs")
        assert by == "css-tts" and rate(wav) == 24000

        service.down = True  # no connection
        assert await no_audio(tts.speak(DE0, "bs")) and not tts.away  # one failure can be chance
        service.down = False
        assert (await tts.speak(DE0, "bs"))[1] == "css-tts"  # it answered: the count starts again
        service.down = True
        await no_audio(tts.speak(DE0, "bs"))
        assert not tts.away
        await no_audio(tts.speak(DE0, "bs"))
        assert tts.away  # two in a row
        asked = service.asked
        assert await no_audio(tts.speak(DE0, "bs")) and service.asked == asked  # left alone for a while

        broken = bridge.CssTTS(url="http://tts.test", client=service, away_after=3)
        service.down, service.status = False, 500
        for _ in range(3):
            assert not broken.away
            assert await no_audio(broken.speak(DE0, "bs"))
        assert broken.away

        # busy while this caller's answer is voiced: those sentences are captions, the service stays
        service.status = 200
        both = bridge.CssTTS(url="http://tts.test", client=service)
        eng, _, b = engine_on(DialectVoice(translators=[FakeTranslator()], tts=both, prepared=lambda d: FakePrepared(d)),
                              answer_script(says=(DE0, DE1), cards=False))
        await eng.start()
        service.status = 503
        await eng.on_text(1, "Was zahle ich?")
        await b.wait_for("done", turn=1)
        service.status = 200
        await eng.on_text(2, "Und jetzt?")
        await b.wait_for("done", turn=2)
        rates = [m["audio"] and rate(base64.b64decode(m["audio"])) for m in b.of("say")]
        assert rates == [None, None, 24000, 24000] and not both.away, rates
        assert all(m["text"] for m in b.of("say"))
        await eng.close()
    bridge._INTRO.clear()
    run(main())
    bridge._INTRO.clear()
    timeout = bridge.CssTTS(url="http://tts.test", timeout_s=3.0)._http().timeout
    assert (timeout.read, timeout.connect) == (3.0, 2.0)


def test_a_notice_without_audio_is_not_kept():
    """css-tts is away at the first call: the notice has no audio (the caller reads it) and nothing is kept, so
    the next caller hears it once the service is back; that one is kept."""
    rate = lambda audio: int.from_bytes(base64.b64decode(audio)[24:28], "little")  # noqa: E731
    text = "Wie kann ich Ihnen helfen?"

    async def main():
        bridge._INTRO.clear()
        service = BusyCssTts()
        tts = bridge.CssTTS(url="http://tts.test", client=service, retry_after_s=60)
        voice = DialectVoice(translators=[FakeTranslator()], tts=tts, prepared=lambda d: FakePrepared(d))
        tts.mark_away()
        eng, _, _ = engine_on(voice)
        assert await eng.intro_audio(text) is None and not bridge._INTRO and service.asked == 0
        tts._down_until = 0.0  # the service is back
        other, _, _ = engine_on(voice)
        assert rate(await other.intro_audio(text)) == 24000
        asked = service.asked
        assert rate(await other.intro_audio(text)) == 24000 and service.asked == asked  # kept
        bridge._INTRO.clear()
    run(main())


def test_the_guard_gets_the_question_without_personal_numbers():
    """BRIDGE_GUARD: css_guard's reading of the question is a call to the gateway. It gets the text the harness
    itself keeps (number removed); the harness still gets the caller's words, it has to see that a number was there."""
    asked: list[str] = []

    class Guard:
        async def check_input(self, text, history=None):
            asked.append(text)
            return types.SimpleNamespace(violation=False, score=0.1, source="llm", detail="INSURANCE", ms=1)

        async def check_sentence(self, sentence):
            return types.SimpleNamespace(violation=False, score=0.0, source="llm", detail="ok", ms=1)

    said = "Meine Versichertennummer ist 756.1234.5678.97, was soll ich nehmen?"

    async def main():
        eng, h, b, _ = make(answer_script(says=(DE0,), cards=False))
        eng.guard = Guard()
        await eng.start()
        await eng.on_text(1, said)
        await b.wait_for("done", turn=1)
        await eng.close()
        assert len(asked) == 1 and "756" not in asked[0] and "5678" not in asked[0], asked
        assert asked[0].endswith("was soll ich nehmen?")
        assert [e.text for e in h.fed if isinstance(e, Transcript)] == [said]
    run(main())


class _SlowGuard:
    """css_guard stand-in: `bad` sentences are medical advice; `slow` maps a sentence to how long its verdict takes."""

    def __init__(self, bad=(), slow=None):
        self.bad, self.slow = set(bad), slow or {}

    async def check_input(self, text, history=None):
        return types.SimpleNamespace(violation=False, score=0.0, source="llm", detail="INSURANCE", ms=1)

    async def check_sentence(self, sentence):
        await asyncio.sleep(self.slow.get(sentence, 0.0))
        bad = sentence in self.bad
        return types.SimpleNamespace(violation=bad, score=float(bad), source="llm", detail="advice" if bad else "ok", ms=1)


ADVICE = "Nehmen Sie zweimal täglich eine Tablette."


def _withdrawn(says, guard, tts=None, then=None, wait=0.0):
    """One turn with the guard on. `says`: the sentences the model writes; `then`: emitted 0.15 s later."""
    def script(h, ev):
        async def go():
            if isinstance(ev, Transcript) and ev.kind == "final":
                h.emit(*(Say(1, i, s) for i, s in enumerate(says)))
                if then is None:
                    h.emit(TurnDone(1, "explain", {"completed": True}))
                else:
                    await asyncio.sleep(0.15)
                    h.emit(*then)
        return go()

    async def main():
        eng, h, b, _ = make(script, tts=tts)
        eng.guard = guard
        await eng.start()
        await eng.on_text(1, "Was soll ich nehmen?")
        await b.wait_for("done", turn=1)
        await asyncio.sleep(wait)  # slow renders and verdicts finish after `done`: still nothing more is sent
        await eng.close()
        return [m["text_de"] for m in b.of("say")]
    return run(main())


def test_an_earlier_sentence_of_a_withdrawn_answer_is_spoken_only_if_its_own_check_passed():
    """css_guard flags sentence 1 while sentence 0 is still being voiced (not sent yet). Sentence 0 was written
    before the advice and has its own verdict: it is spoken, in order, exactly as if it had been quicker; then
    the refusal, once. A sentence 0 whose own (late) verdict is bad is never spoken."""
    from css_harness import texts
    refusal = texts.fixed("medical", "de")
    refusal += " " + texts.fixed("emergency", "de")  # the 144 sentence always follows a withdrawn answer
    slow_voice = lambda: FakeTTS(delays={"Franchise": 0.4})  # noqa: E731  sentence 0 renders slowly
    assert _withdrawn((DE0, ADVICE, DE1), _SlowGuard(bad={ADVICE}), slow_voice(), wait=0.5) == [DE0, refusal]
    late_bad = _SlowGuard(bad={DE0, ADVICE}, slow={DE0: 0.3})  # sentence 0's own verdict comes after sentence 1's
    assert _withdrawn((DE0, ADVICE, DE1), late_bad, slow_voice(), wait=0.5) == [refusal]
    assert _withdrawn((DE0, ADVICE, DE1), late_bad, wait=0.5) == [refusal]  # the same with a quick voice


def test_after_a_late_guard_cancel_nothing_of_the_withdrawn_answer_is_sent():
    """The harness's late safety label (`Cancel(reason="late_guard")`) on top of css_guard: an earlier sentence
    that is still being voiced, one whose verdict is still out, and the refusal that took a flagged sentence's
    place all belong to the withdrawn answer. Only the handover sentences that follow the cancel are spoken."""
    from css_harness import texts
    handover = texts.fixed("emergency", "de")
    then = (Cancel(1, 1, reason="late_guard"), Say(1, 3, handover, fixed=True, last=True),
            TurnDone(1, "handover", {"completed": True}))
    slow_voice = lambda: FakeTTS(delays={"Franchise": 0.5})  # noqa: E731  sentence 0 is not sent before the cancel
    # sentence 0 still rendering, sentence 1 already withdrawn (the refusal waits behind sentence 0)
    assert _withdrawn((DE0, ADVICE, DE1), _SlowGuard(bad={ADVICE}), slow_voice(), then, wait=0.7) == [handover]
    # sentence 0 rendered, its verdict still out when the cancel comes
    assert _withdrawn((DE0, ADVICE, DE1), _SlowGuard(bad={ADVICE}, slow={DE0: 0.4}), None, then, wait=0.6) == [handover]
    # a verdict that says "advice" after the cancel does not bring a refusal back
    assert _withdrawn((DE0, DE1), _SlowGuard(bad={DE0}, slow={DE0: 0.4}), None, then, wait=0.6) == [handover]


def test_the_missing_few_shot_pool_is_said_once_and_readiness_reports_it(tmp_path=None):
    import tempfile
    d = Path(tmp_path or tempfile.mkdtemp())
    pool = d / "train.jsonl"
    pool.write_text('{"messages": []}\n', encoding="utf-8")
    logged: list[str] = []
    with _Settings(_FEWSHOT_WARNED=False, _VOICE=None, log=lambda *a: logged.append(" ".join(map(str, a)))), \
            _Env(LLM_BASE_URL="https://llm.test/v1", LLM_API_KEY="k", LLM_NAME="m", BRIDGE_TRANSLATOR="api",
                 VOICEBOT_NO_DOTENV="1", APERTUS_ENV_FILE=None, INFOMANIAK_API_KEY=None, INFOMANIAK_PRODUCT_ID=None):
        old = bridge.GatewayTranslator.POOL
        try:
            bridge.GatewayTranslator.POOL = d / "nowhere.jsonl"
            assert not bridge.fewshot_loaded()
            voice = DialectVoice(tts=FakeTTS(), prepared=lambda dialect: FakePrepared(dialect))  # the start of the first call
            assert [tr.name for tr in voice.translators] == ["api"]
            DialectVoice(tts=FakeTTS(), prepared=lambda dialect: FakePrepared(dialect))
            warnings = [m for m in logged if "few-shot" in m]
            assert len(warnings) == 1 and "WARNING" in warnings[0] and "nowhere.jsonl" in warnings[0], logged
            r = bridge.readiness()  # before the first call: what the settings promise
            assert r["fewshot_loaded"] is False and r["fewshot_needed"] is True
            assert r["translator"] == ["api"] and r["translator_ready"] is True and r["voice_installed"] is True
            assert len([m for m in logged if "few-shot" in m]) == 1  # asking again does not say it again

            bridge.GatewayTranslator.POOL = pool
            bridge._VOICE = DialectVoice(tts=bridge.CssTTS(url="http://tts.test", client=FakeCssTts()),
                                         prepared=lambda dialect: FakePrepared(dialect))
            r = bridge.readiness()
            assert r["fewshot_loaded"] is True and (r["voice"], r["voice_away"]) == ("css-tts", False)
            bridge._VOICE.tts.mark_away()
            bridge._VOICE.translators[0]._down_until = time.monotonic() + 60  # left out for a moment: still set up
            r = bridge.readiness()
            assert r["voice_away"] is True and r["translator_ready"] is True

            with _Env(LLM_BASE_URL=None, LLM_API_KEY=None):
                bridge._VOICE = DialectVoice(tts=FakeTTS(), prepared=lambda dialect: FakePrepared(dialect))
                r = bridge.readiness()  # no endpoint at all: every free sentence would be the "see the screen" one
                assert r["translator"] == [] and r["translator_ready"] is False and r["fewshot_needed"] is False
        finally:
            bridge.GatewayTranslator.POOL = old


def test_no_dotenv_reads_no_env_file_of_the_checkout(tmp_path=None):
    """VOICEBOT_NO_DOTENV=1 (deployed): keys come from the process environment. Only a file named on purpose
    (APERTUS_ENV_FILE) is still read."""
    import tempfile
    d = Path(tmp_path or tempfile.mkdtemp())
    named = d / "named.env"
    named.write_text("INFOMANIAK_API_KEY=from-file\nINFOMANIAK_PRODUCT_ID=7\n", encoding="utf-8")
    with _Env(VOICEBOT_NO_DOTENV=None, APERTUS_ENV_FILE=None):
        assert bridge.REPO / ".env" in bridge._env_files()
    with _Env(VOICEBOT_NO_DOTENV="1", APERTUS_ENV_FILE=None, INFOMANIAK_API_KEY=None, INFOMANIAK_PRODUCT_ID=None):
        assert bridge._env_files() == [] and bridge.infomaniak_settings() is None
        os.environ["INFOMANIAK_API_KEY"], os.environ["INFOMANIAK_PRODUCT_ID"] = "from-env", "9"
        assert bridge.infomaniak_settings()[1] == "from-env"
    with _Env(VOICEBOT_NO_DOTENV="1", APERTUS_ENV_FILE=str(named), INFOMANIAK_API_KEY=None, INFOMANIAK_PRODUCT_ID=None):
        assert bridge._env_files() == [named] and bridge.infomaniak_settings()[1] == "from-file"


def test_the_greeting_caption_is_the_words_of_the_sound_and_none_while_css_tts_is_busy():
    """css-tts answers 503 (busy, not away): the notice has no sound and no spoken words, so main.py shows its text.
    Once css-tts speaks it, the caption words come with that sound."""
    import main as backend
    notice = backend.INTRO_SPOKEN
    rate = lambda audio: int.from_bytes(base64.b64decode(audio)[24:28], "little")  # noqa: E731

    async def main():
        bridge._INTRO.clear()
        service = BusyCssTts()
        tts = bridge.CssTTS(url="http://tts.test", client=service, retry_after_s=60, away_after=99)
        voice = DialectVoice(translators=[FakeTranslator()], tts=tts, prepared=lambda d: FakePrepared(d))
        service.status = 503
        eng, _, _ = engine_on(voice)
        assert await eng.intro_audio(notice) is None and eng.intro_said(notice) is None and not tts.away
        # css-tts is back: its voice, and the words of that sound
        service.status = 200
        other, _, _ = engine_on(voice)
        assert rate(await other.intro_audio(notice)) == 24000
        said = other.intro_said(notice)
        assert said and said != notice and "ich bi Cassie" in said, said
        # no sound, no spoken words: an engine that has not made the notice says nothing about it
        fourth, _, _ = engine_on(voice)
        assert fourth.intro_said("Etwas anderes.") is None
        bridge._INTRO.clear()
    run(main())


# ---------------------------------------------------------------------- the caller's language (lang_id via main.py)

def test_the_audio_confidence_reaches_the_harness_instead_of_a_fixed_value():
    async def main():
        eng, h, b, _ = make(answer_script(says=("Vous payez 370 francs.",)))
        await eng.start()
        await eng.on_language(1, "fr", 0.95, True)       # a settled French conversation, the caller says "Oui."
        await eng.on_transcript(1, "Oui.", "fr", final=False)
        await eng.on_commit(1)
        await b.wait_for("done", turn=1)
        await eng.on_transcript(2, "Combien ?", "fr", final=True)  # nobody said how sure: the old 0.8
        await b.wait_for("done", turn=2)
        await eng.close()
        finals = [ev for ev in h.fed if isinstance(ev, Transcript) and ev.kind == "final"]
        assert [(ev.lang, ev.lang_prob) for ev in finals] == [("fr", 0.95), ("fr", 0.8)]
    run(main())


def test_no_dialect_fillers_while_the_caller_speaks_french_or_italian():
    async def main():
        eng, h, b, voice = make(answer_script(), filler_after_s=1.0)

        async def fillers(n: int) -> list[dict]:  # the voice renders them in the background first
            for _ in range(200):
                if len(b.of("fillers")) >= n:
                    break
                await asyncio.sleep(0.01)
            await asyncio.sleep(0.02)  # and no more than that
            return b.of("fillers")

        await eng.start()
        assert len(await fillers(1)) == 1 and b.of("fillers")[0]["clips"]
        for _ in range(300):  # the French ones are voiced after the dialect's
            if "fr" in voice._own_fillers:
                break
            await asyncio.sleep(0.01)
        await eng.on_transcript(1, "Combien dois-je payer ?", "fr", final=False)
        french = b.of("fillers")[-1]["clips"]
        assert french and all(c["id"].startswith("fr-") for cs in french.values() for c in cs)  # no "Mhm, jo"
        await eng.on_transcript(1, "Combien dois-je payer avec une franchise de 300 francs ?", "fr", final=False)
        assert len(b.of("fillers")) == 2                 # said once
        await eng.set_dialect("be")
        await asyncio.sleep(0.3)
        assert len(b.of("fillers")) == 2                 # a dialect chip does not bring them back for a French caller
        n = len(b.of("fillers"))
        await eng.on_transcript(2, "Was zahle ich?", "de", final=False)
        # German again: the French clips go at once (an empty pack), the Bernese ones follow when they are voiced
        assert b.of("fillers")[n]["clips"] == {} and b.of("fillers")[n]["dialect"] == "be"
        assert len(await fillers(n + 2)) == n + 2 and b.of("fillers")[-1]["clips"] and b.of("fillers")[-1]["dialect"] == "be"
        await eng.on_transcript(3, "Quanto devo pagare?", "it", final=False)
        assert len(b.of("fillers")) == n + 3 and b.of("fillers")[-1]["clips"] == {}
        await eng.reset()                                # a new conversation starts in German
        assert len(await fillers(n + 4)) == n + 4 and b.of("fillers")[-1]["clips"]
        await eng.close()
    run(main())


def test_an_italian_caller_reads_the_german_answer_and_hears_no_dialect():
    async def main():
        tts = FakeTTS()
        eng, h, b, _ = make(answer_script(says=(DE0, DE1)), tts=tts)
        await eng.start()
        await eng.on_language(1, "it", 0.9, False)
        await eng.on_transcript(1, "Quanto devo pagare con una franchigia di 300 franchi?", "it", final=False)
        await eng.on_commit(1)
        await b.wait_for("done", turn=1)
        await eng.close()
        says = b.of("say")
        assert [s.get("text_de") or s["text"] for s in says] == [DE0, DE1]
        assert all(not s.get("audio") for s in says), "an Italian caller must not get the Swiss German voice"
        assert b.of("fillers")[-1]["clips"] == {}, "nor Swiss German fillers, also after the harness answered in German"
        final = next(ev for ev in h.fed if isinstance(ev, Transcript) and ev.kind == "final")
        assert final.lang == "it" and final.lang_prob == 0.9
    run(main())


def test_an_italian_caller_keeps_no_fillers_when_the_harness_answers_in_german():
    async def script(h, ev):
        if isinstance(ev, Transcript) and ev.kind == "final":
            h.emit(Trace(ev.turn_id, "read", {"route": "answer", "lang": "de"}),  # the harness has no Italian
                   Say(ev.turn_id, 0, DE1, lang="de", numbers=(), last=True),
                   TurnDone(ev.turn_id, "answer", {"completed": True}))

    async def main():
        class ItalianCssTts(FakeTTS):  # css-tts speaks Italian: a German answer must still not reach it
            def ask(self, text, dialect, seed=None, background=False):
                self.texts.append(text)
                return silent_wav(0.3)

        eng, h, b, _ = make(script, tts=ItalianCssTts())
        await eng.start()
        await eng.on_transcript(1, "Quanto devo pagare?", "it", final=True)
        await b.wait_for("done", turn=1)
        assert b.of("fillers")[-1]["clips"] == {} and not b.of("say")[0].get("audio")
        await eng.on_transcript(2, "Was zahle ich?", "de", final=True)   # German again: the dialect is back
        await b.wait_for("done", turn=2)
        assert b.of("fillers")[-1]["clips"] and b.of("say")[-1].get("audio")
        await eng.close()
    run(main())


def test_dialect_id_decision_goes_to_the_trace_and_changes_nothing():
    class Trace_:
        def __init__(self):
            self.lines = []

        def write(self, record):
            self.lines.append(record)

    async def main():
        eng, h, b, _ = make(answer_script())
        eng._deps = types.SimpleNamespace(trace=Trace_())
        await eng.start()
        decision = {"dialect": "be", "label": "Bern", "switch": "auto", "confidence": 0.84, "top": "be", "turns": 3,
                    "probs": {"be": 0.84}, "current": "bs", "evidence": True, "ms": 25}
        await eng.on_dialect_id(3, decision)
        line = eng._deps.trace.lines[-1]
        assert line["stage"] == "dialect_id" and line["turn_id"] == 3 and line["dialect"] == "be" and "session_id" in line
        assert eng.dialect == "bs" and not b.of("fillers")[1:]  # only main.py switches, after the caller said yes
        await eng.close()
        await eng.on_dialect_id(4, decision)  # a late score after the call ended: nothing written
        assert len(eng._deps.trace.lines) == 1
        no_trace, _, _, _ = make()
        await no_trace.on_dialect_id(1, decision)  # deps without a trace (tests, the lab): no error
    run(main())


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    for name, fn in tests:
        t0 = time.monotonic()
        fn()
        print(f"ok  {name}  ({time.monotonic() - t0:.2f} s)")
    print("bridge: ok")


# ---------------------------------------------------------------------- the dialect classifier gates the translator

def test_css_tts_reads_standard_german_as_written():
    """"hd": a caller the dialect classifier heard speaking Standard German. css-tts gets the text as written, with
    no dialect spelling and no dialect number words."""
    service = FakeCssTts()
    tts = bridge.CssTTS(url="http://tts.test", client=service)
    assert tts.ask("Sie zahlen 370 Franken.", "hd")
    assert service.bodies == [{"text": "Sie zahlen 370 Franken.", "lang": "de", "dialect": False, "stream": False}]


def test_a_standard_german_speaker_gets_no_translation():
    """set_standard(True): German answers are spoken as written, the translator is never asked, and the fillers are
    Standard German. set_standard(False): translated into the dialect again."""
    async def main():
        tr = FakeTranslator()
        tts = FakeTTS()
        eng, h, b, voice = make(answer_script(says=(DE0,), cards=False), translator=tr, tts=tts)
        await eng.start()
        await eng.set_standard(True)
        await eng.on_transcript(1, "Wie hoch ist meine Franchise?", "de", final=True)
        await b.wait_for("done", turn=1)
        say = b.of("say")[-1]
        assert say["text"] == DE0 and say["audio"] and tr.calls == []
        assert DE0 in tts.asked and DE0 not in tts.texts  # the Standard German voice path, not the dialect one
        for _ in range(100):
            if b.of("fillers") and b.of("fillers")[-1]["dialect"] == "hd":
                break
            await asyncio.sleep(0.01)
        assert b.of("fillers")[-1]["dialect"] == "hd"
        await eng.set_standard(False)
        await eng.on_transcript(2, "Und nochmal?", "de", final=True)
        await b.wait_for("done", turn=2)
        assert b.of("say")[-1]["text"] == "Dialäkt: " + DE0 and tr.calls == [DE0]
        await eng.close()
    run(main())


def test_the_first_answer_waits_for_the_first_dialect_decision():
    """hold_for_dialect: the first German answer is voiced only after the classifier decided (here: Standard
    German), so its first sentence already has the right voice."""
    async def main():
        tr = FakeTranslator()
        eng, h, b, voice = make(answer_script(says=(DE0,), cards=False), translator=tr)
        await eng.start()
        gate = asyncio.get_running_loop().create_future()
        eng.hold_for_dialect(gate, 5.0)
        await eng.on_transcript(1, "Wie hoch ist meine Franchise?", "de", final=True)
        await asyncio.sleep(0.2)
        assert not b.of("say")  # held
        await eng.set_standard(True)
        gate.set_result(None)
        await b.wait_for("done", turn=1)
        assert b.of("say")[-1]["text"] == DE0 and tr.calls == []
        await eng.close()
    run(main())


def test_a_classifier_that_does_not_answer_in_time_leaves_the_dialect_setting():
    async def main():
        tr = FakeTranslator()
        eng, h, b, voice = make(answer_script(says=(DE0,), cards=False), translator=tr)
        await eng.start()
        eng.hold_for_dialect(asyncio.get_running_loop().create_future(), 0.05)  # never decided
        await eng.on_transcript(1, "Wie hoch ist meine Franchise?", "de", final=True)
        await b.wait_for("done", turn=1)
        assert b.of("say")[-1]["text"] == "Dialäkt: " + DE0 and tr.calls == [DE0]
        await eng.close()
    run(main())


def test_a_new_caller_starts_without_the_standard_german_decision():
    """forget_dialect (reset, a new profile): the flag goes at once and nothing waits for an old decision."""
    async def main():
        tr = FakeTranslator()
        eng, h, b, voice = make(answer_script(says=(DE0,), cards=False), translator=tr)
        await eng.start()
        eng.mark_standard(True)
        eng.hold_for_dialect(asyncio.get_running_loop().create_future(), 30.0)  # never decided
        eng.forget_dialect()
        assert not eng.standard
        t0 = time.monotonic()
        await eng.on_transcript(1, "Wie hoch ist meine Franchise?", "de", final=True)
        await b.wait_for("done", turn=1)
        assert time.monotonic() - t0 < 5 and tr.calls == [DE0]
        await eng.close()
    run(main())


def test_a_french_caller_who_asks_for_german_gets_standard_german():
    """Only a caller who speaks German is translated into dialect: a French turn answered in German is spoken as
    written."""
    async def script(h, ev):
        if isinstance(ev, Transcript) and ev.kind == "final":
            h.emit(Trace(ev.turn_id, "read", {"route": "answer", "lang": "de"}),
                   Say(ev.turn_id, 0, DE0, lang="de", numbers=(), last=True),
                   TurnDone(ev.turn_id, "answer", {"completed": True}))

    async def main():
        tr = FakeTranslator()
        eng, h, b, voice = make(script, translator=tr)
        await eng.start()
        await eng.on_transcript(1, "Pouvez-vous répondre en allemand ?", "fr", final=True)
        await b.wait_for("done", turn=1)
        assert b.of("say")[-1]["text"] == DE0 and tr.calls == []
        await eng.close()
    run(main())
