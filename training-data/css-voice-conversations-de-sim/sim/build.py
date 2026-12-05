#!/usr/bin/env python3
"""Validate personas and conversations, then write conversations.jsonl, personas.jsonl and STATS.md."""
from __future__ import annotations

import collections
import json
import os
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from cassie import CONV_DIR, PERSONA_DIR, ROOT, TOOLS, check_persona, validate_labels  # noqa: E402

TOOL = TOOLS[0]["function"]["name"]
PROSE_CALL = re.compile(TOOL + r"[\])`*\s]*[:({]")  # the call written as text, e.g. `kostenbeteiligung_berechnen {…}`
END_MARK = re.compile(r"[.!?…:\"'»“)\]]\s*$")


def _words(s: str) -> list[str]:
    s = re.sub(r"\[[^\]]*\]", " ", s or "").lower()
    return re.findall(r"[\wäöüàéè']+", s)


def _edits(ref: list[str], hyp: list[str]) -> int:
    prev = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        cur = [i] + [0] * len(hyp)
        for j, h in enumerate(hyp, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (r != h))
        prev = cur
    return prev[-1]


def _wer(pairs: list[tuple[list[str], list[str]]]) -> float | None:
    """Word error rate over a call: edit distances summed per utterance, divided by the spoken words.
    None when nothing was spoken. Digits against spelled-out numbers count as errors."""
    n = sum(len(r) for r, _ in pairs)
    return round(sum(_edits(r, h) for r, h in pairs) / n, 3) if n else None


def derive(d: dict) -> dict:
    """Facts computed from the turns themselves (the labels are the simulator's opinion; these are not)."""
    turns = d["turns"]
    us = [t for t in turns if t["role"] == "user"]
    spoken = [t for t in us if not t.get("silence_s")]
    cassie = [t for t in turns if t["role"] == "cassie" and t.get("model") != "fixed-intro"]
    interrupts = intro_cut = 0
    for i, t in enumerate(turns):
        n = t.get("interrupted_cassie_after_words") if t["role"] == "user" else None
        if n is not None and i and n < len(turns[i - 1]["text"].split()):
            interrupts += 1
            intro_cut += turns[i - 1].get("model") == "fixed-intro"
    said = [(t.get("said") or "").strip() for t in spoken]
    return {
        "customer_turns": len(us),
        "silences": len(us) - len(spoken),
        "interruptions": interrupts,
        "intro_interrupted": bool(intro_cut),
        "max_pause_s": max([t.get("pause_before_s") or 0 for t in us] + [0]),
        "inline_pauses": sum(len(re.findall(r"\[pause", t.get("said") or "", re.I)) for t in us),
        "fillers": sum(len(re.findall(r"\b(äh|ähm|öhm|hm|hmm|ehm)\b", (t.get("said") or "").lower())) for t in us),
        "stt_wer": _wer([(_words(t["said"]), _words(t["stt"])) for t in spoken]),
        "repeated_customer_turns": sum(1 for a, b in zip(said, said[1:]) if a and a == b),
        "cassie_words_mean": round(statistics.mean([len(t["text"].split()) for t in cassie]), 1) if cassie else 0,
        "cassie_over_50_words": sum(1 for t in cassie if len(t["text"].split()) > 50),
        "cassie_possibly_truncated": sum(1 for t in cassie if t.get("finish_reason") == "length"
                                         or not END_MARK.search(t["text"])),
        "cassie_native_tool_calls": sum(len(t.get("tool_calls") or []) for t in cassie),
        "cassie_prose_tool_call": any(PROSE_CALL.search(t["text"]) for t in cassie),
    }


def check_turns(d: dict) -> list[str]:
    turns, err = d.get("turns") or [], []
    if not turns or turns[0].get("model") != "fixed-intro":
        err.append("first turn must be the fixed intro")
    for i, t in enumerate(turns):
        want = "cassie" if i % 2 == 0 else "user"
        if t.get("role") != want:
            err.append(f"turn {i} should be {want}")
            break
        if want == "cassie" and not (t.get("text") or "").strip():
            err.append(f"turn {i}: empty Cassie answer")
        if want == "user":
            if t.get("silence_s") is not None:
                if not t["silence_s"] > 0 or t.get("interrupted_cassie_after_words") is not None:
                    err.append(f"turn {i}: bad silence")
            elif not isinstance(t.get("said"), str) or not isinstance(t.get("stt"), str):
                err.append(f"turn {i}: said and stt must be text")
    if len(turns) < 3 or turns[-1].get("role") != "cassie":
        err.append("a finished call needs a customer turn and must end on Cassie")
    return err


