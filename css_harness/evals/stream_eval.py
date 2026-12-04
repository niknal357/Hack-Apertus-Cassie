"""Latency with a simulated streaming STT: a partial every 200 ms at speaking speed, a `stable`
prefix about once a second (two words behind), `final` after the endpoint silence. Measures what speculation buys.

    python -m css_harness.evals.stream_eval            # the 10 official questions, real 70B
    python -m css_harness.evals.stream_eval --no-speculate
"""

from __future__ import annotations

import argparse
import asyncio
import statistics

from css_contract import SessionConfig, SessionStart, Transcript

from css_harness import create_session
from css_harness.dev import OFFICIAL, FixedClock, GatewayLLM, make_deps


async def one(n: int, lang: str, text: str, llm: GatewayLLM, speculate: bool, speed: float, endpoint_ms: int) -> dict:
    session = create_session(SessionConfig(lang=lang, options={"speculate": speculate}), make_deps(llm, clock=FixedClock()))  # type: ignore[arg-type]
    await session.feed(SessionStart(f"s{n}", lang=lang))  # type: ignore[arg-type]
    words = text.split()
    seq, t, tick = 0, 0.0, 0.2  # the STT sends a partial every 200 ms
    while True:
        await asyncio.sleep(tick)
        t += tick
        i = min(len(words), int(t * speed))
        if i == 0:
            continue
        await session.feed(Transcript(1, seq, "partial", " ".join(words[:i]), lang=lang, audio_ms=int(t * 1000)))  # type: ignore[arg-type]
        seq += 1
        if seq % 5 == 0 and i > 3:  # about once a second a prefix is confirmed, two words behind
            await session.feed(Transcript(1, seq, "stable", " ".join(words[:i - 2]), lang=lang))  # type: ignore[arg-type]
            seq += 1
        if i == len(words):
            break
    await asyncio.sleep(endpoint_ms / 1000)
    await session.feed(Transcript(1, seq, "final", text, lang=lang, endpoint_ms=endpoint_ms))  # type: ignore[arg-type]
    says, done = [], None
    async for ev in session.events():
        if ev.type == "say":
            says.append(ev)
        if ev.type == "turn_done":
            done = ev
            break
    await session.close()
    assert done is not None
    return dict(n=n, behaviour=done.behaviour, **done.timings, ack=bool(says and says[0].layer == "fast"))


async def main(args: argparse.Namespace) -> None:
    llm = GatewayLLM()
    rows = await asyncio.gather(*(one(i, lang, q, llm, not args.no_speculate, args.speed, args.endpoint_ms)
                                  for i, (lang, q) in enumerate(OFFICIAL, 1)))
    for r in rows:
        print(f"Q{r['n']:<2} {r['behaviour']:10s} first say {r.get('first_say_after_final', -1):7.0f} ms  first content "
              f"{r.get('first_deep_say_after_final', -1):7.0f} ms  calls {r['llm_calls']:.0f}  reused {r.get('speculation_reused', 0):.0f}  ack {r['ack']}")
    first = [r["first_deep_say_after_final"] for r in rows if "first_deep_say_after_final" in r]
    print(f"\nfirst content sentence after final: median {statistics.median(first):.0f} ms, max {max(first):.0f} ms "
          f"(n={len(first)}, speculate={not args.no_speculate})")
    print(f"model calls per turn: mean {statistics.mean(r['llm_calls'] for r in rows):.1f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-speculate", action="store_true")
    ap.add_argument("--speed", type=float, default=2.6, help="words per second")
    ap.add_argument("--endpoint-ms", type=int, default=600)
    asyncio.run(main(ap.parse_args()))
