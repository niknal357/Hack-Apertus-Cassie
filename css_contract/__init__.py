"""Shared contract between css_harness and harness_lab. Owned by the router; see CONTRACT.md."""

__version__ = "0.1.2"

from .deps import (  # noqa: E402
    LLM, Clock, Deps, HandoverSink, KnowledgeBase, Profile, ProfileProvider, Session, SessionConfig,
    SessionFactory, SourceCard, TraceSink,
)
from .events import (  # noqa: E402
    Cancel, Card, Clarify, Handover, InEvent, OutEvent, Playback, Say, SessionEnd, SessionStart, Status,
    Trace, Transcript, TurnDone, UiEvent, from_dict, to_dict,
)

__all__ = [
    "__version__", "LLM", "Clock", "Deps", "HandoverSink", "KnowledgeBase", "Profile", "ProfileProvider",
    "Session", "SessionConfig", "SessionFactory", "SourceCard", "TraceSink",
    "Cancel", "Card", "Clarify", "Handover", "InEvent", "OutEvent", "Playback", "Say", "SessionEnd",
    "SessionStart", "Status", "Trace", "Transcript", "TurnDone", "UiEvent", "from_dict", "to_dict",
]
