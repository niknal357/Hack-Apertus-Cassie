"""Streamed Standard German LLM answer -> dialect audio, sentence by sentence.

    LLM tokens ─▶ [reader thread: chunker] ─▶ q1 ─▶ [translator thread: translate + number guard]
               ─▶ q2 ─▶ [tts thread: tts_normalize + tts] ─▶ on_audio(pcm, sample_rate, info)

Three stages run concurrently, so sentence N+1 is translated while sentence N is synthesised
(and played by the caller). ``on_audio`` is called from the TTS thread, in sentence order; it
should hand the PCM to a player queue and return quickly.

Barge-in: call ``cancel.set()`` (a ``threading.Event`` you pass in, or ``SpeakJob.cancel()``).
The translator and TTS workers poll their queues with a timeout, so they stop at the next check
even if the upstream LLM stream is stalled, and no further audio is delivered. The caller's event
is only read, never set; the pipeline uses its own internal shutdown event.

Failure handling:
- translator error on one sentence -> that sentence is spoken in Standard German (``error`` set,
  ``guard_fallback``); the rest of the answer continues.
- TTS error on one sentence -> that sentence is skipped (``skipped``, ``error``); the rest continues.
- upstream stream error -> ``SpeakResult.error``; sentences completed before it are still spoken, the
  truncated fragment in the chunker buffer is NOT flushed.
- ``on_audio`` raising -> ``SpeakResult.error``, pipeline stops.
"""

from __future__ import annotations

import asyncio
import inspect
import queue
import threading
import time
from dataclasses import asdict, dataclass, field
from typing import AsyncIterable, Callable, Iterable

from .chunker import SentenceChunker
from .guard import guarded_translate, strip_markdown, tts_normalize

_DONE = object()
POLL_S = 0.05


@dataclass
class SentenceTiming:
    index: int
    source_de: str                # as streamed (authoritative screen text, may contain markdown)
    text_gsw: str = ""
    tts_text: str = ""
    t_sentence: float = 0.0       # sentence complete in the LLM stream (s since start)
    t_translated: float = 0.0
    t_audio: float = 0.0          # PCM ready / handed to on_audio
    translate_s: float = 0.0
    tts_s: float = 0.0
    audio_s: float = 0.0          # duration of the synthesised audio
    guard_ok: bool = True
    guard_retried: bool = False
    guard_fallback: bool = False
    guard_reason: str = ""        # numbers | empty | too_long | max_tokens | error
    identical: bool = False       # translation == source (accepted, flagged)
    skipped: bool = False         # no audio (TTS failed)
    error: str = ""               # translator / TTS exception for this sentence

    def dict(self) -> dict:
        return asdict(self)


@dataclass
class SpeakResult:
    sentences: list[SentenceTiming] = field(default_factory=list)
    t_first_token: float | None = None
    t_llm_done: float | None = None
    cancelled: bool = False
    error: BaseException | None = None


AudioCallback = Callable[[bytes, int, SentenceTiming], None]


class _AnyEvent:
    """Read-only OR of several events (threading.Event or asyncio.Event): ``is_set()`` only."""

    def __init__(self, *events):
        self.events = [e for e in events if e is not None]

    def is_set(self) -> bool:
        return any(e.is_set() for e in self.events)


def _translate_fn(translator, dialect: str, direction: str):
    ex = getattr(translator, "translate_ex", None)
    if callable(ex):
        return lambda s: ex(s, dialect, direction)      # TranslationResult with finish_reason
    return lambda s: translator.translate(s, dialect, direction)


