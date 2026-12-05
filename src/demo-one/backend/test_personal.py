"""Tests for the user customization (personal.py, and its hooks in bridge.py and main.py). No model, no network.

    python test_personal.py            # or: python -m pytest test_personal.py

Cassie adapts to the caller; the caller sets nothing. The profiles are the real synthetic ones
(css_deps/profiles.json); what is kept between calls goes to a temporary file.
"""
from __future__ import annotations

import asyncio
import json
import sys
import tempfile
import time
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import main  # noqa: E402
from bridge import DIALECTS, DialectVoice, HarnessEngine  # noqa: E402
from css_contract import SessionStart, Trace, Transcript, TurnDone, UiEvent  # noqa: E402
from css_deps import JsonProfileStore  # noqa: E402
from css_deps.learning import JsonLearningStore  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from personal import Personal  # noqa: E402
from test_bridge import Browser, FakeHarness, FakePrepared, FakeTranslator, FakeTTS, answer_script, run  # noqa: E402
from test_ws_v2 import StubEngine, patched, recv_until  # noqa: E402


def profiles_in(folder: str) -> JsonProfileStore:
    return JsonProfileStore(learning=JsonLearningStore(Path(folder) / "learning.json"))


class Harness(FakeHarness):
    """The fake session with the one piece of harness state the bridge reads: the detail level (`detail`). Like the
    real harness it takes the level from the stored preferences at login, only with the customer's consent, and from
    a `detail_level` event of the host."""

    def __init__(self, profiles, script=None):
        super().__init__(script)
        self.profiles = profiles
        self.detail = "normal"

    async def feed(self, ev) -> None:
        if isinstance(ev, SessionStart) and ev.profile_token and ev.consent:
            p = await self.profiles.get(ev.profile_token)
            self.detail = (p.preferences if p else {}).get("detail_level", "normal")
        if isinstance(ev, UiEvent) and ev.action == "detail_level":
            self.detail = ev.payload["level"]
        await super().feed(ev)


def engine(profiles, token=None, script=None, dialect="be", consent=True):
    """`consent`: the customer said yes to keeping how they like things explained (the opt-in on the screen)."""
    b = Browser()
    sessions: list[Harness] = []

    def factory(cfg, deps):
        sessions.append(Harness(profiles, script))
        return sessions[-1]

    voice = DialectVoice(translators=[FakeTranslator()], tts=FakeTTS(), prepared=lambda d: FakePrepared(d))
    eng = HarnessEngine(b.send, dialect=dialect, profile_token=token, session_factory=factory,
                        deps=types.SimpleNamespace(profiles=profiles), voice=voice)
    eng.consent = consent
    return eng, sessions, b


async def config(eng: HarnessEngine, page_dialect=None) -> None:
    """What main.py does with a `config` message of the page."""
    want = await eng.personal_dialect(page_dialect)
    if want in DIALECTS:
        await eng.set_dialect(want)


def levels(session: Harness) -> list[str]:
    """The levels the bridge gave the harness itself."""
    return [e.payload["level"] for e in session.fed if isinstance(e, UiEvent) and e.action == "detail_level"]


# ---------------------------------------------------------------------- the decisions (personal.Personal)

