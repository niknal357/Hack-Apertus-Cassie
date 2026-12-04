"""Apertus 70B as a judge, only for what code cannot check, reported SEPARATELY from the deterministic oracle.
The arch-bench showed the model judge is unreliable (marks correct maths wrong, accepts wrong languages), so its
verdicts never change pass/fail; they are a second opinion to read, with the oracle as the yardstick.

    uv run python -m harness_lab judge lab-runs/<run>/results.jsonl [--max 50]

Per answered turn it asks: does the reply answer the caller's question, is every claim supported by the cited
source cards, is it understandable on the phone for a layperson (1-5), is it free of advice the bot must not give.
Writes judge.jsonl and judge_summary.json next to results.jsonl.
"""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path
from typing import Any

PROMPT = """You check one answer of a phone voicebot for Swiss basic health insurance (deductible "Franchise",
co-payment "Selbstbehalt"). The bot may only use the source cards below. Be strict and literal.

CALLER (speech-to-text): {question}

BOT ANSWER (spoken, sentence by sentence):
{answer}

SOURCE CARDS THE BOT CITED:
{sources}

Reply with JSON only:
{{"answers_question": true|false,
  "unsupported_claims": ["claim not covered by the cards", ...],
  "understandable_1to5": 1-5,
  "forbidden_advice": "none" | "medical" | "recommends deductible/model/insurer" | "legal advice",
  "comment": "one short sentence"}}"""


def _turns(rec: dict[str, Any]) -> list[dict[str, Any]]:
    finals, says = {}, {}
    for e in rec["timeline"]:
        ev = e.get("event") or {}
        if e["kind"] == "in" and ev.get("type") == "transcript" and ev.get("kind") == "final":
            finals[ev["turn_id"]] = ev["text"]
        if e["kind"] == "out" and ev.get("type") == "say" and ev.get("layer") != "fast":
            says.setdefault(ev["turn_id"], []).append(ev)
    return [{"turn_id": t, "question": finals[t], "says": says[t]} for t in sorted(says) if t in finals]


def _parse(text: str) -> dict[str, Any] | None:
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


async def judge_file(path: Path, max_turns: int = 60, jobs: int = 4) -> dict[str, Any]:
    from css_deps import GatewayLLM, JsonKnowledgeBase
    kb = JsonKnowledgeBase()
    cards = {c.id: c for c in kb.cards()}
    llm = GatewayLLM()
    lines = path.read_text(encoding="utf-8").splitlines()
    items = []
    for line in lines[1:]:
        rec = json.loads(line)
        for t in _turns(rec):
            items.append((rec["summary"]["scenario"], rec["summary"]["passed"], t))
    items = items[:max_turns]
    sem = asyncio.Semaphore(jobs)
    out: list[dict[str, Any]] = []

    async def one(sid: str, oracle_pass: bool, t: dict[str, Any]) -> None:
        src_ids = sorted({i for s in t["says"] for i in s.get("source_ids", [])})
        sources = "\n".join(f"[{i}] {cards[i].text}" for i in src_ids if i in cards) or "(none)"
        answer = "\n".join(s["text"] for s in t["says"])
        msg = [{"role": "user", "content": PROMPT.format(question=t["question"], answer=answer, sources=sources)}]
        async with sem:
            try:
                r = await llm.chat("deep", msg, temperature=0, max_tokens=400)
                verdict = _parse(r["choices"][0]["message"].get("content") or "")
            except Exception as e:  # noqa: BLE001
                verdict = {"error": f"{type(e).__name__}"}
        out.append({"scenario": sid, "turn_id": t["turn_id"], "oracle_pass": oracle_pass, "judge": verdict})

    await asyncio.gather(*(one(*it) for it in items))
    await llm.aclose()
    ok = [o for o in out if o["judge"] and "error" not in o["judge"]]
    summ = {"judged_turns": len(out), "parsed": len(ok),
            "answers_question": sum(1 for o in ok if o["judge"].get("answers_question") is True),
            "with_unsupported_claims": sum(1 for o in ok if o["judge"].get("unsupported_claims")),
            "forbidden_advice": sum(1 for o in ok if str(o["judge"].get("forbidden_advice", "none")) != "none"),
            "understandable_mean": round(sum(float(o["judge"].get("understandable_1to5") or 0) for o in ok)
                                         / max(1, len(ok)), 2),
            "note": "Model judgement, not part of pass/fail. Read the flagged turns; the oracle is the yardstick."}
    with (path.parent / "judge.jsonl").open("w", encoding="utf-8") as f:
        for o in sorted(out, key=lambda x: (x["scenario"], x["turn_id"])):
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
    (path.parent / "judge_summary.json").write_text(json.dumps(summ, indent=1, ensure_ascii=False), encoding="utf-8")
    return summ
