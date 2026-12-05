"""Speech-to-text latency benchmark: the Swiss German Whisper on a recorded caller clip.

    python -m dialect_voice.bench whisper --clip WAV [--runs 3] [--json out.json]

The translate + voice part of the old end-to-end bench is gone with the earlier local voice it measured; the live voice is
css-tts (`css-tts/eval/`). All times in seconds.
"""

from __future__ import annotations

import argparse
import json
import statistics
import time
from pathlib import Path

WHISPER_MODEL = "gcoli/whisper-large-v3-turbo-swiss-german-mit"


def bench_whisper(args) -> dict:
    import numpy as np
    import soundfile as sf
    import torch
    from transformers import pipeline

    clip = Path(args.clip)
    if not clip.exists():
        raise SystemExit(f"no clip at {clip}")
    audio, sr = sf.read(str(clip), dtype="float32")
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    if sr != 16000:
        idx = np.linspace(0, len(audio) - 1, int(len(audio) * 16000 / sr))
        audio, sr = np.interp(idx, np.arange(len(audio)), audio).astype("float32"), 16000
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    t = time.perf_counter()
    asr = pipeline("automatic-speech-recognition", model=WHISPER_MODEL, device=dev,
                   torch_dtype=torch.float16 if dev == "mps" else torch.float32)
    load_s = time.perf_counter() - t
    kw = dict(generate_kwargs={"language": "de", "task": "transcribe"})
    t = time.perf_counter(); asr({"raw": audio, "sampling_rate": sr}, **kw); first = time.perf_counter() - t
    times, text = [], ""
    for _ in range(args.runs):
        t = time.perf_counter()
        text = asr({"raw": audio, "sampling_rate": sr}, **kw)["text"]
        times.append(time.perf_counter() - t)
    from .fillers import pick_filler
    r = {"clip": str(clip), "clip_s": round(len(audio) / sr, 2), "device": dev,
         "load_s": round(load_s, 2), "first_call_s": round(first, 3),
         "warm_median_s": round(statistics.median(times), 3), "text": text.strip(),
         "filler": pick_filler(text)}
    print(json.dumps(r, ensure_ascii=False))
    return r


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["whisper"])
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--clip", required=True)
    ap.add_argument("--json", default=None)
    args = ap.parse_args(argv)
    report: dict = {"args": vars(args), "whisper": bench_whisper(args)}
    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
