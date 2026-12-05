"""Tool registry: typed arguments, bounded results, and a record of every span shown to the model."""

from __future__ import annotations

import ast
import operator
from dataclasses import dataclass, field
from typing import Any, Callable

from pydantic import BaseModel, Field, ValidationError

MAX_RESULT_CHARS = 6000  # ~1.5k tokens: four full chunks, same context naive RAG gets


@dataclass
class Delivered:
    source_id: str
    text: str
    title: str = ""
    url: str = ""


@dataclass
class RunContext:
    """Per-run state shared by tools. `delivered` is ground truth for citation checks."""
    corpus: Any = None
    delivered: list[Delivered] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)

    def deliver(self, source_id: str, text: str, **meta: str) -> None:
        self.delivered.append(Delivered(source_id, text, meta.get("title", ""), meta.get("url", "")))

    def delivered_text(self, source_id: str | None = None) -> str:
        return "\n".join(d.text for d in self.delivered if source_id is None or d.source_id == source_id)


class ToolError(Exception):
    """A typed, model-facing error: kind in {invalid_args, unknown_tool, not_found, empty, timeout, exception}."""

    def __init__(self, kind: str, message: str, hint: str = ""):
        super().__init__(message)
        self.kind, self.message, self.hint = kind, message, hint

    def render(self) -> str:
        return f"ERROR[{self.kind}]: {self.message}" + (f"\nHint: {self.hint}" if self.hint else "")


@dataclass
class Tool:
    name: str
    description: str
    args: type[BaseModel]
    fn: Callable[[BaseModel, RunContext], str]
    terminal: bool = False  # submit_answer ends the run

    def openai_schema(self) -> dict:
        schema = self.args.model_json_schema()
        schema.pop("title", None)
        for p in schema.get("properties", {}).values():
            p.pop("title", None)
        return {"type": "function", "function": {"name": self.name, "description": self.description,
                                                 "parameters": schema}}

    def signature(self) -> str:
        props = self.args.model_json_schema().get("properties", {})
        req = set(self.args.model_json_schema().get("required", []))
        parts = []
        for k, v in props.items():
            t = v.get("type") or "object"
            parts.append(f"{k}{'' if k in req else '?'}: {t}")
        return f"{self.name}({', '.join(parts)}) — {self.description}"


class Registry:
    def __init__(self, tools: list[Tool]):
        self.tools = {t.name: t for t in tools}

    def names(self) -> list[str]:
        return list(self.tools)

    def openai_tools(self) -> list[dict]:
        return [t.openai_schema() for t in self.tools.values()]

    def validate(self, name: str, args: Any) -> tuple[Tool, BaseModel]:
        tool = self.tools.get(name)
        if tool is None:
            raise ToolError("unknown_tool", f"no tool named {name!r}",
                            f"use one of: {', '.join(self.tools)}")
        if args is None:
            args = {}
        if not isinstance(args, dict):
            raise ToolError("invalid_args", "arguments must be a JSON object", tool.signature())
        try:
            return tool, tool.args.model_validate(args)
        except ValidationError as e:
            first = e.errors()[0]
            loc = ".".join(str(x) for x in first["loc"]) or "(root)"
            raise ToolError("invalid_args", f"{loc}: {first['msg']}", tool.signature()) from None

    def execute(self, tool: Tool, args: BaseModel, ctx: RunContext) -> str:
        try:
            out = tool.fn(args, ctx)
        except ToolError:
            raise
        except Exception as e:  # tool bug -> typed error, never crash the loop
            raise ToolError("exception", f"{type(e).__name__}: {e}") from e
        if len(out) > MAX_RESULT_CHARS:
            out = out[:MAX_RESULT_CHARS] + f"\n…[truncated {len(out) - MAX_RESULT_CHARS} chars; use read_doc with offsets]"
        return out


# ---------------------------------------------------------------- default tools

class SearchArgs(BaseModel):
    query: str = Field(min_length=2, description="keywords; any language")
    k: int = Field(default=4, ge=1, le=8)


class ReadArgs(BaseModel):
    source_id: str = Field(description="id from search_docs, e.g. 'kvg#3'")
    start: int = Field(default=0, ge=0)
    length: int = Field(default=3000, ge=100, le=MAX_RESULT_CHARS)


class Citation(BaseModel):
    source_id: str
    quote: str = Field(min_length=3, description="verbatim text copied from that source")


class SubmitArgs(BaseModel):
    answer: str = Field(min_length=1)
    citations: list[Citation] = Field(default_factory=list)
    status: str = Field(default="answered", pattern="^(answered|insufficient_evidence)$")


