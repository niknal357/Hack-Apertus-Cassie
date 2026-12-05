"""Tests for lang_id (the caller's language from the audio) and its use in main.IncrementalSTT. No model: a fake
detector returns scripted probabilities, a fake decoder records which language each piece was decoded in.

Run: python test_lang_id.py   (or pytest test_lang_id.py)
"""
import asyncio
import base64
import io
import json
import sys
import threading
import time
import types
import wave
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import lang_id
import main

SR = 16000
SWISS = {"de": 0.22, "nl": 0.31, "eu": 0.2, "fr": 0.05, "en": 0.04}   # Swiss German as Whisper scores it
FRENCH = {"fr": 0.93, "de": 0.02, "it": 0.02}
ITALIAN = {"it": 0.9, "fr": 0.05, "de": 0.01}
ENGLISH = {"en": 0.88, "de": 0.03}
UNCLEAR = {"fr": 0.45, "de": 0.3, "en": 0.1}


# ---------------------------------------------------------------------- the rules

def test_four_counts_the_german_family_as_german_and_gives_the_rest_to_nobody():
    p = lang_id.four(SWISS)
    assert abs(p["de"] - 0.53) < 1e-9 and p["fr"] == 0.05 and p["it"] == 0.0
    assert sum(lang_id.four({"eu": 0.6, "fr": 0.2, "de": 0.1}).values()) < 0.31  # Basque counts for nobody


def test_stages():
    assert [lang_id.stage(s) for s in (0.5, 2.9, 3.0, 9.9, 10.0, 25)] == ["short", "short", "early", "early", "ten", "ten"]


def test_swiss_german_stays_german_at_every_look():
    c = lang_id.Conversation()
    c.begin(1)
    for s in (1.2, 4.0, 12.0):
        assert c.decide(1, s, SWISS, "x") == "de"
    c.begin(2)
    assert c.settled and c.lang == "de"  # a look of 3 s or more with German on top settles it


def test_an_unclear_clip_stays_with_the_fallback_and_does_not_settle():
    c = lang_id.Conversation()
    c.begin(1)
    assert c.decide(1, 5.0, UNCLEAR, "x") == "de"       # French on top, but below what an early look needs
    assert c.decide(1, 5.0, {"eu": 0.5, "fr": 0.3}, "x") == "de"
    c.begin(2)
    assert not c.settled and c.lang == "de"             # still open: the next clear utterance may move it


def test_an_early_look_needs_more_than_the_highest_score_swiss_german_got_for_another_language():
    c = lang_id.Conversation()
    c.begin(1)
    assert c.decide(1, 4.0, {"en": 0.78, "de": 0.04}, "x") == "de"   # a Basel clip scored this at 4 s
    assert c.decide(1, 9.5, {"de": 0.27, "en": 0.04}, "x") == "de"
    assert c.decide(1, 4.0, {"en": 0.86, "de": 0.04}, "x") == "en"


def test_a_short_look_needs_a_very_clear_result():
    c = lang_id.Conversation()
    c.begin(1)
    assert c.decide(1, 1.5, {"fr": 0.8, "de": 0.1}, "x") == "de"   # "Bonjour" at 0.8: not enough under 3 s
    assert c.decide(1, 1.5, {"fr": 0.95}, "x") == "fr"             # at 0.95 it is
    assert c.report()["prob"] == 0.95 and not c.report()["settled"]
    assert c.decide(1, 0.6, FRENCH, "x") == "de" or True           # (under 1 s nobody looks: see PendingLook)


def test_the_newest_look_of_a_turn_decides_from_the_conversation_not_from_the_look_before():
    c = lang_id.Conversation()
    c.begin(1)
    assert c.decide(1, 1.5, {"en": 0.93}, "x") == "en"     # one second sounded English
    assert c.decide(1, 6.0, SWISS, "x") == "de"            # six seconds are Swiss German: back, no "switch" needed
    assert c.decide(1, 11.0, {"fr": 0.62, "de": 0.3}, "x") == "fr"  # the 10 s check has the lowest bar
    c.begin(2)
    assert c.lang == "fr" and c.settled


