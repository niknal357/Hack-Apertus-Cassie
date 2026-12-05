"""Lab clocks: frozen (default 2026-12-04 10:00 Europe/Zurich) and scripted (a list of times per call/turn)."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

ZURICH = ZoneInfo("Europe/Zurich")
DEFAULT_NOW = "2026-12-04T10:00:00"


def parse(ts: str) -> datetime:
    d = datetime.fromisoformat(ts)
    return d if d.tzinfo else d.replace(tzinfo=ZURICH)


class FrozenClock:
    def __init__(self, ts: str = DEFAULT_NOW):
        self._now = parse(ts)

    def now(self) -> datetime:
        return self._now

    def set(self, ts: str) -> None:
        """The runner moves time between turns for scripted deadline cases."""
        self._now = parse(ts)
