"""Render the prepared dialect sentences and filler clips to WAV with the Piper SwissDial voices.

Every slot-free sentence of ``translation/runtime/dialect_voice/prepared_data/<d>.json`` goes to
``~/apertus-data/prepared_wav/<d>/<id>.<text hash>.wav`` and every filler clip (``fillers.FILLER_KINDS``) to
``~/apertus-data/prepared_wav/<d>/filler.<id>.<text hash>.wav`` (silence trimmed; the hash ties a recording to its text). Template sentences (with
amounts) are not rendered: they are filled at run time and synthesised live (~0.2 s).
The text goes through ``guard.tts_normalize`` first, exactly like the live path.

Voices (CC BY-NC 4.0) are downloaded on first use to ``~/apertus-data/voices/``.

    ~/apertus-data/.venv/bin/python translation/scripts/render_prepared.py bs be zh vs lu
    ~/apertus-data/.venv/bin/python translation/scripts/render_prepared.py --force          # all 8, re-render
"""

from __future__ import annotations

import argparse
import sys
import time
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime"))

from dialect_voice import fillers  # noqa: E402
from dialect_voice.guard import tts_normalize  # noqa: E402
from dialect_voice.prepared import DIALECTS, WAV_DIR, PreparedVoice, render_filler, write_atomic  # noqa: E402
from dialect_voice.tts import DialectTTS  # noqa: E402


def wav_seconds(p: Path) -> float:
    with wave.open(str(p)) as w:
        return w.getnframes() / w.getframerate()


def render(dialect: str, tts: DialectTTS, wav_dir: Path, force: bool) -> dict:
    pv = PreparedVoice(dialect, wav_dir=wav_dir)
    n_new = n_sent = n_fill = 0
    for e in pv.entries:
        if e["slots"]:
            continue
        p = pv.wav_path(e["id"])
        n_sent += 1
        if force or not p.exists():
            write_atomic(p, tts.synthesize(tts_normalize(e["dialect"], dialect), dialect).wav_bytes())
            n_new += 1
    longest_ack = ("", 0.0)
    for kind, ids in fillers.FILLER_KINDS.items():
        for fid in ids:
            p = pv.filler_wav_path(fid)
            n_fill += 1
            if force or not p.exists():
                render_filler(dialect, fid, p, tts=tts)
                n_new += 1
            if kind == "ack":
                dur = wav_seconds(p)
                if dur > longest_ack[1]:
                    longest_ack = (fid, dur)
    files = list((wav_dir / dialect).glob("*.wav"))
    return {"sentences": n_sent, "fillers": n_fill, "rendered_now": n_new,
            "bytes": sum(f.stat().st_size for f in files), "seconds": sum(wav_seconds(f) for f in files),
            "longest_ack": longest_ack}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dialects", nargs="*", default=list(DIALECTS))
    ap.add_argument("--force", action="store_true", help="re-render clips that exist")
    ap.add_argument("--wav-dir", type=Path, default=WAV_DIR)
    args = ap.parse_args()
    tts = DialectTTS()
    total = 0
    for d in args.dialects:
        t0 = time.perf_counter()
        r = render(d, tts, args.wav_dir, args.force)
        total += r["bytes"]
        fid, dur = r["longest_ack"]
        warn = "  <-- ack over 0.6 s" if dur > fillers.ACK_MAX_S else ""
        print(f"{d}: {r['sentences']} sentences + {r['fillers']} fillers ({r['rendered_now']} rendered now), "
              f"{r['bytes'] / 1e6:.1f} MB, {r['seconds']:.0f} s audio, longest ack {fid} {dur:.2f} s, "
              f"{time.perf_counter() - t0:.0f} s{warn}")
    print(f"total {total / 1e6:.1f} MB in {args.wav_dir}")


if __name__ == "__main__":
    main()
