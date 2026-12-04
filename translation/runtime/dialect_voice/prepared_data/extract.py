"""Extract every speakable Standard German sentence and template from the harness.

Reads ``css_harness/texts.py`` (FIXED, DEADLINE, CALC, CLARIFY, TOPICS, PROFILE, SOURCE_LINE,
EXAMPLE_INTRO, BACK_TO_BILL, RESUME) and splits each text into sentences with the harness's own
``checker.split_sentences``: the harness speaks one sentence per ``Say``, so one entry here is one
spoken sentence. French and English are left out (French callers are not translated).

Writes ``sources_de.json`` next to this file: ``[{id, de, slots, kind, source}]``.
``slots`` lists the ``{name}`` placeholders of a template sentence (amounts, years, a card title).

    python translation/runtime/dialect_voice/prepared_data/extract.py      # from the repo root
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]  # repo root (holds css_harness/)

# slot name -> slot type. The type decides the regex in prepared.py.
SLOT_TYPES = {
    "year": "year", "next": "year", "date": "date", "title": "text",
}
_PH = re.compile(r"\{(\w+)\}")
# a sample value per slot type, used to check that splitting a template gives the same sentences
# as splitting the filled text (so a filled harness sentence always maps to one template sentence)
_SAMPLE = {"amount": "1234.50", "year": "2026", "date": "05.12.2026", "text": "KVG Art. 64, Kostenbeteiligung"}


def slot_type(name: str) -> str:
    return SLOT_TYPES.get(name, "amount")


def _groups(texts) -> list[tuple[str, str, str, str]]:
    """(id prefix, kind, source label, Standard German text) for every German text in texts.py."""
    out = []
    for k, v in texts.FIXED.items():
        out.append((f"fixed.{k}", "fixed", f"texts.FIXED[{k}]", v["de"]))
    for k, v in texts.DEADLINE.items():
        out.append((f"deadline.{k}", "deadline", f"texts.DEADLINE[{k}]", v["de"]))
    for k, v in texts.CALC.items():
        out.append((f"calc.{k}", "calc", f"texts.CALC[{k}]", v["de"]))
    for k, v in texts.CLARIFY.items():
        out.append((f"clarify.{k}", "clarify", f"texts.CLARIFY[{k}]", v["de"]))
    for topic, entries in texts.TOPICS.items():
        for i, (_evidence, by_lang) in enumerate(entries):
            out.append((f"topic.{topic}.{i}", "topic", f"texts.TOPICS[{topic}][{i}]", by_lang["de"]))
    for k, v in texts.PROFILE.items():
        out.append((f"profile.{k}", "profile", f"texts.PROFILE[{k}]", v["de"]))
    out.append(("misc.source_line", "source", "texts.SOURCE_LINE", texts.SOURCE_LINE["de"]))
    out.append(("misc.source_line_dated", "source", "texts.SOURCE_LINE_DATED", texts.SOURCE_LINE_DATED["de"]))
    out.append(("misc.example_intro", "prefix", "texts.EXAMPLE_INTRO", texts.EXAMPLE_INTRO["de"]))
    out.append(("misc.back_to_bill", "resume", "texts.BACK_TO_BILL", texts.BACK_TO_BILL["de"]))
    out.append(("misc.resume", "resume", "texts.RESUME", texts.RESUME["de"]))
    return out


def extract() -> list[dict]:
    sys.path.insert(0, str(ROOT))
    from css_harness import checker, texts  # noqa: E402

    entries = []
    for prefix, kind, source, de in _groups(texts):
        sents = checker.split_sentences(de)
        # splitting the template must equal splitting the filled text
        fill = {n: _SAMPLE[slot_type(n)] for n in _PH.findall(de)}
        filled = checker.split_sentences(de.format(**fill))
        if [s.format(**fill) for s in sents] != filled:
            raise SystemExit(f"{prefix}: template splits differently once filled")
        for i, s in enumerate(sents, 1):
            slots = [{"name": n, "type": slot_type(n)} for n in _PH.findall(s)]
            entries.append({"id": f"{prefix}.{i}", "de": s, "slots": slots,
                            "kind": kind, "source": f"{source}#{i}"})
    ids = [e["id"] for e in entries]
    assert len(ids) == len(set(ids)), "duplicate ids"
    return entries


def main() -> None:
    entries = extract()
    (HERE / "sources_de.json").write_text(json.dumps(entries, ensure_ascii=False, indent=1) + "\n")
    n_t = sum(1 for e in entries if e["slots"])
    print(f"{len(entries)} sentences ({n_t} templates) -> {HERE / 'sources_de.json'}")


if __name__ == "__main__":
    main()
