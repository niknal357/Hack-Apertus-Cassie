"""Local Standard German <-> Swiss German translator (Apertus v1.1 + LoRA via mlx-lm).

The prompt format must match training (translation/scripts/prep_real.py):
chat template, system ``Übersetze ins <Dialektname>.`` (de2gsw) or ``Übersetze ins Hochdeutsche.``
(gsw2de), user = source text, greedy decoding, stop at end of turn.
"""

from __future__ import annotations

import copy
import os
import threading
import time
import warnings
from dataclasses import dataclass

DIALECTS = {"ag": "Aargauerdeutsch", "be": "Berndeutsch", "bs": "Baseldeutsch", "gr": "Bündnerdeutsch",
            "lu": "Luzerndeutsch", "sg": "St. Galler Deutsch", "vs": "Walliserdeutsch", "zh": "Zürichdeutsch"}

DEFAULT_MODEL = "swiss-ai/Apertus-v1.1-1.5B-Instruct-MLX-INT4"
DEFAULT_ADAPTER = os.path.expanduser("~/apertus-data/adapters/1.5b-mix")


def system_prompt(dialect: str, direction: str = "de2gsw") -> str:
    if direction == "de2gsw":
        if dialect not in DIALECTS:
            raise ValueError(f"unknown dialect {dialect!r}; use one of {sorted(DIALECTS)}")
        return f"Übersetze ins {DIALECTS[dialect]}."
    if direction == "gsw2de":
        return "Übersetze ins Hochdeutsche."
    raise ValueError(f"unknown direction {direction!r}")


def resolve_adapter(adapter_path: str | None) -> str | None:
    """Which LoRA adapter to load.

    - a path (``~`` is expanded): must contain ``adapters.safetensors``, else FileNotFoundError
    - ``None`` (default): ``DEFAULT_ADAPTER`` if it has ``adapters.safetensors``, else the base model
      with a warning (the base 1.5B mostly echoes Standard German)
    - ``""`` / ``False``: base model on purpose, no warning
    """
    if adapter_path is None:
        if os.path.exists(os.path.join(DEFAULT_ADAPTER, "adapters.safetensors")):
            return DEFAULT_ADAPTER
        warnings.warn(f"no adapter given and none at {DEFAULT_ADAPTER}: using the BASE model "
                      "(it mostly echoes Standard German). Pass adapter_path='' to silence this.",
                      stacklevel=3)
        return None
    if not adapter_path:
        return None
    path = os.path.expanduser(str(adapter_path))
    if not os.path.exists(os.path.join(path, "adapters.safetensors")):
        raise FileNotFoundError(f"no adapters.safetensors in {path}")
    return path


@dataclass
class TranslationResult:
    text: str
    seconds: float
    prompt_tokens: int
    output_tokens: int
    cached_prefix: bool
    finish_reason: str | None = None    # "stop" (end of turn) | "length" (hit max_tokens)


class Translator:
    """One resident model; calls are serialised with a lock (MLX is not re-entrant)."""

    def __init__(self, model: str = DEFAULT_MODEL, adapter_path: str | None = None,
                 prefix_cache: bool = True, max_ratio: float = 2.5, min_tokens: int = 24):
        """``adapter_path``: see ``resolve_adapter`` (None = default adapter if present, '' = base)."""
        from mlx_lm import load

        adapter_path = resolve_adapter(adapter_path)
        self.model_id, self.adapter_path = model, adapter_path
        self.model, self.tok = load(model, adapter_path=adapter_path)
        self.lock = threading.Lock()
        self.prefix_cache = prefix_cache
        self.max_ratio, self.min_tokens = max_ratio, min_tokens
        self._prefix: dict[tuple[str, str], tuple[list[int], list]] = {}
        self.last: TranslationResult | None = None

    # -- prompt -------------------------------------------------------------------------
    def _prompt_ids(self, text: str, dialect: str, direction: str) -> list[int]:
        msgs = [{"role": "system", "content": system_prompt(dialect, direction)},
                {"role": "user", "content": text.strip()}]
        return list(self.tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=True))

    def _prefix_for(self, dialect: str, direction: str) -> tuple[list[int], list]:
        """KV cache of the fixed part of the prompt (everything before the user text)."""
        key = (dialect if direction == "de2gsw" else "*", direction)
        if key not in self._prefix:
            import mlx.core as mx
            from mlx_lm.models.cache import make_prompt_cache

            a = self._prompt_ids("A", dialect, direction)
            b = self._prompt_ids("B", dialect, direction)
            n = next(i for i, (x, y) in enumerate(zip(a, b)) if x != y)
            ids = a[:n]
            cache = make_prompt_cache(self.model)
            self.model(mx.array(ids)[None], cache=cache)
            mx.eval([c.state for c in cache])
            self._prefix[key] = (ids, cache)
        return self._prefix[key]

    # -- public -------------------------------------------------------------------------
    def translate(self, text: str, dialect: str, direction: str = "de2gsw") -> str:
        return self.translate_ex(text, dialect, direction).text

    def translate_ex(self, text: str, dialect: str, direction: str = "de2gsw",
                     max_tokens: int | None = None) -> TranslationResult:
        from mlx_lm import stream_generate
        from mlx_lm.sample_utils import make_sampler

        if not text.strip():
            return TranslationResult("", 0.0, 0, 0, False, "stop")
        with self.lock:
            t0 = time.perf_counter()
            ids = self._prompt_ids(text, dialect, direction)
            src_tokens = len(self.tok.encode(text, add_special_tokens=False))
            limit = max_tokens or max(self.min_tokens, int(src_tokens * self.max_ratio))
            kwargs = {}
            cached = False
            if self.prefix_cache:
                pids, pcache = self._prefix_for(dialect, direction)
                if ids[:len(pids)] == pids:
                    kwargs["prompt_cache"] = copy.deepcopy(pcache)
                    ids = ids[len(pids):]
                    cached = True
            out, n, finish = [], 0, None
            for r in stream_generate(self.model, self.tok, ids, max_tokens=limit,
                                     sampler=make_sampler(temp=0.0), **kwargs):
                out.append(r.text)
                n += 1
                if r.finish_reason:
                    finish = r.finish_reason
                    break
            if finish is None and n >= limit:
                finish = "length"
            res = TranslationResult(_clean("".join(out)), time.perf_counter() - t0,
                                    len(ids), n, cached, finish)
            self.last = res
            return res

    def warmup(self, dialects=("be",)) -> None:
        for d in dialects:
            self.translate("Guten Tag.", d)


def _clean(s: str) -> str:
    s = s.strip()
    for tag in ("<SPECIAL_68>", "</s>"):
        s = s.replace(tag, "")
    return s.strip()
