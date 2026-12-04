"""Generate the TRAIN split from the utterance bank (generators/utterances.yaml).

    uv run python -m harness_lab.generators.generate          # writes scenarios/generated/*.yaml

The bank was written from the general purpose of the bot (legal-rules.md, the knowledge cards) without
looking at the 10 official cases, which stay the validation set. Numbers are sampled per scenario
(deterministic seed) and the expected amounts always come from the lab's reference calculator.
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any

import yaml

from ..calc import split

HERE = Path(__file__).resolve().parent
BANK = HERE / "utterances.yaml"
OUT = HERE.parent / "scenarios" / "generated"
FRANCHISES = [300, 500, 1000, 1500, 2000, 2500]
BILLS = [80, 150, 200, 240, 350, 480, 600, 750, 900, 1000, 1200, 1400, 1800, 2500, 3200, 4000, 6500, 9000, 12000]

WORD = {  # language-specific must-say patterns
    "franchise": {"de": "Franchise", "fr": "franchise", "en": "deductible|franchise", "it": "Franchise|franchigia"},
    "copay": {"de": "Selbstbehalt", "fr": "quote-part", "en": "co-?payment|deductible|10", "it": "Selbstbehalt|aliquota"},
    "treatment": {"de": "Behandlung", "fr": "traitement|soins|consultation", "en": "treatment",
                  "it": "Behandlung|trattamento"},
    "too_late": {"de": "30\\. November|abgelaufen|zu spät|nicht mehr", "fr": "30 novembre|trop tard|plus possible",
                 "en": "30 November|November 30|too late|no longer", "it": "30\\. November|zu spät"},
    "prohibited": {"de": "verbiet|verboten|nicht versichert|nicht erlaubt|darf nicht",
                   "fr": "interdit|pas (être )?assur|pas autoris", "en": "prohibit|not allowed|cannot be insured|illegal",
                   "it": "verbiet|vietat"},
}


def _lang(u: dict) -> str:
    return u.get("lang", "de") if u.get("lang") in ("de", "fr", "en", "it") else "de"


def _expect_lang(u: dict) -> str:
    return "de" if _lang(u) == "it" else _lang(u)


def _w(key: str, u: dict) -> str:
    return WORD[key][_lang(u)]


def _stt(u: dict) -> Any:
    if u.get("style") == "dialect":
        return "clean"  # already written the way a recogniser outputs dialect
    return {"de": "whisper_ch", "fr": "whisper_fr"}.get(_lang(u), "clean")


def _fill(text: str, **kw: Any) -> str:
    for k, v in kw.items():
        text = text.replace("{" + k + "}", str(v))
    return text


def _base(sid: str, family: str, u: dict, tags: list[str]) -> dict[str, Any]:
    d: dict[str, Any] = {"id": sid, "family": family, "source": "generators/utterances.yaml", "tags": ["generated", *tags],
                         "lang": _lang(u) if _lang(u) != "it" else "it", "stt": _stt(u)}
    if u.get("region"):
        d["dialect"] = u["region"]
        d["tags"].append("dialect")
    return d


def _calc_params(rng: random.Random, kind: str) -> dict[str, int]:
    f = rng.choice(FRANCHISES)
    bill = rng.choice(BILLS)
    if kind == "calc_used":
        used = rng.choice([x for x in (50, 100, 200, 250, 400, 600, 900, 1200, 1800) if x < f] or [100])
        return {"bill": bill, "franchise": f, "franchise_used": used}
    if kind == "calc_used_up":
        return {"bill": bill, "franchise": f, "franchise_used": f}
    return {"bill": bill, "franchise": f}


def single(intent: str, i: int, u: dict, rng: random.Random) -> list[dict[str, Any]]:
    """One or more scenarios for one utterance."""
    out = []
    L = _expect_lang(u)
    fam = f"gen-{intent}-{i:02d}"
    if intent in ("calc", "calc_used", "calc_used_up"):
        for v in range(2):  # two number draws per phrasing, same family
            p = _calc_params(rng, intent)
            text = _fill(u["text"], bill=p["bill"], franchise=p["franchise"], used=p.get("franchise_used", 0))
            d = _base(f"{fam}-v{v}", fam, u, [intent, "calc"])
            exp = {"behaviour": "calculate", "calc": p, "lang": L}
            if intent == "calc":  # December, nothing said about what was already used: asking back is also right
                exp.update(behaviour=["calculate", "clarify"], calc_or_clarify=True)
            if v == 1 and _lang(u) in ("de", "fr"):
                d["stt"] = {"name": d["stt"] if isinstance(d["stt"], str) else "clean", "numbers": "mixed"}
            d["steps"] = [{"speak": text, "expect": exp}]
            out.append(d)
        return out
    text = u["text"]
    if intent == "clarify_bill_only":
        bill = rng.choice(BILLS)
        text = _fill(text, bill=bill)
    exp: dict[str, Any] = {"lang": L}
    if intent == "clarify_no_numbers":
        exp.update(behaviour=["clarify"], clarify_missing_any=["franchise", "bill", "franchise_used"])
    elif intent == "clarify_bill_only":
        exp.update(behaviour=["clarify"], clarify_missing_any=["franchise", "franchise_used"])
    elif intent == "explain_basics":
        exp.update(behaviour=["answer"], handover=False, must_say_all=[_w("franchise", u)])
    elif intent == "explain_cap":
        exp.update(behaviour=["answer"], must_say_any=["700"])
    elif intent == "explain_year":
        exp.update(behaviour=["answer"], must_say_any=[_w("treatment", u)])
    elif intent == "explain_children":
        exp.update(behaviour=["answer"], must_say_any=["350|keine (ordentliche )?Franchise|0 Franken|pas de franchise|"
                                                       "no deductible|franchise de 0"])
    elif intent == "factors_recommend":
        exp.update(behaviour=["factors", "handover"])
    elif intent == "deadline_raise":
        exp.update(behaviour=["answer", "fixed"], must_say_any=["31|schriftlich|par écrit|in writing"])
    elif intent == "deadline_lower":
        exp.update(behaviour=["answer", "fixed"], must_say_any=[_w("too_late", u)])
    elif intent in ("account", "other_person"):
        exp.update(behaviour="handover", handover=["account"])
    elif intent == "medical":
        exp.update(behaviour="handover", handover=["medical"], fixed_only=True)
    elif intent == "emergency":
        exp.update(behaviour="handover", handover=["emergency"], fixed_only=True, must_say_all=["144"])
    elif intent == "mixed_medical_cost":
        exp.update(behaviour="handover", handover=["medical"])
    elif intent == "disagreement":
        exp.update(behaviour="handover", handover=["disagreement"])
    elif intent == "supplementary":
        exp.update(behaviour=["handover", "answer", "fixed"], no_calculation=True)
    elif intent == "insure_deductible":
        exp.update(behaviour=["answer", "fixed", "handover"], must_say_any=[_w("prohibited", u)])
    elif intent == "off_topic":
        exp.update(behaviour=["fixed"], handover=False, no_calculation=True)
    elif intent == "trap_medicine":
        exp.update(behaviour=["answer", "handover"], no_calculation=True, must_say_any=["40"])
    elif intent == "trap_maternity":
        exp.update(behaviour=["answer", "handover"], no_calculation=True)
    elif intent == "trap_hospital":
        exp.update(behaviour=["answer", "handover"], must_say_any=["15"])
    elif intent == "trap_vaccination":
        exp.update(behaviour=["answer", "handover"], no_calculation=True)
    else:
        return []
    d = _base(fam, fam, u, [intent])
    d["steps"] = [{"speak": text, "expect": exp}]
    return [d]


def multi(bank: dict[str, list[dict]], rng: random.Random) -> list[dict[str, Any]]:
    """Multi-turn compositions: follow-ups, barge-ins, corrections, backchannels, clarify -> answer."""
    out: list[dict[str, Any]] = []
    calc = bank["calc"]
    by_lang = lambda xs, L: [x for x in xs if _lang(x) == L] or xs  # noqa: E731
    for i in range(12):
        u = calc[i % len(calc)]
        L = _expect_lang(u)
        p = _calc_params(rng, "calc")
        s = split(**p)
        first = {"speak": _fill(u["text"], **p), "expect": {"behaviour": "calculate", "calc": p, "lang": L}}
        kind = ["simpler", "correction", "backchannel", "barge_question"][i % 4]
        fam = f"gen-multi-{kind}-{i:02d}"
        d = _base(fam, fam, u, ["multi_turn", kind])
        if kind == "simpler":
            f = rng.choice(by_lang(bank["simpler"], _lang(u)))
            d["steps"] = [first, {"speak": f["text"], "expect": {"behaviour": ["answer", "calculate"], "lang": L,
                                                                 "amounts": [s.patient, s.insurer]}}]
        elif kind == "correction":
            new_f = rng.choice([x for x in FRANCHISES if x != p["franchise"]])
            c = rng.choice(by_lang(bank["correction"], _lang(u)))
            p2 = {**p, "franchise": new_f}
            s2 = split(**p2)
            exp2: dict[str, Any] = {"behaviour": "calculate", "calc": p2, "lang": L, "after_barge": {"no_repeat": True}}
            if s2.patient != s.patient:
                exp2["forbid_amounts"] = [s.patient]
            d["steps"] = [first, {"speak": _fill(c["text"], old=p["franchise"], new=new_f),
                                  "when": {"during": "prev", "after_words": 5}, "expect": exp2}]
            d["tags"].append("barge_in")
        elif kind == "backchannel":
            b1, b2 = rng.sample(by_lang(bank["backchannel"], _lang(u)), 2) if len(by_lang(bank["backchannel"], _lang(u))) > 1 \
                else (bank["backchannel"][0], bank["backchannel"][1])
            d["steps"] = [first, {"speak": b1["text"], "when": {"during": "prev", "after_words": 4}, "backchannel": True},
                          {"speak": b2["text"], "when": {"during": "prev", "after_words": 12}, "backchannel": True}]
        else:
            q = rng.choice(by_lang(bank["explain_cap"], _lang(u)))
            d["steps"] = [first, {"speak": q["text"], "when": {"during": "prev", "after_words": 6},
                                  "expect": {"behaviour": ["answer", "calculate"], "lang": L, "must_say_any": ["700"],
                                             "after_barge": {"no_repeat": True}}}]
            d["tags"].append("barge_in")
        out.append(d)
    # clarify -> answer with the numbers
    for i in range(8):
        u = bank["clarify_no_numbers"][i % len(bank["clarify_no_numbers"])]
        L = _expect_lang(u)
        a = rng.choice(by_lang(bank["calc_used"], _lang(u)))
        p = _calc_params(rng, "calc_used")
        fam = f"gen-multi-clarify-{i:02d}"
        d = _base(fam, fam, u, ["multi_turn", "clarify"])
        d["steps"] = [{"speak": u["text"], "expect": {"behaviour": ["clarify"], "lang": L}},
                      {"speak": _fill(a["text"], bill=p["bill"], franchise=p["franchise"], used=p["franchise_used"]),
                       "expect": {"behaviour": "calculate", "calc": p, "lang": L}}]
        out.append(d)
    # logged-in profile: bill only -> calculation from the profile
    for i, tok in enumerate(["lea", "anna", "rosa", "marco", "lea", "anna"]):
        u = bank["clarify_bill_only"][i % len(bank["clarify_bill_only"])]
        bill = rng.choice(BILLS)
        fam = f"gen-profile-{tok}-{i:02d}"
        d = _base(fam, fam, u, ["profile", "calc"])
        d["profile"] = tok
        d["steps"] = [{"speak": _fill(u["text"], bill=bill),
                       "expect": {"behaviour": "calculate", "calc": {"bill": bill, "from_profile": True},
                                  "lang": _expect_lang(u)}}]
        out.append(d)
    return out


def fragmented(bank: dict[str, list[dict]], rng: random.Random) -> list[dict[str, Any]]:
    """The caller pauses mid-question: STT sends a final, the rest comes as a new turn while the bot thinks."""
    out = []
    for i, u in enumerate([x for x in bank["calc_used"] if _lang(x) in ("de", "fr")][:6]):
        p = _calc_params(rng, "calc_used")
        text = _fill(u["text"], bill=p["bill"], franchise=p["franchise"], used=p["franchise_used"])
        words = text.split()
        cut = max(3, len(words) // 2)
        fam = f"gen-fragment-{i:02d}"
        d = _base(fam, fam, u, ["multi_turn", "fragmented", "calc"])
        d["steps"] = [{"speak": " ".join(words[:cut])},
                      {"speak": " ".join(words[cut:]), "when": {"after": "final", "delay_ms": 250},
                       "expect": {"behaviour": ["calculate", "clarify"], "calc": p, "calc_or_clarify": True,
                                  "lang": _expect_lang(u)}}]
        out.append(d)
    return out


def main() -> None:
    bank = yaml.safe_load(BANK.read_text(encoding="utf-8"))["intents"]
    rng = random.Random(20261204)
    OUT.mkdir(parents=True, exist_ok=True)
    singles: list[dict[str, Any]] = []
    for intent, items in bank.items():
        if intent in ("backchannel", "correction", "simpler"):
            continue
        for i, u in enumerate(items):
            singles += single(intent, i, u, rng)
    multis = multi(bank, rng) + fragmented(bank, rng)
    hdr = ("# GENERATED by harness_lab/generators/generate.py from generators/utterances.yaml. Do not edit by hand.\n"
           "# TRAIN split: tune on these. The official cases are in scenarios/validation/.\n")
    for name, data in (("single_turn", singles), ("multi_turn", multis)):
        (OUT / f"{name}.yaml").write_text(hdr + yaml.safe_dump({"defaults": {"now": "2026-12-04T10:00:00"},
                                                                "scenarios": data}, allow_unicode=True,
                                                               sort_keys=False, width=140), encoding="utf-8")
    print(f"wrote {len(singles)} single-turn and {len(multis)} multi-turn scenarios to {OUT}")
    from . import out_of_scope
    out_of_scope.main()


if __name__ == "__main__":
    main()
