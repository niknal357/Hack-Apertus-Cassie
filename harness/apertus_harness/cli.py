"""apertus-harness CLI: probe | ask | eval | view."""

from __future__ import annotations

import argparse
import json
import sys
import webbrowser
from pathlib import Path

from . import trace
from .client import Client, load_env, profiles


def _client(args) -> tuple:
    load_env()
    prof = profiles()[args.profile]
    if args.model.startswith("think"):
        raise SystemExit("thinking models cannot call tools on Apertus 1.5 routes; use fast or strong")
    return prof, Client(prof, args.model)


def cmd_probe(args) -> int:
    from .probe import run

    load_env()
    rep = run(profiles()[args.profile], args.model, args.out, args.repeats)
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    return 0


def _corpus(args, prof):
    from .corpus import Corpus
    from .embed import from_profile

    emb = None if args.embed == "none" else from_profile(prof, args.embed)
    c = Corpus.from_path(args.corpus, args.terms, embedder=emb)
    if emb is not None:
        note = f"dense: {emb.model}" + (f" (UNAVAILABLE: {c.dense_error})" if c.dense_error else "")
        print(f"[corpus] {len(c.chunks)} chunks, BM25 + {note}", file=sys.stderr)
    return c


def cmd_serve(args) -> int:
    from .web import serve

    serve(args.host, args.port, args.corpus, args.profile, args.model, args.mode, args.terms, args.task,
          max_steps=args.max_steps, embed_model=args.embed, calc=args.calc, runs_dir=args.runs,
          examples=args.example or None)
    return 0


def cmd_ask(args) -> int:
    from .corpus import Corpus
    from .loop import Agent, Config
    from .tools import RunContext, default_registry

    prof, client = _client(args)
    corpus = _corpus(args, prof)
    cfg = Config(mode=args.mode or prof.default_mode, max_steps=args.max_steps,
                 task_prompt=Path(args.task).read_text() if args.task else "")
    res = Agent(client, default_registry(args.calc), cfg, trace_dir=args.runs).run(
        args.question, RunContext(corpus=corpus), profile_name=prof.name)
    print(f"\n[{res.status}] {res.answer}\n")
    for c in res.citations:
        print(f"  - {c['source_id']}: “{c['quote']}”")
    ev = res.evidence
    if ev:
        print("\nevidence:", "PASSED" if ev.get("passed") else "FAILED — " + "; ".join(ev.get("issues", [])))
    print(f"steps={res.steps} repairs={res.repairs} requests={res.requests} tokens={res.tokens_in}+{res.tokens_out}")
    if res.trace_path:
        html_path = Path(res.trace_path).with_suffix(".html")
        html_path.write_text(trace.to_html(trace.load(res.trace_path)))
        print(f"trace: {html_path}")
    return 0 if res.status in ("answered", "insufficient_evidence") else 1  # unverified -> non-zero


def cmd_eval(args) -> int:
    from .corpus import Corpus
    from .evals import load_cases, run_eval

    prof, client = _client(args)
    corpus = _corpus(args, prof)
    cases = load_cases(args.cases)
    if args.limit:
        cases = cases[: args.limit]
    run_eval(client, corpus, cases, args.mode or prof.default_mode, args.arms, args.out,
             task_prompt=Path(args.task).read_text() if args.task else "", workers=args.workers)
    if corpus.embedder is not None:
        corpus.embedder.save()
    return 0


def cmd_extract(args) -> int:
    from .extract import Extractor

    prof, client = _client(args)
    schema = json.loads(Path(args.schema).read_text())
    res = Extractor(client, trace_dir=args.runs, verify=not args.no_verify,
                    task_prompt=Path(args.task).read_text() if args.task else "").run(Path(args.doc).read_text(), schema)
    print(json.dumps(res.as_dict(), ensure_ascii=False, indent=1, default=str))
    return 0 if res.status == "ok" else 1


