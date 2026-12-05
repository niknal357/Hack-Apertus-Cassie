"""The per-call policy, without any model weights: same decisions as the experiment's reference code."""
import numpy as np
import pytest

from dialect_id import CODES, CallDialect, Policy

LABELS = ("Basel", "Bern", "Wallis", "Luzern", "Aargau", "Graubünden", "St. Gallen", "Zürich", "Other")
V5 = Policy(allow=("Bern", "Wallis", "St. Gallen"), tau=0.7, min_utts=3, window=10)


def reference(lps, labels, pol):
    """Independent reference calculation for the per-call policy."""
    if not lps:
        return {"dialect": None, "switch": None, "confidence": 0.0, "top": None}
    ev = lps[-pol.get("window", 10):]
    z = np.sum(ev, 0) / max(1.0, len(ev) ** 0.5)
    p = np.exp(z - z.max())
    p /= p.sum()
    c = int(p.argmax())
    ok = len(lps) >= pol["min_utts"] and labels[c] in pol["allow"] and p[c] >= pol["tau"]
    sw = None if not ok else ("auto" if labels[c] in pol.get("auto_switch", []) else "confirm")
    return {"dialect": labels[c] if ok else None, "switch": sw, "confidence": float(p[c]), "top": labels[c]}


def lp_for(label, strength=3.0):
    z = np.zeros(len(LABELS))
    z[LABELS.index(label)] = strength
    return z - np.log(np.exp(z).sum())


def test_matches_the_reference_on_random_calls():
    rng = np.random.default_rng(0)
    pol = {"allow": list(V5.allow), "tau": V5.tau, "min_utts": V5.min_utts, "window": V5.window}
    named = 0
    for _ in range(300):
        call, lps = CallDialect(LABELS, V5), []
        bias = rng.normal(0, 1.5, len(LABELS))
        for _ in range(rng.integers(1, 14)):
            z = bias + rng.normal(0, 1, len(LABELS))
            lp = z - np.log(np.exp(z).sum())
            lps.append(lp)
            got, want = call.add(lp), reference(lps, LABELS, pol)
            assert got.confidence == pytest.approx(want["confidence"])
            assert got.label == want["dialect"] and got.switch == want["switch"]
            assert got.dialect == (CODES[want["dialect"]] if want["dialect"] else None)
            assert got.top == CODES.get(want["top"], "other")
            named += got.dialect is not None
    assert named  # the random calls do reach a naming


def test_names_only_after_three_turns_and_only_allowed_labels():
    call = CallDialect(LABELS, V5)
    assert call.decision().dialect is None and call.decision().turns == 0
    assert call.add(lp_for("Bern")).dialect is None
    assert call.add(lp_for("Bern")).dialect is None
    d = call.add(lp_for("Bern"))
    assert (d.dialect, d.label, d.switch, d.turns) == ("be", "Bern", "confirm", 3) and d.confidence >= 0.7
    assert d.as_dict()["probs"]["be"] == pytest.approx(d.confidence, abs=1e-3)

    for never in ("Zürich", "Basel", "Graubünden", "Other"):
        c = CallDialect(LABELS, V5)
        for _ in range(5):
            d = c.add(lp_for(never, 8.0))
        assert d.dialect is None and d.switch is None and d.confidence > 0.9
        assert d.top == CODES.get(never, "other")


def test_turns_without_evidence_do_not_count_and_bad_shapes_fail():
    call = CallDialect(LABELS, V5)
    for _ in range(5):
        assert call.add(None).turns == 0
    with pytest.raises(ValueError):
        call.add(np.zeros(3))


def test_unsure_calls_abstain_and_reset_forgets():
    call = CallDialect(LABELS, V5)
    for _ in range(4):
        d = call.add(lp_for("Bern", 0.5))  # weak evidence: below tau
    assert d.dialect is None and d.top == "be" and d.confidence < 0.7
    call.reset()
    assert call.decision().turns == 0


def test_only_the_window_counts_and_auto_is_kept():
    pol = Policy(allow=("Wallis",), tau=0.6, min_utts=1, window=2, auto_switch=("Wallis",))
    call = CallDialect(LABELS, pol)
    for _ in range(6):
        call.add(lp_for("Bern", 6.0))
    call.add(lp_for("Wallis", 6.0))
    d = call.add(lp_for("Wallis", 6.0))  # the last two turns only
    assert (d.dialect, d.switch) == ("vs", "auto")


def test_most_heard_names_any_dialect_from_the_first_turn_and_switches():
    pol = Policy.most_heard(LABELS)
    assert set(pol.allow) == set(CODES) and pol.auto_switch == pol.allow and "Other" not in pol.allow
    call = CallDialect(LABELS, pol)
    d = call.add(lp_for("Basel", 0.5))  # one turn, barely ahead: still named, nothing to confirm
    assert (d.dialect, d.switch, d.turns) == ("bs", "auto", 1)


def test_most_heard_counts_the_whole_conversation():
    call = CallDialect(LABELS, Policy.most_heard(LABELS))
    for _ in range(12):  # Zürich ahead by 12 x 2.0
        call.add(lp_for("Zürich", 2.0))
    for _ in range(10):  # the last ten turns are all Bern (+10), the conversation as a whole is still Zürich
        d = call.add(lp_for("Bern", 1.0))
    assert d.dialect == "zh" and d.turns == 22
    for _ in range(15):  # Bern +25 against Zürich's 24: now heard most
        d = call.add(lp_for("Bern", 1.0))
    assert (d.dialect, d.switch) == ("be", "auto")


def test_most_heard_never_names_other_as_a_dialect():
    call = CallDialect(LABELS, Policy.most_heard(LABELS, other_tau=0.5))
    d = call.add(lp_for("Other", 5.0))
    assert d.dialect is None and d.switch is None and d.top == "other"


def test_strong_other_means_a_standard_german_speaker():
    call = CallDialect(LABELS, Policy.most_heard(LABELS, other_tau=0.5))
    d = call.add(lp_for("Other", 5.0))
    assert d.standard and d.label == "Other" and d.confidence >= 0.5 and d.as_dict()["standard"] is True


def test_other_on_top_but_below_the_gate_names_the_best_region():
    # Swiss German split over neighbouring regions: Other is the strongest single label, but not half of the evidence
    z = np.log(np.array([0.05, 0.05, 0.02, 0.2, 0.18, 0.02, 0.03, 0.15, 0.30]))
    call = CallDialect(LABELS, Policy.most_heard(LABELS, other_tau=0.5))
    d = call.add(z)
    assert not d.standard and (d.dialect, d.switch, d.top) == ("lu", "auto", "other")


def test_the_gate_follows_the_whole_call():
    call = CallDialect(LABELS, Policy.most_heard(LABELS, other_tau=0.5))
    assert call.add(lp_for("Other", 5.0)).standard
    for _ in range(3):
        d = call.add(lp_for("Bern", 5.0))
    assert not d.standard and d.dialect == "be"


def test_research_policy_ignores_the_gate():
    call = CallDialect(LABELS, V5)
    d = call.add(lp_for("Other", 5.0))
    assert not d.standard and d.dialect is None
