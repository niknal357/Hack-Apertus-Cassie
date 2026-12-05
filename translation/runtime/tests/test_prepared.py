"""Prepared dialect sentences (dialect_voice.prepared) and filler kinds (dialect_voice.fillers).

No model and no Piper needed: WAV tests use a temporary directory and a fake TTS.
"""

import io
import json
import re
import sys
import wave
from collections import Counter
from pathlib import Path

import pytest

from dialect_voice import fillers, numparse
from dialect_voice.prepared import DATA_DIR, DIALECTS, PreparedVoice, normalize, split_sentences

REPO = Path(__file__).resolve().parents[3]
SOURCES = json.loads((DATA_DIR / "sources_de.json").read_text())
_PH = re.compile(r"\{(\w+)\}")
# a value per slot type that the harness could produce (calc.fmt format)
VALUES = {"amount": ["1000", "65.50", "0", "2500"], "year": ["2026", "2027"], "date": ["05.12.2026"],
          "text": ["Krankenversicherungsgesetz (KVG) Art. 64, Kostenbeteiligung"]}


def _fill(entry: dict, i: int = 0) -> tuple[str, dict]:
    vals = {}
    for k, s in enumerate(entry["slots"]):
        pool = VALUES[s["type"]]
        vals[s["name"]] = pool[(i + k) % len(pool)]
    return _PH.sub(lambda m: vals[m.group(1)], entry["de"]), vals


@pytest.fixture(scope="module", params=DIALECTS)
def pv(request):
    return PreparedVoice(request.param, wav_dir=Path("/nonexistent-wav-dir"))


# ------------------------------------------------------------------ data


def test_sources_match_harness_texts():
    """The prepared sentences are a lookup by Standard German text. Since the harness lets Apertus write the
    explanations (5 Dec), `texts.py` holds fewer sentences than `sources_de.json`; the older entries stay as they
    are and are simply no longer hit. What must hold: every sentence the harness speaks from `texts.py` is either
    prepared or listed in prepared_data/README.md as going to the live translator."""
    sys.path.insert(0, str(DATA_DIR))
    try:
        import extract
    finally:
        sys.path.remove(str(DATA_DIR))
    if not (REPO / "css_harness" / "texts.py").exists():
        pytest.skip("css_harness not in this checkout")
    prepared = {e["de"] for e in SOURCES}
    spoken = [e["de"] for e in extract.extract()]
    missing = [de for de in spoken if de not in prepared]
    listed = (DATA_DIR / "README.md").read_text(encoding="utf-8")
    assert not [de for de in missing if f"- {de}" not in listed]


def test_every_sentence_has_all_dialects():
    ids = [e["id"] for e in SOURCES]
    for d in DIALECTS:
        data = json.loads((DATA_DIR / f"{d}.json").read_text())
        assert data["dialect"] == d
        got = [e["id"] for e in data["entries"]]
        assert got == ids, d
        for e, src in zip(data["entries"], SOURCES):
            assert e["de"] == src["de"] and e["slots"] == src["slots"]
            assert e["dialect"].strip() and e["dialect"] != e["de"], (d, e["id"])
            assert e["needs_native_review"] is True
            assert Counter(_PH.findall(e["dialect"])) == Counter(_PH.findall(e["de"])), (d, e["id"])


def test_numbers_identical_in_every_entry():
    for d in DIALECTS:
        for e in json.loads((DATA_DIR / f"{d}.json").read_text())["entries"]:
            de, vals = _fill(e)
            gsw = _PH.sub(lambda m: vals[m.group(1)], e["dialect"])
            assert numparse.numbers(de) == numparse.numbers(gsw), (d, e["id"], gsw)


def test_splitter_matches_harness():
    if not (REPO / "css_harness" / "checker.py").exists():
        pytest.skip("css_harness not in this checkout")
    sys.path.insert(0, str(REPO))
    from css_harness import checker, texts

    for v in list(texts.FIXED.values()) + list(texts.CLARIFY.values()):
        t = v["de"]
        assert split_sentences(t) == checker.split_sentences(t)


# ------------------------------------------------------------------ lookup


def test_exact_lookup_every_entry(pv):
    for e in pv.entries:
        if e["slots"]:
            continue
        hit = pv.lookup(e["de"])
        assert hit is not None, e["id"]
        # several ids can share one German sentence; any of them gives the same German text
        assert pv.get(hit.source)["de"] == e["de"]
        assert hit.wav is None and hit.needs_native_review


def test_template_lookup_every_template(pv):
    for e in pv.entries:
        if not e["slots"]:
            continue
        for i in range(3):
            de, vals = _fill(e, i)
            hit = pv.lookup(de)
            assert hit is not None, (pv.dialect, e["id"], de)
            assert hit.source == e["id"]
            assert hit.slots == vals
            assert numparse.numbers(hit.text) == numparse.numbers(de), (pv.dialect, hit.text)
            for v in vals.values():
                assert v in hit.text
            assert "{" not in hit.text and hit.wav is None