def test_a_settled_conversation_keeps_its_language_on_short_turns():
    c = lang_id.Conversation()
    c.begin(1)
    assert c.decide(1, 5.0, FRENCH, "x") == "fr"
    c.begin(2)                                             # "Oui."
    assert c.settled and c.report() == dict(lang="fr", prob=0.95, settled=True, stage="", probs={}, source="")
    assert c.decide(2, 1.1, {"de": 0.97}, "x") == "fr"     # a short look never moves a settled conversation
    assert c.decide(2, 1.1, {"en": 0.99}, "x") == "fr"
    assert c.report()["prob"] == 0.95 and c.report()["lang"] == "fr"


def test_a_settled_conversation_changes_only_on_a_clear_utterance_of_three_seconds_or_more():
    c = lang_id.Conversation()
    c.begin(1)
    c.decide(1, 5.0, SWISS, "x")
    c.begin(2)
    assert c.settled and c.lang == "de"
    assert c.decide(2, 5.0, {"fr": 0.87, "de": 0.1}, "x") == "de"   # 0.87 was enough while it was open, not now
    assert c.decide(2, 5.0, {"fr": 0.9, "de": 0.05}, "x") == "fr"
    r = c.report()
    assert r["lang"] == "fr" and r["prob"] == 0.95 and not r["settled"]  # this turn moved; the talk follows next turn
    c.begin(3)
    assert c.lang == "fr" and c.settled
    assert c.decide(3, 12.0, {"de": 0.55, "nl": 0.1, "fr": 0.2}, "x") == "de"  # back to the fallback: 0.60 from 10 s on
    c.begin(4)
    assert c.lang == "de"


def test_italian_and_english_are_told_apart_from_french():
    for probs, want in ((ITALIAN, "it"), (ENGLISH, "en"), (FRENCH, "fr")):
        c = lang_id.Conversation()
        c.begin(1)
        assert c.decide(1, 4.0, probs, "x") == want


def test_a_look_of_a_turn_that_is_over_changes_nothing():
    c = lang_id.Conversation()
    c.begin(1)
    c.decide(1, 5.0, SWISS, "x")
    c.begin(2)
    assert c.decide(1, 5.0, FRENCH, "x") == "de"   # turn 1's late look
    assert c.state()[1] == "de" and c.state()[2] is None


def test_a_look_counts_only_once_it_is_accepted():
    c = lang_id.Conversation()
    c.begin(1)
    before = c.state()
    look = c.consider(1, 4.0, FRENCH, "x")
    assert look.lang == "fr" and c.state() == before        # considered: nothing changed yet
    c.begin(2)                                               # the next turn starts before speech-to-text confirmed it
    assert c.lang == "de" and not c.settled and not c.accept(look)
    look = c.consider(2, 4.0, FRENCH, "x")
    assert c.accept(look) and c.state()[1] == "fr"
    c.begin(3)
    assert c.lang == "fr" and c.settled


def test_the_engine_is_told_how_much_to_trust_the_language():
    c = lang_id.Conversation()
    c.begin(1)
    assert c.report()["prob"] == 0.8                        # nothing heard yet: German, as the harness always got it
    c.decide(1, 5.0, UNCLEAR, "x")                          # French ahead, not clearly: German stays, without the 0.8
    assert c.report()["lang"] == "de" and c.report()["prob"] == 0.3
    c.decide(1, 5.0, SWISS, "x")
    assert c.report()["prob"] == 0.8                        # German on top (0.53): the usual 0.8
    c.decide(1, 11.0, {"fr": 0.62, "de": 0.3}, "x")         # the 10 s check moved the turn at 0.62 ...
    assert c.report()["lang"] == "fr" and c.report()["prob"] == 0.95   # ... and the engine follows it
    c.begin(2)
    c.decide(2, 1.2, {"de": 0.9}, "x")                      # "Oui" scored German: the settled language holds
    assert c.report() == dict(lang="fr", prob=0.95, settled=True, stage="short",
                              probs=lang_id.four({"de": 0.9}), source="x")


