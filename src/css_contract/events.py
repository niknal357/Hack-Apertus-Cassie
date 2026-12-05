"""Event types exchanged between the harness and the test lab. See CONTRACT.md."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
from typing import Any, Literal

Lang = Literal["de", "fr", "en", "it"]

# ---------------------------------------------------------------- input (lab -> harness)


@dataclass(frozen=True)
class SessionStart:
    session_id: str
    lang: Lang = "de"
    dialect: str | None = None
    profile_token: str | None = None
    consent: bool = False  # to keep the learning profile across calls: asked separately, off until the caller says yes
    type: Literal["session_start"] = "session_start"


@dataclass(frozen=True)
class Transcript:
    turn_id: int
    seq: int
    kind: Literal["partial", "stable", "final"]
    text: str  # full text of the turn so far, not a delta
    lang: Lang = "de"
    lang_prob: float = 1.0
    audio_ms: int = 0
    endpoint_ms: int = 0  # silence that ended the utterance (final only)
    type: Literal["transcript"] = "transcript"


@dataclass(frozen=True)
class Playback:
    turn_id: int
    say_seq: int
    kind: Literal["started", "progress", "finished", "interrupted"]
    heard_text: str = ""
    t_ms: int = 0
    type: Literal["playback"] = "playback"


@dataclass(frozen=True)
class UiEvent:
    action: Literal["card_tap", "consent", "login", "logout", "handover_request", "detail_level", "repeat"]
    payload: dict[str, Any] = field(default_factory=dict)
    turn_id: int | None = None  # set by the host for repeat / card_tap / handover_request (v0.1.3)
    type: Literal["ui"] = "ui"


@dataclass(frozen=True)
class SessionEnd:
    reason: str = "hangup"
    type: Literal["session_end"] = "session_end"


InEvent = SessionStart | Transcript | Playback | UiEvent | SessionEnd

# ---------------------------------------------------------------- output (harness -> lab)


@dataclass(frozen=True)
class Status:
    turn_id: int
    state: Literal["listening", "thinking", "speaking", "idle"]
    # v0.1.4, set on a second Status(thinking) as soon as the turn's plan is known (before any Say):
    # keyword-only, so positional callers of v0.1.3 (turn_id, state, type) keep working
    behaviour: str = field(default="", kw_only=True)  # answer / calculate / clarify / factors / handover / fixed
    route: str = field(default="", kw_only=True)      # finer branch, e.g. "calc", "explain.topics", "medical"
    filler: str = field(default="", kw_only=True)     # filler kind for the voice layer: ack / think / calc / handover / none
    type: Literal["status"] = "status"


@dataclass(frozen=True)
class Say:
    turn_id: int
    seq: int
    text: str
    lang: Lang = "de"
    numbers: tuple[str, ...] = ()
    source_ids: tuple[str, ...] = ()
    fixed: bool = False
    layer: Literal["fast", "deep"] = "deep"
    last: bool = False
    type: Literal["say"] = "say"


@dataclass(frozen=True)
class Cancel:
    turn_id: int
    from_seq: int
    # v0.1.4: why. "" = barge-in (the caller took the turn). "late_guard" = a late safety label cut the answer;
    # the same turn then continues with handover Says (seq >= from_seq) that must be played.
    reason: str = field(default="", kw_only=True)  # keyword-only: v0.1.3 positional callers keep working
    type: Literal["cancel"] = "cancel"


@dataclass(frozen=True)
class Card:
    turn_id: int
    kind: Literal["cost_split", "calc_steps", "sources", "deadline", "compare", "profile", "key_facts", "contact"]
    data: dict[str, Any] = field(default_factory=dict)
    type: Literal["card"] = "card"


@dataclass(frozen=True)
class Clarify:
    turn_id: int
    missing: tuple[str, ...] = ()
    type: Literal["clarify"] = "clarify"


@dataclass(frozen=True)
class Handover:
    turn_id: int
    reason: Literal["medical", "emergency", "account", "out_of_scope", "disagreement", "no_source", "user_request"]
    summary: str = ""
    needs_consent: bool = True
    type: Literal["handover"] = "handover"


@dataclass(frozen=True)
class TurnDone:
    turn_id: int
    behaviour: Literal["answer", "calculate", "clarify", "factors", "handover", "fixed"]
    checks: dict[str, bool] = field(default_factory=dict)
    timings: dict[str, float] = field(default_factory=dict)
    type: Literal["turn_done"] = "turn_done"


@dataclass(frozen=True)
class Trace:
    turn_id: int
    stage: str
    data: dict[str, Any] = field(default_factory=dict)
    type: Literal["trace"] = "trace"


OutEvent = Status | Say | Cancel | Card | Clarify | Handover | TurnDone | Trace

# ---------------------------------------------------------------- JSON helpers

_TYPES: dict[str, type] = {
    c.__dataclass_fields__["type"].default: c  # type: ignore[attr-defined]
    for c in (SessionStart, Transcript, Playback, UiEvent, SessionEnd,
              Status, Say, Cancel, Card, Clarify, Handover, TurnDone, Trace)
}


def to_dict(event: Any) -> dict[str, Any]:
    return asdict(event)


def from_dict(data: dict[str, Any]) -> Any:
    cls = _TYPES[data["type"]]
    names = {f.name for f in fields(cls)}
    kwargs = {k: (tuple(v) if isinstance(v, list) else v) for k, v in data.items() if k in names}
    return cls(**kwargs)
