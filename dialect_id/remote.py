"""The dialect classifier as a small HTTP service, so it can run on another computer's GPU.

On the computer with the GPU (torch + transformers, see README.md):

    python -m dialect_id serve --host 100.x.y.z --port 8093     # its Tailscale address; 127.0.0.1 by default

The voicebot (demo-one/backend/main.py) then uses it with ``DIALECT_ID_URL=http://100.x.y.z:8093``: no torch there.

    GET  /health   {"ok": true, "model": "dialect-v5", "labels": [...], "device": "cuda"}
    POST /score    body: one turn as a 16-bit PCM WAV (any rate, mono or stereo)
                   -> {"logprobs": [9 floats] | null, "phonemes": n, "seconds": s, "ms": ms}

Only the per-turn scores travel; the per-call decision (policy.py) stays with the voicebot. Standard library only on
both sides (the server needs the model's own packages).
"""
from __future__ import annotations

import hmac
import io
import json
import os
import threading
import time
import urllib.error
import urllib.request
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import numpy as np

from .model import SAMPLE_RATE, TurnScore
from .policy import CallDialect, Policy

MAX_BODY = 60 * SAMPLE_RATE * 2 * 2 + 1024  # 60 s of 16-bit stereo at 16 kHz is plenty; longer audio is refused
DEFAULT_PORT = 8093


def wav_bytes(wav16k: np.ndarray) -> bytes:
    """Mono float audio at 16 kHz -> 16-bit PCM WAV."""
    x = np.clip(np.asarray(wav16k, dtype=np.float32).reshape(-1), -1, 1)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes((x * 32767).astype("<i2").tobytes())
    return buf.getvalue()


