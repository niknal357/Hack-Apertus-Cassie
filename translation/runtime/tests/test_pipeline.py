import threading
import time
from dataclasses import dataclass

from dialect_voice.pipeline import PlaybackClock, SpeakJob, speak_stream


@dataclass
class Audio:
    pcm: bytes
    sample_rate: int
    seconds: float

    @property
    def duration(self) -> float:
        return len(self.pcm) / 2 / self.sample_rate


class FakeTranslator:
    def __init__(self, delay=0.05, drop_numbers=False):
        self.delay, self.drop = delay, drop_numbers
        self.calls = []

    def translate(self, text, dialect, direction="de2gsw"):
        self.calls.append(text)
        time.sleep(self.delay)
        out = text.replace("Sie", "Si")
        return "Si zahle öppis." if self.drop and "⟦" not in text else out


class FakeTTS:
    def synthesize(self, text, d):
        time.sleep(0.05)
        return Audio(b"\0\0" * 2205, 22050, 0.05)


def tokens(text, delay=0.0):
    for w in text.split(" "):
        time.sleep(delay)
        yield w + " "


TEXT = "Ihre Franchise beträgt CHF 300. Sie zahlen 10 % Selbstbehalt. Die Kasse zahlt 630 Franken."


def test_order_and_timings():
    got = []
    clock = PlaybackClock()
    r = speak_stream(tokens(TEXT, 0.01), "be", lambda p, sr, st: (got.append(st.text_gsw), clock(p, sr, st)),
                     translator=FakeTranslator(), tts=FakeTTS())
    assert r.error is None and not r.cancelled
    assert got == ["Ihre Franchise beträgt CHF 300.", "Si zahlen 10 % Selbstbehalt.", "Die Kasse zahlt 630 Franken."]
    s = r.sentences
    assert all(a.t_sentence <= a.t_translated <= a.t_audio for a in s)
    assert s[0].tts_text == "Ihre Franschiise beträgt 300 Franke."


def test_guard_fallback_in_pipeline():
    r = speak_stream(tokens("Sie zahlen 570 Franken."), "zh", lambda *a: None,
                     translator=FakeTranslator(drop_numbers=True), tts=FakeTTS())
    st = r.sentences[0]
    assert st.guard_retried and st.text_gsw == "Si zahlen 570 Franken."


def test_barge_in():
    got = []
    job = SpeakJob(tokens(TEXT * 5, 0.02), "be", lambda p, sr, st: got.append(st.index),
                   translator=FakeTranslator(0.1), tts=FakeTTS())
    time.sleep(0.4)
    job.cancel()
    n = len(got)
    r = job.wait(6)
    assert r.cancelled
    time.sleep(0.3)
    assert len(got) == n and n < 15


# ---- review fixes ------------------------------------------------------------------------
import asyncio  # noqa: E402

import pytest  # noqa: E402

from dialect_voice.pipeline import speak_stream_async  # noqa: E402


def stalled(text, release: threading.Event):
    """Yields ``text`` then blocks (like a hung LLM connection) until ``release`` is set."""
    yield from tokens(text)
    release.wait(30)


def test_caller_cancel_event_not_set_on_completion():
    ev = threading.Event()
    r = speak_stream(tokens(TEXT), "be", lambda *a: None, translator=FakeTranslator(0), tts=FakeTTS(), cancel=ev)
    assert not ev.is_set() and not r.cancelled and len(r.sentences) == 3


def test_barge_in_with_stalled_stream():
    release = threading.Event()
    got = []
    job = SpeakJob(stalled("Sie zahlen 570 Franken. Danach", release), "be", lambda p, sr, st: got.append(st.index),
                   translator=FakeTranslator(0), tts=FakeTTS())
    time.sleep(0.4)
    assert got == [0]
    t = time.perf_counter()
    job.cancel()
    r = job.wait(2)
    release.set()
    assert r is not None and r.cancelled and time.perf_counter() - t < 1.5
    assert len(r.sentences) == 1     # the stalled fragment "Danach" is never spoken


class FlakyTranslator(FakeTranslator):
    def translate(self, text, dialect, direction="de2gsw"):
        if "Selbstbehalt" in text:
            raise RuntimeError("boom")
        return super().translate(text, dialect, direction)


class FlakyTTS(FakeTTS):
    def synthesize(self, text, d):
        if "630" in text:
            raise RuntimeError("voice down")
        return super().synthesize(text, d)


def test_translator_error_falls_back_per_sentence():
    got = []
    r = speak_stream(tokens(TEXT), "be", lambda p, sr, st: got.append(st.text_gsw),
                     translator=FlakyTranslator(0), tts=FakeTTS())
    assert r.error is None and len(got) == 3
    st = r.sentences[1]
    assert st.guard_fallback and st.text_gsw == "Sie zahlen 10 % Selbstbehalt." and "boom" in st.error


def test_tts_error_skips_sentence_and_continues():
    got = []
    r = speak_stream(tokens(TEXT + " Danke."), "be", lambda p, sr, st: got.append(st.index),
                     translator=FakeTranslator(0), tts=FlakyTTS())
    assert r.error is None and got == [0, 1, 3]
    assert r.sentences[2].skipped and "voice down" in r.sentences[2].error


