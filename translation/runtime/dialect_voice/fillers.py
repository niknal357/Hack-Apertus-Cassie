"""Pre-rendered filler / backchannel clips per dialect.

Played the moment the caller stops speaking, so the line is never silent while Whisper,
the 70B answer and the translator run. Rendered once with Piper to
``~/apertus-data/fillers/<dialect>/<id>.wav``.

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
