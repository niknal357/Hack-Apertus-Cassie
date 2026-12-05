"""Turn controller. Routes every input event, runs the listening track on stable partial
transcripts, answers after `final`, and handles barge-in.

- `feed` never waits for a model: it only updates state and starts or cancels tasks.
- Nothing is spoken before `final` (contract rule 1).
- Early work is tagged with the text it was based on. At `final` the same text reuses it.
- A barge-in cancels the running turn, emits `Cancel` for what was not played, and keeps the
  unheard sentences in the conversation state.
"""

from __future__ import annotations

import asyncio
import logging
import re
import time
from collections import deque
from collections.abc import AsyncIterator
from dataclasses import dataclass, field, replace
from typing import Any

from css_contract import (
    Cancel, Card, Clarify, Deps, Handover, Playback, Say, SessionConfig, SessionEnd, SessionStart, Status, Trace,
    Transcript, TurnDone, UiEvent,
)

from . import checker, guards, plan as planner, reader, sanitize, texts, writer
from .state import Sentence, Spoken, State, TurnRecord

_END = object()
log = logging.getLogger("css_harness")
MAX_TURNS = 20   # finished turns kept in memory (the open ones are always kept)
MAX_OUT = 512    # output events waiting for the reader of events()
_FILLER = re.compile(r"(?:\s+(?:bitte|danke|merci|please|gell|oder|ja|hein|s'il vous plaît))+$", re.I)

DEFAULTS: dict[str, Any] = {
    "route_deep": "deep",      # 70B: reads the question, writes explanations
    "speculate": True,         # read the question early, when the caller pauses
    "speculate_min_words": 6,
    "speculate_pause_ms": 250, # no new transcript for this long = a pause worth reading at
    "speculate_gap_s": 1.2,    # at least this long between two early reads
    "max_speculations": 4,     # early reads per turn
    "ack": True,               # False = never say the Standard German "Einen Moment bitte." (the voice layer
                               # plays dialect fillers; it picks the kind from Status.filler)
    "ack_ms": 700,             # say a fact-free "one moment" if nothing is ready by then (0 = never)
    "reader_timeout_s": 8.0,
    "writer_timeout_s": 12.0,
    "turn_budget_s": 15.0,     # one deadline over reader + guard + writer of a turn; then a fixed handover
    "writer": True,            # let the 70B write explanations no prepared sentence covers
    "stream_writer": True,     # speak each written sentence as soon as it passes its checks (False = collect all first)
    "gate": True,              # grounding check before a written answer
    "reader": True,            # False = rules only, no model call
    "guard_call": True,        # separate medical/emergency label call(s), parallel to the reader (False = rules only)
    # Which model labels the turn medical / emergency (see _labels):
    #  "70b":  the 70B label, awaited before anything is said (the original behaviour);
    #  "8b":   only niknal's few-shot 8B label (fs8b, 0.14 / 0.26 s median / p90);
    #  "both": 8B and 70B in parallel. The answer is released once reader + regex + 8B are done; a 70B label
    #          that arrives later and adds EMERGENCY / MEDICAL / MIXED cancels the rest of the answer
    #          (Cancel(reason="late_guard")) and hands over as the 70B label alone would have. TurnDone waits
    #          for the 70B verdict. Without an 8B route on deps.llm ("has_route"), "8b" and "both" run as "70b".
    "guard": "both",
    "route_fast": "fast",            # deps.llm route of the 8B
    "guard_fast_threshold": 0.1,     # fs8b flags at P(non-OK) >= 0.1 (first-token logprobs), as in guard_REPORT.md
    "guard_fast_timeout_s": 2.0,     # 8B label later than this counts as missing: then the 70B label is awaited
    "ask_used": "assume",      # own bill, amount already used unknown: "assume" nothing used and say so, or "ask"
    "words_per_second": 2.6,   # playback estimate, only when the player sends no Playback events
    "warm": True,              # at SessionStart: deps.llm.warm(routes) and acquire_keepalive(), if deps.llm has them
}


class _OutQueue(asyncio.Queue):
    """The output queue. Unbounded for asyncio, so `put_nowait` never blocks or raises; the session keeps it at
    MAX_OUT itself (HarnessSession._emit) and uses `drop_oldest` to make room."""

    def drop_oldest(self, kinds: tuple[type, ...]) -> bool:
        for i, ev in enumerate(self._queue):  # type: ignore[attr-defined]  # the deque of asyncio.Queue
            if isinstance(ev, kinds):
                del self._queue[i]  # type: ignore[attr-defined]
                return True
        return False


@dataclass
class Turn:
    turn_id: int
    record: TurnRecord
    raw: str = ""  # longest transcript text seen so far
    lang_tag: tuple[str, float] = ("", 0.0)  # the STT's language label of the latest transcript
    clean: sanitize.Clean | None = None
    final: bool = False
    task: asyncio.Task | None = None
    spec: asyncio.Task | None = None
    spec_key: str = ""
    spec_count: int = 0
    spec_at: float = 0.0
    pause: asyncio.Task | None = None
    next_seq: int = 0
    t_final: float = 0.0
    t_first_say: float | None = None
    t_first_deep: float | None = None
    llm_calls: int = 0
    llm_errors: int = 0
    behaviour: str = "answer"
    checks: dict[str, bool] = field(default_factory=dict)
    timings: dict[str, float] = field(default_factory=dict)
    interrupts: int | None = None  # the turn this one may be barging into
    barged: bool = False
    ui: bool = False  # caused by a tap, not by speech
    said_last: bool = False
    ack: asyncio.Task | None = None  # the pending "one moment" timer, cancelled by the first real sentence
    late: tuple[str, asyncio.Task] | None = None  # (text key, pending 70B guard call) after an 8B release
    watch: asyncio.Task | None = None  # waits for that 70B verdict and can take the turn over (_watch_late)
    undo: dict[str, Any] | None = None  # the state before this turn's commit, while that verdict is pending
    pending: tuple | None = None  # what _watch_late was started with, so a barge-in can read a verdict that is in
    takeover: tuple[Any, asyncio.Task | None] | None = None  # (handover plan, cut answer task): 70B verdict known,
    #                                                          the handover not spoken yet. A barge-in leaves it alone.
    deadline: float = 0.0  # monotonic time at which the turn budget ends (0 = no budget: UI turns)
    seen: dict[str, dict[str, str]] = field(default_factory=dict)  # text key -> guard labels that arrived ("70b", "8b")


