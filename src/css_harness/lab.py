"""Adapter for the persona lab (persona_lab/README.md): its JSON events in, sentences and visuals out.

    from css_harness.lab import run
    async for event in run(lab_events):          # lab_events: an async iterator of dicts (start, user_turn, end)
        ...

Text goes in where the speech recogniser's output would, and comes out as Standard German sentences before the dialect
translator. The lab drives time: a bot turn is produced in full, the lab plays it back at its own speed and reports with
`overlap` how far the caller heard it.

Also a command-line chat for a quick look, with the real gateway:

    uv run python -m css_harness.lab "Was ist eine Franchise?" "Rechnung 1000, Franchise 300, was zahle ich?"
    uv run python -m css_harness.lab --profile lea --now 2026-12-05T10:00:00+01:00 "Wie viel Franchise ist noch offen?"
"""

from __future__ import annotations

import asyncio
import json
import sys
import time
from collections.abc import AsyncIterator
from datetime import datetime, timedelta
from typing import Any

from css_contract import (
    Cancel, Card, Deps, Handover, Playback, Profile, Say, SessionConfig, SessionEnd, SessionStart, Transcript,
    TurnDone,
)

from . import texts
from .session import HarnessSession

CARD_NAMES = {"cost_split": "cost_breakdown", "calc_steps": "steps", "sources": "source", "compare": "level_table",
              "key_facts": "glossary", "deadline": "other", "profile": "other", "contact": "contact"}
_PREFS: dict[str, dict] = {}  # learning preferences per user id, kept across sessions of one process


class _Clock:
    """The lab's `now`, moving on with real time."""

    def __init__(self, now: str | None):
        self.start = datetime.fromisoformat(now) if now else datetime.now().astimezone()
        self.t0 = time.monotonic()

    def now(self) -> datetime:
        return self.start + timedelta(seconds=time.monotonic() - self.t0)


class _Profiles:
    """Any synthetic profile the lab passes, by user id."""

    def __init__(self) -> None:
        self.by_id: dict[str, Profile] = {}

    def add(self, user_id: str, p: dict) -> None:
        prefs = {**(p.get("learning_profile") or {}), **_PREFS.get(user_id, {})}
        self.by_id[user_id] = Profile(
            token=user_id, display_name="", year=int(p.get("year", 2026)), franchise=int(p.get("franchise", 300)),
            franchise_used=float(p.get("franchise_used", 0)), copay_used=float(p.get("copay_used", 0)),
            copay_cap=int(p.get("copay_cap", 350 if p.get("is_child") else 700)), model=str(p.get("model", "standard")),
            is_child=bool(p.get("is_child", False)), preferences=prefs)

    async def get(self, token: str) -> Profile | None:
        return self.by_id.get(token)

    async def save_preferences(self, token: str, prefs: dict) -> None:
        _PREFS[token] = dict(prefs)


class _Null:
    def write(self, record: dict) -> None:
        pass

    async def submit(self, handover: Any) -> None:
        pass


def lab_deps(now: str | None = None, llm: Any = None) -> Deps:
    if llm is None:
        from css_deps import GatewayLLM  # noqa: PLC0415
        llm = GatewayLLM()
    null = _Null()
    return Deps(llm=llm, profiles=_Profiles(), knowledge=None, clock=_Clock(now), handover=null, trace=null)  # type: ignore[arg-type]


