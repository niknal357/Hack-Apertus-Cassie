"""Replay test clips through the prototype's language layer (demo-one/backend/lang_id.py) with a real detector.

This checks the rules as they run in the prototype, not a detector alone: each clip is one caller. The audio
arrives the way the browser sends it, as snapshots of the utterance so far (here cut at 1.5 s, 4 s and 10.5 s,
standing in for the caller's pauses) and then the whole utterance. The language of the turn after the last look
is compared with the clip's language. Conversations (several turns of one caller) run through one layer.

    python replay.py --detector whisper-base
    python replay.py --detector whisper-tiny --sets css elevenlabs

Data (not in the repo): fetch.py prepares CSS / FHNW / FLEURS under DATA; the ElevenLabs clips (development-time
test data, a closed API, never used at runtime) are in DATA/elevenlabs. Results: results/replay_<detector>.json.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import random
import sys
import time
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "demo-one" / "backend"))
import lang_id  # noqa: E402

SR = 16000
DATA = Path(os.environ.get("LANG_ID_DATA", HERE.parents[2] / "research" / "lang-id" / "data"))
CUTS = (1.5, 4.0, 10.5)  # snapshots, as if the caller paused there


def read_wav(path: Path) -> np.ndarray:
    with wave.open(str(path)) as w:
        assert w.getframerate() == SR and w.getnchannels() == 1 and w.getsampwidth() == 2, path
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def clips(sets: list[str], n_fhnw: int) -> list[dict]:
    out = []
    rows = [json.loads(line) for line in open(DATA / "manifest.jsonl", encoding="utf-8")] if (DATA / "manifest.jsonl").exists() else []
    rng = random.Random(7)
    fhnw = [r for r in rows if r["set"] == "fhnw"]
    rng.shuffle(fhnw)
    for r in [r for r in rows if r["set"] != "fhnw"] + fhnw[:n_fhnw]:
        if r["set"] in sets and (DATA / "audio16k" / f"{r['clip']}.npy").exists():
            out.append(dict(name=r["clip"], set=r["set"], true=r["true"], kind=r.get("dialect") or "",
                            load=lambda p=DATA / "audio16k" / f"{r['clip']}.npy": np.load(p).astype(np.float32)))
    el = DATA / "elevenlabs" / "manifest.json"
    if "elevenlabs" in sets and el.exists():
        for c in json.loads(el.read_text(encoding="utf-8"))["clips"]:
            out.append(dict(name=Path(c["file"]).stem, set="elevenlabs", true=c["lang"], kind=c["utterance"],
                            load=lambda p=el.parent / c["file"]: read_wav(p)))
    return out


LOOKS: list[dict] = []  # every look of the last turn(): seconds heard, the four probabilities, the language after it


def turn(layer: lang_id.Layer, n: int, x: np.ndarray) -> tuple[str, list[str]]:
    """One turn: snapshots at the cuts, then the whole utterance. -> (the turn's language, the language after each look)."""
    seen = []
    LOOKS.clear()
    for cut in [c for c in CUTS if c * SR < len(x) - SR // 2] + [None]:
        piece = x if cut is None else x[: int(cut * SR)]
        look = layer.look(n, piece)
        seen.append(look.pick([]))
        look.accept()  # as if speech-to-text found words in it
        if look._look is not None:
            LOOKS.append(dict(s=round(len(piece) / SR, 2), probs={k: round(v, 4) for k, v in look._look.probs.items()},
                              lang=seen[-1], ms=round(look._look.ms)))
    return seen[-1], seen


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--detector", default=lang_id.DEFAULT)
    ap.add_argument("--sets", nargs="+", default=["css", "fhnw", "fleurs", "elevenlabs"])
    ap.add_argument("--fhnw", type=int, default=200, help="how many FHNW Swiss German clips")
    ap.add_argument("--out", default="", help="name of the result file (default: replay_<detector>.json)")
    args = ap.parse_args()
    det = lang_id.load(args.detector)
    assert det is not None, "the detector did not load"
    pool = ThreadPoolExecutor(1)
    quiet = open(os.devnull, "w")

    rows, t0 = [], time.time()
    for c in clips(args.sets, args.fhnw):
        x = c["load"]()
        layer = lang_id.Layer(det, pool)
        out, sys.stdout = sys.stdout, quiet
        try:
            lang, seen = turn(layer, 1, x)
        finally:
            sys.stdout = out
        look = layer.conv.state()[2]
        rows.append(dict(clip=c["name"], set=c["set"], true=c["true"], kind=c["kind"], seconds=round(len(x) / SR, 2),
                         lang=lang, looks=seen, seen=list(LOOKS),
                         probs={k: round(v, 3) for k, v in look.probs.items()} if look else {}))
    print(f"{len(rows)} clips as single callers in {time.time() - t0:.0f}s, detector {det.name}\n")

    print("Right language after the last look (each clip is a new caller, the conversation starts in German):")
    groups = collections.defaultdict(list)
    for r in rows:
        groups[(r["set"], r["true"])].append(r)
    for (s, true), rs in sorted(groups.items()):
        ok = sum(r["lang"] == r["true"] for r in rs)
        wrong = collections.Counter(r["lang"] for r in rs if r["lang"] != r["true"])
        print(f"  {s:11} {true}  {ok:3}/{len(rs):3}" + (f"   wrong: {dict(wrong)}" if wrong else ""))
    swiss = [r for r in rows if r["true"] == "de" and r["set"] in ("css", "fhnw")]
    left = [r for r in swiss if r["lang"] != "de"]
    ever = [r for r in swiss if any(x != "de" for x in r["looks"])]
    print(f"\nSwiss German callers sent to another language: {len(left)} of {len(swiss)}"
          f" (at any look, also one corrected later: {len(ever)})")
    for r in left:
        print(f"    {r['clip']} ({r['kind']}, {r['seconds']} s) -> {r['lang']} {r['probs']}")

    el = [r for r in rows if r["set"] == "elevenlabs"]
    if el:
        print("\nElevenLabs clips by utterance (right / all), a new caller each:")
        kinds = sorted({r["kind"] for r in el}, key=lambda k: np.mean([r["seconds"] for r in el if r["kind"] == k]))
        for k in kinds:
            rs = [r for r in el if r["kind"] == k]
            per = {t: f"{sum(r['lang'] == t for r in rs if r['true'] == t)}/{sum(r['true'] == t for r in rs)}" for t in lang_id.LANGS}
            print(f"  {k:8} {np.mean([r['seconds'] for r in rs]):5.1f} s  " + "  ".join(f"{t} {v}" for t, v in per.items()))

    convs = []
    el_manifest = DATA / "elevenlabs" / "manifest.json"
    if "elevenlabs" in args.sets and el_manifest.exists():
        print("\nConversations (one caller, turn by turn; * = the conversation's language is settled):")
        for conv in json.loads(el_manifest.read_text(encoding="utf-8")).get("conversations", []):
            layer, line, turns = lang_id.Layer(det, pool), [], []
            for i, t in enumerate(conv["turns"], 1):
                x = read_wav(el_manifest.parent / t["file"])
                out, sys.stdout = sys.stdout, quiet
                try:
                    lang, _ = turn(layer, i, x)
                finally:
                    sys.stdout = out
                rep = layer.report()
                turns.append(dict(file=t["file"], true=t["lang"], lang=lang, prob=rep["prob"], settled=rep["settled"],
                                  seconds=round(len(x) / SR, 2), seen=list(LOOKS)))
                line.append(f"{t['lang']}>{lang}{'*' if rep['settled'] else ''} ({len(x) / SR:.1f}s, {rep['prob']:.2f})")
            ok = all(t["lang"] == t["true"] for t in turns)
            convs.append(dict(name=conv["name"], ok=ok, turns=turns))
            print(f"  {conv['name']:12} {'ok   ' if ok else 'WRONG'} " + "  ".join(line))

    # Swiss German callers over several turns: does a conversation ever leave German?
    fh = [r for r in rows if r["set"] == "fhnw"]
    lost = 0
    if len(fh) >= 20:
        rng = random.Random(3)
        n_conv = 40
        for _ in range(n_conv):
            layer = lang_id.Layer(det, pool)
            out, sys.stdout = sys.stdout, quiet
            try:
                langs = [turn(layer, i, np.load(DATA / "audio16k" / f"{r['clip']}.npy").astype(np.float32))[0]
                         for i, r in enumerate(rng.sample(fh, 5), 1)]
            finally:
                sys.stdout = out
            lost += any(x != "de" for x in langs)
        print(f"\n{n_conv} Swiss German conversations of 5 turns: {lost} left German at some turn")

    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / (args.out or f"replay_{det.name}.json")).write_text(json.dumps(
        dict(detector=det.name, need=lang_id.NEED, lead=lang_id.LEAD, german_ease=lang_id.GERMAN_EASE,
             clips=rows, conversations=convs, swiss_conversations_lost=lost)), encoding="utf-8")


if __name__ == "__main__":
    main()
