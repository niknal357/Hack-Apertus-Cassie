"""Protocol v2 over the real WebSocket endpoint, with a stub engine and a fake speech-to-text. No model, no network.

Run: ./.venv/bin/python test_ws_v2.py   (or pytest test_ws_v2.py)
Checks: config -> ready -> engine.start (fillers), snapshot -> on_transcript(final=False) + endpoint, commit after the
snapshot's transcript, resume, final audio, superseded snapshots, text, interrupt, reset, fallback when the engine
fails to load, the harness engine as the default, the customer profile from `config` or `PROFILE`, and the legacy
Session's snapshot/commit rules.
"""
import asyncio
import base64
import contextlib
import json
import os
import sys
import time
import types
import threading
from datetime import UTC, date, datetime
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

import main

calls: list[tuple] = []


class StubEngine:
    """Records every call; implements the Engine interface the way bridge.HarnessEngine must."""

    def __init__(self, send, *, dialect: str, mode: str):
        self.send, self.dialect, self.mode = send, dialect, mode
        calls.append(("init", dialect, mode))

    async def start(self):
        calls.append(("start", self.dialect))
        await self.send(type="fillers", dialect=self.dialect, clips={"ack": [{"id": "ack1", "text": "mhm", "mime": "audio/wav", "audio": ""}]})

    async def on_transcript(self, turn, text, lang, final):
        calls.append(("transcript", turn, text, lang, final))

    async def on_commit(self, turn):
        calls.append(("commit", turn))
        await self.send(type="say", turn=turn, layer="deep", seq=1, text="Grüessech.", text_de="Guten Tag.", mime="audio/wav", audio="", last=True)
        await self.send(type="done", turn=turn)

    async def on_resume(self, turn):
        calls.append(("resume", turn))

    async def on_text(self, turn, text):
        calls.append(("text", turn, text))

    async def on_interrupt(self, msg):
        calls.append(("interrupt", msg.get("turn"), msg.get("heard")))

    async def on_playback(self, msg):
        calls.append(("playback", msg.get("turn"), msg.get("seq"), msg.get("kind")))

    async def set_profile(self, token):
        calls.append(("profile", token))

    async def reset(self):
        calls.append(("reset",))

    async def close(self):
        calls.append(("close",))


async def fake_stt(audio: bytes, mime: str):
    """The 'audio' is the transcript itself; 'slow:' takes 0.3 s, as a real model would."""
    text = audio.decode()
    if text.startswith("slow:"):
        await asyncio.sleep(0.3)
        text = text[5:]
    return text, "de" if text else ""


def b64(s: str) -> str:
    return base64.b64encode(s.encode()).decode()


def recv_until(ws, kind: str, limit: int = 20) -> list[dict]:
    got = []
    for _ in range(limit):
        m = json.loads(ws.receive_text())
        got.append(m)
        if m["type"] == kind:
            return got
    raise AssertionError(f"no {kind} in {got}")


def wait_for(pred, seconds: float = 2.0) -> None:
    end = time.time() + seconds
    while time.time() < end:
        if pred():
            return
        time.sleep(0.01)
    raise AssertionError(f"timed out; calls={calls}")


_MISSING = object()


@contextlib.contextmanager
def patched(bridge_module, engine: str = "legacy", profile: str | None = None):
    """A stand-in `bridge` module and the fake STT, put back afterwards: other tests in the same run import the
    real bridge and must not get the stub (or None). `engine` and `profile` stand for the server's ENGINE and
    PROFILE settings: most tests start on the legacy engine and switch, as a browser with a saved choice does."""
    old_bridge, old_stt = sys.modules.get("bridge", _MISSING), main.stt
    old_defaults = main.DEFAULT_ENGINE, main.DEFAULT_PROFILE
    sys.modules["bridge"] = bridge_module
    main.stt = fake_stt
    main.DEFAULT_ENGINE, main.DEFAULT_PROFILE = engine, profile
    try:
        yield
    finally:
        if old_bridge is _MISSING:
            sys.modules.pop("bridge", None)
        else:
            sys.modules["bridge"] = old_bridge
        main.stt = old_stt
        main.DEFAULT_ENGINE, main.DEFAULT_PROFILE = old_defaults


def test_config_playback_turns_the_engines_playback_estimate_off():
    """A browser that sends `config.playback: true` reports playback itself: the engine is told, also an engine made
    by a later `config`. A browser that does not send it (an older page) keeps the estimate."""
    class Reporting(StubEngine):
        def browser_reports_playback(self):
            calls.append(("reports_playback", self.dialect))

    def connect(config):
        calls.clear()
        with patched(types.SimpleNamespace(
                create_engine=lambda send, cfg: Reporting(send, dialect=cfg["dialect"], mode="apertus")), engine="harness"):
            client = TestClient(main.app)
            with client.websocket_connect("/ws") as ws:
                recv_until(ws, "ready")
                ws.send_text(json.dumps(config))
                recv_until(ws, "ready")
                ws.send_text(json.dumps({"type": "config", "dialect": "be"}))  # a later config without the field
                recv_until(ws, "ready")
        return [c for c in calls if c[0] == "reports_playback"]

    assert connect({"type": "config", "mode": "apertus", "dialect": "zh"}) == []
    told = connect({"type": "config", "mode": "apertus", "dialect": "zh", "playback": True})
    assert told and told[0][0] == "reports_playback", told
    assert connect({"type": "config", "mode": "apertus", "dialect": "zh", "playback": "yes"}) == []
    print("config.playback: the engine is told once the browser says it reports playback: ok")


def test_v2_flow_with_stub_engine():
    calls.clear()
    with patched(types.SimpleNamespace(
            create_engine=lambda send, cfg: StubEngine(send, dialect=cfg["dialect"], mode="apertus"))):
        _v2_flow()


