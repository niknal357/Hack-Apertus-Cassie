"""Search methods: BM25 over words or letter groups, dense embeddings, fusion, cross-encoder rerankers.

Everything runs locally (CPU for BM25, GPU for the open-weights embedders and rerankers).
"""
from __future__ import annotations

import collections
import hashlib
import math
import re
import time
from pathlib import Path

import numpy as np

CACHE = Path(__file__).parent / "cache"
CACHE.mkdir(exist_ok=True)

STOP = set("""der die das den dem des ein eine einer eines einem einen und oder aber ist sind war wird werden
ich du er sie es wir ihr mich mir dich dir sich uns euch mein meine meinen meiner dein ihre ihr ihren
zu zum zur im in an am auf aus bei mit nach von vor für über unter um durch als wie wenn dass ob auch
noch nur schon so da dann was wer wo wie viel kann können muss müssen soll sollen darf habe hat haben
hatte gibt geht nicht kein keine man es ja nein doch mal bitte denn weil sehr mehr""".split())

try:
    import Stemmer
    _stem = Stemmer.Stemmer("german").stemWord
except Exception:  # pragma: no cover
    _stem = lambda w: w  # noqa: E731


def _words(text: str) -> list[str]:
    return re.findall(r"[a-zäöüß0-9]+", text.lower().replace("­", ""))


def tok_words(text: str) -> list[str]:
    return [_stem(w) for w in _words(text) if w not in STOP and len(w) > 1]


def tok_grams(text: str, n: int = 4) -> list[str]:
    out = []
    for w in _words(text):
        if w in STOP:
            continue
        w = f"_{w}_"
        out += [w[i:i + n] for i in range(max(1, len(w) - n + 1))]
    return out


def tok_both(text: str) -> list[str]:
    return tok_words(text) + tok_grams(text)


class BM25:
    def __init__(self, docs: list[str], tokenizer, k1=1.2, b=0.75):
        self.tok, self.k1, self.b = tokenizer, k1, b
        toks = [tokenizer(d) for d in docs]
        self.N = len(toks)
        self.dl = np.array([len(t) for t in toks], dtype=np.float32)
        self.avgdl = float(self.dl.mean()) or 1.0
        post: dict[str, dict[int, int]] = collections.defaultdict(dict)
        for i, t in enumerate(toks):
            for w, c in collections.Counter(t).items():
                post[w][i] = c
        self.post = {w: (np.fromiter(p.keys(), np.int32), np.fromiter(p.values(), np.float32)) for w, p in post.items()}
        self.idf = {w: math.log(1 + (self.N - len(p[0]) + 0.5) / (len(p[0]) + 0.5)) for w, p in self.post.items()}

    def scores(self, query: str) -> np.ndarray:
        s = np.zeros(self.N, dtype=np.float32)
        for w, qc in collections.Counter(self.tok(query)).items():
            if w not in self.post:
                continue
            ids, tf = self.post[w]
            norm = tf + self.k1 * (1 - self.b + self.b * self.dl[ids] / self.avgdl)
            s[ids] += self.idf[w] * tf * (self.k1 + 1) / norm
        return s


def top(scores: np.ndarray, k: int) -> list[int]:
    k = min(k, len(scores))
    idx = np.argpartition(-scores, k - 1)[:k]
    return [int(i) for i in idx[np.argsort(-scores[idx])]]


def rrf(rankings: list[list[int]], k: int = 60, weights=None) -> list[int]:
    s = collections.defaultdict(float)
    for j, r in enumerate(rankings):
        w = 1.0 if weights is None else weights[j]
        for rank, i in enumerate(r):
            s[i] += w / (k + rank + 1)
    return sorted(s, key=lambda i: -s[i])


# --------------------------------------------------------------------------------------- dense
EMBEDDERS = {
    # name: (hf id, query prefix, doc prefix, extra kwargs)
    "bge-m3": ("BAAI/bge-m3", "", "", {}),
    "e5-large-instr": ("intfloat/multilingual-e5-large-instruct",
                       "Instruct: Given a customer question to a Swiss health insurer, retrieve the website passage that answers it\nQuery: ", "", {}),
    "qwen3-emb-0.6b": ("Qwen/Qwen3-Embedding-0.6B",
                       "Instruct: Given a customer question to a Swiss health insurer, retrieve the website passage that answers it\nQuery:", "", {}),
    "qwen3-emb-4b": ("Qwen/Qwen3-Embedding-4B",
                     "Instruct: Given a customer question to a Swiss health insurer, retrieve the website passage that answers it\nQuery:", "", {}),
}


