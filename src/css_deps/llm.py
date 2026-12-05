"""OpenAI-compatible async LLM client with `deep` / `fast` routes and Keera -> CSCS failover.

Implements `css_contract.LLM`. Keys are read when a request is made and are never logged or
put into exceptions.

Configuration (first match wins per gateway):
  env / root `.env`:   LLM_BASE_URL, LLM_API_KEY, LLM_NAME (deep), LLM_FAST_NAME (fast)
                       e.g. Infomaniak: LLM_BASE_URL=https://api.infomaniak.com/2/ai/<product_id>/openai/v1,
                       LLM_NAME=swiss-ai/Apertus-v1.5-70B. Infomaniak has no Apertus 8B (Dec 2026): leave
                       LLM_FAST_NAME unset, then "fast" has no model there (the harness then uses its 70B guard).
  or INFOMANIAK_API_KEY + INFOMANIAK_PRODUCT_ID (the team .env): the same Infomaniak gateway, built for you
  ~/.config/swissai/:  base_url_2 + api_key_2  (Keera),  api_key  (CSCS)
  CSCS model names:    CSCS_DEEP_MODEL / CSCS_FAST_MODEL, else discovered from GET /models
Rate limits: CSCS is spaced to `cscs_rpm` requests/min (default 14, the gateway allows 15);
429/5xx are retried with exponential back-off that honours Retry-After.

Latency (fast voice):
- One HTTP client (connection pool) per process and event loop, shared by every GatewayLLM, so a call
  reuses an open TLS connection instead of paying ~1 s for a new one.
- `warm(routes)` opens the connection and sends one 1-token request per model in use (call it when a
  session starts; the harness does this itself, without waiting for it).
- `acquire_keepalive()` / `release_keepalive()`: while at least one session holds it, a background task
  pings the primary gateway every `keepalive_s` (default 20 s) with GET /models, so the pool does not go
  cold between questions.
- Hedging (`hedge_after_s`, env LLM_HEDGE_S, default 1.0 s on Infomaniak): a non-streamed call with no answer
  after that long is sent once more; the first answer wins. It cuts Infomaniak's 2-14 s tail to < 1 s.
  No hedge while the gateway is cooling down after a 429, while more than half of its concurrency slots are in
  use, or while LLM_MAX_HEDGES (default 4) hedges are already in flight in this process.

Load:
- A call waits for its rate-limit slot (RPM spacing, 429 cooldown) before it takes a concurrency slot, and
  gives the concurrency slot back before any back-off sleep. Waiting calls never block running ones.
- `RateLimiter` is the hook for several replicas: `LocalRateLimiter` keeps today's per-process spacing; a shared
  limiter (Redis / Azure Cache) can implement the same two methods and be passed to `Gateway(limiter=...)`.
- Files in ~/.config/swissai are read at most once per minute. LLM_NO_HOME_CONFIG=1 turns that lookup off
  (a deployment reads keys from env only, e.g. Azure Key Vault-backed env vars).
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import random
import re
import time
import weakref
from collections.abc import AsyncIterator, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

import httpx

log = logging.getLogger(__name__)
CFG_DIR = Path(os.path.expanduser("~/.config/swissai"))
KEERA_BASE = "https://gateway.keera.ch/api/v1"
CSCS_BASE = "https://api.swissai.svc.cscs.ch/v1"
KEERA_MODELS = {"deep": "apertus-v1-5-70b", "fast": "apertus-v1-5-8b"}
INFOMANIAK_BASE = "https://api.infomaniak.com/2/ai/{product_id}/openai/v1"
INFOMANIAK_DEEP = "swiss-ai/Apertus-v1.5-70B"
TRANSIENT = {408, 409, 425, 429, 500, 502, 503, 504}
CFG_TTL_S = 60.0  # how long a value read from CFG_DIR is reused


# One httpx client per event loop for the whole process (a client cannot be shared across loops).
_SHARED: "weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, httpx.AsyncClient]" = weakref.WeakKeyDictionary()


def shared_client(timeout: float = 60.0) -> httpx.AsyncClient:
    """The process-wide client of the running loop. Keeps up to 20 idle connections open for 90 s."""
    loop = asyncio.get_running_loop()
    c = _SHARED.get(loop)
    if c is None or c.is_closed:
        c = httpx.AsyncClient(timeout=httpx.Timeout(timeout, connect=10.0),
                              limits=httpx.Limits(max_connections=64, max_keepalive_connections=20, keepalive_expiry=90.0))
        _SHARED[loop] = c
    return c


async def close_shared() -> None:
    """Close the shared client of the running loop (at process or test end)."""
    c = _SHARED.pop(asyncio.get_running_loop(), None)
    if c is not None:
        await c.aclose()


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


_CFG_CACHE: dict[tuple[str, str], tuple[float, str | None]] = {}


def _read_cfg(name: str) -> str | None:
    """A value from ~/.config/swissai, cached for CFG_TTL_S. None when LLM_NO_HOME_CONFIG=1."""
    if os.environ.get("LLM_NO_HOME_CONFIG", "").strip() in ("1", "true", "yes"):
        return None
    key = (str(CFG_DIR), name)
    now = time.monotonic()
    hit = _CFG_CACHE.get(key)
    if hit is not None and now - hit[0] < CFG_TTL_S:
        return hit[1]
    try:
        value = (CFG_DIR / name).read_text(encoding="utf-8").strip() or None
    except OSError:
        value = None
    _CFG_CACHE[key] = (now, value)
    return value


def clear_cfg_cache() -> None:
    """Forget cached config values (tests, or after a key file changed)."""
    _CFG_CACHE.clear()


@runtime_checkable
class RateLimiter(Protocol):
    """Spaces request starts for one gateway. The place a shared limiter (Redis / Azure Cache) plugs in when
    several replicas share one gateway budget; `LocalRateLimiter` is the per-process default."""

    async def wait_slot(self) -> None:
        """Atomically claim one start on return, respecting prior claims, RPM spacing and cooldown."""

    def push_back(self, seconds: float) -> None:
        """No request may start for `seconds` (a 429 or Retry-After)."""

    def cooldown_left(self) -> float:
        """Seconds of 429 cooldown still to run (0 when none). RPM spacing does not count."""

    # Optional: `try_slot() -> float`, claim a start now and return 0, or return the seconds to wait and claim
    # nothing. With it a gateway claims the start only once it holds a concurrency slot (see Gateway.acquire).


class LocalRateLimiter:
    """Today's behaviour: RPM spacing and Retry-After cooldown for this process only."""

    def __init__(self, rpm: float | None = None):
        self.rpm = rpm
        self._next_slot = 0.0  # earliest start from RPM spacing
        self._cooldown_until = 0.0  # earliest start after a 429

    def try_slot(self) -> float:
        """Claim a start now if one is free and return 0; else return the seconds until one may be free and
        claim nothing. No lock needed: check and update happen without an await in between."""
        now = time.monotonic()
        start = max(self._next_slot, self._cooldown_until)
        if start <= now:
            if self.rpm:
                self._next_slot = now + 60.0 / self.rpm
            return 0.0
        return start - now

    async def wait_slot(self) -> None:
        while (wait := self.try_slot()) > 0:
            await asyncio.sleep(wait)  # re-check: a 429 may have pushed the cooldown further

    def push_back(self, seconds: float) -> None:
        self._cooldown_until = max(self._cooldown_until, time.monotonic() + seconds)

    def cooldown_left(self) -> float:
        return max(0.0, self._cooldown_until - time.monotonic())


