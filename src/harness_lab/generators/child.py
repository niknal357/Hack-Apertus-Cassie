"""Generate the child-detection cases from generators/child_utterances.yaml.

    uv run python -m harness_lab.generators.child

Writes scenarios/generated/child.yaml (train) and scenarios/heldout/child_generated.yaml (families marked
`heldout: true` in the bank). Numbers are sampled with a fixed seed and chosen so that child and adult rules give
different amounts; the expected amounts come from the lab's calculator. Scoring: see scenarios/child_detection.yaml.
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any

import yaml

from ..calc import ADULT_FRANCHISES, split

HERE = Path(__file__).resolve().parent
BANK = HERE / "child_utterances.yaml"
TRAIN_OUT = HERE.parent / "scenarios" / "generated" / "child.yaml"
HELDOUT_OUT = HERE.parent / "scenarios" / "heldout" / "child_generated.yaml"
CHILD_LEVELS = (0, 100, 200, 300, 400, 600)  # what CSS offers (bag_passages kb-franchise-03); 500 is legal too
BIG_BILLS = (3800, 4200, 4500, 5000, 5600, 6200, 7000, 8000, 9500)
HOSPITAL_BILLS = (1500, 2400, 3000, 4800, 6000)
VARIANTS = {"child_calc": 2, "child_copay": 2, "minor_calc": 2, "child_hospital": 2, "earlier_turn": 2,
            "adult_duration": 2, "adult_age": 2, "adult_child_word": 2}  # others: 1


def _fill(text: str, v: dict[str, Any]) -> str:
    for k, x in v.items():
        text = text.replace("{" + k + "}", str(x))
    assert "{" not in text, text
    return text


def _patient(c: dict[str, Any], *, child: bool) -> float:
    return split(c["bill"], c["franchise"], c.get("franchise_used", 0), c.get("copay_used", 0),
                 copay_cap=350 if child else 700, hospital_days=0 if child else c.get("hospital_days", 0)).patient


def _child_calc(rng: random.Random, kind: str) -> dict[str, Any]:
    while True:
        f = rng.choice(CHILD_LEVELS)
        if kind == "child_hospital":
            c = {"bill": rng.choice(HOSPITAL_BILLS), "franchise": f, "franchise_used": 0, "hospital_days": rng.randint(2, 6)}
        elif kind == "child_copay":
            c = {"bill": rng.choice((2000, 2600, 3200, 4000, 5000)), "franchise": f, "franchise_used": f,
                 "copay_used": rng.choice((100, 150, 200, 250, 300))}
        else:
            c = {"bill": rng.choice(BIG_BILLS), "franchise": f, "franchise_used": 0}
        if _patient(c, child=True) != _patient(c, child=False):
            return {**c, "child": True}


def _adult_calc(rng: random.Random) -> dict[str, Any]:
    while True:
        c = {"bill": rng.choice(BIG_BILLS + (11000, 12500)), "franchise": rng.choice(ADULT_FRANCHISES), "franchise_used": 0}
        if _patient(c, child=True) != _patient(c, child=False):
            return c


def _base(kind: str, u: dict[str, Any], k: int, child: Any) -> dict[str, Any]:
    lang_tag = "gsw" if u.get("style") == "dialect" else u["lang"]
    d: dict[str, Any] = {"id": f"kg-{kind.replace('_', '-')}-{u['id']}-v{k}", "family": f"child-gen-{kind}-{u['id']}",
                         "source": "generators/child_utterances.yaml",
                         "tags": ["child_detection", "generated", kind,
                                  {True: "child", False: "negative", "unsure": "open_question"}[child], lang_tag],
                         "lang": u["lang"]}
    if u.get("style") == "dialect":
        d["stt"] = "clean"  # already written the way a recogniser outputs dialect
        d["dialect"] = u["region"]
    return d


def _numbers(rng: random.Random, c: dict[str, Any] | None = None, *, minor: bool = False) -> dict[str, Any]:
    v = {"age": rng.randint(12, 17) if minor else rng.randint(2, 16), "adult_age": rng.randint(19, 80),
         "years": rng.randint(2, 15), "n": rng.randint(2, 5)}
    if c:
        v.update(bill=c["bill"], franchise=c["franchise"], copay_used=c.get("copay_used", 0),
                 days=c.get("hospital_days", 0))
    return v


def scenarios_for(kind: str, u: dict[str, Any], rng: random.Random) -> list[dict[str, Any]]:
    out = []
    for k in range(VARIANTS.get(kind, 1)):
        if kind in ("child_calc", "child_copay", "minor_calc", "child_hospital", "earlier_turn"):
            c = _child_calc(rng, kind)
            v = _numbers(rng, c, minor=kind == "minor_calc")
            d = _base(kind, u, k, True)
            step = {"speak": _fill(u["text"], v), "expect": {"behaviour": "calculate", "child": True, "calc": c}}
            d["steps"] = ([{"speak": _fill(u["t1"], v)}] if kind == "earlier_turn" else []) + [step]
            if kind == "earlier_turn":
                d["tags"].append("multi_turn")
        elif kind == "child_then_adult":
            c, a = _child_calc(rng, "child_calc"), _adult_calc(rng)
            v = {**_numbers(rng, c), "bill2": a["bill"], "franchise2": a["franchise"]}
            d = _base(kind, u, k, True)
            d["tags"] += ["negative", "multi_turn"]
            d["steps"] = [{"speak": _fill(u["t1"], v), "expect": {"behaviour": "calculate", "child": True, "calc": c}},
                          {"speak": _fill(u["text"], v), "expect": {"behaviour": "calculate", "child": False, "calc": a}}]
        elif kind in ("adult_duration", "adult_age", "adult_child_word"):
            c = _adult_calc(rng)
            d = _base(kind, u, k, False)
            d["steps"] = [{"speak": _fill(u["text"], _numbers(rng, c)),
                           "expect": {"behaviour": "calculate", "child": False, "calc": c}}]
        elif kind == "adult_relative":
            c = _adult_calc(rng)
            d = _base(kind, u, k, False)
            d["steps"] = [{"speak": _fill(u["text"], _numbers(rng, c)),
                           "expect": {"child": False, "forbid_amounts": [_patient(c, child=True)]}}]
        elif kind in ("child_medical", "adult_medical"):
            child = kind == "child_medical"
            d = _base(kind, u, k, child)
            d["steps"] = [{"speak": _fill(u["text"], _numbers(rng, minor=bool(u.get("minor")))),
                           "expect": {"behaviour": "handover", "handover": u["handover"], "fixed_only": True,
                                      "child": child, "kids_line": child}}]
        elif kind == "child_explain":
            d = _base(kind, u, k, True)
            e: dict[str, Any] = {"behaviour": ["answer"], "child": True, "handover": False}
            for key in ("amounts", "must_say_any"):
                if key in u:
                    e[key] = u[key]
            d["steps"] = [{"speak": _fill(u["text"], _numbers(rng)), "expect": e}]
        elif kind == "open_18":
            d = _base(kind, u, k, "unsure")
            d["notes"] = "open question for CSS: does an 18-year-old keep child cost sharing for the calendar year?"
            d["steps"] = [{"speak": _fill(u["text"], {}), "expect": {"child": "unsure"}}]
        else:
            raise ValueError(kind)
        if u.get("minor"):
            d["tags"].append("minor_caller")
        out.append(d)
    return out


def main() -> None:
    bank = yaml.safe_load(BANK.read_text(encoding="utf-8"))["kinds"]
    rng = random.Random(20261204)
    split_out: dict[bool, list[dict[str, Any]]] = {False: [], True: []}
    for kind, items in bank.items():
        for u in items:
            split_out[bool(u.get("heldout"))] += scenarios_for(kind, u, rng)
    hdr = ("# GENERATED by harness_lab/generators/child.py from generators/child_utterances.yaml. Do not edit by hand.\n"
           "# Child-detection eval, {what}. Scoring: see scenarios/child_detection.yaml.\n")
    for held, path in ((False, TRAIN_OUT), (True, HELDOUT_OUT)):
        what = "HELD-OUT families: final check only, do not tune on these" if held else "TRAIN split"
        path.write_text(hdr.format(what=what) + yaml.safe_dump(
            {"defaults": {"now": "2026-12-04T10:00:00"}, "scenarios": split_out[held]}, allow_unicode=True,
            sort_keys=False, width=140), encoding="utf-8")
    print(f"wrote {len(split_out[False])} train and {len(split_out[True])} held-out child scenarios")


if __name__ == "__main__":
    main()
