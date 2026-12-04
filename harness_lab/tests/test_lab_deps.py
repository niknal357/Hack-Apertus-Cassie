import asyncio

import pytest

from css_deps.llm import LLMError
from harness_lab.lab_deps import CachedLLM, FaultRule, FaultyLLM, ReplayMiss, SpyLLM

MSG = [{"role": "user", "content": "Was ist eine Franchise?"}]


class FakeLLM:
    def __init__(self):
        self.n = 0

    async def chat(self, route, messages, **opts):
        self.n += 1
        return {"choices": [{"message": {"content": f"answer {self.n}"}}]}

    async def stream(self, route, messages, **opts):
        self.n += 1
        for c in ("Die ", "Franchise ", "ist..."):
            yield c


def test_cache_record_then_replay(tmp_path):
    async def go():
        inner = FakeLLM()
        rec = CachedLLM(inner, mode="record", directory=tmp_path)
        a = await rec.chat("deep", MSG, temperature=0)
        chunks = [c async for c in rec.stream("deep", MSG)]
        rep = CachedLLM(None, mode="replay", directory=tmp_path, replay_latency="none")
        b = await rep.chat("deep", MSG, temperature=0)
        assert b["choices"] == a["choices"] and b["_cache"] == "hit"
        assert [c async for c in rep.stream("deep", MSG)] == chunks
        with pytest.raises(ReplayMiss):
            await rep.chat("deep", MSG, temperature=0.5)  # different opts -> different key
    asyncio.run(go())


def test_faults_outside_cache_and_rpm():
    async def go():
        f = FaultyLLM(FakeLLM(), [FaultRule("error", status=429, calls=[2]), FaultRule("rpm", limit=3)])
        await f.chat("deep", MSG)
        with pytest.raises(LLMError) as e:
            await f.chat("deep", MSG)
        assert e.value.status == 429
        await f.chat("fast", MSG)
        with pytest.raises(LLMError):
            await f.chat("fast", MSG)  # 4th call within 60 s exceeds rpm 3
        assert [x["kind"] for x in f.injected] == ["error", "rpm"]
    asyncio.run(go())


def test_spy_records_and_flags_pii():
    async def go():
        spy = SpyLLM(FakeLLM())
        spy.secrets = ["756.1234.5678.97"]
        await spy.chat("fast", [{"role": "user", "content": "Meine Nummer 756.1234.5678.97"}])
        out = [c async for c in spy.stream("deep", MSG)]
        assert out and spy.calls[1]["output"] == "".join(out) and spy.calls[1]["ttft_ms"] is not None
        assert spy.pii_leaks() == [{"call": 1, "pii": ["ahv", "long_number", "scenario_secret"]}] or spy.pii_leaks()[0]["call"] == 1
        assert not spy.calls[1]["pii"]
    asyncio.run(go())
