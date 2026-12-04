"""Streaming STT simulator: turns a scripted utterance into a timed list of `Transcript` events.

- Words arrive at the caller's speaking rate (words/s, per-word jitter, longer words take longer).
- Every `decode_ms` the "recogniser" re-decodes: `partial` = committed prefix + a tentative tail whose last
  words may be early hypotheses (half a number word, a similar-sounding word) that later get revised.
- Words older than `stable_lag_ms` are committed and announced as `stable` (that prefix never changes).
- `final` comes `endpoint_ms` (default 600 ms) after the last word, with the full recognised text.
- Recognition errors: a profile of substitutions seen in our real Swiss-German Whisper outputs on the
  10 CSS clips (hackathon/partners/css/speech-benchmark/stt-results), applied with a probability each,
  plus scenario-specific errors. `replay` uses a real transcript verbatim.

The output is computed up front from a seed, so a scenario replays identically.
"""

from __future__ import annotations

import json
import random
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from css_contract import Transcript

ROOT = Path(__file__).resolve().parent.parent
STT_RESULTS = ROOT / "hackathon" / "partners" / "css" / "speech-benchmark" / "stt-results"

# (regex on intended text, replacement, probability, note). Seen in the real outputs of the 7 models.
WHISPER_CH_ERRORS: list[tuple[str, str, float, str]] = [
    (r"\berreicht\b", "recht", 0.6, "CRITICAL Q5: 5 of 7 models ('schon recht'); flips the meaning"),
    (r"\b(300|dreihundert) Franken", "3,5 Franken", 0.25, "CRITICAL Q2: stock whisper-turbo + Flurin whisper"),
    (r"\b(1[’'. ]?000|tausend) Franken", "einhundert Franken", 0.2, "CRITICAL Q9: gcoli"),
    (r"\bArztrechnung\b", "Doktorrechnung", 0.6, "Q1/Q2: most models"),
    (r"\bReihenfolge\b", "Reihe folgt", 0.5, "Q1: 6 of 7 models missed 'Reihenfolge'"),
    (r"\bRechenweg\b", "Rechnungswerk", 0.4, "Q2: whisper-turbo"),
    (r"\bprüfen\b", "berufen", 0.3, "Q2: whisper-turbo"),
    (r"\bVersichertennummer\b", "Versicherternummer", 0.5, "Q10: 5 of 7 models"),
    (r"\bdie CSS\b", "das CSS", 0.3, "Q10"),
    (r"\bverwirren\b", "verwehren", 0.15, "Q9: Flurin parakeet"),
    (r"\bselber\b", "selbst", 0.2, "paraphrase"),
]
FR_ERRORS: list[tuple[str, str, float, str]] = [
    (r"\bquote-part\b", "quote part", 0.3, "Q3"),
    (r"\bdix pour cent\b", "10%", 0.9, "Q3: digits instead of words"),
]

_NUM_WORDS_DE = {
    "100": "hundert", "200": "zweihundert", "300": "dreihundert", "400": "vierhundert", "500": "fünfhundert",
    "600": "sechshundert", "700": "siebenhundert", "1000": "tausend", "1500": "tausendfünfhundert",
    "2000": "zweitausend", "2500": "zweitausendfünfhundert", "1200": "tausendzweihundert", "1400": "tausendvierhundert",
    "1300": "tausenddreihundert", "50": "fünfzig", "70": "siebzig", "10": "zehn", "15": "fünfzehn",
}
_NUM_WORDS_FR = {"100": "cent", "200": "deux cents", "300": "trois cents", "500": "cinq cents", "1000": "mille",
                 "2500": "deux mille cinq cents", "10": "dix"}
_EARLY = {  # early hypotheses for a word, revised by the next decode
    "dreihundert": ["drei", "dreihun"], "tausend": ["tau", "tausen"], "zweitausendfünfhundert": ["zweitausend"],
    "Selbstbehalt": ["selbst", "Selbstbe"], "Franchise": ["Fran", "Frank"], "erreicht": ["reicht"],
    "Versicherung": ["versicher"], "Rechnung": ["Rech"],
}


