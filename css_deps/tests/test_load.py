"""Gateway load behaviour, trace writer and session store (package D fixes)."""

import asyncio
import json
import threading
import time

import httpx
import pytest

from css_deps import llm as llm_mod
from css_deps.llm import Gateway, GatewayLLM, LLMError, LocalRateLimiter, RateLimiter, _read_cfg, clear_cfg_cache
from css_deps.sessions import MemorySessionStore, SessionStore
from css_deps.trace import JsonlTrace

MSG = [{"role": "user", "content": "hi"}]


def _gw(name="keera", conc=1, rpm=None):
    return Gateway(name, f"https://{name}.test/v1", lambda: "k", {"deep": f"{name}-70b", "fast": f"{name}-8b"},
                   rpm=rpm, max_concurrency=conc)


def _ok(text="ok"):
    return httpx.Response(200, json={"choices": [{"message": {"content": text}}]})


def _sse(*parts):
    body = "".join(f"data: {json.dumps({'choices': [{'delta': {'content': c}}]})}\n\n" for c in parts)
    return httpx.Response(200, text=body + "data: [DONE]\n\n")


# -- semaphore never held while waiting --------------------------------------------------------

@pytest.mark.parametrize("kind", ["chat", "stream"])
def test_slot_not_held_during_cooldown(kind):
    """A call waiting out a 429 cooldown must not hold the concurrency slot."""
    async def go():
        gw = _gw(conc=1)
        llm = GatewayLLM([gw], transport=httpx.MockTransport(lambda r: _sse("a") if kind == "stream" else _ok()))
        gw.push_back(0.5)
        if kind == "chat":
            task = asyncio.ensure_future(llm.chat("deep", MSG))
        else:
            async def consume():
                return [c async for c in llm.stream("deep", MSG)]
            task = asyncio.ensure_future(consume())
        await asyncio.sleep(0.2)
        held = gw._sem is not None and gw._sem.locked()
        await task
        await llm.aclose()
        return held, gw.in_use
    held, in_use = asyncio.run(go())
    assert not held and in_use == 0


@pytest.mark.parametrize("kind", ["chat", "stream"])
def test_slot_not_held_during_backoff_and_cancel_releases(kind):
    """During the back-off after a 503 the slot is free; cancelling the call then leaves it free."""
    calls = {"n": 0}

    def handler(req):
        calls["n"] += 1
        return httpx.Response(503)

    async def go():
        gw = _gw(conc=1)
        llm = GatewayLLM([gw], retries=3, backoff_base=2.0, transport=httpx.MockTransport(handler),
                         hedge_after_s=0)
        if kind == "chat":
            task = asyncio.ensure_future(llm.chat("deep", MSG))
        else:
            async def consume():
                return [c async for c in llm.stream("deep", MSG)]
            task = asyncio.ensure_future(consume())
        await asyncio.sleep(0.4)  # first answer (503) is in, the back-off sleep (>= 2 s) runs
        held = gw._sem.locked()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        free_after = (not gw._sem.locked(), gw.in_use)
        await llm.aclose()
        return held, free_after
    held, (free, in_use) = asyncio.run(go())
    assert calls["n"] == 1 and not held and free and in_use == 0


def test_second_call_runs_while_first_backs_off():
    """With one slot, a call backing off does not block another call."""
    seen = []

    def handler(req):
        seen.append(json.loads(req.content)["messages"][0]["content"])
        return httpx.Response(503) if seen[-1] == "a" and seen.count("a") == 1 else _ok()

    async def go():
        gw = _gw(conc=1)
        llm = GatewayLLM([gw], retries=1, backoff_base=1.5, transport=httpx.MockTransport(handler), hedge_after_s=0)
        a = asyncio.ensure_future(llm.chat("deep", [{"role": "user", "content": "a"}]))
        await asyncio.sleep(0.05)
        t0 = time.monotonic()
        await llm.chat("deep", [{"role": "user", "content": "b"}])
        dt = time.monotonic() - t0
        await a
        await llm.aclose()
        return dt
    assert asyncio.run(go()) < 1.0  # not behind the >= 1.5 s back-off
    assert seen == ["a", "b", "a"]


def test_stream_failover_before_first_delta_unchanged():
    def handler(req):
        return httpx.Response(401) if req.url.host == "keera.test" else _sse("x", "y")

    async def go():
        llm = GatewayLLM([_gw("keera", conc=2), _gw("cscs", conc=2)], transport=httpx.MockTransport(handler))
        out = [c async for c in llm.stream("deep", MSG)]
        await llm.aclose()
        return out, [g.in_use for g in llm.gateways]
    out, in_use = asyncio.run(go())
    assert out == ["x", "y"] and in_use == [0, 0]


