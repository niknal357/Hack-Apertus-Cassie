"""One OpenAI-compatible chat client with provider profiles and a shared request budget."""

from __future__ import annotations

import os
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

Mode = Literal["native", "prompted"]


@dataclass(frozen=True)
class Profile:
    name: str
    base_url: str
    key_env: str
    models: dict[str, str]  # role -> model id ("fast", "strong", "think")
    default_mode: Mode = "prompted"
    headers: dict[str, str] = field(default_factory=dict)
    embed_model: str = ""  # open-weights embedding model on the same endpoint ("" = BM25 only)
    rpm: int = 0           # client-side requests-per-minute ceiling shared by all threads (0 = none)


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name) or default)
    except ValueError:
        return default


def _infomaniak_base() -> str:
    pid = os.environ.get("INFOMANIAK_PRODUCT_ID", "")
    return f"https://api.infomaniak.com/2/ai/{pid}/openai/v1"


def profiles() -> dict[str, Profile]:
    """Known routes. default_mode records what the probe found; re-run `probe` on a new route."""
    return {
        "infomaniak": Profile(
            "infomaniak", _infomaniak_base(), "INFOMANIAK_API_KEY",
            {"fast": "swiss-ai/Apertus-v1.5-70B", "strong": "swiss-ai/Apertus-v1.5-70B"},
            default_mode="prompted", embed_model=os.environ.get("INFOMANIAK_EMBED_MODEL", "bge_multilingual_gemma2"),
            rpm=_int_env("INFOMANIAK_RPM", 40)),  # account limit observed: 50 (x-ratelimit-limit)
        # Hack Apertus Basel event gateway (key at check-in). Mode decided by Friday canary.
        "keera": Profile(
            "keera", os.environ.get("KEERA_BASE_URL", "https://gateway.keera.ch/api/v1"), "KEERA_API_KEY",
            {"fast": "apertus-v1-5-8b", "strong": "apertus-v1-5-70b",
             "think": "apertus-v1-5-8b-thinking", "think_strong": "apertus-v1-5-70b-thinking"},
            default_mode=(os.environ.get("KEERA_MODE") or "native").strip().lower(),
            embed_model=os.environ.get("KEERA_EMBED_MODEL", ""), rpm=_int_env("KEERA_RPM", 0)),  # type: ignore[arg-type]
        "publicai": Profile(
            "publicai", "https://api.publicai.co/v1", "PUBLICAI_API_KEY",
            {"fast": "swiss-ai/apertus-v1.5-8b", "strong": "swiss-ai/apertus-v1.5-70b",
             "think": "swiss-ai/apertus-v1.5-8b-thinking"},
            default_mode="native", headers={"User-Agent": "apertus-harness/0.1"}),
        # mlx_lm.server on the cached Apertus v1.1 4B (1.0-style template): smoke tests only.
        "local": Profile(
            "local", os.environ.get("LOCAL_BASE_URL", "http://127.0.0.1:8080/v1"), "LOCAL_API_KEY",
            {"fast": "default", "strong": "default"}, default_mode="prompted"),
    }


def load_env(start: Path | None = None) -> None:
    """Load the nearest .env walking up from start (never overrides existing env vars)."""
    try:
        from dotenv import load_dotenv
    except ImportError:  # pragma: no cover
        return
    here = (start or Path.cwd()).resolve()
    for d in [here, *here.parents]:
        if (d / ".env").exists():
            load_dotenv(d / ".env", override=False)
            return


_COUNTER_LOCK = threading.Lock()


class RateLimiter:
    """Sliding one-minute window shared across threads for one endpoint."""

    _registry: dict[str, "RateLimiter"] = {}
    _reg_lock = threading.Lock()

    def __init__(self, rpm: int):
        self.rpm, self._times, self._lock = rpm, deque(), threading.Lock()
        self._tl = threading.local()  # per-thread total wait, so callers can exclude it from deadlines
        self.cooldown_until = 0.0

    @classmethod
    def for_endpoint(cls, key: str, rpm: int) -> "RateLimiter | None":
        if rpm <= 0:
            return None
        with cls._reg_lock:
            if key not in cls._registry:
                cls._registry[key] = cls(rpm)
            return cls._registry[key]

    def acquire(self) -> float:
        """Block until a slot is free; returns seconds waited."""
        waited = 0.0
        while True:
            with self._lock:
                now = time.monotonic()
                while self._times and now - self._times[0] >= 60:
                    self._times.popleft()
                wait = max(self.cooldown_until - now,
                           (60 - (now - self._times[0])) if len(self._times) >= self.rpm else 0.0)
                if wait <= 0:
                    self._times.append(now)
                    self._tl.total = self.thread_wait_total() + waited
                    return waited
            time.sleep(min(wait, 5.0) + 0.05)
            waited += min(wait, 5.0) + 0.05

    def thread_wait_total(self) -> float:
        return getattr(self._tl, "total", 0.0)

    def back_off(self, seconds: float) -> None:
        with self._lock:
            self.cooldown_until = max(self.cooldown_until, time.monotonic() + seconds)


class BudgetExceeded(RuntimeError):
    pass