def _v2_flow():
    client = TestClient(main.app)  # no `with`: the lifespan (model loading) does not run
    with client.websocket_connect("/ws") as ws:
        first = json.loads(ws.receive_text())
        assert first["type"] == "ready" and first["engine"] == "legacy", first

        ws.send_text(json.dumps({"type": "config", "mode": "apertus", "engine": "harness", "dialect": "zh"}))
        got = recv_until(ws, "fillers")
        ready = next(m for m in got if m["type"] == "ready")
        assert ready["engine"] == "harness" and ready["dialect"] == "zh", ready
        assert ("init", "zh", "apertus") in calls and ("start", "zh") in calls

        # snapshot -> transcript(final=False) + endpoint; nothing is spoken
        ws.send_text(json.dumps({"type": "audio", "turn": 1, "mime": "audio/wav", "data": b64("Was isch d Franchise?"), "final": False}))
        got = recv_until(ws, "endpoint")
        assert got[-1] == {"type": "endpoint", "turn": 1, "hold_ms": 400}, got
        tr = next(m for m in got if m["type"] == "transcript")
        assert tr == {"type": "transcript", "turn": 1, "text": "Was isch d Franchise?", "lang": "de", "final": False}, tr
        wait_for(lambda: ("transcript", 1, "Was isch d Franchise?", "de", False) in calls)

        # commit: the engine speaks
        ws.send_text(json.dumps({"type": "commit", "turn": 1}))
        got = recv_until(ws, "done")
        say = next(m for m in got if m["type"] == "say")
        assert say["mime"] == "audio/wav" and say["text_de"] == "Guten Tag.", say
        assert ("commit", 1) in calls

        # commit right after a slow snapshot: the engine gets the transcript before the commit
        ws.send_text(json.dumps({"type": "audio", "turn": 2, "mime": "audio/wav", "data": b64("slow:Und d Rächnig isch 300 und"), "final": False}))
        ws.send_text(json.dumps({"type": "commit", "turn": 2}))
        got = recv_until(ws, "done")
        assert next(m for m in got if m["type"] == "endpoint")["hold_ms"] == 900  # ends on "und"
        i_t = calls.index(("transcript", 2, "Und d Rächnig isch 300 und", "de", False))
        assert calls.index(("commit", 2)) > i_t, calls

        # resume drops a running snapshot; the final audio of the same turn supersedes it
        ws.send_text(json.dumps({"type": "audio", "turn": 3, "mime": "audio/wav", "data": b64("slow:Mini Franchise"), "final": False}))
        ws.send_text(json.dumps({"type": "resume", "turn": 3}))
        ws.send_text(json.dumps({"type": "audio", "turn": 3, "mime": "audio/wav", "data": b64("Mini Franchise isch 300."), "final": True}))
        wait_for(lambda: ("transcript", 3, "Mini Franchise isch 300.", "de", True) in calls)
        assert ("resume", 3) in calls
        time.sleep(0.4)
        assert not any(c[:2] == ("transcript", 3) and c[4] is False for c in calls), "superseded snapshot reached the engine"

        # a commit whose snapshot was superseded by newer audio is dropped
        ws.send_text(json.dumps({"type": "audio", "turn": 4, "mime": "audio/wav", "data": b64("slow:Was"), "final": False}))
        ws.send_text(json.dumps({"type": "commit", "turn": 4}))
        ws.send_text(json.dumps({"type": "audio", "turn": 4, "mime": "audio/wav", "data": b64("Was zahl i?"), "final": True}))
        wait_for(lambda: ("transcript", 4, "Was zahl i?", "de", True) in calls)
        time.sleep(0.4)
        assert ("commit", 4) not in calls

        ws.send_text(json.dumps({"type": "text", "turn": 5, "text": "Grüezi"}))
        ws.send_text(json.dumps({"type": "playback", "turn": 5, "seq": 1, "kind": "started"}))
        ws.send_text(json.dumps({"type": "interrupt", "turn": 5, "heard": "Grüessech", "spoken_ms": 400}))
        ws.send_text(json.dumps({"type": "reset"}))
        wait_for(lambda: ("reset",) in calls)
        assert ("text", 5, "Grüezi") in calls and ("interrupt", 5, "Grüessech") in calls
        assert ("playback", 5, 1, "started") in calls

        # same engine, new dialect, no set_dialect(): a fresh engine with the new dialect
        ws.send_text(json.dumps({"type": "config", "mode": "apertus", "engine": "harness", "dialect": "be"}))
        recv_until(ws, "fillers")
        assert ("close",) in calls and ("init", "be", "apertus") in calls
    assert calls[-1] == ("close",)
    print("v2 flow with stub engine: ok")


def test_harness_missing_falls_back_to_legacy():
    with patch.dict(os.environ, ENGINE_FALLBACK="legacy"), patched(None):  # import bridge -> ImportError
        with TestClient(main.app).websocket_connect("/ws") as ws:
            json.loads(ws.receive_text())
            ws.send_text(json.dumps({"type": "config", "mode": "apertus", "engine": "harness"}))
            got = recv_until(ws, "ready")
            assert got[-1]["engine"] == "legacy" and any(m["type"] == "error" for m in got), got
    print("missing harness -> legacy fallback: ok")


class FailingStart(StubEngine):
    async def start(self):
        calls.append(("start_failed", self.dialect))
        raise RuntimeError("no dialect voice here")


def test_harness_start_failure_falls_back_to_legacy():
    calls.clear()
    with patch.dict(os.environ, ENGINE_FALLBACK="legacy"), patched(types.SimpleNamespace(
            create_engine=lambda send, cfg: FailingStart(send, dialect=cfg["dialect"], mode="apertus"))):
        with TestClient(main.app).websocket_connect("/ws") as ws:
            json.loads(ws.receive_text())
            ws.send_text(json.dumps({"type": "config", "mode": "apertus", "engine": "harness", "dialect": "bs"}))
            got = recv_until(ws, "error")
            got += recv_until(ws, "ready")
            assert got[-1]["engine"] == "legacy", got
    assert ("start_failed", "bs") in calls and ("close",) in calls  # the half-started engine was closed
    print("harness start failure -> legacy fallback: ok")


def test_harness_is_the_default_engine():
    """Nothing chosen in the browser: the server's engine answers, and that is the harness unless ENGINE says else."""
    import os
    if "ENGINE" not in os.environ:
        assert main.DEFAULT_ENGINE == "harness", main.DEFAULT_ENGINE
    calls.clear()
    with patched(types.SimpleNamespace(
            create_engine=lambda send, cfg: StubEngine(send, dialect=cfg["dialect"], mode="apertus")), engine="harness"):
        client = TestClient(main.app)
        with client.websocket_connect("/ws") as ws:
            got = recv_until(ws, "fillers")
            assert got[0]["type"] == "ready" and got[0]["engine"] == "harness", got[0]
            ws.send_text(json.dumps({"type": "config", "mode": "apertus"}))  # a fresh browser names no engine
            assert json.loads(ws.receive_text())["engine"] == "harness"
            ws.send_text(json.dumps({"type": "text", "turn": 1, "text": "Was ist die Franchise?"}))
            wait_for(lambda: ("text", 1, "Was ist die Franchise?") in calls)
        assert client.get("/api/health").json()["engine"] == "harness"
    assert [c for c in calls if c[0] == "init"] == [("init", main.DEFAULT_DIALECT if main.DEFAULT_DIALECT in main.DIALECTS else "be", "apertus")]
    print("harness engine by default: ok")


