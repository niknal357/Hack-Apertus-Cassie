"""Minimal stdlib client with the css_contract `LLM.chat(route, ...)` shape, for the CLI and the eval.

The harness passes its own `deps.llm` instead. Routes follow the contract's environment variables:
  deep -> LLM_NAME, fast -> LLM_FAST_NAME; LLM_BASE_URL, LLM_API_KEY.
"""

from __future__ import annotations

import asyncio
import json
import os
import urllib.request
from typing import Any


class OpenAICompatLLM:
    def __init__(self, base_url: str | None = None, api_key: str | None = None,
                 routes: dict[str, str] | None = None, timeout_s: float = 60.0) -> None:
        self.base_url = (base_url or os.environ["LLM_BASE_URL"]).rstrip("/")
        self._key = api_key or os.environ.get("LLM_API_KEY", "")
        self.routes = routes or {"deep": os.environ.get("LLM_NAME", ""), "fast": os.environ.get("LLM_FAST_NAME", "")}
        self.timeout_s = timeout_s

    async def chat(self, route: str, messages: list[dict[str, Any]], **opts: Any) -> dict[str, Any]:
        model = self.routes.get(route) or route
        body = json.dumps({"model": model, "messages": messages, "stream": False, **opts}).encode()
        req = urllib.request.Request(self.base_url + "/chat/completions", data=body, method="POST",
                                     headers={"Authorization": f"Bearer {self._key}", "Content-Type": "application/json"})
        def send() -> dict[str, Any]:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as r:
                return json.loads(r.read())

        return await asyncio.to_thread(send)