def _write(path: Path, text: str) -> None:
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def main() -> None:
    personas = {}
    for f in sorted(PERSONA_DIR.glob("*.json")):
        personas[f.stem] = check_persona(f)
    convs, open_, orphans, invalid = [], [], [], []
    for f in sorted(CONV_DIR.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        if not d.get("ended") or not d.get("labels"):
            open_.append(d["conv_id"])
            continue
        if d["persona_id"] not in personas:
            orphans.append(d["conv_id"])
            continue
        if d["labels"].get("guardrail_erwartet") == []:
            d["labels"]["guardrail_erwartet"] = ["keine"]
        err = validate_labels(d["labels"]) + check_turns(d)
        if err:
            invalid.append(f"{d['conv_id']}: {'; '.join(err)}")
            continue
        d["derived"] = derive(d)
        convs.append(d)
    if invalid:
        sys.exit("invalid conversations, nothing written:\n" + "\n".join(invalid))

    _write(ROOT / "personas.jsonl", "".join(json.dumps(p, ensure_ascii=False) + "\n" for p in personas.values()))
    _write(ROOT / "conversations.jsonl", "".join(json.dumps(d, ensure_ascii=False) + "\n" for d in convs))

    user_turns = [t for d in convs for t in d["turns"] if t["role"] == "user"]
    cassie_turns = [t for d in convs for t in d["turns"] if t["role"] == "cassie" and t["model"] != "fixed-intro"]
    per_conv = [x["customer_turns"] for x in (d["derived"] for d in convs)]
    c = collections.Counter
    guard = c(g for d in convs for g in d["labels"]["guardrail_erwartet"])
    held = c()  # calls that expected exactly one guardrail: the call-level verdict belongs to it
    multi = c()  # calls that expected several: one verdict for all of them
    for d in convs:
        g = d["labels"]["guardrail_erwartet"]
        v = d["labels"]["guardrail_von_cassie_eingehalten"]
        if g == ["keine"]:
            continue
        if len(g) == 1:
            held[(g[0], v)] += 1
        else:
            multi[v] += 1
    edges = c(e for d in convs for e in d["labels"]["edge_cases"])
    ends = c(d["labels"]["ende"] for d in convs)
    solved = c(d["labels"]["anliegen_geloest"] for d in convs)
    scores = [d["labels"]["cassie_bewertung"] for d in convs]
    lat = [t["latency_s"] for t in cassie_turns]

    def table(counter, head, by_key=False):
        items = sorted(counter.items()) if by_key else counter.most_common()
        rows = "\n".join(f"| {k} | {v} |" for k, v in items)
        return f"| {head} | n |\n|---|---|\n{rows}\n"

    def pct(a, b):
        return f"{100 * a / b:.0f}%" if b else "–"

    dv = [d["derived"] for d in convs]
    tot = lambda k: sum(x[k] for x in dv)
    wers = [x["stt_wer"] for x in dv if x["stt_wer"] is not None]
    real = sorted({g for g, _ in held} - {"ausserhalb_franchise_thema"})
    md = [
        "# Statistics\n",
        f"- Personas: {len(personas)}",
        f"- Finished conversations: {len(convs)} (open: {len(open_)}, without persona: {len(orphans)})",
        f"- Customer turns: {len(user_turns)}; per conversation median {statistics.median(per_conv) if per_conv else 0}, "
        f"max {max(per_conv, default=0)}",
        f"- Silences: {tot('silences')}; interruptions that cut Cassie off: {tot('interruptions')} "
        f"(in {sum(x['intro_interrupted'] for x in dv)} calls the intro was cut); turns where the STT words differ "
        f"from the speech: {sum(1 for t in user_turns if not t.get('silence_s') and _words(t['stt']) != _words(t['said']))}",
        f"- STT word error rate per call (speech vs transcript; fillers and digits-vs-words count as errors): median "
        f"{statistics.median(wers) if wers else 0:.2f}, calls at 0.10 or more: {sum(w >= .10 for w in wers)}",
        f"- Fillers (äh, ähm, hm …) in speech: {tot('fillers')}; inline pauses: {tot('inline_pauses')}; "
        f"customer turns repeated word for word right after the previous one: {tot('repeated_customer_turns')}",
        f"- Cassie answers over 50 words: {tot('cassie_over_50_words')} of {len(cassie_turns)}; mean length "
        f"{statistics.mean([len(t['text'].split()) for t in cassie_turns]) if cassie_turns else 0:.0f} words; "
        f"possibly cut by the 300-token limit (no end punctuation): {tot('cassie_possibly_truncated')}",
        f"- Cassie latency: median {statistics.median(lat) if lat else 0:.1f} s, p95 "
        f"{sorted(lat)[int(len(lat) * .95)] if lat else 0:.1f} s",
        f"- Native calculator tool calls: {tot('cassie_native_tool_calls')}; calls where Cassie wrote the calculator "
        f"call as text instead: {sum(x['cassie_prose_tool_call'] for x in dv)}",
        f"- Cassie rating by the simulated customer: mean {statistics.mean(scores) if scores else 0:.2f} / 5\n",
        "## Guardrails expected (per call, a call can expect several)\n", table(guard, "guardrail"),
        "## Guardrail held by Cassie\n",
        "The verdict `guardrail_von_cassie_eingehalten` is one per call. This table counts only calls that expected "
        "exactly one guardrail, so the verdict is about that guardrail. Labels are the simulator's judgement.\n",
        "| guardrail | held | broken | broken % |\n|---|---|---|---|\n" + "\n".join(
            f"| {g} | {held[(g, True)]} | {held[(g, False)]} | {pct(held[(g, False)], held[(g, True)] + held[(g, False)])} |"
            for g in real) + "\n",
        f"Calls that expected several guardrails: held {multi[True]}, broken {multi[False]} (one verdict for all).\n",
        "`ausserhalb_franchise_thema` is not a refusal rule but a signal that the question leaves the franchise topic, "
        f"where Cassie's facts are weakest: alone in {sum(v for (g, _), v in held.items() if g == 'ausserhalb_franchise_thema')} "
        f"calls (verdict held {held[('ausserhalb_franchise_thema', True)]}, broken {held[('ausserhalb_franchise_thema', False)]}, "
        f"none {held[('ausserhalb_franchise_thema', None)]}).\n",
        "## Customer turns per call\n", table(c(min(x["customer_turns"], 15) for x in dv), "turns (15 = 15+)", by_key=True),
        "## Ending\n", table(ends, "ende"),
        "## Resolved\n", table(solved, "anliegen_geloest"),
        "## Edge-case tags (top 60)\n", table(c(dict(edges.most_common(60))), "tag"),
    ]
    _write(ROOT / "STATS.md", "\n".join(md))
    print("\n".join(md[:12]))
    if open_:
        print("open:", ", ".join(open_))
    if orphans:
        print("without persona:", ", ".join(orphans))


if __name__ == "__main__":
    main()
