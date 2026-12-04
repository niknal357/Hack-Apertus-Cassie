"""translation/eval/run_eval.py on CUDA: same rows, prompts, post-processing and metrics, transformers backend.

Only the backend is swapped (run_eval.MLXBackend -> HFBackend), so numbers are directly comparable with the
Mac baselines (chrF++ per dialect + macro, BLEU, number preservation, dialect-ID via
~/apertus-data/models/dialect_id.joblib, identical-to-source, latency).

  # base + PEFT adapter (merged in memory for speed)
  python eval_gpu.py --model swiss-ai/Apertus-v1.1-1.5B-Instruct --adapter ~/apertus-data/gpu-runs/1.5b-mix/adapter \
      --name gpu-1.5b-mix-real
  # held-out synthetic set, merged model, 120-row stratified subset
  python eval_gpu.py --model ~/apertus-data/gpu-runs/1.5b-mix/merged --test ~/apertus-data/data/mix/test_synth.jsonl \
      --limit 120 --name gpu-1.5b-mix-synth
  # zero-shot base (sanity: should be close to the Mac 0-shot numbers, 1.5B ~42 chrF++)
  python eval_gpu.py --model swiss-ai/Apertus-v1.1-1.5B-Instruct --limit 120

All run_eval.py flags work (--test, --limit, --fewshot, --name, --out-root). Outputs:
~/apertus-data/evals/<name>/{outputs.jsonl,summary.json,summary.md}.
Needs the dialect-ID model first: python translation/eval/dialect_id.py train
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "eval"))
sys.path.insert(0, str(HERE))
import run_eval  # noqa: E402
from chatdata import auto_model_class, eot_id, inference_dtype, load_tokenizer  # noqa: E402


class HFBackend:
    """Greedy, stop at end of turn (<SPECIAL_68>), same max_tokens rule as run_eval.MLXBackend."""

    def __init__(self, model, adapter=None):
        import torch

        dev = os.environ.get("EVAL_DEVICE") or ("cuda" if torch.cuda.is_available() else "cpu")
        mp = os.path.expanduser(model)
        self.tok = load_tokenizer(mp)
        m = auto_model_class(mp).from_pretrained(mp, dtype=inference_dtype(dev), device_map=dev)
        if adapter:
            from peft import PeftModel
            m = PeftModel.from_pretrained(m, os.path.expanduser(adapter)).merge_and_unload()
        self.model = m.eval()
        self.eot = eot_id(self.tok)
        self.dev = dev

    def __call__(self, msgs, src):
        import torch
        enc = self.tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt", return_dict=True)
        enc = {k: v.to(self.dev) for k, v in enc.items()}
        max_tokens = 2 * len(self.tok.encode(src)) + 16  # identical to MLXBackend
        t = time.time()
        with torch.no_grad():
            out = self.model.generate(**enc, max_new_tokens=max_tokens, do_sample=False, eos_token_id=self.eot,
                                      pad_token_id=self.tok.pad_token_id, use_cache=True)
        if str(self.dev).startswith("cuda"):
            torch.cuda.synchronize()
        self.latency = time.time() - t
        return self.tok.decode(out[0, enc["input_ids"].shape[1]:], skip_special_tokens=True)


if __name__ == "__main__":
    run_eval.MLXBackend = HFBackend
    run_eval.main()
