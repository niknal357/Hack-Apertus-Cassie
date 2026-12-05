"""Standard German -> Swiss German with a fine-tuned Apertus served by llama.cpp's ``llama-server``.

The model runs in its own process (any NVIDIA GPU, or the CPU), started with the weights named in
``translation/models/manifest.json`` (``python -m dialect_voice.models serve``). This module only talks HTTP to it,
so the voicebot needs no GPU library and the server may run on another computer of the team.

The prompt must be the one the adapter was trained with, so each prompt format is named (``PROMPTS``) and the
manifest says which one a model uses. Requests are greedy (temperature 0) and keep the server's prompt cache, so the
fixed prefix of the prompt is computed once per server slot. Standard library only: no new dependency.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from typing import Any, Callable

from .translator import TranslationResult

# The 8B adapter's dialect names, exactly as in its training data (apertus-local swiss-german/pipeline/dialects.py).
GSW_NAMES = {"ag": "Aargauerdütsch", "be": "Bärndütsch", "bs": "Baseldytsch", "gr": "Bündnertüütsch",
             "lu": "Luzärnertüütsch", "sg": "Sanggallertüütsch", "vs": "Walliserdiitsch", "zh": "Züritüütsch"}


def apertus_8b_gsw(text: str, dialect: str) -> str:
    """Apertus 8B + LoRA v2 (the team's 8B dialect adapter): Apertus chat template, deliberation and tools
    off, one instruction line with the dialect, then the Standard German sentence. No ``<s>``: llama-server adds the
    BOS itself, and training saw exactly one (a literal ``<s>`` made two and cost 0.6 chrF++ on real text)."""
    if dialect not in GSW_NAMES:
        raise ValueError(f"unknown dialect {dialect!r}; use one of {sorted(GSW_NAMES)}")
    system = "Du übersetzt Hochdeutsch in gesprochenes Schweizerdeutsch."
    code = dialect.upper()
    return (f"<|system_start|>{system}<|system_end|><|developer_start|>Deliberation: disabled\n"
            f"Tool Capabilities: disabled<|developer_end|><|user_start|>"
            f"Übersetze ins Schweizerdeutsche ({code}, {GSW_NAMES[dialect]}):\n{text}"
            f"<|user_end|><|assistant_start|>")


# name -> (prompt builder, stop strings). A new adapter with another training format gets a new entry here and the
# name in its manifest entry ("prompt").
PROMPTS: dict[str, tuple[Callable[[str, str], str], list[str]]] = {
    "apertus-8b-gsw": (apertus_8b_gsw, ["<|assistant_end|>"]),
}


class ServerUnavailable(RuntimeError):
    """The server does not answer, or answers that it is still loading (HTTP 503)."""


def output_limit(text: str) -> int:
    """Tokens a translation of ``text`` may take: about twice what a dialect sentence needs (Swiss German spelling
    takes more tokens than Standard German), so a runaway is cut and flagged ("length"), never a real answer."""
    return min(512, max(48, len(text)))


class LlamaServerTranslator:
    """HTTP client of one ``llama-server`` (its native ``/completion`` endpoint, which takes the prompt as written).

    ``translate_ex(text, dialect, timeout=None) -> TranslationResult`` (``finish_reason`` "length" when the output
    limit cut it), ``translate(...) -> str``, ``health() -> "ok" | "loading" | "down"``, ``adapters() -> list``.
    """

    def __init__(self, url: str, prompt: str = "apertus-8b-gsw", timeout: float = 20.0,
                 opener: Callable[..., Any] | None = None, api_key: str | None = None):
        if prompt not in PROMPTS:
            raise ValueError(f"unknown prompt format {prompt!r}; known: {sorted(PROMPTS)}")
        self.url = url.rstrip("/")
        # TRANSLATOR_API_KEY: the server's `--api-key` (a server behind a public tunnel); sent as a bearer token
        self.api_key = (os.environ.get("TRANSLATOR_API_KEY", "") if api_key is None else api_key).strip()
        self.prompt = prompt
        self.timeout = timeout
        self._open = opener or urllib.request.urlopen  # tests pass a fake

    def _request(self, path: str, body: dict | None, timeout: float) -> Any:
        data = None if body is None else json.dumps(body).encode()
        headers = {"User-Agent": "css-voicebot/1.0"}  # a tunnel in front may refuse Python's default agent
        if data:
            headers["Content-Type"] = "application/json"
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        req = urllib.request.Request(self.url + path, data, headers)
        deadline = time.monotonic() + timeout
        try:
            with self._open(req, timeout=timeout) as r:
                # the socket timeout holds per read: a server that trickles bytes must not keep the thread longer
                body = bytearray()
                while chunk := (r.read1(65536) if hasattr(r, "read1") else r.read(65536)):
                    body += chunk
                    if time.monotonic() > deadline:
                        raise TimeoutError("translator server answered too slowly")
                return json.loads(bytes(body))
        except urllib.error.HTTPError as e:
            if e.code == 503:
                raise ServerUnavailable("translator server is loading") from None
            if e.code == 401:
                raise RuntimeError("translator server HTTP 401: set TRANSLATOR_API_KEY to the server's key") from None
            raise RuntimeError(f"translator server HTTP {e.code}") from None
        except (urllib.error.URLError, ConnectionError) as e:
            raise ServerUnavailable(f"translator server unreachable: {type(e).__name__}") from None

    def translate_ex(self, text: str, dialect: str, timeout: float | None = None) -> TranslationResult:
        build, stop = PROMPTS[self.prompt]
        body = {"prompt": build(text, dialect), "n_predict": output_limit(text), "temperature": 0,
                "cache_prompt": True, "stop": stop}
        t0 = time.perf_counter()
        out = self._request("/completion", body, self.timeout if timeout is None else timeout)
        content = str(out.get("content") or "").strip()
        # one sentence in, one line out: anything after a line break is the model going on by itself
        line = next((ln.strip() for ln in content.splitlines() if ln.strip()), "")
        timings = out.get("timings") or {}
        cut = out.get("stop_type") == "limit" or bool(out.get("truncated"))
        return TranslationResult(line, time.perf_counter() - t0, int(out.get("tokens_evaluated") or 0),
                                 int(timings.get("predicted_n") or 0), bool(timings.get("cache_n")),
                                 "length" if cut else "stop")

    def translate(self, text: str, dialect: str) -> str:
        return self.translate_ex(text, dialect).text

    def health(self, timeout: float = 2.0) -> str:
        try:
            got = self._request("/health", None, timeout)
        except ServerUnavailable as e:
            return "loading" if "loading" in str(e) else "down"
        except Exception:
            return "down"
        return "ok" if (got or {}).get("status") == "ok" else "loading"

    def adapters(self, timeout: float = 2.0) -> list[dict]:
        """The LoRA adapters the server has loaded (path and scale): a server started without ``--lora`` translates
        with the base model, which mostly echoes Standard German."""
        got = self._request("/lora-adapters", None, timeout)
        return got if isinstance(got, list) else []
