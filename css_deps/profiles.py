"""JSON profile store. Implements `css_contract.ProfileProvider`. Synthetic people only.

`preferences` of a profile says how the customer likes to be spoken to (`detail_level`, `dialect`). With a
learning store (`css_deps.learning`), what was learned in earlier calls lies on top of it: `get` then
returns the profile the next call should start with. A profile may also carry a `learning_profile`
object itself (the shape the persona lab passes in); it is read the same way.
"""

from __future__ import annotations

import asyncio
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from typing import Any

from css_contract import Profile

from .learning import settings_of

DEFAULT_PATH = Path(__file__).resolve().parent / "profiles.json"


def profile_from_dict(entry: dict[str, Any]) -> Profile:
    """A `Profile` from its JSON entry. A `learning_profile` in the entry lies over its `preferences`."""
    entry = dict(entry)
    learned = settings_of(entry.pop("learning_profile", None))
    profile = Profile(**entry)
    return replace(profile, preferences={**profile.preferences, **learned}) if learned else profile


_LEARNING_POOL = ThreadPoolExecutor(2, thread_name_prefix="learning")


class JsonProfileStore:
    def __init__(self, path: str | Path = DEFAULT_PATH, learning: Any = None):
        self.path = Path(path)
        self.learning = learning  # css_deps.learning.JsonLearningStore, or None: nothing is kept between calls
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self._by_token = {p["token"]: profile_from_dict(p) for p in data["profiles"]}

    def base(self, token: str) -> Profile | None:
        """The profile as it is in the file, without what was learned in calls."""
        return self._by_token.get(token)

    async def get(self, token: str) -> Profile | None:
        profile = self._by_token.get(token)
        if profile is None or self.learning is None:
            return profile
        # the learning file is read off the event loop, on a small pool of its own (not asyncio's default one)
        learned = settings_of(await asyncio.get_running_loop().run_in_executor(_LEARNING_POOL, self.learning.get, token))
        return replace(profile, preferences={**profile.preferences, **learned}) if learned else profile

    def tokens(self) -> list[str]:
        return list(self._by_token)