def test_profile_reaches_the_engine():
    """The engine exists before the page's `config` arrives: a profile named there must still reach it, a
    profile named by the server (PROFILE) is there from the start, and null logs the customer out."""
    calls.clear()
    seen: list[str | None] = []

    def create(send, cfg):
        seen.append(cfg.get("profile_token"))
        return StubEngine(send, dialect=cfg["dialect"], mode="apertus")

    with patched(types.SimpleNamespace(create_engine=create), engine="harness"):
        client = TestClient(main.app)
        with client.websocket_connect("/ws") as ws:
            recv_until(ws, "fillers")
            ws.send_text(json.dumps({"type": "config", "mode": "apertus", "profile_token": "lea"}))
            recv_until(ws, "ready")
            ws.send_text(json.dumps({"type": "config", "mode": "apertus"}))  # no word about the profile: it stays
            recv_until(ws, "ready")
            ws.send_text(json.dumps({"type": "config", "mode": "apertus", "profile_token": None}))
            recv_until(ws, "ready")
            ws.send_text(json.dumps({"type": "config", "mode": "apertus", "profile_token": "anna", "dialect": "zh"}))
            recv_until(ws, "fillers")
    assert seen == [None, "anna"], seen  # the second engine (another dialect, no set_dialect on the stub) starts with it
    assert [c for c in calls if c[0] == "profile"] == [("profile", "lea"), ("profile", None), ("profile", "anna")], calls
    seen.clear()
    with patched(types.SimpleNamespace(create_engine=create), engine="harness", profile="lea"):
        client = TestClient(main.app)
        with client.websocket_connect("/ws") as ws:
            recv_until(ws, "fillers")
    assert seen == ["lea"], seen
    print("profile from config and PROFILE: ok")


def test_legacy_session_snapshot_rules():
    sent: list[dict] = []
    ran: list[tuple] = []

    async def send(**m):
        sent.append(m)

    async def run():
        s = main.Session(send)

        async def fake_run_turn(turn, text, lang):
            ran.append((turn, text, lang))
        s.run_turn = fake_run_turn
        await s.on_transcript(1, "Was isch d Franchise?", "de", False)
        assert ran == [] and s.snapshot == (1, "Was isch d Franchise?", "de")  # nothing runs before commit
        await s.on_commit(1)
        await asyncio.sleep(0)
        assert ran == [(1, "Was isch d Franchise?", "de")]
        await s.on_transcript(2, "Mini", "de", False)
        await s.on_resume(2)
        await s.on_commit(2)  # nothing left to commit
        assert sent[-1] == {"type": "done", "turn": 2}
        await s.on_transcript(3, "Mini Franchise isch 300.", "de", True)  # final runs at once
        await asyncio.sleep(0)
        assert ran[-1] == (3, "Mini Franchise isch 300.", "de")
        await s.close()
    asyncio.run(run())
    print("legacy snapshot/commit rules: ok")


def test_engine_caption():
    """An engine with `caption` cleans the caption itself (the harness: css_harness.sanitize); it still gets the
    transcript with number words as digits, and the endpoint hold is read from that."""
    calls.clear()

    class CaptionEngine(StubEngine):
        @staticmethod
        def caption(text):
            return text.replace("CH9300762011623852957", "[Nummer entfernt]")

    with patched(types.SimpleNamespace(create_engine=lambda send, cfg: CaptionEngine(send, dialect=cfg["dialect"],
                                                                                     mode="apertus")), engine="harness"):
        client = TestClient(main.app)
        with client.websocket_connect("/ws") as ws:
            recv_until(ws, "fillers")
            heard = "IBAN CH9300762011623852957, Franchise dreihundert"
            ws.send_text(json.dumps({"type": "audio", "turn": 1, "mime": "audio/wav", "data": b64(heard), "final": False}))
            got = recv_until(ws, "endpoint")
            tr = next(m for m in got if m["type"] == "transcript")
            assert tr["text"] == "IBAN [Nummer entfernt], Franchise 300", tr
            assert got[-1]["hold_ms"] == 900, got  # ends in a number: the caller may go on
            wait_for(lambda: ("transcript", 1, "IBAN CH9300762011623852957, Franchise 300", "de", False) in calls)
    print("engine caption: ok")


def test_hold_ms():
    assert main.hold_ms("Was isch d Franchise?") == 400
    assert main.hold_ms("Mini Franchise isch 300") == 900
    assert main.hold_ms("Mini Franchise isch dreihundert und") == 900
    assert main.hold_ms("Aber äh") == 900
    assert main.hold_ms("Franchise") == 550
    assert main.hold_ms("") == 900
    print("endpoint hold: ok")


def test_invalid_frames_keep_call_until_limit():
    with patched(None), TestClient(main.app).websocket_connect("/ws") as ws:
        recv_until(ws, "ready")
        for send in (lambda: ws.send_text("{"), lambda: ws.send_bytes(b"binary"), lambda: ws.send_json([]),
                     lambda: ws.send_json({"type": "unknown"}), lambda: ws.send_json({"type": "commit", "turn": "x"}),
                     lambda: ws.send_json({"type": "config", "mode": {}})):
            send()
            assert ws.receive_json()["code"] == "invalid_message"
            ws.send_json({"type": "config"})
            assert ws.receive_json()["type"] == "ready"
        for i in range(main.MAX_BAD_FRAMES):
            ws.send_json({"type": []})
            assert ws.receive_json()["code"] == "invalid_message"
        assert ws.receive()["code"] == 1003


def test_start_failure_closes_without_fallback():
    with patched(types.SimpleNamespace(create_engine=lambda send, cfg: FailingStart(send, dialect="be", mode="apertus")),
                 engine="harness"), patch.dict(os.environ, ENGINE_FALLBACK=""):
        with TestClient(main.app).websocket_connect("/ws") as ws:
            assert recv_until(ws, "error")[-1]["code"] == "engine_unavailable"
            assert ws.receive()["code"] == 1011


def test_client_controls_and_trusted_header():
    for allow, headers, expected in (("0", {}, "server"), ("0", {"X-Voicebot-Profile-Token": "trusted"}, "trusted"),
                                     ("1", {"X-Voicebot-Profile-Token": "trusted"}, "trusted"),
                                     ("1", {"X-Voicebot-Profile-Token": ""}, None)):  # gateway: anonymous
        calls.clear()
        seen = []

        def create(send, cfg):
            seen.append(cfg["profile_token"])
            return StubEngine(send, dialect=cfg["dialect"], mode="apertus")

        with patch.dict(os.environ, ALLOW_CLIENT_CONTROLS=allow, MODE="claude"), patch.object(main, "claude", object()), \
             patched(types.SimpleNamespace(create_engine=create), engine="harness", profile="server"):
            with TestClient(main.app).websocket_connect("/ws", headers=headers) as ws:
                assert recv_until(ws, "fillers")[0]["mode"] == "apertus"
                ws.send_json({"type": "config", "engine": "legacy", "mode": "claude", "profile_token": "browser"})
                ready = recv_until(ws, "ready")[-1]
                assert ready["mode"] == ("claude" if allow == "1" else "apertus")
                assert ready["engine"] == ("legacy" if allow == "1" else "harness")
        assert seen == [expected] and not any(c[0] == "profile" for c in calls)
    with patched(None), patch.dict(os.environ, MODE="claude"), patch.object(main, "claude", object()):
        with TestClient(main.app).websocket_connect("/ws") as ws:
            assert ws.receive_json()["mode"] == "claude"