def speak_stream(llm_token_iter: Iterable[str], dialect: str, on_audio: AudioCallback, *,
                 translator, tts, cancel=None, t0: float | None = None,
                 direction: str = "de2gsw", translate: bool = True, poll: float = POLL_S) -> SpeakResult:
    """Blocking. Returns per-sentence timings (seconds relative to ``t0``, default: call time).

    ``translator``: a ``Translator`` (or anything with ``translate(text, dialect, direction)``).
    ``tts``: anything with ``synthesize(text, dialect)`` returning an object with ``pcm`` (int16 mono),
    ``sample_rate``, ``seconds`` (synthesis time) and ``duration``. The voicebot does not use this pipeline
    (bridge.py voices through css-tts). ``translate=False`` speaks the stream as is (e.g. reviewed
    dialect templates). ``cancel``: anything with ``is_set()``; never set by this function.
    """
    user_cancel = cancel
    stop = threading.Event()                      # internal shutdown
    halted = _AnyEvent(user_cancel, stop)
    t0 = time.perf_counter() if t0 is None else t0
    now = lambda: time.perf_counter() - t0  # noqa: E731
    res = SpeakResult()
    q1: queue.Queue = queue.Queue()
    q2: queue.Queue = queue.Queue()
    errors: list[BaseException] = []
    tr_fn = _translate_fn(translator, dialect, direction) if translate else None

    def get(q):
        """Next item, or _DONE once halted. Never blocks longer than ``poll`` without re-checking."""
        while True:
            if halted.is_set():
                return _DONE
            try:
                return q.get(timeout=poll)
            except queue.Empty:
                continue

    def reader():
        try:
            ch = SentenceChunker()
            idx = 0
            for tok in llm_token_iter:
                if halted.is_set():
                    return
                if res.t_first_token is None:
                    res.t_first_token = now()
                for s in ch.feed(tok):
                    q1.put(SentenceTiming(idx, s, t_sentence=now()))
                    idx += 1
            res.t_llm_done = now()
            if not halted.is_set():
                for s in ch.flush():
                    q1.put(SentenceTiming(idx, s, t_sentence=now()))
                    idx += 1
        except BaseException as e:  # noqa: BLE001  upstream error: drop the truncated fragment
            errors.append(e)
        finally:
            q1.put(_DONE)

    def translator_worker():
        try:
            while True:
                st = get(q1)
                if st is _DONE or halted.is_set():
                    break
                a = time.perf_counter()
                src = strip_markdown(st.source_de)
                if not src:
                    continue
                if translate:
                    try:
                        g = guarded_translate(tr_fn, src)
                        st.text_gsw, st.guard_ok, st.guard_retried, st.guard_fallback = \
                            g.text, g.ok, g.retried, g.fallback
                        st.guard_reason, st.identical = g.reason, g.identical
                    except Exception as e:  # noqa: BLE001  one bad sentence must not end the answer
                        st.text_gsw, st.guard_ok, st.guard_fallback = src, False, True
                        st.guard_reason, st.error = "error", f"translate: {e!r}"
                else:
                    st.text_gsw = src
                st.translate_s = time.perf_counter() - a
                st.t_translated = now()
                q2.put(st)
        finally:
            q2.put(_DONE)

    def tts_worker():
        try:
            while True:
                st = get(q2)
                if st is _DONE or halted.is_set():
                    break
                try:
                    st.tts_text = tts_normalize(st.text_gsw, dialect)
                    audio = tts.synthesize(st.tts_text, dialect)
                except Exception as e:  # noqa: BLE001  skip this sentence, keep going
                    st.skipped, st.error = True, (st.error + "; " if st.error else "") + f"tts: {e!r}"
                    res.sentences.append(st)
                    continue
                st.tts_s, st.audio_s = audio.seconds, audio.duration
                if halted.is_set():
                    break
                st.t_audio = now()
                res.sentences.append(st)
                on_audio(audio.pcm, audio.sample_rate, st)
        except BaseException as e:  # noqa: BLE001  on_audio failed: stop everything
            errors.append(e)
            stop.set()

    threads = [threading.Thread(target=f, daemon=True, name=f"dv-{f.__name__}")
               for f in (reader, translator_worker, tts_worker)]
    for t in threads:
        t.start()
    threads[2].join()
    stop.set()             # internal: stop the reader/translator if TTS ended early
    threads[1].join(timeout=5)
    threads[0].join(timeout=poll)   # may be blocked in a stalled upstream iterator: daemon, let it go
    res.cancelled = bool(user_cancel is not None and user_cancel.is_set())
    res.error = errors[0] if errors else None
    return res


