"""Tests for main.IncrementalSTT (piecewise transcription of one turn). No model: a fake decoder records what it gets.

Run: ./.venv/bin/python test_stt_incremental.py   (or pytest test_stt_incremental.py)
"""
import asyncio
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import main

SR = 16000


class FakeDecoder:
    """Returns one word per second of audio ("w0 w1 ..." numbered by the absolute second), so joins are checkable."""

    def __init__(self, delay: float = 0.0):
        self.calls: list[tuple[int, str | None]] = []  # (samples, force_lang)
        self.delay = delay
        self.dropped_seen = 0

    def __call__(self, x: np.ndarray, dropped: threading.Event, force_lang=None):
        self.calls.append((len(x), force_lang))
        end = time.monotonic() + self.delay
        while time.monotonic() < end:
            if dropped.is_set():
                self.dropped_seen += 1
                return "", ""
            time.sleep(0.005)
        start = int(round(x[0] * 1000))  # the fake audio carries its absolute second in the first sample
        return " ".join(f"w{start + i}" for i in range(len(x) // SR)), "de"


def audio(seconds: int) -> np.ndarray:
    """One value per second (i/1000), so a piece's first sample says where it starts."""
    return np.repeat(np.arange(seconds, dtype=np.float32) / 1000, SR)


def make(delay: float = 0.0):
    dec = FakeDecoder(delay)
    return main.IncrementalSTT(dec, ThreadPoolExecutor(1)), dec


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, 10))


def test_second_snapshot_decodes_only_the_new_audio():
    async def go():
        inc, dec = make()
        x = audio(6)
        assert await inc.transcribe(1, x[: 3 * SR], snapshot=True) == ("w0 w1 w2", "de")
        assert await inc.transcribe(1, x, snapshot=True) == ("w0 w1 w2 w3 w4 w5", "de")
        assert dec.calls == [(3 * SR, None), (3 * SR, "de")]  # the rest only, in the language of the first piece
        assert inc.reused_s == 3.0
    run(go())


def test_final_audio_reuses_the_snapshot_and_is_not_kept():
    async def go():
        inc, dec = make()
        x = audio(5)
        await inc.transcribe(1, x[: 4 * SR], snapshot=True)
        assert await inc.transcribe(1, x, snapshot=False) == ("w0 w1 w2 w3 w4", "de")
        assert dec.calls[-1] == (SR, "de")
        assert inc.done is not None and inc.done[1] == 4 * SR  # the final audio does not replace the snapshot's cut
    run(go())


def test_changed_start_decodes_everything():
    async def go():
        inc, dec = make()
        x = audio(4)
        await inc.transcribe(1, x[: 2 * SR], snapshot=True)
        y = x.copy()
        y[10] += 0.5  # the browser trimmed or changed the start (echo guard): no reuse
        await inc.transcribe(1, y, snapshot=True)
        assert dec.calls[-1] == (4 * SR, None) and inc.reused_s == 0.0
    run(go())


def test_resume_keeps_the_snapshot_transcription_running():
    async def go():
        inc, dec = make(delay=0.3)
        x = audio(6)
        t = asyncio.ensure_future(inc.transcribe(1, x[: 3 * SR], snapshot=True))
        await asyncio.sleep(0.05)
        t.cancel()  # the caller goes on: the connection drops its task, the decode itself goes on
        await asyncio.sleep(0.4)
        assert inc.done is not None and inc.done[3] == "w0 w1 w2"
        assert await inc.transcribe(1, x, snapshot=False) == ("w0 w1 w2 w3 w4 w5", "de")
        assert dec.calls == [(3 * SR, None), (3 * SR, "de")] and dec.dropped_seen == 0
    run(go())


def test_next_snapshot_waits_for_the_running_one():
    async def go():
        inc, dec = make(delay=0.2)
        x = audio(6)
        t1 = asyncio.ensure_future(inc.transcribe(1, x[: 3 * SR], snapshot=True))
        await asyncio.sleep(0.02)
        text, _ = await inc.transcribe(1, x, snapshot=True)  # arrives while the first is still decoding
        assert text == "w0 w1 w2 w3 w4 w5" and dec.calls == [(3 * SR, None), (3 * SR, "de")]
        await t1
    run(go())


def test_new_turn_drops_the_old_turn():
    async def go():
        inc, dec = make(delay=0.3)
        t = asyncio.ensure_future(inc.transcribe(1, audio(3), snapshot=True))
        await asyncio.sleep(0.05)
        assert await inc.transcribe(2, audio(2), snapshot=True) == ("w0 w1", "de")
        assert await t == ("", "")  # the old turn's decode gave up
        assert dec.dropped_seen == 1 and inc.done[0] == 2
    run(go())


def test_reset_drops_everything():
    async def go():
        inc, dec = make()
        await inc.transcribe(1, audio(2), snapshot=True)
        inc.drop()
        assert inc.done is None and inc.job is None
        await inc.transcribe(1, audio(3), snapshot=True)
        assert dec.calls[-1] == (3 * SR, None)
    run(go())


def test_split_long_cuts_at_quiet_points_and_keeps_everything():
    sr = 16000
    loud = np.ones(sr, np.float32) * 0.5
    quiet = np.zeros(sr // 5, np.float32)
    x = np.concatenate([loud] * 22 + [quiet] + [loud] * 20)  # 42.2 s, a pause after 22 s
    parts = main.split_long(x)
    assert sum(len(p) for p in parts) == len(x)
    assert all(len(p) <= 28 * sr for p in parts) and len(parts) == 2
    assert abs(len(parts[0]) - (22 * sr + sr // 10)) <= sr // 10  # cut inside the pause


def test_snapshot_hashes_run_off_the_event_loop():
    async def go():
        inc, _ = make()
        event_thread = threading.get_ident()
        digest = inc.digest
        threads = []

        def record(samples):
            threads.append(threading.get_ident())
            return digest(samples)

        inc.digest = record
        await inc.transcribe(1, audio(2), snapshot=True)
        await inc.transcribe(1, audio(3), snapshot=False)
        assert len(threads) == 2 and event_thread not in threads
    run(go())


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
    print("incremental STT: ok")