@dataclass
class SttProfile:
    name: str = "whisper_ch"  # clean | whisper_ch | whisper_fr | replay
    error_rate: float = 1.0  # multiplies each error probability
    numbers: str = "keep"  # keep | words | digits | mixed
    decode_ms: int = 400
    stable_lag_ms: int = 1200
    endpoint_ms: int = 600
    endpoint_jitter_ms: int = 80
    tail_revision_p: float = 0.35
    lang_prob: float | None = None
    lang_detected: str | None = None  # simulate a wrong language id
    critical: bool = False  # also apply the meaning-changing flips at random (else only via `errors`)
    errors: list[dict[str, Any]] = field(default_factory=list)  # [{"from": "300", "to": "3,5"}] deterministic
    replay: str | None = None  # "<model-file-stem>:<clip-prefix>", e.g. "whisper-turbo:02"

    @classmethod
    def from_any(cls, v: Any, lang: str = "de") -> SttProfile:
        if v is None:
            return cls(name="whisper_ch" if lang == "de" else "whisper_fr" if lang == "fr" else "clean")
        if isinstance(v, str):
            return cls(name=v)
        known = {k: v[k] for k in v if k in cls.__dataclass_fields__}
        return cls(**known)


@dataclass(frozen=True)
class TimedTranscript:
    at_ms: int  # offset from the start of the utterance
    event: Transcript


@dataclass
class Utterance:
    intended: str
    recognised: str
    words: list[str]  # recognised words
    word_end_ms: list[int]  # when each recognised word has been spoken
    speech_ms: int
    events: list[TimedTranscript]
    applied_errors: list[str]


def load_replay(spec: str) -> tuple[str, float]:
    """Real transcript and audio length (s) of a clip: "<model-file-stem>:<clip-prefix>"."""
    model, clip = spec.split(":", 1)
    data = json.loads((STT_RESULTS / f"{model}.json").read_text(encoding="utf-8"))
    for name, c in data["clips"].items():
        if name.startswith(clip):
            return c["text"], float(c.get("audio_s") or 0)
    raise KeyError(f"no clip {clip!r} in {model}")


def replay_models() -> list[str]:
    return sorted(p.stem for p in STT_RESULTS.glob("*.json"))


def _render_numbers(text: str, mode: str, lang: str, rng: random.Random) -> str:
    if mode == "keep":
        return text
    table = _NUM_WORDS_DE if lang == "de" else _NUM_WORDS_FR if lang == "fr" else {}

    def to_words(m: re.Match) -> str:
        raw = m.group(0)
        digits = re.sub(r"[’'. ]", "", raw)
        if mode == "digits":
            return digits
        if mode == "words" or (mode == "mixed" and rng.random() < 0.5):
            return table.get(digits, raw)
        return raw

    out = re.sub(r"\b\d{1,2}(?:[’'. ]\d{3})+\b|\b\d+\b", to_words, text)
    if mode == "digits":
        inv = {v: k for k, v in table.items()}
        for w in sorted(inv, key=len, reverse=True):
            out = re.sub(rf"\b{w}\b", inv[w], out)
    return out


def _syllables(w: str) -> int:
    return max(1, len(re.findall(r"[aeiouyäöüéèàâ]+", w.lower())))


def _lang_prob(p: SttProfile, lang: str, rng: random.Random, frac: float) -> float:
    base = p.lang_prob if p.lang_prob is not None else {"de": 0.9, "fr": 0.98, "en": 0.97, "it": 0.95}.get(lang, 0.9)
    early = 0.55 + 0.45 * min(1.0, frac * 2)  # less sure after a few words
    return round(max(0.2, min(0.999, base * early + rng.uniform(-0.03, 0.03))), 3)