def test_where_the_level_and_the_dialect_come_from():
    with tempfile.TemporaryDirectory() as tmp:
        async def go():
            profiles = profiles_in(tmp)
            me = Personal(profiles, DIALECTS, home="be")
            me.consent = True  # the customer said yes to keeping how they like things explained
            await me.login(None)
            assert me.state() == dict(detail_level="normal", detail_from="default", dialect_from="default", logged_in=False)
            assert me.dialect(None) == "be" and me.dialect("zh") == "zh" and me.dialect_from == "page"
            assert me.dialect("not a dialect") == "be" and me.dialect_from == "default"

            await me.login("rosa")  # the profile: Lucerne, simple
            assert (me.detail, me.detail_from, me.customer, me.remembers) == ("simple", "profile", "Rosa Einfach", True)
            assert me.dialect(None) == "lu" and me.dialect_from == "profile"
            assert me.dialect("zh") == "zh" and me.dialect_from == "page"  # the demo's address is stronger
            assert me.heard("simple") is False and me.heard("anything") is False and me.heard(None) is False
            assert me.heard("fast") is True and me.detail_from == "said"  # "kürzer bitte"
            assert profiles.learning.get("rosa")["from"] == {"detail_level": "said"}

            again = Personal(profiles, DIALECTS, home="be")  # the next call
            again.consent = True
            await again.login("rosa")
            assert (again.detail, again.detail_from) == ("fast", "remembered")
            assert again.dialect(None) == "lu"  # no dialect is ever kept from a call
            profiles.learning.remember("rosa", "dialect", "vs", "audio")  # the place for a detected dialect
            await again.login("rosa")
            assert again.dialect(None) == "vs" and again.dialect_from == "remembered"

            await again.login(None)  # logged out: not the dialect of the customer before
            assert again.dialect(None) == "be" and again.customer is None and again.detail == "normal"
        run(go())


def test_how_the_caller_talks_changes_the_level_once_and_only_when_nothing_else_is_known():
    with tempfile.TemporaryDirectory() as tmp:
        async def go():
            profiles = profiles_in(tmp)
            me = Personal(profiles, DIALECTS, home="be")
            me.consent = True  # the customer said yes to keeping how they like things explained
            await me.login("lea")
            assert me.noticed("interrupts", 1) is None and me.noticed("interrupts", 1) is None  # the same answer, cut once
            assert me.noticed("repeats", 2) is None and me.noticed("shouts", 2) is None
            assert me.noticed("interrupts", 3) == "fast" and me.state()["detail_from"] == "interrupts"
            assert me.noticed("repeats", 4) is None and me.noticed("interrupts", 5) is None  # once per call
            assert profiles.learning.get("lea") == {}  # a guess is never kept
            assert me.heard("simple") and profiles.learning.get("lea")["detail_level"] == "simple"  # their own words are

            await me.login("anna")  # a new call: counted anew
            assert me.noticed("repeats", 1) is None and me.noticed("repeats", 2) == "simple"

            await me.login("rosa")  # the profile says simple: how she talks changes nothing
            assert me.noticed("interrupts", 1) is None and me.noticed("interrupts", 2) is None and me.detail == "simple"
            await me.login("lea")  # Lea asked for simple in an earlier call: that stands
            assert me.noticed("interrupts", 1) is None and me.noticed("interrupts", 2) is None and me.detail == "simple"
            await me.login(None)
            assert me.heard("fast") and me.noticed("repeats", 1) is None and me.noticed("repeats", 2) is None  # said: stands

            off = Personal(profiles, DIALECTS, home="be", adapt=False)  # BRIDGE_ADAPT=0
            await off.login(None)
            assert off.noticed("interrupts", 1) is None and off.noticed("interrupts", 2) is None and off.detail == "normal"
        run(go())


def test_an_anonymous_caller_leaves_nothing_behind():
    with tempfile.TemporaryDirectory() as tmp:
        async def go():
            profiles = profiles_in(tmp)
            for token in (None, "nobody-of-that-name"):
                me = Personal(profiles, DIALECTS, home="be")
                me.consent = True  # the customer said yes to keeping how they like things explained
                await me.login(token)
                assert me.heard("fast") and not me.remembers and me.customer is None
            assert not profiles.learning.path.exists()
            off = Personal(JsonProfileStore(), DIALECTS, home="be")  # no learning store (BRIDGE_LEARNING=0)
            await off.login("lea")
            assert off.customer == "Lea Muster" and not off.remembers and off.heard("simple") and off.dialect(None) == "bs"
            nothing = Personal(None, DIALECTS)  # no profiles at all
            await nothing.login("lea")
            assert nothing.customer is None and nothing.dialect(None) is None
        run(go())


