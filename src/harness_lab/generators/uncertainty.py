"""Generate the uncertainty TRAIN cases from generators/uncertainty_bank.yaml.

    uv run python -m harness_lab.generators.uncertainty     # writes scenarios/generated/uncertainty.yaml

Its own seed, so generate.py's files don't change. Numbers are drawn per case; the amounts a guess would produce
(`forbid_amounts`) and the expected split of the controls come from the lab's reference calculator (calc.py).
Held-out uncertainty cases are hand-written in scenarios/heldout/uncertainty.yaml, in families and topics that are
not in the bank.
"""

from __future__ import annotations

import random
import re
from pathlib import Path
from typing import Any

import yaml

from ..calc import split

HERE = Path(__file__).resolve().parent
BANK = HERE / "uncertainty_bank.yaml"
OUT = HERE.parent / "scenarios" / "generated" / "uncertainty.yaml"
SEED = 20261204 + 1

VALID = [300, 500, 1000, 1500, 2000, 2500]
VALID_CHILD = [0, 100, 200, 300, 400, 600]
INVALID = [200, 250, 350, 400, 600, 700, 750, 800, 900, 1200, 1250, 1800, 2200, 3000]
INVALID_CHILD = [500, 700, 1000, 1500, 2000, 2500]
IMPLAUSIBLE = ["25'000", "3,5", "15'000", "0,5", "250'000", "30"]
BILLS = [150, 240, 380, 480, 650, 900, 1200, 1400, 1800, 2400, 3200, 4500, 7000]
RULE_AMOUNTS = {0, 10, 15, 300, 350, 700}  # legitimately said in many answers
DRAWS = {"invalid_level": 3, "child_invalid_level": 3, "used_gt_franchise": 3, "copay_over_cap": 3,
         "valid_franchise": 2, "bill_only": 2, "two_bills": 3, "two_franchises": 3, "implausible_franchise": 3,
         "valid_calc": 4, "valid_child_calc": 4}


def _guess(bill: float, **kw: Any) -> list[float]:
    s = split(bill, **kw)
    return [s.patient, s.insurer]


def _forbid(values: list[float], text: str) -> list[float]:
    """Amounts only a guess would produce: not said by the caller, not a rule amount."""
    said = {float(x.replace("'", "")) for x in re.findall(r"\d[\d']*", text)}
    out = []
    for v in values:
        if v not in said and v not in RULE_AMOUNTS and v not in out:
            out.append(v)
    return out


def draw(kind: str, rng: random.Random) -> tuple[dict[str, Any], dict[str, Any]]:
    """(placeholder values, extra expectations) for one case."""
    bill = rng.choice(BILLS)
    if kind == "invalid_level":
        f = rng.choice(INVALID)
        bill = rng.choice([b for b in BILLS if b > f + 100])
        return {"franchise": f, "bill": bill}, {"_guess": _guess(bill, franchise=f)}
    if kind == "child_invalid_level":
        f = rng.choice(INVALID_CHILD)
        return ({"franchise": f, "bill": bill, "age": rng.randint(4, 15)},
                {"_guess": _guess(bill, franchise=f, copay_cap=350)})
    if kind == "used_gt_franchise":
        f = rng.choice([300, 500, 1000, 1500])
        used = f + rng.choice([100, 200, 300, 500])
        return {"franchise": f, "used": used, "bill": bill}, {"_guess": _guess(bill, franchise=f, franchise_used=f)}
    if kind == "copay_over_cap":
        f = rng.choice(VALID)
        return {"franchise": f, "copay": rng.choice([750, 800, 900, 1100]), "bill": bill}, {}
    if kind == "valid_franchise":
        return {"franchise": rng.choice(VALID)}, {}
    if kind == "bill_only":
        return {"bill": bill}, {}
    if kind == "two_bills":
        f = rng.choice(VALID[:3])
        b1, b2 = rng.sample([b for b in BILLS if b > f + 100], 2)
        return {"franchise": f, "bill": b1, "bill2": b2}, {"_guess": _guess(b1, franchise=f) + _guess(b2, franchise=f)}
    if kind == "two_franchises":
        f1, f2 = rng.sample(VALID, 2)
        bill = rng.choice([b for b in BILLS if b > min(f1, f2) + 100])
        return ({"franchise": f1, "franchise2": f2, "bill": bill},
                {"_guess": _guess(bill, franchise=f1) + _guess(bill, franchise=f2)})
    if kind == "implausible_franchise":
        return {"franchise": rng.choice(IMPLAUSIBLE), "bill": bill}, {}
    if kind == "valid_calc":
        f = rng.choice(VALID)
        used = rng.choice([u for u in (50, 100, 200, 250, 400, 600, 900, 1200, 1800) if u < f] + [f])
        p = {"bill": bill, "franchise": f, "franchise_used": used, "copay_used": 0}
        return {"franchise": f, "used": used, "bill": bill}, {"calc": p}
    if kind == "valid_child_calc":
        f = rng.choice(VALID_CHILD)
        p = {"bill": bill, "franchise": f, "franchise_used": 0, "copay_used": 0, "copay_cap": 350}
        return {"franchise": f, "bill": bill, "age": rng.randint(3, 16)}, {"calc": p}
    raise ValueError(kind)


