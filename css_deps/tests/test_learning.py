import asyncio
import json
from datetime import datetime, timezone

from css_deps import JsonProfileStore
from css_deps.learning import JsonLearningStore, settings_of
from css_deps.profiles import profile_from_dict

VOICES = ("ag", "be", "bs", "gr", "lu", "sg", "vs", "zh")  # the dialects the bridge speaks (bridge.DIALECTS)


def _store(tmp_path):
    return JsonLearningStore(tmp_path / "kept" / "learning.json", now=lambda: datetime(2026, 12, 5, 9, 30, tzinfo=timezone.utc))


def test_remember_get_forget_and_the_file(tmp_path):
    store = _store(tmp_path)
    assert store.get("lea") == {} and not store.path.exists()  # nothing kept, nothing written
    store.remember("lea", "detail_level", "simple", "said")
    got = store.remember("lea", "dialect", "zh", "audio")
    assert got == {"detail_level": "simple", "dialect": "zh", "from": {"detail_level": "said", "dialect": "audio"},
                   "updated_at": "2026-12-05T09:30:00+00:00"}
    got["detail_level"] = "fast"  # a copy: changing it changes nothing kept
    assert store.get("lea")["detail_level"] == "simple"
    assert JsonLearningStore(store.path).get("lea")["dialect"] == "zh"  # the next process reads the same
    assert set(json.loads(store.path.read_text(encoding="utf-8"))) == {"lea"}
    store.forget("lea")
    store.forget("nobody")
    assert store.get("lea") == {} and json.loads(store.path.read_text(encoding="utf-8")) == {}
    store.remember("lea", "detail_level", "fast")
    store.remember("anna", "detail_level", "simple")
    store.forget_all()  # before a demo: python -m css_deps forget
    assert JsonLearningStore(store.path).get("anna") == {} and store.get("lea") == {}


def test_only_known_settings_and_values_are_kept(tmp_path):
    store = _store(tmp_path)
    store.remember("lea", "detail_level", "very long")
    store.remember("lea", "dialect", "Züritüütsch, bitte")
    store.remember("lea", "note", "has a cough")  # never words from a call
    store.remember("", "detail_level", "simple")  # an anonymous caller has no id
    assert store.get("lea") == {} and store.get("") == {} and not store.path.exists()
    assert settings_of({"detail_level": "fast", "dialect": "bs", "from": {}, "mood": "calm"}) == {"detail_level": "fast", "dialect": "bs"}
    assert settings_of("simple") == {} and settings_of(None) == {}


def test_an_unreadable_file_starts_empty(tmp_path):
    path = tmp_path / "learning.json"
    path.write_text("{not json", encoding="utf-8")
    store = JsonLearningStore(path)
    assert store.get("lea") == {}
    store.remember("lea", "detail_level", "fast")
    assert JsonLearningStore(path).get("lea")["detail_level"] == "fast"


def test_forgetting_reaches_a_store_that_is_already_open(tmp_path):
    """`python -m css_deps forget` while the server runs: the server's store reads the file, not its memory."""
    server, cli = _store(tmp_path), _store(tmp_path)
    server.remember("anna", "detail_level", "simple")
    cli.forget_all()
    assert server.get("anna") == {}
    server.remember("lea", "detail_level", "fast")
    assert set(cli.get_all()) == {"lea"}  # anna did not come back


def test_what_was_learned_lies_over_the_profile(tmp_path):
    store = _store(tmp_path)
    profiles = JsonProfileStore(learning=store)
    rosa = asyncio.run(profiles.get("rosa"))
    assert rosa.preferences == {"dialect": "lu", "detail_level": "simple"}
    store.remember("rosa", "detail_level", "fast", "said")
    assert asyncio.run(profiles.get("rosa")).preferences == {"dialect": "lu", "detail_level": "fast"}
    assert profiles.base("rosa").preferences == {"dialect": "lu", "detail_level": "simple"}  # the file's own
    assert asyncio.run(profiles.get("rosa")).franchise == 300
    store.forget("rosa")
    assert asyncio.run(profiles.get("rosa")).preferences == rosa.preferences
    assert asyncio.run(JsonProfileStore().get("rosa")).preferences == rosa.preferences  # without a store: the file
    assert asyncio.run(profiles.get("nobody")) is None


def test_a_profile_may_carry_its_learning_profile():
    """The persona lab passes profiles of the shape in profiles.json plus an optional `learning_profile`."""
    entry = {"token": "u-p001", "display_name": "P 1", "year": 2026, "franchise": 300, "franchise_used": 0, "copay_used": 0,
             "preferences": {"dialect": "be"},
             "learning_profile": {"detail_level": "simple", "from": {"detail_level": "said"}, "updated_at": "2026-12-05"}}
    assert profile_from_dict(entry).preferences == {"dialect": "be", "detail_level": "simple"}
    assert "learning_profile" in entry  # the caller's dict is left alone
    del entry["learning_profile"]
    assert profile_from_dict(entry).preferences == {"dialect": "be"}


def test_every_demo_customer_has_a_dialect_the_voice_speaks():
    profiles = JsonProfileStore()
    for token in profiles.tokens():
        assert profiles.base(token).preferences.get("dialect") in VOICES, token


def _remember_many(path: str, worker: int, n: int) -> None:
    from css_deps.learning import JsonLearningStore
    store = JsonLearningStore(path)
    for i in range(n):
        store.remember(f"w{worker}-{i}", "detail_level", "simple")


def test_several_processes_on_one_file_lose_no_change(tmp_path):
    """Several pipeline instances share the file: every change is kept, and no write fails on another's temp file."""
    import multiprocessing

    path = str(tmp_path / "learning.json")
    ctx = multiprocessing.get_context("spawn")
    procs = [ctx.Process(target=_remember_many, args=(path, w, 40)) for w in range(4)]
    for p in procs:
        p.start()
    for p in procs:
        p.join(60)
        assert p.exitcode == 0
    from css_deps.learning import JsonLearningStore
    assert len(JsonLearningStore(path).get_all()) == 160
    assert not list(tmp_path.glob("*.tmp"))


def test_a_file_that_cannot_be_written_does_not_break_the_call(tmp_path):
    from css_deps.learning import JsonLearningStore
    blocked = tmp_path / "file"
    blocked.write_text("x")
    store = JsonLearningStore(blocked / "learning.json")  # its folder is a file: nothing can be written
    assert store.remember("lea", "detail_level", "simple") == {}
