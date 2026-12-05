"""End to end: test conversations through the prototype's real speech-to-text path, before and after the language layer.

Uses the backend's own code (demo-one/backend/main.py: IncrementalSTT + transcribe with the real speech-to-text
model) and feeds each turn the way the browser does: snapshots of the utterance so far (cut at 1.5 s, 4 s and
10.5 s, standing in for the caller's pauses), then the whole utterance.

  before   main.IncrementalSTT without a language layer: the speech-to-text model picks the language on the first
           snapshot and the rest of the turn is decoded in it (the behaviour of `main` before this change)
  after    with lang_id.Layer and its detector

    LOCAL_STT_MODEL=<folder or repo id> python e2e.py [--detector whisper-base] [--only conv_fr css]

Prints what was transcribed and in which language. Data: see replay.py. Results: results/e2e.json.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")  # this check runs on the CPU
sys.path.insert(0, str(HERE.parents[1] / "demo-one" / "backend"))
import lang_id  # noqa: E402
import main  # noqa: E402
from replay import CUTS, DATA, SR, read_wav  # noqa: E402


def conversations(only: list[str]) -> list[dict]:
    out = []
    el = DATA / "elevenlabs" / "manifest.json"
    if el.exists():
        for c in json.loads(el.read_text(encoding="utf-8")).get("conversations", []):
            out.append(dict(name=c["name"], turns=[dict(true=t["lang"], x=read_wav(el.parent / t["file"])) for t in c["turns"]]))
    for clip, true in (("03_french_frage03", "fr"), ("04_french_frage04", "fr"), ("01_basel_frage01", "de"),
                       ("07_wallis_frage07", "de"), ("05_bern_frage05", "de"), ("09_innerschweiz_frage09", "de")):
        p = DATA / "audio16k" / f"{clip}.npy"
        if p.exists():
            out.append(dict(name=f"css_{clip}", turns=[dict(true=true, x=np.load(p).astype(np.float32))]))
    return [c for c in out if not only or any(o in c["name"] for o in only)]


async def play(conv: dict, layer) -> list[dict]:
    inc = main.IncrementalSTT(main.transcribe, main.STT_POOL, layer)
    rows = []
    for i, t in enumerate(conv["turns"], 1):
        x, t0, langs = t["x"], time.time(), []
        for cut in [c for c in CUTS if c * SR < len(x) - SR // 2] + [None]:
            piece = x if cut is None else x[: int(cut * SR)]
            text, lang = await inc.transcribe(i, piece, snapshot=cut is not None)
            langs.append(lang or "-")
        rep = layer.report() if layer is not None else {}
        rows.append(dict(true=t["true"], lang=lang, looks=langs, text=text, seconds=round(len(x) / SR, 1),
                         stt_s=round(time.time() - t0, 1), prob=rep.get("prob"), settled=rep.get("settled")))
    return rows


async def run(args) -> None:
    main.whisper = main.load_whisper()
    det = lang_id.load(args.detector)
    result = []
    for conv in conversations(args.only):
        print(f"\n=== {conv['name']}")
        both = {}
        for mode in ("before", "after"):
            layer = lang_id.Layer(det, main.LANG_POOL) if mode == "after" else None
            out, sys.stdout = sys.stdout, open(os.devnull, "w")
            try:
                both[mode] = await play(conv, layer)
            finally:
                sys.stdout = out
            for i, r in enumerate(both[mode], 1):
                mark = "ok   " if r["lang"] == r["true"] else "WRONG"
                extra = f" p={r['prob']}{' settled' if r['settled'] else ''}" if mode == "after" else ""
                print(f"  {mode:6} turn {i} [{r['true']}] {mark} -> {r['lang']} (looks {'/'.join(r['looks'])}{extra}, "
                      f"{r['seconds']} s audio, {r['stt_s']} s): {r['text'][:150]}")
        result.append(dict(name=conv["name"], **both))
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "e2e.json").write_text(json.dumps(
        dict(stt=Path(main.LOCAL_STT).name, detector=getattr(det, "name", "stt"), conversations=result), indent=1, ensure_ascii=False),
        encoding="utf-8")
    for mode in ("before", "after"):
        turns = [r for c in result for r in c[mode]]
        print(f"\n{mode}: {sum(r['lang'] == r['true'] for r in turns)} of {len(turns)} turns in the caller's language")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--detector", default=lang_id.DEFAULT)
    ap.add_argument("--only", nargs="*", default=[])
    asyncio.run(run(ap.parse_args()))
