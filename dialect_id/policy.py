"""The per-call decision: per-turn log-probabilities in, one dialect (or none) out.

The rule is the shipped policy of the classifier (``policy`` in the model's ``.json``), applied exactly as in
``experiments/dialect-id/src/dialect_id.py`` (``_Session.decision``) on branch ``t3/c29d9263``:

- evidence is the sum of the last ``window`` turns' calibrated log-probabilities, divided by ``sqrt(n)``;
- a dialect is named only after ``min_utts`` turns with evidence, only if it is on the allow-list (v5: Bern, Wallis,
  St. Gallen) and only at confidence >= ``tau`` (v5: 0.70);
- "Other" (French or Standard German speech) is never named; nor are Zürich, Basel and Graubünden in v5;
- ``switch`` is ``"auto"`` for labels in ``auto_switch`` (none in v5), else ``"confirm"``: ask the caller first.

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

Switch = Literal["confirm", "auto"]


@dataclass(frozen=True)
class Policy:
    allow: tuple[str, ...]
    tau: float
    min_utts: int = 3
    window: int = WINDOW
    auto_switch: tuple[str, ...] = ()

    @classmethod
    def from_meta(cls, policy: dict[str, Any]) -> "Policy":
        return cls(allow=tuple(policy["allow"]), tau=float(policy["tau"]), min_utts=int(policy["min_utts"]),
                   window=int(policy.get("window", WINDOW)), auto_switch=tuple(policy.get("auto_switch", ())))


@dataclass(frozen=True)
class Decision:
    """What the voice says about the caller's dialect after this many turns.

    ``dialect``: a pipeline code ("be") when the policy names one, else None (keep the profile or the setting).
    ``top``: the strongest label with its code ("be"), ``"other"`` for not Swiss German, None before any evidence.
    """
    dialect: str | None
    label: str | None
    switch: Switch | None
    confidence: float
    top: str | None
    turns: int
    probs: dict[str, float] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {"dialect": self.dialect, "label": self.label, "switch": self.switch,
                "confidence": round(self.confidence, 3), "top": self.top, "turns": self.turns,
                "probs": dict(self.probs)}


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
        ev = self._lps[-pol.window:]
        z = np.sum(ev, 0) / max(1.0, len(ev) ** 0.5)
        p = np.exp(z - z.max())
        p /= p.sum()
        c = int(p.argmax())
        label = self.labels[c]
        named = len(self._lps) >= pol.min_utts and label in pol.allow and label != OTHER and p[c] >= pol.tau \
            and label in CODES
        switch: Switch | None = None if not named else ("auto" if label in pol.auto_switch else "confirm")
        return Decision(dialect=CODES[label] if named else None, label=label if named else None, switch=switch,
                        confidence=float(p[c]), top=code_of(label), turns=len(self._lps),
                        probs={code_of(lab): round(float(v), 3) for lab, v in zip(self.labels, p)})