@pytest.mark.parametrize("protocol_only", [False, True])
def test_queued_requests_keep_the_rpm_spacing(protocol_only):
    """Requests that queued for the one concurrency slot still start at least 60/rpm apart once it frees."""
    async def go():
        gw = _gw(conc=1, rpm=600)  # 100 ms apart
        if protocol_only:
            local = LocalRateLimiter(600)

            class Shared:
                wait_slot = staticmethod(local.wait_slot)
                cooldown_left = staticmethod(local.cooldown_left)
                push_back = staticmethod(local.push_back)

            gw.limiter = Shared()
        starts = []
        await gw.acquire()  # the first call holds the slot longer than three spacings
        starts.append(time.monotonic())

        async def call():
            await gw.acquire()
            starts.append(time.monotonic())
            gw.release()
        queued = [asyncio.ensure_future(call()) for _ in range(3)]
        await asyncio.sleep(0.5)
        gw.release()
        await asyncio.gather(*queued)
        return starts, gw.in_use, gw._sem.locked()
    starts, in_use, locked = asyncio.run(go())
    gaps = [b - a for a, b in zip(starts, starts[1:])]
    assert len(gaps) == 3 and min(gaps) >= 0.095, gaps
    assert in_use == 0 and not locked


def test_local_rate_limiter_is_the_default_and_a_rate_limiter():
    gw = _gw()
    assert isinstance(gw.limiter, LocalRateLimiter) and isinstance(gw.limiter, RateLimiter)
    gw.push_back(5)
    assert gw.cooling() and 4 < gw.limiter.cooldown_left() <= 5

    class Shared:  # what a Redis limiter would look like
        def __init__(self):
            self.waits = 0

        async def wait_slot(self):
            self.waits += 1

        def push_back(self, seconds):
            pass

        def cooldown_left(self):
            return 0.0

    shared = Shared()
    g2 = Gateway("x", "https://x.test/v1", lambda: "k", {"deep": "m"}, limiter=shared)

    async def go():
        llm = GatewayLLM([g2], transport=httpx.MockTransport(lambda r: _ok()), hedge_after_s=0)
        await llm.chat("deep", MSG)
        await llm.aclose()
    asyncio.run(go())
    assert shared.waits == 1


# -- hedging ------------------------------------------------------------------------------

def test_hedge_cap_and_losers_awaited(monkeypatch):
    monkeypatch.setenv("LLM_MAX_HEDGES", "1")
    peak = {"hedges": 0}

    async def handler(req):
        peak["hedges"] = max(peak["hedges"], llm_mod._HEDGES["in_flight"])
        await asyncio.sleep(0.3)
        return _ok()

    async def go():
        gw = _gw(conc=16)
        llm = GatewayLLM([gw], transport=httpx.MockTransport(handler), hedge_after_s=0.05)
        await asyncio.gather(*(llm.chat("deep", MSG) for _ in range(3)))
        in_use = gw.in_use  # the losing copies were awaited: no slot still held
        await llm.aclose()
        return llm.hedges, in_use
    hedges, in_use = asyncio.run(go())
    assert hedges == 1 and peak["hedges"] == 1 and in_use == 0 and llm_mod._HEDGES["in_flight"] == 0


def test_no_hedge_when_gateway_half_busy_or_cooling():
    async def handler(req):
        await asyncio.sleep(0.2)
        return _ok()

    async def go():
        gw = _gw(conc=2)
        llm = GatewayLLM([gw], transport=httpx.MockTransport(handler), hedge_after_s=0.05)
        await asyncio.gather(llm.chat("deep", MSG), llm.chat("deep", MSG))  # 2 of 2 slots busy
        busy_hedges = llm.hedges
        gw2 = _gw("cscs", conc=16)
        llm2 = GatewayLLM([gw2], transport=httpx.MockTransport(handler), hedge_after_s=0.05)
        task = asyncio.ensure_future(llm2.chat("deep", MSG))
        await asyncio.sleep(0.01)
        gw2.push_back(0.5)  # a 429 elsewhere started a cooldown
        await task
        await llm.aclose()
        await llm2.aclose()
        return busy_hedges, llm2.hedges
    assert asyncio.run(go()) == (0, 0)


