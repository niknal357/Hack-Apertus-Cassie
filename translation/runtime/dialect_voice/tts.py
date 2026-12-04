"""Piper SwissDial dialect voices (HF d41k4n/piper-swissdial, CC-BY-NC-4.0).

Voices are downloaded on first use to ``~/apertus-data/voices/hf/`` and loaded lazily per
dialect. ``VOICE_OFFLINE=1`` never downloads: a missing voice fails at once with a clear error. Output is mono 16-bit PCM at the voice's sample rate (22050 Hz for the medium voices).
"""

from __future__ import annotations

import io
import os
import threading
import time
import wave
from dataclasses import dataclass
from pathlib import Path

REPO = "d41k4n/piper-swissdial"
VOICE_DIR = Path(os.environ.get("DIALECT_VOICE_DIR", os.path.expanduser("~/apertus-data/voices")))
DIALECT_CODES = ("ag", "be", "bs", "gr", "lu", "sg", "vs", "zh")


def _rel(d: str, ext: str) -> str:
    return f"de/de_CH/swissdial_{d}/medium/de_CH-swissdial_{d}-medium{ext}"


def voice_path(d: str, download: bool = True) -> Path:
    if d not in DIALECT_CODES:
        raise ValueError(f"unknown dialect {d!r}")
    p = VOICE_DIR / "hf" / _rel(d, ".onnx")
    if not (p.exists() and p.with_suffix(".onnx.json").exists()):
        if not download:
            raise FileNotFoundError(p)
        if os.environ.get("VOICE_OFFLINE") == "1":
            raise FileNotFoundError(f"Piper voice for {d!r} is not at {p} and VOICE_OFFLINE=1 forbids the download. "
                                    f"Download it once with network (python -c 'from dialect_voice.tts import "
                                    f"download_all; download_all()') or set DIALECT_VOICE_DIR.")
        from huggingface_hub import hf_hub_download

        for ext in (".onnx", ".onnx.json"):
            hf_hub_download(REPO, _rel(d, ext), local_dir=str(VOICE_DIR / "hf"))
    return p


def download_all() -> None:
    for d in DIALECT_CODES:
        voice_path(d)


@dataclass
class Audio:
    pcm: bytes          # int16 little-endian mono
    sample_rate: int
    seconds: float      # synthesis wall time

    @property
    def duration(self) -> float:
        return len(self.pcm) / 2 / self.sample_rate

    def wav_bytes(self) -> bytes:
        return pcm_to_wav(self.pcm, self.sample_rate)


def pcm_to_wav(pcm: bytes, sample_rate: int) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        w.writeframes(pcm)
    return buf.getvalue()


class DialectTTS:
    """Lazy per-dialect PiperVoice cache. ``synthesize`` is thread-safe per voice."""

    def __init__(self, length_scale: float | None = None):
        self._voices: dict[str, object] = {}
        self._locks: dict[str, threading.Lock] = {}       # per voice: one synthesis at a time
        self._load_locks: dict[str, threading.Lock] = {}  # per dialect: one download/load at a time
        self._glock = threading.Lock()                    # only guards the dicts, never held while loading
        self.length_scale = length_scale

    def voice(self, d: str):
        with self._glock:
            if d in self._voices:
                return self._voices[d], self._locks[d]
            load_lock = self._load_locks.setdefault(d, threading.Lock())
        # downloading/loading one dialect (seconds to minutes) must not stall the calls in other dialects
        with load_lock:
            with self._glock:
                if d in self._voices:          # another thread loaded it while we waited
                    return self._voices[d], self._locks[d]
            v = self._load(d)
            with self._glock:
                self._voices[d] = v
                self._locks[d] = threading.Lock()
                return v, self._locks[d]

    @staticmethod
    def _load(d: str):
        try:
            from piper_tts import PiperVoice
        except ImportError:  # older piper-tts only ships the `piper` module (deprecated alias in 1.9)
            from piper import PiperVoice
        return PiperVoice.load(voice_path(d))

    def sample_rate(self, d: str) -> int:
        v, _ = self.voice(d)
        return v.config.sample_rate

    def synthesize(self, text: str, d: str) -> Audio:
        v, lock = self.voice(d)
        cfg = None
        if self.length_scale:
            try:
                from piper_tts import SynthesisConfig
            except ImportError:
                from piper import SynthesisConfig
            cfg = SynthesisConfig(length_scale=self.length_scale)
        t0 = time.perf_counter()
        with lock:
            chunks = [c.audio_int16_bytes for c in v.synthesize(text, syn_config=cfg)]
        return Audio(b"".join(chunks), v.config.sample_rate, time.perf_counter() - t0)

    def to_wav(self, text: str, d: str, path: str | Path) -> Audio:
        a = self.synthesize(text, d)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_bytes(a.wav_bytes())
        return a
