"""python -m dialect_id status | fetch | try FILE.wav [FILE.wav ...] | serve [--host H] [--port P] [--device D]
(run at the repository root)

status   the manifest's model, its head files (missing / ok / corrupt) and whether torch and transformers are here
fetch    fetch the head files (2.8 MB) into CSS_MODELS_DIR, sha256 checked
try      load the whole model (downloads the 1.26 GB phoneme recogniser on first use) and feed the files as the
         turns of one call; prints each turn's decision. 16-bit WAV at any rate.
serve    load the whole model and score turns over HTTP for a voicebot on another computer (remote.py); listens on
         127.0.0.1:8093 unless --host / --port (or DIALECT_ID_HOST / DIALECT_ID_PORT) say otherwise
"""
from __future__ import annotations

import importlib.util
import os
import sys
import wave

import numpy as np

from . import weights


def _wav(path: str) -> np.ndarray:
    with wave.open(path) as w:
        sr, ch, width = w.getframerate(), w.getnchannels(), w.getsampwidth()
        if width != 2:
            raise SystemExit(f"{path}: expected 16-bit WAV")
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16)
    x = x[: len(x) // ch * ch].reshape(-1, ch).mean(1) / 32768
    if sr != 16000 and len(x):
        m = int(len(x) * 16000 / sr)
        x = np.fft.irfft(np.fft.rfft(x), m) * m / len(x)
    return x.astype(np.float32)


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else "status"
    if cmd == "status":
        e = weights.entry()
        print(f"model {e.name}; front end {e.front_end.repo}@{e.front_end.revision}")
        for name, st in weights.state().items():
            print(f"  {name}: {st}")
        for mod in ("torch", "transformers"):
            print(f"  {mod}: {'installed' if importlib.util.find_spec(mod) else 'MISSING'}")
        print(f"  licence: {e.license}")
        return 0
    if cmd == "fetch":
        e = weights.fetch()
        print(f"{e.name}: head ready in {e.head.parent}")
        return 0
    if cmd == "try" and len(argv) > 1:
        from .model import load
        did = load()
        call = did.call()
        for path in argv[1:]:
            s = did.score(_wav(path))
            d = call.add(s.logprobs)
            print(f"{path}: {s.seconds:.1f}s audio, {s.phonemes} phonemes, {s.ms:.0f} ms ({did.device}) -> "
                  f"{d.as_dict()}")
        return 0
    if cmd == "serve":
        import argparse
        from .remote import DEFAULT_PORT, serve
        ap = argparse.ArgumentParser(prog="python -m dialect_id serve")
        ap.add_argument("--host", default=os.environ.get("DIALECT_ID_HOST") or "127.0.0.1",
                        help="address to listen on: this computer's Tailscale address for a teammate's voicebot")
        ap.add_argument("--port", type=int, default=int(os.environ.get("DIALECT_ID_PORT") or DEFAULT_PORT))
        ap.add_argument("--device", default=os.environ.get("DIALECT_ID_DEVICE") or None, help="cuda, cpu (default: cuda if present)")
        a = ap.parse_args(argv[1:])
        serve(a.host, a.port, a.device)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