class SpeakJob:
    """Run ``speak_stream`` in the background; ``cancel()`` for barge-in, ``wait()`` for timings."""

    def __init__(self, llm_token_iter, dialect, on_audio, **kw):
        self.event = threading.Event()
        self.result: SpeakResult | None = None
        self._t = threading.Thread(target=self._run, args=(llm_token_iter, dialect, on_audio), kwargs=kw,
                                   daemon=True)
        self._t.start()

    def _run(self, it, d, cb, **kw):
        self.result = speak_stream(it, d, cb, cancel=self.event, **kw)

    def cancel(self):
        self.event.set()

    def wait(self, timeout: float | None = None) -> SpeakResult | None:
        self._t.join(timeout)
        return self.result


class _UpstreamError:
    def __init__(self, exc: BaseException):
        self.exc = exc


async def speak_stream_async(llm_tokens: AsyncIterable[str], dialect: str, on_audio, *, translator, tts,
                             cancel=None, poll: float = POLL_S, **kw) -> SpeakResult:
    """Async variant. ``llm_tokens`` is an async iterator; ``cancel`` a threading.Event or asyncio.Event
    (only read). ``on_audio`` may be sync or async: one consumer task on this loop calls it in sentence
    order and awaits each call; an exception from it ends the pipeline and is returned in ``.error``.
    Returns only after every clip has been delivered (or the job was cancelled)."""
    loop = asyncio.get_running_loop()
    bridge: queue.Queue = queue.Queue()
    local_stop = threading.Event()             # outer task cancelled / callback failed
    halted = _AnyEvent(cancel, local_stop)
    audio_q: asyncio.Queue = asyncio.Queue()
    cb_errors: list[BaseException] = []

    async def pump():
        try:
            async for tok in llm_tokens:
                if halted.is_set():
                    break
                bridge.put(tok)
        except asyncio.CancelledError:
            raise
        except BaseException as e:  # noqa: BLE001
            bridge.put(_UpstreamError(e))
        finally:
            bridge.put(_DONE)

    def sync_iter():
        while not halted.is_set():
            try:
                t = bridge.get(timeout=poll)
            except queue.Empty:
                continue
            if t is _DONE:
                return
            if isinstance(t, _UpstreamError):
                raise t.exc
            yield t

    def cb(pcm, sr, st):  # TTS thread -> loop
        loop.call_soon_threadsafe(audio_q.put_nowait, (pcm, sr, st))

    async def consumer():
        while True:
            item = await audio_q.get()
            if item is _DONE:
                return
            if halted.is_set():
                continue                   # barge-in / failure: drop remaining clips
            try:
                r = on_audio(*item)
                if inspect.isawaitable(r):
                    await r
            except Exception as e:  # noqa: BLE001
                cb_errors.append(e)
                local_stop.set()

    pump_task = asyncio.create_task(pump())
    cons_task = asyncio.create_task(consumer())
    try:
        res = await asyncio.to_thread(speak_stream, sync_iter(), dialect, cb, translator=translator, tts=tts,
                                      cancel=halted, poll=poll, **kw)
        # all cb() calls happened before speak_stream returned, so _DONE is queued after the last clip
        loop.call_soon_threadsafe(audio_q.put_nowait, _DONE)
        await cons_task
        res.cancelled = bool(cancel is not None and cancel.is_set())
        if cb_errors and res.error is None:
            res.error = cb_errors[0]
        return res
    finally:
        local_stop.set()
        for t in (pump_task, cons_task):
            if not t.done():
                t.cancel()
        await asyncio.wait([pump_task, cons_task], timeout=1.0)   # never wait forever on a stalled stream


class PlaybackClock:
    """Simulates real-time playback of the delivered clips (for benchmarks): a clip starts at
    max(its ready time, end of the previous clip). Gaps = silence between clips."""

    def __init__(self):
        self.starts: list[float] = []
        self.ends: list[float] = []

    def __call__(self, pcm: bytes, sr: int, st: SentenceTiming) -> None:
        start = max(st.t_audio, self.ends[-1] if self.ends else 0.0)
        self.starts.append(start)
        self.ends.append(start + len(pcm) / 2 / sr)

    def gaps(self) -> list[float]:
        return [max(0.0, s - e) for s, e in zip(self.starts[1:], self.ends[:-1])]
