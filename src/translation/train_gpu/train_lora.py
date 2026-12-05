"""LoRA / QLoRA SFT of Apertus on CUDA (HF transformers + PEFT) for the dialect translator.

Same data as the MLX pipeline (``~/apertus-data/data/{real,mix}/*.jsonl``, chat rows), the model's own
chat template, loss on the assistant reply only (+ end-of-turn token), bf16, no packing.

  python train_lora.py --config configs/1.5b-mix.yaml
  python train_lora.py --config configs/4b-mix.yaml --epochs 3 --out ~/apertus-data/gpu-runs/4b-mix-e3
  python train_lora.py --config configs/smoke-0.5b-cpu.yaml          # 3-step CPU smoke test

Every CLI flag can also be set in the YAML (same name, dashes or underscores); CLI wins.

Output (``--out``):
  adapter/              PEFT LoRA adapter (adapter_model.safetensors + adapter_config.json) + tokenizer
  checkpoints/          Trainer checkpoints (best + last kept); safe to delete after training
  merged/               (with --merge) full bf16 HF model = base + adapter, ready for export_mlx.py / vLLM
  train_summary.json    config, data stats, eval-loss history, best eval loss, runtime
  samples.jsonl         (with --samples N) greedy translations of N validation rows after training

Supported bases (checked against transformers 5.26 + the HF configs):
  swiss-ai/Apertus-v1.1-{0.5B,1.5B,4B}-Instruct   model_type "apertus"     -> AutoModelForCausalLM
  swiss-ai/Apertus-v1.5-8B (gated, accept licence) model_type "apertus1p5"  -> AutoModelForImageTextToText,
      LoRA only on the language model (vision/audio tokenizers frozen, untouched)
Apertus MLP = up_proj -> xIELU -> down_proj (no gate_proj), so the LoRA targets are
q_proj, k_proj, v_proj, o_proj, up_proj, down_proj.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from chatdata import Collator, auto_model_class, encode_rows, eot_id, load_tokenizer, read_jsonl  # noqa: E402

TARGETS = ["q_proj", "k_proj", "v_proj", "o_proj", "up_proj", "down_proj"]
# v1.5 is multimodal: restrict LoRA to the text decoder (regex = full module name match in PEFT)
TARGETS_V15 = r".*language_model\.layers\.\d+\.(self_attn\.(q|k|v|o)_proj|mlp\.(up|down)_proj)"

DEFAULTS = dict(
    model="swiss-ai/Apertus-v1.1-1.5B-Instruct",
    train="~/apertus-data/data/mix/train.jsonl",
    valid="~/apertus-data/data/mix/valid.jsonl",
    out="~/apertus-data/gpu-runs/1.5b-mix",
    train_limit=0, valid_limit=0,
    max_len=384,
    rank=32, alpha=64, dropout=0.05, rslora=False,
    lr=2e-4, epochs=2.0, max_steps=-1, warmup=0.03, weight_decay=0.0, scheduler="cosine",
    batch=16, grad_accum=2, eval_batch=32,
    eval_steps=100, save_steps=100, logging_steps=10, save_total_limit=2,
    qlora=False, grad_ckpt=False, attn="sdpa", cpu=False,
    merge=False, samples=8, seed=0, report_to="none", run_name=None, num_workers=2,
)


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", type=Path, help="YAML with any of the options below")
    for k, v in DEFAULTS.items():
        flag = "--" + k.replace("_", "-")
        if isinstance(v, bool):
            ap.add_argument(flag, dest=k, action=argparse.BooleanOptionalAction, default=None)
        else:
            ap.add_argument(flag, dest=k, type=type(v) if v is not None else str, default=None)
    a = ap.parse_args(argv)
    cfg = dict(DEFAULTS)
    if a.config:
        import yaml
        y = yaml.safe_load(open(a.config)) or {}
        unknown = {k.replace("-", "_") for k in y} - set(DEFAULTS)
        if unknown:
            ap.error(f"unknown keys in {a.config}: {sorted(unknown)}")
        cfg.update({k.replace("-", "_"): v for k, v in y.items()})
    cfg.update({k: v for k, v in vars(a).items() if k in DEFAULTS and v is not None})
    for k in ("train", "valid", "out"):
        cfg[k] = os.path.expanduser(str(cfg[k]))
    for k in ("lr", "epochs", "warmup", "weight_decay", "dropout"):
        cfg[k] = float(cfg[k])
    cfg["config"] = str(a.config) if a.config else None
    return argparse.Namespace(**cfg)


def load_model(a, for_training=True):
    import torch
    from transformers import AutoModelForCausalLM

    Auto = auto_model_class(a.model)
    multimodal = Auto is not AutoModelForCausalLM
    kw = dict(dtype=compute_dtype(a.cpu), attn_implementation=a.attn)
    if a.qlora and for_training:
        from transformers import BitsAndBytesConfig
        kw["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=compute_dtype(a.cpu))
        kw["device_map"] = {"": int(os.environ.get("LOCAL_RANK", 0))}
    model = Auto.from_pretrained(a.model, **kw)
    model.config.use_cache = False
    if hasattr(model.config, "get_text_config"):  # v1.5: the text decoder reads text_config.use_cache
        model.config.get_text_config().use_cache = False
    return model, multimodal


def gpu_arch() -> int:
    """CUDA compute capability major (8 = Ampere: A100, RTX 30xx; 7 = V100/T4/RTX 20xx), 0 without CUDA."""
    import torch
    return torch.cuda.get_device_capability(0)[0] if torch.cuda.is_available() else 0


def compute_dtype(cpu: bool):
    """bf16 on Ampere+ (fast, stable); fp32 weights on older GPUs (with fp16 autocast) and on CPU."""
    import torch
    return torch.bfloat16 if (not cpu and gpu_arch() >= 8) else torch.float32


def main(argv=None):
    a = parse_args(argv)
    import torch
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    from transformers import Trainer, TrainerCallback, TrainingArguments, set_seed
    import datasets

    if not a.cpu and not torch.cuda.is_available():
        sys.exit("no CUDA device; use --cpu for a smoke test")
    set_seed(a.seed)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    tok = load_tokenizer(a.model)
    tr_rows = read_jsonl(a.train, a.train_limit, a.seed)
    va_rows = read_jsonl(a.valid, a.valid_limit, a.seed)
    tr, tr_stats = encode_rows(tok, tr_rows, a.max_len)
    va, va_stats = encode_rows(tok, va_rows, a.max_len)
    print(f"[data] train {tr_stats}\n[data] valid {va_stats}", flush=True)
    to_ds = lambda xs: datasets.Dataset.from_list([x | {"length": len(x["input_ids"])} for x in xs])
    tr_ds, va_ds = to_ds(tr), to_ds(va)

    model, multimodal = load_model(a)
    if a.qlora:
        model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=a.grad_ckpt,
                                                gradient_checkpointing_kwargs={"use_reentrant": False})
    elif a.grad_ckpt:
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
        model.enable_input_require_grads()
    lcfg = LoraConfig(r=a.rank, lora_alpha=a.alpha, lora_dropout=a.dropout, use_rslora=a.rslora,
                      target_modules=TARGETS_V15 if multimodal else TARGETS, bias="none", task_type="CAUSAL_LM")
    model = get_peft_model(model, lcfg)
    model.print_trainable_parameters()

    world = int(os.environ.get("WORLD_SIZE", 1))
    eff_batch = a.batch * a.grad_accum * world
    steps = a.max_steps if a.max_steps > 0 else math.ceil(len(tr_ds) / eff_batch * a.epochs)
    warmup = int(a.warmup * steps) if a.warmup < 1 else int(a.warmup)
    print(f"[train] {len(tr_ds)} rows, effective batch {eff_batch}, {steps} steps, warmup {warmup}", flush=True)

    history = []

    class Log(TrainerCallback):
        def on_log(self, args, state, control, logs=None, **kw):
            if logs:
                history.append({"step": state.global_step, **{k: v for k, v in logs.items()
                                                              if isinstance(v, (int, float))}})
                if "eval_loss" in logs:
                    print(f"[eval] step {state.global_step}: eval_loss {logs['eval_loss']:.4f}", flush=True)

    ampere = (not a.cpu) and gpu_arch() >= 8
    if not a.cpu and not ampere:
        print("[warn] pre-Ampere GPU (T4/V100/RTX 20xx): no bf16/tf32, using fp32 weights + fp16 autocast. "
              "Works, but ~2-3x slower and needs more memory; lower --batch and raise --grad-accum if OOM.",
              flush=True)
    targs = TrainingArguments(
        output_dir=str(out / "checkpoints"), run_name=a.run_name or out.name,
        per_device_train_batch_size=a.batch, per_device_eval_batch_size=a.eval_batch,
        gradient_accumulation_steps=a.grad_accum,
        learning_rate=a.lr, num_train_epochs=a.epochs, max_steps=a.max_steps,
        lr_scheduler_type=a.scheduler, warmup_steps=warmup, weight_decay=a.weight_decay,
        bf16=ampere, fp16=(not a.cpu and not ampere), use_cpu=a.cpu, tf32=True if ampere else None,
        eval_strategy="steps", eval_steps=a.eval_steps, eval_on_start=True,
        save_strategy="steps", save_steps=a.save_steps, save_total_limit=a.save_total_limit,
        load_best_model_at_end=True, metric_for_best_model="eval_loss", greater_is_better=False,
        logging_steps=a.logging_steps, logging_first_step=True, report_to=a.report_to,
        train_sampling_strategy="group_by_length", length_column_name="length",
        remove_unused_columns=False, dataloader_num_workers=0 if a.cpu else a.num_workers,
        optim="adamw_torch" if a.cpu else "adamw_torch_fused", seed=a.seed,
        ddp_find_unused_parameters=False if world > 1 else None,
    )
    trainer = Trainer(model=model, args=targs, train_dataset=tr_ds, eval_dataset=va_ds,
                      data_collator=Collator(tok.pad_token_id), callbacks=[Log()])
    result = trainer.train()
    final_eval = trainer.evaluate()
    print(f"[eval] final (best checkpoint): {final_eval}", flush=True)

    if trainer.is_world_process_zero():
        adir = out / "adapter"
        trainer.model.save_pretrained(adir)
        tok.save_pretrained(adir)
        summary = {"config": vars(a), "data": {"train": tr_stats, "valid": va_stats},
                   "steps": steps, "effective_batch": eff_batch, "train_metrics": result.metrics,
                   "final_eval": final_eval, "best_checkpoint": trainer.state.best_model_checkpoint,
                   "history": history, "minutes": round((time.time() - t0) / 60, 1),
                   "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu",
                   "versions": _versions()}
        (out / "train_summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False, default=str))
        print(f"[save] adapter -> {adir}", flush=True)

        if a.samples:
            _samples(trainer.model, tok, va_rows[:a.samples], out / "samples.jsonl")
        if a.merge:
            import gc
            del trainer, model
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            from export_mlx import merge
            # after QLoRA the card was sized for 4-bit weights: merge the bf16 base on the CPU instead
            merge(a.model, str(adir), str(out / "merged"), cpu=a.cpu or a.qlora)
    print(f"[done] {round((time.time() - t0) / 60, 1)} min", flush=True)


def _versions():
    import importlib.metadata as md
    v = {}
    for p in ("torch", "transformers", "peft", "accelerate", "datasets", "bitsandbytes", "flash-attn"):
        try:
            v[p] = md.version(p)
        except md.PackageNotFoundError:
            pass
    return v


def _samples(model, tok, rows, path):
    """Greedy translation of a few validation rows (same prompt as the runtime)."""
    import torch
    model.eval()
    eot = eot_id(tok)
    with open(path, "w") as f, torch.no_grad():
        for r in rows:
            ids = tok.apply_chat_template(r["messages"][:2], add_generation_prompt=True, return_tensors="pt",
                                          return_dict=True)
            ids = {k: v.to(model.device) for k, v in ids.items()}
            gen = model.generate(**ids, max_new_tokens=128, do_sample=False, eos_token_id=eot,
                                 pad_token_id=tok.pad_token_id, use_cache=True)
            hyp = tok.decode(gen[0, ids["input_ids"].shape[1]:], skip_special_tokens=True).strip()
            rec = {"meta": r["meta"], "src": r["messages"][1]["content"], "ref": r["messages"][2]["content"],
                   "hyp": hyp}
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print(f"[sample] {r['meta']['dir']} {r['meta']['dialect']} | {rec['src'][:70]}\n"
                  f"         ref: {rec['ref'][:90]}\n         hyp: {hyp[:90]}", flush=True)


if __name__ == "__main__":
    main()
