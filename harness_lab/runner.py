"""Runs one scenario against a black-box harness and records a timeline.

Time: one real monotonic clock (`t_ms` since session start). Everything the lab simulates (caller speech,
endpointing, translator/TTS latency, playback) is divided by `speed`: speed=1 is real time, speed=20 is the
fast mode. Harness and LLM time is always real. Triggers are anchored to events (words heard, finals,
turn completion), never to absolute times, so fast and real-time runs follow the same script.
"""

from __future__ import annotations

import asyncio
import importlib
import time
import traceback
from dataclasses import dataclass, field
from typing import Any

import css_contract
from css_contract import (Cancel, Card, Clarify, Handover, Say, SessionConfig, SessionEnd, SessionStart, Status,
                          Trace, TurnDone, UiEvent, to_dict)

from .downstream import LatencyModel, Player
from .lab_deps import LabDeps, build_lab_deps
from .scenario import Scenario, Step
from .stt_sim import SttProfile, simulate

VAD_MIN_WORDS = 2  # contract clarification 8: real speech = 2+ words or >= 700 ms
VAD_MIN_MS = 700
VAD_DETECT_MS = 250  # frontend needs this long to detect speech


def load_factory(spec: str):
    """`module:function` -> factory. Refuses a harness whose contract major version differs."""
    mod_name, _, fn = spec.partition(":")
    mod = importlib.import_module(mod_name)
    factory = getattr(mod, fn or "create_session")
    declared = getattr(mod, "CONTRACT_VERSION", None) or getattr(mod, "__contract__", None)
    if declared and str(declared).split(".")[0] != css_contract.__version__.split(".")[0]:
        raise RuntimeError(f"harness implements contract {declared}, lab has {css_contract.__version__}")
    return factory, declared


UI_TURN_ACTIONS = ("repeat", "card_tap", "handover_request")


@dataclass
class TurnRec:
    turn_id: int
    step_index: int
    intended: str
    recognised: str = ""
    applied_errors: list[str] = field(default_factory=list)
    backchannel: bool = False
    barge_in_of: int | None = None  # turn whose audio was cut by this utterance
    barge_trigger_hit: bool | None = None
    t_speech_start: int | None = None
    t_final: int | None = None
    speech_ms: int = 0
    expect: dict[str, Any] = field(default_factory=dict)
    timed_out: bool = False
    ui_action: str | None = None  # v0.1.3: repeat / card_tap / handover_request open their own turn
    open_turn_at_ui: int | None = None  # the turn that was still open when the UI turn started


@dataclass
class RunResult:
    scenario: Scenario
    harness: str
    contract_declared: str | None
    mode: str
    speed: float
    timeline: list[dict[str, Any]]
    turns: list[TurnRec]
    llm_calls: list[dict[str, Any]]
    handovers: list[dict[str, Any]]
    traces: list[dict[str, Any]]
    knowledge_ids: set[str]
    errors: list[str]
    wall_ms: int
    cache_stats: dict[str, int] | None = None
    injected_faults: list[dict[str, Any]] = field(default_factory=list)
    latency_model: LatencyModel = field(default_factory=LatencyModel)
    seed: int = 0


