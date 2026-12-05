"""The head and the weights tool, with a tiny made-up head and temporary files: no real weights, no torch."""
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
import pytest

from dialect_id import DialectID, PhonemeNgramClassifier, Policy
from dialect_id import weights

LABELS = ["Bern", "Wallis", "Other"]
VOCAB = ["a", "b", "a b", "b a", "a b a"]


def tiny_head(tmp_path: Path, policy=None):
    rng = np.random.default_rng(1)
    npz, meta = tmp_path / "head.npz", tmp_path / "head.json"
    np.savez(npz, idf=rng.uniform(1, 2, len(VOCAB)), coef=rng.normal(0, 1, (len(LABELS), len(VOCAB))),
             intercept=rng.normal(0, 0.1, len(LABELS)))
    meta.write_text(json.dumps({"version": "tiny", "labels": LABELS, "vocab": VOCAB, "ngram": [1, 3],
                                "temperature": 1.5, "phoneme_model": "facebook/wav2vec2-xlsr-53-espeak-cv-ft",
                                "policy": policy or {"allow": ["Bern", "Wallis"], "tau": 0.5, "min_utts": 1}}))
    return npz, meta


def reference_logprobs(head, phon):
    """experiments/dialect-id/src/dialect_id.py: PhonemeNgramClassifier.logits + DialectID.phon_logprobs."""
    t = phon.split(); cnt = {}
    for n in range(head.nmin, head.nmax + 1):
        for g in zip(*[t[i:] for i in range(n)]):
            j = head.vocab.get(" ".join(g))
            if j is not None: cnt[j] = cnt.get(j, 0) + 1
    if not cnt: return None
    idx = np.fromiter(cnt, int); val = (1 + np.log(np.fromiter(cnt.values(), float))) * head.idf[idx]
    val /= np.linalg.norm(val) + 1e-12
    z = (head.coef[:, idx] @ val + head.b) / head.meta["temperature"]
    return z - np.log(np.exp(z - z.max()).sum()) - z.max()


def test_head_matches_the_reference(tmp_path):
    head = PhonemeNgramClassifier(*tiny_head(tmp_path))
    for phon in ("a b a b", "b", "a a a b a", "x y z", ""):
        got, want = head.logprobs(phon), reference_logprobs(head, phon)
        if want is None:
            assert got is None
        else:
            assert np.allclose(got, want) and np.isclose(np.exp(got).sum(), 1)


def test_dialect_id_scores_turns_with_a_fake_recogniser(tmp_path):
    head = PhonemeNgramClassifier(*tiny_head(tmp_path))
    heard = []
    did = DialectID(head, lambda x: heard.append(len(x)) or "a b a", name="tiny")
    assert did.score(np.zeros(4000, np.float32)).logprobs is None and not heard  # under 0.5 s: never recognised
    s = did.score(np.zeros(16000, np.float32))
    assert heard == [16000] and s.phonemes == 3 and s.seconds == 1.0 and s.logprobs.shape == (3,)
    call = did.call()
    assert call.policy == Policy.most_heard(head.labels) and head.policy.tau == 0.5  # the pipeline's rule, not the .json's
    d = call.add(s.logprobs)
    assert d.turns == 1 and d.top in ("be", "vs", "other")
    no_words = DialectID(head, lambda x: "q r s")
    assert no_words.score(np.zeros(16000)).logprobs is None


def test_a_head_that_does_not_fit_its_labels_is_refused(tmp_path):
    npz, meta = tiny_head(tmp_path)
    m = json.loads(meta.read_text()); m["labels"] = ["Bern", "Other"]; meta.write_text(json.dumps(m))
    with pytest.raises(ValueError):
        PhonemeNgramClassifier(npz, meta)


def _manifest(tmp_path, files):
    p = tmp_path / "manifest.json"
    p.write_text(json.dumps({"translators": {}, "dialect_id": {"default": "t", "models": {"t": {
        "front_end": {"repo": "facebook/wav2vec2-xlsr-53-espeak-cv-ft", "revision": "abc"}, "license": "test",
        "files": files}}}}))
    return p


def test_fetch_checks_sha256_from_a_path_and_from_git(tmp_path, monkeypatch):
    src = tmp_path / "src"; src.mkdir()
    (src / "h.npz").write_bytes(b"weights")
    blob = subprocess.run(["git", "-C", str(weights.ROOT), "cat-file", "blob", "HEAD:LICENSE"],
                          capture_output=True, check=True).stdout
    files = {"weights": {"name": "t.npz", "url": str(src / "h.npz"), "sha256": hashlib.sha256(b"weights").hexdigest()},
             "meta": {"name": "t.json", "url": "git:HEAD:LICENSE", "sha256": hashlib.sha256(blob).hexdigest()}}
    monkeypatch.setenv("CSS_MODELS_MANIFEST", str(_manifest(tmp_path, files)))
    monkeypatch.setenv("CSS_MODELS_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("CSS_MODELS_SOURCES", str(tmp_path / "none.json"))
    monkeypatch.delenv("CSS_MODELS_MIRROR", raising=False)
    monkeypatch.delenv("DIALECT_ID_MODEL", raising=False)
    assert weights.state() == {"t.npz": "missing", "t.json": "missing"}
    e = weights.fetch(quiet=True)
    assert e.head.read_bytes() == b"weights" and e.meta.read_bytes() == blob
    assert e.front_end.revision == "abc" and weights.state() == {"t.npz": "ok", "t.json": "ok"}

    e.head.write_bytes(b"changed")  # a damaged file is fetched again
    assert weights.fetch(quiet=True).head.read_bytes() == b"weights"

    files["weights"]["sha256"] = "0" * 64  # no source gives the pinned file
    monkeypatch.setenv("CSS_MODELS_MANIFEST", str(_manifest(tmp_path, files)))
    e.head.unlink()
    with pytest.raises(FileNotFoundError):
        weights.fetch(quiet=True)
    assert not e.head.exists()


def test_the_repository_manifest_names_the_v5_head():
    e = weights.entry()
    assert e.name == "dialect-v5" and e.front_end.repo == "facebook/wav2vec2-xlsr-53-espeak-cv-ft"
    assert e.front_end.revision and e.license == "Apache-2.0"
    assert {s.name for s in e.specs} == {"dialect-id-v5.npz", "dialect-id-v5.json"} and all(s.sha256 for s in e.specs)


def test_the_shipped_head_is_read_in_place_from_the_repository():
    e = weights.entry()  # the repository's manifest
    assert e.head == weights.ROOT / "dialect_id" / "models" / "dialect-id-v5.npz"
    assert weights.state() == {"dialect-id-v5.npz": "ok", "dialect-id-v5.json": "ok"}
    assert weights.fetch(quiet=True).head == e.head  # nothing copied, nothing downloaded


def test_repo_paths_stay_inside_the_repository():
    from types import SimpleNamespace
    for bad in ("repo:../x.npz", "repo:/etc/passwd"):
        with pytest.raises(ValueError):
            weights.file_path(SimpleNamespace(url=bad, path=None))
