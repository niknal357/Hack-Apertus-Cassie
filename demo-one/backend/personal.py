"""User customization for the harness engine: Cassie adapts to the caller. The caller sets nothing.

There is no control on the screen and no setting a caller can choose. Two things adapt:

- the detail level (`simple` / `normal` / `fast`): the harness's own knob (`session.detail`). It changes how
  simply and how briefly Apertus explains.
- the dialect: the bridge's (translator and voice).

The detail level, strongest first:

1. `said`: what the caller asks for in words in this call ("einfacher bitte", "kürzer"). The harness hears it
   and changes its level; `heard` picks that up after the turn.
2. `remembered`: what the same logged-in customer asked for in an earlier call (`css_deps.learning`), if they
   agreed to have it kept (`consent`: the opt-in on the screen, off until they say yes).
3. `profile`: the customer's myCSS profile (`preferences.detail_level` in `css_deps/profiles.json`).
4. How the caller talks in this call, and only while nothing above says anything (`noticed`):
   - `repeats`: they asked to hear an answer again in two turns -> `simple`;
   - `interrupts`: they cut two answers short by talking over them -> `fast`.
   Whichever comes first, once per call.
5. `default`: `normal`.

Only what a logged-in customer said (1) is kept for their next call, and only with their consent: one setting,
never words from the call and never what was guessed from how they talk. Without consent nothing is read from the
learning file and nothing is written to it. For an anonymous caller nothing is kept.

The dialect, strongest first: the one the page names itself (`config.dialect`: `?dialect=` in the address, a
setting of the demo, not a control in the page), a dialect kept for the customer (none is written today: the
place for a dialect detected from the audio), the profile's (`preferences.dialect`), the server's default.

This class only decides. bridge.py feeds the harness and switches the voice; main.py passes `config` on.
"""

from __future__ import annotations

import asyncio
from typing import Any

from css_deps.learning import DETAIL_LEVELS, settings_of

# how often a sign must show in one call before Cassie adapts to it, and the level it leads to
SIGNS = {"repeats": (2, "simple"), "interrupts": (2, "fast")}


class Personal:
    def __init__(self, profiles: Any, dialects: tuple[str, ...], home: str | None = None, adapt: bool = True,
                 pool: Any = None):
        self.pool = pool    # the thread pool the learning file is read on at a login (None: asyncio's own)
        self.consent = False  # the customer's yes to keeping how they like things explained (asked on the screen)
        self.profiles = profiles  # css_contract.ProfileProvider, or None (tests): everyone is anonymous
        self.learning = getattr(profiles, "learning", None)  # css_deps.learning.JsonLearningStore, or None
        self.dialects = dialects
        self.home = home    # the dialect the connection started with (the server's default)
        self.adapt = adapt  # False: the signs of 4. are ignored (BRIDGE_ADAPT=0)
        self.token: str | None = None
        self.customer: str | None = None
        self.base: dict[str, str] = {}     # the profile's own preferences
        self.learned: dict[str, str] = {}  # what the customer asked for in calls
        self.detail = "normal"
        self.detail_from = "default"
        self.dialect_from = "default"
        self.seen: dict[str, set[int]] = {}  # the turns of this call in which each sign showed

    @property
    def remembers(self) -> bool:
        return self.consent and self.customer is not None and self.learning is not None

    def _settings(self, raw: Any) -> dict[str, str]:
        found = settings_of(raw)
        if found.get("dialect") not in self.dialects:
            found.pop("dialect", None)  # a dialect we have no voice for
        return found

    async def login(self, token: str | None) -> None:
        """A new harness session (a call, a login, a reset): read what is known about the caller."""
        self.token, self.customer, self.base, self.learned, self.seen = token or None, None, {}, {}, {}
        profile = None
        if self.token and self.profiles is not None:
            try:
                base = getattr(self.profiles, "base", None)  # the profile without what calls taught
                profile = base(self.token) if callable(base) else await asyncio.wait_for(self.profiles.get(self.token), 3.0)
            except Exception:
                profile = None
        if profile is not None:
            self.customer = getattr(profile, "display_name", None) or self.token
            self.base = self._settings(getattr(profile, "preferences", None))
            if self.learning is not None and self.consent:
                # a file read: not on the event loop, which every call shares
                kept = await asyncio.get_running_loop().run_in_executor(self.pool, self.learning.get, self.token)
                self.learned = self._settings(kept)
        # the level the harness session starts with (the harness reads the same from the profile it is given)
        if "detail_level" in self.learned:
            self.detail, self.detail_from = self.learned["detail_level"], "remembered"
        elif "detail_level" in self.base:
            self.detail, self.detail_from = self.base["detail_level"], "profile"
        else:
            self.detail, self.detail_from = "normal", "default"

    def dialect(self, page_dialect: str | None) -> str | None:
        """The dialect to speak, or None to stay. `page_dialect`: the one the page names itself, if any."""
        if page_dialect in self.dialects:
            self.dialect_from = "page"
            return page_dialect
        for source, known in (("remembered", self.learned), ("profile", self.base)):
            if "dialect" in known:
                self.dialect_from = source
                return known["dialect"]
        self.dialect_from = "default"
        return self.home  # e.g. after a logout: not the dialect of the customer before

    def heard(self, detail: Any, keep: bool = True) -> bool:
        """After a turn: the harness's level. True when the caller changed it in words; it is then kept (with
        `keep=False` the caller writes it later with `keep_level`, off the event loop)."""
        if detail not in DETAIL_LEVELS or detail == self.detail:
            return False
        self.detail, self.detail_from = detail, "said"
        if keep and self.remembers and self.token:
            self.learned = self.keep_level(self.token, detail)
        return True

    def keep_level(self, token: str, detail: str) -> dict[str, str]:
        """Write the level for `token` (the customer of the turn, named when it was heard) and return what is now
        kept for them. Changes nothing on this object, so it may run on another thread."""
        return self._settings(self.learning.remember(token, "detail_level", detail, "said"))

    def noticed(self, sign: str, turn: int) -> str | None:
        """A sign of how the caller talks showed in `turn` (`repeats`, `interrupts`). Returns the level to give
        the harness when it is time to adapt, else None. Never kept beyond the call."""
        if sign not in SIGNS:
            return None
        times, level = SIGNS[sign]
        if not self.adapt or self.detail_from != "default":
            return None  # nothing to decide any more: no turn is kept
        turns = self.seen.setdefault(sign, set())
        turns.add(turn)
        if len(turns) < times:
            return None  # once decided, the check above returns first: the set never grows past `times`
        self.detail, self.detail_from = level, sign
        return level

    def state(self) -> dict[str, Any]:
        """For the log and the tests: settings and where they come from. No name, nothing the caller said."""
        return dict(detail_level=self.detail, detail_from=self.detail_from, dialect_from=self.dialect_from,
                    logged_in=self.customer is not None)