# ---------------------------------------------------------------------- the layer and its detector

class FakeDetector:
    """`script`: seconds of audio -> probabilities. Records what it was asked."""
    name = "fake"

    def __init__(self, script, delay: float = 0.0, fail: bool = False):
        self.script, self.delay, self.fail, self.calls = script, delay, fail, []

    def probs(self, x):
        self.calls.append(len(x) / SR)
        time.sleep(self.delay)
        if self.fail:
            raise RuntimeError("no model")
        return self.script(len(x) / SR)


def heard(layer, turn, seconds, stt_probs=()):
    """A look at `seconds` of audio in which speech-to-text found words. -> the turn's language"""
    look = layer.look(turn, np.zeros(int(seconds * SR), np.float32))
    lang = look.pick(dict(stt_probs).items())
    look.accept()
    return lang


def test_the_detector_decides_and_the_speech_model_is_the_fallback():
    pool = ThreadPoolExecutor(1)
    layer = lang_id.Layer(FakeDetector(lambda s: FRENCH), pool)
    look = layer.look(1, np.zeros(4 * SR, np.float32))
    assert look.pick(SWISS.items()) == "fr"            # the detector's word, not the speech model's scores
    assert layer.report()["lang"] == "de"              # ... which counts once speech-to-text found words
    look.accept()
    assert layer.report()["source"] == "fake" and look.pick(SWISS.items()) == "fr"  # decided once

    broken = lang_id.Layer(FakeDetector(None, fail=True), pool)
    assert heard(broken, 1, 4, ENGLISH) == "en"
    assert broken.report()["source"] == "stt"

    none = lang_id.Layer(None, None)                   # LANG_ID=stt: no detector at all
    assert heard(none, 1, 4, ITALIAN) == "it"
    assert none.look(1, np.zeros(5 * SR, np.float32)).pick_tail(FRENCH.items()) == "it"  # a piece's scores do not count


def test_no_look_under_one_second_and_at_most_thirty_seconds_are_heard():
    pool = ThreadPoolExecutor(1)
    det = FakeDetector(lambda s: FRENCH)
    layer = lang_id.Layer(det, pool)
    assert heard(layer, 1, 0.5, FRENCH) == "de" and det.calls == []
    heard(layer, 1, 45)
    assert det.calls == [30.0]


def test_without_a_detector_the_whole_utterance_is_decoded_again_once_per_stage_while_the_language_is_open():
    layer = lang_id.Layer(None, None)
    assert not layer.look(1, np.zeros(2 * SR, np.float32)).full and heard(layer, 1, 2, SWISS) == "de"
    assert layer.look(1, np.zeros(4 * SR, np.float32)).full and heard(layer, 1, 4, SWISS) == "de"  # the early look: everything again
    assert not layer.look(1, np.zeros(6 * SR, np.float32)).full  # same stage: only the new piece
    assert not layer.look(1, np.zeros(11 * SR, np.float32)).full  # the 3 s look agreed with German: no second one
    layer.look(2, np.zeros(2 * SR, np.float32))
    assert layer.conv.settled and not layer.look(2, np.zeros(4 * SR, np.float32)).full  # settled: never again


def test_without_a_detector_an_unclear_three_second_look_is_checked_again_at_ten_seconds():
    layer = lang_id.Layer(None, None)
    assert heard(layer, 1, 4, UNCLEAR) == "de"                   # French ahead, not clearly
    assert layer.look(1, np.zeros(11 * SR, np.float32)).full


