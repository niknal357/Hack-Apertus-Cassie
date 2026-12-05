"""The per-call decision: per-turn log-probabilities in, one dialect (or none) out.

Two rules, applied exactly as in ``experiments/dialect-id/src/dialect_id.py`` (``_Session.decision``) on branch
``t3/c29d9263``:

- evidence is the sum of the last ``window`` turns' calibrated log-probabilities (``window`` 0: every turn), divided
  by ``sqrt(n)``;
- a dialect is named only after ``min_utts`` turns with evidence, only if it is on the allow-list and only at
  confidence >= ``tau``; "Other" (French or Standard German speech) is never named;
- ``switch`` is ``"auto"`` for labels in ``auto_switch``, else ``"confirm"``: ask the caller first.

The pipeline uses ``most_heard``: the dialect heard most over the whole conversation, any of the 8, from the first
turn, switched without asking (the team's choice). With ``other_tau`` set (``most_heard`` sets it), "Other" decides
whether the caller speaks dialect at all: when its share of the call's evidence is at least ``other_tau`` the caller
is taken for a Standard German speaker (``Decision.standard``: no translation, the voice speaks Standard German);
below it the best of the 8 regions is named, even where "Other" alone is the strongest label (8 neighbouring regions
split the Swiss German share between them). The classifier's own research policy (``policy`` in the model's
``.json``, v5: only Bern, Wallis, St. Gallen at >= 0.70 after 3 turns, always confirm) is the one its precision was
measured for; ``Policy.from_meta`` reads it.

No numpy-free fallback: numpy is already a pipeline dependency.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Sequence

import numpy as np

# The classifier's labels -> the pipeline's dialect codes (demo-one/backend/main.py DIALECTS). "Other" has none.
CODES: dict[str, str] = {"Aargau": "ag", "Basel": "bs", "Bern": "be", "Graubünden": "gr", "Luzern": "lu",
                         "St. Gallen": "sg", "Wallis": "vs", "Zürich": "zh"}
OTHER = "Other"
WINDOW = 10


def _other_tau() -> float:
    """``DIALECT_ID_OTHER_TAU`` (default 0.5): the share of "Other" from which a caller counts as a Standard German
    speaker. A bad setting falls back to the default; above 1 the gate never closes."""
    import os
    try:
        return float(os.environ.get("DIALECT_ID_OTHER_TAU", "").strip() or 0.5)
    except ValueError:
        return 0.5


OTHER_TAU = _other_tau()

Switch = Literal["confirm", "auto"]


@dataclass(frozen=True)
class Policy:
    allow: tuple[str, ...]
    tau: float
    min_utts: int = 3
    window: int = WINDOW
    auto_switch: tuple[str, ...] = ()
    # Standard German gate (pipeline only): P(Other) >= other_tau -> Decision.standard; None: the research rule above
    other_tau: float | None = None

    @classmethod
    def from_meta(cls, policy: dict[str, Any]) -> "Policy":
        return cls(allow=tuple(policy["allow"]), tau=float(policy["tau"]), min_utts=int(policy["min_utts"]),
                   window=int(policy.get("window", WINDOW)), auto_switch=tuple(policy.get("auto_switch", ())))

    @classmethod
    def most_heard(cls, labels: Sequence[str], other_tau: float = OTHER_TAU) -> "Policy":
        """The voice speaks the dialect heard most over all of the conversation's turns: every dialect region, from
        the first turn, no threshold, switched without asking. When "Other" holds at least ``other_tau`` of the
        evidence the caller speaks Standard German (``Decision.standard``) and no dialect is named."""
        named = tuple(lab for lab in labels if lab in CODES)
        return cls(allow=named, tau=0.0, min_utts=1, window=0, auto_switch=named, other_tau=other_tau)


@dataclass(frozen=True)
class Decision:
    """What the voice says about the caller's dialect after this many turns.

    ``dialect``: a pipeline code ("be") when the policy names one, else None (keep the profile or the setting).
    ``top``: the strongest label with its code ("be"), ``"other"`` for not Swiss German, None before any evidence.
    ``standard``: the caller speaks Standard German (P(Other) >= ``Policy.other_tau``): no dialect, no translation.
    """
    dialect: str | None
    label: str | None
    switch: Switch | None
    confidence: float
    top: str | None
    turns: int
    probs: dict[str, float] = field(default_factory=dict)
    standard: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {"dialect": self.dialect, "label": self.label, "switch": self.switch,
                "confidence": round(self.confidence, 3), "top": self.top, "turns": self.turns,
                "probs": dict(self.probs), "standard": self.standard}


NO_DECISION = Decision(dialect=None, label=None, switch=None, confidence=0.0, top=None, turns=0)


def code_of(label: str) -> str:
    return CODES.get(label, "other")


class CallDialect:
    """One call's accumulator. ``add`` after every final German turn; ``decision`` at any time. Not thread-safe:
    the pipeline calls it on the event loop only (the model runs in a thread, this does not)."""

    def __init__(self, labels: Sequence[str], policy: Policy):
        self.labels = tuple(labels)
        self.policy = policy
        self._lps: list[np.ndarray] = []

    def reset(self) -> None:
        self._lps.clear()

    @property
    def turns(self) -> int:
        return len(self._lps)

    def add(self, logprobs: np.ndarray | Sequence[float] | None) -> Decision:
        """A turn without evidence (None: too short, no phonemes) is not counted."""
        if logprobs is not None:
            lp = np.asarray(logprobs, dtype=np.float64)
            if lp.shape != (len(self.labels),):
                raise ValueError(f"expected {len(self.labels)} log-probabilities, got shape {lp.shape}")
            self._lps.append(lp)
        return self.decision()

    def decision(self) -> Decision:
        if not self._lps:
            return NO_DECISION
        pol = self.policy
        ev = self._lps[-pol.window:] if pol.window > 0 else self._lps
        z = np.sum(ev, 0) / max(1.0, len(ev) ** 0.5)
        p = np.exp(z - z.max())
        p /= p.sum()
        c = int(p.argmax())
        if pol.other_tau is not None:
            return self._gated(p, c)
        label = self.labels[c]
        named = len(self._lps) >= pol.min_utts and label in pol.allow and label != OTHER and p[c] >= pol.tau \
            and label in CODES
        switch: Switch | None = None if not named else ("auto" if label in pol.auto_switch else "confirm")
        return Decision(dialect=CODES[label] if named else None, label=label if named else None, switch=switch,
                        confidence=float(p[c]), top=code_of(label), turns=len(self._lps),
                        probs={code_of(lab): round(float(v), 3) for lab, v in zip(self.labels, p)})

    def _gated(self, p: np.ndarray, top: int) -> Decision:
        """The pipeline's rule: Standard German when "Other" holds ``other_tau`` of the evidence, else the best region."""
        pol = self.policy
        probs = {code_of(lab): round(float(v), 3) for lab, v in zip(self.labels, p)}
        p_other = float(sum(v for lab, v in zip(self.labels, p) if lab == OTHER))
        enough = len(self._lps) >= pol.min_utts
        if enough and p_other >= float(pol.other_tau or 0.0):
            return Decision(dialect=None, label=OTHER, switch=None, confidence=p_other, top=code_of(self.labels[top]),
                            turns=len(self._lps), probs=probs, standard=True)
        regions = [i for i, lab in enumerate(self.labels) if lab in CODES and lab in pol.allow]
        if not enough or not regions:
            return Decision(dialect=None, label=None, switch=None, confidence=float(p[top]),
                            top=code_of(self.labels[top]), turns=len(self._lps), probs=probs)
        c = max(regions, key=lambda i: p[i])
        label = self.labels[c]
        ok = p[c] >= pol.tau
        switch: Switch | None = None if not ok else ("auto" if label in pol.auto_switch else "confirm")
        return Decision(dialect=CODES[label] if ok else None, label=label if ok else None, switch=switch,
                        confidence=float(p[c]), top=code_of(self.labels[top]), turns=len(self._lps), probs=probs)
