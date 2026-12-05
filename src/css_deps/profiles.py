"""JSON profile store. Implements `css_contract.ProfileProvider`. Synthetic people only.

`preferences` of a profile says how the customer likes to be spoken to (`detail_level`, `dialect`). With a
learning store (`css_deps.learning`), what was learned in earlier calls lies on top of it: `get` then
returns the profile the next call should start with. A profile may also carry a `learning_profile`
object itself (the shape the persona lab passes in); it is read the same way.

The harness's learning profile (`save_preferences`, after a call the customer agreed to keep) goes into the same
learning store: there is one file, and one way to look at it and to empty it (`python -m css_deps`).
`delete_preferences` removes everything that was learned about a customer. Without a learning store nothing is kept.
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
    profile, learned = _split(entry)
    return replace(profile, preferences={**profile.preferences, **learned}) if learned else profile


def _split(entry: dict[str, Any]) -> tuple[Profile, dict[str, Any]]:
    """The profile without what was learned, and what was learned (the entry's `learning_profile`)."""
    entry = dict(entry)
    learned = settings_of(entry.pop("learning_profile", None))
    return Profile(**entry), learned


_LEARNING_POOL = ThreadPoolExecutor(2, thread_name_prefix="learning")


async def _off_loop(fn: Any, *args: Any) -> Any:
    """The learning file is read and written off the event loop, on a small pool of its own (not asyncio's default)."""
    return await asyncio.get_running_loop().run_in_executor(_LEARNING_POOL, fn, *args)


class JsonProfileStore:
    def __init__(self, path: str | Path = DEFAULT_PATH, learning: Any = None):
        self.path = Path(path)
        self.learning = learning  # css_deps.learning.JsonLearningStore, or None: nothing is kept between calls
        data = json.loads(self.path.read_text(encoding="utf-8"))
        split = {p["token"]: _split(p) for p in data["profiles"]}
        self._by_token = {t: p for t, (p, _) in split.items()}
        self._embedded = {t: learned for t, (_, learned) in split.items() if learned}  # can be deleted, like the rest

    def base(self, token: str) -> Profile | None:
        """The profile as it is in the file, without what was learned in calls."""
        profile, learned = self._by_token.get(token), self._embedded.get(token)
        return replace(profile, preferences={**profile.preferences, **learned}) if profile is not None and learned else profile

    async def get_base(self, token: str) -> Profile | None:
        """For a caller who has not agreed to a stored learning profile: the learning file is not read."""
        return self.base(token)

    async def get(self, token: str) -> Profile | None:
        profile = self.base(token)
        if profile is None or self.learning is None:
            return profile
        learned = settings_of(await _off_loop(self.learning.get, token))
        return replace(profile, preferences={**profile.preferences, **learned}) if learned else profile

    async def save_preferences(self, token: str, preferences: dict) -> None:
        """The harness's learning profile after a call. The harness calls this only with the customer's consent."""
        if token in self._by_token and self.learning is not None:
            await _off_loop(self.learning.remember_all, token, dict(preferences), "call")

    async def delete_preferences(self, token: str) -> None:
        """Consent withdrawn: everything learned about this customer goes, also what their profile entry carried."""
        self._embedded.pop(token, None)
        if self.learning is not None:
            await _off_loop(self.learning.forget, token)

    def tokens(self) -> list[str]:
        return list(self._by_token)
