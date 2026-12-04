"""Chat-format data -> token ids + labels (loss on the assistant reply only).

Same rows as the MLX pipeline: ``{"messages": [system, user, assistant], "meta": {...}}``
(written by translation/scripts/prep_real.py and prep_mix.py).

Prompt = ``apply_chat_template(messages[:-1], add_generation_prompt=True)``: exactly what the runtime
(translation/runtime/dialect_voice/translator.py) feeds the model. Target = the rest of the full
rendering, i.e. the reply text + the end-of-turn token ``<SPECIAL_68>`` (the EOS), so the model learns
to stop. This mirrors mlx-lm's ``mask_prompt: true``.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

IGNORE = -100


def read_jsonl(path, limit: int = 0, seed: int = 0) -> list[dict]:
    with open(Path(path).expanduser()) as f:
        rows = [json.loads(l) for l in f if l.strip()]
    if limit and limit < len(rows):
        rows = random.Random(seed).sample(rows, limit)
    return rows


def load_tokenizer(model_id):
    """Tokenizer with a chat template (v1.5 may keep the template on the processor) and a pad token.
    Shared by training, eval, back-translation and the prompt-format test, so all see the same template."""
    from transformers import AutoTokenizer
    model_id = str(Path(model_id).expanduser()) if Path(model_id).expanduser().exists() else model_id
    tok = AutoTokenizer.from_pretrained(model_id)
    if not getattr(tok, "chat_template", None):
        from transformers import AutoProcessor
        tok.chat_template = AutoProcessor.from_pretrained(model_id).chat_template
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    return tok


def auto_model_class(model_id):
    """AutoModelForCausalLM for v1.1 ("apertus"), AutoModelForImageTextToText for v1.5 ("apertus1p5")."""
    from transformers import AutoConfig, AutoModelForCausalLM
    if AutoConfig.from_pretrained(model_id).model_type == "apertus1p5":
        from transformers import AutoModelForImageTextToText
        return AutoModelForImageTextToText
    return AutoModelForCausalLM


def eot_id(tok) -> int:
    """End-of-turn token id: <SPECIAL_68> on Apertus v1.1 (= its EOS). Falls back to the tokenizer's EOS if a
    model has no such token (convert_tokens_to_ids would return the unk id and generation would never stop)."""
    i = tok.convert_tokens_to_ids("<SPECIAL_68>")
    if i is None or i == tok.unk_token_id:
        i = tok.eos_token_id
    return i


def inference_dtype(dev: str):
    """bf16 where the GPU supports it, fp16 on older GPUs (T4/V100), fp32 on CPU."""
    import torch
    if not str(dev).startswith("cuda"):
        return torch.float32
    return torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16


def _ids(tok, msgs, gen_prompt: bool) -> list[int]:
    out = tok.apply_chat_template(msgs, add_generation_prompt=gen_prompt, tokenize=True)
    if isinstance(out, dict) or hasattr(out, "keys"):  # some transformers versions return a BatchEncoding
        out = out["input_ids"]
    return list(out)


def encode(tok, messages: list[dict], max_len: int) -> dict | None:
    """Return {"input_ids", "labels"} or None if the row does not fit in max_len / the target is empty.

    Over-long rows are dropped, not truncated: a cut reply has no end-of-turn label and would teach the
    model not to stop (and would make validation loss measure partial replies)."""
    assert messages[-1]["role"] == "assistant", "last message must be the assistant reply"
    prompt = _ids(tok, messages[:-1], gen_prompt=True)
    full = _ids(tok, messages, gen_prompt=False)
    if full[:len(prompt)] != prompt:
        raise ValueError("chat template: prompt tokens are not a prefix of the full conversation "
                         "(tokenisation boundary moved); training would not match the runtime prompt")
    if len(full) > max_len:
        return None
    labels = [IGNORE] * len(prompt) + full[len(prompt):]
    if all(l == IGNORE for l in labels):
        return None
    return {"input_ids": full, "labels": labels}


def encode_rows(tok, rows: list[dict], max_len: int) -> tuple[list[dict], dict]:
    out, stats = [], {"rows": len(rows), "dropped_too_long_or_empty": 0}
    for r in rows:
        e = encode(tok, r["messages"], max_len)
        if e is None:
            stats["dropped_too_long_or_empty"] += 1
            continue
        out.append(e)
    stats["kept"] = len(out)
    if stats["dropped_too_long_or_empty"] > 0.01 * max(1, len(rows)):
        print(f"[data] warn: {stats['dropped_too_long_or_empty']} of {len(rows)} rows dropped "
              f"(longer than --max-len {max_len} tokens); raise --max-len", flush=True)
    if out:
        lens = sorted(len(e["input_ids"]) for e in out)
        stats["len_p50"], stats["len_p99"], stats["len_max"] = (lens[len(lens) // 2],
                                                                lens[int(len(lens) * .99)], lens[-1])
    return out, stats


class Collator:
    """Right-pad a batch (training is causal LM with explicit labels; padding side doesn't matter)."""

    def __init__(self, pad_id: int, multiple_of: int = 8):
        self.pad_id, self.m = pad_id, multiple_of

    def __call__(self, batch):
        import torch
        n = max(len(b["input_ids"]) for b in batch)
        n = (n + self.m - 1) // self.m * self.m
        ids = torch.full((len(batch), n), self.pad_id, dtype=torch.long)
        lab = torch.full((len(batch), n), IGNORE, dtype=torch.long)
        att = torch.zeros((len(batch), n), dtype=torch.long)
        for i, b in enumerate(batch):
            k = len(b["input_ids"])
            ids[i, :k] = torch.tensor(b["input_ids"])
            lab[i, :k] = torch.tensor(b["labels"])
            att[i, :k] = 1
        return {"input_ids": ids, "labels": lab, "attention_mask": att}