def test_intro_does_not_hold_up_config():
    class Intro(StubEngine):
        async def intro_audio(self, text):
            await asyncio.sleep(0.2)
            return ""

    with patched(types.SimpleNamespace(create_engine=lambda send, cfg: Intro(send, dialect="be", mode="apertus")),
                 engine="harness"), TestClient(main.app).websocket_connect("/ws") as ws:
        recv_until(ws, "fillers")
        ws.send_json({"type": "hello"})
        ws.send_json({"type": "config"})
        assert ws.receive_json()["type"] == "ready"
        assert ws.receive_json()["type"] == "intro"


def test_caption_hides_identifiers_before_engine():
    calls.clear()
    words = "Meine IBAN ist CH93 0076 2011 6238 5295 7. Geboren am 03.04.1980."
    with patched(types.SimpleNamespace(create_engine=lambda send, cfg: StubEngine(send, dialect="be", mode="apertus")),
                 engine="harness"), TestClient(main.app).websocket_connect("/ws") as ws:
        recv_until(ws, "fillers")
        ws.send_json({"type": "audio", "turn": 1, "final": False, "data": b64(words)})
        caption = recv_until(ws, "transcript")[-1]["text"]
        assert "CH93" not in caption and "0076" not in caption and "1980" not in caption
        wait_for(lambda: ("transcript", 1, words, "de", False) in calls)


def test_legacy_voice_sessions_can_speak_concurrently():
    async def run():
        entered = asyncio.Event()

        async def render(text, lang, dialect):
            if text == "first":
                await asyncio.wait_for(entered.wait(), 1)
            else:
                entered.set()
            return text

        first, second = main.Session(None), main.Session(None)
        with patch.object(main, "TTS", "css-tts"), patch.object(main, "speak", render):
            assert await asyncio.gather(first.speak("first", "de"), second.speak("second", "de")) == ["first", "second"]
    asyncio.run(run())


def test_snapshot_failure_is_reported_once_on_commit():
    calls.clear()
    with patched(types.SimpleNamespace(create_engine=lambda send, cfg: StubEngine(send, dialect="be", mode="apertus")),
                 engine="harness"), TestClient(main.app).websocket_connect("/ws") as ws:
        recv_until(ws, "fillers")
        ws.send_json({"type": "audio", "turn": 3, "final": False, "data": "?"})
        ws.send_json({"type": "commit", "turn": 3})
        frames = recv_until(ws, "done")
        assert [m["type"] for m in frames] == ["error", "done"]
        assert frames[0]["code"] == "stt_failed" and frames[0]["turn"] == 3
        assert ("commit", 3) not in calls
        ws.send_json({"type": "audio", "turn": 3, "final": False, "data": b64("retry")})
        ws.send_json({"type": "commit", "turn": 3})
        assert all(m["type"] != "error" for m in recv_until(ws, "done"))
        assert ("commit", 3) in calls


def test_stt_admission_orders_calls_and_drops_superseded_snapshots():
    async def run():
        entered, release = asyncio.Event(), asyncio.Event()
        decoded = []
        sent = []

        async def stt(audio, mime):
            decoded.append(audio.decode())
            if audio == b"running":
                entered.set()
                await release.wait()
            return audio.decode(), "de"

        async def send(**frame):
            sent.append(frame)

        conns = [main.Connection(None) for _ in range(6)]
        for c in conns:
            c.engine, c.send = StubEngine(send, dialect="be", mode="apertus"), send

        async def audio(i, words, final):
            await conns[i].handle({"type": "audio", "turn": i, "final": final, "data": b64(words)})
            await asyncio.sleep(0)

        queue = main.STTDispatcher(1, 2)
        with patch.object(main, "stt", stt), patch.object(main, "STT_QUEUE", queue):
            await audio(0, "running", False)
            await entered.wait()
            await audio(1, "superseded", False)
            await audio(1, "snapshot", False)
            await audio(2, "final", True)
            assert queue.depth == 2
            await audio(5, "admitted final", True)  # displaces only the queued snapshot
            await conns[1].commit(1)
            assert next(m for m in sent if m.get("turn") == 1)["code"] == "busy"
            await audio(3, "excess final", True)
            assert [m["type"] for m in sent if m.get("turn") == 3] == ["status", "error", "done"]
            assert next(m for m in sent if m["type"] == "error")["code"] == "busy"
            await audio(4, "excess snapshot", False)
            assert not any(m.get("turn") == 4 for m in sent)
            release.set()
            await asyncio.gather(*(c.stt_task for c in conns))
            await conns[4].commit(4)
            assert ("transcript", 4, "excess snapshot", "de", True) in calls
        assert decoded == ["running", "final", "admitted final", "excess snapshot"] and queue.depth == 0
    asyncio.run(asyncio.wait_for(run(), 3))


def test_committing_a_snapshot_promotes_only_its_turn():
    async def run(commit_before_enqueue):
        calls.clear()
        release = asyncio.Event()
        decoded = []

        async def stt(audio, mime):
            decoded.append(audio.decode())
            await release.wait()
            return audio.decode(), "de"

        conns = [main.Connection(None) for _ in range(5)]
        for c in conns:
            c.send = AsyncMock()
            c.engine = StubEngine(c.send, dialect="be", mode="apertus")

        async def audio(i, final=False):
            await conns[i].handle({"type": "audio", "turn": i, "final": final, "data": b64(str(i))})
            await asyncio.sleep(0)

        with patch.object(main, "STT_QUEUE", main.STTDispatcher(1, 3)), patch.object(main, "stt", stt):
            await audio(0)
            await audio(1)
            if commit_before_enqueue:
                await audio(3)
                await conns[2].handle({"type": "audio", "turn": 2, "final": False, "data": b64("2")})
            else:
                await audio(2)
                await audio(3)
            await conns[1].handle({"type": "commit", "turn": 99})
            await conns[2].handle({"type": "commit", "turn": 2})
            await audio(4, final=True)
            release.set()
            await asyncio.gather(*(job for c in conns for job in c.jobs))
        assert decoded == ["0", "2", "4", "1"]
        assert conns[3].snapshot_errors == {3: "busy"}
        assert ("transcript", 2, "2", "de", False) in calls and ("commit", 2) in calls

    for before_enqueue in (False, True):
        asyncio.run(asyncio.wait_for(run(before_enqueue), 3))


