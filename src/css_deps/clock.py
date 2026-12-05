"""System clock in Europe/Zurich. Implements `css_contract.Clock`."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

ZURICH = ZoneInfo("Europe/Zurich")


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(ZURICH)
