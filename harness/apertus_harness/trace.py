"""Structured JSONL run traces and a static HTML viewer (no server needed)."""

from __future__ import annotations

import html
import json
import time
import uuid
from pathlib import Path
from typing import Any

_SECRET_KEYS = {"api_key", "authorization", "key", "token"}


def _redact(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: ("<redacted>" if k.lower() in _SECRET_KEYS else _redact(v)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_redact(v) for v in obj]
    return obj


class Trace:
    def __init__(self, out_dir: str | Path | None = "runs", run_id: str | None = None, on_event=None):
        self.on_event = on_event
        self.run_id = run_id or time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
        self.t0 = time.monotonic()
        self.events: list[dict[str, Any]] = []
        self.path = Path(out_dir) / f"{self.run_id}.jsonl" if out_dir else None
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, kind: str, **data: Any) -> None:
        ev = {"run": self.run_id, "t": round(time.monotonic() - self.t0, 3), "kind": kind, **_redact(data)}
        self.events.append(ev)
        if self.on_event is not None:
            try:
                self.on_event(ev)
            except Exception:  # noqa: BLE001 - a UI callback must never break a run
                pass
        if self.path:
            with self.path.open("a") as f:
                f.write(json.dumps(ev, ensure_ascii=False, default=str) + "\n")


def load(path: str | Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").split("\n") if line.strip()]


_CSS = """
:root{--bg:#fbfaf7;--fg:#1d1d1b;--muted:#6b6a65;--card:#fff;--line:#e4e1d8;--ok:#1f7a4d;--bad:#b3261e;--acc:#c8102e}
@media (prefers-color-scheme:dark){:root{--bg:#161614;--fg:#ecebe6;--muted:#a3a29b;--card:#1f1f1c;--line:#34332e;--ok:#5fc48f;--bad:#ff8a80;--acc:#ff5a6e}}
body{background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif;margin:0;padding:16px}
main{max-width:920px;margin:auto}h1{font-size:20px;margin:0 0 4px}.meta{color:var(--muted);font-size:13px}
.ev{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 12px;margin:10px 0}
.k{font-weight:600}.t{color:var(--muted);font-size:12px;float:right}.ok{color:var(--ok)}.bad{color:var(--bad)}
pre{white-space:pre-wrap;word-break:break-word;font:12.5px/1.45 ui-monospace,monospace;margin:6px 0 0;max-height:320px;overflow:auto}
details summary{cursor:pointer;color:var(--muted);font-size:13px}.answer{border-left:4px solid var(--acc)}
"""


def to_html(events: list[dict[str, Any]]) -> str:
    start = next((e for e in events if e["kind"] == "start"), {})
    title = html.escape(start.get("question", "run"))
    parts = [f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
             f"<title>Apertus run</title><style>{_CSS}</style><main><h1>{title}</h1>"
             f"<div class=meta>{html.escape(str(start.get('profile','')))} · {html.escape(str(start.get('model','')))}"
             f" · mode {html.escape(str(start.get('mode','')))} · run {html.escape(str(start.get('run','')))}</div>"]
    for e in events:
        k = e["kind"]
        if k == "start":
            continue
        cls = "ev answer" if k == "final" else "ev"
        head = f"<span class=k>{html.escape(k)}</span><span class=t>{e['t']}s</span>"
        body = ""
        if k == "model":
            body = (f"<div class=meta>{e.get('latency_s')}s · finish {html.escape(str(e.get('finish')))}</div>"
                    f"<details><summary>raw reply</summary><pre>{html.escape(str(e.get('content') or ''))}"
                    f"{html.escape(json.dumps(e.get('tool_calls'), ensure_ascii=False)) if e.get('tool_calls') else ''}</pre></details>")
        elif k == "action":
            body = f"<pre>{html.escape(e.get('tool',''))} {html.escape(json.dumps(e.get('args',{}), ensure_ascii=False))}</pre>"
            if e.get("dropped"):
                body += f"<div class=meta>{e['dropped']} extra call(s) dropped</div>"
        elif k == "observation":
            body = f"<details open><summary>{len(e.get('text',''))} chars</summary><pre>{html.escape(e.get('text',''))}</pre></details>"
        elif k in ("parse_error", "tool_error", "evidence_feedback"):
            body = f"<pre class=bad>{html.escape(str(e.get('message') or e.get('issues')))}</pre>"
        elif k == "final":
            ev = e.get("evidence") or {}
            mark = "<span class=ok>✓ evidence checks passed</span>" if ev.get("passed") else \
                   f"<span class=bad>✗ {html.escape('; '.join(ev.get('issues', [])))}</span>"
            cites = "".join(f"<li><b>{html.escape(c.get('source_id',''))}</b>: “{html.escape(c.get('quote',''))}”</li>"
                            for c in e.get("citations", []))
            body = (f"<div class=meta>status {html.escape(e.get('status',''))} · {mark}</div>"
                    f"<p>{html.escape(e.get('answer',''))}</p><ul>{cites}</ul>")
        else:
            body = f"<pre>{html.escape(json.dumps({x: y for x, y in e.items() if x not in ('run','t','kind')}, ensure_ascii=False, default=str))}</pre>"
        parts.append(f"<div class='{cls}'>{head}{body}</div>")
    return "".join(parts) + "</main>"