def test_normalisation_and_loose_match():
    pv = PreparedVoice("zh")
    e = pv.get("clarify.ask_bill.1")
    assert pv.lookup("  Wie hoch ist   die Rechnung? ").text == e["dialect"]
    assert pv.lookup("wie hoch ist die Rechnung").text == e["dialect"]
    assert normalize("„Franchise“ ’x’ y") == '"Franchise" \'x\' y'


def test_amount_formats_survive():
    pv = PreparedVoice("be")
    for de in ("Von der Rechnung über 1234.55 Franken zahlen Sie 1234.50 Franken selbst, und die Versicherung übernimmt 0.05 Franken.",
               "Von der Rechnung über 13'500 Franken zahlen Sie 1'500 Franken selbst, und die Versicherung übernimmt 12000 Franken."):
        hit = pv.lookup(de)
        assert hit is not None and hit.source == "calc.result.1"
        assert numparse.numbers(hit.text) == numparse.numbers(de)


def test_multi_sentence_and_prefix():
    pv = PreparedVoice("bs")
    multi = ("Ich habe keinen Zugriff auf Ihre Abrechnungen. Bitte nennen Sie mir keine Versichertennummer "
             "und keine Rechnungsdaten.")
    hit = pv.lookup(multi)
    assert hit.source == "multi:fixed.account.1+fixed.account.2"
    assert hit.text == f"{pv.get('fixed.account.1')['dialect']} {pv.get('fixed.account.2')['dialect']}"
    ex = pv.lookup("Ein Beispiel: Ich rechne mit einer Rechnung von 1000 Franken und einer Franchise von 300 Franken.")
    assert ex.source == "misc.example_intro.1+calc.head.1"
    assert ex.text.startswith(pv.get("misc.example_intro.1")["dialect"]) and "1000" in ex.text and "300" in ex.text


def test_misses_return_none():
    pv = PreparedVoice("lu")
    assert pv.lookup("") is None
    assert pv.lookup("Das ist ein ganz anderer Satz.") is None
    assert pv.lookup("Von der Rechnung zahlen Sie viel Geld selbst, und die Versicherung übernimmt den Rest.") is None
    # one known and one unknown sentence: no partial answer
    assert pv.lookup("Wie hoch ist die Rechnung? Das ist ein ganz anderer Satz.") is None


def test_unknown_dialect():
    with pytest.raises(ValueError):
        PreparedVoice("xx")


# ------------------------------------------------------------------ WAV cache and fillers


def _wav(seconds: float = 0.3, sr: int = 22050) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(b"\x00\x10" * int(sr * seconds))
    return buf.getvalue()


def test_wav_returned_for_rendered_slot_free_sentence(tmp_path):
    pv = PreparedVoice("vs", wav_dir=tmp_path)
    p = pv.wav_path("clarify.ask_bill.1")
    p.parent.mkdir(parents=True)
    p.write_bytes(_wav())
    hit = pv.lookup("Wie hoch ist die Rechnung?")
    assert hit.wav == p
    (tmp_path / "vs" / "calc.result.1.wav").write_bytes(_wav())   # templates never use a WAV
    assert pv.lookup("Von der Rechnung über 3 Franken zahlen Sie 1 Franken selbst, und die Versicherung übernimmt 2 Franken.").wav is None


def test_wav_of_an_older_text_is_not_used(tmp_path):
    pv = PreparedVoice("vs", wav_dir=tmp_path)
    old = pv.wav_path("clarify.ask_bill.1")
    old.parent.mkdir(parents=True)
    old.write_bytes(_wav())
    e = pv.get("clarify.ask_bill.1")
    e["dialect"] = e["dialect"] + " (geändert)"  # the translation was edited after rendering
    assert pv.wav_path("clarify.ask_bill.1") != old
    hit = pv.lookup("Wie hoch ist die Rechnung?")
    assert hit is not None and hit.wav is None  # the live voice speaks the new text instead


def test_filler_kinds_non_empty_every_dialect():
    assert set(fillers.FILLER_KINDS) == {"ack", "think", "calc", "handover"}
    for kind, ids in fillers.FILLER_KINDS.items():
        assert 3 <= len(ids) <= 4 or kind == "ack", kind
        for fid in ids:
            assert fillers.kind_of(fid) == kind
            for d in DIALECTS:
                assert fillers.FILLERS[fid][d].strip(), (fid, d)


def test_ack_is_only_neutral_mhm():
    """The ack plays before any check has read the question: nothing that sounds like agreeing ("Okay.", "Jo.")."""
    assert fillers.FILLER_KINDS["ack"] == ("ack_mhm",)
    assert all(fillers.FILLERS["ack_mhm"][d] == "Mhm." for d in DIALECTS)
    assert not any(t in ("Okay.", "Jo.", "Ja.") for fid in fillers.FILLER_KINDS["ack"]
                   for t in fillers.FILLERS[fid].values())


