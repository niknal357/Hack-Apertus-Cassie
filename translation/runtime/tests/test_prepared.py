"""Prepared dialect sentences (dialect_voice.prepared) and filler kinds (dialect_voice.fillers).

No model and no voice needed: the package keeps only texts.
"""

import json
import re
import sys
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
    return PreparedVoice(request.param)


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
        assert hit.text == pv.get(hit.source)["dialect"] and hit.needs_native_review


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
            assert "{" not in hit.text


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


# ------------------------------------------------------------------ fillers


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


def test_filler_texts_every_kind():
    pv = PreparedVoice("zh")
    texts = pv.filler_texts()
    assert set(texts) == set(fillers.FILLER_KINDS)
    for kind, items in texts.items():
        assert [fid for fid, _ in items] == list(fillers.FILLER_KINDS[kind])
        assert all(t == fillers.FILLERS[fid]["zh"] and t.strip() for fid, t in items)
