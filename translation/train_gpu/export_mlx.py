"""Bring a GPU-trained PEFT LoRA adapter back to the Mac runtime (mlx-lm).

Two routes; both end in something ``dialect_voice.translator.Translator`` loads directly.

A) adapter (default, smallest, recommended): PEFT adapter -> mlx-lm adapter for the official INT4 base
     python export_mlx.py adapter --adapter <peft dir or HF repo> --out ~/apertus-data/adapters/1.5b-gpu
   then test-loads the result into the official MLX-INT4 base and fails loudly if any tensor did not land
   (mlx-lm itself would silently ignore mismatched names). ``--verify-base none`` skips that.
     Translator("swiss-ai/Apertus-v1.1-1.5B-Instruct-MLX-INT4", adapter_path="~/apertus-data/adapters/1.5b-gpu")
   Needs: mlx + safetensors (Mac). No torch, no base model download.

B) merged: base + adapter merged in bf16 (PEFT merge_and_unload), then mlx_lm.convert to 4 bit with the same
   quantisation as the official MLX-INT4 repos (4 bit, group 64, embeddings + lm_head 6 bit)
     python export_mlx.py merge --adapter <peft dir> --out ~/apertus-data/merged/1.5b-gpu     # torch+peft, any box
     python export_mlx.py mlx --merged ~/apertus-data/merged/1.5b-gpu --out ~/apertus-data/models/1.5b-gpu-mlx4
     Translator("~/apertus-data/models/1.5b-gpu-mlx4", adapter_path="")   # "" = no adapter (None would load the default one!)
   ``mlx`` needs mlx-lm (Mac; ``pip install mlx[cpu]`` on Linux may work but is untested here).
   ``--upload-repo user/name`` pushes the MLX model to the HF Hub. mlx-lm creates a missing repo as PUBLIC:
   create it private first (``hf repos create user/name --private``).

``all`` = merge + mlx in one go (on a Mac, for the 1.5B; the 4B merge needs ~9 GB RAM).
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

PEFT_PREFIX = "base_model.model."


def _local(path_or_repo: str) -> Path:
    p = Path(path_or_repo).expanduser()
    if p.exists():
        return p
    from huggingface_hub import snapshot_download
    return Path(snapshot_download(path_or_repo))


def _base_of(adapter: Path) -> str:
    return json.loads((adapter / "adapter_config.json").read_text())["base_model_name_or_path"]


# ------------------------------------------------------------------------------------------------
# A) PEFT -> mlx-lm adapter
# ------------------------------------------------------------------------------------------------
def peft_to_mlx_adapter(adapter: str, out: str) -> Path:
    """PEFT: y = Wx + (alpha/r) * B(A(x)), A: (r, in), B: (out, r).
    mlx-lm LoRALinear: y = Wx + scale * (x @ lora_a) @ lora_b, lora_a: (in, r), lora_b: (r, out).
    => lora_a = A.T, lora_b = B.T, scale = alpha / r (alpha / sqrt(r) with rsLoRA)."""
    import mlx.core as mx

    src = _local(adapter)
    cfg = json.loads((src / "adapter_config.json").read_text())
    if cfg.get("peft_type", "LORA") != "LORA" or cfg.get("use_dora"):
        raise SystemExit("only plain LoRA adapters are supported")
    r, alpha = cfg["r"], cfg["lora_alpha"]
    if cfg.get("rank_pattern") or cfg.get("alpha_pattern"):
        raise SystemExit("rank_pattern/alpha_pattern not supported")
    scale = alpha / (r ** 0.5) if cfg.get("use_rslora") else alpha / r
    w = mx.load(str(src / "adapter_model.safetensors"))
    outw, keys, layers = {}, set(), set()
    for name, t in w.items():
        if ".lora_A." not in name and ".lora_B." not in name:
            raise SystemExit(f"unexpected tensor in adapter: {name}")
        mod = name.split(".lora_")[0]
        if mod.startswith(PEFT_PREFIX):
            mod = mod[len(PEFT_PREFIX):]
        if ".language_model." in mod:
            raise SystemExit("v1.5 (multimodal) adapters are not supported by mlx-lm here; serve with vLLM")
        # mod = model.layers.<i>.<self_attn|mlp>.<x_proj>
        parts = mod.split(".")
        assert parts[0] == "model" and parts[1] == "layers", mod
        layers.add(int(parts[2]))
        keys.add(".".join(parts[3:]))
        leaf = "lora_a" if ".lora_A." in name else "lora_b"
        outw[f"{mod}.{leaf}"] = t.T.astype(mx.float32 if t.dtype == mx.float32 else mx.bfloat16)
    n_layers = max(layers) + 1
    if layers != set(range(n_layers)):
        raise SystemExit("adapter does not cover a contiguous 0..N-1 layer range; not supported")
    dst = Path(out).expanduser()
    dst.mkdir(parents=True, exist_ok=True)
    mx.save_safetensors(str(dst / "adapters.safetensors"), outw)
    mcfg = {"fine_tune_type": "lora", "num_layers": n_layers,
            "lora_parameters": {"rank": r, "scale": scale, "dropout": 0.0, "keys": sorted(keys)},
            "source": {"peft_adapter": str(adapter), "base_model": cfg.get("base_model_name_or_path"),
                       "lora_alpha": alpha, "use_rslora": bool(cfg.get("use_rslora"))}}
    (dst / "adapter_config.json").write_text(json.dumps(mcfg, indent=1))
    print(f"[adapter] {len(outw)} tensors, {n_layers} layers, keys {sorted(keys)}, scale {scale:g} -> {dst}")
    zero_b = [k for k, t in outw.items() if k.endswith("lora_b") and not bool(mx.any(t != 0))]
    if len(zero_b) == sum(k.endswith("lora_b") for k in outw):
        raise SystemExit("all lora_b tensors are zero: the adapter was never trained (wrong checkpoint?)")
    return dst


def mlx_base_for(peft_base: str | None) -> str | None:
    """swiss-ai/Apertus-v1.1-1.5B-Instruct -> swiss-ai/Apertus-v1.1-1.5B-Instruct-MLX-INT4 (the runtime base)."""
    if peft_base and peft_base.startswith("swiss-ai/Apertus-v1.1-") and not peft_base.endswith("-MLX-INT4"):
        return peft_base + "-MLX-INT4"
    return None


def verify_mlx_adapter(base: str, adapter_dir: str | Path) -> None:
    """Load base + adapter exactly like the runtime and check every exported tensor really landed.

    mlx-lm loads adapter weights with strict=False: a key-name mismatch would silently leave the LoRA
    layers at their init (lora_b = 0), i.e. the runtime would run the plain base model with no error."""
    import mlx.core as mx
    from mlx.utils import tree_flatten
    from mlx_lm import load

    adapter_dir = Path(adapter_dir).expanduser()
    saved = mx.load(str(adapter_dir / "adapters.safetensors"))
    model, _ = load(base, adapter_path=str(adapter_dir))
    params = dict(tree_flatten(model.parameters()))
    missing = [k for k in saved if k not in params]
    if missing:
        raise SystemExit(f"[verify] {len(missing)} adapter tensors have no matching parameter in {base}, "
                         f"e.g. {missing[:3]}: the runtime would silently ignore them")
    differ = [k for k, t in saved.items()
              if params[k].shape != t.shape or not mx.allclose(params[k].astype(mx.float32),
                                                                t.astype(mx.float32), atol=1e-3).item()]
    if differ:
        raise SystemExit(f"[verify] {len(differ)} tensors did not load as saved, e.g. {differ[:3]}")
    print(f"[verify] OK: all {len(saved)} adapter tensors load into {base}")


# ------------------------------------------------------------------------------------------------
# B) merge + MLX convert
# ------------------------------------------------------------------------------------------------
def merge(base: str | None, adapter: str, out: str, cpu: bool = False) -> Path:
    import torch
    from peft import PeftModel
    from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer

    src = _local(adapter)
    base = base or _base_of(src)
    dev = "cpu" if cpu or not torch.cuda.is_available() else "cuda"
    if AutoConfig.from_pretrained(base).model_type == "apertus1p5":
        from transformers import AutoModelForImageTextToText as Auto
    else:
        Auto = AutoModelForCausalLM
    # always reload the base in bf16 (also after QLoRA training: never merge into 4-bit weights)
    model = Auto.from_pretrained(base, dtype=torch.bfloat16, device_map=dev)
    model = PeftModel.from_pretrained(model, str(src)).merge_and_unload()
    dst = Path(out).expanduser()
    model.save_pretrained(dst, safe_serialization=True)
    tok = AutoTokenizer.from_pretrained(base)
    tok.save_pretrained(dst)
    if Auto is not AutoModelForCausalLM:  # v1.5: vLLM / transformers also need the processor configs
        from transformers import AutoProcessor
        AutoProcessor.from_pretrained(base).save_pretrained(dst)
    try:
        bdir = _local(base)
        # keep the exact chat template file of the base (byte-identical prompt at runtime)
        if (bdir / "chat_template.jinja").exists():
            shutil.copy(bdir / "chat_template.jinja", dst / "chat_template.jinja")
        # transformers 5 rewrites config.json without top-level rope_theta / rope_scaling (only
        # rope_parameters); mlx-lm's Apertus loader needs them -> restore keys the base config had
        bcfg = json.loads((bdir / "config.json").read_text())
        mcfg = json.loads((dst / "config.json").read_text())
        missing = {k: v for k, v in bcfg.items() if k not in mcfg}
        if missing:
            mcfg.update(missing)
            (dst / "config.json").write_text(json.dumps(mcfg, indent=2, ensure_ascii=False))
            print(f"[merge] restored config keys from base: {sorted(missing)}")
    except Exception as e:  # noqa: BLE001
        print(f"[merge] warn: could not copy template/config keys from base: {e}")
    print(f"[merge] {base} + {adapter} -> {dst}")
    return dst


def official_int4_predicate(path, module, config=None):
    """Same scheme as swiss-ai/Apertus-v1.1-*-Instruct-MLX-INT4: 4 bit / group 64, embeddings + head 6 bit."""
    if not hasattr(module, "to_quantized"):
        return False
    if path in ("model.embed_tokens", "lm_head"):
        return {"bits": 6, "group_size": 64}
    return True


def to_mlx(merged: str, out: str, bits: int = 4, group: int = 64, upload_repo: str | None = None,
           official: bool = True) -> Path:
    from mlx_lm import convert

    dst = Path(out).expanduser()
    convert(hf_path=str(Path(merged).expanduser()), mlx_path=str(dst), quantize=bits > 0,
            q_bits=bits or None, q_group_size=group if bits else None,
            quant_predicate=official_int4_predicate if (official and bits == 4) else None,
            upload_repo=upload_repo)
    tpl = Path(merged).expanduser() / "chat_template.jinja"
    if tpl.exists() and not (dst / "chat_template.jinja").exists():
        shutil.copy(tpl, dst / "chat_template.jinja")
    print(f"[mlx] {merged} -> {dst} ({bits} bit)")
    return dst


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("adapter", help="PEFT adapter -> mlx-lm adapter (for the official MLX-INT4 base)")
    p.add_argument("--adapter", required=True); p.add_argument("--out", required=True)
    p.add_argument("--verify-base", default="auto",
                   help="MLX base to test-load the exported adapter into (default: the official MLX-INT4 of "
                        "the adapter's base; downloads it once, ~1-2.5 GB). 'none' skips the check.")
    p = sub.add_parser("merge", help="merge PEFT adapter into the bf16 base (torch + peft)")
    p.add_argument("--adapter", required=True); p.add_argument("--out", required=True)
    p.add_argument("--base", default=None, help="default: base_model_name_or_path from adapter_config.json")
    p.add_argument("--cpu", action="store_true")
    p = sub.add_parser("mlx", help="merged HF model -> MLX (4 bit like the official INT4 repos)")
    p.add_argument("--merged", required=True); p.add_argument("--out", required=True)
    p.add_argument("--bits", type=int, default=4, help="0 = no quantisation (bf16)")
    p.add_argument("--group", type=int, default=64)
    p.add_argument("--uniform", action="store_true", help="plain mlx_lm -q (embeddings also 4 bit)")
    p.add_argument("--upload-repo", default=None)
    p = sub.add_parser("all", help="merge (CPU ok for 1.5B) + mlx")
    p.add_argument("--adapter", required=True); p.add_argument("--out", required=True)
    p.add_argument("--base", default=None); p.add_argument("--bits", type=int, default=4)
    p.add_argument("--upload-repo", default=None)
    a = ap.parse_args()
    if a.cmd == "adapter":
        dst = peft_to_mlx_adapter(a.adapter, a.out)
        vb = a.verify_base
        if vb == "auto":
            vb = mlx_base_for(json.loads((dst / "adapter_config.json").read_text())["source"]["base_model"])
            if vb is None:
                print("[verify] skipped: unknown base; pass --verify-base <mlx model>")
        if vb and vb != "none":
            verify_mlx_adapter(vb, dst)
    elif a.cmd == "merge":
        merge(a.base, a.adapter, a.out, cpu=a.cpu)
    elif a.cmd == "mlx":
        to_mlx(a.merged, a.out, a.bits, a.group, a.upload_repo, official=not a.uniform)
    else:
        out = Path(a.out).expanduser()
        merged = merge(a.base, a.adapter, str(out.with_name(out.name + "-merged-bf16")), cpu=True)
        to_mlx(str(merged), str(out), a.bits, 64, a.upload_repo)


if __name__ == "__main__":
    main()