def test_hedge_still_happens_for_one_user():
    n = {"calls": 0}

    async def handler(req):
        n["calls"] += 1
        if n["calls"] == 1:
            await asyncio.sleep(1.0)
        return _ok(f"copy{n['calls']}")

    async def go():
        gw = _gw(conc=16)
        llm = GatewayLLM([gw], transport=httpx.MockTransport(handler), hedge_after_s=0.05)
        r = await llm.chat("deep", MSG)
        await llm.aclose()
        return r, llm.hedges, gw.in_use
    r, hedges, in_use = asyncio.run(go())
    assert r["_hedged"] and hedges == 1 and in_use == 0


def test_all_fail_still_raises_with_hedging():
    async def go():
        llm = GatewayLLM([_gw(conc=16)], retries=0, transport=httpx.MockTransport(lambda r: httpx.Response(400)),
                         hedge_after_s=0.05)
        with pytest.raises(LLMError):
            await llm.chat("deep", MSG)
        await llm.aclose()
    asyncio.run(go())


# -- config cache -------------------------------------------------------------------------

def test_cfg_cache_and_no_home_config(tmp_path, monkeypatch):
    monkeypatch.setattr(llm_mod, "CFG_DIR", tmp_path)
    monkeypatch.delenv("LLM_NO_HOME_CONFIG", raising=False)
    clear_cfg_cache()
    (tmp_path / "api_key").write_text("one\n")
    assert _read_cfg("api_key") == "one"
    (tmp_path / "api_key").write_text("two\n")
    assert _read_cfg("api_key") == "one"  # cached: no file read per available() call
    monkeypatch.setattr(llm_mod, "CFG_TTL_S", 0.0)
    assert _read_cfg("api_key") == "two"  # TTL over: read again
    monkeypatch.setenv("LLM_NO_HOME_CONFIG", "1")
    assert _read_cfg("api_key") is None
    gws = llm_mod.default_gateways({"LLM_BASE_URL": "https://e.test/v1", "LLM_API_KEY": "k"})
    assert [g.name for g in gws if g.available()] == ["env"]
    clear_cfg_cache()


def test_available_does_not_read_files_every_time(tmp_path, monkeypatch):
    monkeypatch.setattr(llm_mod, "CFG_DIR", tmp_path)
    monkeypatch.delenv("LLM_NO_HOME_CONFIG", raising=False)
    clear_cfg_cache()
    (tmp_path / "api_key").write_text("k")
    reads = {"n": 0}
    orig = type(tmp_path).read_text

    def counting(self, *a, **k):
        reads["n"] += 1
        return orig(self, *a, **k)
    monkeypatch.setattr(type(tmp_path), "read_text", counting)
    gw = Gateway("cscs", "https://c.test/v1", lambda: _read_cfg("api_key"), {"deep": "m"})
    for _ in range(100):
        assert gw.available()
    assert reads["n"] == 1
    clear_cfg_cache()


# -- trace --------------------------------------------------------------------------------

def test_trace_never_blocks(tmp_path, monkeypatch):
    t = JsonlTrace(tmp_path / "t.jsonl", queue_size=100)
    gate = threading.Event()
    orig = t._write_lines

    def slow(lines):
        gate.wait(5)  # the disk hangs
        orig(lines)
    monkeypatch.setattr(t, "_write_lines", slow)
    t0 = time.perf_counter()
    for i in range(2000):
        t.write({"stage": "x", "i": i})
    dt = time.perf_counter() - t0
    gate.set()
    assert t.flush()
    lines = (tmp_path / "t.jsonl").read_text(encoding="utf-8").splitlines()
    assert dt < 0.5 and t.dropped > 0 and len(lines) + t.dropped == 2000
    t.close()


def test_trace_keeps_all_lines_and_masks(tmp_path):
    t = JsonlTrace(tmp_path / "t.jsonl")
    for i in range(1500):
        t.write({"stage": "x", "i": i, "text": "IBAN CH93 0076 2011 6238 5295 7"})
    assert t.flush()
    lines = (tmp_path / "t.jsonl").read_text(encoding="utf-8").splitlines()
    recs = [json.loads(x) for x in lines]
    assert [r["i"] for r in recs] == list(range(1500)) and t.dropped == 0
    assert all("CH93" not in r["text"] and "ts" in r for r in recs)
    t.close()
    t.write({"stage": "after-close"})  # a write after close starts the writer again
    assert t.flush()
    assert "after-close" in (tmp_path / "t.jsonl").read_text(encoding="utf-8")
    t.close()