# ---------------------------------------------------------------------- the engine (bridge.HarnessEngine)

def test_a_customer_is_answered_the_way_the_profile_says():
    with tempfile.TemporaryDirectory() as tmp:
        async def go():
            eng, sessions, b = engine(profiles_in(tmp), token="rosa")
            await eng.start()
            await config(eng)  # the page's first `config` names no dialect: Rosa's own
            assert eng.dialect == "lu" and await b.wait_for("fillers", dialect="lu")  # css-tts voices them first
            assert sessions[0].detail == "simple" and levels(sessions[0]) == []  # the harness read the profile itself
            await eng.set_profile("marco")  # another customer on the same page
            await config(eng)
            assert eng.dialect == "zh" and sessions[1].detail == "normal"
            await config(eng, page_dialect="gr")  # the demo's address names one
            assert eng.dialect == "gr"
            await eng.set_profile(None)
            await config(eng)
            assert eng.dialect == "be" and eng.personal.customer is None
            assert "prefs" not in b.types()  # the page is told nothing and offers nothing to set
            await eng.close()
        run(go())


def test_what_the_caller_asks_for_in_words_is_kept_for_the_next_call():
    with tempfile.TemporaryDirectory() as tmp:
        async def simpler(h: Harness, ev) -> None:
            if isinstance(ev, Transcript) and ev.kind == "final":
                if "einfacher" in ev.text:
                    h.detail = "simple"  # the reader heard it, the plan applied it
                h.emit(TurnDone(ev.turn_id, "answer", {"completed": True}))

        async def go():
            profiles = profiles_in(tmp)
            eng, sessions, b = engine(profiles, token="anna", script=simpler)
            await eng.start()
            await eng.on_text(1, "Was ist die Franchise?")
            await b.wait_for("done", turn=1)
            assert eng.personal.state()["detail_from"] == "default" and not profiles.learning.path.exists()
            await eng.on_text(2, "Können Sie das einfacher erklären?")
            await b.wait_for("done", turn=2)
            assert eng.personal.state()["detail_from"] == "said" and levels(sessions[0]) == []
            assert profiles.learning.get("anna")["from"] == {"detail_level": "said"}
            await eng.close()

            eng, sessions, b = engine(profiles, token="anna", script=simpler)  # Anna calls again
            await eng.start()
            assert sessions[0].detail == "simple" and eng.personal.state()["detail_from"] == "remembered"
            await eng.reset()  # the page's reset: the same customer, a new conversation
            assert sessions[1].detail == "simple"
            await eng.close()

            eng, sessions, b = engine(profiles, token=None, script=simpler)  # anonymous: heard, not kept
            await eng.start()
            await eng.on_text(1, "Bitte einfacher.")
            await b.wait_for("done", turn=1)
            assert eng.personal.state()["detail_from"] == "said"
            assert set(json.loads(profiles.learning.path.read_text("utf-8"))) == {"anna"}
            await eng.close()
        run(go())


def test_a_no_in_a_new_call_is_passed_on_to_the_harness():
    """A call starts without consent. A customer who then says no (again) still reaches the harness, which removes
    what an earlier call kept; a second yes in a row is not sent twice."""
    with tempfile.TemporaryDirectory() as tmp:
        async def go():
            eng, sessions, _ = engine(profiles_in(tmp), token="anna", consent=False)
            await eng.start()
            await eng.set_consent(False)
            await eng.set_consent(True)
            await eng.set_consent(True)
            assert [e.payload["granted"] for e in sessions[0].fed if isinstance(e, UiEvent) and e.action == "consent"] == [False, True]
            await eng.close()
        asyncio.run(go())


