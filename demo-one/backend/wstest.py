"""Quick manual check against a running server.

Usage:
  python wstest.py <claude|apertus> "typed question"
  python wstest.py <claude|apertus> --wav question.wav   (16 kHz mono 16-bit WAV, like the browser sends)
Set WSTEST_URL to use another server (default ws://127.0.0.1:8787/ws).
"""
import asyncio
import base64
import json
import os
import sys
import time

import websockets


async def main() -> None:
    mode, arg = sys.argv[1], sys.argv[2]
    async with websockets.connect(os.environ.get("WSTEST_URL", "ws://127.0.0.1:8787/ws"), max_size=None) as ws:
        await ws.send(json.dumps({"type": "config", "mode": mode}))
        if arg == "--wav":
            data = base64.b64encode(open(sys.argv[3], "rb").read()).decode()
            await ws.send(json.dumps({"type": "audio", "turn": 1, "mime": "audio/wav", "data": data}))
        else:
            await ws.send(json.dumps({"type": "text", "turn": 1, "text": arg}))
        t0 = time.time()
        while True:
            m = json.loads(await ws.recv())
            if "audio" in m:
                m["audio"] = f"<{len(m['audio'] or '')} b64 chars>" if m["audio"] else None
            print(f"{time.time() - t0:5.1f}s", json.dumps(m, ensure_ascii=False)[:600])
            if m["type"] == "done":
                break


sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles default to cp1252
asyncio.run(main())
