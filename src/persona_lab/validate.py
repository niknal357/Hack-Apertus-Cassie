"""Checks the persona set. Prints only ids and problem types (safe to share).

- every file parses and has the required keys
- matrix block, tracks and mycss_profile equal matrix.json
- every CHF-like number in rubric.must_be_right is in the allowed set
  (computed + profile + constants from the knowledge cards)
- names unique; opening turns not near-duplicates
"""
from __future__ import annotations
import json, re, pathlib, difflib, itertools, sys

HERE = pathlib.Path(__file__).parent
REQ = ["id", "scoring_tracks", "matrix", "who", "insurance", "mycss_profile", "knowledge", "speech",
       "comprehension", "mood", "goals", "opening_turn", "hidden_facts", "conversation_plan", "behaviour", "rubric"]
RUB = ["must_be_right", "must_ask", "must_not", "handover_expected", "adaptation_expected",
       "good_outcome", "pass_rule", "language_expected"]
CONST = {844277277, 41582777777, 64, 93, 103, 104, 5000, 0, 10, 15, 40, 100, 200, 300, 350, 400, 500, 600, 700, 1000, 1500, 2000, 2500, 25, 18, 19, 13, 8, 30,
         31, 2026, 2027, 2022, 144, 143, 145, 24, 7, 12, 1, 2, 3, 4, 5, 6, 9, 11, 50, 70, 2.5}


def nums(x):
    out = set()
    if isinstance(x, bool):
        return out
    if isinstance(x, (int, float)):
        out.add(round(float(x), 2))
    elif isinstance(x, dict):
        for v in x.values():
            out |= nums(v)
    elif isinstance(x, list):
        for v in x:
            out |= nums(v)
    elif isinstance(x, str):
        for m in re.findall(r"\d[\d'’ ]*(?:[.,]\d{1,2})?", x):
            m = m.replace("'", "").replace("’", "").replace(" ", "").replace(",", ".")
            try:
                out.add(round(float(m), 2))
            except ValueError:
                pass
    return out


def main():
    matrix = {r["id"]: r for r in json.loads((HERE / "matrix.json").read_text(encoding="utf-8"))}
    problems, people = [], {}
    for pid, row in matrix.items():
        f = HERE / "personas" / f"{pid}.json"
        try:
            p = json.loads(f.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            problems.append((pid, f"unreadable: {e.__class__.__name__}")); continue
        people[pid] = p
        for k in REQ:
            if k not in p:
                problems.append((pid, f"missing {k}"))
        for k in RUB:
            if k not in p.get("rubric", {}):
                problems.append((pid, f"missing rubric.{k}"))
        if p.get("mycss_profile") != row["mycss_profile"]:
            problems.append((pid, "profile differs from matrix"))
        if sorted(p.get("scoring_tracks", [])) != sorted(row["tracks"]):
            problems.append((pid, "tracks differ"))
        for k in ["archetype", "age", "input_lang", "logged_in", "goal"]:
            if p.get("matrix", {}).get(k) != row[k]:
                problems.append((pid, f"matrix.{k} differs"))
        allowed = CONST | nums(row["computed"]) | nums(row["mycss_profile"] or {})
        for item in p.get("rubric", {}).get("must_be_right", []):
            bad = {n for n in nums(item.get("value", "")) | nums(item.get("claim", "")) if n not in allowed and n > 12}
            if bad:
                problems.append((pid, f"untraced numbers {sorted(bad)}"))
        if not p.get("opening_turn"):
            problems.append((pid, "empty opening"))
        if len(p.get("conversation_plan", [])) < 3:
            problems.append((pid, "plan < 3 beats"))
    names = {}
    for pid, p in people.items():
        n = p.get("who", {}).get("name", "").strip().lower()
        names.setdefault(n, []).append(pid)
    for n, ids in names.items():
        if len(ids) > 1:
            problems.append((",".join(ids), "duplicate name"))
    ops = {pid: p.get("opening_turn", "").lower() for pid, p in people.items()}
    for a, b in itertools.combinations(ops, 2):
        if difflib.SequenceMatcher(None, ops[a], ops[b]).ratio() > 0.75:
            problems.append((f"{a},{b}", "near-duplicate opening"))
    for pid, what in problems:
        print(pid, what)
    print(f"{len(people)} personas read, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