class Dense:
    _models: dict = {}

    def __init__(self, name: str, docs: list[str], tag: str):
        import torch
        from sentence_transformers import SentenceTransformer
        self.name = name
        hf, self.qp, dp, kw = EMBEDDERS[name]
        if name not in Dense._models:
            Dense._models[name] = SentenceTransformer(hf, device="cuda", model_kwargs={"torch_dtype": torch.float16}, **kw)
            Dense._models[name].max_seq_length = 512
        self.m = Dense._models[name]
        h = hashlib.md5(("\n\x00".join(docs)).encode()).hexdigest()[:10]
        f = CACHE / f"emb_{name}_{tag}_{h}.npy"
        if f.exists():
            self.E = np.load(f)
        else:
            t = time.time()
            self.E = self.m.encode([dp + d for d in docs], batch_size=32, normalize_embeddings=True,
                                   convert_to_numpy=True, show_progress_bar=False).astype(np.float32)
            np.save(f, self.E)
            print(f"  embedded {len(docs)} chunks with {name} in {time.time() - t:.0f}s", flush=True)

    def encode_queries(self, qs: list[str]) -> np.ndarray:
        return self.m.encode([self.qp + q for q in qs], batch_size=64, normalize_embeddings=True,
                             convert_to_numpy=True, show_progress_bar=False).astype(np.float32)

    def scores_many(self, qs: list[str]) -> np.ndarray:
        return self.encode_queries(qs) @ self.E.T


# --------------------------------------------------------------------------------------- rerankers
class Reranker:
    _cache: dict = {}

    def __init__(self, name: str):
        import torch
        self.name = name
        self.torch = torch
        if name == "bge-reranker-v2-m3":
            from sentence_transformers import CrossEncoder
            key = name
            if key not in Reranker._cache:
                Reranker._cache[key] = CrossEncoder("BAAI/bge-reranker-v2-m3", device="cuda", max_length=512,
                                                    model_kwargs={"torch_dtype": torch.float16})
            self.ce = Reranker._cache[key]
            self.kind = "ce"
        elif name.startswith("qwen3-rerank"):
            from transformers import AutoModelForCausalLM, AutoTokenizer
            hf = {"qwen3-rerank-0.6b": "Qwen/Qwen3-Reranker-0.6B", "qwen3-rerank-4b": "Qwen/Qwen3-Reranker-4B"}[name]
            if name not in Reranker._cache:
                tok = AutoTokenizer.from_pretrained(hf, padding_side="left")
                mod = AutoModelForCausalLM.from_pretrained(hf, torch_dtype=torch.float16).cuda().eval()
                Reranker._cache[name] = (tok, mod)
            self.tok, self.mod = Reranker._cache[name]
            self.yes = self.tok.convert_tokens_to_ids("yes")
            self.no = self.tok.convert_tokens_to_ids("no")
            self.pre = ("<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the "
                        "Instruct provided. Note that the answer can only be \"yes\" or \"no\".<|im_end|>\n<|im_start|>user\n")
            self.suf = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
            self.inst = "Given a customer question to a Swiss health insurer, does this website passage answer it?"
            self.kind = "qwen"
        else:
            raise ValueError(name)

    def score(self, q: str, docs: list[str], batch: int = 16) -> np.ndarray:
        if not docs:
            return np.zeros(0)
        if self.kind == "ce":
            return np.asarray(self.ce.predict([(q, d) for d in docs], batch_size=batch, show_progress_bar=False,
                                              activation_fn=self.torch.nn.Sigmoid()), dtype=np.float32)
        out = []
        for i in range(0, len(docs), batch):
            texts = [f"{self.pre}<Instruct>: {self.inst}\n<Query>: {q}\n<Document>: {d}{self.suf}" for d in docs[i:i + batch]]
            enc = self.tok(texts, padding=True, truncation=True, max_length=640, return_tensors="pt").to("cuda")
            with self.torch.no_grad():
                logits = self.mod(**enc, logits_to_keep=1).logits[:, -1, :]
            pair = self.torch.stack([logits[:, self.no], logits[:, self.yes]], dim=1).float()
            out.append(self.torch.softmax(pair, dim=1)[:, 1].cpu().numpy())
        return np.concatenate(out)
