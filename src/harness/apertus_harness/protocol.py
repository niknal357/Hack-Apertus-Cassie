"""Turn a model reply into candidate actions, in one of two pinned modes.

native   : the server returns OpenAI `tool_calls`. If it instead leaks Apertus' raw
           `<|tools_prefix|>[{"name": {args}}]<|tools_suffix|>` text as the whole reply (Infomaniak does),
           parse that.
prompted : no `tools` parameter; the reply's first JSON object {"tool": ..., "args": {...}}, optionally
           after a short lead-in sentence. Text after it (echoes, invented tool results) is ignored.

Never executes bare arrays, JSON embedded mid-prose, or calls inside reasoning blocks.
"""

from __future__ import annotations

import json
import re
import uuid
from dataclasses import dataclass, field
from typing import Any

TOOLS_PREFIX = "<|tools_prefix|>"
TOOLS_SUFFIX = "<|tools_suffix|>"
_THINK = re.compile(r"<\|inner_prefix\|>.*?(?:<\|inner_suffix\|>|$)|<think>.*?(?:</think>|$)", re.S)
_FENCE = re.compile(r"^```(?:json)?\s*(.*?)\s*```$", re.S)


@dataclass
class Action:
    tool: str
    args: dict[str, Any]
    call_id: str | None = None
    source: str = ""            # native | inline | prompted
    dropped: int = 0            # other calls proposed in the same turn and not executed

    def canonical_call(self) -> dict[str, Any]:
        """The OpenAI tool_call we replay in history: validated name/args, guaranteed non-empty id."""
        if not self.call_id:
            self.call_id = "call_" + uuid.uuid4().hex[:12]
        return {"id": self.call_id, "type": "function",
                "function": {"name": self.tool, "arguments": json.dumps(self.args, ensure_ascii=False)}}


class ParseError(Exception):
    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind, self.message = kind, message  # kind: no_action | malformed | truncated


def strip_thinking(text: str) -> str:
    return _THINK.sub("", text or "").strip()


def _unfence(text: str) -> str:
    m = _FENCE.match(text.strip())
    return m.group(1) if m else text.strip()


# ------------------------------------------------------------------ JSON helpers