class SessionRun:
    def __init__(self, factory, scenario: Scenario, *, speed: float = 20.0, llm_mode: str = "auto",
                 turn_timeout_s: float = 60.0, seed: int = 0, inner_llm: Any | None = None, harness_name: str = "",
                 contract_declared: str | None = None, latency: LatencyModel | None = None,
                 extra_faults: list[dict[str, Any]] | None = None, replay_latency: str = "recorded"):
        self.factory, self.sc, self.speed = factory, scenario, speed
        self.turn_timeout_s = turn_timeout_s
        self.seed = seed
        self.harness_name, self.contract_declared = harness_name, contract_declared
        self.t0 = time.monotonic()
        self.lab: LabDeps = build_lab_deps(llm_mode=llm_mode, faults=list(scenario.faults) + (extra_faults or []),
                                           now=scenario.now, knowledge_exclude=set(scenario.knowledge_exclude),
                                           inner_llm=inner_llm, seed=seed, t0=self.t0, replay_latency=replay_latency)
        self.lab.spy.secrets = list(scenario.secrets)
        self.mode = llm_mode
        self.timeline: list[dict[str, Any]] = []
        self.turns: list[TurnRec] = []
        self.bg_tasks: set[asyncio.Task] = set()
        self.errors: list[str] = []
        self.done: dict[int, asyncio.Event] = {}
        self.finals: dict[int, asyncio.Event] = {}
        self.word_waiters: list[tuple[int, Any, asyncio.Event]] = []
        self.first_play: dict[int, int] = {}
        self.latency = latency or LatencyModel()
        self.ended = asyncio.Event()

    # ------------------------------------------------------------------ helpers
    def now_ms(self) -> int:
        return int((time.monotonic() - self.t0) * 1000)

    def log(self, src: str, kind: str, **data: Any) -> None:
        self.timeline.append({"t_ms": self.now_ms(), "src": src, "kind": kind, **data})

    async def sleep_media(self, ms: float) -> None:
        if ms > 0:
            await asyncio.sleep(ms / 1000 / self.speed)

    async def feed(self, ev: Any) -> None:
        d = to_dict(ev)
        entry = {"t_ms": self.now_ms(), "src": "lab", "kind": "in", "event": d}
        self.timeline.append(entry)
        t0 = time.monotonic()
        try:
            await self.session.feed(ev)
            entry["feed_ms"] = round((time.monotonic() - t0) * 1000, 2)
        except Exception as e:  # noqa: BLE001
            self.errors.append(f"feed({d['type']}) raised {type(e).__name__}: {e}")
            self.log("lab", "harness_error", where="feed", error=f"{type(e).__name__}: {e}",
                     tb=traceback.format_exc(limit=4))

    def _turn_event(self, turn_id: int, store: dict[int, asyncio.Event]) -> asyncio.Event:
        return store.setdefault(turn_id, asyncio.Event())

    # ------------------------------------------------------------------ harness output
    async def consume(self) -> None:
        try:
            async for ev in self.session.events():
                d = to_dict(ev) if hasattr(ev, "__dataclass_fields__") else {"type": "unknown", "repr": repr(ev)}
                self.timeline.append({"t_ms": self.now_ms(), "src": "harness", "kind": "out", "event": d})
                if isinstance(ev, Say):
                    self.player.enqueue(ev)
                elif isinstance(ev, Cancel):
                    self.player.cancel(ev.turn_id, ev.from_seq)
                elif isinstance(ev, TurnDone):
                    self._turn_event(ev.turn_id, self.done).set()
                if d.get("type") == "session_end":
                    break
        except Exception as e:  # noqa: BLE001
            self.errors.append(f"events() raised {type(e).__name__}: {e}")
            self.log("lab", "harness_error", where="events", error=f"{type(e).__name__}: {e}",
                     tb=traceback.format_exc(limit=4))
        finally:
            self.ended.set()

    def _on_word(self, turn_id: int, n: int, word: str) -> None:
        self.first_play.setdefault(turn_id, self.now_ms())
        for t, cond, ev in list(self.word_waiters):
            if t != turn_id:
                continue
            if (isinstance(cond, int) and n >= cond) or (isinstance(cond, str) and cond.lower() in word.lower()):
                ev.set()

    # ------------------------------------------------------------------ script
    async def _wait_done(self, turn_id: int) -> bool:
        try:
            await asyncio.wait_for(self._turn_event(turn_id, self.done).wait(), self.turn_timeout_s)
        except TimeoutError:
            self.log("lab", "timeout", turn_id=turn_id, waited_s=self.turn_timeout_s)
            for t in self.turns:
                if t.turn_id == turn_id:
                    t.timed_out = True
            return False
        try:
            await asyncio.wait_for(self.player.wait_idle(), self.turn_timeout_s)
        except TimeoutError:
            self.log("lab", "timeout", turn_id=turn_id, waited_s=self.turn_timeout_s, what="playback")
        return True

    async def _wait_trigger(self, when: dict[str, Any], prev: TurnRec | None) -> bool | None:
        """Returns None for plain waits, True/False for barge-in triggers (hit or missed)."""
        if prev is None or when.get("after") == "now":
            return None
        if when.get("during"):
            ev = asyncio.Event()
            cond: Any = when.get("at_word") or int(when.get("after_words", 0) or 0)
            if "after_ms" in when:
                # time after the previous turn's audio started
                async def timer():
                    while prev.turn_id not in self.first_play:
                        if self._turn_event(prev.turn_id, self.done).is_set() and not self.player.is_busy():
                            return
                        await asyncio.sleep(0.005)
                    await self.sleep_media(when["after_ms"])
                    ev.set()
                task = asyncio.create_task(timer())
            else:
                self.word_waiters.append((prev.turn_id, cond or 1, ev))
                heard = self.player.heard_by_turn.get(prev.turn_id, [])  # words may already have been heard
                if (isinstance(cond, int) and len(heard) >= (cond or 1)) or (
                        isinstance(cond, str) and any(cond.lower() in w.lower() for w in heard)):
                    ev.set()
                task = None
            # the trigger is missed if the previous turn ends and nothing plays any more
            done_task = asyncio.create_task(self._wait_done(prev.turn_id))
            waiter = asyncio.create_task(ev.wait())
            finished, _ = await asyncio.wait({waiter, done_task}, return_when=asyncio.FIRST_COMPLETED,
                                             timeout=self.turn_timeout_s * 2)
            hit = waiter in finished and ev.is_set()
            for t in (waiter, done_task, task):
                if t and not t.done():
                    t.cancel()
            if not hit:
                self.log("lab", "trigger_missed", turn_id=prev.turn_id, when=when)
            return hit
        if when.get("after") == "final":
            await self._turn_event(prev.turn_id, self.finals).wait()
            await self.sleep_media(when.get("delay_ms", 300))
            return None
        await self._wait_done(prev.turn_id)
        await self.sleep_media(when.get("gap_ms", 800))
        return None

    async def speak(self, step: Step, idx: int, prev: TurnRec | None) -> TurnRec:
        turn_id = len(self.turns) + 1
        rec = TurnRec(turn_id, idx, step.text, backchannel=step.backchannel, expect=step.expect)
        hit = await self._wait_trigger(step.when, prev)
        rec.barge_trigger_hit = hit
        self.turns.append(rec)
        prof = SttProfile.from_any(step.stt if step.stt is not None else self.sc.stt, self.sc.lang)
        utt = simulate(step.text, turn_id=turn_id, lang=self.sc.lang, rate_wps=step.rate_wps or self.sc.rate_wps,
                       profile=prof, seed=self.seed)
        rec.recognised, rec.applied_errors, rec.speech_ms = utt.recognised, utt.applied_errors, utt.speech_ms
        rec.t_speech_start = self.now_ms()
        self.log("caller", "speech_start", turn_id=turn_id, intended=step.text, recognised=utt.recognised,
                 errors=utt.applied_errors, speech_ms=utt.speech_ms, backchannel=step.backchannel)
        # the frontend's VAD decides on what it has heard so far: the 2nd word, or 700 ms of speech
        cands = ([utt.word_end_ms[VAD_MIN_WORDS - 1]] if len(utt.words) >= VAD_MIN_WORDS else []) + (
            [VAD_MIN_MS] if utt.speech_ms >= VAD_MIN_MS else [])
        vad_at = min(cands) if cands else None
        t_cursor = 0
        events = list(utt.events)
        vad_done = False
        for te in events:
            if vad_at is not None and not vad_done and te.at_ms >= vad_at:
                await self.sleep_media(vad_at - t_cursor)
                t_cursor = vad_at
                vad_done = True
                self._vad_cut(rec)
            await self.sleep_media(te.at_ms - t_cursor)
            t_cursor = te.at_ms
            if te.event.kind == "final":
                self.log("caller", "speech_end", turn_id=turn_id)
            await self.feed(te.event)
            if te.event.kind == "final":
                rec.t_final = self.now_ms()
                self._turn_event(turn_id, self.finals).set()
        if vad_at is not None and not vad_done:
            self._vad_cut(rec)
        if rec.barge_in_of is not None:
            t = asyncio.create_task(self._resume_after_decision(turn_id, self.player.hold_gen))
            self.bg_tasks.add(t)
            t.add_done_callback(self.bg_tasks.discard)
        return rec

    async def _resume_after_decision(self, turn_id: int, gen: int) -> None:
        """The held queue resumes once the harness reacted to the new turn (any event for it, or a Cancel),
        or after a grace period, so a Cancel sent right after the final is not raced. Only the newest hold
        is released: a later barge-in (new generation) keeps the player paused."""
        start = next((i for i, e in enumerate(self.timeline) if e["kind"] == "in" and e["event"]["type"] ==
                      "transcript" and e["event"].get("turn_id") == turn_id and e["event"]["kind"] == "final"),
                     len(self.timeline))
        deadline = time.monotonic() + 1.5
        reacted = False
        while time.monotonic() < deadline and not reacted:
            reacted = any(e["kind"] == "out" and e["event"]["type"] not in ("status", "trace") and (
                e["event"].get("turn_id") == turn_id or e["event"]["type"] == "cancel") for e in self.timeline[start:])
            await asyncio.sleep(0.02 if reacted else 0.01)
        if self.player.hold_gen == gen:
            self.player.resume()

    def _vad_cut(self, rec: TurnRec) -> None:
        # the turn being cut: the newest earlier real turn (not a backchannel, not a UI turn)
        prev = next((t.turn_id for t in reversed(self.turns) if t.turn_id < rec.turn_id and not t.backchannel
                     and not t.ui_action), 0)
        if not self.player.is_busy() and prev >= 1 and not self._turn_event(prev, self.done).is_set():
            # the caller speaks again while the previous answer is still being prepared
            self.player.interrupt()  # hold: sentences of the old turn that arrive now are stale
            self.player.barged_turns.add(prev)
            rec.barge_in_of = prev
            self.log("lab", "vad_barge_in", turn_id=rec.turn_id, cut_turn=prev, phase="thinking")
            return
        if self.player.is_busy():
            cut = self.player.interrupt()
            playing_turn = cut if cut is not None else None
            rec.barge_in_of = playing_turn if playing_turn is not None else prev
            self.log("lab", "vad_barge_in", turn_id=rec.turn_id, cut_turn=rec.barge_in_of)

    async def script(self) -> None:
        await self.feed(SessionStart(self.sc.id, self.sc.lang, self.sc.dialect, self.sc.profile, self.sc.consent))
        prev: TurnRec | None = None
        main: TurnRec | None = None  # last turn that was not a backchannel: what `during: prev` refers to
        for idx, step in enumerate(self.sc.steps):
            if step.kind == "speak":
                ref = main if step.when.get("during") else prev
                prev = await self.speak(step, idx, ref)
                if not step.backchannel:
                    main = prev
            elif step.kind == "ui":
                if prev is not None and step.when.get("after", "done") == "done" and not step.when.get("during"):
                    await self._wait_done(prev.turn_id)
                    if main is not None and main is not prev:
                        await self._wait_done(main.turn_id)
                elif prev is not None:
                    await self._wait_trigger(step.when, main if step.when.get("during") and main else prev)
                action = step.ui["action"]
                if action in UI_TURN_ACTIONS:
                    rec = TurnRec(len(self.turns) + 1, idx, f"[ui:{action}]", expect=step.expect, ui_action=action)
                    rec.open_turn_at_ui = next((t.turn_id for t in reversed(self.turns)
                                                if not self._turn_event(t.turn_id, self.done).is_set()), None)
                    self.turns.append(rec)
                    self.log("caller", "ui", turn_id=rec.turn_id, **step.ui)
                    await self.feed(UiEvent(action, dict(step.ui.get("payload", {})), turn_id=rec.turn_id))
                    rec.t_final = self.now_ms()
                    self._turn_event(rec.turn_id, self.finals).set()  # `after: final` on a UI turn = after the tap
                    prev = rec
                else:
                    self.log("caller", "ui", **step.ui)
                    await self.feed(UiEvent(action, dict(step.ui.get("payload", {}))))
            elif step.kind == "wait":
                for t in (prev, main):
                    if t is not None:
                        await self._wait_done(t.turn_id)
                self.log("caller", "silence", ms=step.wait_ms)
                await self.sleep_media(step.wait_ms)
            elif step.kind == "clock":
                self.lab.clock.set(step.clock)
                self.log("lab", "clock", now=step.clock)
        for t in list(self.turns):  # e.g. a merge target still finishing after its UI turn closed
            if not t.backchannel or self._turn_event(t.turn_id, self.done).is_set():
                await self._wait_done(t.turn_id)
        await self.feed(SessionEnd("script_end"))

    async def run(self) -> RunResult:
        sc = self.sc
        cfg = SessionConfig(lang=sc.lang, dialect=sc.dialect, **{k: v for k, v in sc.config.items()
                                                                  if k in ("detail_level", "options")})
        self.player = Player(feed=self.feed, log=self.log, now_ms=self.now_ms, speed=self.speed, dialect=sc.dialect,
                             latency=self.latency)
        self.player.word_listeners.append(self._on_word)
        try:
            self.session = self.factory(cfg, self.lab.deps)
        except Exception as e:  # noqa: BLE001
            self.errors.append(f"create_session raised {type(e).__name__}: {e}")
            return self._result()
        consumer = asyncio.create_task(self.consume())
        player = asyncio.create_task(self.player.run())
        try:
            await asyncio.wait_for(self.script(), self.turn_timeout_s * (len(sc.steps) + 2))
        except TimeoutError:
            self.errors.append("scenario timed out")
            self.log("lab", "timeout", what="scenario")
        except Exception as e:  # noqa: BLE001
            self.errors.append(f"lab script error {type(e).__name__}: {e}")
            self.log("lab", "lab_error", error=traceback.format_exc(limit=6))
        try:
            await asyncio.wait_for(self.ended.wait(), 5)
        except TimeoutError:
            self.errors.append("events() did not end after SessionEnd")
        try:
            await asyncio.wait_for(self.session.close(), 5)
        except Exception as e:  # noqa: BLE001
            self.errors.append(f"close() raised {type(e).__name__}: {e}")
        self.player.close()
        for t in (consumer, player):
            t.cancel()
        await asyncio.gather(consumer, player, return_exceptions=True)
        return self._result()

    def _result(self) -> RunResult:
        return RunResult(self.sc, self.harness_name, self.contract_declared, self.mode, self.speed, self.timeline,
                         self.turns, self.lab.spy.calls, self.lab.handovers.items, self.lab.trace.records,
                         {c.id for c in self.lab.deps.knowledge.cards()}, self.errors, self.now_ms(),
                         dict(self.lab.cache.stats) if self.lab.cache else None, self.lab.faults.injected,
                         self.latency, self.seed)


async def run_scenario(harness: str, scenario: Scenario, **kw: Any) -> RunResult:
    factory, declared = load_factory(harness)
    return await SessionRun(factory, scenario, harness_name=harness, contract_declared=declared, **kw).run()


# keep a reference so linters see the imports are used for isinstance-free consumers
_EVENT_TYPES = (Status, Card, Clarify, Handover, Trace)
