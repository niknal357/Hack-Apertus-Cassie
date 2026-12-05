"""DialectTTS loading (no Piper needed: the loader is replaced) and VOICE_OFFLINE."""
import sys
import threading
import types

import pytest

from dialect_voice import tts as tts_mod
from dialect_voice.tts import DialectTTS


def test_slow_load_of_one_dialect_does_not_block_another(monkeypatch):
    release, started, loads = threading.Event(), threading.Event(), []

    def fake_load(d):
        loads.append(d)
        if d == "be":
            started.set()
            assert release.wait(5)
        return types.SimpleNamespace(name=d)

    monkeypatch.setattr(DialectTTS, "_load", staticmethod(fake_load))
    t = DialectTTS()
    slow = threading.Thread(target=t.voice, args=("be",))
    slow.start()
    assert started.wait(2)
    done = threading.Event()
    threading.Thread(target=lambda: (t.voice("zh"), done.set()), daemon=True).start()
    try:
        assert done.wait(1), "zh waited for the be download"
    finally:
        release.set()
        slow.join(2)
    assert t.voice("be")[0].name == "be"


def test_same_dialect_loads_once(monkeypatch):
    n, gate = [], threading.Event()

    def fake_load(d):
        n.append(d)
        gate.wait(1)
        return object()

    monkeypatch.setattr(DialectTTS, "_load", staticmethod(fake_load))
    t = DialectTTS()
    out = []
    ths = [threading.Thread(target=lambda: out.append(t.voice("bs"))) for _ in range(6)]
    for th in ths:
        th.start()
    gate.set()
    for th in ths:
        th.join(2)
    assert n == ["bs"] and len(out) == 6
    assert len({id(v) for v, _ in out}) == 1 and len({id(lk) for _, lk in out}) == 1


def test_voice_offline_never_downloads(monkeypatch, tmp_path):
    def no_download(*a, **k):
        raise AssertionError("downloaded although VOICE_OFFLINE=1")

    monkeypatch.setitem(sys.modules, "huggingface_hub", types.SimpleNamespace(hf_hub_download=no_download))
    monkeypatch.setattr(tts_mod, "VOICE_DIR", tmp_path)
    monkeypatch.setenv("VOICE_OFFLINE", "1")
    with pytest.raises(FileNotFoundError, match="VOICE_OFFLINE"):
        tts_mod.voice_path("be")
