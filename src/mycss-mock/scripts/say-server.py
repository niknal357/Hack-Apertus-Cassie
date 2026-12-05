#!/usr/bin/env python3
"""Speaks an answer of the voice agent with the project's voice, for the showcase on this computer.

The element asks for the voice of what it is about to say and gets back the sound and
the second every word starts and ends, so that the captions and the figures follow the
voice as they do for a recording.

    POST /say   {"text": "Von Ihrer Rechnung über CHF 850 zahlen Sie CHF 355.", "lang": "de"}
    200         {"lang": "de-CH", "text": "...", "seconds": 4.2,
                 "words": [[0.0, 0.31], ...], "audio": "<WAV, base64>"}
    204         no voice for this language: the element shows its captions without sound

Voice: css-tts, the project's Qwen3-TTS voice clone (see css-tts/ and NOTICE.md), asked at
`TTS_URL` (default http://127.0.0.1:8020). It reads the answer as it is written, which is
Standard German: css-tts writes amounts out as words, nothing is translated. German only:
the showcase answers in German.

css-tts does not tell when a word is said: every sentence starts at a known second, and
within it the times are worked out from the pauses and the words' length (css_voice.py).

A stand-in for the speech service of the real system, like serve-site.mjs is for its web
server. It listens on this computer only.

Needs: css-tts running, nothing to install.

    TTS_URL=https://<address of css-tts> python src/mycss-mock/scripts/say-server.py [port]     # default 8791
"""

from __future__ import annotations

import base64
import io
import json
import re
import sys
import time
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]  # src/
sys.path.insert(0, str(REPO / "translation" / "runtime"))
sys.path.insert(0, str(HERE))

import css_voice  # noqa: E402

SPOKEN = {"de"}
# The text is Standard German read by a Swiss voice.
LANG = "de-CH"
MOST_CHARS = 600
MOST_BODY = 8_192
SENTENCE_PAUSE = 0.35
# The page waits 8 s for the voice of an answer (VOICE_MS in speech/live-voice.ts) and then shows it without
# sound. An answer that is not voiced by then is given up here too, so css-tts is not kept busy for nobody.
MOST_WAIT = 7.0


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
    rate = 0
    until = time.monotonic() + MOST_WAIT
    pcm = b""
    words: list[tuple[float, float]] = []
    kept: list[str] = []
    for sentence in sentences(text):
        written = sentence.split()
        # A sentence of signs only is not spoken.
        if not re.search(r"\w", sentence):
            continue
        # The same answer is the same sound again (css-tts keeps what it said with a seed).
        left = until - time.monotonic()
        if left <= 0.2:
            raise css_voice.NoVoice("the voice takes longer than the page waits")
        sound, this_rate = css_voice.speak(sentence, dialect=False, seed=0, timeout=left)
        if rate and this_rate != rate:
            raise css_voice.NoVoice("css-tts changed its sample rate between two sentences")
        rate = this_rate
        sound = css_voice.trimmed(sound, rate)
        if not sound:
            continue
        if pcm:
            pcm += b"\x00\x00" * round(SENTENCE_PAUSE * rate)
        begin = len(pcm) // 2 / rate
        words += [(round(begin + a, 3), round(begin + b, 3)) for a, b in css_voice.word_times(sound, rate, written)]
        pcm += sound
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
            self.reply(200, {"voice": "css-tts (Qwen3-TTS voice clone)", "languages": sorted(SPOKEN)})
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
    print(f"Speech service on http://127.0.0.1:{port}/say, voice from css-tts at {css_voice.TTS_URL}")
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    server.serve_forever()
