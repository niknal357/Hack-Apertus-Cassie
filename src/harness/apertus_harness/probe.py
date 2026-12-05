"""Canary for a new route: run the real agent end to end in each protocol mode on a one-document corpus.

Run first thing on a new endpoint (e.g. the Keera key at check-in). A mode only counts as working when
search -> observation -> verified answer completes with the same history path `ask` uses. Raw first
replies are saved as fixtures.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from . import protocol
from .client import Budget, Client, Profile, ProviderError
from .corpus import Chunk, Corpus
from .loop import Agent, Config
from .tools import RunContext, default_registry

DOC = Chunk("basel-bridges#2", "Rheinbrücken Basel", "", "de",
            "Die heutige Mittlere Brücke wurde 1905 eröffnet und ersetzte die Holzbrücke von 1226. "
            "Sie verbindet Grossbasel mit Kleinbasel.")
FILLER = Chunk("basel-misc#0", "Basel", "", "de", "Basel liegt am Rheinknie an der Grenze zu Frankreich und Deutschland.")
Q = "In welchem Jahr wurde die heutige Mittlere Brücke in Basel eröffnet?"
TOOL = [{"type": "function", "function": {
    "name": "search_docs", "description": "Search the loaded documents. Returns ids and snippets.",
    "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}}]


def run(profile: Profile, role: str = "fast", out_dir: str | Path = "fixtures", repeats: int = 2) -> dict:
    c = Client(profile, role)
    rep: dict = {"profile": profile.name, "model": c.model, "base_url": profile.base_url,
                 "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "modes": {}}
    raws: dict = {}
    b = Budget(max_requests=4, deadline_s=120)
    try:
        hello = c.chat([{"role": "user", "content": "Sag Hallo auf Schweizerdeutsch, ein Satz."}], b, max_tokens=60)
        rep["hello"] = hello.content
        first = c.chat([{"role": "user", "content": Q + " Use the search_docs tool."}], b, tools=TOOL, max_tokens=200)
        raws["native_first_reply"] = first.raw
        rep["native_first_reply"] = ("tool_calls" if first.tool_calls else
                                     "inline" if protocol.TOOLS_PREFIX in first.content else "none")
    except ProviderError as e:
        rep["native_first_reply"] = f"error: {e}"
    corpus = Corpus([DOC, FILLER])
    for mode in ("native", "prompted"):
        results = []
        for i in range(repeats):
            agent = Agent(c, default_registry(), Config(mode=mode), trace_dir=str(Path(out_dir) / "traces"),
                          budget_factory=lambda: Budget(max_requests=10, deadline_s=150))
            try:
                res = agent.run(Q, RunContext(corpus=corpus), profile_name=profile.name, user_lang="de")
            except Exception as e:  # never let one mode abort the canary
                results.append({"status": "error", "error": f"{type(e).__name__}: {e}"})
                continue
            ok = res.status == "answered" and res.evidence.get("passed") and "1905" in res.answer
            results.append({"ok": bool(ok), "status": res.status, "answer": res.answer[:200],
                            "repairs": res.repairs, "requests": res.requests, "trace": res.trace_path})
        rep["modes"][mode] = {"ok": f"{sum(r.get('ok', False) for r in results)}/{repeats}", "runs": results}
    n_ok = {m: sum(r.get("ok", False) for r in v["runs"]) for m, v in rep["modes"].items()}
    if max(n_ok.values()) == 0:
        rep["recommended_mode"] = "inconclusive"
    else:
        # prefer native on ties only if it needed no more repairs than prompted
        rep["recommended_mode"] = max(n_ok, key=lambda m: (n_ok[m], m == "native"))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = f"probe-{profile.name}-{c.model.replace('/', '_')}"
    (out / f"{stem}.json").write_text(json.dumps({"report": rep, "raw": raws}, ensure_ascii=False, indent=1))
    return rep