def broken_stream(text):
    yield from tokens(text)
    raise ConnectionError("stream reset")


def test_upstream_error_no_flush():
    got = []
    r = speak_stream(broken_stream("Sie zahlen 570 Franken. Die Kasse zahlt"), "be",
                     lambda p, sr, st: got.append(st.source_de), translator=FakeTranslator(0), tts=FakeTTS())
    assert isinstance(r.error, ConnectionError)
    assert got == ["Sie zahlen 570 Franken."]


def test_callback_error_stops_and_is_reported():
    def cb(p, sr, st):
        raise ValueError("player gone")

    r = speak_stream(tokens(TEXT), "be", cb, translator=FakeTranslator(0), tts=FakeTTS())
    assert isinstance(r.error, ValueError) and len(r.sentences) == 1


def test_markdown_stripped_before_translation():
    tr = FakeTranslator(0)
    r = speak_stream(iter(["**Sie** zahlen `570` Franken."]), "be", lambda *a: None, translator=tr, tts=FakeTTS())
    assert tr.calls == ["Sie zahlen 570 Franken."]
    assert r.sentences[0].source_de == "**Sie** zahlen `570` Franken."   # screen text untouched


def test_finish_reason_length_falls_back():
    class Tr:
        def translate_ex(self, text, dialect, direction="de2gsw"):
            from dialect_voice.translator import TranslationResult
            return TranslationResult("Si zahle 570 Franke und", 0.0, 1, 1, False, "length")

    r = speak_stream(iter(["Sie zahlen 570 Franken."]), "be", lambda *a: None, translator=Tr(), tts=FakeTTS())
    st = r.sentences[0]
    assert st.guard_fallback and st.guard_reason == "max_tokens" and st.text_gsw == "Sie zahlen 570 Franken."


# ---- async ---------------------------------------------------------------------------------
async def atokens(text, delay=0.0):
    for t in tokens(text):
        await asyncio.sleep(delay)
        yield t


def test_async_ordered_awaited_delivery():
    events = []

    async def on_audio(pcm, sr, st):
        events.append(("start", st.index))
        await asyncio.sleep(0.08 if st.index == 0 else 0.0)   # slow first callback must not reorder
        events.append(("end", st.index))

    async def main():
        return await speak_stream_async(atokens(TEXT), "be", on_audio, translator=FakeTranslator(0), tts=FakeTTS())

    r = asyncio.run(main())
    assert r.error is None and not r.cancelled
    assert events == [("start", 0), ("end", 0), ("start", 1), ("end", 1), ("start", 2), ("end", 2)]


def test_async_sync_callback_and_cancel_event_untouched():
    got, ev = [], threading.Event()

    async def main():
        return await speak_stream_async(atokens(TEXT), "be", lambda p, sr, st: got.append(st.index),
                                        translator=FakeTranslator(0), tts=FakeTTS(), cancel=ev)

    r = asyncio.run(main())
    assert got == [0, 1, 2] and not ev.is_set() and not r.cancelled


def test_async_callback_error_propagates():
    async def on_audio(pcm, sr, st):
        raise ValueError("ws closed")

    async def main():
        return await speak_stream_async(atokens(TEXT), "be", on_audio, translator=FakeTranslator(0), tts=FakeTTS())

    r = asyncio.run(main())
    assert isinstance(r.error, ValueError)


def test_async_upstream_error_no_flush():
    async def broken():
        yield "Sie zahlen 570 Franken. "
        yield "Die Kasse"
        raise ConnectionError("reset")

    got = []

    async def main():
        return await speak_stream_async(broken(), "be", lambda p, sr, st: got.append(st.source_de),
                                        translator=FakeTranslator(0), tts=FakeTTS())

    r = asyncio.run(main())
    assert isinstance(r.error, ConnectionError) and got == ["Sie zahlen 570 Franken."]


def test_async_barge_in_with_stalled_stream():
    async def hung():
        yield "Sie zahlen 570 Franken. "
        yield "Danach"
        await asyncio.sleep(3600)

    got = []

    async def main():
        ev = asyncio.Event()
        task = asyncio.create_task(speak_stream_async(hung(), "be", lambda p, sr, st: got.append(st.index),
                                                      translator=FakeTranslator(0), tts=FakeTTS(), cancel=ev))
        await asyncio.sleep(0.4)
        ev.set()
        return await asyncio.wait_for(task, 3)

    t = time.perf_counter()
    r = asyncio.run(main())
    assert r.cancelled and got == [0] and time.perf_counter() - t < 3


def test_async_outer_task_cancel_does_not_hang():
    async def hung():
        yield "Sie zahlen 570 Franken. "
        await asyncio.sleep(3600)

    async def main():
        task = asyncio.create_task(speak_stream_async(hung(), "be", lambda *a: None,
                                                      translator=FakeTranslator(0), tts=FakeTTS()))
        await asyncio.sleep(0.3)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await asyncio.wait_for(task, 3)

    t = time.perf_counter()
    asyncio.run(main())
    assert time.perf_counter() - t < 3
