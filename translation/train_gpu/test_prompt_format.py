"""Training prompt == runtime prompt, byte for byte (CPU only, tokenizer only, no model weights).

  python -m pytest -q test_prompt_format.py                       # tokenizer of Apertus v1.1 0.5B Instruct
  APERTUS_TOK=swiss-ai/Apertus-v1.5-8B python -m pytest -q test_prompt_format.py   # check another base

Checks
- system prompts of prep_real.py (training data) and translator.py (runtime) are identical for all 8 dialects
  and both directions
- the prompt the trainer masks (chatdata.encode) renders to exactly the same string and token ids as
  Translator._prompt_ids (the code the voicebot runs), and as run_eval.py's 0-shot prompt
- the loss covers exactly "<reply><SPECIAL_68>" (reply + end-of-turn), nothing of the prompt
- the chat template / tokenizer of the 0.5B, 1.5B, 4B HF repos and the MLX-INT4 repos are identical
  (so a tokenizer check on the 0.5B covers the bases we train)
"""
from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

HERE = Path(__file__).resolve().parent
T = HERE.parent
for p in (HERE, T / "scripts", T / "eval", T / "runtime"):
    sys.path.insert(0, str(p))

from chatdata import IGNORE, encode  # noqa: E402
from prep_real import DIALECTS as TRAIN_DIALECTS, ex, sys_prompt  # noqa: E402
from dialect_voice.translator import DIALECTS as RT_DIALECTS, Translator, system_prompt  # noqa: E402

TOK_ID = os.environ.get("APERTUS_TOK", "swiss-ai/Apertus-v1.1-0.5B-Instruct")
SAME_TEMPLATE = ["swiss-ai/Apertus-v1.1-1.5B-Instruct", "swiss-ai/Apertus-v1.1-4B-Instruct",
                 "swiss-ai/Apertus-v1.1-1.5B-Instruct-MLX-INT4", "swiss-ai/Apertus-v1.1-4B-Instruct-MLX-INT4"]
CASES = [("de2gsw", d, "Ihre Franchise beträgt 300 Franken.", "Iri Franchise isch 300 Franke.") for d in TRAIN_DIALECTS]
CASES += [("gsw2de", "be", "Mir göh morn uf Bärn.", "Wir gehen morgen nach Bern.")]


@pytest.fixture(scope="module")
def tok():
    from chatdata import load_tokenizer
    return load_tokenizer(TOK_ID)


class MLXLikeTokenizer:
    """What the runtime sees: mlx_lm's TokenizerWrapper forces return_dict=False (transformers 5 returns a
    BatchEncoding from apply_chat_template(tokenize=True) otherwise)."""

    def __init__(self, tok):
        self._t = tok

    def apply_chat_template(self, *a, tokenize=True, **kw):
        kw["return_dict"] = False
        return self._t.apply_chat_template(*a, tokenize=tokenize, **kw)


def runtime_tokenizers(tok):
    out = [("hf+return_dict=False", MLXLikeTokenizer(tok))]
    try:  # the real runtime wrapper, when mlx-lm is installed (Mac venv)
        from huggingface_hub import snapshot_download
        from mlx_lm.utils import load_tokenizer
        p = snapshot_download("swiss-ai/Apertus-v1.1-1.5B-Instruct-MLX-INT4", allow_patterns=["*.json", "*.jinja"])
        out.append(("mlx_lm", load_tokenizer(Path(p))))
    except ImportError:
        pass
    return out


def test_system_prompts_identical():
    assert TRAIN_DIALECTS == RT_DIALECTS
    for d in TRAIN_DIALECTS:
        assert sys_prompt("de2gsw", d) == system_prompt(d, "de2gsw")
        assert sys_prompt("gsw2de", d) == system_prompt(d, "gsw2de")


@pytest.mark.parametrize("direction,d,src,tgt", CASES)
def test_train_prompt_equals_runtime_prompt(tok, direction, d, src, tgt):
    row = ex(direction, d, src, tgt, "test")
    msgs = row["messages"]
    # training: the masked prefix of the encoded example
    e = encode(tok, msgs, max_len=4096)
    n_prompt = sum(1 for l in e["labels"] if l == IGNORE)
    # runtime: the real Translator._prompt_ids, bound to a stub that only has the tokenizer
    for name, rt_tok in runtime_tokenizers(tok):
        rt_ids = Translator._prompt_ids(SimpleNamespace(tok=rt_tok), src, d, direction)
        assert e["input_ids"][:n_prompt] == rt_ids, name
    # string level, byte-identical
    rt_str = tok.apply_chat_template([{"role": "system", "content": system_prompt(d, direction)},
                                      {"role": "user", "content": src}], add_generation_prompt=True, tokenize=False)
    tr_str = tok.apply_chat_template(msgs[:2], add_generation_prompt=True, tokenize=False)
    assert tr_str.encode() == rt_str.encode()
    # supervised part = reply + end-of-turn, nothing else
    target = tok.decode([i for i, l in zip(e["input_ids"], e["labels"]) if l != IGNORE])
    assert target == tgt + "<SPECIAL_68>"
    assert tok.eos_token == "<SPECIAL_68>"


def test_expected_literal_prompt(tok):
    s = tok.apply_chat_template([{"role": "system", "content": system_prompt("be")},
                                 {"role": "user", "content": "Guten Tag."}], add_generation_prompt=True, tokenize=False)
    assert s == ("<s><SPECIAL_61>Übersetze ins Berndeutsch.<SPECIAL_62><SPECIAL_63>Deliberation: disabled\n"
                 "Tool Capabilities: disabled<SPECIAL_64><SPECIAL_65>Guten Tag.<SPECIAL_66><SPECIAL_67>"), repr(s)
    ids = tok.apply_chat_template([{"role": "user", "content": "x"}], add_generation_prompt=True, tokenize=True)
    ids = list(ids["input_ids"] if hasattr(ids, "keys") else ids)
    assert ids.count(tok.bos_token_id) == 1, "BOS must appear once (template adds it; no double BOS)"


def test_eval_prompt_equals_runtime(tok):
    from run_eval import build_messages
    row = ex("de2gsw", "zh", "Guten Tag.", "Grüezi.", "test")
    assert build_messages(row, []) == row["messages"][:2]


def _sha(repo, fname):
    if Path(repo).is_dir():
        return hashlib.sha256((Path(repo) / fname).read_bytes()).hexdigest()
    from huggingface_hub import hf_hub_download
    return hashlib.sha256(Path(hf_hub_download(repo, fname)).read_bytes()).hexdigest()


@pytest.mark.parametrize("repo", SAME_TEMPLATE)
def test_same_template_and_tokenizer_across_bases(repo):
    if "v1.5" in TOK_ID:
        pytest.skip("v1.5 has its own template; only the prompt checks above apply")
    try:
        for f in ("chat_template.jinja", "tokenizer.json"):
            assert _sha(repo, f) == _sha(TOK_ID, f), f"{f} differs between {repo} and {TOK_ID}"
    except OSError as e:  # offline
        pytest.skip(f"hub not reachable: {e}")
