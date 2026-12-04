"""Back-translation: monolingual dialect text -> Standard German with the trained model -> extra de2gsw pairs.

The dialect side stays human-written (the target we train on); only the German source is synthetic,
which is the classic, safe direction for back-translation.

Input (``--mono``, files or directories, any mix):
  *.txt     one sentence per line; dialect from the file name stem (``be.txt``, ``be_forum.txt``) or --dialect
  *.jsonl   {"text"|"gsw": "...", "dialect": "be"}  (rows without a known dialect code are skipped)
Expected location: ~/apertus-data/data/mono/

  python backtranslate.py --model ~/apertus-data/gpu-runs/1.5b-mix/merged --mono ~/apertus-data/data/mono \
      --out ~/apertus-data/data/bt/bt.jsonl
  python backtranslate.py --model swiss-ai/Apertus-v1.1-1.5B-Instruct --adapter ~/apertus-data/gpu-runs/1.5b-mix/adapter ...
  python backtranslate.py --engine vllm --model <merged dir> ...          # much faster for > 50k lines

Filters (all logged): 3-60 words, numbers identical (number_guard), length ratio 0.5-2.0, output not identical
to input, output classified as 'de' by the dialect-ID model, and (``--check-src``) the input classified as its
claimed dialect. Output rows are ordinary chat rows (meta.source = "bt") built with prep_real.ex, so the
prompt format is the same as everywhere else.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
for p in (HERE.parent / "scripts", HERE.parent / "eval"):
    sys.path.insert(0, str(p))
from number_guard import numbers_match  # noqa: E402
from prep_real import DIALECTS, ex  # noqa: E402


def read_mono(paths, default_dialect=None):
    files = []
    for p in map(lambda s: Path(s).expanduser(), paths):
        files += sorted(p.rglob("*.txt")) + sorted(p.rglob("*.jsonl")) if p.is_dir() else [p]
    for f in files:
        if f.suffix == ".jsonl":
            for line in open(f):
                if line.strip():
                    r = json.loads(line)
                    yield (r.get("text") or r.get("gsw") or "").strip(), r.get("dialect") or default_dialect
        else:
            d = default_dialect or f.stem.split("_")[0].lower()
            for line in open(f):
                yield line.strip(), d


def norm(s):
    return re.sub(r"\s+", " ", s.strip().lower())


class HFEngine:
    def __init__(self, model, adapter=None, batch=64):
        import torch
        from chatdata import auto_model_class, eot_id, inference_dtype, load_tokenizer
        model = os.path.expanduser(model)
        self.tok = load_tokenizer(model)
        self.tok.padding_side = "left"
        self.dev = "cuda" if torch.cuda.is_available() else "cpu"
        m = auto_model_class(model).from_pretrained(model, dtype=inference_dtype(self.dev), device_map=self.dev)
        if adapter:
            from peft import PeftModel
            m = PeftModel.from_pretrained(m, os.path.expanduser(adapter)).merge_and_unload()
        self.m, self.batch = m.eval(), batch
        self.eot = eot_id(self.tok)

    def translate(self, convs):
        import torch
        out = []
        for i in range(0, len(convs), self.batch):
            chunk = convs[i:i + self.batch]
            texts = [self.tok.apply_chat_template(c, add_generation_prompt=True, tokenize=False) for c in chunk]
            # the template already starts with <s>: don't add a second BOS
            enc = self.tok(texts, return_tensors="pt", padding=True, add_special_tokens=False).to(self.dev)
            with torch.no_grad():
                g = self.m.generate(**enc, max_new_tokens=160, do_sample=False, eos_token_id=self.eot,
                                    pad_token_id=self.tok.pad_token_id)
            out += self.tok.batch_decode(g[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)
            print(f"  {min(i + self.batch, len(convs))}/{len(convs)}", flush=True)
        return out


class VLLMEngine:
    def __init__(self, model, adapter=None, **_):
        if adapter:
            sys.exit("vllm engine: pass a merged model (train_lora.py --merge or export_mlx.py merge)")
        from vllm import LLM, SamplingParams
        from chatdata import eot_id, load_tokenizer
        model = os.path.expanduser(model)
        self.llm = LLM(model=model, dtype="auto", max_model_len=1024)
        # special tokens are not in the decoded text, so stop on the token id, not the string
        self.sp = SamplingParams(temperature=0, max_tokens=160, stop_token_ids=[eot_id(load_tokenizer(model))])

    def translate(self, convs):
        return [o.outputs[0].text for o in self.llm.chat(convs, self.sp, use_tqdm=True)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True)
    ap.add_argument("--adapter", default=None)
    ap.add_argument("--mono", nargs="+", default=[str(Path.home() / "apertus-data/data/mono")])
    ap.add_argument("--dialect", default=None, help="dialect for all inputs without one")
    ap.add_argument("--out", type=Path, default=Path.home() / "apertus-data/data/bt/bt.jsonl")
    ap.add_argument("--max-per-dialect", type=int, default=5000)
    ap.add_argument("--engine", choices=["hf", "vllm"], default="hf")
    ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--check-src", action="store_true", help="drop inputs the dialect-ID does not assign to their dialect")
    ap.add_argument("--no-did", action="store_true", help="skip dialect-ID filters (no joblib available)")
    a = ap.parse_args()

    rng = random.Random(0)
    stats = Counter()
    by_d = {}
    seen = set()
    for text, d in read_mono(a.mono, a.dialect):
        if d not in DIALECTS:
            stats["unknown_dialect"] += 1; continue
        n = len(text.split())
        if not 3 <= n <= 60:
            stats["length"] += 1; continue
        if norm(text) in seen:
            stats["dup"] += 1; continue
        seen.add(norm(text))
        by_d.setdefault(d, []).append(text)
    for d in by_d:
        rng.shuffle(by_d[d]); by_d[d] = by_d[d][:a.max_per_dialect]
    items = [(t, d) for d, ts in sorted(by_d.items()) for t in ts]
    print(f"[bt] {len(items)} lines {Counter(d for _, d in items)} skipped {dict(stats)}", flush=True)

    if not items:
        sys.exit("[bt] no usable input lines (check --mono paths and dialect codes / --dialect)")
    did = None
    if not a.no_did:
        from dialect_id import DialectID
        did = DialectID()
        if a.check_src:
            pred = did.predict([t for t, _ in items])
            keep = [(t, d) for (t, d), p in zip(items, pred) if p == d]
            stats["src_wrong_dialect"] += len(items) - len(keep); items = keep
            if not items:
                sys.exit(f"[bt] --check-src dropped every line {dict(stats)}; run without it")

    convs = [ex("gsw2de", d, t, "", "bt")["messages"][:2] for t, d in items]
    engine = (VLLMEngine if a.engine == "vllm" else HFEngine)(a.model, a.adapter, batch=a.batch)
    hyps = [h.strip().splitlines()[0].strip() if h.strip() else "" for h in engine.translate(convs)]
    de_pred = did.predict([h or "-" for h in hyps]) if did else ["de"] * len(hyps)

    a.out.parent.mkdir(parents=True, exist_ok=True)
    kept = Counter()
    with open(a.out, "w") as f:
        for (gsw, d), de, p in zip(items, hyps, de_pred):
            if not de:
                stats["empty"] += 1; continue
            if norm(de) == norm(gsw):
                stats["identical"] += 1; continue
            if not numbers_match(gsw, de):
                stats["numbers"] += 1; continue
            r = len(de) / max(1, len(gsw))
            if not 0.5 <= r <= 2.0:
                stats["ratio"] += 1; continue
            if p != "de":
                stats["not_german"] += 1; continue
            row = ex("de2gsw", d, de, gsw, "bt")
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            kept[d] += 1
    print(f"[bt] kept {sum(kept.values())} {dict(kept)} dropped {dict(stats)} -> {a.out}")


if __name__ == "__main__":
    main()
