"""JSON profile store. Implements `css_contract.ProfileProvider`. Synthetic people only."""

from __future__ import annotations

import json
from pathlib import Path

from css_contract import Profile

DEFAULT_PATH = Path(__file__).resolve().parent / "profiles.json"


class JsonProfileStore:
    def __init__(self, path: str | Path = DEFAULT_PATH):
        self.path = Path(path)
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self._by_token = {p["token"]: Profile(**p) for p in data["profiles"]}

    async def get(self, token: str) -> Profile | None:
        return self._by_token.get(token)

    def tokens(self) -> list[str]:
        return list(self._by_token)
