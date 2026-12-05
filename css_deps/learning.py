"""What Cassie keeps about how a customer likes to be spoken to, from one call to the next.

One small JSON file. Per customer (`user_id`: the profile token) it holds a `learning_profile`: a few
settings, never words from a call, never health or account data.

    {"lea": {"detail_level": "simple", "from": {"detail_level": "said"},
             "updated_at": "2026-12-05T01:30:00+01:00"}}

- `detail_level`: `simple` / `normal` / `fast`, as in `SessionConfig.detail_level`. Kept when the customer
  asked for it in words ("einfacher bitte", "kürzer"): `from` says `said`.
- `dialect`: the code of a dialect (`bs`, `zh`, ...). Nothing writes it today; it is the place for a dialect
  detected from the audio.

`JsonProfileStore(learning=...)` lays these over the `preferences` of the customer's profile, so the
harness starts the next call where the last one ended. Anonymous callers have no `user_id`: nothing is
kept for them. Customers cannot set anything themselves.

The file is outside the repository by default (`CSS_LEARNING_PATH`, else `~/apertus-data/runs/learning.json`).
Look at it or empty it, for example before a demo:

    python -m css_deps              # prints what is kept
    python -m css_deps forget lea   # one customer
    python -m css_deps forget       # everyone
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import threading
from contextlib import contextmanager
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

try:
    import fcntl  # Linux (Azure) and macOS; without it only the lock within one process holds
except ImportError:  # pragma: no cover
    fcntl = None

DETAIL_LEVELS = ("simple", "normal", "fast")
SETTINGS = ("detail_level", "dialect")
_DIALECT = re.compile(r"[a-z]{2}")


def default_path() -> Path:
    return Path(os.environ.get("CSS_LEARNING_PATH") or Path.home() / "apertus-data" / "runs" / "learning.json")


def valid(setting: str, value: Any) -> bool:
    if setting == "detail_level":
        return value in DETAIL_LEVELS
    if setting == "dialect":
        return isinstance(value, str) and _DIALECT.fullmatch(value) is not None
    return False


def settings_of(learning_profile: Any) -> dict[str, str]:
    """The valid settings of a `learning_profile`, without `from` and `updated_at`. Anything else is dropped."""
    if not isinstance(learning_profile, dict):
        return {}
    return {k: learning_profile[k] for k in SETTINGS if valid(k, learning_profile.get(k))}


class JsonLearningStore:
    def __init__(self, path: str | Path | None = None, now: Callable[[], datetime] | None = None):
        self.path = Path(path) if path is not None else default_path()
        self._now = now or (lambda: datetime.now().astimezone())
        self._lock = threading.Lock()
        self._data: dict[str, dict[str, Any]] = {}

    def _read(self) -> dict[str, dict[str, Any]]:
        """The file as it is now. Read before every use: it is tiny, and `python -m css_deps forget` must also
        reach a server that is running."""
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}  # no file yet, or an unreadable one: start empty, the next change writes a good one
        return {str(k): v for k, v in data.items() if isinstance(v, dict)} if isinstance(data, dict) else {}

    def _write(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # a file name of its own: two writers never share (and move away) one temporary file
        fd, tmp = tempfile.mkstemp(prefix=self.path.name + ".", suffix=".tmp", dir=self.path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(json.dumps(self._data, ensure_ascii=False, indent=1, sort_keys=True))
            os.replace(tmp, self.path)  # a reader never sees half a file
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise

    @contextmanager
    def _changing(self):
        """One change at a time: the thread lock within this process, a lock file across the processes that share
        the file (several pipeline instances), so no change overwrites another's."""
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path.with_name(self.path.name + ".lock"), "a") as lock:
                if fcntl is not None:
                    fcntl.flock(lock, fcntl.LOCK_EX)
                try:
                    self._data = self._read()
                    yield
                finally:
                    if fcntl is not None:
                        fcntl.flock(lock, fcntl.LOCK_UN)

    def get(self, user_id: str) -> dict[str, Any]:
        """The customer's `learning_profile` (a copy), or {} when nothing is kept. No lock: the file is only ever
        replaced whole, so a read sees the old or the new one."""
        return json.loads(json.dumps(self._read().get(user_id, {})))

    def remember(self, user_id: str, setting: str, value: str, source: str = "said") -> dict[str, Any]:
        """Keep one setting. An unknown setting or value changes nothing. Returns the `learning_profile`. A file
        that cannot be written is reported and the call goes on: a lost setting never breaks a turn."""
        if user_id and valid(setting, value):
            try:
                with self._changing():
                    entry = self._data.setdefault(user_id, {})
                    entry[setting] = value
                    entry.setdefault("from", {})[setting] = source
                    entry["updated_at"] = self._now().isoformat(timespec="seconds")
                    self._write()
            except OSError as e:
                print(f"learning: could not keep {setting} ({type(e).__name__})", flush=True)
        return self.get(user_id)

    def forget(self, user_id: str) -> None:
        with self._changing():
            if self._data.pop(user_id, None) is not None:
                self._write()

    def get_all(self) -> dict[str, Any]:
        with self._lock:
            self._data = self._read()
            return json.loads(json.dumps(self._data))

    def forget_all(self) -> None:
        with self._changing():
            if self._data:
                self._data = {}
                self._write()


def main(args: list[str]) -> None:
    """`python -m css_deps`: print what is kept. `python -m css_deps forget [customer]`: forget one, or everyone."""
    store = JsonLearningStore()
    if args[:1] == ["forget"]:
        store.forget(args[1]) if len(args) > 1 else store.forget_all()
    print(store.path)
    print(json.dumps(store.get_all(), ensure_ascii=False, indent=1, sort_keys=True))
