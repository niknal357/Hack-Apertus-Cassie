"""Quick manual check against a running server.

Usage:
  python wstest.py <claude|apertus> "typed question"
  python wstest.py <claude|apertus> --wav question.wav   (16 kHz mono 16-bit WAV, like the browser sends)
Options (after the question or the WAV):
  --engine legacy|harness   engine for this connection (protocol v2 `config.engine`)
  --dialect be              caller dialect (ag be bs gr lu sg vs zh)
  --snapshot                send the WAV as a speculative snapshot (`final: false`), then `commit` when the
                            server's `endpoint` arrives, the way the browser does after a pause
Set WSTEST_URL to use another server (default ws://127.0.0.1:8787/ws).
Prints every message with the time since the question was sent (audio shortened to its length).
"""
import asyncio
import base64
import json
import os
import sys
import time

import websockets


def opt(name: str, default: str | None = None) -> str | None:
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


async def main() -> None:
    mode, arg = sys.argv[1], sys.argv[2]
    snapshot = "--snapshot" in sys.argv
    config = {"type": "config", "mode": mode}
    if opt("--engine"):
        config["engine"] = opt("--engine")
    if opt("--dialect"):
        config["dialect"] = opt("--dialect")
    async with websockets.connect(os.environ.get("WSTEST_URL", "ws://127.0.0.1:8787/ws"), max_size=None) as ws:
        await ws.send(json.dumps(config))
        if arg == "--wav":
            data = base64.b64encode(open(sys.argv[3], "rb").read()).decode()
            await ws.send(json.dumps({"type": "audio", "turn": 1, "mime": "audio/wav", "data": data, "final": not snapshot}))
        else:
            await ws.send(json.dumps({"type": "text", "turn": 1, "text": arg}))
        t0 = time.time()
        while True:
            m = json.loads(await ws.recv())
            if m["type"] == "fillers":
                m["clips"] = {k: [c.get("id") for c in v] for k, v in (m.get("clips") or {}).items()}
            if "audio" in m:
                m["audio"] = f"<{len(m['audio'] or '')} b64 chars>" if m["audio"] else None
            print(f"{time.time() - t0:5.2f}s", json.dumps(m, ensure_ascii=False)[:600])
            if snapshot and m["type"] == "endpoint" and m.get("turn") == 1:
                await asyncio.sleep(m.get("hold_ms", 550) / 1000)  # the browser waits this long for more speech
                await ws.send(json.dumps({"type": "commit", "turn": 1}))
                print(f"{time.time() - t0:5.2f}s -> commit")
            if m["type"] == "done" and m.get("turn") == 1:
                break


sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles default to cp1252
asyncio.run(main())
