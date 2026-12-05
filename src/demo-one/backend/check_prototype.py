"""End-to-end check of the running prototype: is every part answering, and together?

    ./start.sh --verify                      (from the repo root, while ./start.sh runs in another terminal)
    python check_prototype.py [--url http://127.0.0.1:8787] [--dialect zh] [--wav question.wav]

It talks to the server the way the page does (HTTP for the site, the WebSocket for the conversation) and checks:
  1. the site: the myCSS start page, the app and web mockups and the voice agent element are served
  2. the service: health is ok and the harness engine answers (not the legacy one); it notes whether the Java
     backend is in front (the CSS stack) or the Python service serves the page itself
  3. a calculation: franchise 300, bill 1000 -> the amounts 300, 70, 370 and 630 from code, in a picture and in
     speech, spoken in dialect with audio
  4. an emergency: 144 comes first, nothing about costs
  5. a question answered from the source cards: Apertus reads it, the answer names its source, and the sentence
     that is not prepared in advance is translated into the dialect (not the fallback sentence)
  6. with --wav: a recorded Swiss German question (16 kHz mono WAV) through the speech-to-text
Exit code 0 when all of them hold. Nothing is written anywhere; the questions are synthetic.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import io
import json
import sys
import time
import urllib.request
import wave

import websockets

CALC = "Meine Franchise ist 300 Franken, die Rechnung 1000 Franken. Was zahle ich?"
EMERGENCY = "Ich habe starke Brustschmerzen, was soll ich tun?"
FREE = "Zählen die Kosten für Medikamente aus der Apotheke auch an meine Franchise?"
FALLBACK_HINT = "Bildschirm"  # the bridge's "I show you that on the screen" when no translation worked

results: list[tuple[bool, str]] = []


def check(ok: bool, what: str, detail: str = "") -> bool:
    results.append((ok, what))
    print(("  ok    " if ok else "  FAIL  ") + what + (f"  ({detail})" if detail else ""))
    return ok


def get(url: str) -> tuple[int, bytes]:
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            return r.status, r.read()
    except Exception as e:
        return 0, repr(e).encode()


def wav_seconds(b64: str | None) -> float:
    if not b64:
        return 0.0
    try:
        with wave.open(io.BytesIO(base64.b64decode(b64))) as w:
            return w.getnframes() / w.getframerate()
    except Exception:
        return 0.0


class Call:
    """One WebSocket connection: everything received, per turn."""

    def __init__(self, ws):
        self.ws = ws
        self.msgs: list[dict] = []
        self.turn = 0

    async def until(self, kind: str, turn: int | None = None, timeout: float = 60.0, **fields) -> dict:
        end = time.monotonic() + timeout
        seen = 0
        while True:
            for m in self.msgs[seen:]:
                if m["type"] == kind and (turn is None or m.get("turn") == turn) and all(m.get(k) == v for k, v in fields.items()):
                    return m
            seen = len(self.msgs)
            left = end - time.monotonic()
            if left <= 0:
                raise TimeoutError(f"no `{kind}` within {timeout:.0f} s")
            self.msgs.append(json.loads(await asyncio.wait_for(self.ws.recv(), left)))

    async def ask(self, text: str | None = None, wav: bytes | None = None, timeout: float = 90.0) -> dict:
        self.turn += 1
        t0 = time.monotonic()
        if wav is not None:
            await self.ws.send(json.dumps({"type": "audio", "turn": self.turn, "mime": "audio/wav",
                                           "data": base64.b64encode(wav).decode(), "final": True}))
        else:
            await self.ws.send(json.dumps({"type": "text", "turn": self.turn, "text": text}))
        await self.until("done", self.turn, timeout)
        mine = [m for m in self.msgs if m.get("turn") == self.turn]
        says = [m for m in mine if m["type"] == "say"]
        # as the page does once a sentence has played: without it the next question would count as the caller
        # talking on before hearing anything, and the harness would read the two as one question
        for m in says:
            if isinstance(m.get("seq"), int):
                for kind in ("started", "finished"):
                    await self.ws.send(json.dumps({"type": "playback", "turn": self.turn, "seq": m["seq"], "kind": kind}))
        return {
            "says": says,
            "cards": [c for m in mine if m["type"] == "ui" for c in m.get("cards", [])],
            "transcript": next((m.get("text", "") for m in mine if m["type"] == "transcript"), ""),
            "errors": [m.get("message") for m in mine if m["type"] == "error"],
            "seconds": time.monotonic() - t0,
            "audio_s": sum(wav_seconds(m.get("audio")) for m in says),
        }


def digits(text: str) -> str:
    return text.replace("'", "").replace("’", "")


async def conversation(url: str, dialect: str, wav: bytes | None) -> None:
    ws_url = url.replace("http", "ws", 1).rstrip("/") + "/ws"
    async with websockets.connect(ws_url, max_size=None) as ws:
        call = Call(ws)
        await ws.send(json.dumps({"type": "config", "mode": "apertus", "dialect": dialect}))
        ready = await call.until("ready", timeout=120)
        if not check(ready.get("engine") == "harness", "the harness engine answers",
                     f"engine: {ready.get('engine')}, voice: {ready.get('tts')}"):
            return  # the legacy engine has no dialect fillers and other answers: the rest would only time out
        try:  # the fillers of the dialect asked for follow once css-tts has voiced them; an empty pack may come
            # first (after a change of dialect it takes the other dialect's clips away)
            end = time.monotonic() + 120
            fillers = {}
            while not fillers:
                voiced = [m for m in call.msgs if m["type"] == "fillers" and m.get("dialect") == dialect and m.get("clips")]
                if voiced:
                    fillers = voiced[0]
                else:
                    call.msgs.append(json.loads(await asyncio.wait_for(call.ws.recv(), max(0.1, end - time.monotonic()))))
        except (TimeoutError, asyncio.TimeoutError):
            fillers = {}
        check(bool(fillers.get("clips", {}).get("ack")), f"dialect fillers arrived for {dialect} (the instant \"mhm\")")

        print("\nA calculation")
        a = await call.ask(CALC)
        split = next((c for c in a["cards"] if c.get("type") == "cost_split"), None)
        parts = {p.get("kind"): p.get("amount") for p in (split or {}).get("parts", [])}
        check(parts.get("franchise") == 300 and parts.get("copay") == 70 and parts.get("insurer") == 630,
              "the picture has the amounts from code: franchise 300, co-payment 70, CSS 630", json.dumps(parts))
        spoken = " ".join(digits(m.get("text") or "") for m in a["says"])
        check(all(n in spoken for n in ("300", "70", "370", "630")), "the spoken answer names 300, 70, 370 and 630")
        check(bool(a["says"]) and all(m.get("text") and m.get("text") != m.get("text_de") for m in a["says"]),
              "every sentence is in dialect, with the Standard German behind it")
        check(bool(a["says"]) and all(wav_seconds(m.get("audio")) > 0.2 for m in a["says"]), "every sentence has a voice",
              f"{a['audio_s']:.0f} s of audio in {len(a['says'])} sentences, {a['seconds']:.1f} s to the end")
        check(not a["errors"], "no error", "; ".join(map(str, a["errors"])))

        print("\nAn emergency")
        e = await call.ask(EMERGENCY)
        first = (e["says"][0].get("text_de") or "") if e["says"] else ""
        check("144" in first, "144 comes first", first)
        check(bool(e["says"]) and "144" in digits(e["says"][0].get("text") or "") and wav_seconds(e["says"][0].get("audio")) > 0.2,
              "and is spoken, in dialect")
        check(not any(c.get("type") in ("cost_split", "flow", "line_chart") for c in e["cards"]), "nothing about costs")

        print("\nA question answered from the source cards (Apertus reads it, the translator does what is not prepared)")
        f = await call.ask(FREE, timeout=120)
        texts = [m.get("text") or "" for m in f["says"]]
        check(bool(f["says"]), "an answer came", f"{len(f['says'])} sentences in {f['seconds']:.1f} s")
        translated = [m for m in f["says"] if m.get("audio") and m.get("text") and m.get("text") != m.get("text_de")]
        check(bool(f["says"]) and len(translated) == len(f["says"]) and not any(FALLBACK_HINT in t for t in texts),
              "every sentence was translated and voiced (no fallback sentence)",
              f"{len(translated)} of {len(f['says'])}")
        check(any(c.get("type") == "sources" and c.get("items") for c in f["cards"]), "the answer names its source",
              ", ".join(sorted({str(c.get("type")) for c in f["cards"]})))
        for m in f["says"][-2:]:
            print(f"        {m.get('text_de')}\n     -> {m.get('text')}")

        if wav is not None:
            print("\nA recorded question through the speech-to-text")
            r = await call.ask(wav=wav, timeout=120)
            check(bool(r["transcript"]), "the speech-to-text wrote it down in Standard German", r["transcript"][:120])
            check(bool(r["says"]) and r["audio_s"] > 1, "and it was answered by voice", f"{r['seconds']:.1f} s to the end")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--url", default="http://127.0.0.1:8787")
    ap.add_argument("--dialect", default="be")
    ap.add_argument("--wav", help="a 16 kHz mono 16-bit WAV with a spoken question")
    args = ap.parse_args()
    url = args.url.rstrip("/")

    print("The site")
    for path, mark in (("/", b"<html"), ("/mobile/", b"css-voicebot.js"), ("/web/", b"css-voicebot.js"),
                       ("/web/voice-agent/", b"css-voicebot"), ("/element/", b"css-voicebot"),
                       ("/mobile/css-voicebot.js", b"css-voicebot")):
        status, body = get(url + path)
        check(status == 200 and mark in body, f"{path} is served", f"HTTP {status}" if status != 200 else "")

    print("\nThe service")
    status, body = get(url + "/api/health")
    health = json.loads(body) if status == 200 else {}
    if not check(health.get("status") == "ok", "health is ok", f"speech-to-text: {health.get('stt')}"):
        print("\nThe prototype is not running here. Start it with ./start.sh")
        return 1
    check(health.get("engine") == "harness", "the server's engine is the harness", str(health.get("engine")))
    # Not a check: DIRECT=1 (or a computer without a JDK) runs without the Java backend, and works the same.
    print("  note  " + ("the Java backend (src/voicebot-api) serves the page and holds the WebSocket"
                        if health.get("backend") == "java" else
                        "the Python service serves the page itself: no Java backend in front (DIRECT=1 or no JDK)"))
    check("ElevenLabs" not in str(health.get("stt")), "speech-to-text is the local open model")

    wav = open(args.wav, "rb").read() if args.wav else None
    try:
        asyncio.run(conversation(url, args.dialect, wav))
    except Exception as e:
        check(False, "the conversation ran to its end", repr(e)[:200])

    failed = [what for ok, what in results if not ok]
    print(f"\n{len(results) - len(failed)} of {len(results)} checks hold." + ("" if not failed else " Failed: " + "; ".join(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles default to cp1252
    sys.exit(main())