@dataclass
class Budget:
    """Shared per-run ceilings. Every HTTP attempt (including retries) counts."""
    max_requests: int = 24
    deadline_s: float = 180.0
    max_output_tokens: int = 1024       # per call
    max_total_output_tokens: int = 6000  # per run
    started: float = field(default_factory=time.monotonic)
    requests: int = 0
    tokens_in: int = 0
    tokens_out: int = 0

    def pause(self, seconds: float) -> None:
        """Exclude client-side queueing (rate limiting) from the run's deadline."""
        self.started += seconds

    def remaining_s(self) -> float:
        return self.deadline_s - (time.monotonic() - self.started)

    def output_allowance(self, requested: int) -> int:
        left = self.max_total_output_tokens - self.tokens_out
        if left < 32:
            raise BudgetExceeded("output-token budget exhausted")
        return max(32, min(requested, self.max_output_tokens, left))

    def check(self) -> None:
        """Raise if no request may start (checked before queueing, so an expired run takes no rate slot)."""
        if self.requests >= self.max_requests:
            raise BudgetExceeded("request budget exhausted")
        if self.remaining_s() <= 0:
            raise BudgetExceeded("deadline reached")

    def charge_request(self) -> None:
        if self.requests >= self.max_requests:
            raise BudgetExceeded("request budget exhausted")
        if self.remaining_s() <= 0:
            raise BudgetExceeded("deadline reached")
        self.requests += 1


@dataclass
class ChatResult:
    content: str
    tool_calls: list[dict[str, Any]]
    raw: dict[str, Any]
    latency_s: float
    finish_reason: str | None


class ProviderError(RuntimeError):
    pass


def _retry_after(e) -> float | None:
    try:
        h = e.response.headers
        for k in ("retry-after", "x-ratelimit-reset", "x-ratelimit-reset-requests"):
            if h.get(k):
                v = float(str(h[k]).rstrip("s"))
                return max(1.0, min(90.0, v if v < 1e6 else v - time.time()))
    except Exception:  # noqa: BLE001
        pass
    return None


class Client:
    """Thin wrapper: one call = one chat completion, with bounded retries charged to the budget."""

    def __init__(self, profile: Profile, model_role: str = "fast", max_retries: int = 2):
        from openai import OpenAI

        key = os.environ.get(profile.key_env) or ("none" if profile.name == "local" else None)
        if not key:
            raise ProviderError(f"missing {profile.key_env} for profile {profile.name}")
        self.profile = profile
        if model_role not in profile.models:
            raise ProviderError(f"profile {profile.name} has no model role {model_role!r} "
                                f"(available: {', '.join(profile.models)})")
        self.model = profile.models[model_role]
        self.max_retries = max_retries
        self.limiter = RateLimiter.for_endpoint(profile.base_url, profile.rpm)
        self.rate_limited = 0
        self._sdk = OpenAI(base_url=profile.base_url, api_key=key, max_retries=0,
                           default_headers=profile.headers or None, timeout=90)

    def chat(self, messages: list[dict[str, Any]], budget: Budget, *, tools: list[dict] | None = None,
             max_tokens: int | None = None, temperature: float = 0.0, **extra: Any) -> ChatResult:
        from openai import APIConnectionError, APIStatusError, APITimeoutError

        allowance = budget.output_allowance(max_tokens or budget.max_output_tokens)
        kwargs: dict[str, Any] = dict(model=self.model, messages=messages, temperature=temperature,
                                      max_tokens=allowance)
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"
        kwargs.update(extra)
        attempt = rate_retries = 0
        while True:
            budget.check()
            if self.limiter is not None:
                budget.pause(self.limiter.acquire())
            budget.charge_request()
            t0 = time.monotonic()
            try:
                resp = self._sdk.chat.completions.create(**kwargs, timeout=max(5.0, min(90.0, budget.remaining_s())))
            except (APIConnectionError, APITimeoutError) as e:
                err: Exception = e
                retryable = True
            except APIStatusError as e:
                err = e
                if e.status_code == 429 and rate_retries < 6:
                    # provider throttling is not the model's fault: wait (outside the deadline), retry, refund
                    rate_retries += 1
                    with _COUNTER_LOCK:
                        self.rate_limited += 1  # the attempt stays charged: max_requests is a hard cap
                    wait = _retry_after(e) or min(60.0, 5.0 * 2 ** (rate_retries - 1))
                    if self.limiter is not None:
                        self.limiter.back_off(wait)
                    else:
                        time.sleep(wait)
                        budget.pause(wait)
                    continue
                retryable = e.status_code in (408, 409, 429) or e.status_code >= 500
            else:
                dt = time.monotonic() - t0
                raw = resp.model_dump()
                if not raw.get("choices"):
                    raise ProviderError(f"empty response from provider: {str(raw)[:200]}")
                choice = raw["choices"][0]
                msg = choice.get("message") or {}
                usage = raw.get("usage") or {}
                budget.tokens_in += usage.get("prompt_tokens") or 0
                # missing usage: charge the full allowance (conservative)
                budget.tokens_out += usage.get("completion_tokens") or allowance
                if budget.remaining_s() < 0:
                    raise BudgetExceeded("deadline passed during the request")
                return ChatResult(msg.get("content") or "", msg.get("tool_calls") or [], raw, dt,
                                  choice.get("finish_reason"))
            attempt += 1
            if not retryable or attempt > self.max_retries:
                raise ProviderError(f"{type(err).__name__}: {err}") from err
            wait = min(2 ** attempt, max(0.0, budget.remaining_s() - 1), 8)
            if wait <= 0:
                raise BudgetExceeded("deadline reached during retry")
            time.sleep(wait)