class HarnessSession:
    def __init__(self, config: SessionConfig, deps: Deps):
        self.config = config
        self.deps = deps
        self.opt = {**DEFAULTS, **(config.options or {})}
        self.state = State(lang=texts.lang_of(config.lang), detail=config.detail_level or "normal")
        self.sources = checker.Sources(deps.knowledge)
        self._out: _OutQueue = _OutQueue()
        self._out_dropped = 0  # Trace / Status events dropped because nobody read the queue
        self._turns: dict[int, Turn] = {}
        self._gone: deque[int] = deque(maxlen=64)  # ids of turns dropped from memory: a late event must not reopen them
        self._last_turn_id = 0
        self._tasks: set[asyncio.Task] = set()
        self._profile_task: asyncio.Task | None = None
        self._profile_gen = 0  # a login or logout makes every older profile load void
        self._ui_person = False  # "talk to a person" tapped while a turn was open
        self._merged: list[Turn] = []  # UI turns waiting for the turn they were merged into
        self._playback_seen = False
        self._llm_down_until = 0.0
        self._closed = False
        self._close_task: asyncio.Future | None = None  # close() scheduled because the output queue overflowed
        self._session_id = ""
        self._guard_note = ""  # why the guard mode fell back, logged once per session
        self._keepalive_held = False

    # ------------------------------------------------------------------ contract surface

    async def feed(self, event: Any) -> None:
        if self._closed:
            return
        if isinstance(event, Transcript):
            self._on_transcript(event)
        elif isinstance(event, Playback):
            self._on_playback(event)
        elif isinstance(event, UiEvent):
            self._on_ui(event)
        elif isinstance(event, SessionStart):
            self._on_start(event)
        elif isinstance(event, SessionEnd):
            await self.close()

    async def events(self) -> AsyncIterator[Any]:
        while True:
            ev = await self._out.get()
            if ev is _END:
                return
            yield ev

    async def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self._keepalive_held:
            self._keepalive_held = False
            try:
                self.deps.llm.release_keepalive()  # type: ignore[attr-defined]
            except Exception:
                pass
        tasks = [t for t in self._tasks if not t.done()]
        for t in tasks:
            t.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        for turn in list(self._turns.values()):
            if turn.final and not turn.record.done and not turn.record.cancelled:
                self._turn_done(turn, completed=False)
        self._out.put_nowait(_END)

    # ------------------------------------------------------------------ small helpers

    def _emit(self, ev: Any) -> None:
        """Never blocks. A full queue means nobody reads events(): debug records go first (Trace, then Status).
        Say, Cancel, Card, Clarify, Handover and TurnDone are never dropped; if only those are left, the reader
        is gone and the session closes, so the queue stops growing."""
        q = self._out
        if q.qsize() >= MAX_OUT:
            if isinstance(ev, Trace):
                self._out_dropped += 1
                return
            if q.drop_oldest((Trace,)) or q.drop_oldest((Status,)):
                self._out_dropped += 1
            elif isinstance(ev, Status):
                self._out_dropped += 1
                return
            elif not self._closed and self._close_task is None:
                log.warning("output queue full (%d events unread): closing the session", q.qsize())
                self._close_task = asyncio.ensure_future(self.close())  # not in _tasks: close() cancels those
        q.put_nowait(ev)

    def _trace(self, turn_id: int, stage: str, **data: Any) -> None:
        """Structured values only. Never the caller's words."""
        self._emit(Trace(turn_id, stage, data))
        try:
            self.deps.trace.write({"session_id": self._session_id, "turn_id": turn_id, "stage": stage, **data})
        except Exception:
            pass

    def _spawn(self, coro: Any) -> asyncio.Task:
        task = asyncio.ensure_future(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return task

    def _now(self) -> Any:
        try:
            return self.deps.clock.now()
        except Exception:
            from datetime import datetime
            return datetime.now()

    # ------------------------------------------------------------------ session and UI events

    def _on_start(self, ev: SessionStart) -> None:
        self._session_id = ev.session_id
        if self.opt["warm"]:
            self._warm()
        self.state.lang = texts.lang_of(ev.lang) if ev.lang in texts.LANGS else self.state.lang
        self.state.consent = ev.consent
        if ev.profile_token:
            self._load_profile(ev.profile_token)

    def _warm(self) -> None:
        """Warm the gateway without waiting: one tiny request per model this session will use, then keep the
        connection alive while the session is open. Optional methods on deps.llm (css_deps.GatewayLLM has them);
        an LLM without them is left alone."""
        llm = self.deps.llm
        warm = getattr(llm, "warm", None)
        if callable(warm):
            routes = [self.opt["route_deep"]]
            if self._guard_mode() in ("8b", "both"):
                routes.append(self.opt["route_fast"])

            async def go() -> None:
                try:
                    res = await warm(routes)
                    # trace sink only: no Trace event before the first turn
                    self.deps.trace.write({"session_id": self._session_id, "stage": "warm", **(res or {})})
                except Exception:
                    pass
            self._spawn(go())
        acquire = getattr(llm, "acquire_keepalive", None)
        if callable(acquire) and not self._keepalive_held:
            try:
                acquire()
                self._keepalive_held = True
            except Exception:
                pass

    def _load_profile(self, token: str) -> None:
        self._profile_gen += 1
        gen = self._profile_gen

        async def load() -> None:
            try:
                p = await asyncio.wait_for(self.deps.profiles.get(token), 3.0)
            except Exception:
                p = None
            if gen != self._profile_gen:
                return  # logged out, or another login, in the meantime
            self.state.profile = p
            if p is not None:
                level = (p.preferences or {}).get("detail_level")
                if level in ("simple", "normal", "fast"):
                    self.state.detail = level
            self._trace(self._last_turn_id, "profile", loaded=p is not None)
        self._profile_task = self._spawn(load())

    def _on_ui(self, ev: UiEvent) -> None:
        p = ev.payload or {}
        if ev.action == "detail_level":
            if p.get("level") in ("simple", "normal", "fast"):
                self.state.detail = p["level"]
        elif ev.action == "consent":
            self.state.consent = bool(p.get("granted", p.get("consent", True)))
        elif ev.action == "login":
            token = p.get("profile_token") or p.get("token")
            if token:
                self._load_profile(str(token))
        elif ev.action == "logout":
            self._profile_gen += 1
            if self._profile_task is not None and not self._profile_task.done():
                self._profile_task.cancel()
            self.state.profile = None
        elif ev.action in ("handover_request", "repeat", "card_tap"):
            self._ui_turn(ev, p)

    def _ui_turn(self, ev: UiEvent, p: dict) -> None:
        """A tap that asks for speech is a turn of its own (contract v0.1.3, clarification 11)."""
        tid = getattr(ev, "turn_id", None)
        if tid is None or tid in self._turns or tid in self._gone:
            self._trace(self._last_turn_id, "ui_ignored", action=ev.action)  # never attach to another turn
            return
        open_turn = any(not t.record.done and t not in self._merged for t in self._turns.values())
        turn = Turn(tid, TurnRecord(tid), final=True, t_final=time.monotonic(), ui=True)
        self._turns[tid] = turn
        self.state.turns.append(turn.record)
        self._last_turn_id = tid
        self._emit(Status(tid, "thinking"))
        lang = self.state.lang
        if open_turn:
            turn.behaviour = "fixed"
            if ev.action == "handover_request":
                self._ui_person = True  # joins the open turn's answer
                turn.checks = {"merged": True}
                self._merged.append(turn)  # ends right after the turn it joined
                return
            turn.checks = {"dropped": True}
            self._turn_done(turn, completed=True)
            return
        r: reader.Reading | None = None
        if ev.action == "handover_request":
            pl = planner._handover(planner._fixed("handover_person", lang), "user_request", "ui.person")
        elif ev.action == "repeat":
            r = reader.Reading(lang=lang, intent="repeat", source="rules")
            pl = planner.make_plan(r, self.state, self._ctx("", lang, False))
        elif p.get("card_kind") == "deadline":
            pl = planner._deadline(self._ctx("", lang, False))
        else:
            topic = {"franchise_open": "deductible", "franchise_part": "deductible", "franchise": "deductible",
                     "copay": "copayment", "copay_cap": "cap", "hospital": "hospital", "patient": "order",
                     "insurer": "order", "year": "year"}.get(str(p.get("field")), "order")
            r = reader.Reading(lang=lang, intent="explain", topics=(topic,), source="rules")
            pl = planner.make_plan(r, self.state, self._ctx("", lang, False))

        async def go() -> None:
            plan = pl
            try:
                if plan.writer is not None and r is not None:
                    plan = await self._write_plan(turn, plan, r, lang)
                await self._speak_plan(turn, plan, lang)
            except asyncio.CancelledError:
                raise
            except Exception as e:
                self._trace(tid, "error", kind=type(e).__name__)
                if not turn.record.done:
                    turn.behaviour, turn.checks = "fixed", {"internal_error": False}
                    self._turn_done(turn, completed=True)
        turn.task = self._spawn(go())

    # ------------------------------------------------------------------ playback ledger

    def _on_playback(self, ev: Playback) -> None:
        self._playback_seen = True
        turn = self._turns.get(ev.turn_id)
        if turn is None:
            return
        sp = next((s for s in turn.record.says if s.seq == ev.say_seq), None)
        if sp is None:
            if ev.kind == "interrupted":
                # the host cut the turn before this sentence existed (e.g. the caller spoke over the "mhm"
                # while the answer was still being read): cancel the turn so it neither speaks nor counts as
                # answered (contract v0.1.4, CONTRACT.md item 12)
                self._barge_in(turn)
            return
        if ev.kind in ("started", "progress"):
            if sp.status == "queued":
                sp.status = "started"
            sp.heard = ev.heard_text or sp.heard
        elif ev.kind == "finished":
            sp.status, sp.heard = "finished", sp.sentence.text
            last = self._turns.get(self._last_turn_id)
            if (turn.record.done and not turn.record.unfinished() and last is not None
                    and (last.task is None or last.task.done())):
                self._emit(Status(ev.turn_id, "idle"))
        elif ev.kind == "interrupted":
            if sp.status != "cancelled":
                sp.status = "interrupted"
            sp.heard = ev.heard_text or sp.heard
            self._barge_in(turn)  # also updates what was heard if the cut happened already

    def _unfinished(self, turn: Turn) -> list[Spoken]:
        """Sentences of a turn the caller has not fully heard yet."""
        says = turn.record.unfinished()
        if self._playback_seen or not says:
            return says
        # no player feedback in this session: estimate playback from the text length
        t, now, out = 0.0, time.monotonic(), []
        for s in turn.record.says:
            t = max(t, s.emitted_at) + len(s.sentence.text.split()) / self.opt["words_per_second"] + 0.25
            if s.status == "cancelled":
                continue
            if t <= now:
                s.status, s.heard = "finished", s.sentence.text
            else:
                out.append(s)
        return out

    def _active(self, turn: Turn) -> bool:
        return (turn.task is not None and not turn.task.done()) or bool(self._unfinished(turn))

    def _barge_in(self, old: Turn) -> None:
        """The caller took the turn while `old` was thinking or speaking."""
        if old.takeover is not None or self._verdict_takes_over(old):
            # The 70B verdict that takes this turn over is known and its handover is not spoken yet: the cut
            # answer is cancelled and out of the state already, and the handover (144) is still said.
            self._trace(old.turn_id, "barge_in", late_guard=True)
            return
        running = old.task is not None and not old.task.done()
        pending = [s for s in old.record.says if s.status in ("queued", "started", "interrupted")]
        if not old.barged:
            if not running and not pending:
                return
            old.barged = True
            if running:
                assert old.task is not None
                old.task.cancel()
            self._stop_late(old)
            self._cancel_spec(old)
            if pending:
                self._emit(Cancel(old.turn_id, pending[0].seq))
            elif old.record.says and not old.said_last:
                self._emit(Cancel(old.turn_id, old.next_seq))  # cut after "one moment": nothing more will come
            old.record.cancelled = True
            if not old.record.done:
                self._turn_done(old, completed=False)
            self._trace(old.turn_id, "barge_in", cancelled_from=pending[0].seq if pending else None,
                        unheard=len(pending), was_running=running)
        # what the caller did not hear stays in the state (a late Playback(interrupted) refines it)
        unheard = [s for s in old.record.says if s.status in ("queued", "started", "interrupted", "cancelled")
                   and s.sentence.layer == "deep"]
        cut = next((s for s in unheard if s.heard), None)
        self.state.unheard = [s.sentence for s in unheard]
        self.state.heard_of_cut = cut.heard if cut else ""
        for s in old.record.says:
            if s.status in ("queued", "started"):
                s.status = "cancelled"

    # ------------------------------------------------------------------ listening track

    def _on_transcript(self, ev: Transcript) -> None:
        turn = self._turns.get(ev.turn_id)
        if turn is None:
            if ev.turn_id in self._gone:
                return  # a late transcript of a turn that ended long ago
            turn = Turn(ev.turn_id, TurnRecord(ev.turn_id))
            self._turns[ev.turn_id] = turn
            self.state.turns.append(turn.record)
            prev = next((t for t in reversed(list(self._turns.values()))
                         if t.turn_id != ev.turn_id and self._active(t)), None)
            if prev is not None:
                turn.interrupts = prev.turn_id  # also after an "mhm" turn in between
            self._last_turn_id = ev.turn_id
            self._emit(Status(ev.turn_id, "listening"))
        if turn.final:
            return
        turn.lang_tag = (ev.lang, ev.lang_prob)
        if ev.kind == "stable" and len(ev.text) < len(turn.raw) and turn.raw.startswith(ev.text.rstrip()):
            return  # a stable prefix of a partial we already have: nothing new, keep the pause timer running
        turn.raw = ev.text
        clean = sanitize.clean(ev.text, after_number=self.state.had_id)
        turn.clean = clean
        turn.record.user = clean.text
        back = guards.backchannel(clean.text)

        # barge-in: real words while the previous turn is still thinking or speaking
        if turn.interrupts is not None and clean.text and not back:
            old = self._turns.get(turn.interrupts)
            if old is not None and self._active(old):
                self._barge_in(old)
            turn.interrupts = None

        if turn.pause is not None:
            turn.pause.cancel()
            turn.pause = None
        if ev.kind != "final":
            # listening track: local work now, the model once the caller pauses on this text
            if self.opt["speculate"] and not back and len(clean.text.split()) >= self.opt["speculate_min_words"]:
                turn.pause = self._spawn(self._pause_then_speculate(turn, clean))
        else:
            turn.final = True
            turn.t_final = time.monotonic()
            if turn.interrupts is not None:
                old = self._turns.get(turn.interrupts)
                if old is not None and self._active(old) and (back or not clean.text):
                    # "mhm", "ja": the caller is listening. No Cancel, no answer.
                    turn.behaviour = "fixed"
                    turn.checks = {"backchannel": True}
                    self._cancel_spec(turn)
                    self._turn_done(turn, completed=True)
                    return
            turn.task = self._spawn(self._answer(turn, ev))

    def _key(self, text: str) -> str:
        return sanitize.norm_key(_FILLER.sub("", text))

    async def _pause_then_speculate(self, turn: Turn, clean: sanitize.Clean) -> None:
        self.sources.cards()  # warm the card list while the caller is still speaking
        await asyncio.sleep(self.opt["speculate_pause_ms"] / 1000)
        if not turn.final and turn.clean is clean:
            self._speculate(turn, clean)

    def _speculate(self, turn: Turn, clean: sanitize.Clean) -> None:
        if not self.opt["speculate"] or not self.opt["reader"] or not self.state.consent:
            return
        text = clean.text
        key = self._key(text)
        now = time.monotonic()
        if (len(text.split()) < self.opt["speculate_min_words"] or key == turn.spec_key
                or turn.spec_count >= self.opt["max_speculations"] or now < self._llm_down_until
                or now - turn.spec_at < self.opt["speculate_gap_s"]
                or guards.emergency(text) or guards.backchannel(text)):
            return
        self._cancel_spec(turn)
        turn.spec_key = key
        turn.spec_count += 1
        turn.spec_at = now
        turn.spec = self._spawn(self._read(turn, text, self.state.context()))
        self._trace(turn.turn_id, "speculate", words=len(text.split()), n=turn.spec_count)

    def _cancel_spec(self, turn: Turn) -> None:
        if turn.spec is not None and not turn.spec.done():
            turn.spec.cancel()
        turn.spec = None
        turn.spec_key = ""

    # ------------------------------------------------------------------ model calls

    async def _chat(self, turn: Turn, messages: list[dict], **opts: Any) -> str:
        turn.llm_calls += 1
        try:
            resp = await self.deps.llm.chat(self.opt["route_deep"], messages, **opts)
        except asyncio.CancelledError:
            raise
        except Exception:
            turn.llm_errors += 1
            raise
        return reader.content_of(resp)

    async def _stream(self, turn: Turn, messages: list[dict], **opts: Any) -> AsyncIterator[str]:
        turn.llm_calls += 1
        try:
            async for delta in self.deps.llm.stream(self.opt["route_deep"], messages, **opts):
                if delta:
                    yield delta
        except asyncio.CancelledError:
            raise
        except Exception:
            turn.llm_errors += 1
            raise

    def _guard_mode(self) -> str:
        """The guard mode in effect: "off", "70b", "8b" or "both" (see DEFAULTS["guard"])."""
        if not self.opt["guard_call"]:
            return "off"
        want = str(self.opt["guard"]).lower()
        if want not in ("70b", "8b", "both"):
            want = "both"
        if want == "70b":
            return want
        has_route = getattr(self.deps.llm, "has_route", None)  # optional on deps.llm (contract v0.1.4)
        try:
            ok = bool(has_route(self.opt["route_fast"])) if callable(has_route) else False
        except Exception:
            ok = False
        if ok:
            return want
        if not self._guard_note:
            self._guard_note = "no 8B route on deps.llm" if callable(has_route) else "deps.llm cannot list its routes"
            log.info("guard=%s: %s, using the 70B guard", want, self._guard_note)
            try:
                self.deps.trace.write({"session_id": self._session_id, "stage": "guard_mode", "wanted": want,
                                       "used": "70b", "why": self._guard_note})
            except Exception:
                pass
        return "70b"

    async def _guard(self, turn: Turn, text: str) -> str | None:
        """Separate medical/emergency label from the 70B, run next to the reader. None on any failure."""
        t0 = time.monotonic()
        try:
            raw = await asyncio.wait_for(
                self._chat(turn, [{"role": "user", "content": reader.GUARD_PROMPT.format(text=text)}],
                           temperature=0, max_tokens=4), self.opt["reader_timeout_s"])
            label = reader.parse_label(raw)
            if label is not None:
                turn.seen.setdefault(self._key(text), {})["70b"] = label
            return label
        except asyncio.CancelledError:
            raise
        except Exception:
            return None
        finally:
            turn.timings["guard_ms"] = round((time.monotonic() - t0) * 1000, 1)

    async def _guard_fast(self, turn: Turn, text: str) -> str | None:
        """The same few-shot label from the 8B, scored on first-token logprobs (reader.fast_label). None on failure."""
        t0 = time.monotonic()
        turn.llm_calls += 1
        try:
            resp = await asyncio.wait_for(
                self.deps.llm.chat(self.opt["route_fast"],
                                   [{"role": "user", "content": reader.GUARD_PROMPT.format(text=text)}],
                                   temperature=0, max_tokens=4, logprobs=True, top_logprobs=8),
                self.opt["guard_fast_timeout_s"])
            label = reader.fast_label(resp, self.opt["guard_fast_threshold"])
            if label is not None:
                turn.seen.setdefault(self._key(text), {})["8b"] = label
            return label
        except asyncio.CancelledError:
            raise
        except Exception:
            turn.llm_errors += 1
            return None
        finally:
            turn.timings["guard_fast_ms"] = round((time.monotonic() - t0) * 1000, 1)

    async def _labels(self, turn: Turn, text: str, g70: asyncio.Task | None,
                      g8: asyncio.Task | None) -> tuple[str | None, str]:
        """The guard label the answer is released on, and whether a model vouches for the turn:
        "safety_label" (a 70B label, or any positive label), "label_pending" (released on an 8B "OK", the 70B
        verdict is still coming) or "" (no usable label: an 8B "OK" alone is not one).
        In "both" mode a still-running 70B call is parked on the turn (`turn.late`) for _watch_late; the caller
        must then not cancel it."""
        def mark(label: str | None, deep: str | None) -> str:
            return "safety_label" if deep is not None or label in reader.POSITIVE else ""

        if g8 is None:
            deep = await g70 if g70 is not None else None
            return deep, mark(deep, deep)
        fast = await g8
        if g70 is None:
            return fast, mark(fast, None)
        if g70.done() or fast is None:  # 70B already there, or no usable 8B label: decide on the 70B as before
            deep = await g70
            label = reader.strongest(fast, deep)
            return label, mark(label, deep)
        self._park_late(turn, text, g70)
        turn.timings["released_on_8b"] = 1.0
        return fast, mark(fast, None) or "label_pending"

    def _park_late(self, turn: Turn, text: str, g70: asyncio.Task) -> None:
        old = turn.late
        if old is not None and old[1] is not g70 and not old[1].done():
            old[1].cancel()
        turn.late = (self._key(text), g70)

    def _stop_late(self, turn: Turn) -> None:
        if turn.late is not None and not turn.late[1].done():
            turn.late[1].cancel()
        turn.late = None
        if turn.watch is not None and turn.watch is not asyncio.current_task() and not turn.watch.done():
            turn.watch.cancel()

    async def _read(self, turn: Turn, text: str, context: str) -> reader.Reading:
        """Model reading with one retry, then rules only. The rule guards and guard labels are always merged in.

        After a reader failure the reader is skipped for 20 s (`_llm_down_until`); the guard calls are not: they
        run on every read. The returned flags also say what happened: "reader_failed" (failed, or skipped in
        those 20 s) and "safety_label" / "label_pending" (see _labels). _failsafe decides on them."""
        if not self.opt["reader"]:  # rules only by option: no model call at all
            return reader.merge_guards(reader.rules_reading(text, self.state.lang), text)
        said = reader.numbers_in(text) | reader.numbers_in(context)
        mode = self._guard_mode()
        g70 = self._spawn(self._guard(turn, text)) if mode in ("70b", "both") else None
        g8 = self._spawn(self._guard_fast(turn, text)) if mode in ("8b", "both") else None
        try:
            r: reader.Reading | None = None
            if time.monotonic() >= self._llm_down_until:
                for _ in range(2):
                    try:
                        raw = await asyncio.wait_for(
                            self._chat(turn, reader.build_prompt(text, context), temperature=0, max_tokens=160, stop=["}"]),
                            self.opt["reader_timeout_s"])
                        d = reader.first_json(raw + "}")  # the flat object ends at the first "}", which the stop removes
                        if d is not None:
                            r = reader.from_json(d, said)
                            break
                    except asyncio.CancelledError:
                        raise
                    except Exception:
                        pass
                if r is None:
                    self._llm_down_until = time.monotonic() + 20.0  # no reader call for a while after a failure
            failed = r is None
            if r is None:
                r = reader.rules_reading(text, self.state.lang)
            label, vouched = await self._labels(turn, text, g70, g8)
            r = reader.merge_guards(r, text, label)
            marks = (("reader_failed",) if failed else ()) + ((vouched,) if vouched else ())
            return replace(r, flags=r.flags + marks)
        finally:
            parked = turn.late[1] if turn.late is not None else None
            for g in (g70, g8):
                if g is not None and g is not parked and not g.done():
                    g.cancel()

    # ------------------------------------------------------------------ fail-safe

    @staticmethod
    def _unvouched(r: reader.Reading, text: str) -> bool:
        """What makes a turn unsafe to answer when no model label vouches for it: the caller's words hint at a
        health problem (guards.HEALTH_HINT). Without such a hint the turn keeps its rules answer (CONTRACT
        clarification 3), so a gateway outage does not send every caller to 144."""
        return guards.health_hint(text) or guards.emergency(text)

    def _failsafe(self, r: reader.Reading, text: str, watched: bool = False) -> bool:
        """True when the turn must be handed over because no usable model safety label arrived. A label that is
        still pending counts only while _watch_late waits for it (it applies the same rule when it fails)."""
        if "safety_label" in r.flags or ("label_pending" in r.flags and watched):
            return False
        return self._unvouched(r, text)

    @staticmethod
    def _failsafe_plan(lang: str) -> planner.Plan:
        """The fixed 144 sentence, then the fixed medical sentence, and a handover. No new texts."""
        return planner._handover(planner._fixed("emergency", lang) + planner._fixed("medical", lang), "medical", "failsafe")

    @staticmethod
    def _safety_handover(pl: planner.Plan) -> bool:
        return pl.handover is not None and pl.handover[0] in ("medical", "emergency")

    def _budget_plan(self, turn: Turn, text: str, lang: str, had_id: bool) -> planner.Plan:
        """The turn budget ran out before the question was read. A guard label that did arrive still counts;
        without a 70B label nothing vouches for the turn and the fail-safe applies (the reader did not finish)."""
        seen = turn.seen.get(self._key(text), {})
        label = reader.strongest(seen.get("8b"), seen.get("70b"))
        turn.checks["turn_budget"] = False
        self._trace(turn.turn_id, "budget", budget_s=self.opt["turn_budget_s"], label=label)
        r = reader.merge_guards(reader.rules_reading(text, lang), text, label)
        if r.emergency or r.health_advice:
            pl = planner.make_plan(r, self.state, self._ctx(text, lang, had_id))
            if self._safety_handover(pl):
                return pl
        if "70b" not in seen and label not in reader.POSITIVE and self._unvouched(r, text):
            turn.checks["failsafe"] = True
            return self._failsafe_plan(lang)
        return planner._handover(planner._fixed("no_source", lang), "no_source", "budget")

    async def _watch_late(self, turn: Turn, r: reader.Reading, text: str, lang: str, had_id: bool,
                          g70: asyncio.Task, handed: bool = False) -> bool:
        """Waits for the 70B label of a turn that was released on the 8B label. If it adds EMERGENCY / MEDICAL /
        MIXED (flags only add), this task takes the turn over: the answer task is cancelled, the rest of its
        output is cancelled with Cancel(reason="late_guard"), and the turn ends with the handover the 70B label
        would have produced from the start. If no 70B verdict comes (failure or timeout) the fail-safe rule
        applies (_unvouched), unless the turn already is a medical handover (`handed`). Returns True if it took
        over. The answer's plan is in the state already (_speak_plan commits it at once, so a barge-in before
        the verdict keeps the turn's figures); a takeover puts the state back as it was before that commit.
        Once the verdict is known, the takeover is marked and the commit rolled back before any await
        (_begin_takeover), so a barge-in after that point neither keeps the figures nor stops the handover.
        The wait ends with the turn budget, and the 70B request never outlives this task: when the wait ends
        or this task is cancelled (barge-in, close), the request is cancelled and awaited."""
        timeout = float(self.opt["reader_timeout_s"])
        if turn.deadline:  # what is left of the turn budget
            timeout = max(0.0, min(timeout, turn.deadline - time.monotonic()))
        try:
            if timeout > 0:  # nothing left of the budget: no wait at all
                await asyncio.wait({g70}, timeout=timeout)
        finally:
            if not g70.done():
                g70.cancel()  # no verdict in time, or this watcher was cancelled
                await asyncio.gather(g70, return_exceptions=True)
        if turn.barged or turn.record.done:
            return False
        if turn.takeover is None:  # else a barge-in found the verdict first (_verdict_takes_over)
            found = self._late_plan(turn, r, text, lang, had_id, g70, handed)
            if found is None:
                return False
            self._begin_takeover(turn, *found)  # before any await: a barge-in from here on cannot undo it
        pl, answer = turn.takeover  # type: ignore[misc]
        if answer is not None and answer is not asyncio.current_task() and not answer.done():
            await asyncio.gather(answer, return_exceptions=True)
        if turn.barged or turn.record.done:
            return False
        turn.takeover = None  # the handover goes out now: from here a barge-in cuts it like any other speech
        await self._speak_plan(turn, pl, lang)
        return True

    def _late_plan(self, turn: Turn, r: reader.Reading, text: str, lang: str, had_id: bool, g70: asyncio.Task,
                   handed: bool = False) -> tuple[planner.Plan, str | None] | None:
        """The handover a finished 70B guard call makes the turn take over with, and its label. None if the
        verdict changes nothing. No await in here."""
        try:
            label = g70.result() if not g70.cancelled() else None
        except Exception:
            label = None
        if label in reader.POSITIVE:
            r2 = reader.merge_guards(r, text, label)
            if not ((r2.emergency and not r.emergency) or (r2.health_advice and not r.health_advice)):
                return None  # nothing new (e.g. a MEDICAL label on a request the reader saw as harmless)
            pl = planner.make_plan(r2, self.state, self._ctx(text, lang, had_id))
            return (pl, label) if self._safety_handover(pl) else None
        if label is None and "label_pending" in r.flags and not handed and self._unvouched(r, text):
            return self._failsafe_plan(lang), label
        return None

    def _begin_takeover(self, turn: Turn, pl: planner.Plan, label: str | None) -> None:
        """The 70B verdict takes the turn over from the answer task. Everything that must not be lost happens
        here without an await: the answer is cancelled, the rest of its output is cancelled for the player, and
        its commit is rolled back. `turn.takeover` then holds the handover until _watch_late speaks it; a
        barge-in in between does not cancel it (_barge_in)."""
        answer, watch = turn.task, turn.watch
        owner = watch if watch is not None else asyncio.current_task()  # the watcher owns the turn from now on
        turn.task, turn.watch, turn.pending = owner, None, None
        if answer is not None and answer is not turn.task and not answer.done():
            answer.cancel()
        turn.takeover = (pl, answer if answer is not turn.task else None)
        if turn.ack is not None:
            turn.ack.cancel()
        unfinished = self._unfinished(turn)
        self._emit(Cancel(turn.turn_id, unfinished[0].seq if unfinished else turn.next_seq, reason="late_guard"))
        cut = {id(sp.sentence) for sp in turn.record.says}
        for sp in turn.record.says:
            if sp.status in ("queued", "started"):
                sp.status = "cancelled"
        self._rollback(turn)  # the cut answer's figures and last answer leave the state again
        self.state.unheard, self.state.heard_of_cut = [], ""  # never resume or repeat the cut answer
        if any(id(x) in cut for x in self.state.last_answer):
            self.state.last_answer, self.state.last_cards = [], []
        turn.checks["late_guard"] = True
        if pl.route == "failsafe":
            turn.checks["failsafe"] = True
        self._trace(turn.turn_id, "late_guard", label=label, route=pl.route, cut_from=unfinished[0].seq if unfinished else None)

    def _verdict_takes_over(self, turn: Turn) -> bool:
        """For a barge-in: the 70B call of this turn has ended but its watcher has not run yet. If that verdict
        takes the turn over, the takeover starts here, so the barge-in cannot drop it."""
        p = turn.pending
        if (p is None or turn.barged or turn.record.done or turn.watch is None or turn.watch.done()
                or not p[4].done()):
            return False
        found = self._late_plan(turn, *p)
        if found is None:
            return False
        self._begin_takeover(turn, *found)
        return True

    # ------------------------------------------------------------------ answering track

    def _ctx(self, text: str, lang: str, had_id: bool) -> planner.Ctx:
        return planner.Ctx(sources=self.sources, now=self._now(), text=text, lang=lang, had_id=had_id,
                           ask_used=self.opt["ask_used"])

    def _language(self, turn: Turn, text: str, r: reader.Reading | None) -> str:
        """The caller's language for this turn. Words beat labels: a clear text wins over the STT tag."""
        scores = guards.lang_scores(text)
        best = max(scores, key=lambda k: scores[k])
        second = sorted(scores.values(), reverse=True)[1]
        tag, prob = turn.lang_tag
        if scores[best] >= 3 and scores[best] >= 2 * max(1, second):
            lang = best
        elif tag and prob >= 0.7 and len(text.split()) >= 3:
            lang = tag
        elif tag and prob >= 0.9 and text.strip() and scores.get(tag, 0) >= max(scores.values()):
            lang = tag  # a short turn ("Bonjour"): a confident label that the words do not contradict
        elif r is not None and r.source == "llm" and len(text.split()) >= 4:
            lang = r.lang
        else:
            lang = self.state.lang
        return texts.lang_of(lang)  # Italian is answered in German for now

    async def _answer(self, turn: Turn, ev: Transcript) -> None:
        tid = turn.turn_id
        clean = turn.clean or sanitize.clean(ev.text)
        text = clean.text
        self._emit(Status(tid, "thinking"))
        ack: asyncio.Task | None = None
        budget = float(self.opt["turn_budget_s"])
        turn.deadline = time.monotonic() + budget  # one deadline for reader + guard, and for the writer after them
        try:
            flags = guards.scan(text)
            r: reader.Reading | None = None
            empty = reused = False
            t0 = time.monotonic()
            try:
                async with asyncio.timeout(budget):
                    if self._profile_task is not None and not self._profile_task.done():
                        await asyncio.wait({self._profile_task}, timeout=1.0)
                    t0 = time.monotonic()
                    if not text.strip(" .,!?") or text.strip() == sanitize.MARK:
                        r = reader.rules_reading(text, self.state.lang)
                        if clean.had_id:
                            r = reader.Reading(lang=self.state.lang, intent="account", source="rules")
                        elif not text.strip(" .,!?"):
                            empty = True
                    elif guards.backchannel(text) and self.state.unheard and not self.state.offer:
                        # "ja genau" cut the answer off (the player stops for two words): carry on where we were
                        self._cancel_spec(turn)
                        r = reader.Reading(lang=self.state.lang, intent="continue", source="rules")
                    elif "emergency" in flags or not self.state.consent:
                        self._cancel_spec(turn)
                        r = reader.rules_reading(text, self.state.lang)  # no model call needed
                    else:
                        if self.opt["ack"] and self.opt["ack_ms"] and not flags & {"medical", "emergency"}:
                            ack = turn.ack = self._spawn(self._ack(turn))
                        if turn.spec is not None and turn.spec_key == self._key(text):
                            try:
                                r = await asyncio.shield(turn.spec)
                                reused = True
                            except asyncio.CancelledError:
                                task = asyncio.current_task()
                                if turn.barged or self._closed or (task is not None and task.cancelling()):
                                    raise  # this turn was cancelled (or ran out of time): it must not go on
                                r = await self._read(turn, text, self.state.context())
                            except Exception:
                                r = await self._read(turn, text, self.state.context())
                        else:
                            self._cancel_spec(turn)
                            r = await self._read(turn, text, self.state.context())
            except TimeoutError:
                r = None
            if r is None:  # the turn budget ran out while reading: a fixed handover, and the turn ends
                if ack is not None:
                    ack.cancel()
                self._cancel_spec(turn)
                lang = self._language(turn, text, None)
                await self._speak_plan(turn, self._budget_plan(turn, text, lang, clean.had_id), lang)
                return
            if empty:
                self._cancel_spec(turn)
                await self._speak_plan(turn, planner.Plan("fixed", planner._fixed("not_understood", self.state.lang),
                                                          route="empty", substantive=False), self.state.lang)
                return
            turn.timings["reader_ms"] = round((time.monotonic() - t0) * 1000, 1)
            turn.timings["speculation_reused"] = 1.0 if reused else 0.0
            lang = self._language(turn, text, r)
            self.state.lang = lang
            pl = planner.make_plan(r, self.state, self._ctx(text, lang, clean.had_id))
            late, turn.late = turn.late, None
            watched = late is not None and late[0] == self._key(text)
            if pl.route != "consent" and self._failsafe(r, text, watched) and not self._safety_handover(pl):
                # No usable model safety label, and the reader failed or the words hint at a health problem.
                # (Without consent nothing is answered and no model is asked: the consent sentence stays.)
                pl = self._failsafe_plan(lang)
                turn.checks["failsafe"] = True
            self._trace(tid, "read", intent=r.intent, source=r.source, flags=list(r.flags), topics=list(r.topics),
                        figures={k: v for k, v in (("bill", r.bill), ("franchise", r.franchise),
                                                   ("franchise_used", r.franchise_used)) if v is not None},
                        emergency=r.emergency, health_advice=r.health_advice, lang=lang, route=pl.route,
                        removed=list(clean.removed), reused=reused)
            self.state.had_id = clean.had_id
            self._emit(Status(tid, "thinking", behaviour=pl.behaviour, route=pl.route, filler=self._filler(pl)))
            if late is not None:
                # A medical handover is still watched: a late 70B EMERGENCY must upgrade it to the 144 sentence
                # (_watch_late takes over only if the 70B label adds something; MEDICAL on MEDICAL adds nothing).
                if watched and pl.route != "failsafe" and not (pl.handover and pl.handover[0] == "emergency"):
                    turn.pending = (r, text, lang, clean.had_id, late[1], self._safety_handover(pl))
                    turn.watch = self._spawn(self._watch_late(turn, *turn.pending))
                    # The 70B request ends with its watcher, also when the watcher is cancelled before it ran
                    # (a barge-in in the same loop step): then its own cleanup never runs.
                    turn.watch.add_done_callback(lambda _t, g=late[1]: g.cancel())
                elif not late[1].done():
                    late[1].cancel()  # read on another text, or already an emergency handover
            if pl.writer is not None:
                pl = await self._write_plan(turn, pl, r, lang)
            planner.add_unheard_result(pl, self.state, lang)
            if ack is not None:
                ack.cancel()
            await self._speak_plan(turn, pl, lang)
        except asyncio.CancelledError:
            raise
        except Exception as e:  # never leave a turn without an end
            turn.checks["internal_error"] = False
            self._trace(tid, "error", kind=type(e).__name__)
            pl = planner._handover(planner._fixed("no_source", self.state.lang), "no_source", "error")
            await self._speak_plan(turn, pl, self.state.lang)
        finally:
            if ack is not None:
                ack.cancel()
            if turn.spec is not None and not turn.spec.done():
                turn.spec.cancel()  # no model call outlives its turn
            if turn.late is not None and not turn.late[1].done():
                turn.late[1].cancel()  # a parked 70B label no watcher took (emergency or backchannel path)
            turn.late = None

    @staticmethod
    def _filler(pl: planner.Plan) -> str:
        """Which dialect filler fits the wait that follows (Status.filler)."""
        if pl.route in ("emergency", "failsafe") or (pl.handover and pl.handover[0] == "emergency"):
            return "none"  # never a filler before the 144 sentence
        if pl.behaviour == "handover":
            return "handover"
        if pl.behaviour == "calculate":
            return "calc"
        if pl.writer is not None:
            return "think"  # the 70B writes: the longest wait
        return "ack"

    async def _ack(self, turn: Turn) -> None:
        await asyncio.sleep(self.opt["ack_ms"] / 1000)
        if turn.t_first_say is None and not turn.record.done and not turn.record.cancelled:
            lang = self._language(turn, turn.record.user, None)
            self._say(turn, Sentence(texts.fixed("ack", lang), fixed=True, layer="fast", kind="ack"), lang, last=False)

    async def _write_plan(self, turn: Turn, pl: planner.Plan, r: reader.Reading, lang: str) -> planner.Plan:
        """Let the 70B write the explanation; return a normal plan of checked sentences (or a handover).

        Streaming (option `stream_writer`, default on): each written sentence that passes writer.check_written
        AND the session's own sentence check is emitted as a `Say` right away, while the 70B writes the next one.
        What stays the same as the collecting version:
        - the grounding gate is decided before sentence 1 (writer.write awaits it before yielding anything);
        - `allowed` numbers are the numbers of the cards cited so far (checked per sentence, never looser);
        - the `sources` card goes out before the first sentence that cites a card (a new card adds an updated one);
        - the source line comes at the end and carries `last=True`, so `last` is set exactly once. Streaming is
          used only when every candidate card's source line passes its check in advance, so that tail always
          exists; otherwise the sentences are collected first, as before;
        - nothing passed: handover with "no reliable source", exactly as before.
        The returned plan holds only the tail (source line); `streamed` / `streamed_cards` record what was said.
        """
        job = pl.writer or {}
        cards = job["cards"]
        topic = ",".join(job.get("topics") or []) or "general question"
        no_source = planner._handover(planner._fixed("no_source", lang), "no_source", "explain.no_source", topic)
        if not self.opt["writer"]:
            return no_source
        stream_out = bool(self.opt["stream_writer"]) and self._source_lines_pass(cards, lang)
        sentences: list[Sentence] = []  # every sentence the writer passed
        spoken: list[Sentence] = []     # streamed: those that also passed the session check and were said
        used: list = []                 # streamed: cards cited by spoken sentences, in citation order
        failed = 0
        timeout = float(self.opt["writer_timeout_s"])
        if turn.deadline:  # what is left of the turn budget
            timeout = max(0.05, min(timeout, turn.deadline - time.monotonic()))
        try:
            async with asyncio.timeout(timeout):
                async for sent, checks in writer.write(
                        lambda m, **o: self._chat(turn, m, **o), lambda m, **o: self._stream(turn, m, **o),
                        job["question"], cards, lang, self.state.detail, use_gate=self.opt["gate"]):
                    if sent is None:
                        failed += 1
                        for k, v in checks.items():
                            if not v:
                                turn.checks[f"written.{k}"] = False
                        continue
                    sentences.append(sent)
                    if stream_out and self._stream_sentence(turn, sent, cards, used, lang):
                        spoken.append(sent)
        except asyncio.CancelledError:
            raise
        except Exception:
            turn.checks["writer"] = False
            if turn.deadline and time.monotonic() >= turn.deadline:
                turn.checks["turn_budget"] = False
        self._trace(turn.turn_id, "write", kept=len(sentences), dropped=failed, cards=[c.id for c in cards],
                    streamed=len(spoken))
        if stream_out:
            if not spoken:
                return no_source  # nothing was said: same handover as when the writer found nothing
            used_in_order = [c for c in cards if c in used]  # the card order of the collecting version
            allowed: set[str] = set()
            for c in used_in_order:
                allowed |= checker.numbers(f"{c.title}\n{c.text}")
            line = planner._source_line(used_in_order[0], lang)
            return planner.Plan("answer", [line] if line else [], allowed=allowed, route="explain.written",
                                explained=tuple(job.get("topics") or ()), streamed=spoken,
                                streamed_cards=[planner._sources_card(used_in_order)])
        if not sentences:
            return no_source
        used = [c for c in cards if any(c.id in s.source_ids for s in sentences)]
        allowed = set()
        for c in used:
            allowed |= checker.numbers(f"{c.title}\n{c.text}")
        line = planner._source_line(used[0], lang)
        return planner.Plan("answer", sentences + ([line] if line else []), cards=[planner._sources_card(used)],
                            allowed=allowed, route="explain.written", explained=tuple(job.get("topics") or ()))

    def _source_lines_pass(self, cards: list, lang: str) -> bool:
        """True if the closing source line of every candidate card exists and passes the sentence check.
        Then a streamed answer is sure to end with a sentence that can carry `last=True`."""
        for c in cards:
            line = planner._source_line(c, lang)
            if line is None:
                return False
            res = checker.check_sentence(line.text, lang, checker.numbers(f"{c.title}\n{c.text}"),
                                         wrong_language=guards.wrong_language)
            if not all(res.values()):
                return False
        return True

    def _stream_sentence(self, turn: Turn, s: Sentence, cards: list, used: list, lang: str) -> bool:
        """Check one written sentence the way _speak_plan would, and say it now if it passes.
        `used` (cards cited so far) is extended in place. Returns True if the sentence was said."""
        if turn.barged or turn.record.done:
            return False
        new = [c for c in cards if c.id in s.source_ids and c not in used]
        allowed: set[str] = set()
        for c in used + new:  # the cards cited so far, including this sentence's own card
            allowed |= checker.numbers(f"{c.title}\n{c.text}")
        res = checker.check_sentence(s.text, lang, allowed, wrong_language=guards.wrong_language)
        for k, v in res.items():
            turn.checks[k] = turn.checks.get(k, True) and v
        if not all(res.values()):
            self._trace(turn.turn_id, "check_failed", kind=s.kind, failed=[k for k, v in res.items() if not v])
            return False
        if new:  # cards before sentences: an updated sources card before the first sentence citing a new card
            used.extend(new)
            kind, data = planner._sources_card([c for c in cards if c in used])
            self._emit(Card(turn.turn_id, kind, data))  # type: ignore[arg-type]
        if turn.ack is not None:
            turn.ack.cancel()  # a real sentence is ready: no "one moment"
        self._say(turn, s, lang, last=False)  # never last: the source line follows (see _source_lines_pass)
        return True

    def _say(self, turn: Turn, s: Sentence, lang: str, last: bool) -> None:
        now = time.monotonic()
        if turn.t_first_say is None:
            turn.t_first_say = now
            self._emit(Status(turn.turn_id, "speaking"))
        if s.layer == "deep" and turn.t_first_deep is None:
            turn.t_first_deep = now
        seq = turn.next_seq
        turn.next_seq += 1
        turn.said_last = last
        turn.record.says.append(Spoken(seq, s, now))
        self._emit(Say(turn.turn_id, seq, s.text, lang=lang, numbers=checker.amounts(s.text),  # type: ignore[arg-type]
                       source_ids=s.source_ids, fixed=s.fixed, layer=s.layer, last=last))  # type: ignore[arg-type]

    async def _speak_plan(self, turn: Turn, pl: planner.Plan, lang: str, finish: bool = True) -> None:
        tid = turn.turn_id
        if finish and (turn.barged or turn.record.done):
            return  # cancelled by a barge-in: this turn says nothing more
        # per-sentence checks in code; a sentence that fails is not spoken
        allowed = set(pl.allowed)
        ok: list[Sentence] = []
        for s in pl.sentences:
            if s.fixed:
                ok.append(s)
                continue
            card_numbers: set[str] = set()
            for cid in s.source_ids:
                c = self.sources.by_id(cid)
                if c is not None:
                    card_numbers |= checker.numbers(f"{c.title}\n{c.text}")
            res = checker.check_sentence(s.text, lang, allowed | card_numbers, wrong_language=guards.wrong_language)
            for k, v in res.items():
                turn.checks[k] = turn.checks.get(k, True) and v
            if all(res.values()):
                ok.append(s)
            else:
                self._trace(tid, "check_failed", kind=s.kind, failed=[k for k, v in res.items() if not v])
        if pl.sentences and not pl.streamed and not any(not s.fixed or s.kind != "id_notice" for s in ok):
            pl = planner._handover(planner._fixed("no_source", lang), "no_source", "checks_failed")
            ok = pl.sentences
        if finish and self._ui_person:
            self._ui_person = False
            if pl.handover is None:  # the caller tapped "talk to a person" while this turn was open
                person = planner._handover(planner._fixed("handover_person", lang), "user_request", "ui.person")
                ok = ok + person.sentences
                pl.handover, pl.behaviour = person.handover, "handover"
        watch = turn.watch if finish else None
        if watch is not None and (watch is asyncio.current_task() or watch.done()):
            watch = None
        if finish:
            turn.behaviour = pl.behaviour
            if watch is not None:
                # Released on the 8B label, the 70B verdict is pending. The plan is committed now, so a caller
                # who cuts in before the verdict finds this turn's figures. Only a takeover by _watch_late
                # undoes it, from this snapshot.
                turn.undo = self._snapshot(pl)
            self._commit(pl)
        for kind, data in pl.cards:
            self._emit(Card(tid, kind, data))  # type: ignore[arg-type]
        for i, s in enumerate(ok):
            self._say(turn, s, lang, last=i == len(ok) - 1)
        if pl.clarify is not None:
            self._emit(Clarify(tid, pl.clarify))
        if pl.handover is not None:
            reason, summary, needs_consent = pl.handover
            h = Handover(tid, reason, summary, needs_consent)  # type: ignore[arg-type]
            self._emit(h)
            try:
                await asyncio.wait_for(self.deps.handover.submit(h), 3.0)
                turn.checks["handover_submitted"] = True
            except asyncio.CancelledError:
                raise
            except Exception:
                turn.checks["handover_submitted"] = False
        self._trace(tid, "plan", route=pl.route, behaviour=pl.behaviour, sentences=len(ok) + len(pl.streamed),
                    dropped=len(pl.sentences) - len(ok) if pl.sentences else 0)
        if finish:
            if watch is not None:
                # "both" mode: the answer is out, but the turn ends only after the 70B verdict. If that verdict
                # takes the turn over, _watch_late cancels this task here, rolls the commit back and ends the
                # turn itself. A barge-in before the verdict cancels this task too: the commit stays.
                await asyncio.wait({watch})
                turn.undo = None
            self._turn_done(turn, completed=True)

    def _commit(self, pl: planner.Plan) -> None:
        if pl.streamed:  # the state remembers the whole answer, streamed part and tail
            pl = replace(pl, sentences=pl.streamed + pl.sentences, cards=pl.streamed_cards + pl.cards)
        planner.commit(self.state, pl)

    _COMMITTED = ("figures", "after_bill", "open_question", "offer", "asked_used", "explained", "last_answer",
                  "last_cards", "last_behaviour", "unheard", "heard_of_cut")  # what planner.commit can change

    def _snapshot(self, pl: planner.Plan) -> dict[str, Any]:
        """The state fields a commit of `pl` can change, as they are now (lists copied)."""
        st = self.state
        snap = {k: (list(v) if isinstance(v := getattr(st, k), list) else v) for k in self._COMMITTED}
        if pl.detail:
            snap["detail"] = st.detail
        return snap

    def _rollback(self, turn: Turn) -> None:
        """Undo this turn's commit (only _begin_takeover does this, when the 70B label takes the turn over)."""
        snap, turn.undo = turn.undo, None
        for k, v in (snap or {}).items():
            setattr(self.state, k, v)

    def _turn_done(self, turn: Turn, completed: bool) -> None:
        if turn.record.done:
            return
        turn.record.done = True
        turn.record.behaviour = turn.behaviour
        now = time.monotonic()
        t = dict(turn.timings)
        if turn.t_final:
            if turn.t_first_say is not None:
                t["first_say_after_final"] = round((turn.t_first_say - turn.t_final) * 1000, 1)
            if turn.t_first_deep is not None:
                t["first_deep_say_after_final"] = round((turn.t_first_deep - turn.t_final) * 1000, 1)
            t["total_ms"] = round((now - turn.t_final) * 1000, 1)
        t["llm_calls"] = float(turn.llm_calls)
        if turn.llm_errors:
            t["llm_errors"] = float(turn.llm_errors)
        checks = dict(turn.checks)
        if not completed:
            checks["completed"] = False
        self._emit(TurnDone(turn.turn_id, turn.behaviour, checks, t))  # type: ignore[arg-type]
        if not turn.ui:
            waiting, self._merged = self._merged, []
            for m in waiting:
                self._turn_done(m, completed=True)
        self._prune()

    def _prune(self) -> None:
        """Keep the last MAX_TURNS finished turns, so a long call does not grow without end. Never dropped: a
        turn that is open, the newest turn, and the last turn that spoke (it may still be playing, and a
        barge-in must find it, also after many "mhm" turns)."""
        speaking = next((t for t in reversed(list(self._turns.values())) if t.record.says), None)
        old = [t for t in self._turns.values()
               if t.record.done and (t.task is None or t.task.done() or t.task is asyncio.current_task())
               and t.turn_id != self._last_turn_id and t is not speaking and t not in self._merged]
        if len(old) <= MAX_TURNS:
            return
        for t in old[:-MAX_TURNS]:
            del self._turns[t.turn_id]
            self._gone.append(t.turn_id)
        self.state.turns[:] = [rec for rec in self.state.turns if rec.turn_id in self._turns]


def create_session(config: SessionConfig, deps: Deps) -> HarnessSession:
    return HarnessSession(config, deps)
