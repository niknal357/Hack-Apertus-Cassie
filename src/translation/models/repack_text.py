"""Text-only repack of Apertus v1.5 8B (from the training repository, niknal357/apertus-local, swiss-german/pipeline/).

Works on the bf16 release too: keys move from model.language_model.* to model.*, image/audio towers
are dropped, embed/lm_head are trimmed to the 131,072-token text vocabulary, and the result loads
as ApertusForCausalLM with upstream transformers.

    python repack_text.py --source /content/apertus-src --dest /content/apertus-8b-text
"""
import argparse
import json
import math
from pathlib import Path
import re
import shutil
import struct

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--source", type=Path, required=True)
p.add_argument("--dest", type=Path, required=True)
args = p.parse_args()
src, dest = args.source, args.dest
dest.mkdir(parents=True, exist_ok=True)
VOCAB = 131072
TRIM = {"model.language_model.embed_tokens.weight", "lm_head.weight"}

index = json.loads((src / "model.safetensors.index.json").read_text())["weight_map"]
keys = [k for k in index if k.startswith("model.language_model.") or k == "lm_head.weight"]
headers = {}
for name in sorted({index[k] for k in keys}):
    with (src / name).open("rb") as f:
        n = struct.unpack("<Q", f.read(8))[0]
        headers[name] = (8 + n, json.loads(f.read(n)))


def mapped(key):
    return key.replace("model.language_model.", "model.")


def group(key):
    m = re.search(r"\.layers\.(\d+)\.", key)
    return f"layer-{int(m.group(1)):02d}" if m else "outer"


SIZES = {"F8_E4M3": 1, "BF16": 2, "F16": 2, "F32": 4}
# Shards are reused when their size matches; refuse to do that across different sources
marker = dest / "source.json"
ident = {"source": str(src.resolve()), "index_bytes": (src / "model.safetensors.index.json").stat().st_size,
         "config": json.loads((src / "config.json").read_text()).get("_name_or_path", "")}
if marker.exists() and json.loads(marker.read_text()) != ident:
    raise SystemExit(f"{dest} was built from a different source ({marker}); use an empty --dest")
marker.write_text(json.dumps(ident))

groups = {}
for k in keys:
    groups.setdefault(group(k), []).append(k)

weight_map = {}
for gname, gkeys in sorted(groups.items()):
    header = {"__metadata__": {"format": "pt"}}
    plan, offset = [], 0
    for k in sorted(gkeys):
        start, h = headers[index[k]]
        info = h[k]
        shape = list(info["shape"])
        a, b = info["data_offsets"]
        if k in TRIM and shape[0] > VOCAB:
            row = (b - a) // shape[0]
            b = a + row * VOCAB
            shape[0] = VOCAB
        assert b - a == SIZES[info["dtype"]] * math.prod(shape), k
        header[mapped(k)] = {"dtype": info["dtype"], "shape": shape, "data_offsets": [offset, offset + b - a]}
        plan.append((index[k], start + a, b - a))
        offset += b - a
        weight_map[mapped(k)] = gname + ".safetensors"
    encoded = json.dumps(header, separators=(",", ":")).encode()
    encoded += b" " * (-len(encoded) % 8)
    target = dest / (gname + ".safetensors")
    if target.exists() and target.stat().st_size == 8 + len(encoded) + offset:
        continue
    part = target.with_suffix(".partial")
    with part.open("wb") as out:
        out.write(struct.pack("<Q", len(encoded)))
        out.write(encoded)
        for name, pos, length in plan:
            with (src / name).open("rb") as f:
                f.seek(pos)
                while length:
                    chunk = f.read(min(length, 1 << 26))
                    if not chunk:
                        raise IOError(f"{name} is truncated: {length} bytes missing for {gname}")
                    out.write(chunk)
                    length -= len(chunk)
        assert out.tell() == 8 + len(encoded) + offset
    part.replace(target)
    print("wrote", target.name, round(offset / 2**30, 2), "GiB", flush=True)


def dump(name, obj):
    (dest / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1))


cfg = json.loads((src / "config.json").read_text())["text_config"]
cfg.update(architectures=["ApertusForCausalLM"], model_type="apertus", vocab_size=VOCAB, eos_token_id=68)
cfg["rope_theta"] = cfg["rope_parameters"]["rope_theta"]
cfg["rope_scaling"] = cfg["rope_parameters"].copy()
cfg.pop("quantization_config", None)
dump("config.json", cfg)
tok = json.loads((src / "tokenizer.json").read_text())
assert len(tok["model"]["vocab"]) == VOCAB
tok["added_tokens"] = [x for x in tok["added_tokens"] if x["id"] < VOCAB]
dump("tokenizer.json", tok)
tc = json.loads((src / "tokenizer_config.json").read_text())
tc["tokenizer_class"] = "PreTrainedTokenizerFast"
tc["eos_token"] = "<|assistant_end|>"
tc["extra_special_tokens"] = {}
# Named image/audio tokens (image_token, boi_token, ...) are not in the text vocabulary; transformers would
# re-add them as ids >= VOCAB, which llama.cpp's GGUF converter rejects. Chat tokens are unaffected.
known = set(tok["model"]["vocab"]) | {x["content"] for x in tok["added_tokens"]}
for k in [k for k, v in tc.items() if k.endswith("_token") and isinstance(v, str) and v not in known]:
    tc.pop(k)
dump("tokenizer_config.json", tc)
dump("generation_config.json", {"bos_token_id": 1, "eos_token_id": [2, 68, 72], "pad_token_id": 3})
shutil.copyfile(src / "chat_template.jinja", dest / "chat_template.jinja")
dump("model.safetensors.index.json", {"metadata": {}, "weight_map": weight_map})
print("ready", dest, len(weight_map), "tensors", flush=True)