_HEDGES = {"in_flight": 0}  # hedges running in this process (all GatewayLLM instances)


@dataclass
class Gateway:
    name: str
    base_url: str
    key_fn: Any  # () -> str | None, read lazily
    models: dict[str, str]  # route -> model
    rpm: float | None = None
    max_concurrency: int = 16
    discover_models: bool = False
    limiter: RateLimiter | None = field(default=None, repr=False)  # None: a LocalRateLimiter(rpm)
    _sem: asyncio.Semaphore | None = field(default=None, repr=False)
    _admission: asyncio.Lock = field(default_factory=asyncio.Lock, init=False, repr=False)
    in_use: int = field(default=0, repr=False)  # concurrency slots held right now
    stats: dict[str, int] = field(default_factory=lambda: {"ok": 0, "retry": 0, "fail": 0, "429": 0})

    def __post_init__(self) -> None:
        if self.limiter is None:
            self.limiter = LocalRateLimiter(self.rpm)

    def available(self) -> bool:
        return bool(self.base_url and self.key_fn())

    def _ensure(self) -> None:
        if self._sem is None:
            self._sem = asyncio.Semaphore(self.max_concurrency)

    async def wait_slot(self) -> None:
        """Space request starts to respect requests-per-minute limits and any Retry-After cooldown."""
        assert self.limiter is not None
        await self.limiter.wait_slot()

    def push_back(self, seconds: float) -> None:
        assert self.limiter is not None
        self.limiter.push_back(seconds)

    def cooling(self) -> bool:
        """True while a 429 cooldown runs."""
        assert self.limiter is not None
        return self.limiter.cooldown_left() > 0

    async def acquire(self) -> None:
        """Take a concurrency slot and a rate-limit start together. The concurrency slot is never held while
        waiting on the limiter. With a limiter that has `try_slot`, the start is claimed only once the
        concurrency slot is held: a call that queued for the slot then still keeps the RPM spacing when it
        frees. For a wait-only limiter, serialize admission so that capacity stays available during the wait."""
        self._ensure()
        assert self._sem is not None and self.limiter is not None
        try_slot = getattr(self.limiter, "try_slot", None)
        if try_slot is None:
            async with self._admission:
                await self._sem.acquire()
                self._sem.release()
                await self.wait_slot()
                await self._sem.acquire()
                self.in_use += 1
            return
        while True:
            await self._sem.acquire()
            wait = try_slot()
            if wait <= 0:
                self.in_use += 1
                return
            self._sem.release()
            if wait > 0:
                await asyncio.sleep(wait)  # without the slot; then queue again and re-check

    def release(self) -> None:
        assert self._sem is not None
        self.in_use -= 1
        self._sem.release()


