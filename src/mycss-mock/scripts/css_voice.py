"""The project's voice for the mock-up's scripts: css-tts, the Qwen3-TTS voice clone (see css-tts/).

css-tts runs on a machine with an NVIDIA GPU. Its address comes from `TTS_URL`, as for the
prototype (default http://127.0.0.1:8020):

    TTS_URL=https://<address of css-tts> python src/mycss-mock/scripts/make-welcome.py

The service returns the sound of a sentence but not when each word is said. The times are
worked out here: the pauses the voice makes are measured and matched to the commas of the
sentence, and between two pauses the time is shared out among the words by their length.

Needs Python 3.10 or newer and nothing else.
"""

from __future__ import annotations

import io
import json
import os
import urllib.error
import urllib.request
import wave
from array import array

TTS_URL = os.environ.get("TTS_URL", "http://127.0.0.1:8020").rstrip("/")
# One step of the loudness measurement, in seconds.
STEP = 0.01
# A stretch this much quieter than the loudest step counts as silence.
QUIET = 0.04
# The shortest silence inside a sentence that is taken for a pause at a comma.
PAUSE = 0.12
# Silence kept before the first and after the last word of a sentence.
EDGE = 0.03
# A pause may be this far (as a share of the sentence) from where the letters put its comma.
NEAR = 0.2
CLAUSE_END = ",;:"


class NoVoice(RuntimeError):
    """css-tts did not return the sound."""


def speak(text: str, *, lang: str = "de", dialect: bool = True, seed: int | None = 0, timeout: float = 120) -> tuple[bytes, int]:
    """The sound of `text` (16-bit mono PCM) and its sample rate.

    `dialect=False` is for Standard German text: css-tts then reads its numbers the Standard
    German way. With a `seed` the same text gives the same sound again.
    """
    body: dict = {"text": text, "lang": lang, "stream": False}
    if seed is not None:
        body["seed"] = seed
    if lang == "de" and not dialect:
        body["dialect"] = False
    request = urllib.request.Request(
        f"{TTS_URL}/speak",
        data=json.dumps(body).encode(),
        headers={"content-type": "application/json", "user-agent": "css-voice-script"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = response.read()
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise NoVoice(f"css-tts at {TTS_URL} did not answer ({error}). Set TTS_URL to its address.") from error
    with wave.open(io.BytesIO(data)) as sound:
        if sound.getnchannels() != 1 or sound.getsampwidth() != 2:
            raise NoVoice("css-tts returned a sound that is not 16-bit mono.")
        return sound.readframes(sound.getnframes()), sound.getframerate()


def levels(pcm: bytes, rate: int) -> list[float]:
    """How loud each step of the sound is (mean absolute sample)."""
    samples = array("h")
    samples.frombytes(pcm[: len(pcm) // 2 * 2])
    size = max(1, round(STEP * rate))
    return [
        sum(abs(sample) for sample in samples[at : at + size]) / size
        for at in range(0, len(samples) - size + 1, size)
    ]


def silences(loud: list[float]) -> list[tuple[int, int]]:
    """The quiet stretches of the sound, as (first step, step after the last)."""
    floor = max(loud, default=0.0) * QUIET
    out, start = [], None
    for step, level in enumerate([*loud, float("inf")]):
        if level <= floor:
            start = step if start is None else start
        elif start is not None:
            out.append((start, step))
            start = None
    return out


def trimmed(pcm: bytes, rate: int) -> bytes:
    """The sound without the silence before its first and after its last word."""
    loud = levels(pcm, rate)
    floor = max(loud, default=0.0) * QUIET
    voiced = [step for step, level in enumerate(loud) if level > floor]
    if not voiced:
        return b""
    size = max(1, round(STEP * rate))
    first = max(0, voiced[0] * size - round(EDGE * rate))
    last = min(len(pcm) // 2, (voiced[-1] + 1) * size + round(EDGE * rate))
    return pcm[first * 2 : last * 2]


def weight(word: str) -> int:
    """How much of the time a word takes: its letters, and a little for the gap after it."""
    return sum(1 for c in word if c.isalnum()) + 1


def word_times(pcm: bytes, rate: int, words: list[str]) -> list[tuple[float, float]]:
    """(start, end) seconds of every word of one sentence within its (trimmed) sound.

    The commas of the sentence are put where the voice pauses, if it pauses near the place
    the letters give; between two such places the time is shared out by the words' length.
    """
    if not words:
        return []
    seconds = len(pcm) / 2 / rate
    clauses: list[list[int]] = [[]]
    for index, word in enumerate(words):
        clauses[-1].append(index)
        if word.rstrip("»«\"'”’)")[-1:] in CLAUSE_END and index < len(words) - 1:
            clauses.append([])
    total = sum(weight(word) for word in words)
    pauses = [
        (first * STEP, after * STEP)
        for first, after in silences(levels(pcm, rate))
        if (after - first) * STEP >= PAUSE and first * STEP > EDGE and after * STEP < seconds - EDGE
    ]
    # For every comma the pause nearest to where the letters put it, in order, each pause once.
    cuts: list[tuple[float, float] | None] = []
    done = 0
    earliest = 0.0
    for clause in clauses[:-1]:
        done += sum(weight(words[i]) for i in clause)
        due = seconds * done / total
        near = [p for p in pauses if p[0] >= earliest and abs((p[0] + p[1]) / 2 - due) <= NEAR * seconds]
        best = min(near, key=lambda p: abs((p[0] + p[1]) / 2 - due), default=None)
        cuts.append(best)
        if best:
            earliest = best[1]
    times: list[tuple[float, float]] = [(0.0, 0.0)] * len(words)
    begin = 0.0
    stretch: list[int] = []
    for clause, cut in zip(clauses, [*cuts, (seconds, seconds)]):
        stretch += clause
        if cut is None:
            continue  # no pause at this comma: the words run on into the next clause
        share = sum(weight(words[i]) for i in stretch)
        at = begin
        for index in stretch:
            length = (cut[0] - begin) * weight(words[index]) / share
            times[index] = (round(at, 3), round(at + length, 3))
            at += length
        begin, stretch = cut[1], []
    return times