class CalcArgs(BaseModel):
    expression: str = Field(max_length=200)


def _search(a: SearchArgs, ctx: RunContext) -> str:
    if ctx.corpus is None:
        raise ToolError("not_found", "no document collection is loaded")
    if hasattr(ctx.corpus, "search_with_signal"):
        hits, weak = ctx.corpus.search_with_signal(a.query, a.k)
    else:
        hits, weak = ctx.corpus.search(a.query, a.k), False
    if not hits:
        raise ToolError("empty", f"no results for {a.query!r}", "try fewer or different keywords, or another language")
    blocks, used = [], 0
    for h in hits:  # register exactly the text we emit; stop before the observation budget is exceeded
        snippet = ctx.corpus.excerpt(h.text, a.query) if hasattr(ctx.corpus, "excerpt") else h.text[:650]
        block = f"[{h.id}] {h.title} ({h.lang})\n{snippet}"
        if blocks and used + len(block) + 2 > MAX_RESULT_CHARS:
            break
        block = block[:MAX_RESULT_CHARS]
        shown = block.split("\n", 1)[1] if "\n" in block else ""
        ctx.deliver(h.id, shown, title=h.title, url=h.url)
        blocks.append(block)
        used += len(block) + 2
    note = ("NOTE: none of these passages is a close match; the documents may not contain this. "
            "Try other keywords once; if still nothing fits, answer with status insufficient_evidence.\n\n") if weak else ""
    return note + "\n\n".join(blocks)


def _read(a: ReadArgs, ctx: RunContext) -> str:
    if ctx.corpus is None:
        raise ToolError("not_found", "no document collection is loaded")
    chunk = ctx.corpus.get(a.source_id)
    if chunk is None:
        raise ToolError("not_found", f"unknown source_id {a.source_id!r}", "use an id exactly as returned by search_docs")
    header = f"[{chunk.id}] {chunk.title}\n"
    room = MAX_RESULT_CHARS - len(header) - 40
    text = chunk.text[a.start:a.start + min(a.length, room)]
    if not text:
        raise ToolError("empty", "offset beyond end of source", f"source length is {len(chunk.text)}")
    ctx.deliver(chunk.id, text, title=chunk.title, url=chunk.url)
    more = len(chunk.text) - (a.start + len(text))
    return header + text + (f"\n…[{more} more chars from {a.start + len(text)}]" if more > 0 else "")


def _submit(a: SubmitArgs, ctx: RunContext) -> str:
    return "submitted"


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.Pow: operator.pow, ast.Mod: operator.mod, ast.USub: operator.neg, ast.UAdd: operator.pos}


def _eval(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        if abs(node.value) > 1e15:
            raise ValueError("number too large")
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        if isinstance(node.op, ast.Pow) and abs(_eval(node.right)) > 12:
            raise ValueError("exponent too large")
        return _OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError("only numbers and + - * / % ** are allowed")


def _calc(a: CalcArgs, ctx: RunContext) -> str:
    try:
        v = _eval(ast.parse(a.expression.replace("^", "**"), mode="eval").body)
        if not isinstance(v, (int, float)) or abs(v) > 1e18:
            raise ValueError("result is not a finite real number of reasonable size")
    except (SyntaxError, ValueError, ZeroDivisionError, OverflowError, TypeError) as e:
        raise ToolError("invalid_args", str(e), "example: (1200*12)/100") from None
    canon = f"{v:.6f}".rstrip("0").rstrip(".")
    canon = "0" if canon in ("-0", "") else canon
    ctx.extra.setdefault("computed", []).append(canon)
    return f"{a.expression} = {canon}"


SEARCH = Tool("search_docs", "Search the loaded documents. Returns ids, titles and short snippets.", SearchArgs, _search)
READ = Tool("read_doc", "Read a longer passage of one document by id (from search_docs).", ReadArgs, _read)
SUBMIT = Tool("submit_answer",
              "Finish. Give the answer in the user's language, with citations whose quote is copied verbatim "
              "from text you saw. Use status 'insufficient_evidence' if the documents do not answer the question.",
              SubmitArgs, _submit, terminal=True)
CALC = Tool("calculate", "Evaluate arithmetic exactly, e.g. '(1200*12)/100'.", CalcArgs, _calc)


def default_registry(calculator: bool = False) -> Registry:
    return Registry([SEARCH, READ, *([CALC] if calculator else []), SUBMIT])