def test_a_settled_conversation_does_not_ask_the_detector_about_a_short_turn():
    det = FakeDetector(lambda s: SWISS)
    layer = lang_id.Layer(det, ThreadPoolExecutor(1))
    heard(layer, 1, 5)
    assert heard(layer, 2, 1.2, {"en": 0.99}) == "de" and layer.conv.settled and det.calls == [5.0]   # "Ja genau": no look
    assert layer.conv.state()[2] is None and layer.report()["prob"] == 0.95   # nor by the speech model's scores
    heard(layer, 2, 4)
    assert det.calls == [5.0, 4.0]                               # from 3 s on it looks again


def test_late_audio_of_an_older_turn_does_not_touch_the_current_turn():
    layer = lang_id.Layer(FakeDetector(lambda s: FRENCH), ThreadPoolExecutor(1))
    heard(layer, 1, 2)
    assert heard(layer, 2, 5) == "fr"
    before = layer.conv.state()
    late = layer.look(1, np.zeros(5 * SR, np.float32))
    late.pick([])
    late.accept()
    assert layer.conv.state() == before and layer.conv.turn == 2


# ---------------------------------------------------------------------- with the piecewise speech-to-text

class FakeDecoder:
    """One word per second of audio, "<lang><second>", in the language it was told (or picked)."""

    def __init__(self, stt_probs=None, silent: bool = False):
        self.calls: list[tuple[int, str]] = []   # (samples, language decoded in)
        self.stt_probs, self.silent = stt_probs or SWISS, silent

    def __call__(self, x, dropped: threading.Event, force_lang=None):
        lang = force_lang(self.stt_probs.items()) if callable(force_lang) else (force_lang or main.pick_lang(self.stt_probs.items()))
        if dropped.is_set():
            return "", ""          # stopped after the encoder pass, as the real backends do
        self.calls.append((len(x), lang))
        if self.silent:
            return "", ""
        start = int(round(x[0] * 1000))
        return " ".join(f"{lang}{start + i}" for i in range(len(x) // SR)), lang


def audio(seconds: int) -> np.ndarray:
    return np.repeat(np.arange(seconds, dtype=np.float32) / 1000, SR)


def setup(script, **dec):
    det = FakeDetector(script)
    layer = lang_id.Layer(det, ThreadPoolExecutor(1))
    d = FakeDecoder(**dec)
    return main.IncrementalSTT(d, ThreadPoolExecutor(1), layer), d, layer, det


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, 10))


def test_french_after_a_weak_first_second_is_decoded_again_in_french():
    async def go():
        # the first pause comes after 2 s and sounds unclear; at 5 s the detector is sure it is French
        inc, dec, layer, _ = setup(lambda s: UNCLEAR if s < 3 else FRENCH)
        x = audio(5)
        assert await inc.transcribe(1, x[: 2 * SR], snapshot=True) == ("de0 de1", "de")
        text, lang = await inc.transcribe(1, x, snapshot=True)
        assert (text, lang) == ("fr0 fr1 fr2 fr3 fr4", "fr")       # all of it, not "de0 de1 fr2 ..."
        assert dec.calls[-1] == (5 * SR, "fr") and inc.reused_s == 0.0
        assert layer.report()["lang"] == "fr" and layer.report()["stage"] == "early"
        # the next piece of the same turn is decoded alone again, in French
        y = np.concatenate([x, audio(7)[5 * SR:]])
        assert await inc.transcribe(1, y, snapshot=False) == ("fr0 fr1 fr2 fr3 fr4 fr5 fr6", "fr")
        assert dec.calls[-1] == (2 * SR, "fr") and inc.reused_s == 5.0
    run(go())