def test_without_the_customers_yes_nothing_is_read_and_nothing_is_kept():
    """The opt-in on the screen (`config.consent`): off until the customer says yes. Until then what earlier calls
    taught is not used, and what is said in this call is used for this call only. A yes is passed on to the
    harness, and it never carries over to another customer."""
    with tempfile.TemporaryDirectory() as tmp:
        async def simpler(h: Harness, ev) -> None:
            if isinstance(ev, Transcript) and ev.kind == "final":
                if "einfacher" in ev.text:
                    h.detail = "simple"
                h.emit(TurnDone(ev.turn_id, "answer", {"completed": True}))

        async def go():
            profiles = profiles_in(tmp)
            profiles.learning.remember("anna", "detail_level", "fast")  # kept in an earlier call, with her yes then
            eng, sessions, b = engine(profiles, token="anna", script=simpler, consent=False)
            await eng.start()
            start = next(e for e in sessions[0].fed if isinstance(e, SessionStart))
            assert start.consent is False and not eng.personal.remembers
            assert eng.personal.state()["detail_from"] == "default" and sessions[0].detail == "normal"  # "fast" not read
            await eng.on_text(1, "Können Sie das einfacher erklären?")
            await b.wait_for("done", turn=1)
            assert eng.personal.state()["detail_from"] == "said"  # for this call
            assert profiles.learning.get("anna")["detail_level"] == "fast"  # nothing written

            await eng.set_consent(True)  # "Ja, merken"
            assert [e.payload for e in sessions[0].fed if isinstance(e, UiEvent) and e.action == "consent"] == [{"granted": True}]
            assert eng.personal.remembers
            await eng.set_profile("lea")  # another customer: the yes was not hers
            assert eng.consent is False and next(e for e in sessions[-1].fed if isinstance(e, SessionStart)).consent is False
            await eng.close()
        run(go())


def test_a_level_heard_for_one_customer_is_kept_for_that_customer():
    """The write waits for a pool thread. If another customer logs in meanwhile, the level still goes to the
    customer of the turn in which it was heard, and the new customer's settings are left alone."""
    with tempfile.TemporaryDirectory() as tmp:
        async def simpler(h: Harness, ev) -> None:
            if isinstance(ev, Transcript) and ev.kind == "final":
                h.detail = "fast"
                h.emit(TurnDone(ev.turn_id, "answer", {"completed": True}))

        async def go():
            profiles = profiles_in(tmp)
            eng, sessions, b = engine(profiles, token="lea", script=simpler)
            await eng.start()
            keep = Personal.keep_level

            def slow_keep(personal, token, detail):
                personal.token = "anna"  # Anna logged in while the write waited for its thread
                return keep(personal, token, detail)

            Personal.keep_level = slow_keep
            try:
                await eng.on_text(1, "Kürzer bitte.")
                await b.wait_for("done", turn=1)
            finally:
                Personal.keep_level = keep
            assert profiles.learning.get("lea")["detail_level"] == "fast"
            assert profiles.learning.get("anna") == {} and eng.personal.learned == {}
            await eng.close()
        run(go())


def test_cuts_that_are_not_the_callers_wish_do_not_make_answers_brief():
    """A cut in the first second of an answer, one by a typed question or by the caller's own question going on,
    and a cut whose next turn has no words (a noise, or Cassie's echo) never count."""
    with tempfile.TemporaryDirectory() as tmp:
        async def go():
            eng, sessions, b = engine(profiles_in(tmp), token=None, script=answer_script())
            await eng.start()
            cuts = [
                {"spoken_ms": 600, "reason": "voice"},   # the first second
                {"spoken_ms": 3000, "reason": "text"},   # a typed question
                {"spoken_ms": 3000, "reason": "merge"},  # their question went on
                {"spoken_ms": 3000, "reason": "voice"},  # ... followed by an empty turn
                {"spoken_ms": 3000, "reason": "voice"},  # ... and by one that speech-to-text could not read
            ]
            turn = 0
            for i, cut in enumerate(cuts):
                turn += 1
                await eng.on_text(turn, "Und bei 2000 Franken?")
                first = await b.wait_for("say", turn=turn)
                await eng.on_interrupt({"turn": turn, "heard": first["text"].split()[0], **cut})
                turn += 1
                if i == 3:
                    await eng.on_transcript(turn, "", "de", True)  # no speech in it
                elif i == 4:
                    await eng.on_commit(turn)  # nothing reached speech-to-text
                else:
                    await eng.on_text(turn, "Und der Selbstbehalt?")
                    await b.wait_for("done", turn=turn)
            assert levels(sessions[0]) == [] and not eng.personal.seen.get("interrupts"), eng.personal.seen
            await eng.close()
        run(go())


