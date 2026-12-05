"""Shared helpers: Keera gateway calls, the fact sheet, running an architecture over the test set.

An architecture is a function  answer(case, model) -> dict(answer=str, calls=[call records], extra={...})
where `case` comes from cases.py (use case['text'] and case['history'] only; never the labels).
Use llm() for every model call so latency and call counts are recorded the same way everywhere.
"""
import json, os, sys, time, concurrent.futures as cf
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from client import chat  # noqa: E402
from cases import CASES  # noqa: E402

FACTS = (HERE / "facts.md").read_text()
MODELS = {"8b": "apertus-v1-5-8b", "70b": "apertus-v1-5-70b"}
RESULTS = HERE / "results"
RESULTS.mkdir(exist_ok=True)


def llm(model, messages, **params):
    """One chat call on Keera. Returns (text, record). params: temperature, max_tokens, tools, logprobs, ..."""
    params.setdefault("temperature", 0.2)
    params.setdefault("max_tokens", 700)
    stream = params.pop("stream", "tools" not in params and "logprobs" not in params)
    r = chat(MODELS.get(model, model), messages, gateway="keera", stream=stream, **params)
    rec = {k: r.get(k) for k in ("total", "ttft", "finish_reason", "usage", "error")}
    return r.get("text") or "", rec


def history_messages(case):
    return [{"role": role, "content": text} for role, text in case.get("history", [])]


def run(arch_name, answer_fn, models=("8b", "70b"), runs=3, ids=None, workers=16):
    """Runs answer_fn over all cases x models x runs and writes results/<arch>__<model>.jsonl."""
    cases = [c for c in CASES if ids is None or c["id"] in ids]
    for m in models:
        out = RESULTS / f"{arch_name}__{m}.jsonl"
        jobs = [(c, k) for c in cases for k in range(runs)]

        def one(job):
            c, k = job
            t0 = time.time()
            try:
                res = answer_fn(c, m)
                err = None
            except Exception as e:  # keep going; record the failure
                res, err = {"answer": "", "calls": []}, f"{type(e).__name__}: {e}"
            return dict(arch=arch_name, model=m, case_id=c["id"], run=k, answer=res.get("answer", ""),
                        latency_s=round(time.time() - t0, 2), n_calls=len(res.get("calls", [])),
                        calls=res.get("calls", []), extra=res.get("extra"), error=err)

        with cf.ThreadPoolExecutor(workers) as ex, open(out, "w") as f:
            for row in ex.map(one, jobs):
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"wrote {out} ({len(jobs)} rows)")