def test_readiness_during_startup_and_dependency_failure():
    loaded = threading.Event()
    model = types.SimpleNamespace(name="mlx", device="test")
    state = {"fewshot_loaded": True}
    gateway = types.SimpleNamespace(available=lambda: True)
    deps = types.SimpleNamespace(llm=types.SimpleNamespace(gateways=[gateway]))
    bridge = types.SimpleNamespace(build_deps=lambda: deps, readiness=lambda: state)

    def load():
        assert loaded.wait(5)
        return model

    detector = types.SimpleNamespace(name="fake-detector")  # the language detector loads beside it, never the real one
    detected = threading.Event()

    def load_detector():
        assert detected.wait(5)
        return detector

    with patched(bridge, engine="harness"), patch.object(main, "load_whisper", load), \
         patch.object(main.lang_id, "load", load_detector), \
         patch.object(main, "STT", "local"), patch.object(main, "voice_available", AsyncMock(return_value=True)), \
         patch.object(main, "close_shared", AsyncMock()) as close_shared:
        with TestClient(main.app) as client:
            try:
                assert client.get("/api/live").json() == {"status": "live"}
                cold = client.get("/api/ready")
                assert cold.status_code == 503 and cold.json()["status"] == "not_ready"
                assert cold.json()["stt_loading"] and not cold.json()["stt_loaded"]
                assert set(client.get("/api/health").json()) == {"status", "models", "claude", "apertus_base", "stt", "engine"}
                loaded.set()
                time.sleep(0.2)  # speech-to-text is loaded, the language detector is not yet
                assert client.get("/api/ready").status_code == 503
                detected.set()
                wait_for(lambda: client.get("/api/ready").status_code == 200)
                ready = client.get("/api/ready").json()
                assert ready["status"] == "ready" and ready["stt_queue_depth"] == 0 and ready["stt_loaded"]
                assert main.LANG_DETECTOR is detector
                for field in ["fewshot_loaded", "gateway_configured", "voice_available", "harness_deps", "queue_available"]:
                    assert ready[field]
                state["fewshot_loaded"] = False
                without_examples = client.get("/api/ready")
                assert without_examples.status_code == 200 and not without_examples.json()["fewshot_loaded"]
                state["fewshot_needed"] = False
                assert client.get("/api/ready").status_code == 200
                state["fewshot_loaded"] = state["fewshot_needed"] = True
                deps.llm.gateways.clear()
                assert client.get("/api/ready").json()["gateway_configured"] is False
                deps.llm.gateways.append(gateway)
                main.voice_available.return_value = False
                assert client.get("/api/ready").status_code == 503
                assert client.get("/api/live").status_code == 200
            finally:
                loaded.set()
        close_shared.assert_awaited_once()
        assert main.http.is_closed and main.whisper is None


def test_the_harness_has_a_voice_only_through_css_tts():
    async def run():
        with patch.object(main, "TTS", "elevenlabs"), patch.object(main, "ELEVEN_KEY", "key"):
            assert not await main.voice_available(True)  # ElevenLabs is the legacy engine's voice
            assert await main.voice_available(False)

    asyncio.run(run())


def test_css_voice_probe_fits_the_java_readiness_deadline():
    async def run():
        response = main.httpx.Response(200, request=main.httpx.Request("GET", "http://tts.test/health"),
                                       json={"status": "ready", "default_voice": "dev"})
        with patch.object(main, "TTS", "css-tts"), patch.object(main.http, "get", AsyncMock(return_value=response)) as get:
            assert await main.voice_available(False)
            assert get.await_args.kwargs["timeout"] == 0.4

    asyncio.run(run())


def test_legacy_deadlines_use_the_swiss_calendar_day():
    async def run():
        session = main.Session(AsyncMock())
        session.alarm = AsyncMock(return_value=None)
        session.say_fixed = AsyncMock()
        instant = datetime(2026, 11, 30, 23, 30, tzinfo=UTC)
        with patch("css_deps.clock.datetime") as time, patch.object(main, "change_reply", return_value=("de", [])) as reply:
            time.now.side_effect = lambda tz: instant.astimezone(tz)
            await session.run_turn(1, "Wann kann ich die Franchise ändern?", "de")
            assert reply.call_args.args[2] == date(2026, 12, 1)
    asyncio.run(run())


class FakeDialectID:
    """Stands in for dialect_id.load(): the 'audio' (fake decode_wav returns the text) names the turn's dialect."""
    name, device = "fake-v5", "test"

    def __init__(self):
        from dialect_id import Policy
        self.labels = ("Bern", "Zürich", "Other")
        self.policy = Policy.most_heard(self.labels)
        self.scored: list[str] = []
        self.threads: set[str] = set()

    def score(self, text):
        import numpy as np
        from dialect_id import TurnScore
        self.scored.append(text)
        self.threads.add(threading.current_thread().name)
        hit = next((i for i, w in enumerate(("Bärn", "Züri")) if w in text), 2)
        z = np.full(3, -4.0)
        z[hit] = 0.0
        return TurnScore(z - np.log(np.exp(z).sum()), 10, 1.0, 1.0)

    def call(self):
        from dialect_id import CallDialect
        return CallDialect(self.labels, self.policy)


class DialectStubEngine(StubEngine):
    async def on_dialect_id(self, turn, decision):
        calls.append(("dialect_id", turn, decision["dialect"], decision["turns"], decision["current"]))

    async def set_dialect(self, dialect):
        calls.append(("set_dialect", dialect))
        self.dialect = dialect


async def fake_stt_lang(audio: bytes, mime: str):
    """'fr:' marks a turn speech-to-text heard as French."""
    text = audio.decode()
    return (text[3:], "fr") if text.startswith("fr:") else (text, "de" if text else "")


def _snapshot_turn(ws, turn, text):
    ws.send_text(json.dumps({"type": "audio", "turn": turn, "mime": "audio/wav", "data": b64(text), "final": False}))
    recv_until(ws, "endpoint")
    ws.send_text(json.dumps({"type": "commit", "turn": turn}))
    return recv_until(ws, "done")


