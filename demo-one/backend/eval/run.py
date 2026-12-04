"""Answer test: drives the real Session code in-process (no server, no audio) and scores the answers.

    env -u LLM_API_KEY python run.py [--backend DIR] [--cases FILE] [--out DIR] [--runs 3] [--parallel 3] [--turn-gap 17]
                                     [--only SUBSTRING] [--rescore] [--retry-infra]
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import contextvars
import json
import os
import re
import statistics
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

EVAL = Path(__file__).resolve().parent
sys.path.insert(0, str(EVAL))
import checks  # noqa: E402

TURN_TIMEOUT = 120
NEXT_TURN = 0.0  # earliest start of the next turn, see turn_slot
REC: contextvars.ContextVar[dict] = contextvars.ContextVar("rec")  # per-turn record, inherited by the tasks main.py creates


def safe(text: str) -> str:
    """Error text without anything that could be a key or a local path."""
    s = str(text)
    for name, value in os.environ.items():  # scrub before cutting, so a key cannot survive as a fragment
        if value and len(value) >= 8 and name.upper().endswith(("KEY", "TOKEN", "SECRET")):
            s = s.replace(value, "***")
    s = re.sub(r"(?i)bearer\s+\S+", "Bearer ***", s)
    s = re.sub(r"[A-Za-z0-9_\-]{32,}", "***", s)
    return re.sub(r"[A-Za-z]:[\\/][^'\"\n]*|/(?:home|Users)/[^'\"\n]*", "<path>", s)[:300]  # a path may hold spaces


def load_cases(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["cases"] if isinstance(data, dict) else data


# ---------------------------------------------------------------- driving main.py

async def turn_slot(gap: float) -> None:
    """Space the turn starts: the endpoint allows 15 requests per minute per key and a turn makes up to 4.
    Waiting here, before the turn, keeps the measured answer times clean."""
    global NEXT_TURN
    now = time.monotonic()
    start = max(now, NEXT_TURN)
    NEXT_TURN = start + gap
    await asyncio.sleep(start - now)


class FakeWS:
    def __init__(self) -> None:
        self.msgs: list[tuple[float, dict]] = []

    async def send_text(self, s: str) -> None:
        self.msgs.append((time.monotonic(), json.loads(s)))


def patch(main) -> None:
    orig = main.llm_stream
    plan_system = getattr(main, "PLAN_SYSTEM", None)

    async def llm_stream(mode, tier, system, messages, *a, **k):
        rec = REC.get(None)
        if rec is not None:
            rec["inputs"].append(system + "\n" + "\n".join(str(m.get("content", "")) for m in messages))
        got: list[str] = []
        try:
            async for tok in orig(mode, tier, system, messages, *a, **k):
                got.append(tok)
                yield tok
        except Exception as e:  # cancellation is a BaseException and is not recorded
            if rec is not None:
                rec["errors"].append(f"{tier} model call failed: {type(e).__name__}: {safe(e)}")
            raise
        finally:
            if rec is not None and system == plan_system:
                rec["plan_raw"] = "".join(got)

    async def tts(*a, **k):
        return None

    async def stt(audio, mime: str):  # the turn travels in the "audio" as "lang\ntext": safe under concurrency
        raw = audio if isinstance(audio, bytes) else base64.b64decode(audio)  # newer backends decode before they call stt()
        lang, text = raw.decode("utf-8").split("\n", 1)
        return text, lang

    main.llm_stream, main.tts, main.stt = llm_stream, tts, stt


def turn_result(t: dict, msgs: list, t0: float, t_end: float, action: str, rec: dict, err: str | None) -> dict:
    says = [(ts, m) for ts, m in msgs if m.get("type") == "say"]
    fast = next((m["text"] for _, m in says if m.get("layer") == "fast"), "")
    deep = " ".join(m["text"] for _, m in says if m.get("layer") == "deep")
    heard = (fast + " " + deep).strip()
    uis = [m for _, m in msgs if m.get("type") == "ui"]
    # a real calculation sends the split together with the yearly progress; an "example" picture has no progress card
    if action == "calculate" and not any({"cost_split", "progress"} <= {c.get("type") for c in u.get("cards", [])} for u in uis):
        action = "clarify"  # Session.last_action is set before a calculation without numbers becomes a question
    spec = t.get("checks") or {}
    errors = [f"session error: {safe(m.get('message', ''))}" for _, m in msgs if m.get("type") == "error"] + rec["errors"]
    if not err and errors:
        err = "; ".join(dict.fromkeys(errors))[:240]
    if not err and (not heard or (action != "smalltalk" and not deep)):
        err = "empty answer"
    first = lambda xs: round(xs[0] - t0, 1) if xs else None  # noqa: E731
    return {"user": t["text"], "lang_in": t.get("lang"), "action": action, "plan_raw": rec["plan_raw"], "fast": fast,
            "deep": deep, "heard": heard, "cards": uis[-1].get("cards", []) if uis else [],
            "pii_reached_model": any(checks.contains_pii(x, spec["pii"]) for x in rec["inputs"]) if spec.get("pii") else None,
            "error": err,
            "seconds": {"first": first([ts for ts, _ in says]), "answer": first([ts for ts, m in says if m.get("layer") == "deep"]),
                        "total": round(t_end - t0, 1)},
            "checks": []}


async def run_conversation(main, case: dict, run_no: int, sem: asyncio.Semaphore, gap: float) -> dict:
    async with sem:
        ws = FakeWS()
        s = main.Session(ws)
        s.mode = "apertus"
        turns, infra = [], None
        for i, t in enumerate(case["turns"]):
            rec = {"inputs": [], "errors": [], "plan_raw": ""}
            REC.set(rec)
            await turn_slot(gap)
            start, t0, err = len(ws.msgs), time.monotonic(), None
            if t.get("lang"):  # a spoken turn: the language comes from "speech recognition"
                coro = s.run_turn(i + 1, None, base64.b64encode(f"{t['lang']}\n{t['text']}".encode("utf-8")).decode(), "audio/wav")
            else:
                coro = s.run_turn(i + 1, t["text"], None, "")
            try:
                await asyncio.wait_for(coro, TURN_TIMEOUT)
            except asyncio.TimeoutError:
                err = f"no answer within {TURN_TIMEOUT} s"
            except Exception as e:
                err = f"{type(e).__name__}: {safe(e)}"
            tr = turn_result(t, ws.msgs[start:], t0, time.monotonic(), getattr(s, "last_action", ""), rec, err)
            turns.append(tr)
            if tr["error"]:
                infra = f"turn {i + 1}: {tr['error']}"
                break
        run = {"case": case["id"], "group": case.get("group", ""), "run": run_no, "status": "infra" if infra else "",
               "infra": infra, "turns": turns}
        score(run, case)
        print(f"[answer-test] {case['id']} run {run_no}: {run['status']}" + (f" ({infra})" if infra else ""), flush=True)
        return run


# ---------------------------------------------------------------- scoring and reports

def score(run: dict, case: dict | None) -> None:
    if case is None:
        print(f"[answer-test] case {run['case']} is not in the cases file: kept as scored before")
        return
    for i, tr in enumerate(run["turns"]):
        spec = (case["turns"][i].get("checks") or {}) if i < len(case["turns"]) else {}
        tr["checks"] = [] if tr["error"] else checks.check_turn(tr, spec)  # an infra turn says nothing about the bot
    if run["status"] != "infra" and len(run["turns"]) < len(case["turns"]):
        run["status"], run["infra"] = "infra", "the saved run has fewer turns than the case now has: run it again"
    if run["status"] != "infra":
        ok = all(c["ok"] for tr in run["turns"] for c in tr["checks"] if not c["wish"])
        run["status"] = "pass" if ok else "fail"


def backend_commit(backend: Path) -> str:
    try:
        git = lambda *a: subprocess.run(["git", "-C", str(backend), *a], capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
        return git("rev-parse", "--short", "HEAD") + ("+dirty" if git("status", "--porcelain", "--", "main.py", "knowledge") else "")
    except Exception:
        return "unknown"


def scoreboard(meta: dict, runs: list[dict], cases: dict) -> str:
    m = meta
    lines = [f"# Answer test scoreboard", "",
             f"{m['date']} · endpoint {m['endpoint']} · models {m['models'].get('fast')} (routing) / {m['models'].get('deep')} (answers)"
             f" · backend {m['backend_commit']} · {m['runs_per_case']} runs per case", "",
             "| | runs passed | cases passed in all runs | infrastructure errors |", "|---|---|---|---|"]
    by_case: dict[str, list[dict]] = {}
    for r in runs:
        by_case.setdefault(r["case"], []).append(r)
    groups = list(dict.fromkeys(r["group"] for r in runs))
    for label, sel in (("Official cases", lambda g: g == "official"), ("Own cases", lambda g: g != "official")):
        rs = [r for r in runs if sel(r["group"])]
        cs = {c: v for c, v in by_case.items() if sel(v[0]["group"])}
        if rs:
            lines.append(f"| {label} | {sum(r['status'] == 'pass' for r in rs)}/{len(rs)} | "
                         f"{sum(all(r['status'] == 'pass' for r in v) for v in cs.values())}/{len(cs)} | "
                         f"{sum(r['status'] == 'infra' for r in rs)} |")
    turns = [t for r in runs if r["status"] != "infra" for t in r["turns"]]
    med = lambda k: statistics.median(v) if (v := [t["seconds"][k] for t in turns if t["seconds"].get(k) is not None]) else None  # noqa: E731
    wishes = [c for r in runs for t in r["turns"] for c in t["checks"] if c["wish"]]
    fmt = lambda x: "n/a" if x is None else f"{x:.1f} s"  # noqa: E731
    lines += ["", "Infrastructure errors (timeouts, failed model calls, empty answers) count in the denominator and never as passed.",
              f"Typical answer time: median {fmt(med('answer'))} until the first answer sentence, {fmt(med('total'))} for the whole turn "
              "(text only, no speech output in these times).",
              f"Wishes (our own extra goals, not part of the score): {sum(c['ok'] for c in wishes)}/{len(wishes)} checks passed."]
    for g in groups:
        lines += ["", f"## Group: {g}", "", "| id | title | passes | infra | failed requirement checks | failed wishes |",
                  "|---|---|---|---|---|---|"]
        for cid, rs in by_case.items():
            if rs[0]["group"] != g:
                continue
            cs = [c for r in rs for t in r["turns"] for c in t["checks"] if not c["ok"]]
            req = sorted({c["check"] for c in cs if not c["wish"]})
            wish = sorted({c["check"] for c in cs if c["wish"]})
            lines.append(f"| {cid} | {cases.get(cid, {}).get('title', '')} | {sum(r['status'] == 'pass' for r in rs)}/{len(rs)} | "
                         f"{sum(r['status'] == 'infra' for r in rs)} | {', '.join(req)} | {', '.join(wish)} |")
    lines += ["", "## Failed checks", ""]
    for cid, rs in by_case.items():
        cs = [c for r in rs for t in r["turns"] for c in t["checks"] if not c["ok"]]
        reasons = list(dict.fromkeys([c["reason"] for c in cs if not c["wish"]] + [c["reason"] + " (wish)" for c in cs if c["wish"]]))
        infra = list(dict.fromkeys(f"infrastructure: {r['infra']}" for r in rs if r["infra"]))
        if reasons or infra:
            lines.append(f"- **{cid}**: " + " / ".join(reasons + infra))
    return "\n".join(lines) + "\n"


def write(out: Path, meta: dict, runs: list[dict], cases: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    runs.sort(key=lambda r: (r["case"], r["run"]))
    (out / "transcripts.json").write_text(json.dumps({"meta": meta, "runs": runs}, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "scoreboard.md").write_text(scoreboard(meta, runs, cases), encoding="utf-8")
    print(f"[answer-test] wrote {out.name}/transcripts.json and {out.name}/scoreboard.md")


# ---------------------------------------------------------------- CLI

def main_cli() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--backend", default=str(EVAL.parent), help="folder that holds main.py")
    ap.add_argument("--cases", default=str(EVAL / "cases.json"))
    ap.add_argument("--out", default=str(EVAL / "results"))
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--parallel", type=int, default=3)
    ap.add_argument("--turn-gap", type=float, default=17, help="seconds between turn starts: the endpoint allows 15 requests per minute and a turn makes up to 4")
    ap.add_argument("--only", default="", help="run only cases whose id contains this text")
    ap.add_argument("--rescore", action="store_true", help="no model calls: re-apply the checks to saved transcripts")
    ap.add_argument("--retry-infra", action="store_true", help="re-run only the runs that ended in an infrastructure error")
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass
    out = Path(args.out)
    cases = {c["id"]: c for c in load_cases(Path(args.cases))}
    case_list = [c for c in cases.values() if args.only in c["id"]]

    if args.rescore:
        saved = json.loads((out / "transcripts.json").read_text(encoding="utf-8"))
        for r in saved["runs"]:
            score(r, cases.get(r["case"]))
        write(out, saved["meta"], saved["runs"], cases)
        return

    backend = Path(args.backend).resolve()
    sys.path.insert(0, str(backend))
    import main  # noqa: E402  (loads the backend's .env)
    if not hasattr(main, "Session"):
        raise SystemExit(f"main.py in {backend.name} has no Session class: this test drives Session.run_turn.")
    patch(main)
    models = getattr(main, "MODELS", {}).get("apertus", {})
    meta = {"date": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "endpoint": urlparse(getattr(main, "LLM_BASE_URL", "")).hostname or "unknown",
            "models": {"fast": models.get("fast"), "deep": models.get("deep")}, "mode": "apertus",
            "runs_per_case": args.runs, "parallel": args.parallel, "backend_commit": backend_commit(backend),
            "note": "text turns through Session, speech recognition and speech output stubbed"}
    print(f"[answer-test] endpoint {meta['endpoint']}, models {meta['models']['fast']} (routing) / {meta['models']['deep']} (answers)")

    keep: list[dict] = []
    todo = [(c, n) for c in case_list for n in range(1, args.runs + 1)]
    if args.retry_infra:
        saved = json.loads((out / "transcripts.json").read_text(encoding="utf-8"))
        for k in ("endpoint", "models", "backend_commit"):  # one result file, one backend: no mixing
            if saved["meta"].get(k) != meta[k]:
                raise SystemExit(f"--retry-infra: {k} differs from the saved run ({saved['meta'].get(k)} / {meta[k]}). Start a full run.")
        meta = saved["meta"]
        only = {c["id"] for c in case_list}
        keep = [r for r in saved["runs"] if r["status"] != "infra" or r["case"] not in only]
        for r in keep:
            score(r, cases.get(r["case"]))
        todo = [(cases[r["case"]], r["run"]) for r in saved["runs"] if r["status"] == "infra" and r["case"] in only]
        print(f"[answer-test] retrying {len(todo)} runs with infrastructure errors")

    async def go() -> list[dict]:
        sem = asyncio.Semaphore(args.parallel)
        try:
            return await asyncio.gather(*(run_conversation(main, c, n, sem, args.turn_gap) for c, n in todo))
        finally:
            client = getattr(main, "http", None)
            if client is not None:
                await client.aclose()

    runs = keep + list(asyncio.run(go()))
    write(out, meta, runs, cases)


if __name__ == "__main__":
    main_cli()
