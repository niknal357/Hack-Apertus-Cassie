"""Latency bench for the voice turn: plays the browser's part over the demo-one WebSocket (protocol v2,
docs/fast-voice-plan.md) and times everything from the caller's last word.

    uv run --no-project --with websockets python experiments/fast-voice-bench/bench.py \
        --engine harness --dialect bs [--url ws://127.0.0.1:8787/ws] [--audio ~/apertus-data/bench_audio]

Timeline per question (t = 0 is the caller's last word, i.e. the end of the WAV):
  t = SNAPSHOT (0.30 s)   send `audio {final: false}` (the browser does this at ~300 ms of silence)
  t = hold                send `commit`; hold = `endpoint.hold_ms` if it arrived in time, else 550 ms
                          (legacy servers without v2: one `audio {final: true}` at t = 0.75 s instead)
  first sound             = min(first `say`, commit + ACK_DELAY): the browser plays an `ack` clip itself
  first word              = first `say` of the answer (+ ~40 ms browser decode, not added)
Writes a JSON line per question to --out and prints a summary table (median, p90).
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import json
import time
from pathlib import Path

import websockets

SNAPSHOT_S, DEFAULT_HOLD_S, LEGACY_HOLD_S = 0.30, 0.55, 0.75
ACK_DELAY_S = 0.20      # the browser plays an ack clip this long after commit if no `say` has arrived


async def run_one(ws, turn: int, wav: bytes, v2: bool, timeout: float = 30.0) -> dict:
    data = base64.b64encode(wav).decode()
    t_last = time.monotonic()                      # pretend the caller's last word is now
    ev: dict[str, float] = {}
    info: dict = {"says": 0}

    def rel() -> float:
        return round(time.monotonic() - t_last, 3)

    async def reader():
        while True:
            m = json.loads(await ws.recv())
            if m.get("turn") not in (None, turn):
                continue
            k = m["type"]
            if k == "say":
                info["says"] += 1
                ev.setdefault("first_say", rel())
                info.setdefault("first_text", m.get("text", "")[:120])
                info.setdefault("first_mime", m.get("mime", "audio/mpeg"))
            elif k in ("endpoint", "transcript", "ui", "filler", "cancel", "error"):
                ev.setdefault(k, rel())
                if k == "endpoint":
                    info["hold_ms"] = m.get("hold_ms")
                if k == "transcript":
                    info["transcript"] = m.get("text", "")[:160]
            elif k == "done":
                ev["done"] = rel()
                return

    task = asyncio.create_task(reader())
    try:
        if v2:
            await asyncio.sleep(SNAPSHOT_S)
            await ws.send(json.dumps({"type": "audio", "turn": turn, "mime": "audio/wav", "data": data, "final": False}))
            ev["snapshot_sent"] = rel()
            while rel() < DEFAULT_HOLD_S and "endpoint" not in ev:
                await asyncio.sleep(0.01)
            hold = (info.get("hold_ms") or DEFAULT_HOLD_S * 1000) / 1000 if "endpoint" in ev else DEFAULT_HOLD_S
            hold = min(max(hold, SNAPSHOT_S), 1.0)
            await asyncio.sleep(max(0.0, hold - rel()))
            await ws.send(json.dumps({"type": "commit", "turn": turn}))
        else:
            await asyncio.sleep(LEGACY_HOLD_S)
            await ws.send(json.dumps({"type": "audio", "turn": turn, "mime": "audio/wav", "data": data}))
        ev["commit"] = rel()
        await asyncio.wait_for(task, timeout)
    except asyncio.TimeoutError:
        ev["timeout"] = rel()
        task.cancel()
    fs = ev.get("first_say")
    ev["first_sound"] = round(min(fs if fs is not None else 1e9, ev["commit"] + ACK_DELAY_S), 3)
    return {**ev, **info}


def pct(xs, q):
    xs = sorted(x for x in xs if x is not None)
    return round(xs[min(len(xs) - 1, int(q * len(xs)))], 2) if xs else None


async def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", default="ws://127.0.0.1:8787/ws")
    ap.add_argument("--engine", default="harness", choices=["harness", "legacy"])
    ap.add_argument("--mode", default="apertus")
    ap.add_argument("--dialect", default="bs")
    ap.add_argument("--audio", type=Path, default=Path.home() / "apertus-data/bench_audio")
    ap.add_argument("--v1", action="store_true", help="server speaks the old protocol (one final audio)")
    ap.add_argument("--warm", type=int, default=1, help="untimed warm-up turns first")
    ap.add_argument("--out", type=Path, default=Path.home() / "apertus-data/bench/fast_voice.jsonl")
    a = ap.parse_args()
    wavs = sorted(a.audio.glob(f"{a.dialect}_q*.wav"))
    if not wavs:
        raise SystemExit(f"no {a.dialect}_q*.wav in {a.audio}; run make_audio.py first")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    async with websockets.connect(a.url, max_size=None) as ws:
        await ws.send(json.dumps({"type": "config", "mode": a.mode, "engine": a.engine, "dialect": a.dialect}))
        await asyncio.sleep(1.0)                     # ready + fillers
        turn = 0
        for i, p in enumerate(wavs[:a.warm] + wavs):
            turn += 1
            r = await run_one(ws, turn, p.read_bytes(), v2=not a.v1)
            if i < a.warm:
                continue
            r.update(clip=p.name, engine=a.engine, dialect=a.dialect)
            rows.append(r)
            print(f"{p.name}: sound {r['first_sound']:.2f}  word {r.get('first_say', float('nan')):.2f}  "
                  f"done {r.get('done', float('nan')):.2f}  | {r.get('transcript', '')[:60]}", flush=True)
            await asyncio.sleep(1.0)
    with open(a.out, "a") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"\n{a.engine} / {a.dialect}, n={len(rows)} (seconds after the caller's last word)")
    for k in ("first_sound", "transcript", "ui", "first_say", "done"):
        xs = [r.get(k) for r in rows]
        print(f"  {k:12s} median {pct(xs, .5)}  p90 {pct(xs, .9)}")


if __name__ == "__main__":
    asyncio.run(main())
