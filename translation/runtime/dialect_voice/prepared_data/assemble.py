"""Merge translator output into ``<dialect>.json`` (one file per dialect).

Input: a directory with ``<d>.jsonl`` lines ``{"id", "gsw", "confidence"}`` (one per entry of
``sources_de.json``, see README.md). An id without a line keeps its entry from the existing ``<d>.json`` when
the German text is unchanged, so only new or changed sentences need translating. Each line is checked again here: same slots, same numbers
(``dialect_voice.numparse``), nothing missing. Every entry is written with
``needs_native_review: true``; set it to false only after a native speaker approved the line.

    python translation/runtime/dialect_voice/prepared_data/assemble.py <dir-with-jsonl> [dialects...]
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))  # translation/runtime
from dialect_voice import numparse  # noqa: E402

DIALECTS = ("ag", "be", "bs", "gr", "lu", "sg", "vs", "zh")
SAMPLE = {"amount": "1234.50", "year": "2026", "date": "05.12.2026", "text": "Titel"}
_PH = re.compile(r"\{(\w+)\}")


def tidy(text: str) -> str:
    """Spelling fixes applied to every line: articles stay separate words ("dCSS" -> "d CSS"),
    single spaces."""
    text = re.sub(r"(?<![\w'’])d(?=[A-ZÄÖÜ])", "d ", text)
    return re.sub(r"\s+", " ", text).strip()


def check(src: dict, text: str) -> str | None:
    """Why the dialect line is unusable, or None."""
    if Counter(_PH.findall(text)) != Counter(_PH.findall(src["de"])):
        return "slots differ"
    fill = {s["name"]: SAMPLE[s["type"]] for s in src["slots"]}
    if numparse.numbers(src["de"].format(**fill)) != numparse.numbers(text.format(**fill)):
        return "numbers differ"
    return None


def assemble(indir: Path, dialect: str) -> dict:
    sources = json.loads((HERE / "sources_de.json").read_text(encoding="utf-8"))
    out = HERE / f"{dialect}.json"
    old = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    kept = {e["id"]: e for e in old.get("entries", [])}
    rows = {}
    for line in (indir / f"{dialect}.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            rows[r["id"]] = r
    entries = []
    for s in sources:
        r = rows.get(s["id"])
        if r is None:
            k = kept.get(s["id"])
            if k is None or k["de"] != s["de"]:
                raise SystemExit(f"{dialect}: missing {s['id']}")
            r = {"gsw": k["dialect"], "confidence": k.get("confidence", "medium")}
        text = tidy(r["gsw"])
        bad = check(s, text)
        if bad:
            raise SystemExit(f"{dialect}: {s['id']}: {bad}: {text}")
        entries.append({"id": s["id"], "de": s["de"], "dialect": text, "slots": s["slots"], "kind": s["kind"],
                        "source": s["source"], "confidence": r.get("confidence", "medium"),
                        "needs_native_review": True})
    return {"dialect": dialect, "needs_native_review": True,
            "made_by": old.get("made_by", "DeepSeek translators from translation/profiles/<d>.md, 2026-12-04; not native-checked"),
            "entries": entries}


def main() -> None:
    indir = Path(sys.argv[1])
    for d in sys.argv[2:] or DIALECTS:
        data = assemble(indir, d)
        (HERE / f"{d}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
        print(f"{d}: {len(data['entries'])} entries")


if __name__ == "__main__":
    main()