def test_signs_keep_no_turns_once_nothing_is_left_to_decide():
    p = Personal(None, DIALECTS)
    for turn in range(50):
        p.noticed("repeats", turn)
    assert sum(len(t) for t in p.seen.values()) <= 2  # decided after 2, then nothing more is kept
    q = Personal(None, DIALECTS, adapt=False)
    for turn in range(50):
        q.noticed("interrupts", turn)
    assert q.seen == {}

def test_a_caller_who_asks_again_twice_gets_simple_answers():
    with tempfile.TemporaryDirectory() as tmp:
        async def again(h: Harness, ev) -> None:
            if isinstance(ev, Transcript) and ev.kind == "final":
                route = "repeat" if "bitte" in ev.text else "explain.topics"
                h.emit(Trace(ev.turn_id, "read", {"route": route}), TurnDone(ev.turn_id, "answer", {"completed": True}))

        async def go():
            profiles = profiles_in(tmp)
            eng, sessions, b = engine(profiles, token="lea", script=again)
            await eng.start()
            for turn, text in enumerate(("Was ist die Franchise?", "Wie bitte?", "Und der Selbstbehalt?"), 1):
                await eng.on_text(turn, text)
                await b.wait_for("done", turn=turn)
            assert levels(sessions[0]) == [] and eng.personal.state()["detail_level"] == "normal"
            await eng.on_text(4, "Nochmals bitte.")
            await b.wait_for("done", turn=4)
            assert levels(sessions[0]) == ["simple"] and sessions[0].detail == "simple"
            assert eng.personal.state()["detail_from"] == "repeats"
            await eng.on_text(5, "Wie bitte?")
            await b.wait_for("done", turn=5)
            assert levels(sessions[0]) == ["simple"]  # once
            assert profiles.learning.get("lea") == {}  # for this call only
            await eng.close()

            eng, sessions, b = engine(profiles, token="lea", script=again)  # the next call starts as usual
            await eng.start()
            assert sessions[0].detail == "normal"
            await eng.close()
        run(go())


def test_a_caller_who_cuts_two_answers_short_gets_brief_answers():
    with tempfile.TemporaryDirectory() as tmp:
        async def go():
            eng, sessions, b = engine(profiles_in(tmp), token=None, script=answer_script())
            await eng.start()
            await eng.on_text(1, "Franchise 300, Rechnung 1000?")
            await b.wait_for("done", turn=1)  # heard to the end
            await eng.on_interrupt({"turn": 1, "heard": " ".join(s["text"] for s in b.of("say") if s["turn"] == 1)})
            assert not eng.personal.seen  # nothing was cut short
            for turn in (2, 3):
                await eng.on_text(turn, "Und bei 2000 Franken?")  # (turn 3: the words that confirm the cut of 2)
                first = await b.wait_for("say", turn=turn)
                cut = {"turn": turn, "heard": " ".join(first["text"].split()[:2]), "spoken_ms": 2000, "reason": "voice"}
                await eng.on_interrupt(cut)
                await eng.on_interrupt({**cut, "heard": ""})  # told twice about the same answer
                assert levels(sessions[0]) == ([] if turn == 2 else []), (turn, levels(sessions[0]))
            await eng.on_text(4, "Danke.")  # the caller's next turn has words: the second cut counts
            assert levels(sessions[0]) == ["fast"], levels(sessions[0])
            assert sessions[0].detail == "fast" and eng.personal.state()["detail_from"] == "interrupts"
            await eng.on_interrupt({"turn": 4, "heard": "", "spoken_ms": 0})  # before anything was said
            assert eng.personal.seen["interrupts"] == {2, 3}
            await eng.close()

            import os
            os.environ["BRIDGE_ADAPT"] = "0"
            try:
                eng, sessions, b = engine(profiles_in(tmp), token=None, script=answer_script())
                await eng.start()
                for turn in (1, 2):
                    await eng.on_text(turn, "Und bei 2000 Franken?")
                    await b.wait_for("say", turn=turn)
                    await eng.on_interrupt({"turn": turn, "heard": ""})
                assert levels(sessions[0]) == [] and sessions[0].detail == "normal"
                await eng.close()
            finally:
                del os.environ["BRIDGE_ADAPT"]
        run(go())


