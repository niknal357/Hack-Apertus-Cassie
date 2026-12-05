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
    assert t.flush()
    assert "756.1234" not in (tmp_path / "t.jsonl").read_text(encoding="utf-8")


def test_warm_once_keepalive_and_shared_pool():
    seen = []

    def handler(req: httpx.Request):
        seen.append((req.method, req.url.path, json.loads(req.content)["model"] if req.content else None))
        if req.url.path.endswith("/models"):
            return httpx.Response(200, json={"data": []})
        return httpx.Response(200, json={"choices": [{"message": {"content": "o"}}]})

    async def go():
        llm = GatewayLLM([_gw("keera", "https://keera.test/v1")], transport=httpx.MockTransport(handler),
                         keepalive_s=0.05)
        res = await llm.warm(["deep", "fast"])
        again = await llm.warm(["deep", "fast"])  # within max_age: no new requests
        llm.acquire_keepalive()
        llm.acquire_keepalive()   # two sessions
        await asyncio.sleep(0.12)
        llm.release_keepalive()
        pings_one_left = sum(1 for m, p, _ in seen if p.endswith("/models"))
        await asyncio.sleep(0.08)
        llm.release_keepalive()   # last session gone: pings stop
        n = len(seen)
        await asyncio.sleep(0.12)
        stopped = len(seen) == n
        await llm.aclose()
        return res, again, pings_one_left, stopped
    res, again, pings, stopped = asyncio.run(go())
    assert set(res) == {"deep", "fast"} and all(isinstance(v, float) for v in res.values()) and again == res
    chats = [m for _, p, m in seen if p.endswith("/chat/completions")]
    assert sorted(chats) == ["keera-70b", "keera-8b"]  # one tiny request per model, once
    assert pings >= 1 and stopped


def test_shared_client_is_reused_across_instances():
    from css_deps.llm import close_shared, shared_client

    async def go():
        a = GatewayLLM([_gw("keera", "https://keera.test/v1")])
        b = GatewayLLM([_gw("cscs", "https://cscs.test/v1")])
        same = a._http() is b._http() is shared_client()
        await close_shared()
        return same
    assert asyncio.run(go())


def test_has_route():
    llm = GatewayLLM([Gateway("x", "https://x.test/v1", lambda: "k", {"deep": "m70", "fast": ""})])
    assert llm.has_route("deep") and not llm.has_route("fast") and not llm.has_route("other")


def test_infomaniak_from_team_env_and_llm_env():
    from css_deps.llm import default_gateways
    gws = default_gateways({"INFOMANIAK_API_KEY": "sekrit-key", "INFOMANIAK_PRODUCT_ID": "123"})
    g = gws[0]
    assert g.name == "infomaniak" and g.base_url == "https://api.infomaniak.com/2/ai/123/openai/v1"
    assert g.models == {"deep": "swiss-ai/Apertus-v1.5-70B", "fast": ""} and g.key_fn() == "sekrit-key"
    assert "sekrit" not in repr(g)  # the key is behind a function, never in the repr
    gws = default_gateways({"LLM_BASE_URL": "https://api.infomaniak.com/2/ai/9/openai/v1/", "LLM_API_KEY": "k",
                            "LLM_NAME": "swiss-ai/Apertus-v1.5-70B", "LLM_FAST_NAME": "mistralai/Ministral-3-14B-Instruct-2512"})
    assert gws[0].base_url.endswith("/openai/v1") and gws[0].models["fast"].startswith("mistralai/")
    gws = default_gateways({"LLM_BASE_URL": "https://gateway.keera.ch/api/v1", "LLM_API_KEY": "k"})
    assert gws[0].name == "keera" and gws[0].models == {"deep": "apertus-v1-5-70b", "fast": "apertus-v1-5-8b"}


def test_hedged_chat_takes_the_faster_copy():
    n = {"calls": 0}

    async def handler(req: httpx.Request):
        n["calls"] += 1
        if n["calls"] == 1:
            await asyncio.sleep(1.0)  # the first copy hangs
        return httpx.Response(200, json={"choices": [{"message": {"content": f"copy{n['calls']}"}}]})

    async def go():
        llm = GatewayLLM([_gw("keera", "https://keera.test/v1")], transport=httpx.MockTransport(handler),
                         hedge_after_s=0.05)
        t0 = asyncio.get_running_loop().time()
        r = await llm.chat("deep", [{"role": "user", "content": "hi"}])
        dt = asyncio.get_running_loop().time() - t0
        await llm.aclose()
        return r, dt, llm.hedges
    r, dt, hedges = asyncio.run(go())
    assert r["choices"][0]["message"]["content"] == "copy2" and r["_hedged"] and hedges == 1 and dt < 0.5


def _stream_with(*lines):
    return httpx.Response(200, text="".join(f"data: {x}\n\n" for x in lines))


def _delta(c):
    return json.dumps({"choices": [{"delta": {"content": c}}]})


def _two_gateways(first):
    """keera answers with `first` (an HTTP 200 stream), cscs with a good answer."""
    def handler(req: httpx.Request):
        return first if req.url.host == "keera.test" else _stream_with(_delta("ok"), "[DONE]")

    async def go():
        llm = GatewayLLM([_gw("keera", "https://keera.test/v1"), _gw("cscs", "https://cscs.test/v1")], retries=1,
                         backoff_base=0.001, transport=httpx.MockTransport(handler))
        out = [c async for c in llm.stream("deep", [{"role": "user", "content": "hi"}])]
        st = {g.name: dict(g.stats) for g in llm.gateways}
        await llm.aclose()
        return out, st
    return asyncio.run(go())


def test_stream_error_object_in_a_200_is_failed_over_not_an_empty_answer():
    out, st = _two_gateways(_stream_with(json.dumps({"error": {"message": "upstream down"}}), "[DONE]"))
    assert out == ["ok"] and st["keera"]["ok"] == 0 and st["keera"]["fail"] == 1


def test_stream_without_content_is_failed_over_not_an_empty_answer():
    out, st = _two_gateways(_stream_with("[DONE]"))
    assert out == ["ok"] and st["keera"]["ok"] == 0


def test_stream_malformed_line_is_skipped():
    out, st = _two_gateways(_stream_with(_delta("a"), "{not json", _delta("b"), "[DONE]"))
    assert out == ["a", "b"] and st["keera"]["ok"] == 1


def test_stream_error_object_after_the_first_delta_ends_quietly():
    """Part of the answer is already spoken: the stream ends there, so the turn still closes normally."""
    async def go():
        llm = GatewayLLM([_gw("keera", "https://keera.test/v1")], transport=httpx.MockTransport(
            lambda r: _stream_with(_delta("a"), json.dumps({"error": {"message": "x"}}), _delta("b"))))
        out = [c async for c in llm.stream("deep", [])]
        await llm.aclose()
        return out
    assert asyncio.run(go()) == ["a"]
