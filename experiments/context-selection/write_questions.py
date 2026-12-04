"""Before any call: let Apertus write down how customers would ask for each piece of knowledge.

For every page section and digest section, Apertus writes four short spoken questions in everyday
language that the section answers. The search then also matches a customer's question against
these questions, not only against CSS's own wording.

    python write_questions.py --kb <css-website-knowledge> --env <env file> [--model apertus-v1-5-8b]

Writes questions_<model>.jsonl (one line per entry id). Safe to stop and start again.
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

import cards as C
import selection as S
import run_cards_eval as R
from check_knowledge import norm_url

HERE = Path(__file__).parent
SYSTEM = ("Du hilfst einer Schweizer Krankenversicherung, ihr Wissen auffindbar zu machen. Du bekommst einen Abschnitt "
          "aus diesem Wissen. Schreibe vier kurze Fragen, die Kundinnen und Kunden am Telefon stellen würden und die "
          "genau dieser Abschnitt beantwortet. Schreibe in einfacher Alltagssprache, so wie Leute reden. Mindestens "
          "zwei der Fragen beschreiben eine Situation aus dem Alltag und verwenden die Fachbegriffe des Abschnitts "
          "nicht. Eine Frage pro Zeile, ohne Nummern, nichts sonst.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kb", required=True)
    ap.add_argument("--env", default=None)
    ap.add_argument("--model", default="apertus-v1-5-8b")
    ap.add_argument("--parallel", type=int, default=12)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    kb = Path(args.kb)
    digest = R.entries_of(C.build(kb))
    cited = set().union(*(e["urls"] for e in digest))
    entries = [e for e in digest if e["kind"] == "section"] + R.page_entries(
        kb, lambda r: norm_url(r["url"]) in cited or any(s in r["file"].replace("\\", "/") for s in R.SCOPE))
    out = HERE / f"questions_{args.model.split('-')[-1]}.jsonl"
    done = set()
    if out.exists():
        done = {json.loads(l)["id"] for l in open(out, encoding="utf-8")}
    todo = [e for e in entries if e["ids"][0] not in done]
    if args.limit:
        todo = todo[: args.limit]
    print(f"{len(entries)} entries, {len(done)} already written, {len(todo)} to do with {args.model}", flush=True)
    llm = S.Apertus(*S.load_env(args.env), max_parallel=args.parallel)

    def one(e):
        text = " ".join(e["text"].split()[:220])
        r = llm.chat(args.model, [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}],
                     max_tokens=120, top_logprobs=0)
        qs = [re.sub(r"^[\s\-*•\d.)]+", "", l).strip() for l in r["text"].splitlines()]
        return {"id": e["ids"][0], "questions": [q for q in qs if len(q) > 12][:4]}

    t0 = time.perf_counter()
    with open(out, "a", encoding="utf-8") as f:
        for k, rec in enumerate(llm.pool.map(one, todo)):
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            if (k + 1) % 500 == 0:
                f.flush()
                print(f"  {k + 1}/{len(todo)} in {time.perf_counter() - t0:.0f}s, retries {llm.errors}", flush=True)
    print(f"done: {len(todo)} entries in {time.perf_counter() - t0:.0f}s, {llm.calls} gateway calls, {llm.errors} retries")


if __name__ == "__main__":
    main()
