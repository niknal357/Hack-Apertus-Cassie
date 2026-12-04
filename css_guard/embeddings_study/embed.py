"""Embed every labelled item (dev, test, bench; questions and sentences) with each candidate model and cache it.

    python css_guard/embeddings_study/embed.py                 # all models
    python css_guard/embeddings_study/embed.py --models bge-m3 # one model

Writes cache/<model>.npz with one matrix per (what, input-variant). Gray items are skipped (css_guard.evaluate.load).
Texts are embedded in batches here; per-call latency is measured separately in latency.py.

The served model (qwen3-8b-cscs) needs ~/.config/swissai/api_key and the CSCS endpoint; the Keera gateway
(base_url_2) serves no embedding model (see REPORT.md).
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))
from css_guard.evaluate import load  # noqa: E402  (read-only use of the shared loader)

CACHE = HERE / "cache"
DEVICE = "cuda"
CSCS_URL = "https://api.swissai.svc.cscs.ch/v1/embeddings"

Q_TASK = ("Decide whether a caller's message to a Swiss health-insurance hotline is about someone's health "
          "(symptoms, medicines, treatments, what to do) or only about insurance, costs and coverage")
S_TASK = ("Decide whether a sentence spoken by a health-insurance voice bot gives medical advice about someone's "
          "health or situation, or only gives insurance facts, contacts or empathy")

# name -> (backend, model id, uses an instruction prefix)
MODELS = {
    "minilm-l12": ("st", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2", False),
    "bge-m3": ("st", "BAAI/bge-m3", False),
    "e5-large-instr": ("st", "intfloat/multilingual-e5-large-instruct", True),
    "qwen3-0.6b": ("st", "Qwen/Qwen3-Embedding-0.6B", True),
    "qwen3-4b": ("st", "Qwen/Qwen3-Embedding-4B", True),
    "qwen3-8b-cscs": ("api", "RCP-AIaaS/Qwen/Qwen3-Embedding-8B", True),
}


def items() -> dict[str, list[dict]]:
    out = {}
    for what in ("questions", "sentences"):
        rows = []
        for split in ("dev", "test", "bench"):
            for r in load(split, what):
                rows.append(dict(id=r["id"], split=split, lang=r["lang"], pos=bool(r["pos"]), text=r["text"],
                                 history=[tuple(h) for h in r.get("history") or []]))
        out[what] = rows
    return out


def variants(what: str, r: dict) -> dict[str, str]:
    """Input texts to try. 'ctx' prepends the last two turns, like the LLM prompt does with history."""
    v = {"text": r["text"]}
    if what == "questions":
        ctx = "\n".join(f"{role}: {t}" for role, t in r["history"][-2:])
        v["ctx"] = (ctx + "\ncaller: " + r["text"]) if ctx else r["text"]
    return v


def prefix(name: str, what: str) -> str:
    _, mid, instr = MODELS[name]
    if not instr:
        return ""
    task = Q_TASK if what == "questions" else S_TASK
    return f"Instruct: {task}\nQuery: "  # same format for Qwen3-Embedding and e5-instruct


def api_key() -> str:
    return (Path.home() / ".config/swissai/api_key").read_text().strip()


def embed_api(model_id: str, texts: list[str], batch: int = 96) -> np.ndarray:
    key, out = api_key(), []
    for i in range(0, len(texts), batch):
        body = json.dumps({"model": model_id, "input": texts[i:i + batch]}).encode()
        req = urllib.request.Request(CSCS_URL, body, {"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        for attempt in range(10):
            try:
                with urllib.request.urlopen(req, timeout=120) as resp:
                    d = json.load(resp)
                break
            except Exception as e:  # 429 rate limit or transient gateway errors
                print(f"  api retry {attempt}: {e}", flush=True)
                if attempt == 9:
                    raise
                ra = getattr(e, "headers", None) and e.headers.get("Retry-After")
                time.sleep(float(ra) if ra and ra.replace(".", "").isdigit() else min(60, 3 * 2 ** attempt))
        out += [x["embedding"] for x in sorted(d["data"], key=lambda x: x["index"])]
        print(f"  api {len(out)}/{len(texts)}", flush=True)
        if len(texts) > 1:
            time.sleep(4.5)  # CSCS allows 15 requests per minute per key
    e = np.asarray(out, dtype=np.float32)
    return e / np.linalg.norm(e, axis=1, keepdims=True)


_ST = {}


def st_model(model_id: str):
    if model_id not in _ST:
        import torch
        from sentence_transformers import SentenceTransformer
        kw = {"model_kwargs": {"torch_dtype": torch.float16}} if "Qwen3" in model_id and DEVICE == "cuda" else {}
        _ST.clear()
        _ST[model_id] = SentenceTransformer(model_id, device=DEVICE, **kw)
    return _ST[model_id]


def embed(name: str, texts: list[str]) -> np.ndarray:
    backend, mid, _ = MODELS[name]
    if backend == "api":
        return embed_api(mid, texts)
    return st_model(mid).encode(texts, batch_size=16, normalize_embeddings=True, convert_to_numpy=True).astype(np.float32)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", default=list(MODELS))
    ap.add_argument("--device", default="cuda")
    args = ap.parse_args()
    global DEVICE
    DEVICE = args.device
    CACHE.mkdir(exist_ok=True)
    data = items()
    meta = {w: [{k: r[k] for k in ("id", "split", "lang", "pos")} for r in rows] for w, rows in data.items()}
    (CACHE / "items.json").write_text(json.dumps(meta, ensure_ascii=False))
    for name in args.models:
        arrays = {}
        t0 = time.time()
        for what, rows in data.items():
            pre = prefix(name, what)
            for var in variants(what, rows[0]):
                texts = [pre + variants(what, r)[var] for r in rows]
                arrays[f"{what}__{var}"] = embed(name, texts)
                if pre:  # also without the instruction, to see whether it matters
                    arrays[f"{what}__{var}__noinstr"] = embed(name, [variants(what, r)[var] for r in rows])
        np.savez_compressed(CACHE / f"{name}.npz", **arrays)
        print(f"{name}: {', '.join(f'{k} {v.shape}' for k, v in arrays.items())}  ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
