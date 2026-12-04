"""JSONL trace sink. Implements `css_contract.TraceSink`.

Defence in depth: values that look like an AHV number, an IBAN or a long digit run are masked before
writing, even though the harness must never put personal data into traces.
"""

from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path
from typing import Any

_MASKS = [
    re.compile(r"\b756[\s.\-]?\d{4}[\s.\-]?\d{4}[\s.\-]?\d{2}\b"),  # AHV / AVS
    re.compile(r"\bCH\d{2}(?:\s?[0-9A-Z]{4}){4}\s?[0-9A-Z]\b", re.I),  # Swiss IBAN
    re.compile(r"\b\d{9,}\b"),  # long digit runs (insured-person numbers)
]


def mask(value: Any) -> Any:
    if isinstance(value, str):
        for rx in _MASKS:
            value = rx.sub("[redacted]", value)
        return value
    if isinstance(value, dict):
        return {k: mask(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [mask(v) for v in value]
    return value


class JsonlTrace:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def write(self, record: dict[str, Any]) -> None:
        line = json.dumps({"ts": round(time.time(), 3), **mask(record)}, ensure_ascii=False, default=str)
        with self._lock, self.path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