def default_gateways(env: dict[str, str] | None = None, cscs_rpm: float | None = None) -> list[Gateway]:
    """Gateways in failover order: explicit LLM_* env first, then Keera, then CSCS."""
    e = {**load_dotenv(), **os.environ} if env is None else env
    gws: list[Gateway] = []
    if not e.get("LLM_BASE_URL") and e.get("INFOMANIAK_API_KEY") and e.get("INFOMANIAK_PRODUCT_ID"):
        # the team .env names only the Infomaniak key and product: build the LLM_* settings from them
        e = {**e, "LLM_BASE_URL": INFOMANIAK_BASE.format(product_id=e["INFOMANIAK_PRODUCT_ID"]),
             "LLM_API_KEY": e["INFOMANIAK_API_KEY"], "LLM_NAME": e.get("LLM_NAME") or INFOMANIAK_DEEP}
    if e.get("LLM_BASE_URL") and e.get("LLM_API_KEY"):
        base = e["LLM_BASE_URL"].rstrip("/")
        keera = "keera" in base
        name = "infomaniak" if "infomaniak" in base else "keera" if keera else "env"
        deep = e.get("LLM_NAME") or (KEERA_MODELS["deep"] if keera else INFOMANIAK_DEEP if name == "infomaniak" else "")
        # an 8B only where one is known to exist: a Keera model name sent to another gateway would just fail
        fast = e.get("LLM_FAST_NAME") or (KEERA_MODELS["fast"] if keera else "")
        gws.append(Gateway(name, base, lambda k=e["LLM_API_KEY"]: k, {"deep": deep, "fast": fast},
                           max_concurrency=int(e.get("LLM_MAX_CONC", "16"))))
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
                 backoff_base: float = 1.0, transport: httpx.AsyncBaseTransport | None = None,
                 keepalive_s: float = 20.0, hedge_after_s: float | None = None):
        self.gateways = gateways if gateways is not None else default_gateways()
        self.timeout = timeout
        self.retries = retries
        self.backoff_base = backoff_base
        self.keepalive_s = keepalive_s
        # Hedging: if a non-streamed chat has no answer after this many seconds, send the same request once more
        # and take whichever answers first (the other is cancelled). Env LLM_HEDGE_S sets it (0 = off).
        # Default: 1.0 s when the primary gateway is Infomaniak, else off. Measured there on 4 Dec, 10 official
        # questions x 2 runs each: unhedged, turns of 2-14 s on ~3 of 10 questions; hedged at 1.0 s, worst 0.75 s.
        if hedge_after_s is None:
            env_hedge = os.environ.get("LLM_HEDGE_S")
            try:
                hedge_after_s = float(env_hedge) if env_hedge else None
            except ValueError:
                hedge_after_s = None
            if hedge_after_s is None and self.gateways and self.gateways[0].name == "infomaniak":
                hedge_after_s = 1.0
        self.hedge_after_s = hedge_after_s if hedge_after_s and hedge_after_s > 0 else None
        self.hedges = 0  # how often a second request was sent
        try:  # process-wide cap on hedges in flight, so hedging cannot double the load under many calls
            self.max_hedges = int(os.environ.get("LLM_MAX_HEDGES", "4"))
        except ValueError:
            self.max_hedges = 4
        self._transport = transport
        self._client: httpx.AsyncClient | None = None  # own client only with a test transport
        self._discovered = False
        self._discover_lock: asyncio.Lock | None = None
        self._warmed_at = 0.0
        self._warm_task: asyncio.Task | None = None
        self._keepalive_users = 0
        self._keepalive_task: asyncio.Task | None = None
        self.last_warm: dict[str, Any] = {}  # route -> seconds of the warm-up call (or an error name), no secrets

    # -- plumbing ---------------------------------------------------------------------------
    def _http(self) -> httpx.AsyncClient:
        if self._transport is None:
            return shared_client(self.timeout)  # one pool per process: warm connections are reused
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=httpx.Timeout(self.timeout, connect=10.0),
                                             transport=self._transport)
        return self._client

    async def aclose(self) -> None:
        """Stops the keep-alive pings and closes an own (test) client. The shared pool stays open for other users."""
        self._keepalive_users = 0
        if self._keepalive_task is not None:
            self._keepalive_task.cancel()
            await asyncio.gather(self._keepalive_task, return_exceptions=True)
            self._keepalive_task = None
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
        if self.hedge_after_s is None:
            return await self._chat_once(route, messages, **opts)
        first = asyncio.ensure_future(self._chat_once(route, messages, **opts))
        tasks = {first}
        started = set(tasks)  # every task, for the clean-up
        try:
            done, _ = await asyncio.wait(tasks, timeout=self.hedge_after_s)
            if not done and self._may_hedge(route):
                self.hedges += 1
                _HEDGES["in_flight"] += 1
                hedge = asyncio.ensure_future(self._chat_once(route, messages, **opts))
                hedge.add_done_callback(lambda _t: _HEDGES.__setitem__("in_flight", _HEDGES["in_flight"] - 1))
                tasks.add(hedge)
                started.add(hedge)
            error: BaseException | None = None
            while tasks:
                done, tasks = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                for t in done:
                    if t.exception() is None:
                        d = t.result()
                        if t is not first:
                            d["_hedged"] = True
                        return d
                    error = t.exception()
            assert error is not None
            raise error
        finally:
            for t in started:
                t.cancel()
            # wait for the losers: their concurrency slots are given back before this call returns
            await asyncio.gather(*started, return_exceptions=True)

    def _may_hedge(self, route: str) -> bool:
        """A hedge only when it is cheap: no 429 cooldown on any gateway, the first gateway at most half busy,
        and fewer than `max_hedges` hedges in flight in this process."""
        if _HEDGES["in_flight"] >= self.max_hedges:
            return False
        if any(g.cooling() for g in self.gateways):
            return False  # it would only burn the shared budget
        gws = self._candidates(route)
        return bool(gws) and gws[0].in_use <= gws[0].max_concurrency / 2

    async def _chat_once(self, route: str, messages: list[dict[str, Any]], **opts: Any) -> dict[str, Any]:
        await self._discover()
        attempts: list[dict] = []
        last_status: int | None = None
        for gw in self._candidates(route):
            body = {"model": gw.models[route], "messages": messages, "stream": False, **opts}
            for attempt in range(self.retries + 1):
                await gw.acquire()  # concurrency slot and rate-limit start; no slot held while waiting
                t0 = time.monotonic()
                try:
                    r = await self._http().post(gw.base_url + "/chat/completions", headers=self._headers(gw),
                                                content=json.dumps(body))
                except (httpx.TimeoutException, httpx.TransportError) as e:
                    attempts.append({"gateway": gw.name, "error": type(e).__name__})
                    gw.stats["retry"] += 1
                    r = None
                finally:
                    gw.release()  # back-off sleeps below run without the slot
                if r is None:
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
                elif r.status_code == 429:
                    gw.push_back(self._backoff(attempt, None))  # no Retry-After: the other calls wait as well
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
                await gw.acquire()  # concurrency slot and rate-limit start; no slot held while waiting
                yielded = False
                delay: float | None = None  # back-off before the next attempt, slept without the slot
                try:
                    async with self._http().stream("POST", gw.base_url + "/chat/completions",
                                                   headers=self._headers(gw), content=json.dumps(body)) as r:
                        last_status = r.status_code
                        if r.status_code != 200:
                            await r.aread()
                            attempts.append({"gateway": gw.name, "status": r.status_code})
                            ra = self._retry_after(r) if r.status_code in TRANSIENT else None
                            if r.status_code == 429:
                                gw.stats["429"] += 1
                            if ra:
                                gw.push_back(ra)
                            elif r.status_code == 429:
                                gw.push_back(self._backoff(attempt, None))  # no Retry-After: still slow everyone down
                            if r.status_code in TRANSIENT and attempt < self.retries:
                                gw.stats["retry"] += 1
                                delay = self._backoff(attempt, ra)
                        else:
                            async for line in r.aiter_lines():
                                line = line.strip()
                                if not line.startswith("data:"):
                                    continue
                                payload = line[5:].strip()
                                if payload == "[DONE]":
                                    break
                                try:
                                    d = json.loads(payload)
                                except ValueError:
                                    continue  # a broken or keep-alive line is not the end of the answer
                                if isinstance(d, dict) and d.get("error"):
                                    # proxies report upstream failures inside a 200 stream: a transport error, so it
                                    # is retried and failed over below instead of ending as an empty answer
                                    if yielded:  # the caller already heard part of it: end quietly, it closes the turn
                                        log.warning("gateway %s sent an error after the first delta", gw.name)
                                        break
                                    raise httpx.RemoteProtocolError("error object in stream")
                                for ch in (d.get("choices") if isinstance(d, dict) else None) or []:
                                    c = (ch.get("delta") or {}).get("content")
                                    if c:
                                        yielded = True
                                        yield c
                            if not yielded:  # nothing said is a failed call, never "no source" for the caller
                                raise httpx.RemoteProtocolError("empty stream")
                            gw.stats["ok"] += 1
                            return
                except (httpx.TimeoutException, httpx.TransportError) as e:
                    if yielded:
                        raise LLMError(f"stream broke after first delta: {type(e).__name__}") from None
                    attempts.append({"gateway": gw.name, "error": type(e).__name__})
                    if attempt < self.retries:
                        delay = self._backoff(attempt, None)
                finally:
                    gw.release()
                if delay is None:
                    break  # non-transient or retries exhausted: fail over
                await asyncio.sleep(delay)
            gw.stats["fail"] += 1
        raise LLMError(f"all gateways failed for route {route!r}", last_status, attempts)

    # -- warm-up and keep-alive -----------------------------------------------------------------
    async def warm(self, routes: Iterable[str] = ("deep",), max_age_s: float = 30.0) -> dict[str, Any]:
        """Open the connection and send one 1-token request to the first gateway of each route, in parallel.
        Never raises; returns {route: seconds or error name}. A second call within `max_age_s` (another
        session starting) does nothing, and concurrent calls share one warm-up."""
        if time.monotonic() - self._warmed_at < max_age_s:
            return dict(self.last_warm)
        if self._warm_task is not None and not self._warm_task.done():
            return await asyncio.shield(self._warm_task)
        self._warm_task = asyncio.ensure_future(self._warm_now(list(routes)))
        return await asyncio.shield(self._warm_task)

    async def _warm_now(self, routes: list[str]) -> dict[str, Any]:
        try:
            await self._discover()
        except Exception:  # noqa: BLE001 - warm-up is best effort
            pass

        async def one(route: str) -> tuple[str, Any]:
            gws = self._candidates(route) if route in ("deep", "fast") else []
            if not gws:
                return route, "no_model"
            gw = gws[0]
            t0 = time.monotonic()
            try:
                # one plain request without retries: a warm-up must not queue behind back-off sleeps
                r = await self._http().post(gw.base_url + "/chat/completions", headers=self._headers(gw), content=json.dumps(
                    {"model": gw.models[route], "messages": [{"role": "user", "content": "Hi"}], "max_tokens": 1,
                     "temperature": 0, "stream": False}))
                return route, round(time.monotonic() - t0, 3) if r.status_code == 200 else f"http_{r.status_code}"
            except Exception as e:  # noqa: BLE001
                return route, type(e).__name__
        res = dict(await asyncio.gather(*(one(r) for r in dict.fromkeys(routes))))
        self.last_warm = res
        if any(isinstance(v, float) for v in res.values()):
            self._warmed_at = time.monotonic()
        return res

    def acquire_keepalive(self) -> None:
        """A session opened: keep the connections warm while any session is open (needs a running loop)."""
        self._keepalive_users += 1
        if self.keepalive_s > 0 and (self._keepalive_task is None or self._keepalive_task.done()):
            self._keepalive_task = asyncio.ensure_future(self._keepalive_loop())

    def release_keepalive(self) -> None:
        """A session closed. The pings stop when no session holds the keep-alive any more."""
        self._keepalive_users = max(0, self._keepalive_users - 1)
        if self._keepalive_users == 0 and self._keepalive_task is not None:
            self._keepalive_task.cancel()
            self._keepalive_task = None

    async def ping(self) -> dict[str, Any]:
        """GET /models on every gateway that has a model in use: cheap, no tokens, keeps TLS open."""
        out: dict[str, Any] = {}
        for gw in self.gateways:
            if not gw.available() or not any(gw.models.values()):
                continue
            t0 = time.monotonic()
            try:
                r = await self._http().get(gw.base_url + "/models", headers=self._headers(gw), timeout=10.0)
                out[gw.name] = round(time.monotonic() - t0, 3) if r.status_code == 200 else f"http_{r.status_code}"
            except Exception as e:  # noqa: BLE001
                out[gw.name] = type(e).__name__
            break  # only the first (primary) gateway: failover gateways are not worth the traffic
        return out

    async def _keepalive_loop(self) -> None:
        while self._keepalive_users > 0:
            await asyncio.sleep(self.keepalive_s)
            if self._keepalive_users > 0:
                await self.ping()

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