def read_wav(data: bytes) -> np.ndarray:
    """16-bit PCM WAV -> mono float32 at 16 kHz. Raises on anything else."""
    with wave.open(io.BytesIO(data)) as w:
        sr, ch, width = w.getframerate(), w.getnchannels(), w.getsampwidth()
        if width != 2:
            raise ValueError(f"expected 16-bit WAV, got {8 * width}-bit")
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2")
    x = x[: len(x) // ch * ch].reshape(-1, ch).mean(1) / 32768
    if sr != SAMPLE_RATE and len(x):
        m = int(len(x) * SAMPLE_RATE / sr)
        x = np.fft.irfft(np.fft.rfft(x), m) * m / len(x)
    return x.astype(np.float32)


# ------------------------------------------------------------------ server (the computer with the GPU)
def _token() -> str:
    return os.environ.get("DIALECT_ID_TOKEN", "").strip()


def make_server(model: Any, host: str = "127.0.0.1", port: int = DEFAULT_PORT,
                token: str | None = None) -> ThreadingHTTPServer:
    """An HTTP server around a loaded classifier (``dialect_id.load()``). One turn is scored at a time.
    ``token`` (default ``DIALECT_ID_TOKEN``): ``POST /score`` then needs ``Authorization: Bearer <token>``
    (a service behind a public tunnel); ``/health`` stays open."""
    lock = threading.Lock()
    token = _token() if token is None else token.strip()

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"  # keep-alive: the voicebot keeps one connection open

        def _json(self, code: int, body: dict) -> None:
            data = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:  # noqa: N802
            if self.path.rstrip("/") in ("", "/health"):
                self._json(200, {"ok": True, "model": getattr(model, "name", ""), "labels": list(model.labels),
                                 "device": str(getattr(model, "device", ""))})
            else:
                self._json(404, {"error": "not found"})

        def do_POST(self) -> None:  # noqa: N802
            if self.path.rstrip("/") != "/score":
                self._json(404, {"error": "not found"})
                return
            if token and not hmac.compare_digest(self.headers.get("Authorization", "").encode(),
                                                 f"Bearer {token}".encode()):
                self.close_connection = True  # the body is not read: the connection cannot be reused
                self._json(401, {"error": "send Authorization: Bearer <DIALECT_ID_TOKEN>"})
                return
            n = int(self.headers.get("Content-Length") or 0)
            if n <= 0 or n > MAX_BODY:
                self._json(413 if n > MAX_BODY else 400, {"error": "send one turn as a 16-bit WAV, at most 60 s"})
                if n > MAX_BODY:
                    self.close_connection = True
                return
            try:
                x = read_wav(self.rfile.read(n))
            except Exception as e:
                self._json(400, {"error": f"not a 16-bit WAV ({type(e).__name__})"})
                return
            try:
                with lock:
                    s = model.score(x)
            except Exception as e:
                self._json(500, {"error": type(e).__name__})
                return
            self._json(200, {"logprobs": None if s.logprobs is None else [float(v) for v in s.logprobs],
                             "phonemes": s.phonemes, "seconds": s.seconds, "ms": s.ms})

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 (the base class's name)
            if os.environ.get("DIALECT_ID_QUIET") != "1":
                super().log_message(format, *args)

    return ThreadingHTTPServer((host, port), Handler)


def serve(host: str = "127.0.0.1", port: int = DEFAULT_PORT, device: str | None = None) -> None:
    from .model import load
    print(f"dialect-id: loading the model (the phoneme recogniser downloads once, 1.26 GB) ...", flush=True)
    model = load(device=device)
    srv = make_server(model, host, port)
    print(f"dialect-id: {model.name} on {model.device}, listening on http://{host}:{port}  (GET /health, POST /score"
          f"{', bearer token DIALECT_ID_TOKEN' if _token() else ', no token: keep it off public tunnels'})", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


# ------------------------------------------------------------------ client (the voicebot)
def _labels_from_repo() -> tuple[str, ...]:
    """The head's labels from its .json in this repository, so the client needs no network to be built."""
    from . import weights
    meta = weights.entry().meta
    return tuple(json.loads(Path(meta).read_text(encoding="utf-8"))["labels"])


class RemoteDialectID:
    """The ``Classifier`` the pipeline needs, scored by ``python -m dialect_id serve`` on another computer.

    ``score`` raises when the service does not answer within ``timeout_s``: that turn then carries no evidence (the
    pipeline logs it and goes on). The labels come from the head in this repository and are checked against the
    service's on the first answer, so a service with another head is refused instead of mixing up labels."""

    def __init__(self, url: str, timeout_s: float | None = None, labels: tuple[str, ...] | None = None,
                 token: str | None = None):
        self.url = url.rstrip("/")
        self.token = _token() if token is None else token.strip()  # DIALECT_ID_TOKEN: the service's bearer token
        self.timeout_s = timeout_s if timeout_s is not None else float(os.environ.get("DIALECT_ID_TIMEOUT_S") or 3.0)
        self.labels = tuple(labels) if labels is not None else _labels_from_repo()
        self.policy = Policy.most_heard(self.labels)
        self.name = f"remote {self.url}"
        self.device = "remote"
        self._checked = False
        self.last_ok: float | None = None
        self.retry_after_s = float(os.environ.get("DIALECT_ID_RETRY_S") or 30.0)
        self._down_until = 0.0

    @property
    def available(self) -> bool:
        """False for ``retry_after_s`` after a failed request: the pipeline neither asks nor waits meanwhile."""
        return time.monotonic() >= self._down_until

    def _headers(self, **extra: str) -> dict[str, str]:
        h = {"User-Agent": "css-voicebot/1.0", **extra}  # a tunnel in front may refuse Python's default agent
        if self.token:
            h["Authorization"] = f"Bearer {self.token}"
        return h

    def health(self, timeout_s: float | None = None) -> dict:
        req = urllib.request.Request(self.url + "/health", headers=self._headers())
        with urllib.request.urlopen(req, timeout=timeout_s or self.timeout_s) as r:
            h = json.loads(r.read())
        self._check(h.get("labels"))
        self.name = f"{h.get('model') or 'dialect-id'} @ {self.url}"
        self.device = f"remote {h.get('device') or ''}".strip()
        return h

    def _check(self, labels: Any) -> None:
        if labels is not None and tuple(labels) != self.labels:
            raise RuntimeError(f"the service at {self.url} has other labels than this repository's head: {labels}")
        self._checked = True

    def score(self, wav16k: np.ndarray) -> TurnScore:
        try:
            return self._score(wav16k)
        except Exception:
            self._down_until = time.monotonic() + self.retry_after_s
            raise

    def _score(self, wav16k: np.ndarray) -> TurnScore:
        if not self._checked:
            self.health()
        req = urllib.request.Request(self.url + "/score", data=wav_bytes(wav16k), method="POST",
                                     headers=self._headers(**{"Content-Type": "audio/wav"}))
        t = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as r:
                body = json.loads(r.read())
        except urllib.error.HTTPError as e:
            hint = ": set DIALECT_ID_TOKEN to the service's token" if e.code == 401 else ""
            raise RuntimeError(f"dialect-id service HTTP {e.code}{hint}") from e
        lp = body.get("logprobs")
        if lp is not None and len(lp) != len(self.labels):
            raise RuntimeError(f"dialect-id service sent {len(lp)} scores, expected {len(self.labels)}")
        self.last_ok = time.time()
        return TurnScore(None if lp is None else np.asarray(lp, dtype=np.float64), int(body.get("phonemes") or 0),
                         float(body.get("seconds") or 0.0), (time.perf_counter() - t) * 1000)

    def call(self) -> CallDialect:
        return CallDialect(self.labels, self.policy)
