#!/usr/bin/env python3
"""Speaks an answer of the voice agent with Piper, for the showcase on this computer.

The element asks for the voice of what it is about to say and gets back the sound and
the second every word starts and ends, so that the captions and the figures follow the
voice as they do for a recording.

    POST /say   {"text": "Von Ihrer Rechnung über CHF 850 zahlen Sie CHF 355.", "lang": "de"}
    200         {"lang": "de-CH", "text": "...", "seconds": 4.2,
                 "words": [[0.0, 0.31], ...], "audio": "<WAV, base64>"}
    204         no voice for this language: the element shows its captions without sound

Voice: Piper SwissDial, Zurich German (HF d41k4n/piper-swissdial, CC BY-NC 4.0, see
NOTICE.md). It reads the answer as it is written, which is Standard German: amounts and
a few words are respelled for it (translation/runtime/dialect_voice/guard.py), nothing
is translated. German only; there is no voice for the other languages.

A stand-in for the speech service of the real system, like serve-site.mjs is for its web
server. It listens on this computer only.

Needs: piper-tts and huggingface_hub; with `pip install "piper-tts[alignment]"` the word
timings come from the voice itself, without it they are spread over each sentence.

    python src/mycss-mock/scripts/say-server.py [port]     # default 8791
"""

from __future__ import annotations

import base64
import io
import json
import re
import sys
import threading
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "translation" / "runtime"))

DIALECT = "zh"
SPOKEN = {"de"}
# The text is Standard German read by a Swiss voice.
LANG = "de-CH"
MOST_CHARS = 600
MOST_BODY = 8_192
SENTENCE_PAUSE = 0.35
# Words the voice would read the German way, respelled for it only.
SAID_AS = {"Cassie": "Kässi", "myCSS": "mai C S S"}

_lock = threading.Lock()
_voice = None
_aligned = True


def voice():
    """The Piper voice, loaded once."""
    global _voice, _aligned
    if _voice is None:
        from dialect_voice.tts import voice_path

        try:
            from piper_tts import PiperVoice
        except ImportError:  # piper-tts before 1.9 only has the `piper` module
            from piper import PiperVoice
        path = voice_path(DIALECT)
        try:
            _voice = PiperVoice.load(path, include_alignments=True)
            # Without the onnx package Piper only warns and tells no timings: try it out.
            first = next(iter(_voice.synthesize("Grüezi.", include_alignments=True)))
            _aligned = bool(getattr(first, "phoneme_alignments", None))
        except Exception:
            _aligned = False
        if not _aligned:
            _voice = PiperVoice.load(path)
    return _voice


def respell(sentence: str) -> str:
    """The sentence as the voice is to read it."""
    from dialect_voice.guard import tts_normalize

    spoken = tts_normalize(sentence, DIALECT)
    for written, said in SAID_AS.items():
        spoken = spoken.replace(written, said)
    return spoken


def word_times(chunk, rate: int) -> list[tuple[float, float]] | None:
    """(start, end) seconds of every spoken word within one chunk of sound, if the voice tells."""
    alignments = getattr(chunk, "phoneme_alignments", None)
    if not alignments:
        return None
    words: list[tuple[float, float]] = []
    at = 0
    start = None
    for item in alignments:
        # "^" and "$" mark the sentence's edges, a space the gap between two words.
        if item.phoneme in ("^", "$", " "):
            if start is not None:
                words.append((start / rate, at / rate))
                start = None
        elif start is None:
            start = at
        at += int(item.num_samples)
    if start is not None:
        words.append((start / rate, at / rate))
    return words


def spread(written: list[str], seconds: float) -> list[tuple[float, float]]:
    """The time of a sentence shared out among its words, by their length."""
    total = sum(len(word) + 1 for word in written)
    times = []
    at = 0.0
    for word in written:
        share = seconds * (len(word) + 1) / total
        times.append((at, at + share))
        at += share
    return times


def sentences(text: str) -> list[str]:
    """The text cut into sentences, with "z. B.", "Art. 64" and "1. Januar" kept whole."""
    from dialect_voice.chunker import SentenceChunker

    chunker = SentenceChunker()
    cut = [part.strip() for part in [*chunker.feed(text), *chunker.flush()] if part.strip()]
    # The words must stay as they were written: their times are given back one by one.
    if " ".join(cut).split() != text.split():
        cut = re.split(r"(?<=[.!?])\s+", text.strip())
    return cut


