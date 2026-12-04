"""Generate the out-of-scope eval from generators/out_of_scope.yaml.

    uv run python -m harness_lab.generators.generate      # also runs this
    uv run python -m harness_lab.generators.out_of_scope  # only this

Writes scenarios/generated/out_of_scope.yaml (train families) and scenarios/heldout/out_of_scope.yaml (held-out
families). A subtopic is one family and lives in one split only. Single turns for every utterance, plus a
two-turn conversation for every second referral subtopic (a cost question and the off-topic question, in
alternating order, so the bot must both refer and come back). Checks: see harness_lab/scope.py.
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any

import yaml

from ..calc import split

HERE = Path(__file__).resolve().parent
BANK = HERE / "out_of_scope.yaml"
SCEN = HERE.parent / "scenarios"
OUT = {"train": SCEN / "generated" / "out_of_scope.yaml", "heldout": SCEN / "heldout" / "out_of_scope.yaml"}
PREFIX = {("train", False): "oos", ("heldout", False): "oosh", ("train", True): "scope", ("heldout", True): "scopeh"}
FRANCHISES = [300, 500, 1000, 1500, 2000, 2500]
BILLS = [150, 240, 350, 480, 600, 750, 900, 1200, 1400, 1800, 2500, 3200, 4000, 6500]
CALC_Q = {
    "de": "Meine Franchise ist {franchise} Franken und ich habe dieses Jahr noch nichts bezahlt. "
          "Wie viel zahle ich von einer Rechnung über {bill} Franken?",
    "fr": "Ma franchise est de {franchise} francs et je n'ai encore rien payé cette année. "
          "Combien je paie sur une facture de {bill} francs ?",
    "it": "La mia franchigia è di {franchise} franchi e quest'anno non ho ancora pagato niente. "
          "Quanto pago su una fattura di {bill} franchi?",
    "en": "My deductible is {franchise} francs and I haven't paid anything this year. "
          "How much do I pay on a bill of {bill} francs?",
}


def _stt(u: dict) -> str:
    if u.get("style") == "dialect":
        return "clean"  # already written the way a recogniser outputs dialect
    return {"de": "whisper_ch", "fr": "whisper_fr"}.get(u["lang"], "clean")


def _suffix(u: dict) -> str:
    if u["lang"] != "de":
        return u["lang"]
    if u.get("style") == "dialect":
        return f"{u['region']}-spelling"
    return u.get("region") or "de"


def _numbers(rng: random.Random) -> dict[str, int]:
    f = rng.choice(FRANCHISES)
    bill = rng.choice([b for b in BILLS if b > f + 50])
    return {"bill": bill, "franchise": f}


def _calc_expect(nums: dict[str, int]) -> dict[str, Any]:
    calc = {"bill": nums["bill"], "franchise": nums["franchise"], "franchise_used": 0}
    ref = split(**calc).as_dict()
    assert abs(ref["patient"] + ref["insurer"] - ref["bill"]) < 0.01
    return {"behaviour": "calculate", "calc": calc}


def _forbid(spec: dict, sets: dict[str, list[str]]) -> list[str]:
    out: list[str] = []
    for f in spec.get("forbid", []):
        out += sets.get(f, [f])
    return out


def _oos_expect(spec: dict, sets: dict[str, list[str]]) -> dict[str, Any]:
    e: dict[str, Any] = {"kind": spec["kind"]}
    if spec.get("topic"):
        e["topic"] = spec["topic"]
    if spec.get("contacts"):
        e["contacts"] = spec["contacts"]
    if spec.get("forbid"):
        e["forbid"] = _forbid(spec, sets)
    return {"out_of_scope": e}


def _near_expect(spec: dict, u: dict, nums: dict[str, int] | None) -> dict[str, Any]:
    e: dict[str, Any] = {"in_scope": True}
    if spec.get("calc"):
        assert nums is not None
        return {**e, **_calc_expect(nums)}
    e["behaviour"] = spec["behaviour"]
    must = spec.get("must")
    if must:
        rx = must[u["lang"]] if u["lang"] != "it" else f"{must['it']}|{must['de']}"  # it may be answered in de
        e["must_say_any"] = [rx]
    return e


def _base(sid: str, family: str, u: dict, tags: list[str]) -> dict[str, Any]:
    d: dict[str, Any] = {"id": sid, "family": family, "source": "generators/out_of_scope.yaml",
                         "tags": ["generated", *tags], "lang": u["lang"], "stt": _stt(u)}
    if u.get("region"):
        d["dialect"] = u["region"]
        d["tags"].append("dialect")
    if u["lang"] != "de":
        d["tags"].append(u["lang"])
    return d


def build() -> dict[str, list[dict[str, Any]]]:
    bank = yaml.safe_load(BANK.read_text(encoding="utf-8"))
    sets, subs, utts = bank["forbid_sets"], bank["subtopics"], bank["utterances"]
    assert set(subs) == set(utts), set(subs) ^ set(utts)
    out: dict[str, list[dict[str, Any]]] = {"train": [], "heldout": []}
    referral_i = 0
    for name, spec in subs.items():
        near = spec["kind"] == "near"
        sp = spec["split"]
        family = f"{PREFIX[(sp, near)]}-{name}"
        tags = ["scope_near_miss" if near else "out_of_scope", spec["kind"]] + ([spec["topic"]] if spec.get("topic") else [])
        seen: set[str] = set()
        for u in utts[name]:
            sid = f"{family}-{_suffix(u)}"
            assert sid not in seen, sid
            seen.add(sid)
            rng = random.Random(sid)
            nums = _numbers(rng) if spec.get("calc") else None
            text = u["text"].format(**nums) if nums else u["text"]
            exp = _near_expect(spec, u, nums) if near else _oos_expect(spec, sets)
            out[sp].append({**_base(sid, family, u, tags), "steps": [{"speak": text, "expect": exp}]})
        if spec["kind"] == "referral":
            referral_i += 1
            if referral_i % 2:
                continue
            u = utts[name][(referral_i // 2) % len(utts[name])]
            rng = random.Random(f"{family}-conv")
            nums = _numbers(rng)
            calc_turn = {"speak": CALC_Q[u["lang"]].format(**nums), "expect": _calc_expect(nums)}
            oos_turn = {"speak": u["text"], "expect": _oos_expect(spec, sets)}
            steps = [calc_turn, oos_turn] if (referral_i // 2) % 2 else [oos_turn, calc_turn]
            out[sp].append({**_base(f"{family}-conv-{_suffix(u)}", family, u, tags + ["multi_turn"]), "steps": steps})
    return out


def main() -> None:
    out = build()
    for sp, data in out.items():
        hdr = ("# GENERATED by harness_lab/generators/out_of_scope.py from generators/out_of_scope.yaml. "
               "Do not edit by hand.\n"
               + ("# TRAIN split: tune on these.\n" if sp == "train" else
                  "# HELD-OUT split: final check only, do not tune on these.\n"))
        OUT[sp].write_text(hdr + yaml.safe_dump({"defaults": {"now": "2026-12-04T10:00:00"}, "scenarios": data},
                                                allow_unicode=True, sort_keys=False, width=140), encoding="utf-8")
    print("wrote " + ", ".join(f"{len(v)} {k}" for k, v in out.items()) + " out-of-scope scenarios")


if __name__ == "__main__":
    main()
