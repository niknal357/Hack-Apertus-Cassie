"""Synthesize every dialect line with its Piper SwissDial voice (d41k4n/piper-swissdial, CC-BY-NC-4.0).

Input : text/<d>.jsonl   (field `gsw_spoken` = what is said, numbers written out in dialect)
Output: audio/<d>/<id>.flac (mono, 16-bit, 22'050 Hz) + audio/<d>/manifest.jsonl

The text sent to Piper (`tts_input`) is `gsw_spoken` with a few pronunciation respellings (PRON_MAP) so the
voice says the word right; the transcript of the audio stays `gsw_spoken`.

Usage: python scripts/synthesize.py [--dialects be zh ...] [--limit N] [--voices ~/apertus-data/voices/hf]
Resumable: existing FLAC files are skipped. One process per dialect, one ONNX thread each.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from multiprocessing import Pool
from pathlib import Path

DS = Path(__file__).resolve().parent.parent
DIALECTS = ("ag", "be", "bs", "gr", "lu", "sg", "vs", "zh")
VOICE_REL = "de/de_CH/swissdial_{d}/medium/de_CH-swissdial_{d}-medium.onnx"

# Respellings that make the SwissDial voices pronounce loanwords correctly (checked by Whisper round trip,
# see hackathon/partners/css/rules-and-voice-stack.md). Applied to the TTS input only.
PRON_MAP = {
    "*": [(r"\bFranchise\b", "Franschiise"), (r"\bFranchisen\b", "Franschiise"), (r"\bmyCSS\b", "mai Tse Ess Ess"),
          (r"\bCSS\b", "Tse Ess Ess"), (r"\bApp\b", "Äpp"), (r"\bE-Mail\b", "iimeil"), (r"\bOnline\b", "Onlain"),
          (r"\bonline\b", "onlain")],
}


def tts_input(text: str, d: str) -> str:
    for pat, rep in PRON_MAP.get("*", []) + PRON_MAP.get(d, []):
        text = re.sub(pat, rep, text)
    return text


def _work(args):
    d, voices, limit = args
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    import numpy as np
    import soundfile as sf
    try:
        from piper_tts import PiperVoice
    except ImportError:
        from piper import PiperVoice
    import onnxruntime as ort  # noqa: F401  (piper uses it)

    src = DS / "text" / f"{d}.jsonl"
    if not src.exists():
        return d, 0, 0, "missing text file"
    rows = [json.loads(l) for l in src.read_text(encoding="utf-8").splitlines() if l.strip()]
    if limit:
        rows = rows[:limit]
    voice = PiperVoice.load(str(Path(voices).expanduser() / VOICE_REL.format(d=d)))
    sr = voice.config.sample_rate
    out = DS / "audio" / d
    out.mkdir(parents=True, exist_ok=True)
    man_path = out / "manifest.jsonl"
    done = {}
    if man_path.exists():
        for l in man_path.read_text(encoding="utf-8").splitlines():
            r = json.loads(l)
            if (out / r["file"]).exists():
                done[r["id"]] = r
    n_new, t0 = 0, time.time()
    with man_path.open("a", encoding="utf-8") as man:
        for r in rows:
            spoken = r["gsw_spoken"].strip()
            inp = tts_input(spoken, d)
            key = hashlib.sha1(inp.encode()).hexdigest()[:12]
            if r["id"] in done and done[r["id"]].get("tts_sha") == key:
                continue
            pcm = b"".join(c.audio_int16_bytes for c in voice.synthesize(inp))
            audio = np.frombuffer(pcm, dtype=np.int16)
            fn = f"{r['id']}.flac"
            sf.write(out / fn, audio, sr, format="FLAC", subtype="PCM_16")
            man.write(json.dumps({"id": r["id"], "file": fn, "sample_rate": sr,
                                  "duration_s": round(len(audio) / sr, 3), "tts_input": inp,
                                  "tts_sha": key}, ensure_ascii=False) + "\n")
            man.flush()
            n_new += 1
    return d, len(rows), n_new, f"{time.time() - t0:.0f}s"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dialects", nargs="*", default=list(DIALECTS))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--voices", default=os.environ.get("DIALECT_VOICE_DIR", "~/apertus-data/voices") + "/hf")
    ap.add_argument("--procs", type=int, default=8)
    a = ap.parse_args()
    with Pool(min(a.procs, len(a.dialects))) as p:
        for d, n, new, msg in p.imap_unordered(_work, [(d, a.voices, a.limit) for d in a.dialects]):
            print(f"{d}: {n} rows, {new} synthesized, {msg}", flush=True)


if __name__ == "__main__":
    sys.exit(main())
