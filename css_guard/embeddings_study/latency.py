"""Per-call latency: one text per call, as the guard would use it.

    python css_guard/embeddings_study/latency.py --device cpu --models minilm-l12 bge-m3 ...
    python css_guard/embeddings_study/latency.py --device cuda --models ...
    python css_guard/embeddings_study/latency.py --models qwen3-8b-cscs      # served, sequential calls
    python css_guard/embeddings_study/latency.py --llm                       # 70B numbers from the saved runs

Appends to results/latency.json. Logistic-regression scoring on top of an embedding takes ~0.05 ms and is ignored.
"""

from __future__ import annotations

import argparse
import json
import statistics
import time
from pathlib import Path

import numpy as np

import embed

HERE = Path(__file__).resolve().parent
OUT = HERE / "results" / "latency.json"


def texts(n: int) -> list[str]:
    from css_guard.evaluate import load
    rows = load("dev", "questions")[: n // 2] + load("dev", "sentences")[: n - n // 2]
    return [r["text"] for r in rows]


def stats(ms: list[float]) -> dict:
    ms = sorted(ms)
    return {"median_ms": round(statistics.median(ms), 1), "p90_ms": round(ms[int(0.9 * (len(ms) - 1))], 1), "n": len(ms)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", default=[])
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--llm", action="store_true")
    args = ap.parse_args()
    res = json.loads(OUT.read_text()) if OUT.exists() else {}
    embed.DEVICE = args.device
    T = texts(args.n)
    for name in args.models:
        backend, mid, _ = embed.MODELS[name]
        pre = embed.prefix(name, "questions")
        if backend == "api":
            ms = []
            for t in T[:30]:
                t0 = time.perf_counter()
                embed.embed_api(mid, [pre + t])
                ms.append(1000 * (time.perf_counter() - t0))
                time.sleep(0.5)
            res[f"{name} (served, CSCS, sequential)"] = stats(ms)
        else:
            m = embed.st_model(mid)
            for t in T[:5]:  # warm-up
                m.encode([pre + t], normalize_embeddings=True)
            ms = []
            for t in T:
                t0 = time.perf_counter()
                m.encode([pre + t], normalize_embeddings=True)
                ms.append(1000 * (time.perf_counter() - t0))
            res[f"{name} ({args.device})"] = stats(ms)
        print(name, args.device, res[[k for k in res if k.startswith(name)][-1]], flush=True)
    if args.llm:
        runs = HERE.parent / "data" / "runs"
        for what in ("questions", "sentences"):
            ms = []
            for split in ("dev", "test"):
                ms += [r["ms"] for r in map(json.loads, (runs / f"short2__{split}__{what}.jsonl").read_text().splitlines())
                       if r["source"] == "llm"]
            res[f"LLM 70B {what} (saved short2 runs, 8 parallel)"] = stats(ms)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(HERE.parent.parent))
    main()