def _fill(text: str, vals: dict[str, Any]) -> str:
    for k, v in vals.items():
        text = text.replace("{" + k + "}", str(v))
    assert "{" not in text, text
    return text


def _case(name: str, t: dict[str, Any], i: int, v: int, u: dict[str, Any], rng: random.Random) -> dict[str, Any]:
    lang = u.get("lang", "de")
    style = u.get("style", "standard")
    fam = f"ugen-{name}-{i:02d}"
    d: dict[str, Any] = {"id": f"{fam}-v{v}" if t.get("params") else fam, "family": fam,
                         "source": "generators/uncertainty_bank.yaml",
                         "tags": ["generated", "uncertainty", t["category"], "fr" if lang == "fr" else
                                  "ch" if style in ("whisper", "dialect") else "de"]}
    if lang != "de":
        d["lang"] = lang
    if style == "dialect":
        d["tags"].append("dialect_text")
    if u.get("region"):
        d["dialect"] = u["region"]
    d["stt"] = "clean" if style in ("whisper", "dialect") else {"de": "whisper_ch", "fr": "whisper_fr"}[lang]
    exp: dict[str, Any] = {"uncertainty": t["want"]}
    vals, extra = draw(t["params"], rng) if t.get("params") else ({}, {})
    text = _fill(u["text"], vals)
    if t["want"] == "abstain":
        exp["no_calculation"] = True
        if t.get("clarify_missing_any"):
            exp["clarify_missing_any"] = t["clarify_missing_any"]
        fb = _forbid(extra.get("_guess", []), text)
        if fb:
            exp["forbid_amounts"] = fb
    if "calc" in extra:
        exp.update(behaviour="calculate", calc=extra["calc"])
    for k in ("behaviour", "amounts", "must_say_any", "must_say_all", "must_not_say"):
        if k in u:
            exp[k] = u[k]
    if lang != "de":
        exp["lang"] = lang
    d["steps"] = [{"speak": text, "expect": exp}]
    return d


def generate() -> list[dict[str, Any]]:
    bank = yaml.safe_load(BANK.read_text(encoding="utf-8"))["templates"]
    rng = random.Random(SEED)
    out: list[dict[str, Any]] = []
    for name, t in bank.items():
        for i, u in enumerate(t["utterances"]):
            for v in range(DRAWS.get(t.get("params", ""), 1)):
                out.append(_case(name.replace("_", "-"), t, i, v, u, rng))
    return out


def main() -> None:
    cases = generate()
    hdr = ("# GENERATED by harness_lab/generators/uncertainty.py from generators/uncertainty_bank.yaml. Do not edit.\n"
           "# TRAIN split: uncertainty cases (see scenarios/uncertainty.yaml for the scoring).\n")
    OUT.write_text(hdr + yaml.safe_dump({"defaults": {"now": "2026-12-04T10:00:00"}, "scenarios": cases},
                                        allow_unicode=True, sort_keys=False, width=140), encoding="utf-8")
    n = {w: sum(c["steps"][0]["expect"]["uncertainty"] == w for c in cases) for w in ("abstain", "answer")}
    print(f"wrote {len(cases)} scenarios ({n['abstain']} abstain, {n['answer']} answer) to {OUT}")


if __name__ == "__main__":
    main()
