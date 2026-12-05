"""Conversation state. It survives barge-in and is the only memory between turns.
Nothing in here is raw caller text: only cleaned text (see sanitize.py) and structured values.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

_PHONE = re.compile(r"(?<!\d)0\d{2,3}(?:[ ’']?\d{2,3}){2,3}(?!\d)")


@dataclass(frozen=True)
class Sentence:
    text: str
    fixed: bool = False
    source_ids: tuple[str, ...] = ()
    layer: str = "deep"
    kind: str = ""  # which template or step produced it (for traces and repeat)


@dataclass
class Figures:
    bill: float | None = None
    franchise: float | None = None
    franchise_used: float | None = None
    franchise_left: float | None = None
    franchise_all_used: bool = False
    copay_used: float | None = None
    hospital_days: int | None = None
    child: bool = False
    example: bool = False
    hospital_exempt: bool = False  # young adult in education: no hospital contribution (plan._hospital_exempt)

    def as_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v not in (None, False)}


@dataclass
class Spoken:
    """One Say and what the player reported about it."""

    seq: int
    sentence: Sentence
    emitted_at: float
    status: str = "queued"  # queued | started | finished | interrupted | cancelled
    heard: str = ""


@dataclass
class TurnRecord:
    turn_id: int
    user: str = ""  # cleaned
    behaviour: str = ""
    says: list[Spoken] = field(default_factory=list)
    done: bool = False  # TurnDone emitted
    cancelled: bool = False

    def unfinished(self) -> list[Spoken]:
        return [s for s in self.says if s.status in ("queued", "started", "interrupted")]


@dataclass
class State:
    lang: str = "de"
    detail: str = "normal"  # simple | normal | fast
    consent: bool = True
    profile: Any = None  # css_contract.Profile
    figures: Figures = field(default_factory=Figures)
    open_question: tuple[str, ...] = ()  # figures we asked for
    offer: str | None = None  # "example" | "compare": something we offered to do
    asked_used: int = 0  # how often we asked for the amount already used
    explained: list[str] = field(default_factory=list)
    last_answer: list[Sentence] = field(default_factory=list)  # last substantive answer, for "repeat"
    last_cards: list = field(default_factory=list)  # its cards: a repeated amount needs its card again
    last_behaviour: str = ""
    after_bill: dict | None = None  # deductible and co-payment used once the last calculated bill is counted
    unheard: list[Sentence] = field(default_factory=list)  # cut off by a barge-in, not yet said again
    heard_of_cut: str = ""  # the words of the interrupted sentence the caller did hear
    had_id: bool = False  # the previous turn contained an identification number
    turns: list[TurnRecord] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """The structured part of the state as plain JSON values, for a store outside this process.
        No text at all: not the caller's words (`turns`), not what was said (`last_answer`, `unheard`,
        `heard_of_cut`, `last_cards`), and not the profile (it is loaded again from its token)."""
        return {
            "v": 1, "lang": self.lang, "detail": self.detail, "consent": self.consent,
            "figures": self.figures.as_dict(), "open_question": list(self.open_question), "offer": self.offer,
            "asked_used": self.asked_used, "explained": list(self.explained), "last_behaviour": self.last_behaviour,
            "after_bill": dict(self.after_bill) if self.after_bill is not None else None, "had_id": self.had_id,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "State":
        """A state from `to_dict`. Unknown keys are ignored and a value of the wrong type keeps the default,
        so an old or damaged record never stops a session."""
        st = cls()
        if not isinstance(d, dict):
            return st

        def num(v: Any) -> bool:
            return isinstance(v, (int, float)) and not isinstance(v, bool)

        if d.get("lang") in ("de", "fr", "en"):  # the languages the harness answers in
            st.lang = d["lang"]
        if d.get("detail") in ("simple", "normal", "fast"):
            st.detail = d["detail"]
        if isinstance(d.get("consent"), bool):
            st.consent = d["consent"]
        f = d.get("figures") if isinstance(d.get("figures"), dict) else {}
        for k in ("bill", "franchise", "franchise_used", "franchise_left", "copay_used"):
            if num(f.get(k)) and f[k] >= 0:
                setattr(st.figures, k, float(f[k]))
        if isinstance(f.get("hospital_days"), int) and not isinstance(f.get("hospital_days"), bool):
            st.figures.hospital_days = f["hospital_days"]
        for k in ("franchise_all_used", "child", "example", "hospital_exempt"):
            if isinstance(f.get(k), bool):
                setattr(st.figures, k, f[k])
        keys = ("bill", "franchise", "franchise_used", "copay_used")  # every figure the router can ask for
        if isinstance(d.get("open_question"), list):
            st.open_question = tuple(k for k in d["open_question"] if k in keys)
        if d.get("offer") in ("example", "compare"):
            st.offer = d["offer"]
        if isinstance(d.get("asked_used"), int) and not isinstance(d.get("asked_used"), bool):
            st.asked_used = max(0, d["asked_used"])
        if isinstance(d.get("explained"), list):
            st.explained = [t for t in d["explained"] if isinstance(t, str) and re.fullmatch(r"[a-z_]{1,40}", t)]
        if d.get("last_behaviour") in ("answer", "calculate", "clarify", "factors", "handover", "fixed"):
            st.last_behaviour = d["last_behaviour"]
        a = d.get("after_bill")
        if isinstance(a, dict) and all(num(a.get(k)) for k in ("franchise", "franchise_used", "copay_used")):
            st.after_bill = {k: a[k] for k in ("franchise", "franchise_used", "copay_used")}
        if isinstance(d.get("had_id"), bool):
            st.had_id = d["had_id"]
        return st

    def context(self) -> str:
        """What the reader needs from earlier turns. Short, and free of personal data by construction."""
        lines: list[str] = []
        f = self.figures.as_dict()
        if f:
            lines.append("Known figures: " + ", ".join(f"{k}={v:g}" if isinstance(v, float) else f"{k}={v}"
                                                         for k, v in f.items()))
        if self.profile is not None:
            lines.append("The customer is logged in; their deductible and amounts used are known from the profile.")
        for t in self.turns[-3:]:
            if t.user:
                lines.append(f"CUSTOMER: {t.user}")
            heard = " ".join((s.sentence.text if s.status == "finished" else s.heard) for s in t.says
                             if s.status in ("finished", "interrupted") and s.sentence.layer == "deep").strip()
            if heard:
                heard = _PHONE.sub("(phone number)", heard)  # contact numbers are no figures of the caller
                lines.append(f"ASSISTANT: {heard[-400:]}")
            if t.cancelled:
                lines.append("(The customer interrupted the assistant here.)")
        if self.open_question:
            lines.append("The assistant asked the customer for: " + ", ".join(self.open_question))
        if self.offer:
            lines.append({"example": "The assistant offered to calculate a general example.",
                          "compare": "The assistant offered to calculate all deductible levels with an example."}
                         [self.offer])
        return "\n".join(lines)