def test_filler_legacy_api_kept():
    assert fillers.FILLER_IDS == ("mhm", "luege", "guetfrog", "rechne", "verbinde")
    assert fillers.pick_filler("Wie viel zahle ich bei 1000 Franken?") == "rechne"
    assert fillers.pick_filler("Ich möchte mit einer Person sprechen") == "verbinde"
    assert fillers.pick_kind("Ich möchte mit einer Person sprechen") == "handover"
    assert fillers.pick_kind("Was ist eine Franchise?") == "calc"
    assert fillers.pick_kind("Hallo") == "think"
    assert fillers.filler_path("be", "mhm").name == "mhm.wav"


def test_filler_pack_from_cache(tmp_path):
    pv = PreparedVoice("zh", wav_dir=tmp_path)
    for ids in fillers.FILLER_KINDS.values():
        for fid in ids:
            p = pv.filler_wav_path(fid)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(_wav(0.2))
    pack = pv.filler_pack(render_missing=False)
    assert set(pack) == set(fillers.FILLER_KINDS)
    for kind, clips in pack.items():
        assert clips and all(t and b[:4] == b"RIFF" for _, t, b in clips)
        assert [c[0] for c in clips] == list(fillers.FILLER_KINDS[kind])


def test_filler_pack_renders_missing_with_given_tts(tmp_path):
    class FakeTTS:
        length_scale = None

        def synthesize(self, text, d):
            from dialect_voice.tts import Audio
            pcm = b"\x00\x00" * 2205 + b"\x00\x30" * 4410 + b"\x00\x00" * 2205   # 0.1 s silence each side
            return Audio(pcm, 22050, 0.0)

    pv = PreparedVoice("gr", wav_dir=tmp_path)
    pack = pv.filler_pack(tts=FakeTTS())
    assert all(pack[k] for k in fillers.FILLER_KINDS)
    with wave.open(str(pv.filler_wav_path("ack_mhm"))) as w:
        assert w.getnframes() / w.getframerate() < 0.3     # silence trimmed


def test_trim_silence():
    pcm = b"\x00\x00" * 1000 + b"\x00\x40" * 500 + b"\x00\x00" * 1000
    out = fillers.trim_silence(pcm, 22050, pad_ms=0)
    assert len(out) == 1000


def test_ack_too_long_is_resped_with_the_given_tts_and_written_whole(tmp_path):
    from dialect_voice import prepared as prepared_mod
    from dialect_voice.tts import Audio

    class LongTTS:  # every ack comes out 1 s long; no Piper must be loaded to shorten it
        length_scale = None

        def __init__(self):
            self.calls = 0

        def synthesize(self, text, d):
            self.calls += 1
            return Audio(b"\x00\x30" * 22050, 22050, 0.0)

    tts = LongTTS()
    p = tmp_path / "bs" / "filler.ack_mhm.x.wav"
    prepared_mod.render_filler("bs", "ack_mhm", p, tts=tts)
    assert tts.calls == 5 and p.exists()  # 1 + 4 tries, all with the given TTS
    assert not [f for f in p.parent.iterdir() if f.name.endswith(".tmp")]  # no temporary file left


# ---- write_atomic ----------------------------------------------------------------------------
def test_write_atomic_temp_names_unique_per_call_and_thread(tmp_path, monkeypatch):
    import os
    import threading

    from dialect_voice import prepared

    seen, real = [], os.replace

    def spy(src, dst):
        seen.append(Path(src))
        return real(src, dst)

    monkeypatch.setattr(prepared.os, "replace", spy)
    target = tmp_path / "be" / "x.wav"
    prepared.write_atomic(target, b"a")
    prepared.write_atomic(target, b"b")
    th = threading.Thread(target=prepared.write_atomic, args=(target, b"c"))
    th.start()
    th.join()
    assert len(set(seen)) == 3 and all(p.parent == target.parent for p in seen)
    assert target.read_bytes() == b"c" and [p.name for p in target.parent.iterdir()] == ["x.wav"]


def test_write_atomic_concurrent_writers(tmp_path):
    import threading

    from dialect_voice.prepared import write_atomic

    target, errors = tmp_path / "f.wav", []
    blobs = [bytes([i]) * 4096 for i in range(8)]

    def worker(b):
        try:
            for _ in range(25):
                write_atomic(target, b)
        except Exception as e:  # noqa: BLE001
            errors.append(e)

    ths = [threading.Thread(target=worker, args=(b,)) for b in blobs]
    for th in ths:
        th.start()
    for th in ths:
        th.join()
    assert not errors and target.read_bytes() in blobs
    assert [p.name for p in tmp_path.iterdir()] == ["f.wav"]