def test_trace_write_during_close_starts_no_second_writer(tmp_path, monkeypatch):
    """A write while close() waits for the writer must not start a second one; its line is still written."""
    t = JsonlTrace(tmp_path / "t.jsonl")
    gate = threading.Event()
    orig = t._write_lines

    def slow(lines):
        gate.wait(5)  # the writer is busy while close() runs
        orig(lines)
    monkeypatch.setattr(t, "_write_lines", slow)

    def writers():
        return [x for x in threading.enumerate()
                if x.name == "jsonl-trace" and getattr(getattr(x, "_target", None), "__self__", None) is t]
    t.write({"stage": "before"})
    time.sleep(0.05)
    closer = threading.Thread(target=t.close, kwargs={"timeout": 3})
    closer.start()
    time.sleep(0.05)
    t.write({"stage": "during"})
    time.sleep(0.05)
    alive = len(writers())
    gate.set()
    closer.join(2)
    assert alive == 1 and not closer.is_alive()  # close() stopped its writer, not one started meanwhile
    assert t.flush()
    text = (tmp_path / "t.jsonl").read_text(encoding="utf-8")
    assert "before" in text and "during" in text
    t.close()
    assert writers() == []


def test_trace_rotation(tmp_path):
    p = tmp_path / "t.jsonl"
    t = JsonlTrace(p, max_bytes=1000)
    for i in range(60):
        t.write({"stage": "x", "pad": "y" * 80, "i": i})
        t.flush()
    t.close()
    names = sorted(x.name for x in tmp_path.iterdir())
    assert names == ["t.jsonl", "t.jsonl.1", "t.jsonl.2"]
    assert all(x.stat().st_size < 1200 for x in tmp_path.iterdir())
    last = json.loads(p.read_text(encoding="utf-8").splitlines()[-1])
    assert last["i"] == 59


def test_trace_max_mb_env(tmp_path, monkeypatch):
    monkeypatch.setenv("TRACE_MAX_MB", "2")
    assert JsonlTrace(tmp_path / "t.jsonl").max_bytes == 2 * 1024 * 1024


def test_trace_stdout(tmp_path, capsys):
    t = JsonlTrace("stdout")
    assert t.stdout and t.path is None
    t.write({"stage": "x", "text": "AHV 756.1234.5678.97"})
    assert t.flush()
    t.close()
    out = capsys.readouterr().out.strip().splitlines()
    rec = json.loads(out[-1])
    assert rec["stage"] == "x" and "756.1234" not in rec["text"]
    t2 = JsonlTrace(tmp_path / "unused.jsonl", stdout=True)
    assert t2.stdout and not (tmp_path / "unused.jsonl").exists()


# -- session store ------------------------------------------------------------------------

def test_memory_session_store_ttl_and_lru():
    now = {"t": 0.0}
    s = MemorySessionStore(max_entries=2, ttl_s=10, clock=lambda: now["t"])
    assert isinstance(s, SessionStore)

    async def go():
        st = {"turns": [1]}
        await s.put("a", st)
        st["turns"].append(2)  # the store keeps a copy
        assert await s.get("a") == {"turns": [1]}
        await s.put("b", {"n": 2}, ttl_s=1)
        now["t"] = 2.0
        assert await s.get("b") is None  # expired
        await s.put("b", {"n": 2})
        assert await s.get("a")  # a is now the most recently used
        await s.put("c", {"n": 3})  # over max_entries: b (least recently used) goes
        assert await s.get("b") is None and await s.get("a") and await s.get("c")
        await s.delete("a")
        await s.delete("missing")
        assert await s.get("a") is None
        now["t"] = 100.0
        assert len(s) == 0
    asyncio.run(go())


def test_trace_close_between_start_and_enqueue(tmp_path, monkeypatch):
    path = tmp_path / "trace"
    trace = JsonlTrace(path)
    start = trace._start

    def start_and_close():
        start()
        trace.close()

    monkeypatch.setattr(trace, "_start", start_and_close)
    trace.write({"stage": "saved"})
    assert path.exists() and "saved" in path.read_text()


def test_trace_timed_out_close_drains_later_write(tmp_path, monkeypatch):
    path = tmp_path / "trace"
    trace = JsonlTrace(path)
    entered, release = threading.Event(), threading.Event()
    write = trace._write_lines

    def blocked(lines):
        entered.set()
        assert release.wait(3)
        write(lines)

    monkeypatch.setattr(trace, "_write_lines", blocked)
    trace.write({"i": 1})
    assert entered.wait(3)
    writer = trace._thread
    trace.close(timeout=0)
    trace.write({"i": 2})
    release.set()
    writer.join(3)
    trace.close()
    assert [json.loads(line)["i"] for line in path.read_text().splitlines()] == [1, 2]
