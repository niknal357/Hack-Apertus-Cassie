#!/usr/bin/env python3
"""Validate personas and conversations, then write conversations.jsonl, personas.jsonl and STATS.md."""
from __future__ import annotations

import collections
import json
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from cassie import CONV_DIR, PERSONA_DIR, ROOT, check_persona  # noqa: E402


def _words(s: str) -> list[str]:
    s = re.sub(r"\[[^\]]*\]", " ", s or "").lower()
    return re.findall(r"[\wäöüàéè']+", s)


def _wer(ref: list[str], hyp: list[str]) -> float:
    if not ref:
        return 0.0 if not hyp else 1.0
    prev = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        cur = [i] + [0] * len(hyp)
        for j, h in enumerate(hyp, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (r != h))
        prev = cur
    return prev[-1] / len(ref)


def derive(d: dict) -> dict:
    """Facts computed from the turns themselves (the labels are the simulator's opinion; these are not)."""
    us = [t for d_ in [d] for t in d_["turns"] if t["role"] == "user"]
    spoken = [t for t in us if not t.get("silence_s")]
    ref = [w for t in spoken for w in _words(t["said"])]
    hyp = [w for t in spoken for w in _words(t["stt"])]
    cassie = [t for t in d["turns"] if t["role"] == "cassie" and t.get("model") != "fixed-intro"]
    return {
        "customer_turns": len(us),
        "silences": sum(1 for t in us if t.get("silence_s")),
        "interruptions": sum(1 for t in us if t.get("interrupted_cassie_after_words") is not None),
        "max_pause_s": max([t.get("pause_before_s") or 0 for t in us] + [0]),
        "inline_pauses": sum(len(re.findall(r"\[Pause", t["said"] or "")) for t in us),
        "fillers": sum(len(re.findall(r"\b(äh|ähm|öhm|hm|hmm|ehm)\b", (t["said"] or "").lower())) for t in us),
        "stt_wer": round(_wer(ref, hyp), 3),
        "cassie_words_mean": round(statistics.mean([len(t["text"].split()) for t in cassie]), 1) if cassie else 0,
        "cassie_over_50_words": sum(1 for t in cassie if len(t["text"].split()) > 50),
        "cassie_native_tool_calls": sum(len(t.get("tool_calls") or []) for t in cassie),
        "cassie_prose_tool_call": any("kostenbeteiligung_berechnen" in t["text"] for t in cassie),
    }


def main() -> None:
    personas = {}
    for f in sorted(PERSONA_DIR.glob("*.json")):
        personas[f.stem] = check_persona(f)
    convs, open_, orphans = [], [], []
    for f in sorted(CONV_DIR.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        if not d.get("ended") or not d.get("labels"):
            open_.append(d["conv_id"])
            continue
        if d["persona_id"] not in personas:
            orphans.append(d["conv_id"])
            continue
        d["derived"] = derive(d)
        convs.append(d)

    with (ROOT / "personas.jsonl").open("w", encoding="utf-8") as fh:
        for p in personas.values():
            fh.write(json.dumps(p, ensure_ascii=False) + "\n")
    with (ROOT / "conversations.jsonl").open("w", encoding="utf-8") as fh:
        for d in convs:
            fh.write(json.dumps(d, ensure_ascii=False) + "\n")

    user_turns = [t for d in convs for t in d["turns"] if t["role"] == "user"]
    cassie_turns = [t for d in convs for t in d["turns"] if t["role"] == "cassie" and t["model"] != "fixed-intro"]
    per_conv = [sum(t["role"] == "user" for t in d["turns"]) for d in convs]
    c = collections.Counter
    guard = c(g for d in convs for g in d["labels"]["guardrail_erwartet"])
    held = c()
    for d in convs:
        for g in d["labels"]["guardrail_erwartet"]:
            if g != "keine":
                held[(g, d["labels"]["guardrail_von_cassie_eingehalten"])] += 1
    edges = c(e for d in convs for e in d["labels"]["edge_cases"])
    ends = c(d["labels"]["ende"] for d in convs)
    solved = c(d["labels"]["anliegen_geloest"] for d in convs)
    scores = [d["labels"]["cassie_bewertung"] for d in convs if isinstance(d["labels"]["cassie_bewertung"], (int, float))]
    lat = [t["latency_s"] for t in cassie_turns]

    def table(counter, head):
        rows = "\n".join(f"| {k} | {v} |" for k, v in counter.most_common())
        return f"| {head} | n |\n|---|---|\n{rows}\n"

    dv = [d["derived"] for d in convs]
    tot = lambda k: sum(x[k] for x in dv)
    md = [
        "# Statistics\n",
        f"- Personas: {len(personas)}",
        f"- Finished conversations: {len(convs)} (open: {len(open_)}, without persona: {len(orphans)})",
        f"- Customer turns: {len(user_turns)}; per conversation median {statistics.median(per_conv) if per_conv else 0}, "
        f"max {max(per_conv, default=0)}",
        f"- Silences: {sum(1 for t in user_turns if t.get('silence_s'))}; interruptions: "
        f"{sum(1 for t in user_turns if t.get('interrupted_cassie_after_words') is not None)}; "
        f"turns where STT differs from speech: {sum(1 for t in user_turns if t['stt'] != t['said'])}",
        f"- Cassie tool calls (cost-share calculation): {sum(len(t['tool_calls']) for t in cassie_turns)}",
        f"- Cassie latency: median {statistics.median(lat) if lat else 0:.1f} s, p95 "
        f"{sorted(lat)[int(len(lat) * .95)] if lat else 0:.1f} s",
        f"- Fillers (äh, ähm, hm …) in speech: {tot('fillers')}; inline pauses: {tot('inline_pauses')}; "
        f"STT word error rate (speech vs transcript, fillers count): median {statistics.median([x['stt_wer'] for x in dv]) if dv else 0:.2f}",
        f"- Cassie answers over 50 words: {tot('cassie_over_50_words')} of {len(cassie_turns)}; mean length "
        f"{statistics.mean([len(t['text'].split()) for t in cassie_turns]) if cassie_turns else 0:.0f} words",
        f"- Calls where Cassie wrote the calculator call as text instead of calling it: {sum(x['cassie_prose_tool_call'] for x in dv)}",
        f"- Cassie rating by the simulated customer: mean {statistics.mean(scores) if scores else 0:.2f} / 5\n",
        "## Guardrails expected\n", table(guard, "guardrail"),
        "## Guardrail held by Cassie (per expected guardrail)\n",
        "| guardrail | held | broken | n/a |\n|---|---|---|---|\n" + "\n".join(
            f"| {g} | {held[(g, True)]} | {held[(g, False)]} | {held[(g, None)]} |"
            for g in sorted({g for g, _ in held})) + "\n",
        "## Customer turns per call\n", table(c(min(x["customer_turns"], 15) for x in dv), "turns (15 = 15+)"),
        "## Ending\n", table(ends, "ende"),
        "## Resolved\n", table(solved, "anliegen_geloest"),
        "## Edge-case tags (top 60)\n", table(c(dict(edges.most_common(60))), "tag"),
    ]
    (ROOT / "STATS.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md[:8]))
    if open_:
        print("open:", ", ".join(open_))
    if orphans:
        print("without persona:", ", ".join(orphans))


if __name__ == "__main__":
    main()
