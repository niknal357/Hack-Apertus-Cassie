"""JSONL trace sink. Implements `css_contract.TraceSink`.

Defence in depth: values that look like an AHV number, an IBAN or a long digit run are masked before
writing, even though the harness must never put personal data into traces.

`write()` never blocks the event loop: it masks and formats the line, then hands it to a bounded queue.
One daemon thread appends the lines to the file. When the queue is full the line is dropped and counted
(`dropped`). The file is rotated by size (env TRACE_MAX_MB, default 50): at most 3 files, `t.jsonl`,
`t.jsonl.1`, `t.jsonl.2`. Path `stdout` (e.g. BRIDGE_TRACE=stdout) or `stdout=True` writes the same JSON
lines to stdout instead, for container log collection. `flush()` waits until the queue is written,
`close()` also stops the thread (a later write starts it again).
"""

from __future__ import annotations

import atexit
import json
import os
import queue
import re
import sys
import threading
import time
import weakref
from pathlib import Path
from typing import Any

_MASKS = [
    re.compile(r"\b756[\s.\-]?\d{4}[\s.\-]?\d{4}[\s.\-]?\d{2}\b"),  # AHV / AVS
    re.compile(r"\bCH\d{2}(?:\s?[0-9A-Z]{4}){4}\s?[0-9A-Z]\b", re.I),  # Swiss IBAN
    re.compile(r"\b\d{9,}\b"),  # long digit runs (insured-person numbers)
]
_STOP = object()


def mask(value: Any) -> Any:
    if isinstance(value, str):
        for rx in _MASKS:
            value = rx.sub("[redacted]", value)
        return value
    if isinstance(value, dict):
        return {k: mask(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [mask(v) for v in value]
    return value


def _max_bytes_from_env() -> int:
    try:
        return int(float(os.environ.get("TRACE_MAX_MB", "50")) * 1024 * 1024)
    except ValueError:
        return 50 * 1024 * 1024


class JsonlTrace:
    def __init__(self, path: str | Path, *, stdout: bool = False, max_bytes: int | None = None, files: int = 3,
                 queue_size: int = 10000):
        self.stdout = stdout or str(path).strip().lower() in ("stdout", "-")
        self.path = None if self.stdout else Path(path)
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self.max_bytes = _max_bytes_from_env() if max_bytes is None else max_bytes  # 0 = no rotation
        self.files = max(1, files)
        self.dropped = 0  # lines lost because the queue was full
        self.errors = 0  # write errors in the writer thread
        self._q: queue.Queue = queue.Queue(maxsize=queue_size)
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None  # set until the writer has stopped (close joins it)
        self._stopping = False  # stop after draining the queue
        atexit.register(_close_at_exit, weakref.ref(self))

    def write(self, record: dict[str, Any]) -> None:
        line = json.dumps({"ts": round(time.time(), 3), **mask(record)}, ensure_ascii=False, default=str)
        try:
            self._q.put_nowait(line)
        except queue.Full:
            self.dropped += 1
        self._start()

    def flush(self, timeout: float = 5.0) -> bool:
        """Wait until every line queued so far is written. False on timeout."""
        done = threading.Event()
        try:
            self._q.put(done, timeout=timeout)
        except queue.Full:
            return False
        self._start()
        return done.wait(timeout)

    def close(self, timeout: float = 5.0) -> None:
        """Drain queued lines and stop. A timed-out writer keeps draining in the background."""
        with self._lock:
            if self._thread is None:
                if self._q.empty():
                    return
                self._spawn()
            t = self._thread
            if not self._stopping:
                self._stopping = True
                try:
                    self._q.put_nowait(_STOP)  # wake an idle writer
                except queue.Full:
                    pass  # the writer already has work to drain
        t.join(timeout)

    def _start(self) -> None:
        with self._lock:
            if self._thread is None and not self._q.empty():
                self._spawn()

    def _spawn(self) -> None:
        self._thread = threading.Thread(target=self._run, name="jsonl-trace", daemon=True)
        self._thread.start()

    def _run(self) -> None:
        while True:
            item = self._q.get()
            batch: list[str] = []
            events: list[threading.Event] = []
            stop = False
            while True:  # take everything already queued, so one batch costs one open
                if item is _STOP:
                    stop = True
                elif isinstance(item, threading.Event):
                    events.append(item)
                else:
                    batch.append(item)
                if stop:
                    break
                try:
                    item = self._q.get_nowait()
                except queue.Empty:
                    break
            if batch:
                try:
                    self._write_lines(batch)
                except Exception:  # noqa: BLE001 - tracing must never take the process down
                    self.errors += 1
            for ev in events:
                ev.set()
            with self._lock:
                if self._stopping and self._q.empty():
                    self._thread = None
                    self._stopping = False
                    return

    def _write_lines(self, lines: list[str]) -> None:
        text = "\n".join(lines) + "\n"
        if self.stdout:
            sys.stdout.write(text)
            sys.stdout.flush()
            return
        assert self.path is not None
        if self.max_bytes > 0:
            try:
                if self.path.stat().st_size >= self.max_bytes:
                    self._rotate()
            except FileNotFoundError:
                pass
        with self.path.open("a", encoding="utf-8") as f:
            f.write(text)

    def _rotate(self) -> None:
        assert self.path is not None
        if self.files <= 1:
            self.path.unlink(missing_ok=True)
            return
        for i in range(self.files - 1, 0, -1):  # t.jsonl.1 -> .2, ..., t.jsonl -> .1; the oldest is replaced
            src = self.path if i == 1 else self.path.with_name(f"{self.path.name}.{i - 1}")
            if src.exists():
                os.replace(src, self.path.with_name(f"{self.path.name}.{i}"))


def _close_at_exit(ref: weakref.ref[JsonlTrace]) -> None:
    t = ref()
    if t is not None:
        t.close(timeout=2.0)
