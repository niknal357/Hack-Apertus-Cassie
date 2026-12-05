"""The classifier as an HTTP service (remote.py), with a fake model: no torch, no weights."""
import threading

import numpy as np
import pytest

from dialect_id import CODES, RemoteDialectID, TurnScore
from dialect_id.remote import make_server, read_wav, wav_bytes

LABELS = ("Basel", "Bern", "Wallis", "Luzern", "Aargau", "Graubünden", "St. Gallen", "Zürich", "Other")


class FakeModel:
    name, device, labels = "fake-v0", "cpu", LABELS

    def __init__(self, top="Bern"):
        self.top, self.seen = top, []

    def score(self, x):
        self.seen.append(len(x))
        z = np.zeros(len(LABELS)); z[LABELS.index(self.top)] = 4.0
        return TurnScore(z - np.log(np.exp(z).sum()), 42, len(x) / 16000, 1.0)


@pytest.fixture
def service():
    model = FakeModel()
    srv = make_server(model, "127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield model, f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


def test_wav_round_trip():
    x = np.sin(np.linspace(0, 100, 16000)).astype(np.float32) * 0.5
    assert np.allclose(read_wav(wav_bytes(x)), x, atol=1e-3)


def test_remote_scores_a_turn_and_the_call_decides_here(service):
    model, url = service
    did = RemoteDialectID(url, labels=LABELS)
    assert did.health()["model"] == "fake-v0"
    s = did.score(np.zeros(32000, np.float32))
    assert model.seen == [32000] and s.phonemes == 42 and s.logprobs.shape == (9,)
    d = did.call().add(s.logprobs)
    assert d.dialect == "be" and not d.standard


def test_remote_standard_german_speaker(service):
    model, url = service
    model.top = "Other"
    did = RemoteDialectID(url, labels=LABELS)
    d = did.call().add(did.score(np.zeros(16000, np.float32)).logprobs)
    assert d.standard and d.dialect is None


def test_a_service_with_another_head_is_refused(service):
    _, url = service
    with pytest.raises(RuntimeError, match="other labels"):
        RemoteDialectID(url, labels=LABELS[:-1] + ("Unknown",)).score(np.zeros(16000, np.float32))


def test_a_service_that_is_away_raises_and_the_turn_has_no_evidence():
    did = RemoteDialectID("http://127.0.0.1:9", timeout_s=0.5, labels=LABELS)
    with pytest.raises(OSError):
        did.score(np.zeros(16000, np.float32))


def test_labels_come_from_the_head_in_the_repository():
    assert set(CODES) <= set(RemoteDialectID("http://127.0.0.1:9").labels)


@pytest.fixture
def locked():
    model = FakeModel()
    srv = make_server(model, "127.0.0.1", 0, token="s3cret")
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield model, f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


def test_a_token_locks_score_but_not_health(locked):
    model, url = locked
    assert RemoteDialectID(url, labels=LABELS, token="").health()["ok"]  # /health stays open
    with pytest.raises(RuntimeError, match="401.*DIALECT_ID_TOKEN"):
        RemoteDialectID(url, labels=LABELS, token="").score(np.zeros(16000, np.float32))
    with pytest.raises(RuntimeError, match="401"):
        RemoteDialectID(url, labels=LABELS, token="wrong").score(np.zeros(16000, np.float32))
    assert model.seen == []
    s = RemoteDialectID(url, labels=LABELS, token="s3cret").score(np.zeros(16000, np.float32))
    assert s.logprobs is not None and model.seen == [16000]


def test_the_token_comes_from_the_environment(locked, monkeypatch):
    _, url = locked
    monkeypatch.setenv("DIALECT_ID_TOKEN", "s3cret")
    assert RemoteDialectID(url, labels=LABELS).score(np.zeros(16000, np.float32)).logprobs is not None


def test_no_token_on_the_server_means_open(service):
    _, url = service
    assert RemoteDialectID(url, labels=LABELS, token="anything").score(np.zeros(16000, np.float32)).logprobs is not None