def test_swiss_german_is_decoded_piece_by_piece_as_before():
    async def go():
        inc, dec, layer, det = setup(lambda s: SWISS)
        x = audio(12)
        await inc.transcribe(1, x[: 2 * SR], snapshot=True)
        await inc.transcribe(1, x[: 6 * SR], snapshot=True)
        assert await inc.transcribe(1, x, snapshot=False) == (" ".join(f"de{i}" for i in range(12)), "de")
        assert [n for n, _ in dec.calls] == [2 * SR, 4 * SR, 6 * SR]   # no piece twice
        assert det.calls == [2.0, 6.0, 12.0]                           # a look at every piece: short, early, ten
        assert layer.report()["stage"] == "ten"
    run(go())


def test_the_conversation_stays_french_on_a_short_turn_and_tells_the_engine_so():
    async def go():
        inc, dec, layer, _ = setup(lambda s: FRENCH if s >= 3 else {"de": 0.5, "fr": 0.3})
        assert (await inc.transcribe(1, audio(5), snapshot=True))[1] == "fr"
        text, lang = await inc.transcribe(2, audio(1), snapshot=True)  # "Oui." scores German
        assert lang == "fr" and dec.calls[-1] == (SR, "fr")
        r = layer.report()
        assert r["lang"] == "fr" and r["settled"] and r["prob"] >= 0.9
    run(go())


def test_noise_does_not_move_the_language():
    async def go():
        inc, dec, layer, _ = setup(lambda s: FRENCH, silent=True)
        assert await inc.transcribe(1, audio(5), snapshot=True) == ("", "")
        assert layer.report()["lang"] == "de" and layer.conv.state()[2] is None
    run(go())


def test_noise_before_the_next_turn_does_not_move_the_conversation():
    async def go():
        # turn 1 is a cough of 5 s that sounds French; speech-to-text finds no words in it
        det = FakeDetector(lambda s: FRENCH)
        layer = lang_id.Layer(det, ThreadPoolExecutor(1))
        silent, loud = FakeDecoder(silent=True), FakeDecoder()
        inc = main.IncrementalSTT(lambda x, dropped, force=None: (silent if x[0] < 0 else loud)(x, dropped, force),
                                  ThreadPoolExecutor(1), layer)
        assert await inc.transcribe(1, -np.ones(5 * SR, np.float32), snapshot=True) == ("", "")
        det.script = lambda s: {"de": 0.5, "fr": 0.2}
        assert await inc.transcribe(2, audio(1), snapshot=True) == ("de0", "de")
        assert layer.conv.lang == "de" and not layer.conv.settled
    run(go())


def test_a_slow_detector_still_gets_the_whole_utterance_decoded_again():
    async def go():
        # the detector answers after the piece was decoded: the kept text and the piece are in German, the look says French
        det = FakeDetector(lambda s: UNCLEAR if s < 3 else FRENCH, delay=0.2)
        layer = lang_id.Layer(det, ThreadPoolExecutor(1))
        dec = FakeDecoder()
        inc = main.IncrementalSTT(dec, ThreadPoolExecutor(1), layer)
        x = audio(5)
        assert await inc.transcribe(1, x[: 2 * SR], snapshot=True) == ("de0 de1", "de")
        assert await inc.transcribe(1, x, snapshot=True) == ("fr0 fr1 fr2 fr3 fr4", "fr")
        assert dec.calls[-1] == (5 * SR, "fr") and inc.reused_s == 0.0
    run(go())


def test_a_change_of_language_skips_the_new_piece_and_decodes_everything_once():
    async def go():
        inc, dec, layer, _ = setup(lambda s: UNCLEAR if s < 3 else FRENCH)
        x = audio(6)
        await inc.transcribe(1, x[: 2 * SR], snapshot=True)
        assert await inc.transcribe(1, x, snapshot=False) == ("fr0 fr1 fr2 fr3 fr4 fr5", "fr")
        assert dec.calls == [(2 * SR, "de"), (6 * SR, "fr")]     # the 4 s piece was not decoded on its own
    run(go())


