"""Interfaces to the outside world. The harness reaches nothing else. See CONTRACT.md."""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol, runtime_checkable

from .events import Handover, Lang


@dataclass(frozen=True)
class SessionConfig:
    """Per-call settings. Anything model- or route-specific lives in `options`."""

    lang: Lang = "de"
    dialect: str | None = None
    detail_level: str = "normal"  # "simple" | "normal" | "fast"
    options: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Profile:
    """Synthetic myCSS customer. Never real data."""

    token: str
    display_name: str
    year: int
    franchise: int  # CHF
    franchise_used: float  # CHF this calendar year
    copay_used: float  # CHF this calendar year
    copay_cap: int = 700
    model: str = "standard"  # "standard" | "hausarzt" | "telmed" | "hmo"
    is_child: bool = False
    preferences: dict[str, Any] = field(default_factory=dict)  # the learning profile, e.g. {"simple": True, "examples": True}


@dataclass(frozen=True)
class SourceCard:
    id: str
    title: str
    text: str
    url: str
    lang: Lang = "de"
    as_of: str = ""  # ISO date the text was checked


@runtime_checkable
class LLM(Protocol):
    async def chat(self, route: str, messages: list[dict[str, Any]], **opts: Any) -> dict[str, Any]:
        """OpenAI-style chat completion. Returns the raw response dict (choices[0].message, usage)."""
        ...

    def stream(self, route: str, messages: list[dict[str, Any]], **opts: Any) -> AsyncIterator[str]:
        """Streams content deltas."""
        ...

    # Optional (v0.1.4), not part of the runtime check: `has_route(route) -> bool` says whether a route
    # (e.g. "fast", the 8B) has a model behind it. The harness uses it to pick its guard mode and treats a
    # missing method as "unknown" (then it uses only the 70B guard, as before).
    # Also optional: `async warm(routes) -> dict`, `acquire_keepalive()`, `release_keepalive()` (see CONTRACT.md 12).


@runtime_checkable
class ProfileProvider(Protocol):
    """A store may also offer `save_preferences(token, preferences)` and `delete_preferences(token)`; the harness
    saves the learning profile after a call only when the store has the first."""

    async def get(self, token: str) -> Profile | None: ...


@runtime_checkable
class KnowledgeBase(Protocol):
    def cards(self) -> list[SourceCard]: ...

    def search(self, query: str, lang: Lang = "de", k: int = 4) -> list[SourceCard]: ...


@runtime_checkable
class Clock(Protocol):
    def now(self) -> datetime: ...


@runtime_checkable
class HandoverSink(Protocol):
    async def submit(self, handover: Handover) -> None: ...


@runtime_checkable
class TraceSink(Protocol):
    def write(self, record: dict[str, Any]) -> None: ...


@dataclass
class Deps:
    llm: LLM
    profiles: ProfileProvider
    knowledge: KnowledgeBase
    clock: Clock
    handover: HandoverSink
    trace: TraceSink


@runtime_checkable
class Session(Protocol):
    async def feed(self, event: Any) -> None: ...

    def events(self) -> AsyncIterator[Any]: ...

    async def close(self) -> None: ...


class SessionFactory(Protocol):
    def __call__(self, config: SessionConfig, deps: Deps) -> Session: ...