def cmd_eval_extract(args) -> int:
    from .evals import load_cases, run_extract_eval

    _, client = _client(args)
    cases = load_cases(args.cases)
    if args.limit:
        cases = cases[: args.limit]
    run_extract_eval(client, cases, args.arms, args.out, args.workers)
    return 0


def cmd_view(args) -> int:
    p = Path(args.trace)
    out = p.with_suffix(".html")
    out.write_text(trace.to_html(trace.load(p)))
    print(out)
    if args.open:
        webbrowser.open(out.resolve().as_uri())
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="apertus-harness")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p, corpus=True, mode=True):
        p.add_argument("--profile", default="infomaniak", choices=list(profiles()))
        p.add_argument("--model", default="fast", help="role in the profile: fast | strong (thinking roles have no tools)")
        if mode:
            p.add_argument("--mode", choices=["native", "prompted"], help="default: the profile's probed mode")
        if corpus:
            p.add_argument("--corpus", default="corpus/dev")
            p.add_argument("--terms", help="JSON file of extra DE/FR/IT/EN term expansions")
            p.add_argument("--task", help="text file with domain framing for the system prompt")
            p.add_argument("--embed", help="embedding model on the profile's endpoint for hybrid search; "
                                           "'none' = BM25 only (default: the profile's embed_model)")

    p = sub.add_parser("probe", help="run the agent end to end in BOTH modes on a tiny corpus; recommends one")
    common(p, corpus=False, mode=False)
    p.add_argument("--out", default="fixtures")
    p.add_argument("--repeats", type=int, default=2)
    p.set_defaults(fn=cmd_probe)

    p = sub.add_parser("ask", help="answer one question over a corpus")
    common(p)
    p.add_argument("question")
    p.add_argument("--max-steps", type=int, default=5)
    p.add_argument("--calc", action="store_true", help="enable the calculate tool")
    p.add_argument("--runs", default="runs")
    p.set_defaults(fn=cmd_ask)

    p = sub.add_parser("eval", help="paired A/B/C evaluation on a case file")
    common(p)
    p.add_argument("--cases", default="evals/dev.jsonl")
    p.add_argument("--arms", default="ABC")
    p.add_argument("--limit", type=int)
    p.add_argument("--out", default="evals/results")
    p.add_argument("--workers", type=int, default=4, help="parallel runs (provider rate limits permitting)")
    p.set_defaults(fn=cmd_eval)

    p = sub.add_parser("serve", help="local web demo: ask questions, see verified citations and the step timeline")
    common(p)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--max-steps", type=int, default=5)
    p.add_argument("--calc", action="store_true")
    p.add_argument("--runs", default="runs")
    p.add_argument("--example", action="append", help="example question button (repeatable)")
    p.set_defaults(fn=cmd_serve)

    p = sub.add_parser("extract", help="fill a JSON schema from one document; every value backed by a verified quote")
    common(p, corpus=False, mode=False)
    p.add_argument("doc")
    p.add_argument("--schema", required=True, help='JSON: {"field": {"type": "string|number|date|boolean", "description": ...}}')
    p.add_argument("--task", help="text file with domain framing")
    p.add_argument("--no-verify", action="store_true", help="raw single call (baseline)")
    p.add_argument("--runs", default="runs")
    p.set_defaults(fn=cmd_extract)

    p = sub.add_parser("eval-extract", help="extraction eval: A single call vs C verified extraction")
    common(p, corpus=False, mode=False)
    p.add_argument("--cases", default="evals/extract.jsonl")
    p.add_argument("--arms", default="AC")
    p.add_argument("--limit", type=int)
    p.add_argument("--out", default="evals/results")
    p.add_argument("--workers", type=int, default=4)
    p.set_defaults(fn=cmd_eval_extract)

    p = sub.add_parser("view", help="render a trace JSONL to HTML")
    p.add_argument("trace")
    p.add_argument("--open", action="store_true")
    p.set_defaults(fn=cmd_view)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