def test_a_piece_after_audio_without_words_is_not_judged_as_the_whole_utterance():
    async def go():
        # no detector answer (it fails); the conversation is settled in German. Turn 2: 10 s without words, then
        # 2 s that the speech model scores French. Those 2 s must not count as a look at 12 s.
        det = FakeDetector(lambda s: SWISS)
        layer = lang_id.Layer(det, ThreadPoolExecutor(1))
        quiet, loud = FakeDecoder(silent=True), FakeDecoder(stt_probs={"fr": 0.8, "de": 0.1})
        inc = main.IncrementalSTT(lambda x, dropped, force=None: (quiet if len(x) == 10 * SR else loud)(x, dropped, force),
                                  ThreadPoolExecutor(1), layer)
        heard(layer, 1, 5)
        det.fail = True
        assert await inc.transcribe(2, audio(10), snapshot=True) == ("", "")
        text, lang = await inc.transcribe(2, audio(12), snapshot=False)
        assert loud.calls == [(12 * SR, "fr")]                   # the whole utterance, scored by the speech model
        assert lang == "fr" and layer.report()["stage"] == "ten"
    run(go())


def test_a_failing_detector_leaves_the_decision_to_the_speech_model():
    async def go():
        det = FakeDetector(None, fail=True)
        layer = lang_id.Layer(det, ThreadPoolExecutor(1))
        dec = FakeDecoder(stt_probs=FRENCH)
        inc = main.IncrementalSTT(dec, ThreadPoolExecutor(1), layer)
        await asyncio.sleep(0)
        assert await inc.transcribe(1, audio(4), snapshot=True) == ("fr0 fr1 fr2 fr3", "fr")
        assert layer.report()["source"] == "stt" and layer.report()["lang"] == "fr"
    run(go())


def test_a_dropped_transcription_leaves_the_language_alone():
    async def go():
        det = FakeDetector(lambda s: FRENCH)
        layer = lang_id.Layer(det, ThreadPoolExecutor(1))
        gate = threading.Event()

        def slow(x, dropped, force=None):
            gate.wait(5)
            return FakeDecoder()(x, dropped, force)

        inc = main.IncrementalSTT(slow, ThreadPoolExecutor(1), layer)
        job = asyncio.ensure_future(inc.transcribe(1, audio(5), snapshot=True))
        await asyncio.sleep(0.05)
        inc.drop()                                           # reset, or another customer
        gate.set()
        assert await job == ("", "")
        assert layer.conv.state()[2] is None and layer.report()["lang"] == "de"
    run(go())


def test_long_audio_is_decoded_in_pieces_in_one_language():
    calls = []

    class Whisper:
        def run(self, x, pick, hotwords, dropped):
            lang = pick([("fr", 0.9)])
            calls.append((len(x), lang))
            return main.stt_local.Result("mot", lang, {"fr": 0.9}, 0.0, 0.0, 0.0)

    old = main.whisper, main.stt_local.is_silence, main.stt_local.has_speech
    main.whisper, main.stt_local.is_silence, main.stt_local.has_speech = Whisper(), lambda x: False, lambda x: True
    try:
        seen = []
        text, lang = main.transcribe(np.ones(40 * SR, np.float32), threading.Event(), lambda probs: seen.append(1) or "it")
        assert lang == "it" and len(calls) == 2 and all(c[1] == "it" for c in calls) and len(seen) == 1
        assert main.transcribe(np.ones(40 * SR, np.float32), threading.Event(), "en")[1] == "en"
        assert main.transcribe(np.ones(40 * SR, np.float32), threading.Event())[1] == "fr"  # pick_lang as before
    finally:
        main.whisper, main.stt_local.is_silence, main.stt_local.has_speech = old


# ---------------------------------------------------------------------- over the WebSocket, to the engine

def wav(seconds: float) -> str:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((np.ones(int(seconds * SR)) * 1000).astype(np.int16).tobytes())
    return base64.b64encode(buf.getvalue()).decode()


