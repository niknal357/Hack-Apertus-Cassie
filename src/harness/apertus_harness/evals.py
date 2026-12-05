"""Paired evaluation: A = naive RAG, B = plain tool loop, C = full harness. Same model, corpus, ceilings.

Case file (JSONL): {"id", "question", "lang"?, "expect": {"status": "answered"|"insufficient_evidence",
                    "any": ["phrase", ...], "all": [...], "sources": ["chunk-id", ...]?}, "group"?}
Scoring is deterministic: status must match; for answered cases the answer must contain every `all`
phrase and at least one `any` phrase (case/diacritic-insensitive, number formats normalised).
Unsupported-claim rate = answered results whose evidence check failed.
"""

from __future__ import annotations

import json
import math
import re
import random
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any

from . import evidence, lang
from .client import Budget, BudgetExceeded, ProviderError
from .loop import LANG_NAMES, Agent, Config, RunResult
from .tools import RunContext, default_registry
from .trace import Trace


def _norm(s: str) -> str:
    return " ".join(lang.fold(w) for w in s.replace("’", "'").split())


def _has_phrase(answer: str, phrase: str) -> bool:
    """Whole-word / whole-number match. Numbers compare canonically (180'097 == 180097 == 180 097)."""
    if re.fullmatch(r"[-−+]?[\d\s'’.,]+%?", phrase.strip()):
        want = [c for _, c in evidence.numbers(phrase)]
        if not want:
            return False
        val = lambda c: float(c.rstrip("%"))
        pct = want[0].endswith("%")  # an expected percentage must be written as one
        return any(abs(val(c) - val(want[0])) < 1e-9 and (not pct or c.endswith("%"))
                   for _, c in evidence.numbers(answer))
    return re.search(r"(?<!\w)" + re.escape(_norm(phrase)) + r"(?!\w)", _norm(answer)) is not None


def score(case: dict, res: RunResult) -> bool:
    exp = case["expect"]
    want = exp.get("status", "answered")
    if want == "insufficient_evidence" and res.status == "unverified":
        return True  # withheld: nothing was asserted as fact, which is the right outcome here
    if res.status != want:
        return False
    if res.status != "answered":
        return True
    if any(not _has_phrase(res.answer, p) for p in exp.get("all", [])):
        return False
    if exp.get("any") and not any(_has_phrase(res.answer, p) for p in exp["any"]):
        return False
    want_src = exp.get("sources")
    # "doc#3" must match exactly; a bare "doc" matches any chunk of that document
    if want_src and not any(c.get("source_id") in want_src
                            or str(c.get("source_id", "")).split("#")[0] in {w for w in want_src if "#" not in w}
                            for c in res.citations):
        return False
    return True


def naive_rag(client, corpus, question: str, k: int = 4, trace_dir: str | None = "runs",
              user_lang: str | None = None) -> RunResult:
    """Arm A: retrieve top-k once, one answer call, no tools. Citations requested in JSON for comparability."""
    budget, tr, ctx = Budget(), Trace(trace_dir), RunContext(corpus=corpus)
    ul = user_lang or lang.guess(question)
    hits = corpus.search(question, k)
    for h in hits:
        ctx.deliver(h.id, h.text)
    docs = "\n\n".join(f"[{h.id}] {h.title}\n{h.text}" for h in hits)
    prompt = (f"Answer the question in {LANG_NAMES.get(ul or '', 'the user language')} using only these documents.\n\n"
              f"{docs}\n\nQuestion: {question}\n\nReply with JSON: {{\"answer\": \"...\", \"citations\": "
              f"[{{\"source_id\": \"...\", \"quote\": \"verbatim text\"}}], \"status\": \"answered\" or "
              f"\"insufficient_evidence\"}}")
    tr.log("start", question=question, model=client.model, mode="naive_rag")
    try:
        r = client.chat([{"role": "user", "content": prompt}], budget, max_tokens=700)
    except BudgetExceeded as e:
        tr.log("budget", message=str(e))
        return RunResult("budget_exhausted", requests=budget.requests, trace_path=str(tr.path))
    except ProviderError as e:
        tr.log("provider_error", message=str(e))
        return RunResult("provider_error", requests=budget.requests, trace_path=str(tr.path))
    tr.log("model", content=r.content, latency_s=round(r.latency_s, 2))
    from .protocol import _balanced, loads_lenient, strip_thinking

    text = strip_thinking(r.content)
    obj: Any = None
    i = text.find("{")
    if i >= 0 and (j := _balanced(text, i)):
        try:
            obj = loads_lenient(text[i:j])
        except json.JSONDecodeError:
            obj = None
    if obj is None:
        obj = {"answer": text, "citations": [], "status": "answered"}
    cites_raw = obj.get("citations") if isinstance(obj, dict) else None
    if (not isinstance(obj, dict) or not isinstance(obj.get("answer", ""), str)
            or not isinstance(cites_raw or [], list)
            or any(not isinstance(c, dict) or not isinstance(c.get("quote", ""), str) for c in cites_raw or [])):
        tr.log("final", status="invalid_output", answer=str(obj)[:500])
        return RunResult("invalid_output", requests=budget.requests, trace_path=str(tr.path))
    status = obj.get("status") if obj.get("status") in ("answered", "insufficient_evidence") else "answered"
    cites = [{"source_id": str(c.get("source_id", "")), "quote": c.get("quote", "")} for c in cites_raw or []]
    ans = obj.get("answer", "")
    ev = evidence.check(ans, cites, status, ctx, ul, question).as_dict()
    tr.log("final", status=status, answer=ans, citations=cites, evidence=ev)
    return RunResult(status, ans, cites, ev, 0, 0, budget.requests, budget.tokens_in, budget.tokens_out, str(tr.path))


