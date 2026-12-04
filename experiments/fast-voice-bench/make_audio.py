"""Voice the dialect test questions with Piper SwissDial: 16 kHz mono 16-bit WAV, like the browser sends.

    ~/apertus-data/.venv/bin/python experiments/fast-voice-bench/make_audio.py [--out ~/apertus-data/bench_audio] [--pause 0.5]

Output: <out>/<dialect>_<id>.wav for every question and dialect in questions.json.
Each sentence is synthesised on its own and the sentences are joined with `--pause` seconds of silence: Piper's own
pauses are under 0.3 s, while callers pause longer between sentences, and the browser sends a snapshot at every
pause of 300 ms (which the incremental STT relies on). `--pause 0` gives one continuous clip.
"""
import argparse
import audioop  # stdlib up to Python 3.12
import io
import json
import re
import sys
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "translation" / "runtime"))
from dialect_voice.guard import tts_normalize  # noqa: E402
from dialect_voice.tts import DialectTTS, pcm_to_wav  # noqa: E402


def to_16k(wav_bytes: bytes) -> bytes:
    with wave.open(io.BytesIO(wav_bytes)) as w:
        sr, ch, sw, pcm = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.readframes(w.getnframes())
    if ch == 2:
        pcm = audioop.tomono(pcm, sw, 0.5, 0.5)
    if sw != 2:
        pcm = audioop.lin2lin(pcm, sw, 2)
    if sr != 16000:
        pcm, _ = audioop.ratecv(pcm, 2, 1, sr, 16000, None)
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(pcm)
    return out.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path.home() / "apertus-data/bench_audio")
    ap.add_argument("--pause", type=float, default=0.5, help="silence between sentences, seconds")
    a = ap.parse_args()
    qs = json.loads((HERE / "questions.json").read_text())["questions"]
    tts = DialectTTS()
    a.out.mkdir(parents=True, exist_ok=True)
    for q in qs:
        for d in ("bs", "be"):
            parts = re.split(r"(?<=[.?!])\s+", q[d].strip()) if a.pause > 0 else [q[d]]
            pcm, sr = b"", None
            for i, part in enumerate(parts):
                audio = tts.synthesize(tts_normalize(part, d), d)
                sr = audio.sample_rate
                pcm += (b"\x00\x00" * int(sr * a.pause) if i else b"") + audio.pcm
            p = a.out / f"{d}_{q['id']}.wav"
            p.write_bytes(to_16k(pcm_to_wav(pcm, sr)))
            print(f"{p.name}: {len(pcm) / 2 / sr:.1f} s, {len(parts)} sentences")


if __name__ == "__main__":
    main()