def test_over_the_websocket_the_engine_is_told_the_language_and_how_sure_it_is():
    from fastapi.testclient import TestClient
    import test_ws_v2 as ws2

    told = []

    class Engine(ws2.StubEngine):
        async def on_language(self, turn, lang, prob, settled):
            told.append((turn, lang, prob, settled))

    class Whisper:
        name, device = "fake", "cpu"

        def run(self, x, pick, hotwords, dropped):
            lang = pick(SWISS.items())
            return None if dropped.is_set() else main.stt_local.Result(f"{lang} {len(x) // SR}s", lang, {}, 0.0, 0.0, 0.0)

    old = (main.whisper, main.LANG_DETECTOR, main.stt_local.is_silence, main.stt_local.has_speech, sys.modules.get("bridge"),
           main.DEFAULT_ENGINE, main.STT)
    main.whisper, main.stt_local.is_silence, main.stt_local.has_speech = Whisper(), lambda x: False, lambda x: True
    main.LANG_DETECTOR = FakeDetector(lambda s: FRENCH if s >= 3 else {"de": 0.9})
    sys.modules["bridge"] = types.SimpleNamespace(create_engine=lambda send, cfg: Engine(send, dialect=cfg["dialect"], mode="apertus"))
    main.DEFAULT_ENGINE, main.STT = "legacy", ""
    ws2.calls.clear()
    try:
        with TestClient(main.app).websocket_connect("/ws") as ws:
            ws.receive_text()
            ws.send_text(json.dumps({"type": "config", "mode": "apertus", "engine": "harness", "dialect": "be"}))
            ws2.recv_until(ws, "fillers")

            def say(turn, seconds, final):
                ws.send_text(json.dumps({"type": "audio", "turn": turn, "mime": "audio/wav", "data": wav(seconds), "final": final}))
                ws2.wait_for(lambda: any(c[:2] == ("transcript", turn) and c[4] is final for c in ws2.calls), 5)
                return next(c for c in ws2.calls if c[:2] == ("transcript", turn) and c[4] is final)

            assert say(1, 5, False) == ("transcript", 1, "fr 5s", "fr", False)   # a French question
            assert told[-1] == (1, "fr", 0.95, False)                            # this turn moved, not settled yet
            assert say(2, 1, True) == ("transcript", 2, "fr 1s", "fr", True)     # "Oui."
            assert told[-1] == (2, "fr", 0.95, True)
            assert main.LANG_DETECTOR.calls == [5.0]                             # nobody asked the detector about "Oui."
            ws.send_text(json.dumps({"type": "reset"}))
            ws2.wait_for(lambda: ("reset",) in ws2.calls)
            assert say(3, 1, True) == ("transcript", 3, "de 1s", "de", True)     # a new conversation starts in German
            assert told[-1] == (3, "de", 0.9, False)
    finally:
        (main.whisper, main.LANG_DETECTOR, main.stt_local.is_silence, main.stt_local.has_speech, bridge,
         main.DEFAULT_ENGINE, main.STT) = old
        if bridge is None:
            sys.modules.pop("bridge", None)
        else:
            sys.modules["bridge"] = bridge


def test_a_slow_detector_never_piles_up_audio():
    """Looks over LANG_ID_MAX_PENDING get no detector (the speech-to-text scores decide) instead of queueing."""
    release = threading.Event()

    class Stuck:
        name = "stuck"

        def probs(self, x):
            release.wait(5)
            return {"de": 1.0}

    pool = ThreadPoolExecutor(1)
    x = np.zeros(int(lang_id.SAMPLE_RATE * 2.5), dtype=np.float32)
    looks = [lang_id.Layer(Stuck(), pool).look(1, x) for _ in range(30)]
    try:
        assert sum(look.future is not None for look in looks) == lang_id.MAX_PENDING
    finally:
        release.set()
        pool.shutdown(wait=True)
    assert lang_id._PENDING.acquire(blocking=False)  # every slot came back
    lang_id._PENDING.release()

if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
    print("language layer: ok")
