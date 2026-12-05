"""Try other thresholds on the looks replay.py saved, without running a model again.

replay.py stores, for every clip, the detector's scores at each look (results/replay_<...>.json, "seen"). This
replays those scores through lang_id.Conversation with other values for the bar a look needs before the
conversation's language is settled (lang_id.NEED[False]) and prints, per setting:

  swiss     Swiss German callers (CSS + FHNW) sent to another language at any look / after the last look
  fr it en  callers of that language (FLEURS + ElevenLabs) in the right language after the last look
  3-10 s    the same, for clips of 3 to 10 s only (the early look decides alone there)

    python sweep.py results/replay_whisper-base_all.json
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "demo-one" / "backend"))
import lang_id  # noqa: E402


def play(clip: dict) -> list[str]:
    """The language after each look of one clip as a new caller."""
    c = lang_id.Conversation()
    c.begin(1)
    return [c.decide(1, look["s"], look["probs"], "saved") for look in clip["seen"]]


def main() -> None:
    clips = [c for c in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["clips"] if c.get("seen")]
    swiss = [c for c in clips if c["true"] == "de" and c["set"] in ("css", "fhnw")]
    other = {k: [c for c in clips if c["true"] == k and c["set"] in ("fleurs", "elevenlabs", "css")] for k in ("fr", "it", "en")}
    mid = {k: [c for c in v if 3 <= c["seconds"] < 10] for k, v in other.items()}
    print(f"{len(swiss)} Swiss German clips; " + ", ".join(f"{len(v)} {k} ({len(mid[k])} of 3-10 s)" for k, v in other.items()))
    print(f"{'short':>5} {'early':>5} {'ten':>5} {'lead':>5} | swiss any/last |" + "".join(f" {k:>9}" for k in other) + " | 3-10 s:" + "".join(f" {k:>7}" for k in other))
    keep = dict(lang_id.NEED[False]), lang_id.LEAD
    for short, early, ten, lead in itertools.product((0.90, 0.95), (0.70, 0.75, 0.80, 0.85, 0.90), (0.60, 0.70), (0.20, 0.40)):
        lang_id.NEED[False].update(short=short, early=early, ten=ten)
        lang_id.LEAD = lead
        runs = [play(c) for c in swiss]
        row = f"{short:5.2f} {early:5.2f} {ten:5.2f} {lead:5.2f} | {sum(any(x != 'de' for x in r) for r in runs):5} /{sum(r[-1] != 'de' for r in runs):3}     |"
        row += "".join(f" {sum(play(c)[-1] == k for c in v):4}/{len(v):<4}" for k, v in other.items()) + " |        "
        row += "".join(f" {sum(play(c)[-1] == k for c in v):3}/{len(v):<3}" for k, v in mid.items())
        print(row + ("   <- now" if (dict(short=short, early=early, ten=ten), lead) == keep else ""))
    lang_id.NEED[False].update(keep[0])
    lang_id.LEAD = keep[1]


if __name__ == "__main__":
    main()
