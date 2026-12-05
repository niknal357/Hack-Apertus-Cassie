"""Per-call state storage: the hook for keeping css_harness State outside the process.

Not wired anywhere yet. Today each call's State lives in the pipeline process that holds the WebSocket.
When several replicas run behind Azure, a `SessionStore` backed by Redis (Azure Cache for Redis) can
implement the same three methods, so a call can resume on another replica. `MemorySessionStore` is the
in-process default with TTL and least-recently-used eviction.

Methods are async so a network store fits without changing callers. States are copied on put and get,
as a networked store would serialise them.
"""

from __future__ import annotations

import copy
import time
from collections import OrderedDict
from collections.abc import Callable
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class SessionStore(Protocol):
    async def get(self, call_id: str) -> dict[str, Any] | None:
        """The state saved for `call_id`, or None if there is none or it expired."""

    async def put(self, call_id: str, state: dict[str, Any], ttl_s: float | None = None) -> None:
        """Save `state`; it expires `ttl_s` seconds later (None: the store's default)."""

    async def delete(self, call_id: str) -> None:
        """Forget `call_id` (no error if unknown)."""


class MemorySessionStore:
    """In-process store. Expired entries are removed on access; above `max_entries` the least recently used
    entry is evicted."""

    def __init__(self, max_entries: int = 10000, ttl_s: float = 1800.0,
                 clock: Callable[[], float] = time.monotonic):
        self.max_entries = max(1, max_entries)
        self.ttl_s = ttl_s
        self._clock = clock
        self._data: OrderedDict[str, tuple[float, dict[str, Any]]] = OrderedDict()

    def __len__(self) -> int:
        self._purge()
        return len(self._data)

    async def get(self, call_id: str) -> dict[str, Any] | None:
        hit = self._data.get(call_id)
        if hit is None:
            return None
        if hit[0] <= self._clock():
            del self._data[call_id]
            return None
        self._data.move_to_end(call_id)
        return copy.deepcopy(hit[1])

    async def put(self, call_id: str, state: dict[str, Any], ttl_s: float | None = None) -> None:
        expires = self._clock() + (self.ttl_s if ttl_s is None else ttl_s)
        self._data[call_id] = (expires, copy.deepcopy(state))
        self._data.move_to_end(call_id)
        self._purge()
        while len(self._data) > self.max_entries:
            self._data.popitem(last=False)

    async def delete(self, call_id: str) -> None:
        self._data.pop(call_id, None)

    def _purge(self) -> None:
        now = self._clock()
        for k in [k for k, (exp, _) in self._data.items() if exp <= now]:
            del self._data[k]
