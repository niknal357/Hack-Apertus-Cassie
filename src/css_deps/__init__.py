"""Real implementations of the `css_contract.Deps` interfaces (LLM gateway, knowledge, profiles, clock, trace),
plus the session-store hook (`sessions.py`, not wired yet)."""

from __future__ import annotations

from pathlib import Path

from css_contract import Deps, Handover

from .clock import SystemClock
from .knowledge import JsonKnowledgeBase
from .llm import GatewayLLM, LLMError, LocalRateLimiter, RateLimiter, default_gateways
from .profiles import JsonProfileStore
from .sessions import MemorySessionStore, SessionStore
from .trace import JsonlTrace


class LogHandoverSink:
    """Placeholder advisor queue: appends handovers to the trace."""

    def __init__(self, trace: JsonlTrace):
        self.trace = trace

    async def submit(self, handover: Handover) -> None:
        self.trace.write({"stage": "handover", "reason": handover.reason, "summary": handover.summary,
                          "turn_id": handover.turn_id})


def build_deps(trace_path: str | Path = "runs/trace.jsonl") -> Deps:
    trace = JsonlTrace(trace_path)
    return Deps(llm=GatewayLLM(), profiles=JsonProfileStore(), knowledge=JsonKnowledgeBase(), clock=SystemClock(),
                handover=LogHandoverSink(trace), trace=trace)


__all__ = ["GatewayLLM", "LLMError", "default_gateways", "RateLimiter", "LocalRateLimiter", "JsonKnowledgeBase",
           "JsonProfileStore", "SystemClock", "JsonlTrace", "LogHandoverSink", "MemorySessionStore", "SessionStore",
           "build_deps"]