def _balanced(text: str, start: int) -> int | None:
    """Index just past the bracketed value starting at text[start] ('{' or '['), string-aware."""
    close_ch = {"{": "}", "[": "]"}[text[start]]
    depth, in_str, esc = 0, False, False
    for i in range(start, len(text)):
        c = text[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c in "{[":
            depth += 1
        elif c in "}]":
            depth -= 1
            if depth == 0:
                return i + 1 if c == close_ch else None
    return None


def _repair_outside_strings(s: str) -> str:
    """Fix two observed slips without touching string contents:
    `{"get_time": }` -> `{"get_time": {}}` (Infomaniak) and trailing commas before } or ]."""
    out, in_str, esc, i = [], False, False, 0
    while i < len(s):
        c = s[i]
        if in_str:
            out.append(c)
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
            out.append(c)
        elif c == ":":
            j = i + 1
            while j < len(s) and s[j] in " \t\r\n":
                j += 1
            out.append(":")
            if j < len(s) and s[j] in "}],":
                out.append(" {}")
        elif c == ",":
            j = i + 1
            while j < len(s) and s[j] in " \t\r\n":
                j += 1
            if not (j < len(s) and s[j] in "}]"):
                out.append(c)
        else:
            out.append(c)
        i += 1
    return "".join(out)


def loads_lenient(s: str) -> Any:
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        return json.loads(_repair_outside_strings(s))


# ------------------------------------------------------------------ native

def _from_tool_call(tc: dict[str, Any]) -> Action:
    fn = tc.get("function") or {}
    name = fn.get("name")
    if not isinstance(name, str) or not name:
        raise ParseError("malformed", "tool call without a function name")
    raw_args = fn.get("arguments")
    if isinstance(raw_args, str):
        try:
            args = loads_lenient(raw_args) if raw_args.strip() else {}
        except json.JSONDecodeError as e:
            raise ParseError("malformed", f"arguments of {name} are not valid JSON: {e.msg}") from None
    else:
        args = raw_args or {}
    if not isinstance(args, dict):
        raise ParseError("malformed", f"arguments of {name} must be a JSON object")
    return Action(name, args, tc.get("id") or None, "native")


def parse_inline(content: str) -> list[Action] | None:
    """Parse a leaked `<|tools_prefix|>[{"name": {args}}, ...]<|tools_suffix|>` block that forms the whole
    reply (outer reasoning removed). Returns None when the reply does not start with the prefix."""
    text = strip_thinking(content)
    if not text.startswith(TOOLS_PREFIX):
        return None
    body = text[len(TOOLS_PREFIX):].lstrip()
    if not body.startswith("["):
        raise ParseError("malformed", "tool call block must be a JSON array")
    end = _balanced(body, 0)
    if end is None:
        raise ParseError("truncated", "tool call block is incomplete")
    rest = body[end:].strip()
    if rest and not rest.startswith(TOOLS_SUFFIX):
        raise ParseError("malformed", "unexpected text after the tool call block")
    try:
        calls = loads_lenient(body[:end])
    except json.JSONDecodeError as e:
        raise ParseError("malformed", f"tool call block is not valid JSON: {e.msg}") from None
    acts = []
    for c in calls if isinstance(calls, list) else []:
        if isinstance(c, dict) and len(c) == 1:
            (name, args), = c.items()
            acts.append(Action(name, args if isinstance(args, dict) else {}, None, "inline"))
    if not acts:
        raise ParseError("malformed", 'each call must look like {"tool_name": {arguments}}')
    return acts


def parse_native(content: str, tool_calls: list[dict[str, Any]]) -> list[Action]:
    """All candidate calls in order. Structurally broken entries are skipped if another one is usable."""
    if tool_calls:
        acts, first_err = [], None
        for tc in tool_calls:
            try:
                acts.append(_from_tool_call(tc))
            except ParseError as e:
                first_err = first_err or e
        if acts:
            return acts
        raise first_err  # type: ignore[misc]
    acts = parse_inline(content or "")
    if acts:
        return acts
    try:  # model wrote the {"tool": ..., "args": ...} envelope as text: accept it (replayed as a prompted turn)
        return parse_prompted(content or "")
    except ParseError as e:
        if e.kind == "truncated":
            raise
    raise ParseError("no_action", "no tool call in reply")


# ------------------------------------------------------------------ prompted

def parse_prompted(content: str) -> list[Action]:
    text = _unfence(strip_thinking(content))
    inline = parse_inline(text)
    if inline:  # the model used its trained native format anyway
        return [Action(a.tool, a.args, None, "prompted") for a in inline]
    start = text.find("{")
    if start < 0:
        raise ParseError("no_action", 'expected one JSON object like {"tool": "search_docs", "args": {...}}')
    if start > 0:
        lead = text[:start]
        # allow a short lead-in sentence ("I will search first:"), not JSON quoted in the middle of prose
        if len(lead) > 300 or "[" in lead or "```" in lead or '"tool"' in lead:
            raise ParseError("malformed", "put the JSON action at the end of your reply, alone")
    end = _balanced(text, start)
    if end is None:
        if '"tool"' in text[start:]:
            raise ParseError("truncated", "the JSON action is incomplete (output cut off?)")
        raise ParseError("no_action", 'expected one JSON object like {"tool": "search_docs", "args": {...}}')
    # Apertus often continues after a complete action: it repeats it in a ```json fence or invents a
    # <tool_result>. The continuation is never executed (history replays only the canonical action);
    # count other actions in it as dropped so the model is told only one ran.
    trailing = text[end:]
    dropped = trailing.count('"tool"')
    try:
        obj = loads_lenient(text[start:end])
    except json.JSONDecodeError as e:
        raise ParseError("malformed", f"the action is not valid JSON: {e.msg}") from None
    if not isinstance(obj, dict) or "tool" not in obj:
        raise ParseError("no_action", 'the JSON object needs a "tool" key')
    name = obj.get("tool")
    if "args" in obj or "arguments" in obj:
        args = obj.get("args", obj.get("arguments"))
    else:  # flattened: {"tool": "search_docs", "query": "..."}
        args = {k: v for k, v in obj.items() if k != "tool"}
    if args is None:
        args = {}
    if not isinstance(name, str) or not name:
        raise ParseError("malformed", '"tool" must be a tool name string')
    if not isinstance(args, dict):
        raise ParseError("malformed", '"args" must be a JSON object, e.g. {"query": "..."}')
    return [Action(name, args, None, "prompted", dropped=dropped)]


def parse(mode: str, content: str, tool_calls: list[dict[str, Any]]) -> list[Action]:
    return parse_native(content, tool_calls) if mode == "native" else parse_prompted(content)