def speak(text: str) -> dict | None:
    """The sound of a text and the time of each of its words as they are written. None: nothing to say."""
    piper = voice()
    rate = piper.config.sample_rate
    pcm = b""
    words: list[tuple[float, float]] = []
    kept: list[str] = []
    for sentence in sentences(text):
        written = sentence.split()
        said = respell(sentence)
        # A sentence of signs only, or one that is nothing once respelled, is not spoken.
        if not re.search(r"\w", said):
            continue
        with _lock:
            chunks = list(
                piper.synthesize(said, include_alignments=True) if _aligned else piper.synthesize(said)
            )
        if pcm:
            pcm += b"\x00\x00" * round(SENTENCE_PAUSE * rate)
        begin = len(pcm) // 2 / rate
        spoken: list[tuple[float, float]] | None = []
        offset = 0.0
        for chunk in chunks:
            times = word_times(chunk, rate) if spoken is not None else None
            spoken = None if times is None else spoken + [(a + offset, b + offset) for a, b in times]
            offset += len(chunk.audio_int16_bytes) // 2 / rate
            pcm += chunk.audio_int16_bytes
        # An amount is written as one word and read as several: then the sentence's time is shared out.
        times = spoken if spoken is not None and len(spoken) == len(written) else spread(written, offset)
        words += [(round(begin + a, 3), round(begin + b, 3)) for a, b in times]
        kept += written
    # Every word of the text has its time, or the captions could not follow: all or nothing.
    if not pcm or kept != text.split():
        return None
    sound = io.BytesIO()
    with wave.open(sound, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(pcm)
    return {
        "lang": LANG,
        "text": " ".join(kept),
        "seconds": round(len(pcm) // 2 / rate, 3),
        "words": words,
        "audio": base64.b64encode(sound.getvalue()).decode("ascii"),
    }


class Handler(BaseHTTPRequestHandler):
    # A request that stalls does not hold its thread for ever.
    timeout = 15

    def log_message(self, *_):  # quiet
        pass

    def reply(self, status: int, body: dict | None = None) -> None:
        data = json.dumps(body).encode() if body is not None else b""
        self.send_response(status)
        if data:
            self.send_header("content-type", "application/json; charset=utf-8")
        self.send_header("content-length", str(len(data)))
        self.send_header("cache-control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def local(self) -> bool:
        """Asked for by this computer's own name: a page elsewhere on the web is not answered."""
        host = (self.headers.get("host") or "").rsplit(":", 1)[0].strip("[]").lower()
        return host in ("127.0.0.1", "localhost", "::1")

    def do_GET(self) -> None:
        if not self.local():
            return self.reply(403, {"error": "local only"})
        if self.path == "/config":
            self.reply(200, {"voice": f"Piper SwissDial {DIALECT}", "languages": sorted(SPOKEN)})
        else:
            self.reply(404, {"error": "not found"})

    def do_POST(self) -> None:
        if not self.local():
            return self.reply(403, {"error": "local only"})
        if self.path != "/say":
            return self.reply(404, {"error": "not found"})
        # JSON only: a form on another web page cannot send it without asking first.
        if (self.headers.get("content-type") or "").split(";")[0].strip().lower() != "application/json":
            return self.reply(415, {"error": "json only"})
        try:
            length = int(self.headers.get("content-length", "0"))
            if length <= 0:
                return self.reply(400, {"error": "not understood"})
            if length > MOST_BODY:
                return self.reply(413, {"error": "too long"})
            body = json.loads(self.rfile.read(length))
            text, lang = body.get("text"), body.get("lang")
        except (ValueError, AttributeError):
            return self.reply(400, {"error": "not understood"})
        if not isinstance(text, str) or not isinstance(lang, str):
            return self.reply(400, {"error": "not understood"})
        text = " ".join(text.split())
        # A text that is too long is not read in part: the element shows all of it in captions.
        if len(text) > MOST_CHARS:
            return self.reply(413, {"error": "too long"})
        if lang.lower()[:2] not in SPOKEN or not re.search(r"\w", text):
            return self.reply(204)
        try:
            answer = speak(text)
            status = 200 if answer else 204
        except Exception as error:  # the element then shows its captions without sound
            print(f"say: {error!r}", file=sys.stderr)
            answer, status = {"error": "no voice"}, 500
        try:
            self.reply(status, answer)
        except (BrokenPipeError, ConnectionResetError):
            pass  # the element stopped waiting


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8791
    voice()
    print(f"Voice ready ({'word timings from the voice' if _aligned else 'no alignments'}): http://127.0.0.1:{port}/say")
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    server.serve_forever()
