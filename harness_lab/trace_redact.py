"""Redaction for what the lab writes to disk: LLM prompts are kept (they are the evidence for rule 3),
but identifiers are masked so a leak is reported without being stored again."""

from __future__ import annotations

from typing import Any

from css_deps.trace import mask


def redact_calls(calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [mask(dict(c)) for c in calls]
