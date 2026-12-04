"""OpenAI-compatible async LLM client with `deep` / `fast` routes and Keera -> CSCS failover.

Implements `css_contract.LLM`. Keys are read when a request is made and are never logged or
put into exceptions.

Configuration (first match wins per gateway):
  env / root `.env`:   LLM_BASE_URL, LLM_API_KEY, LLM_NAME (deep), LLM_FAST_NAME (fast)
  ~/.config/swissai/:  base_url_2 + api_key_2  (Keera),  api_key  (CSCS)
  CSCS model names:    CSCS_DEEP_MODEL / CSCS_FAST_MODEL, else discovered from GET /models
Rate limits: CSCS is spaced to `cscs_rpm` requests/min (default 14, the gateway allows 15);
429/5xx are retried with exponential back-off that honours Retry-After.
"""

from __future__ import annotations

import asyncio
import json
import os
import random
import re
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx

CFG_DIR = Path(os.path.expanduser("~/.config/swissai"))
KEERA_BASE = "https://gateway.keera.ch/api/v1"
CSCS_BASE = "https://api.swissai.svc.cscs.ch/v1"
KEERA_MODELS = {"deep": "apertus-v1-5-70b", "fast": "apertus-v1-5-8b"}
TRANSIENT = {408, 409, 425, 429, 500, 502, 503, 504}


class LLMError(RuntimeError):
    """Raised after all gateways and retries failed. `status` is the last HTTP status or None."""

    def __init__(self, msg: str, status: int | None = None, attempts: list[dict] | None = None):
        super().__init__(msg)
        self.status = status
        self.attempts = attempts or []


def load_dotenv(path: str | Path = ".env") -> dict[str, str]:
    """Tiny .env reader (KEY=VALUE, # comments). Does not override existing env vars."""
    out: dict[str, str] = {}
    p = Path(path)
    if not p.is_file():
        return out
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def _read_cfg(name: str) -> str | None:
    p = CFG_DIR / name
    try:
        return p.read_text(encoding="utf-8").strip() or None
    except OSError:
        return None


@dataclass
class Gateway:
    name: str
    base_url: str
    key_fn: Any  # () -> str | None, read lazily
    models: dict[str, str]  # route -> model
    rpm: float | None = None
    max_concurrency: int = 16
    discover_models: bool = False
    _sem: asyncio.Semaphore | None = field(default=None, repr=False)
    _next_slot: float = 0.0
    _lock: asyncio.Lock | None = field(default=None, repr=False)
    stats: dict[str, int] = field(default_factory=lambda: {"ok": 0, "retry": 0, "fail": 0, "429": 0})

    def available(self) -> bool:
        return bool(self.base_url and self.key_fn())

    def _ensure(self) -> None:
        if self._sem is None:
            self._sem = asyncio.Semaphore(self.max_concurrency)
            self._lock = asyncio.Lock()

    async def wait_slot(self) -> None:
        """Space request starts to respect requests-per-minute limits and any Retry-After cooldown."""
        self._ensure()
        assert self._lock is not None
        while True:
            async with self._lock:
                now = time.monotonic()
                if self._next_slot <= now:
                    if self.rpm:
                        self._next_slot = now + 60.0 / self.rpm
                    return
                wait = self._next_slot - now
            await asyncio.sleep(wait)  # re-check: a 429 may have pushed the cooldown further

    def push_back(self, seconds: float) -> None:
        self._next_slot = max(self._next_slot, time.monotonic() + seconds)


def default_gateways(env: dict[str, str] | None = None, cscs_rpm: float | None = None) -> list[Gateway]:
    """Gateways in failover order: explicit LLM_* env first, then Keera, then CSCS."""
    e = {**load_dotenv(), **os.environ} if env is None else env
    gws: list[Gateway] = []
    if e.get("LLM_BASE_URL") and e.get("LLM_API_KEY"):
        deep = e.get("LLM_NAME") or KEERA_MODELS["deep"]
        gws.append(Gateway("env", e["LLM_BASE_URL"].rstrip("/"), lambda k=e["LLM_API_KEY"]: k,
                           {"deep": deep, "fast": e.get("LLM_FAST_NAME") or KEERA_MODELS["fast"]}))
    keera_base = _read_cfg("base_url_2") or KEERA_BASE
    if not gws or gws[0].base_url != keera_base.rstrip("/"):
        gws.append(Gateway("keera", keera_base.rstrip("/"), lambda: _read_cfg("api_key_2"), dict(KEERA_MODELS),
                           max_concurrency=int(e.get("KEERA_MAX_CONC", "32"))))
    cscs_models = {"deep": e.get("CSCS_DEEP_MODEL", ""), "fast": e.get("CSCS_FAST_MODEL", "")}
    gws.append(Gateway("cscs", e.get("SWISSAI_BASE_URL", CSCS_BASE).rstrip("/"), lambda: _read_cfg("api_key"),
                       cscs_models, rpm=cscs_rpm or float(e.get("SWISSAI_RPM", "14")), max_concurrency=4,
                       discover_models=not all(cscs_models.values())))
    return gws


