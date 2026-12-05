"""Audio type for the speaking pipeline. This package has no voice of its own.

A host plugs in its own voice: any object with ``synthesize(text, dialect) -> Audio`` (see
``pipeline.speak_stream``). In the prototype that is the bridge's client for the team's css-tts service
(``css-tts/README.md``). Audio is mono 16-bit PCM at the voice's sample rate.
"""

from __future__ import annotations

import io
import wave
from dataclasses import dataclass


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