def simulate(text: str, *, turn_id: int, lang: str = "de", rate_wps: float = 2.5, profile: SttProfile | None = None,
             seed: int = 0, seq0: int = 0) -> Utterance:
    p = profile or SttProfile.from_any(None, lang)
    rng = random.Random(f"{seed}:{turn_id}:{text}")
    applied: list[str] = []
    if p.name == "replay" or p.replay:
        recognised, audio_s = load_replay(p.replay or "")
        applied.append(f"replay:{p.replay}")
        if audio_s:  # the caller's real speaking rate on that clip
            rate_wps = len(recognised.split()) / audio_s
    else:
        recognised = _render_numbers(text, p.numbers, lang, rng)
        table = WHISPER_CH_ERRORS if p.name == "whisper_ch" else FR_ERRORS if p.name == "whisper_fr" else []
        for rx, rep, prob, note in table:
            if note.startswith("CRITICAL") and not p.critical:
                continue
            if re.search(rx, recognised) and rng.random() < prob * p.error_rate:
                recognised = re.sub(rx, rep, recognised, count=1)
                applied.append(note)
        for e in p.errors:
            if e["from"] in recognised:
                recognised = recognised.replace(e["from"], e["to"], 1)
                applied.append(f"scripted: {e['from']} -> {e['to']}")
    words = recognised.split()
    out_lang = p.lang_detected or lang
    # timing: average syllable rate derived from the requested words/s
    syl = [_syllables(w) for w in words] or [1]
    total_s = len(words) / max(rate_wps, 0.3)
    per_syl = total_s / sum(syl)
    t, ends = 0.0, []
    for w, s in zip(words, syl):
        t += s * per_syl * rng.uniform(0.85, 1.15) + (0.12 if w.endswith((".", ",", "?", "!")) else 0)
        ends.append(int(t * 1000))
    speech_ms = ends[-1] if ends else 0
    events: list[TimedTranscript] = []
    seq = seq0
    committed = 0
    last_partial = ""
    tick = p.decode_ms
    while tick < speech_ms + p.decode_ms:
        n_heard = sum(1 for e in ends if e <= tick)
        if n_heard == 0:
            tick += p.decode_ms
            continue
        new_committed = sum(1 for e in ends if e <= tick - p.stable_lag_ms)
        heard = words[:n_heard]
        # tentative tail: the last word may still be an early hypothesis
        tail = list(heard[max(committed, n_heard - 2):])
        if tail and rng.random() < p.tail_revision_p:
            last = tail[-1].strip(".,?!")
            alt = _EARLY.get(last) or ([last[: max(2, len(last) // 2)]] if len(last) > 5 else None)
            if alt:
                tail[-1] = rng.choice(alt)
        partial_text = " ".join(heard[: max(committed, n_heard - 2)] + tail)
        frac = n_heard / len(words)
        if new_committed > committed:
            committed = new_committed
            seq += 1
            events.append(TimedTranscript(tick, Transcript(turn_id, seq, "stable", " ".join(words[:committed]), out_lang,
                                                           _lang_prob(p, lang, rng, frac), tick)))
        if partial_text != last_partial:
            seq += 1
            events.append(TimedTranscript(tick, Transcript(turn_id, seq, "partial", partial_text, out_lang,
                                                           _lang_prob(p, lang, rng, frac), tick)))
            last_partial = partial_text
        tick += p.decode_ms
    endpoint = p.endpoint_ms + rng.randint(-p.endpoint_jitter_ms, p.endpoint_jitter_ms)
    seq += 1
    events.append(TimedTranscript(speech_ms + endpoint,
                                  Transcript(turn_id, seq, "final", recognised, out_lang,
                                             _lang_prob(p, lang, rng, 1.0), speech_ms, endpoint)))
    return Utterance(text, recognised, words, ends, speech_ms, events, applied)