def test_dialect_id_switches_to_the_dialect_heard_most():
    calls.clear()
    fake = FakeDialectID()
    bridge = types.SimpleNamespace(create_engine=lambda send, cfg: DialectStubEngine(send, dialect=cfg["dialect"], mode="apertus"))
    with patched(bridge), patch.object(main, "stt", fake_stt_lang), patch.object(main, "DIALECT_MODEL", fake), \
         patch.object(main, "decode_wav", lambda raw: raw.decode()):
        client = TestClient(main.app)
        with client.websocket_connect("/ws") as ws:
            recv_until(ws, "ready")
            ws.send_text(json.dumps({"type": "config", "mode": "apertus", "engine": "harness", "dialect": "zh"}))
            recv_until(ws, "fillers")
            # a snapshot is scored only once its turn is committed; a resumed one never
            ws.send_text(json.dumps({"type": "audio", "turn": 1, "mime": "audio/wav", "data": b64("Grüessech Bärn"), "final": False}))
            recv_until(ws, "endpoint")
            ws.send_text(json.dumps({"type": "resume", "turn": 1}))
            time.sleep(0.2)
            assert fake.scored == []
            # the first German turn already switches the voice: no question, same conversation, no new engine
            ws.send_text(json.dumps({"type": "audio", "turn": 1, "mime": "audio/wav", "data": b64("Grüessech Bärn, wie geits"), "final": True}))
            got = recv_until(ws, "dialect_heard")
            heard = got[-1]
            assert heard == {"type": "dialect_heard", "turn": 1, "dialect": "be", "previous": "zh",
                             "confidence": heard["confidence"], "switch": "auto"}, heard
            assert ("dialect_id", 1, "be", 1, "zh") in calls and ("set_dialect", "be") in calls
            assert not any(m["type"] == "ready" for m in got) and sum(c[0] == "init" for c in calls) == 1
            assert fake.scored == ["Grüessech Bärn, wie geits"] and fake.threads == {"dialect-id_0"}
            # French turns are not fed; the same dialect again changes nothing
            _snapshot_turn(ws, 2, "fr:Bonjour Züri")
            _snapshot_turn(ws, 3, "Bärn")
            wait_for(lambda: ("dialect_id", 3, "be", 2, "be") in calls)
            assert calls.count(("set_dialect", "be")) == 1
            # over the whole conversation: Zürich takes over only once it is heard more than Bern
            _snapshot_turn(ws, 4, "Züri")
            wait_for(lambda: any(c[:2] == ("dialect_id", 4) for c in calls))
            _snapshot_turn(ws, 5, "Züri")
            wait_for(lambda: any(c[:2] == ("dialect_id", 5) for c in calls))
            assert ("set_dialect", "zh") not in calls  # 2 against 2: a tie keeps the dialect in use
            ws.send_text(json.dumps({"type": "audio", "turn": 6, "mime": "audio/wav", "data": b64("Züri"), "final": False}))
            recv_until(ws, "endpoint")
            ws.send_text(json.dumps({"type": "commit", "turn": 6}))
            heard = recv_until(ws, "dialect_heard")[-1]
            assert (heard["dialect"], heard["previous"], heard["turn"]) == ("zh", "be", 6), heard
            assert fake.scored == ["Grüessech Bärn, wie geits", "Bärn", "Züri", "Züri", "Züri"]
            # reset: a new conversation, new evidence
            ws.send_text(json.dumps({"type": "reset"}))
            wait_for(lambda: ("reset",) in calls)
            _snapshot_turn(ws, 7, "Bärn")
            wait_for(lambda: ("dialect_id", 7, "be", 1, "zh") in calls)
    print("dialect-id: the voice takes the dialect heard most over the conversation, without asking: ok")


def test_dialect_id_does_not_count_a_merged_turn_twice():
    """The caller went on after a commit: the browser interrupts the turn with nothing spoken and sends its audio
    again inside the next one. The first turn's evidence is dropped, so two utterances never count as three."""
    calls.clear()
    fake = FakeDialectID()
    bridge = types.SimpleNamespace(create_engine=lambda send, cfg: DialectStubEngine(send, dialect=cfg["dialect"], mode="apertus"))
    with patched(bridge), patch.object(main, "stt", fake_stt_lang), patch.object(main, "DIALECT_MODEL", fake), \
         patch.object(main, "decode_wav", lambda raw: raw.decode()):
        client = TestClient(main.app)
        with client.websocket_connect("/ws") as ws:
            recv_until(ws, "ready")
            ws.send_text(json.dumps({"type": "config", "mode": "apertus", "engine": "harness", "dialect": "zh"}))
            recv_until(ws, "fillers")
            _snapshot_turn(ws, 1, "Züri")
            wait_for(lambda: ("dialect_id", 1, "zh", 1, "zh") in calls)
            ws.send_text(json.dumps({"type": "interrupt", "turn": 1, "heard": "", "spoken_ms": 0}))
            _snapshot_turn(ws, 2, "Züri und no meh")  # turn 1's audio again, with more
            wait_for(lambda: any(c[:2] == ("dialect_id", 2) for c in calls))
            assert ("dialect_id", 2, "zh", 1, "zh") in calls, calls  # one turn of evidence, not two
            # an interrupt of an answer that was heard is a barge-in: the evidence stays
            _snapshot_turn(ws, 3, "Bärn")
            wait_for(lambda: any(c[:2] == ("dialect_id", 3) for c in calls))
            ws.send_text(json.dumps({"type": "interrupt", "turn": 3, "heard": "Ihre Franchise", "spoken_ms": 900}))
            _snapshot_turn(ws, 4, "Bärn")
            wait_for(lambda: ("dialect_id", 4, "be", 3, "zh") in calls)  # Bern 2 : Zürich 1
            wait_for(lambda: ("set_dialect", "be") in calls)
            # after turn 3 (1 against 1) a tie kept Zürich: the switch came with turn 4
            assert calls.index(("set_dialect", "be")) > calls.index(("dialect_id", 4, "be", 3, "zh")), calls
    print("dialect-id: a merged turn is not counted twice: ok")


def test_dialect_id_backlog_slot_is_freed_by_the_worker_not_by_cancelling():
    import concurrent.futures
    gate = threading.Event()
    slow = FakeDialectID()
    real_score = slow.score
    slow.score = lambda text: (gate.wait(5), real_score(text))[1]
    sem = threading.BoundedSemaphore(1)
    with patch.object(main, "DIALECT_MODEL", slow), patch.object(main, "DIALECT_BACKLOG", sem), \
         patch.object(main, "decode_wav", lambda raw: raw.decode()):
        sem.acquire()
        job = main.DIALECT_POOL.submit(main.dialect_scores, b64("Bärn"), lambda: True)  # stale: skipped
        assert job.result(5) is None and sem.acquire(blocking=False)  # ... and its slot is back
        job = main.DIALECT_POOL.submit(main.dialect_scores, b64("Bärn"))

        async def cancelled_waiter():
            waiter = asyncio.ensure_future(asyncio.shield(asyncio.wrap_future(job)))
            await asyncio.sleep(0.05)
            waiter.cancel()
        asyncio.run(cancelled_waiter())
        assert not job.cancelled() and not sem.acquire(blocking=False)  # still held while the worker has the audio
        gate.set()
        assert job.result(5) is not None
        assert sem.acquire(timeout=2)
    print("dialect-id: backlog slots are freed by the worker: ok")


