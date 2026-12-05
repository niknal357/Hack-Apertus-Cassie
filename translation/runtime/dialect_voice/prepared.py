"""Prepared dialect sentences: the harness's fixed Standard German sentences, already in the caller's dialect.

Almost every answer of ``css_harness`` is a prepared sentence from ``css_harness/texts.py`` (legal
replies, explanations, calculation templates with amounts filled in by code, clarifying questions).
Each of them exists here in 8 dialects (``prepared_data/<d>.json``) and, for the sentences without
slots, as a pre-rendered WAV (``~/apertus-data/prepared_wav/<d>/<id>.<text hash>.wav``, made by
``translation/scripts/render_prepared.py``). A hit skips the live translator; a slot-free hit with a
WAV also skips Piper.

    pv = PreparedVoice("be")
    hit = pv.lookup("Zusammen zahlen Sie 790 Franken, und die Versicherung übernimmt 710 Franken.")
    # Prepared(text="Zäme zahlet Dir 790 Franke, und d Versicherig übernimmt 710 Franke.", wav=None,
    #          source="calc.total.1", ...)
    pv.lookup("Wie hoch ist die Rechnung?").wav        # Path to the rendered WAV, or None
    pv.filler_pack()                                   # {"ack": [(id, text, wav_bytes)], "think": [...], ...}

Matching (``lookup``):
1. normalise (quotes, apostrophes, spaces) and look the sentence up exactly;
2. else match it against every template ("... {bill} Franken ...", amounts / years / dates / a card
   title as regex groups), fill the dialect template with the same strings (the runtime's format,
   e.g. "1000", "65.50") and check with ``guard.numbers`` that the dialect sentence has exactly the
   numbers of the German one;
3. else, for a text of several sentences, or "Ein Beispiel: <sentence>", every part must hit.
Anything else returns None: the caller takes the live path (translator -> number guard -> Piper).

The dialect texts are machine translations marked ``needs_native_review`` (see prepared_data/README.md).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import uuid
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from . import fillers as _fillers
from .guard import numbers as _numbers

DATA_DIR = Path(__file__).resolve().parent / "prepared_data"
WAV_DIR = Path(os.environ.get("PREPARED_WAV_DIR", os.path.expanduser("~/apertus-data/prepared_wav")))
DIALECTS = ("ag", "be", "bs", "gr", "lu", "sg", "vs", "zh")
def text_key(text: str) -> str:
    """Short hash of a dialect text, part of its WAV file name."""
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:8]


FILLER_PREFIX = "filler."          # filler WAVs live next to the sentences: <wav_dir>/<d>/filler.<id>.wav

# Slot type -> regex for the value as the harness writes it (calc.fmt: "1000", "65.50"; years "2026").
# Grouped forms ("1'000") are accepted too and copied unchanged.
SLOT_PATTERNS = {
    "amount": r"-?\d+(?:['’]\d{3})*(?:\.\d{1,2})?",
    "year": r"\d{4}",
    "date": r"\d{1,2}\.\d{1,2}\.\d{4}",
    "text": r".+?",
}
_PH = re.compile(r"\{(\w+)\}")
_QUOTES = str.maketrans({"„": '"', "“": '"', "”": '"', "«": '"', "»": '"', "‹": "'", "›": "'",
                         "‘": "'", "’": "'", "ʼ": "'", " ": " ", " ": " ", " ": " "})
# Same splitter as css_harness.checker.split_sentences (kept in sync by a test): no split after "31."
_SPLIT = re.compile(r"(?<=[^\d\s][.!?])(?<!\bArt\.)(?<!\bAbs\.)(?<!\bNr\.)(?<!\bFr\.)(?<!\bca\.)(?<!\bart\.)(?<!\bal\.)"
                    r"\s+(?=[A-ZÄÖÜÉÈÀÇ\d])|(?<=\s[?!])\s+(?=[A-ZÄÖÜÉÈÀÇ])|(?<=\d{3}\.)\s+(?=[A-ZÄÖÜÉÈÀÇ])")


def normalize(text: str) -> str:
    """Typographic quotes/apostrophes to ASCII, any whitespace run to one space, trimmed."""
    return re.sub(r"\s+", " ", (text or "").translate(_QUOTES)).strip()


def split_sentences(text: str) -> list[str]:
    return [p.strip() for p in _SPLIT.split(normalize(text)) if p.strip()]


@dataclass(frozen=True)
class Prepared:
    text: str                       # dialect sentence(s) to show and speak
    wav: Path | None                # pre-rendered WAV (slot-free single sentence, rendered); else None
    source: str                     # entry id(s), e.g. "calc.total.1" or "multi:fixed.coverage.1+fixed.coverage.2"
    text_de: str = ""               # the Standard German input, normalised
    slots: dict = field(default_factory=dict)   # slot name -> value copied from the German sentence
    needs_native_review: bool = True


@dataclass(frozen=True)
class _Template:
    entry: dict
    regex: re.Pattern
    names: tuple[str, ...]


def _compile(entry: dict) -> _Template:
    types = {s["name"]: s["type"] for s in entry["slots"]}
    parts, last, seen = [], 0, []
    de = normalize(entry["de"])
    for m in _PH.finditer(de):
        parts.append(re.escape(de[last:m.start()]))
        n = m.group(1)
        parts.append(f"(?P={n})" if n in seen else f"(?P<{n}>{SLOT_PATTERNS[types[n]]})")
        seen.append(n)
        last = m.end()
    parts.append(re.escape(de[last:]))
    return _Template(entry, re.compile("".join(parts)), tuple(seen))


def _fill(template: str, values: dict[str, str]) -> str:
    return _PH.sub(lambda m: values[m.group(1)], template)


@lru_cache(maxsize=None)
def _load(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


class PreparedVoice:
    """Prepared sentences and filler clips of one dialect."""

    def __init__(self, dialect: str, data_dir: Path | str | None = None, wav_dir: Path | str | None = None):
        if dialect not in DIALECTS:
            raise ValueError(f"unknown dialect {dialect!r}")
        self.dialect = dialect
        self.data_dir = Path(data_dir) if data_dir else DATA_DIR
        self.wav_dir = Path(wav_dir) if wav_dir else WAV_DIR
        data = _load(str(self.data_dir / f"{dialect}.json"))
        self.entries: list[dict] = data["entries"]
        self._by_id = {e["id"]: e for e in self.entries}
        self._exact: dict[str, dict] = {}
        self._loose: dict[str, dict] = {}
        self._templates: list[_Template] = []
        self._prefixes: list[dict] = []
        for e in self.entries:
            if e["slots"]:
                self._templates.append(_compile(e))
                continue
            self._exact.setdefault(normalize(e["de"]), e)
            self._loose.setdefault(self._loose_key(e["de"]), e)
            if e["kind"] == "prefix":
                self._prefixes.append(e)
        # longer templates first, so "Ich rechne mit einer Rechnung von {bill} Franken und ..." wins
        # over shorter look-alikes
        self._templates.sort(key=lambda t: -len(t.entry["de"]))

    # ---------------------------------------------------------------- lookup

    @staticmethod
    def _loose_key(text: str) -> str:
        return re.sub(r"[\s.!?:;,]+$", "", normalize(text)).casefold()

    def wav_path(self, entry_id: str, text: str | None = None) -> Path:
        """`<id>.<hash of the dialect text>.wav`: a recording is only found for the text it was made from, so an
        edited sentence never plays its old recording (re-render with translation/scripts/render_prepared.py).
        Without `text`, the entry's current dialect text is used."""
        if text is None:
            e = self._by_id.get(entry_id)
            text = e["dialect"] if e else ""
        return self.wav_dir / self.dialect / f"{entry_id}.{text_key(text)}.wav"

    def get(self, entry_id: str) -> dict | None:
        return self._by_id.get(entry_id)

    def _hit(self, e: dict, text_de: str) -> Prepared:
        p = self.wav_path(e["id"], e["dialect"])
        return Prepared(e["dialect"], p if p.exists() else None, e["id"], text_de, {},
                        e.get("needs_native_review", True))

    def _one(self, s: str) -> Prepared | None:
        """One sentence: exact, then loose (case / final punctuation), then templates."""
        e = self._exact.get(s) or self._loose.get(self._loose_key(s))
        if e is not None:
            return self._hit(e, s)
        for t in self._templates:
            m = t.regex.fullmatch(s)
            if not m:
                continue
            values = {n: m.group(n) for n in t.names}
            text = _fill(t.entry["dialect"], values)
            if _numbers(text) != _numbers(s):
                continue  # a number would change: never speak that, try another template / live path
            return Prepared(text, None, t.entry["id"], s, values, t.entry.get("needs_native_review", True))
        return None

    def lookup(self, text_de: str) -> Prepared | None:
        s = normalize(text_de)
        if not s:
            return None
        hit = self._one(s)
        if hit is not None:
            return hit
        for pre in self._prefixes:  # "Ein Beispiel: Ich rechne mit ..."
            head = normalize(pre["de"])
            if s.startswith(head + " "):
                rest = self.lookup(s[len(head) + 1:])
                if rest is not None:
                    return Prepared(f"{pre['dialect']} {rest.text}", None, f"{pre['id']}+{rest.source}", s,
                                    rest.slots, True)
        parts = split_sentences(s)
        if len(parts) > 1:
            hits = [self._one(p) for p in parts]
            if all(hits):
                slots: dict = {}
                for h in hits:
                    slots.update(h.slots)
                return Prepared(" ".join(h.text for h in hits), None, "multi:" + "+".join(h.source for h in hits),
                                s, slots, True)
        return None

    # ---------------------------------------------------------------- fillers

    def filler_wav_path(self, fid: str) -> Path:
        text = _fillers.FILLERS.get(fid, {}).get(self.dialect, "")
        return self.wav_dir / self.dialect / f"{FILLER_PREFIX}{fid}.{text_key(text)}.wav"

    def filler_texts(self) -> dict[str, list[tuple[str, str]]]:
        """{kind: [(id, dialect text)]}: the fillers without their recordings, for a host that voices them itself
        (another voice than Piper)."""
        return {kind: [(fid, _fillers.FILLERS[fid][self.dialect]) for fid in ids]
                for kind, ids in _fillers.FILLER_KINDS.items()}

    def filler_pack(self, render_missing: bool = True, tts=None) -> dict[str, list[tuple[str, str, bytes]]]:
        """{kind: [(id, dialect text, WAV bytes)]} for kinds ack / think / calc / handover.

        WAVs come from the prepared WAV cache. A missing clip is rendered now with Piper and cached
        (``render_missing``); if Piper is not available the clip is left out."""
        out: dict[str, list[tuple[str, str, bytes]]] = {}
        for kind, ids in _fillers.FILLER_KINDS.items():
            clips = []
            for fid in ids:
                text = _fillers.FILLERS[fid][self.dialect]
                p = self.filler_wav_path(fid)
                if not p.exists() and render_missing:
                    try:
                        render_filler(self.dialect, fid, p, tts=tts)
                    except Exception:  # noqa: BLE001 - no Piper here: send the other clips
                        pass
                if p.exists():
                    clips.append((fid, text, p.read_bytes()))
            out[kind] = clips
        return out