async def run(events: AsyncIterator[dict], *, llm: Any = None, options: dict | None = None) -> AsyncIterator[dict]:
    """One conversation. Yields `sentence`, `visual` and `turn_end` events; after `end`, one `session_end`."""
    session: HarnessSession | None = None
    out: AsyncIterator[Any] | None = None
    ids: dict[str, int] = {}  # the lab's turn ids -> ours
    async for ev in events:
        kind = ev.get("type")
        if kind == "start":
            deps = lab_deps(ev.get("now"), llm)
            user = ev.get("user") or {}
            if user.get("profile"):
                deps.profiles.add(user["user_id"], user["profile"])  # type: ignore[attr-defined]
            lang = texts.lang_of(ev.get("lang") or "de")
            session = HarnessSession(SessionConfig(lang=lang, options=dict(options or {})), deps)  # type: ignore[arg-type]
            out = session.events()
            await session.feed(SessionStart(ev.get("session_id", "lab"), lang=lang, consent=bool(ev.get("consent", True)),  # type: ignore[arg-type]
                                            profile_token=user.get("user_id") if user.get("profile") else None))
        elif kind == "user_turn" and session is not None and out is not None:
            n = len(ids) + 1
            ids[ev["turn_id"]] = n
            t0 = time.monotonic()
            over = ev.get("overlap")
            for turn in list(session.turns.values()):  # tell the harness what the caller heard so far
                cut = over is not None and f"b{turn.id}" == over.get("bot_turn_id")
                for s in turn.says:
                    if s.status in ("finished", "interrupted", "cancelled"):
                        continue
                    if not cut or s.seq < over["heard_seq"]:
                        await session.feed(Playback(turn.id, s.seq, "finished"))
                    elif s.seq == over["heard_seq"]:
                        await session.feed(Playback(turn.id, s.seq, "progress", s.text[: int(over.get("heard_chars", 0))]))
            await session.feed(Transcript(n, 0, "final", ev.get("text", "")))
            seq = -1
            async for o in out:
                ms = round((time.monotonic() - t0) * 1000)
                if isinstance(o, Say):
                    seq = o.seq
                    yield {"type": "sentence", "turn_id": f"b{o.turn_id}", "seq": o.seq, "text": o.text,
                           "kind": session.turns[o.turn_id].says[o.seq].kind, "sources": list(o.source_ids), "t_ms": ms}
                elif isinstance(o, Card):
                    yield {"type": "visual", "turn_id": f"b{o.turn_id}", "with_seq": max(seq, 0),
                           "card": CARD_NAMES.get(o.kind, "other"), "title": o.data.get("title", o.kind), "data": o.data,
                           "alt_text": ""}
                elif isinstance(o, Handover):
                    yield {"type": "visual", "turn_id": f"b{o.turn_id}", "with_seq": max(seq, 0), "card": "handover",
                           "title": texts.HANDOVER_TITLE[o.reason][session.turns[o.turn_id].lang],
                           "data": {"reason": o.reason}, "alt_text": o.summary}
                elif isinstance(o, Cancel) and o.turn_id != n:
                    old = session.turns[o.turn_id]
                    yield {"type": "turn_end", "turn_id": f"b{o.turn_id}", "t_ms": ms,
                           "status": "interrupted" if any(s.status == "finished" or s.heard for s in old.says) else "superseded"}
                elif isinstance(o, TurnDone) and o.turn_id == n:
                    end = {"type": "turn_end", "turn_id": f"b{n}", "status": "done", "t_ms": ms,
                           "behaviour": o.behaviour, "learning_profile": dict(session.prefs), "timings": dict(o.timings),
                           "checks": {k: v for k, v in o.checks.items() if k != "completed"}}
                    if o.checks.get("backchannel"):
                        end["backchannel"] = True  # the earlier bot turn goes on
                    yield end
                    break
        elif kind == "end" and session is not None:
            await session.feed(SessionEnd("hangup"))
            await session.close()
            yield {"type": "session_end", "learning_profile": dict(session.prefs)}
            session = None
    if session is not None:
        await session.close()


async def _cli(argv: list[str]) -> None:
    from css_deps import JsonProfileStore  # noqa: PLC0415
    now = profile = None
    while argv and argv[0].startswith("--"):
        flag, value, argv = argv[0], argv[1], argv[2:]
        now, profile = (value, profile) if flag == "--now" else (now, value)
    user = None
    if profile:
        p = await JsonProfileStore().get(profile)
        assert p is not None, f"no profile {profile}"
        user = {"user_id": profile, "profile": {k: getattr(p, k) for k in ("year", "franchise", "franchise_used", "copay_used", "copay_cap", "model", "is_child")}}

    async def script() -> AsyncIterator[dict]:
        yield {"type": "start", "session_id": "cli", "now": now, "user": user}
        for i, text in enumerate(argv):
            print(f"\n> {text}")
            yield {"type": "user_turn", "turn_id": f"u{i}", "text": text}
        yield {"type": "end"}

    async for ev in run(script()):
        if ev["type"] == "sentence":
            print(f"  {ev['t_ms']:>5} ms  [{ev['kind']}] {ev['text']}  {ev['sources'] or ''}")
        elif ev["type"] == "visual":
            print(f"            ({ev['card']}) {json.dumps(ev['data'], ensure_ascii=False)[:160]}")
        else:
            print(f"            -- {ev['type']} {ev.get('status', '')} {ev.get('behaviour', '')} {ev.get('checks', '')} {ev.get('timings', '')} {ev.get('learning_profile', '')}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    asyncio.run(_cli(sys.argv[1:]))
