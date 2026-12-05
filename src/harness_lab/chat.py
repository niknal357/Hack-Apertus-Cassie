"""Interactive console: you are the caller. Each line you type is spoken through the STT simulator.
Typing while the bot is still speaking is a barge-in (one word like "mhm" is a backchannel).

Commands: /login <token>  /logout  /simple  /normal  /repeat  /clock <iso>  /events (toggle partials)  /quit
"""

from __future__ import annotations

import asyncio
import sys
import threading

from .runner import SessionRun, load_factory
from .scenario import Scenario, Step

C = {"caller": "\033[34m", "say": "\033[32m", "fast": "\033[92m", "card": "\033[35m", "warn": "\033[33m",
     "bad": "\033[31m", "dim": "\033[90m", "end": "\033[0m"}


class PrintingTimeline(list):
    def __init__(self, show_partials: list[bool]):
        super().__init__()
        self.show = show_partials

    def append(self, e):  # noqa: D401 - print as events happen
        super().append(e)
        t = f"{C['dim']}{e['t_ms'] / 1000:6.2f}s{C['end']}"
        k, src = e["kind"], e["src"]
        if k == "in":
            ev = e["event"]
            if ev["type"] == "transcript" and (ev["kind"] == "final" or self.show[0]):
                print(f"{t} {C['caller'] if ev['kind'] == 'final' else C['dim']}stt {ev['kind']:<7} {ev['text']}{C['end']}")
            elif ev["type"] == "playback" and ev["kind"] == "interrupted":
                print(f"{t} {C['warn']}playback cut T{ev['turn_id']}.{ev['say_seq']} heard: '{ev['heard_text']}'{C['end']}")
            elif ev["type"] == "ui":
                print(f"{t} {C['dim']}ui {ev['action']} {ev['payload']}{C['end']}")
        elif k == "out":
            ev = e["event"]
            ty = ev["type"]
            if ty == "say":
                col = C["fast"] if ev.get("layer") == "fast" else C["say"]
                print(f"{t} {col}SAY T{ev['turn_id']}.{ev['seq']}{' (fixed)' if ev.get('fixed') else ''}: {ev['text']}"
                      f"{C['dim']} {list(ev.get('numbers', []))} {list(ev.get('source_ids', []))}{C['end']}")
            elif ty == "card":
                print(f"{t} {C['card']}CARD {ev['kind']}: {ev['data']}{C['end']}")
            elif ty in ("cancel", "handover", "clarify"):
                print(f"{t} {C['warn']}{ty.upper()} {ev}{C['end']}")
            elif ty == "turn_done":
                print(f"{t} {C['dim']}done T{ev['turn_id']} {ev['behaviour']} {ev.get('timings')}{C['end']}")
        elif src == "player" and k in ("started",) and e.get("stale"):
            print(f"{t} {C['bad']}STALE sentence playing after barge-in: {e.get('text')}{C['end']}")
        elif k in ("vad_barge_in", "timeout", "harness_error", "lab_error"):
            print(f"{t} {C['bad']}{k} {e}{C['end']}")


async def chat(args) -> int:
    factory, declared = load_factory(args.harness)
    sc = Scenario(id="chat", steps=[], lang=args.lang, dialect=args.dialect, profile=args.profile, now=args.now,
                  stt=args.stt)
    llm_mode = args.llm if args.llm != "auto" else "auto"
    run = SessionRun(factory, sc, speed=args.speed, llm_mode=llm_mode, turn_timeout_s=args.turn_timeout,
                     harness_name=args.harness, contract_declared=declared)
    show = [False]
    run.timeline = PrintingTimeline(show)
    print(__doc__)
    print(f"harness {args.harness} (contract {declared}), lang {args.lang}, profile {args.profile}, llm {llm_mode}")
    lines: asyncio.Queue = asyncio.Queue()
    loop = asyncio.get_running_loop()

    def reader():
        for line in sys.stdin:
            loop.call_soon_threadsafe(lines.put_nowait, line.rstrip("\n"))
        loop.call_soon_threadsafe(lines.put_nowait, "/quit")
    threading.Thread(target=reader, daemon=True).start()

    from css_contract import SessionConfig, SessionEnd, SessionStart, UiEvent
    from .downstream import Player
    run.player = Player(feed=run.feed, log=run.log, now_ms=run.now_ms, speed=run.speed, dialect=sc.dialect)
    run.player.word_listeners.append(run._on_word)
    run.session = factory(SessionConfig(lang=sc.lang, dialect=sc.dialect), run.lab.deps)
    tasks = [asyncio.create_task(run.consume()), asyncio.create_task(run.player.run())]
    await run.feed(SessionStart("chat", sc.lang, sc.dialect, sc.profile, True))
    speaking: asyncio.Task | None = None
    idx = 0
    while True:
        line = (await lines.get()).strip()
        if not line:
            continue
        if line == "/quit":
            break
        if line == "/events":
            show[0] = not show[0]
            continue
        if line.startswith("/"):
            cmd, _, arg = line[1:].partition(" ")
            ev = {"login": UiEvent("login", {"profile_token": arg}), "logout": UiEvent("logout", {}),
                  "simple": UiEvent("detail_level", {"level": "simple"}),
                  "normal": UiEvent("detail_level", {"level": "normal"}), "repeat": UiEvent("repeat", {})}.get(cmd)
            if cmd == "clock":
                run.lab.clock.set(arg)
                print(f"clock -> {arg}")
            elif ev:
                await run.feed(ev)
            else:
                print("unknown command")
            continue
        if speaking and not speaking.done():
            await speaking
        idx += 1
        speaking = asyncio.create_task(run.speak(Step("speak", text=line, when={"after": "now"},
                                                      backchannel=len(line.split()) < 2), idx, None))
    await run.feed(SessionEnd("chat_end"))
    await asyncio.sleep(0.3)
    await run.session.close()
    run.player.close()
    for t in tasks:
        t.cancel()
    calls = run.lab.spy.calls
    print(f"\n{len(calls)} LLM calls; identifiers sent to the LLM: {run.lab.spy.pii_leaks() or 'none'}")
    return 0