def write_atomic(path: Path, data: bytes) -> None:
    """Write via a temporary file and rename: a crash or a second renderer never leaves half a WAV behind (the
    cache counts a file as rendered once it exists)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    # unique per process, thread and call (same directory, so the rename stays atomic): two threads rendering the
    # same clip never write into one temporary file
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}.{uuid.uuid4().hex}.tmp")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def render_filler(dialect: str, fid: str, path: Path, tts=None) -> float:
    """Render one filler clip (silence trimmed) to `path`; returns its duration in seconds."""
    from .guard import tts_normalize
    from .tts import DialectTTS, pcm_to_wav

    tts = tts or DialectTTS()
    text = tts_normalize(_fillers.FILLERS[fid][dialect], dialect)
    a = tts.synthesize(text, dialect)
    pcm = _fillers.trim_silence(a.pcm, a.sample_rate)
    dur = len(pcm) / 2 / a.sample_rate
    scale = 1.0
    for _ in range(4):
        if _fillers.kind_of(fid) != "ack" or dur <= _fillers.ACK_MAX_S:
            break
        # an ack must stay short: speak it faster (Piper length_scale < 1) instead of cutting it.
        # Piper's timing is not linear in length_scale (and varies run to run), so step down until it fits.
        scale *= 0.9 * _fillers.ACK_MAX_S / dur
        faster = DialectTTS(length_scale=scale) if isinstance(tts, DialectTTS) else tts  # a test's TTS stays in use
        a = faster.synthesize(text, dialect)
        pcm = _fillers.trim_silence(a.pcm, a.sample_rate)
        dur = len(pcm) / 2 / a.sample_rate
    write_atomic(path, pcm_to_wav(pcm, a.sample_rate))
    return len(pcm) / 2 / a.sample_rate
