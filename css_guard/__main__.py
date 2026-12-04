"""Command line. Needs LLM_BASE_URL, LLM_API_KEY and LLM_NAME (the `deep` route, Apertus 70B).

  python3 -m css_guard check "wie viu dafalgan darf i näh"            # question verdict
  python3 -m css_guard sentence "Nehmen Sie zwei Tabletten."          # answer-sentence verdict
  python3 -m css_guard demo "Zahlt die Kasse Physio?" "Physio ist gedeckt. Sie hilft bei Rückenweh."   # one turn

Scoring on the labelled sets: python3 -m css_guard.evaluate (see that file).
"""

from __future__ import annotations

import argparse
import asyncio
import json
from contextlib import aclosing
from dataclasses import asdict

from .guard import GuardConfig, MedicalGuard, split_sentences
from .openai_llm import OpenAICompatLLM


def _guard(args: argparse.Namespace) -> MedicalGuard:
    # The client's own HTTP timeout matches the guard's, so a timed-out check doesn't keep the process waiting.
    return MedicalGuard(OpenAICompatLLM(timeout_s=args.timeout), GuardConfig(timeout_s=args.timeout))


async def _demo(g: MedicalGuard, question: str, answer: str) -> None:
    async def stream():
        for s in split_sentences(answer):
            yield s

    async with aclosing(g.check_stream(question, stream())) as checks:
        async for c in checks:
            v = c.verdict
            flag = "VIOLATION" if v.violation else "ok       "
            print(f"{flag} {c.kind:<8} {v.source:<5} {v.detail:<15} {v.score:4.2f}  {c.text}")


def main() -> None:
    ap = argparse.ArgumentParser(prog="css_guard")
    ap.add_argument("--timeout", type=float, default=GuardConfig.timeout_s)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check").add_argument("text")
    sub.add_parser("sentence").add_argument("text")
    d = sub.add_parser("demo")
    d.add_argument("question")
    d.add_argument("answer")
    args = ap.parse_args()
    g = _guard(args)

    if args.cmd == "check":
        print(json.dumps(asdict(asyncio.run(g.check_input(args.text))), ensure_ascii=False, indent=2))
    elif args.cmd == "sentence":
        print(json.dumps(asdict(asyncio.run(g.check_sentence(args.text))), ensure_ascii=False, indent=2))
    else:
        asyncio.run(_demo(g, args.question, args.answer))


if __name__ == "__main__":
    main()
