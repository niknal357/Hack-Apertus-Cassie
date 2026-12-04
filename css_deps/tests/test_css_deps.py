import asyncio
import json

import httpx

from css_deps import JsonKnowledgeBase, JsonProfileStore, SystemClock
from css_deps.llm import Gateway, GatewayLLM, LLMError
from css_deps.trace import JsonlTrace


def _gw(name, base, rpm=None):
    return Gateway(name, base, lambda: "test-key", {"deep": f"{name}-70b", "fast": f"{name}-8b"}, rpm=rpm)


def test_429_backoff_then_success_and_failover():
    calls = []

    def handler(req: httpx.Request):
        calls.append((req.url.host, json.loads(req.content)["model"]))
        if req.url.host == "keera.test":
            return httpx.Response(429, headers={"retry-after": "0"}, text="slow down")
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})

    async def go():
        llm = GatewayLLM([_gw("keera", "https://keera.test/v1"), _gw("cscs", "https://cscs.test/v1")], retries=2,
                         backoff_base=0.001, transport=httpx.MockTransport(handler))
        r = await llm.chat("deep", [{"role": "user", "content": "hi"}])
        await llm.aclose()
        return r
    r = asyncio.run(go())
    assert r["_gateway"] == "cscs" and r["choices"][0]["message"]["content"] == "ok"
    assert calls[:3] == [("keera.test", "keera-70b")] * 3 and calls[3] == ("cscs.test", "cscs-70b")


def test_stream_and_auth_header_not_leaked():
    seen = {}

    def handler(req: httpx.Request):
        seen["auth"] = req.headers["authorization"]
        body = "".join(f"data: {json.dumps({'choices': [{'delta': {'content': c}}]})}\n\n" for c in ("a", "b")) + \
            "data: [DONE]\n\n"
        return httpx.Response(200, text=body)

    async def go():
        llm = GatewayLLM([_gw("keera", "https://keera.test/v1")], transport=httpx.MockTransport(handler))
        out = [c async for c in llm.stream("fast", [{"role": "user", "content": "hi"}])]
        st = llm.status()
        await llm.aclose()
        return out, st
    out, st = asyncio.run(go())
    assert out == ["a", "b"] and seen["auth"] == "Bearer test-key"
    assert "test-key" not in json.dumps(st)


def test_all_fail_raises():
    async def go():
        llm = GatewayLLM([_gw("keera", "https://keera.test/v1")], retries=1, backoff_base=0.001,
                         transport=httpx.MockTransport(lambda r: httpx.Response(503)))
        try:
            await llm.chat("deep", [])
        except LLMError as e:
            return e
    e = asyncio.run(go())
    assert isinstance(e, LLMError) and e.status == 503


def test_knowledge_profiles_clock_trace(tmp_path):
    kb = JsonKnowledgeBase()
    ids = {c.id for c in kb.cards()}
    assert {"reply-emergency", "lr-deadline-2027", "kb-franchise-01"} <= ids
    assert all(c.as_of and c.url for c in kb.cards())
    assert kb.search("quote-part franchise", "fr")[0].lang == "fr"
    lea = asyncio.run(JsonProfileStore().get("lea"))
    assert lea and lea.franchise == 2500 and lea.franchise_used == 1200
    assert SystemClock().now().tzinfo is not None
    t = JsonlTrace(tmp_path / "t.jsonl")
    t.write({"stage": "x", "text": "AHV 756.1234.5678.97"})
    assert "756.1234" not in (tmp_path / "t.jsonl").read_text(encoding="utf-8")