def test_dialect_id_does_not_load_when_the_start_is_cancelled():
    async def run():
        async def slow_stt():
            await asyncio.sleep(10)
        stt = asyncio.ensure_future(slow_stt())
        loaded = []
        with patch.object(main, "stt_loading", stt), patch.object(main, "load_dialect_id", lambda: loaded.append(1)):
            warm = asyncio.ensure_future(main.warm_dialect_id())
            await asyncio.sleep(0.01)
            stt.cancel()  # shutdown while speech-to-text loads
            await asyncio.gather(warm, return_exceptions=True)
        assert loaded == [], "the dialect model must not start loading on the way out"
    asyncio.run(run())
    print("dialect-id: no load during shutdown: ok")


def test_dialect_id_off_changes_nothing():
    calls.clear()
    bridge = types.SimpleNamespace(create_engine=lambda send, cfg: DialectStubEngine(send, dialect=cfg["dialect"], mode="apertus"))
    assert main.DIALECT_MODEL is None and not main.DIALECT_ID  # the default: DIALECT_ID unset
    with patched(bridge):
        client = TestClient(main.app)
        with client.websocket_connect("/ws") as ws:
            recv_until(ws, "ready")
            ws.send_text(json.dumps({"type": "config", "mode": "apertus", "engine": "harness", "dialect": "zh"}))
            recv_until(ws, "fillers")
            for turn in (1, 2, 3, 4):
                got = _snapshot_turn(ws, turn, "Bärn")
                assert not any(m["type"] == "dialect_heard" for m in got)
        assert not any(c[0] == "dialect_id" for c in calls)
        with patch.object(main, "voice_available", AsyncMock(return_value=True)):
            assert "dialect_id" not in client.get("/api/ready").json()


def test_dialect_id_in_readiness():
    fake = FakeDialectID()
    with patch.object(main, "DIALECT_ID", True), patch.object(main, "DIALECT_MODEL", None), \
         patch.object(main, "dialect_id_failed", True), patch.object(main, "voice_available", AsyncMock(return_value=True)):
        info = TestClient(main.app).get("/api/ready").json()["dialect_id"]
        assert info["enabled"] and not info["loaded"] and info["failed"] and info["policy"] is None
    with patch.object(main, "DIALECT_ID", True), patch.object(main, "DIALECT_MODEL", fake), \
         patch.object(main, "voice_available", AsyncMock(return_value=True)):
        response = TestClient(main.app).get("/api/ready")
        info = response.json()["dialect_id"]
        assert info["loaded"] and info["model"] == "fake-v5" and info["policy"] == {"allow": ["Bern", "Zürich"], "tau": 0.0, "min_turns": 1}
        assert "dialect_id" not in [k for k, v in response.json().items() if v is False]  # optional: never a failed check


def test_echo_ratio_tells_the_voice_from_the_caller():
    de = ("Die Franchise ist der Betrag, den Sie selbst bezahlen. Bei Ihnen sind das 300 Franken pro Jahr. "
          "Möchten Sie wissen, wie der Selbstbehalt funktioniert?")
    ch = ("D Franchise isch dr Betrag, wo Sie sälber zahle. Bi Ihne sind das 300 Franke im Jahr. "
          "Wänd Sie wüsse, wie dr Selbstbehalt funktioniert?")
    said = [ch, de]
    # Whisper's Standard German of the dialect voice: echo
    assert main.echo_ratio("Die Franchise ist der Betrag, den Sie selber zahlen.", said) >= main.ECHO_RATIO
    assert main.echo_ratio("Bei Ihnen sind das dreihundert Franken im Jahr.", said) >= main.ECHO_RATIO
    # the caller: same words, own sentence; a repeated part with a question; short answers
    for caller in ("Was ist die Franchise?", "Was heisst das, die Franchise ist 300 Franken?",
                   "Ich habe gehört, die Franchise ist der Betrag. Wie hoch ist sie bei mir?",
                   "Ja, wie funktioniert der Selbstbehalt?", "Ja", "Ja bitte, gerne"):
        assert main.echo_ratio(caller, said) < main.ECHO_RATIO, caller
    # what callers say next: the end of the answer turned into a question, the amounts said back, a yes with the
    # words of the question. These must be answered, so short transcripts and runs of two words do not count.
    for caller in ("Warum 300 Franken pro Jahr?", "Ja, wie der Selbstbehalt funktioniert.",
                   "300 Franken und 700 Franken?", "Also 300 Franken pro Jahr, und was kommt dann noch dazu?"):
        assert main.echo_ratio(caller, said) < main.ECHO_RATIO, caller
    # as heard on the hosted prototype on 5 Dec, when the answer's own audio came back: the start garbled, "10%"
    # for "10 Prozent", the rest word for word. It was answered again, and that answer too.
    answer = ("Sie zahlen zuerst den offenen Teil Ihrer Franchise und danach 10 Prozent Selbstbehalt auf den Rest. "
              "Wie hoch ist die Rechnung, und wie hoch ist Ihre Franchise?")
    heard = ("Ski, Salon, Zerstauf, Nitteil, Wahl, Franchise und danach 10% Selbstbehalt auf den Rest. "
             "Wie hoch ist die Rechnung und wie hoch ist Ihre Franchise?")
    assert main.echo_ratio(heard, ["", answer]) >= main.ECHO_RATIO
    # the greeting came back too, and got an out-of-scope reply: all of what is spoken is remembered, not the caption
    c = main.Connection(types.SimpleNamespace(headers={}))
    c.note_said(dict(type="intro", text=main.INTRO_TEXT, audio="UklGRg==",
                     spoken="Hey, i bi Cassie, dr KI-Assistänt vor CSS. Wie cha-n-i dir häufe?"))
    greeting = "Hey, ich bin Cassie, der KI-Assistent der CSS. Wie kann ich dir helfen?"
    assert main.echo_ratio(greeting, c.recent_said(1)) >= main.ECHO_RATIO
    assert main.echo_ratio("Hey Cassie, kannst du mir bei meiner Rechnung helfen?", c.recent_said(1)) < main.ECHO_RATIO
    print("echo ratio: ok")


class EchoEngine(StubEngine):
    async def on_commit(self, turn):
        calls.append(("commit", turn))
        await self.send(type="say", turn=turn, layer="deep", seq=1, mime="audio/wav", audio="UklGRg==", last=True,
                        text="D Franchise isch dr Betrag, wo Sie sälber zahle.",
                        text_de="Die Franchise ist der Betrag, den Sie selbst bezahlen.")
        await self.send(type="done", turn=turn)


