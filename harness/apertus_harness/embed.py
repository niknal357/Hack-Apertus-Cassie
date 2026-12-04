"""Optional dense retrieval helper: an open-weights embedding model behind an OpenAI-compatible endpoint.

Embeddings are a helper (allowed by the event rules for open-weights models); Apertus still does the task.
Vectors are cached on disk per model, keyed by a hash of the text, so a corpus is embedded once.
"""

from __future__ import annotations

import hashlib
import threading
import os
import time
from pathlib import Path
from typing import Any

import numpy as np

# query-side instructions recommended by the model cards (documents are embedded without one)
QUERY_PREFIX = {
    "bge_multilingual_gemma2": "<instruct>Given a question, retrieve passages that answer the question.\n<query>",
    "Qwen/Qwen3-Embedding-8B": "Instruct: Given a question, retrieve passages that answer the question\nQuery:",
}


def _key(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:32]


class Embedder:
    def __init__(self, base_url: str, api_key: str, model: str, cache_dir: str | Path = ".cache/embeddings",
                 batch: int = 16, timeout: float = 60.0, sdk: Any = None, limiter=None):
        self.limiter = limiter
        if sdk is None:
            from openai import OpenAI

            sdk = OpenAI(base_url=base_url, api_key=api_key, max_retries=2, timeout=timeout)
        self._sdk, self.model, self.batch = sdk, model, batch
        ns = hashlib.sha256(f"{base_url}|{model}".encode()).hexdigest()[:8]
        self.cache_path = Path(cache_dir) / f"{model.replace('/', '_')}-{ns}.npz"
        self._cache: dict[str, np.ndarray] = {}
        if self.cache_path.exists():
            with np.load(self.cache_path) as z:
                self._cache = {k: z[k] for k in z.files}
        self._dirty = False
        self._lock = threading.RLock()
        self.calls = 0

    def _embed_raw(self, texts: list[str]) -> list[np.ndarray]:
        out: list[np.ndarray] = []
        for i in range(0, len(texts), self.batch):
            part = [t[:8000] for t in texts[i:i + self.batch]]
            for attempt in range(4):
                if self.limiter is not None:
                    self.limiter.acquire()
                try:
                    resp = self._sdk.embeddings.create(model=self.model, input=part)
                    break
                except Exception:  # noqa: BLE001 - flaky network: retry, then surface
                    if attempt == 3:
                        raise
                    time.sleep(3 * 2 ** attempt)
            self.calls += 1
            data = sorted(resp.data, key=lambda d: d.index)
            for d in data:
                v = np.asarray(d.embedding, dtype=np.float32)
                out.append(v / (np.linalg.norm(v) or 1.0))
        return out

    def embed(self, texts: list[str]) -> np.ndarray:
        keys = [_key(t) for t in texts]
        with self._lock:
            todo = [(k, t) for k, t in dict(zip(keys, texts)).items() if k not in self._cache]
        if todo:
            vecs = self._embed_raw([t for _, t in todo])
            with self._lock:
                for (k, _), v in zip(todo, vecs):
                    self._cache[k] = v
                self._dirty = True
                if len(todo) > 1:  # persist corpus batches; single queries are saved at exit/next batch
                    self.save()
        with self._lock:
            return np.stack([self._cache[k] for k in keys])

    def embed_query(self, query: str) -> np.ndarray:
        return self.embed([QUERY_PREFIX.get(self.model, "") + query])[0]

    def save(self) -> None:
        with self._lock:
            if not self._dirty:
                return
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.cache_path.with_name(f"{self.cache_path.stem}.{os.getpid()}-{threading.get_ident()}.tmp.npz")
            np.savez(tmp, **self._cache)
            os.replace(tmp, self.cache_path)
            self._dirty = False


def from_profile(profile, model: str | None = None, cache_dir: str | Path = ".cache/embeddings") -> Embedder | None:
    """Embedder for a profile's endpoint, or None when the route has no embedding model configured."""
    model = model if model is not None else getattr(profile, "embed_model", "")
    key = os.environ.get(profile.key_env)
    if not model or not key:
        return None
    from .client import RateLimiter

    return Embedder(profile.base_url, key, model, cache_dir,
                    limiter=RateLimiter.for_endpoint(profile.base_url, getattr(profile, "rpm", 0)))
