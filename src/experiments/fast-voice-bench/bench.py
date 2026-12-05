"""Latency bench for the voice turn: plays the browser's part over the demo-one WebSocket (protocol v2,
docs/fast-voice-plan.md, demo-one/docs/protocol.md) and times everything from the caller's last word.

    uv run --no-project --with websockets --with numpy python experiments/fast-voice-bench/bench.py \
        --engine harness --dialect bs [--url ws://127.0.0.1:8787/ws] [--audio ~/apertus-data/bench_audio]

Each clip is replayed in real time, the way the browser's turn-taking sends it (voice-session.service.ts):
  every pause of >= 300 ms   `audio {final: false}` with the whole utterance so far (a snapshot), and `resume`
                             ~100 ms after the caller goes on
  last word + 300 ms         the last snapshot
  last word + hold           `commit`; hold = the server's `endpoint.hold_ms` if it arrived by then, else 550 ms
  first sound                = min(first `say`, commit + ACK_DELAY_S): the browser plays an `ack` clip itself then
  first word                 = first `say` of the answer (+ ~40 ms browser decode, not added)
Speech and pauses are found by frame energy (32 ms frames). Writes one JSON line per clip to --out and prints medians and p90.

The clips are not made here: --audio must hold <dialect>_<id>.wav (16 kHz mono 16-bit) for the questions in
questions.json, recorded or rendered elsewhere.

These are WebSocket times, not times measured in a browser: "first sound" assumes the browser has the filler pack
and plays the ack at the commit (protocol v2), and "first word" is when the first `say` with audio arrives (plus
~40 ms decode in the browser). A `say` without audio (caption only) is recorded as `first_caption_only`.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import io
import json
import time
import wave
from pathlib import Path

import numpy as np
import websockets

SR, FRAME = 16000, 512
SNAPSHOT_S, RESUME_S = 0.30, 0.10
DEFAULT_HOLD_S, MIN_HOLD_S, MAX_HOLD_S = 0.55, 0.30, 1.0
ACK_DELAY_S = 0.0  # the browser plays an ack clip this long after commit if no `say` has arrived (ACK_WAIT_MS)


def load(path: Path) -> np.ndarray:
    with wave.open(str(path)) as w:
        assert w.getframerate() == SR and w.getnchannels() == 1 and w.getsampwidth() == 2, path
        return np.frombuffer(w.readframes(w.getnframes()), np.int16)


def wav(x: np.ndarray) -> str:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(x.astype(np.int16).tobytes())
    return base64.b64encode(buf.getvalue()).decode()


def segments(x: np.ndarray, thresh: float = 0.01) -> tuple[float, list[tuple[float, float]]]:
    """(time of the last word, [(pause start, pause end)] for pauses >= SNAPSHOT_S), in seconds."""
    n = len(x) // FRAME
    rms = np.sqrt(np.mean((x[: n * FRAME].astype(np.float32) / 32768).reshape(n, FRAME) ** 2, 1))
    sp = np.where(rms > thresh)[0]
    first, last = int(sp[0]), int(sp[-1])
    pauses, start = [], None
    for i in range(first, last + 1):
        if rms[i] <= thresh and start is None:
            start = i
        elif rms[i] > thresh and start is not None:
            if (i - start) * FRAME / SR >= SNAPSHOT_S:
                pauses.append((start * FRAME / SR, i * FRAME / SR))
            start = None
    return (last + 1) * FRAME / SR, pauses


async def run_one(ws, turn: int, x: np.ndarray, timeout: float = 30.0) -> dict:
    t_end, pauses = segments(x)
    plan = []  # (seconds from clip start, action, cut in seconds)
    for ps, pe in pauses:
        plan += [(ps + SNAPSHOT_S, "snapshot", ps + SNAPSHOT_S), (pe + RESUME_S, "resume", 0.0)]
    plan.append((t_end + SNAPSHOT_S, "final_snapshot", t_end + SNAPSHOT_S))
    padded = np.concatenate([x, np.zeros(SR, np.int16)])
    t0 = time.monotonic()
    t_last = t0 + t_end
    ev: dict[str, float] = {}
    info: dict = {"says": 0, "pauses": len(pauses), "speech_s": round(t_end, 2)}
    final_sent = asyncio.Event()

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
                if not m.get("audio"):
                    ev.setdefault("first_caption_only", rel())  # a sentence without audio is not a first word
                    continue
                ev.setdefault("first_say", rel())
                info.setdefault("first_text", (m.get("text") or "")[:120])
            elif k in ("endpoint", "transcript") and final_sent.is_set():
                ev.setdefault(k, rel())  # only the last snapshot's: earlier ones were dropped by `resume`
                if k == "endpoint":
                    info["hold_ms"] = m.get("hold_ms")
                else:
                    info["text"] = (m.get("text") or "")[:200]
            elif k in ("ui", "filler", "cancel", "error"):
                ev.setdefault(k, rel())
                if k == "filler":
                    info["filler_kind"] = m.get("kind")
            elif k == "done":
                ev["done"] = rel()
                return

    task = asyncio.create_task(reader())
    try:
        for at, action, cut in plan:
            await asyncio.sleep(max(0.0, t0 + at - time.monotonic()))
            if action == "resume":
                await ws.send(json.dumps({"type": "resume", "turn": turn}))
                continue
            await ws.send(json.dumps({"type": "audio", "turn": turn, "mime": "audio/wav",
                                      "data": wav(padded[: int(cut * SR)]), "final": False}))
            if action == "final_snapshot":
                final_sent.set()
        while True:  # the browser checks every frame: commit once the silence reaches the hold
            hold = (info.get("hold_ms") or DEFAULT_HOLD_S * 1000) / 1000
            if rel() >= min(MAX_HOLD_S, max(MIN_HOLD_S, hold)):
                break
            await asyncio.sleep(0.005)
        await ws.send(json.dumps({"type": "commit", "turn": turn}))
        ev["commit"] = rel()
        await asyncio.wait_for(task, timeout)
    except asyncio.TimeoutError:
        ev["timeout"] = rel()
        task.cancel()
    fs = ev.get("first_say")
    ev["first_sound"] = round(min(fs if fs is not None else 1e9, ev["commit"] + ACK_DELAY_S), 3)
    if fs is not None:
        ev["silent_gap"] = round(fs - ev["first_sound"], 3)  # silence between the ack and the answer
    return {**ev, **info}


def pct(xs, q):
    xs = sorted(x for x in xs if isinstance(x, (int, float)))
    return round(xs[min(len(xs) - 1, int(q * len(xs)))], 2) if xs else None


async def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", default="ws://127.0.0.1:8787/ws")
    ap.add_argument("--engine", default="harness", choices=["harness", "legacy"])
    ap.add_argument("--mode", default="apertus")
    ap.add_argument("--dialect", default="bs")
    ap.add_argument("--audio", type=Path, default=Path.home() / "apertus-data/bench_audio")
    ap.add_argument("--only", default="", help="comma-separated question ids, e.g. q2,q8")
    ap.add_argument("--warm", type=int, default=1, help="untimed warm-up turns first")
    ap.add_argument("--label", default="", help="free text stored with every row (e.g. the server's settings)")
    ap.add_argument("--out", type=Path, default=Path.home() / "apertus-data/bench/fast_voice.jsonl")
    a = ap.parse_args()
    wavs = sorted(a.audio.glob(f"{a.dialect}_q*.wav"))
    if a.only:
        wavs = [p for p in wavs if p.stem.split("_", 1)[1] in a.only.split(",")]
    if not wavs:
        raise SystemExit(f"no {a.dialect}_q*.wav in {a.audio}; record the questions in questions.json first")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    async with websockets.connect(a.url, max_size=None) as ws:
        await ws.send(json.dumps({"type": "config", "mode": a.mode, "engine": a.engine, "dialect": a.dialect}))
        await asyncio.sleep(2.0)  # ready + fillers + warm-up
        turn = 0
        for i, p in enumerate(wavs[: a.warm] + wavs):
            turn += 1
            r = await run_one(ws, turn, load(p))
            if i < a.warm:
                continue
            r.update(clip=p.name, engine=a.engine, dialect=a.dialect, label=a.label, at=time.strftime("%Y-%m-%d %H:%M"))
            rows.append(r)
            print(f"{p.name}: transcript {r.get('transcript', float('nan')):.2f}  sound {r['first_sound']:.2f}  "
                  f"word {r.get('first_say', float('nan')):.2f}  done {r.get('done', float('nan')):.2f}  "
                  f"| {r.get('text', '')[:70]}", flush=True)
            await asyncio.sleep(1.0)
    with open(a.out, "a") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"\n{a.engine} / {a.dialect} {a.label}, n={len(rows)} (seconds after the caller's last word)")
    for k in ("commit", "first_sound", "transcript", "ui", "first_say", "silent_gap", "done"):
        xs = [r.get(k) for r in rows]
        print(f"  {k:12s} median {pct(xs, .5)}  p90 {pct(xs, .9)}")


if __name__ == "__main__":
    asyncio.run(main())
