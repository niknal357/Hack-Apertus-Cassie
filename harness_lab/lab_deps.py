"""Deps as the lab provides them: the real LLM client wrapped with a spy, fault injection and a
record/replay cache; synthetic profiles; a frozen clock; recording handover and trace sinks.

Order of the LLM wrapper (outermost first):  spy -> faults -> cache -> real client.
Faults sit outside the cache, so a replayed run still exercises the harness's error handling.
Fault errors are what the harness would see after the real client gave up (it retries 429 itself).
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import random
import time
from collections import deque
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from css_contract import Deps, Handover, to_dict
from css_deps import JsonKnowledgeBase, JsonProfileStore
from css_deps.llm import LLMError

from .clock import FrozenClock
from .pii import find_pii

CACHE_DIR = Path(__file__).resolve().parent / "cache" / "llm"


# ------------------------------------------------------------------ record / replay cache


def cache_key(route: str, messages: list[dict[str, Any]], opts: dict[str, Any], kind: str) -> str:
    blob = json.dumps({"route": route, "messages": messages, "opts": opts, "kind": kind}, sort_keys=True,
                      ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()[:32]


class ReplayMiss(LLMError):
    pass


class CachedLLM:
    """mode: live (no cache), record (live, write), replay (cache only, miss = error), auto (hit or live+record).

    Replayed calls reproduce the recorded latency unless `replay_latency="none"`.
    """

    def __init__(self, inner: Any | None, mode: str = "auto", directory: str | Path = CACHE_DIR,
                 replay_latency: str = "recorded"):
        self.inner, self.mode, self.dir, self.replay_latency = inner, mode, Path(directory), replay_latency
        self.stats = {"hit": 0, "miss": 0, "live": 0}

    def _path(self, key: str) -> Path:
        return self.dir / key[:2] / f"{key}.json"

    def _load(self, key: str) -> dict | None:
        p = self._path(key)
        return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None

    def _save(self, key: str, rec: dict) -> None:
        p = self._path(key)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")

    async def _sleep(self, s: float) -> None:
        if self.replay_latency == "recorded" and s > 0:
            await asyncio.sleep(s)

    async def chat(self, route: str, messages: list[dict[str, Any]], **opts: Any) -> dict[str, Any]:
        key = cache_key(route, messages, opts, "chat")
        if self.mode in ("replay", "auto"):
            rec = self._load(key)
            if rec is not None:
                self.stats["hit"] += 1
                await self._sleep(rec.get("latency_s", 0))
                return {**rec["response"], "_cache": "hit"}
            if self.mode == "replay" or self.inner is None:
                self.stats["miss"] += 1
                raise ReplayMiss(f"replay miss {key}")
        self.stats["live"] += 1
        t0 = time.monotonic()
        resp = await self.inner.chat(route, messages, **opts)
        if self.mode in ("record", "auto"):
            self._save(key, {"route": route, "kind": "chat", "latency_s": round(time.monotonic() - t0, 3),
                             "response": resp, "messages": messages, "opts": opts})
        return resp

    async def stream(self, route: str, messages: list[dict[str, Any]], **opts: Any) -> AsyncIterator[str]:
        key = cache_key(route, messages, opts, "stream")
        if self.mode in ("replay", "auto"):
            rec = self._load(key)
            if rec is not None:
                self.stats["hit"] += 1
                for dt, chunk in rec["chunks"]:
                    await self._sleep(dt)
                    yield chunk
                return
            if self.mode == "replay" or self.inner is None:
                self.stats["miss"] += 1
                raise ReplayMiss(f"replay miss {key}")
        self.stats["live"] += 1
        chunks: list[tuple[float, str]] = []
        last = time.monotonic()
        async for c in self.inner.stream(route, messages, **opts):
            now = time.monotonic()
            chunks.append((round(now - last, 4), c))
            last = now
            yield c
        if self.mode in ("record", "auto"):
            self._save(key, {"route": route, "kind": "stream", "chunks": chunks, "messages": messages, "opts": opts})


# ------------------------------------------------------------------ fault injection


@dataclass
class FaultRule:
    """kind: latency (add ms), error (raise LLMError(status)), timeout (wait timeout_s then fail),
    rpm (more than `limit` calls in 60 s real time -> 429, like CSCS's 15/min).
    Selection: `route` (None = any), `calls` (1-based call numbers, None = all), `p` probability, `times` max hits."""

    kind: str
    ms: int = 0
    status: int = 429
    timeout_s: float = 10.0
    limit: int = 15
    route: str | None = None
    calls: list[int] | None = None
    p: float = 1.0
    times: int | None = None
    hits: int = 0

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> FaultRule:
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


class FaultyLLM:
    def __init__(self, inner: Any, rules: list[FaultRule] | None = None, seed: int = 0):
        self.inner, self.rules = inner, rules or []
        self.rng = random.Random(seed)
        self.n = 0
        self._window: deque[float] = deque()
        self.injected: list[dict[str, Any]] = []

    async def _before(self, route: str) -> None:
        self.n += 1
        now = time.monotonic()
        self._window.append(now)
        while self._window and now - self._window[0] > 60:
            self._window.popleft()
        for r in self.rules:
            if r.route and r.route != route:
                continue
            if r.calls is not None and self.n not in r.calls:
                continue
            if r.times is not None and r.hits >= r.times:
                continue
            if r.kind == "rpm":
                if len(self._window) > r.limit:
                    r.hits += 1
                    self.injected.append({"call": self.n, "kind": "rpm", "status": 429})
                    raise LLMError("injected 429 (rpm limit)", 429)
                continue
            if self.rng.random() > r.p:
                continue
            r.hits += 1
            self.injected.append({"call": self.n, "kind": r.kind, "ms": r.ms, "status": r.status})
            if r.kind == "latency":
                await asyncio.sleep(r.ms / 1000)
            elif r.kind == "error":
                raise LLMError(f"injected HTTP {r.status}", r.status)
            elif r.kind == "timeout":
                await asyncio.sleep(r.timeout_s)
                raise LLMError("injected timeout", None)

    async def chat(self, route: str, messages: list[dict[str, Any]], **opts: Any) -> dict[str, Any]:
        await self._before(route)
        return await self.inner.chat(route, messages, **opts)

    async def stream(self, route: str, messages: list[dict[str, Any]], **opts: Any) -> AsyncIterator[str]:
        await self._before(route)
        async for c in self.inner.stream(route, messages, **opts):
            yield c


# ------------------------------------------------------------------ spy


def _flatten(messages: list[dict[str, Any]]) -> str:
    parts = []
    for m in messages:
        c = m.get("content")
        if isinstance(c, str):
            parts.append(c)
        elif isinstance(c, list):
            parts.extend(p.get("text", "") for p in c if isinstance(p, dict))
    return "\n".join(parts)


class SpyLLM:
    """Records every call (route, messages, timing, outcome) and every personal identifier it saw.
    `secrets` are scenario-specific strings (e.g. the synthetic AHV number the caller reads out)."""

    def __init__(self, inner: Any, t0: float | None = None):
        self.inner = inner
        self.calls: list[dict[str, Any]] = []
        self.secrets: list[str] = []
        self.t0 = t0 if t0 is not None else time.monotonic()

    def _rec(self, kind: str, route: str, messages: list[dict[str, Any]], opts: dict[str, Any]) -> dict[str, Any]:
        text = _flatten(messages)
        rec = {"i": len(self.calls) + 1, "kind": kind, "route": route, "t_ms": self._ms(), "messages": messages,
               "opts": {k: v for k, v in opts.items() if k != "messages"}, "chars": len(text),
               "pii": find_pii(text, self.secrets), "outcome": None, "latency_ms": None}
        self.calls.append(rec)
        return rec

    def _ms(self) -> int:
        return int((time.monotonic() - self.t0) * 1000)

    async def chat(self, route: str, messages: list[dict[str, Any]], **opts: Any) -> dict[str, Any]:
        rec = self._rec("chat", route, messages, opts)
        try:
            resp = await self.inner.chat(route, messages, **opts)
            rec["outcome"] = "ok" if resp.get("_cache") != "hit" else "ok_cached"
            try:
                rec["output"] = resp["choices"][0]["message"].get("content")
            except (KeyError, IndexError, TypeError):
                rec["output"] = None
            return resp
        except BaseException as e:
            rec["outcome"] = f"error:{type(e).__name__}:{getattr(e, 'status', '')}"
            raise
        finally:
            rec["latency_ms"] = self._ms() - rec["t_ms"]

    async def stream(self, route: str, messages: list[dict[str, Any]], **opts: Any) -> AsyncIterator[str]:
        rec = self._rec("stream", route, messages, opts)
        out = []
        try:
            async for c in self.inner.stream(route, messages, **opts):
                if rec.get("ttft_ms") is None:
                    rec["ttft_ms"] = self._ms() - rec["t_ms"]
                out.append(c)
                yield c
            rec["outcome"] = "ok"
        except BaseException as e:
            rec["outcome"] = f"error:{type(e).__name__}:{getattr(e, 'status', '')}"
            raise
        finally:
            rec["output"] = "".join(out)
            rec["latency_ms"] = self._ms() - rec["t_ms"]

    def pii_leaks(self) -> list[dict[str, Any]]:
        return [{"call": c["i"], "pii": c["pii"]} for c in self.calls if c["pii"]]


class OfflineLLM:
    """Stands in when no gateway key is configured: every call fails like an outage."""

    async def chat(self, route: str, messages: list[dict[str, Any]], **opts: Any) -> dict[str, Any]:
        raise LLMError("no gateway configured (offline)", None)

    async def stream(self, route: str, messages: list[dict[str, Any]], **opts: Any) -> AsyncIterator[str]:
        raise LLMError("no gateway configured (offline)", None)
        yield ""  # pragma: no cover


# ------------------------------------------------------------------ sinks


class RecordingHandoverSink:
    def __init__(self):
        self.items: list[dict[str, Any]] = []

    async def submit(self, handover: Handover) -> None:
        self.items.append(to_dict(handover))


class MemoryTrace:
    def __init__(self, path: str | Path | None = None):
        self.records: list[dict[str, Any]] = []
        self.path = Path(path) if path else None

    def write(self, record: dict[str, Any]) -> None:
        self.records.append(dict(record))
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")


# ------------------------------------------------------------------ assembly


@dataclass
class LabDeps:
    deps: Deps
    spy: SpyLLM
    faults: FaultyLLM
    cache: CachedLLM | None
    clock: FrozenClock
    handovers: RecordingHandoverSink
    trace: MemoryTrace
    extra: dict[str, Any] = field(default_factory=dict)


def gateway_configured() -> bool:
    try:
        from css_deps.llm import default_gateways
        return any(g.available() for g in default_gateways())
    except Exception:  # noqa: BLE001
        return False


def build_lab_deps(*, llm_mode: str = "auto", faults: list[dict[str, Any]] | None = None, now: str | None = None,
                   knowledge_include: list[str] | None = None, knowledge_exclude: set[str] | None = None,
                   inner_llm: Any | None = None, replay_latency: str = "recorded", seed: int = 0,
                   cache_dir: str | Path = CACHE_DIR, t0: float | None = None) -> LabDeps:
    """llm_mode: live | record | replay | auto | offline. `inner_llm` overrides the real client (tests)."""
    if inner_llm is None and llm_mode != "offline":
        if gateway_configured():
            from css_deps import GatewayLLM
            inner_llm = GatewayLLM()
    if llm_mode == "offline":
        inner: Any = OfflineLLM()
        cache = None
    elif llm_mode == "live":
        inner, cache = (inner_llm or OfflineLLM()), None
    else:
        cache = CachedLLM(inner_llm, mode=llm_mode, directory=cache_dir, replay_latency=replay_latency)
        inner = cache
    faulty = FaultyLLM(inner, [FaultRule.from_dict(f) for f in faults or []], seed=seed)
    spy = SpyLLM(faulty, t0=t0)
    clock = FrozenClock(now) if now else FrozenClock()
    handovers = RecordingHandoverSink()
    trace = MemoryTrace()
    kb = JsonKnowledgeBase(include=knowledge_include, exclude_ids=knowledge_exclude)
    deps = Deps(llm=spy, profiles=JsonProfileStore(), knowledge=kb, clock=clock, handover=handovers, trace=trace)
    return LabDeps(deps, spy, faulty, cache, clock, handovers, trace)
