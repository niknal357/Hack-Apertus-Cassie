"""Optional checks with the real weights. Skipped where they are missing; never downloads anything.

- the v5 head (``python -m dialect_id fetch``, 2.8 MB): loads, has the shipped policy, gives probabilities;
- the whole model (also torch, transformers and the phoneme recogniser in the Hugging Face cache): set
  DIALECT_ID_SMOKE_WAV to one or more 16-bit WAV files (separated by ``:``) of one Swiss German caller.
"""
import importlib.util
import os

import numpy as np
import pytest

from dialect_id import PhonemeNgramClassifier, weights


def _head_or_skip():
    try:
        e = weights.entry()
        states = weights.state()
    except Exception as ex:  # no manifest section, unreadable cache
        pytest.skip(f"no dialect-ID manifest entry ({type(ex).__name__})")
    if any(s != "ok" for s in states.values()):
        pytest.skip(f"head not fetched ({states}): python -m dialect_id fetch")
    return e


def test_real_head_loads_with_the_shipped_policy():
    e = _head_or_skip()
    head = PhonemeNgramClassifier(e.head, e.meta)
    assert head.labels[-1] == "Other" and len(head.labels) == 9
    assert set(head.policy.allow) == {"Bern", "Wallis", "St. Gallen"} and head.policy.tau == pytest.approx(0.7)
    assert head.policy.min_utts == 3 and head.policy.auto_switch == ()
    lp = head.logprobs("ɡ r ʏ ə t s i ː ɡ ʊ ə t ə t a ː k")
    assert lp is not None and np.isclose(np.exp(lp).sum(), 1)


def test_whole_model_on_a_real_call():
    e = _head_or_skip()
    wavs = [w for w in os.environ.get("DIALECT_ID_SMOKE_WAV", "").split(":") if w]
    if not wavs:
        pytest.skip("set DIALECT_ID_SMOKE_WAV to WAV files of one caller")
    if not (importlib.util.find_spec("torch") and importlib.util.find_spec("transformers")):
        pytest.skip("torch / transformers not installed (demo-one/backend/requirements-dialect-id.txt)")
    from huggingface_hub import try_to_load_from_cache
    if not isinstance(try_to_load_from_cache(e.front_end.repo, "config.json", revision=e.front_end.revision), str):
        pytest.skip(f"{e.front_end.repo} is not in the Hugging Face cache (1.26 GB; not downloaded by a test)")
    from dialect_id.__main__ import _wav
    from dialect_id.model import load
    did = load()
    call = did.call()
    for w in wavs:
        s = did.score(_wav(w))
        d = call.add(s.logprobs)
        print(w, f"{s.ms:.0f} ms", d.as_dict())
    assert d.turns >= 1 and 0 <= d.confidence <= 1