def _pick_model(ids: list[str], size: str) -> str:
    cands = [m for m in ids if "apertus" in m.lower() and size in m.lower()]
    pref = [m for m in cands if m.startswith("SwissAI-Research/")] or cands
    instruct = [m for m in pref if "instruct" in m.lower()] or pref
    return sorted(instruct)[0] if instruct else ""


class GatewayLLM:
    """The real `deps.llm`. `chat()` returns the raw OpenAI response dict; `stream()` yields deltas.

    Extra keys in the returned dict: `_gateway`, `_model`, `_attempts`, `_latency_s` (never secrets).
    """

    def __init__(self, gateways: list[Gateway] | None = None, *, timeout: float = 60.0, retries: int = 4,
                 backoff_base: float = 1.0, transport: httpx.AsyncBaseTransport | None = None):
        self.gateways = gateways if gateways is not None else default_gateways()
        self.timeout = timeout
        self.retries = retries
        self.backoff_base = backoff_base
        self._transport = transport
        self._client: httpx.AsyncClient | None = None
        self._discovered = False
        self._discover_lock: asyncio.Lock | None = None

    # -- plumbing ---------------------------------------------------------------------------
    def _http(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=httpx.Timeout(self.timeout, connect=10.0),
                                             transport=self._transport)
        return self._client

    async def aclose(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def _discover(self) -> None:
        if self._discovered:
            return
        if self._discover_lock is None:
            self._discover_lock = asyncio.Lock()
        async with self._discover_lock:
            if not self._discovered:
                # done only when every gateway that needs discovery got its models; otherwise retry next call
                self._discovered = await self._discover_now()

    async def _discover_now(self) -> bool:
        ok = True
        for gw in self.gateways:
            if not gw.discover_models or not gw.available() or (gw.models.get("deep") and gw.models.get("fast")):
                continue
            try:
                r = await self._http().get(gw.base_url + "/models", headers=self._headers(gw))
                if r.status_code != 200:
                    ok = False
                    continue
                ids = [m.get("id", "") for m in r.json().get("data", [])]
                gw.models["deep"] = gw.models.get("deep") or _pick_model(ids, "70b")
                gw.models["fast"] = gw.models.get("fast") or _pick_model(ids, "8b")
            except Exception:  # noqa: BLE001 - discovery is best effort; retried on the next call
                ok = False
        return ok

    @staticmethod
    def _headers(gw: Gateway) -> dict[str, str]:
        return {"Authorization": "Bearer " + (gw.key_fn() or ""), "Content-Type": "application/json"}

    def _candidates(self, route: str) -> list[Gateway]:
        if route not in ("deep", "fast"):
            raise ValueError(f"unknown route {route!r}; use 'deep' or 'fast'")
        return [g for g in self.gateways if g.available() and g.models.get(route)]

    @staticmethod
    def _retry_after(resp: httpx.Response) -> float | None:
        ra = resp.headers.get("retry-after")
        if ra:
            try:
                return float(ra)
            except ValueError:
                pass
        m = re.search(r"[Rr]etry after (\d+)", resp.text[:500] if resp.content else "")
        return float(m.group(1)) + 1 if m else None

    def _backoff(self, attempt: int, retry_after: float | None) -> float:
        if retry_after is not None:
            return retry_after + random.random() * 0.5
        return min(30.0, self.backoff_base * 2 ** attempt) + random.random() * self.backoff_base

    # -- public API ---------------------------------------------------------------------------
    async def chat(self, route: str, messages: list[dict[str, Any]], **opts: Any) -> dict[str, Any]:
        await self._discover()
        attempts: list[dict] = []
        last_status: int | None = None
        for gw in self._candidates(route):
            body = {"model": gw.models[route], "messages": messages, "stream": False, **opts}
            for attempt in range(self.retries + 1):
                t0 = time.monotonic()
                try:
                    gw._ensure()
                    assert gw._sem is not None
                    async with gw._sem:
                        await gw.wait_slot()
                        t0 = time.monotonic()
                        r = await self._http().post(gw.base_url + "/chat/completions", headers=self._headers(gw),
                                                    content=json.dumps(body))
                except (httpx.TimeoutException, httpx.TransportError) as e:
                    attempts.append({"gateway": gw.name, "error": type(e).__name__})
                    gw.stats["retry"] += 1
                    if attempt < self.retries:
                        await asyncio.sleep(self._backoff(attempt, None))
                        continue
                    break
                last_status = r.status_code
                if r.status_code == 200:
                    gw.stats["ok"] += 1
                    d = r.json()
                    d.update(_gateway=gw.name, _model=gw.models[route], _attempts=len(attempts) + 1,
                             _latency_s=round(time.monotonic() - t0, 3))
                    return d
                attempts.append({"gateway": gw.name, "status": r.status_code})
                if r.status_code == 429:
                    gw.stats["429"] += 1
                ra = self._retry_after(r) if r.status_code in TRANSIENT else None
                if ra:
                    gw.push_back(ra)  # also when no retry is left: the next call must respect the cooldown
                if r.status_code in TRANSIENT and attempt < self.retries:
                    gw.stats["retry"] += 1
                    await asyncio.sleep(self._backoff(attempt, ra))
                    continue
                break  # non-transient (401/400...) or retries exhausted: fail over
            gw.stats["fail"] += 1
        raise LLMError(f"all gateways failed for route {route!r}", last_status, attempts)

    async def stream(self, route: str, messages: list[dict[str, Any]], **opts: Any) -> AsyncIterator[str]:
        """Yields content deltas. Fails over only before the first delta was yielded."""
        await self._discover()
        attempts: list[dict] = []
        last_status: int | None = None
        for gw in self._candidates(route):
            body = {"model": gw.models[route], "messages": messages, "stream": True, **opts}
            for attempt in range(self.retries + 1):
                gw._ensure()
                assert gw._sem is not None
                await gw._sem.acquire()
                await gw.wait_slot()
                yielded = False
                try:
                    async with self._http().stream("POST", gw.base_url + "/chat/completions",
                                                   headers=self._headers(gw), content=json.dumps(body)) as r:
                        last_status = r.status_code
                        if r.status_code != 200:
                            await r.aread()
                            attempts.append({"gateway": gw.name, "status": r.status_code})
                            ra = self._retry_after(r) if r.status_code in TRANSIENT else None
                            if ra:
                                gw.push_back(ra)
                            if r.status_code in TRANSIENT and attempt < self.retries:
                                gw.stats["retry"] += 1
                                await asyncio.sleep(self._backoff(attempt, ra))
                                continue
                            break
                        async for line in r.aiter_lines():
                            line = line.strip()
                            if not line.startswith("data:"):
                                continue
                            payload = line[5:].strip()
                            if payload == "[DONE]":
                                break
                            d = json.loads(payload)
                            for ch in d.get("choices") or []:
                                c = (ch.get("delta") or {}).get("content")
                                if c:
                                    yielded = True
                                    yield c
                        gw.stats["ok"] += 1
                        return
                except (httpx.TimeoutException, httpx.TransportError) as e:
                    if yielded:
                        raise LLMError(f"stream broke after first delta: {type(e).__name__}") from None
                    attempts.append({"gateway": gw.name, "error": type(e).__name__})
                    if attempt < self.retries:
                        await asyncio.sleep(self._backoff(attempt, None))
                        continue
                    break
                finally:
                    gw._sem.release()
            gw.stats["fail"] += 1
        raise LLMError(f"all gateways failed for route {route!r}", last_status, attempts)

    def has_route(self, route: str) -> bool:
        """Optional LLM method (contract v0.1.4): True if a configured gateway has a model for `route`.
        The harness runs its fast 8B guard only when this is True for "fast"."""
        try:
            return bool(self._candidates(route))
        except ValueError:
            return False

    def status(self) -> dict[str, Any]:
        """Which gateways are configured (no keys)."""
        return {g.name: {"available": g.available(), "base_url": g.base_url, "models": dict(g.models),
                         "rpm": g.rpm, "stats": dict(g.stats)} for g in self.gateways}