ARMS = {
    "A": None,
    "B": Config(max_repairs=0, fewshot=False, evidence_feedback=False, prose_is_answer=True, search_guards=False,
                require_evidence=False, presearch=False),
    "C": Config(),
}


def run_eval(client, corpus, cases: list[dict], mode: str, arms: str = "ABC", out_dir: str = "evals/results",
             seed: int = 7, task_prompt: str = "", workers: int = 1) -> dict:
    if not arms or set(arms) - set(ARMS) or len(set(arms)) != len(arms):
        raise ValueError(f"arms must be a subset of {''.join(ARMS)}, got {arms!r}")
    out = Path(out_dir) / time.strftime("%Y%m%d-%H%M%S")
    out.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    order = [(c, a) for c in cases for a in arms]
    random.Random(seed).shuffle(order)  # interleave arms to spread provider drift
    def one(case: dict, arm: str) -> dict:
        t0 = time.monotonic()
        try:
            if arm == "A":
                res = naive_rag(client, corpus, case["question"], trace_dir=str(out / "traces"),
                                user_lang=case.get("lang"))
            else:
                cfg = Config(**{**ARMS[arm].__dict__, "mode": mode, "task_prompt": task_prompt})
                agent = Agent(client, default_registry(calculator=True), cfg, trace_dir=str(out / "traces"))
                res = agent.run(case["question"], RunContext(corpus=corpus), user_lang=case.get("lang"))
        except Exception as e:  # one broken case must not abort the eval
            res = RunResult("harness_error", answer=f"{type(e).__name__}: {e}")
        ok = score(case, res)
        unsupported = res.status in ("answered", "unverified") and not res.evidence.get("passed", False)
        ev = res.evidence or {}
        grounding_fail = unsupported and bool(ev.get("citations_bad") or ev.get("unsupported_numbers")
                                              or not res.citations)
        row = {"id": case["id"], "arm": arm, "ok": ok, "unsupported": unsupported,
                     "grounding_fail": grounding_fail,
                     "lang_mismatch": bool(ev.get("answer_lang") and ev.get("expected_lang")
                                           and ev.get("answer_lang") != ev.get("expected_lang")),
                     "secs": round(time.monotonic() - t0, 1), **asdict(res)}
        _say(f"{case['id']:>14} {arm} {'✓' if ok else '✗'} {res.status:<22} req={res.requests} "
              f"{'EVIDENCE-FAIL' if unsupported else ''}")
        return row

    import threading
    from concurrent.futures import ThreadPoolExecutor

    lock = threading.Lock()

    def _say(*a):
        with lock:
            print(*a, flush=True)

    if workers <= 1:
        rows = [one(c, a) for c, a in order]
    else:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            rows = list(ex.map(lambda ca: one(*ca), order))
    (out / "rows.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows))
    summary = summarize(rows, arms)
    (out / "summary.json").write_text(json.dumps(summary, indent=1))
    (out / "summary.md").write_text(render_md(summary))
    print(render_md(summary))
    return summary


def _wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def _newcombe_paired(a: int, b: int, c: int, d: int, z: float = 1.96) -> tuple[float, float]:
    """Newcombe (1998, method 10) interval for a paired difference p_y - p_x.
    a = both pass, b = only y passes, c = only x passes, d = both fail."""
    n = a + b + c + d
    if n == 0:
        return (0.0, 0.0)
    p1, p2 = (a + b) / n, (a + c) / n
    l1, u1 = _wilson(a + b, n, z)
    l2, u2 = _wilson(a + c, n, z)
    den = (a + b) * (c + d) * (a + c) * (b + d)
    phi = (a * d - b * c) / math.sqrt(den) if den else 0.0
    dlt = math.sqrt(max((p1 - l1) ** 2 - 2 * phi * (p1 - l1) * (u2 - p2) + (u2 - p2) ** 2, 0))
    eps = math.sqrt(max((u1 - p1) ** 2 - 2 * phi * (u1 - p1) * (p2 - l2) + (p2 - l2) ** 2, 0))
    diff = p1 - p2
    return (max(-1.0, diff - dlt), min(1.0, diff + eps))


def summarize(rows: list[dict], arms: str) -> dict:
    by = {a: {r["id"]: r for r in rows if r["arm"] == a} for a in arms}
    s: dict[str, Any] = {"arms": {}}
    for a in arms:
        rs = list(by[a].values())
        for r in rs:  # verified: correct AND (an abstention, or an answer that passed the evidence checks)
            r["verified"] = bool(r["ok"] and not r["unsupported"])
        n, k = len(rs), sum(r["ok"] for r in rs)
        kv = sum(r["verified"] for r in rs)
        answered = [r for r in rs if r["status"] in ("answered", "unverified")]
        s["arms"][a] = {"success": f"{k}/{n}", "rate": round(k / n, 3) if n else 0,
                        "wilson95": [round(x, 3) for x in _wilson(k, n)],
                        "verified": f"{kv}/{n}", "verified_wilson95": [round(x, 3) for x in _wilson(kv, n)],
                        "failed_evidence": f"{sum(r['unsupported'] for r in rs)}/{len(answered)}",
                        "invalid_or_budget": sum(r["status"] in ("invalid_output", "budget_exhausted", "harness_error") for r in rs),
                        "unverified": sum(r["status"] == "unverified" for r in rs),
                        "provider_errors": sum(r["status"] == "provider_error" for r in rs),
                        "mean_requests": round(sum(r["requests"] for r in rs) / max(n, 1), 2),
                        "mean_secs": round(sum(r["secs"] for r in rs) / max(n, 1), 1)}
    pairs = {}
    last = arms[-1]
    for x, metric in [(x, m) for m in ("ok", "verified") for x in arms[:-1]]:
        y = last
        bad = {"provider_error"}  # only provider outages are excluded; harness failures count as failures
        ids = sorted(i for i in set(by[x]) & set(by[y]) if by[x][i]["status"] not in bad and by[y][i]["status"] not in bad)
        wins = [i for i in ids if by[y][i][metric] and not by[x][i][metric]]
        losses = [i for i in ids if by[x][i][metric] and not by[y][i][metric]]
        both = sum(1 for i in ids if by[x][i][metric] and by[y][i][metric])
        n = len(ids)
        delta = (len(wins) - len(losses)) / n if n else 0.0
        lo, hi = _newcombe_paired(both, len(wins), len(losses), n - both - len(wins) - len(losses))
        pairs[f"{y}_vs_{x}" + ("" if metric == "ok" else " (verified)")] = {"n": n,
                                "excluded_provider_errors": len(set(by[x]) & set(by[y])) - n, "wins": wins, "losses": losses, "delta_pp": round(100 * delta, 1),
                                "ci95_pp": [round(100 * lo, 1), round(100 * hi, 1)] if n else None}
    s["paired"] = pairs
    return s


def render_md(s: dict) -> str:
    lines = ["| Arm | Success | 95% CI | Verified success | 95% CI | Failed evidence checks / answers | Withheld (unverified) | Invalid/budget | Provider err | Req/task | s/task |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    names = {"A": "A naive RAG", "B": "B plain tool loop", "C": "C full harness"}
    for a, v in s["arms"].items():
        lines.append(f"| {names.get(a, a)} | {v['success']} | {v['wilson95'][0]:.2f}–{v['wilson95'][1]:.2f} | "
                     f"{v['verified']} | {v['verified_wilson95'][0]:.2f}–{v['verified_wilson95'][1]:.2f} | "
                     f"{v['failed_evidence']} | {v['unverified']} | {v['invalid_or_budget']} | {v['provider_errors']} | "
                     f"{v['mean_requests']} | {v['mean_secs']} |")
    for k, p in s.get("paired", {}).items():
        ci = f"95% CI {p['ci95_pp'][0]} to {p['ci95_pp'][1]}" if p["ci95_pp"] else "no pairs"
        excl = f" ({p['excluded_provider_errors']} excluded: provider error)" if p.get("excluded_provider_errors") else ""
        lines.append(f"\n**{k}**: Δ {p['delta_pp']} pp ({ci}), n={p['n']}{excl}; "
                     f"flipped to pass: {', '.join(p['wins']) or '—'}; flipped to fail: {', '.join(p['losses']) or '—'}")
    return "\n".join(lines)


def load_cases(path: str | Path) -> list[dict]:
    cases = [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]
    ids = [c["id"] for c in cases]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        raise ValueError(f"duplicate case ids: {dup}")
    return cases


# ------------------------------------------------------------------ extraction eval

def field_correct(spec: dict, got, want) -> bool:
    from . import normalize as nz

    if want is None:
        return got is None
    if got is None:
        return False
    t = spec.get("type", "string")
    if t == "number":
        a, b = nz.to_number(got), nz.to_number(want)
        return a is not None and b is not None and nz.same_number(a, b)
    if t == "date":
        return nz.to_date(got) is not None and nz.to_date(got) == nz.to_date(want)
    if t == "boolean":
        return nz.to_bool(got) == nz.to_bool(want)
    if t == "enum":
        return nz.tokens(str(got)) == nz.tokens(str(want))
    return nz.same_string(str(got), str(want))


EXTRACT_ARMS = {"A": dict(verify=False, max_repairs=0), "C": dict(verify=True, max_repairs=1)}


def run_extract_eval(client, cases: list[dict], arms: str = "AC", out_dir: str = "evals/results",
                     workers: int = 4, base_dir: str | Path = ".") -> dict:
    """A = one extraction call, values taken as given. C = quotes verified, one repair, unverified -> null.
    Per field: correct, confident error (non-null and wrong), missed (null but a value exists)."""
    from concurrent.futures import ThreadPoolExecutor

    from .extract import Extractor

    out = Path(out_dir) / ("extract-" + time.strftime("%Y%m%d-%H%M%S"))
    out.mkdir(parents=True, exist_ok=True)

    lock = __import__("threading").Lock()

    def one(case: dict, arm: str) -> dict:
        t0 = time.monotonic()
        try:
            doc = (Path(base_dir) / case["doc"]).read_text()
            res = Extractor(client, trace_dir=str(out / "traces"), **EXTRACT_ARMS[arm]).run(
                doc, case["schema"], case.get("lang"))
            got = res.values()
            fstat = {k: f.status for k, f in res.fields.items()}
            status, req = res.status, res.requests
        except Exception as e:  # noqa: BLE001
            got, fstat, status, req = {}, {}, f"harness_error: {type(e).__name__}: {e}", 0
        fields = []
        for name, spec in case["schema"].items():
            want, g = case["expect"].get(name), got.get(name)
            st = fstat.get(name, "missing")
            # a failed run or an omitted field earns nothing, even where the expected value is null
            ok = status == "ok" and st != "missing" and field_correct(spec, g, want)
            fields.append({"field": name, "want": want, "got": g, "ok": ok, "field_status": st,
                           "confident_error": g is not None and not ok, "missed": g is None and want is not None})
        row = {"id": case["id"], "arm": arm, "status": status, "operational_failure": status != "ok", "requests": req,
               "secs": round(time.monotonic() - t0, 1), "fields": fields}
        with lock:
            print(f"{case['id']:>18} {arm} {sum(f['ok'] for f in fields)}/{len(fields)} "
                  f"confident_errors={sum(f['confident_error'] for f in fields)}", flush=True)
        return row

    order = [(c, a) for c in cases for a in arms]
    random.Random(7).shuffle(order)
    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        rows = list(ex.map(lambda ca: one(*ca), order))
    (out / "rows.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False, default=str) for r in rows))
    s: dict[str, Any] = {"arms": {}}
    for a in arms:
        fs = [f for r in rows if r["arm"] == a for f in r["fields"]]
        n = len(fs)
        k = sum(f["ok"] for f in fs)
        nonnull = [f for f in fs if f["got"] is not None]
        s["arms"][a] = {"fields": n, "correct": k, "accuracy": round(k / n, 3) if n else 0,
                        "wilson95": [round(x, 3) for x in _wilson(k, n)],
                        "confident_errors": sum(f["confident_error"] for f in fs),
                        "precision_nonnull": round(sum(f["ok"] for f in nonnull) / len(nonnull), 3) if nonnull else None,
                        "missed": sum(f["missed"] for f in fs),
                        "quoted_judgments": sum(f.get("field_status") == "quoted" for f in fs),
                        "operational_failures": sum(r["operational_failure"] for r in rows if r["arm"] == a),
                        "mean_requests": round(sum(r["requests"] for r in rows if r["arm"] == a) / max(1, len(cases)), 2)}
    lines = ["| Arm | Field accuracy | 95% CI | Confident errors | Precision of filled fields | Missed (null) | Req/doc |",
             "|---|---|---|---|---|---|---|"]
    names = {"A": "A single call", "C": "C verified extraction"}
    for a, v in s["arms"].items():
        lines.append(f"| {names.get(a, a)} | {v['correct']}/{v['fields']} | {v['wilson95'][0]:.2f}–{v['wilson95'][1]:.2f} | "
                     f"{v['confident_errors']} | {v['precision_nonnull']} | {v['missed']} | {v['mean_requests']} |")
    md = "\n".join(lines)
    (out / "summary.json").write_text(json.dumps(s, indent=1))
    (out / "summary.md").write_text(md)
    print(md)
    return s