# ---------------------------------------------------------------------- the WebSocket (main.Connection)

class PersonalStub(StubEngine):
    """An engine with the one call main.py makes for the user customization."""
    wanted: list[str | None] = []
    seen: list[str | None] = []

    async def set_dialect(self, dialect):
        self.dialect = dialect
        await self.send(type="fillers", dialect=dialect, clips={})

    async def personal_dialect(self, page_dialect=None):
        PersonalStub.seen.append(page_dialect)
        want = PersonalStub.wanted.pop(0) if PersonalStub.wanted else None
        return want if want != self.dialect else None


def test_the_customers_dialect_is_spoken_when_the_page_names_none():
    PersonalStub.wanted, PersonalStub.seen = ["bs", "gr", "not a dialect", None], []
    create = lambda send, cfg: PersonalStub(send, dialect=cfg["dialect"], mode="apertus")  # noqa: E731
    kinds = lambda msgs: [m["type"] for m in msgs]  # noqa: E731
    with patched(types.SimpleNamespace(create_engine=create), engine="harness"):
        client = TestClient(main.app)
        with client.websocket_connect("/ws") as ws:
            recv_until(ws, "fillers")
            ws.send_text(json.dumps({"type": "config", "mode": "apertus", "profile_token": "lea"}))
            got = recv_until(ws, "fillers")  # the engine names the customer's own dialect: the voice is switched
            assert kinds(got) == ["ready", "fillers"] and got[-1]["dialect"] == "bs", got
            ws.send_text(json.dumps({"type": "config", "mode": "apertus", "dialect": "gr", "pick": {"dialect": "zh"}}))
            got = recv_until(ws, "fillers")  # the page's own dialect is applied; a `pick` means nothing
            assert kinds(got) == ["fillers"] and got[-1]["dialect"] == "gr", got
            for _ in range(2):  # an answer that is no dialect, or none: nothing changes
                ws.send_text(json.dumps({"type": "config", "mode": "apertus", "dialect": "gr"}))
                assert kinds(recv_until(ws, "ready")) == ["ready"]
    assert PersonalStub.seen == [None, "gr", "gr", "gr"], PersonalStub.seen
    plain = lambda send, cfg: StubEngine(send, dialect=cfg["dialect"], mode="apertus")  # noqa: E731
    with patched(types.SimpleNamespace(create_engine=plain), engine="harness"):
        client = TestClient(main.app)
        with client.websocket_connect("/ws") as ws:  # an engine without the customization: as before
            recv_until(ws, "fillers")
            for _ in range(2):
                ws.send_text(json.dumps({"type": "config", "mode": "apertus"}))
                assert kinds(recv_until(ws, "ready")) == ["ready"]
    print("the customer's dialect over the WebSocket: ok")


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    for name, fn in tests:
        t0 = time.monotonic()
        fn()
        print(f"ok  {name}  ({time.monotonic() - t0:.2f} s)")
    print("personal: ok")
