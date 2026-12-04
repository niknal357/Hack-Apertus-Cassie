"""Pre-rendered filler / backchannel clips per dialect.

Played the moment the caller stops speaking, so the line is never silent while Whisper,
the 70B answer and the translator run. Rendered once with Piper to
``~/apertus-data/fillers/<dialect>/<id>.wav``.

Protocol v2 groups the clips into kinds (``FILLER_KINDS``: ack / think / calc / handover, 3-4 ids
each); ``prepared.PreparedVoice.filler_pack()`` serves them, rendered by
``translation/scripts/render_prepared.py`` to ``~/apertus-data/prepared_wav/<d>/filler.<id>.wav``.
The five original ids and functions below keep working unchanged.

NEEDS NATIVE REVIEW: every phrase below is a hand-written approximation of the dialect
(written in the SwissDial/Dieth-like spelling the voices were trained on). Have a native speaker
per dialect check spelling and listen to the rendered clip before the demo.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

FILLER_DIR = Path(os.environ.get("DIALECT_FILLER_DIR", os.path.expanduser("~/apertus-data/fillers")))

FILLER_IDS = ("mhm", "luege", "guetfrog", "rechne", "verbinde")

# id -> dialect -> text.  review status: all "needs native review".
FILLERS: dict[str, dict[str, str]] = {
    "mhm": {d: "Mhm, jo." if d in ("bs", "be", "vs") else "Mhm, ja." for d in
            ("ag", "be", "bs", "gr", "lu", "sg", "vs", "zh")},
    "luege": {
        "ag": "Momänt bitte, ich luege das grad aa.",
        "be": "Momänt bitte, i luege das grad aa.",
        "bs": "Momänt bitte, ich lueg das grad aa.",
        "gr": "Momänt bitte, i luag das grad aa.",
        "lu": "Momänt bitte, ich luege das grad aa.",
        "sg": "Momänt bitte, ich luege da grad aa.",
        "vs": "Momänt bitte, ich lüege das grad aa.",
        "zh": "Momänt bitte, ich luege das grad aa.",
    },
    "guetfrog": {
        "ag": "Guet Frog.",
        "be": "Gueti Frag.",
        "bs": "Gueti Frog.",
        "gr": "Guati Frog.",
        "lu": "Gueti Frag.",
        "sg": "Gueti Frog.",
        "vs": "Güeti Fraag.",
        "zh": "Gueti Frag.",
    },
    "rechne": {
        "ag": "Ich rächne das schnäll us.",
        "be": "I rächne das schnäll us.",
        "bs": "Ich rächne das schnäll us.",
        "gr": "I rächna das schnell us.",
        "lu": "Ich rächne das schnäll us.",
        "sg": "Ich rechne da schnell us.",
        "vs": "Ich rächne das schnäll üss.",
        "zh": "Ich rächne das schnäll us.",
    },
    "verbinde": {
        "ag": "Ich verbinde Si gärn wiiter.",
        "be": "I verbinde Öich gärn wiiter.",
        "bs": "Ich verbind Si gärn wiiter.",
        "gr": "I verbinda Si gära wiiter.",
        "lu": "Ich verbinde Si gärn wiiter.",
        "sg": "Ich verbinde Si gern wiiter.",
        "vs": "Ich verbinde Ew gäre wiiter.",
        "zh": "Ich verbinde Si gärn wiiter.",
    },
}

_D = ("ag", "be", "bs", "gr", "lu", "sg", "vs", "zh")

# Filler kinds for protocol v2 (docs/fast-voice-plan.md): the browser plays an `ack` right after
# commit, `think` / `calc` / `handover` when the server sends `filler {kind}`. 3-4 variants each, so
# the browser can avoid repeating one id in a row. `ack` clips must stay <= 0.6 s (they are
# rendered with leading/trailing silence trimmed, see `trim_silence`).
FILLERS.update({
    # ---- ack: very short backchannels
    "ack_mhm": {d: "Mhm." for d in _D},
    "ack_jo": {d: "Jo." if d in ("bs", "be", "vs") else "Ja." for d in _D},
    # no "Genau." / "Guet.": the ack plays before the question is understood, and agreeing with
    # "my card was stolen" sounds wrong; only neutral "I'm listening" sounds
    "ack_okay": {d: "Okay." for d in _D},
    # ---- think
    "think_lueg": {
        "ag": "Momänt, ech luege schnäll.",
        "be": "Momänt, i luege schnäu.",
        "bs": "Momänt, ich lueg schnäll.",
        "gr": "Moment, i luag schnell.",
        "lu": "Momänt, ech luege schnäll.",
        "sg": "Moment, i lueg schnell.",
        "vs": "Momänt, ich lüegu schnäll.",
        "zh": "Momänt, ich lueg schnäll.",
    },
    "think_sekunde": {
        "ag": "Ei Sekunde, bitte.",
        "be": "Ei Sekunde, bitte.",
        "bs": "Ei Sekunde, bitte.",
        "gr": "Ai Sekunda, bitte.",
        "lu": "Ei Sekunde, bitte.",
        "sg": "Ei Sekunde, bitte.",
        "vs": "Eis Sekundli, bitte.",
        "zh": "Ei Sekunde, bitte.",
    },
    # ---- calc
    "calc_moment": {
        "ag": "Momänt, ech rächne.",
        "be": "Momänt, i rächne.",
        "bs": "Momänt, ich rächne.",
        "gr": "Moment, i rächna.",
        "lu": "Momänt, ech rächne.",
        "sg": "Moment, i rechne.",
        "vs": "Momänt, ich rächnu.",
        "zh": "Momänt, ich rächne.",
    },
    "calc_grad": {
        "ag": "Ech rächne Ehne das grad us.",
        "be": "I rächne Öich das grad us.",
        "bs": "Ich rächne Ihne das grad us.",
        "gr": "I rächna Ihna das grad us.",
        "lu": "Ech rächne Ihne das grad us.",
        "sg": "I rechne Ihne da grad us.",
        "vs": "Ich rächnu Ine das grad üss.",
        "zh": "Ich rächne Ihne das grad us.",
    },
    # ---- handover
    "handover_moment": {
        "ag": "En Momänt, ech verbende Si.",
        "be": "E Momänt, i verbinde Öich.",
        "bs": "Ä Momänt, ich verbind Si.",
        "gr": "An Moment, i verbind Si.",
        "lu": "En Momänt, ech verbende Si.",
        "sg": "En Moment, i verbind Si.",
        "vs": "Äs Momäntli, ich verbindu Schii.",
        "zh": "En Momänt, ich verbinde Si.",
    },
    "handover_draa": {
        "ag": "Bitte bliibed Si draa.",
        "be": "Bitte bliibet Dir draa.",
        "bs": "Bitte bliibe Si draa.",
        "gr": "Bitte bliibend Si dra.",
        "lu": "Bitte bliibed Si draa.",
        "sg": "Bitte bliibed Si draa.",
        "vs": "Bitte bliibunt Schii dra.",
        "zh": "Bitte bliibed Si draa.",
    },
})

# kind -> filler ids (the five original ids are reused where they fit).
FILLER_KINDS: dict[str, tuple[str, ...]] = {
    "ack": ("ack_mhm", "ack_jo", "ack_okay"),
    "think": ("luege", "guetfrog", "think_lueg", "think_sekunde"),
    "calc": ("rechne", "calc_moment", "calc_grad"),
    "handover": ("verbinde", "handover_moment", "handover_draa"),
}
ACK_MAX_S = 0.6

_RULES: list[tuple[str, re.Pattern]] = [
    # personal data / handover first: these must not be answered by the bot
    ("verbinde", re.compile(
        r"(mitarbeit|berater|beraterin|mensch|person\b|verbind|weiterleit|persönlich|adresse|"
        r"adressänderung|versichertennummer|kundennummer|geburtsdatum|iban|kündig|beschwer|"
        r"umzug|meine daten|daten ändern|vertrag ändern)", re.I)),
    ("rechne", re.compile(
        r"(rechnung|betrag|franken|chf|\bfr\.|kosten|bezahl|zahl|franchise|selbstbehalt|"
        r"prämie|rückerstatt|abrechnung|wie viel|wieviel|\d)", re.I)),
]


def pick_filler(transcript_de: str) -> str:
    """Filler id for a Standard German transcript (keyword rules; default 'luege')."""
    for fid, rx in _RULES:
        if rx.search(transcript_de or ""):
            return fid
    return "luege"


_KIND_OF_LEGACY = {"mhm": "ack", "luege": "think", "guetfrog": "think", "rechne": "calc", "verbinde": "handover"}


def kind_of(fid: str) -> str:
    """Filler kind of an id ("rechne" -> "calc")."""
    for kind, ids in FILLER_KINDS.items():
        if fid in ids:
            return kind
    return _KIND_OF_LEGACY.get(fid, "think")


def pick_kind(transcript_de: str) -> str:
    """Filler kind for a Standard German transcript: handover / calc / think (same rules as pick_filler)."""
    return kind_of(pick_filler(transcript_de))


def trim_silence(pcm: bytes, sample_rate: int, threshold: int = 400, pad_ms: int = 30) -> bytes:
    """Cut leading/trailing near-silence from int16 mono PCM (Piper adds ~0.1-0.2 s each side),
    keeping `pad_ms` so the clip does not start with a click."""
    import array

    a = array.array("h")
    a.frombytes(pcm[: len(pcm) - len(pcm) % 2])
    loud = [i for i in range(len(a)) if abs(a[i]) > threshold]
    if not loud:
        return pcm
    pad = int(sample_rate * pad_ms / 1000)
    lo, hi = max(0, loud[0] - pad), min(len(a), loud[-1] + pad + 1)
    return a[lo:hi].tobytes()


def filler_path(dialect: str, fid: str) -> Path:
    return FILLER_DIR / dialect / f"{fid}.wav"


def render_all(tts=None, dialects=None, force: bool = False) -> list[Path]:
    from .tts import DialectTTS

    tts = tts or DialectTTS()
    out = []
    for fid, per in FILLERS.items():
        for d, text in per.items():
            if dialects and d not in dialects:
                continue
            p = filler_path(d, fid)
            if force or not p.exists():
                tts.to_wav(text, d, p)
            out.append(p)
    return out


def load_filler(dialect: str, fid: str) -> bytes:
    """WAV bytes of a pre-rendered clip (renders it on the fly if missing)."""
    p = filler_path(dialect, fid)
    if not p.exists():
        render_all(dialects=[dialect])
    return p.read_bytes()


if __name__ == "__main__":
    import sys

    ds = sys.argv[1:] or None
    paths = render_all(dialects=ds, force=True)
    print(f"rendered {len(paths)} clips to {FILLER_DIR}")
