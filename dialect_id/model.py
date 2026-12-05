"""Inference: one turn's audio (16 kHz mono float32) -> calibrated log-probabilities over the classifier's labels.

Inference steps:

    audio -> XLSR-53 espeak phoneme recogniser (greedy CTC, 30 s windows)
          -> our phoneme 1-3-gram TF-IDF + logistic regression (8 dialects + "Other")
          -> / temperature -> log-softmax

torch and transformers are imported only by ``PhonemeRecognizer``: the head and the policy need numpy alone, so the
tests run without them.
"""
from __future__ import annotations

import itertools
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Protocol

import numpy as np

from .policy import CallDialect, Policy

SAMPLE_RATE = 16000
MIN_SAMPLES = SAMPLE_RATE // 2  # < 0.5 s: no usable evidence (and too short for the conv front end)
WINDOW_SAMPLES = 30 * SAMPLE_RATE


class PhonemeNgramClassifier:
    """Our head. ``meta``: the model's .json (labels, vocab, ngram, temperature, policy); ``weights``: its .npz."""

    def __init__(self, weights: Path, meta: Path):
        with open(meta, encoding="utf-8") as f:
            self.meta: dict[str, Any] = json.load(f)
        with np.load(weights, allow_pickle=False) as z:
            self.idf, self.coef, self.b = z["idf"], z["coef"], z["intercept"]
        self.vocab = {t: i for i, t in enumerate(self.meta["vocab"])}
        self.labels: tuple[str, ...] = tuple(self.meta["labels"])
        self.nmin, self.nmax = self.meta["ngram"]
        self.temperature = float(self.meta["temperature"])
        self.policy = Policy.from_meta(self.meta["policy"])
        self.version = str(self.meta.get("version", ""))
        if self.coef.shape != (len(self.labels), len(self.vocab)):
            raise ValueError(f"head shape {self.coef.shape} does not fit {len(self.labels)} labels x {len(self.vocab)} n-grams")

    def logits(self, phon: str) -> np.ndarray | None:
        """None when the phoneme string contains no known n-gram (no evidence)."""
        t = phon.split()
        cnt: dict[int, int] = {}
        for n in range(self.nmin, self.nmax + 1):
            for g in zip(*[t[i:] for i in range(n)]):
                j = self.vocab.get(" ".join(g))
                if j is not None:
                    cnt[j] = cnt.get(j, 0) + 1
        if not cnt:
            return None
        idx = np.fromiter(cnt, int)
        val = (1 + np.log(np.fromiter(cnt.values(), float))) * self.idf[idx]
        val /= np.linalg.norm(val) + 1e-12
        return self.coef[:, idx] @ val + self.b

    def logprobs(self, phon: str) -> np.ndarray | None:
        z = self.logits(phon)
        if z is None:
            return None
        z = z / self.temperature
        return z - np.log(np.exp(z - z.max()).sum()) - z.max()


class PhonemeRecognizer:
    """The pretrained front end: 16 kHz audio -> space-separated espeak phonemes (greedy CTC)."""

    def __init__(self, repo: str, revision: str | None = None, device: str | None = None):
        import torch
        from transformers import Wav2Vec2FeatureExtractor, Wav2Vec2ForCTC

        self.torch = torch
        self.dev = device or ("cuda" if torch.cuda.is_available() else "cpu")
        offline = os.environ.get("HF_HUB_OFFLINE") == "1"
        self.fe = Wav2Vec2FeatureExtractor.from_pretrained(repo, revision=revision, local_files_only=offline)
        m = Wav2Vec2ForCTC.from_pretrained(repo, revision=revision, local_files_only=offline).eval()
        self.model = (m.half() if str(self.dev).startswith("cuda") else m).to(self.dev)
        vocab = m.config.id2label if m.config.id2label and len(m.config.id2label) > 2 else None
        if vocab is None:
            from huggingface_hub import hf_hub_download
            with open(hf_hub_download(repo, "vocab.json", revision=revision, local_files_only=offline),
                      encoding="utf-8") as f:
                vocab = {v: k for k, v in json.load(f).items()}
        self.id2tok = {int(k): v for k, v in vocab.items()}

    def __call__(self, wav16k: np.ndarray) -> str:
        out: list[str] = []
        for s in range(0, len(wav16k), WINDOW_SAMPLES):
            seg = wav16k[s: s + WINDOW_SAMPLES]
            if len(seg) < MIN_SAMPLES:
                break
            x = self.fe(seg, sampling_rate=SAMPLE_RATE, return_tensors="pt").input_values.to(self.dev)
            if str(self.dev).startswith("cuda"):
                x = x.half()
            with self.torch.no_grad():
                ids = self.model(x).logits.argmax(-1)[0].tolist()
            out += [self.id2tok[i] for i, _ in itertools.groupby(ids)
                    if self.id2tok[i] not in ("<pad>", "<s>", "</s>", "<unk>")]
        return " ".join(out)


@dataclass(frozen=True)
class TurnScore:
    """One turn. ``logprobs`` is None when the turn carries no evidence (too short, no known phonemes)."""
    logprobs: np.ndarray | None
    phonemes: int
    seconds: float
    ms: float


class Classifier(Protocol):
    """What the pipeline needs; tests stand in a fake."""
    labels: tuple[str, ...]
    policy: Policy
    name: str

    def score(self, wav16k: np.ndarray) -> TurnScore: ...

    def call(self) -> CallDialect: ...


class DialectID:
    """The real classifier: ``recognize`` (audio -> phoneme string) + our head."""

    def __init__(self, head: PhonemeNgramClassifier, recognize: Callable[[np.ndarray], str], name: str = "",
                 device: str = ""):
        self.head, self.recognize = head, recognize
        # the pipeline's rule (policy.py): the dialect heard most over the whole call; head.policy is the research one
        self.labels, self.policy = head.labels, Policy.most_heard(head.labels)
        self.name, self.device = name or head.version, device

    def score(self, wav16k: np.ndarray) -> TurnScore:
        t = time.perf_counter()
        x = np.clip(np.asarray(wav16k, dtype=np.float32).reshape(-1), -1, 1)
        if len(x) < MIN_SAMPLES:
            return TurnScore(None, 0, len(x) / SAMPLE_RATE, 0.0)
        phon = self.recognize(x)
        return TurnScore(self.head.logprobs(phon), len(phon.split()), len(x) / SAMPLE_RATE,
                         (time.perf_counter() - t) * 1000)

    def call(self) -> CallDialect:
        return CallDialect(self.labels, self.policy)


def load(name: str | None = None, device: str | None = None, fetch: bool = True) -> DialectID:
    """The manifest's model (``DIALECT_ID_MODEL``, else its default): head fetched if missing (2.8 MB, sha256
    checked), front end from the Hugging Face cache (downloaded on first use: 1.26 GB) at the pinned revision."""
    from . import weights

    e = weights.fetch(name) if fetch else weights.entry(name)
    head = PhonemeNgramClassifier(e.head, e.meta)
    if head.meta.get("phoneme_model") not in (None, e.front_end.repo):
        raise ValueError(f"the head was trained on {head.meta['phoneme_model']}, the manifest names {e.front_end.repo}")
    rec = PhonemeRecognizer(e.front_end.repo, e.front_end.revision, device)
    did = DialectID(head, rec, name=e.name, device=rec.dev)
    did.score(np.zeros(SAMPLE_RATE, np.float32))  # warm-up: the first pass allocates
    return did