def test_own_voice_is_not_answered():
    """The answer played through the loudspeaker comes back through the microphone: neither a final turn nor a
    snapshot of it reaches the engine as words or shows a caption; the caller's own question still does."""
    calls.clear()
    with patched(types.SimpleNamespace(
            create_engine=lambda send, cfg: EchoEngine(send, dialect=cfg["dialect"], mode="apertus")),
            engine="harness"):
        client = TestClient(main.app)
        with client.websocket_connect("/ws") as ws:
            recv_until(ws, "fillers")
            q1 = "Was ist die Franchise?"
            ws.send_text(json.dumps({"type": "audio", "turn": 1, "mime": "audio/wav", "data": b64(q1), "final": False}))
            recv_until(ws, "endpoint")
            ws.send_text(json.dumps({"type": "commit", "turn": 1}))
            recv_until(ws, "done")
            ws.send_text(json.dumps({"type": "playback", "turn": 1, "seq": 1, "kind": "finished"}))
            # a final turn that is the echo: no caption, the engine gets no words (and no language)
            echo = "Die Franchise ist der Betrag, den Sie selber zahlen."
            ws.send_text(json.dumps({"type": "audio", "turn": 2, "mime": "audio/wav", "data": b64(echo), "final": True}))
            wait_for(lambda: any(c[:2] == ("transcript", 2) for c in calls))
            assert ("transcript", 2, "", "", True) in calls, calls
            # a snapshot that is the echo, then its commit: nothing for the engine to answer
            ws.send_text(json.dumps({"type": "audio", "turn": 3, "mime": "audio/wav", "data": b64(echo), "final": False}))
            got = recv_until(ws, "endpoint")
            assert ("transcript", 3, "", "", False) in calls, calls
            assert not any(m["type"] == "transcript" for m in got), got
            # the caller, with some of the same words: answered as before
            q = "Ich habe gehört, die Franchise ist der Betrag. Wie hoch ist sie bei mir?"
            ws.send_text(json.dumps({"type": "audio", "turn": 4, "mime": "audio/wav", "data": b64(q), "final": True}))
            got = recv_until(ws, "transcript")
            assert got[-1]["turn"] == 4 and got[-1]["text"] == q, got
            wait_for(lambda: ("transcript", 4, q, "de", True) in calls)
            assert not any(m.get("type") == "transcript" and m.get("turn") in (2, 3) for m in got), got
    print("own voice is not answered: ok")


def test_echo_memory_expires_and_stays_small():
    """A sentence reported finished more than ECHO_AFTER_S ago is no longer an echo; a turn is never compared with
    its own answer; a call without playback reports keeps at most ECHO_KEEP sentences."""
    c = main.Connection(types.SimpleNamespace(headers={}))
    de = "Die Franchise ist der Betrag, den Sie selbst bezahlen."
    c.note_said(dict(type="say", turn=1, seq=1, text="D Franchise isch dr Betrag.", text_de=de, audio="UklGRg=="))
    c.note_said(dict(type="say", turn=1, seq=2, text="Text only.", text_de="Nur Text.", audio=None))  # no sound: no echo
    assert len(c.said) == 1 and c.recent_said(1) == []  # turn 1's own answer comes after its transcript
    assert main.echo_ratio(de, c.recent_said(2)) >= main.ECHO_RATIO
    c.heard_out(1, 1)  # the browser: finished
    now = time.monotonic()
    with patch.object(main.time, "monotonic", lambda: now + main.ECHO_AFTER_S - 1):
        assert c.recent_said(2)  # still echoing
    with patch.object(main.time, "monotonic", lambda: now + main.ECHO_AFTER_S + 1):
        assert c.recent_said(2) == [] and c.said == {}  # expired and forgotten
    for seq in range(main.ECHO_KEEP + 10):
        c.note_said(dict(type="say", turn=5, seq=seq, text="x", text_de="y", audio="UklGRg=="))
    assert len(c.said) == main.ECHO_KEEP and (5, 0) not in c.said
    c.heard_out("5")  # a turn of the wrong type changes nothing (the frame check rejects it before anyway)
    assert all(v[0] > now + main.ECHO_AFTER_S + 1 for v in c.said.values())
    print("echo memory expires: ok")


if __name__ == "__main__":
    tests = [fn for name, fn in globals().items() if name.startswith("test_")]
    for test in tests:
        test()
    print(f"{len(tests)} WebSocket checks passed")


class GatedStubEngine(DialectStubEngine):
    standard = False

    async def set_standard(self, on):
        calls.append(("set_standard", on))
        self.standard = on

    def mark_standard(self, on):
        calls.append(("mark_standard", on))
        self.standard = on

    def forget_dialect(self):
        calls.append(("forget_dialect",))
        self.standard = False

    def hold_for_dialect(self, gate, wait_s):
        calls.append(("hold", wait_s))
        self.gate = gate


def test_dialect_id_gates_the_translator():
    """A Standard German speaker (the classifier's "Other") gets no translation (set_standard(True)); a dialect turns
    it on again. The first German turn of a call holds the answer until it is scored; later turns do not. French
    turns are never scored."""
    calls.clear()
    fake = FakeDialectID()
    engines = []

    def make_engine(send, cfg):
        engines.append(GatedStubEngine(send, dialect=cfg["dialect"], mode="apertus"))
        return engines[-1]
    with patched(types.SimpleNamespace(create_engine=make_engine)), patch.object(main, "stt", fake_stt_lang), \
            patch.object(main, "DIALECT_MODEL", fake), patch.object(main, "decode_wav", lambda raw: raw.decode()):
        client = TestClient(main.app)
        with client.websocket_connect("/ws") as ws:
            recv_until(ws, "ready")
            ws.send_text(json.dumps({"type": "config", "mode": "apertus", "engine": "harness", "dialect": "zh"}))
            recv_until(ws, "fillers")
            _snapshot_turn(ws, 1, "fr:Bonjour")
            assert fake.scored == [] and not any(c[0] == "hold" for c in calls)
            _snapshot_turn(ws, 2, "Guten Tag, wie hoch ist die Franchise?")  # no dialect word: "Other"
            wait_for(lambda: ("set_standard", True) in calls)
            heard = [c for c in calls if c[0] == "hold"]
            assert heard == [("hold", main.DIALECT_ID_WAIT_S)] and engines[-1].gate.done()
            assert ("set_dialect", "be") not in calls and engines[-1].standard
            _snapshot_turn(ws, 3, "Bärn")
            _snapshot_turn(ws, 4, "Bärn")
            wait_for(lambda: ("set_standard", False) in calls)
            assert ("set_dialect", "be") in calls and not engines[-1].standard
            assert sum(c[0] == "hold" for c in calls) == 1  # only the call's first scored turn waits
            # a reset: a new caller, heard anew; the Standard German flag goes at once
            engines[-1].standard = True
            ws.send_text(json.dumps({"type": "reset"}))
            wait_for(lambda: ("forget_dialect",) in calls)
            assert not engines[-1].standard
            _snapshot_turn(ws, 5, "Bärn")
            wait_for(lambda: sum(c[0] == "hold" for c in calls) == 2)  # the new call's first turn waits again
    print("dialect-id: Standard German speakers get no translation: ok")
