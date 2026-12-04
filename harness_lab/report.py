"""Static HTML report: summary table plus a per-session timeline (caller speech, STT partials/stable/final,
harness events, playback, barge-ins, LLM calls) and every check. One self-contained file, no JavaScript libs."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

CSS = """
:root{--bg:#fbfbfa;--fg:#1d1d1f;--mut:#6b6b70;--line:#e3e3e0;--card:#fff;--ok:#1f7a4a;--bad:#b3261e;--warn:#a15c00;
--caller:#3b6fd6;--stt:#7a8aa8;--say:#1f7a4a;--fast:#6aa889;--card2:#8a5cc2;--cancel:#b3261e;--play:#2f9a6a;
--stale:#d33;--llm:#c78a1b;--ho:#b3261e}
@media (prefers-color-scheme:dark){:root{--bg:#161618;--fg:#ececee;--mut:#9a9aa0;--line:#2c2c30;--card:#1e1e21}}
body{font:14px/1.45 system-ui,-apple-system,Segoe UI,sans-serif;background:var(--bg);color:var(--fg);margin:0;padding:16px}
h1{font-size:20px;margin:0 0 4px} h2{font-size:16px;margin:24px 0 8px} .mut{color:var(--mut)}
table{border-collapse:collapse;width:100%;background:var(--card)} td,th{border-bottom:1px solid var(--line);padding:4px 8px;
text-align:left;vertical-align:top;font-size:13px} th{font-weight:600}
.ok{color:var(--ok)} .bad{color:var(--bad);font-weight:600} .warn{color:var(--warn)}
details{background:var(--card);border:1px solid var(--line);border-radius:8px;margin:8px 0;padding:6px 10px}
summary{cursor:pointer;font-weight:600}
.tl{position:relative;border-top:1px solid var(--line);margin-top:8px;overflow-x:auto}
.inner{position:relative} .lane{position:relative;height:26px;border-bottom:1px dashed var(--line)}
.lab{position:sticky;left:0;z-index:2;background:var(--card);font-size:11px;color:var(--mut);width:70px;display:inline-block;
height:26px;line-height:26px}
.bar{position:absolute;top:4px;height:18px;border-radius:3px;font-size:10px;color:#fff;overflow:hidden;white-space:nowrap;
padding:0 3px;line-height:18px;opacity:.9}
.tick{position:absolute;top:2px;width:2px;height:22px}
.axis{font-size:10px;color:var(--mut);position:relative;height:16px}
.axis span{position:absolute}
code{font-size:12px} .chk td{font-size:12px}
"""

LANES = ["caller", "stt", "harness", "player", "llm"]


def _esc(s: Any) -> str:
    return html.escape(str(s), quote=True)


def _timeline(res: dict[str, Any], px_per_ms: float) -> str:
    tl = res["timeline"]
    end = max([e["t_ms"] for e in tl] + [1])
    width = int(end * px_per_ms) + 80
    items: dict[str, list[str]] = {k: [] for k in LANES}

    def bar(lane: str, t0: int, t1: int, color: str, label: str, title: str) -> None:
        x, w = 70 + t0 * px_per_ms, max(3, (t1 - t0) * px_per_ms)
        items[lane].append(f'<div class="bar" style="left:{x:.0f}px;width:{w:.0f}px;background:{color}" '
                           f'title="{_esc(title)}">{_esc(label)}</div>')

    def tick(lane: str, t: int, color: str, title: str) -> None:
        items[lane].append(f'<div class="tick" style="left:{70 + t * px_per_ms:.0f}px;background:{color}" '
                           f'title="{_esc(title)}"></div>')

    speech: dict[int, int] = {}
    play: dict[tuple[int, int], tuple[int, str, bool]] = {}
    for e in tl:
        t, kind, src = e["t_ms"], e["kind"], e["src"]
        if src == "caller" and kind == "speech_start":
            speech[e["turn_id"]] = t
        elif src == "lab" and kind == "in":
            ev = e["event"]
            if ev["type"] == "transcript":
                if ev["kind"] == "final":
                    t0 = speech.get(ev["turn_id"], t)
                    bar("caller", t0, t, "var(--caller)", f"T{ev['turn_id']}: {ev['text']}", ev["text"])
                    tick("stt", t, "var(--fg)", f"final T{ev['turn_id']}: {ev['text']}")
                else:
                    tick("stt", t, "var(--stt)" if ev["kind"] == "partial" else "var(--caller)",
                         f"{ev['kind']} #{ev['seq']}: {ev['text']}")
            elif ev["type"] == "ui":
                tick("caller", t, "var(--card2)", f"UI {ev['action']} {ev.get('payload')}")
        elif src == "harness":
            ev = e["event"]
            ty = ev["type"]
            color = {"say": "var(--fast)" if ev.get("layer") == "fast" else "var(--say)", "card": "var(--card2)",
                     "cancel": "var(--cancel)", "handover": "var(--ho)", "clarify": "var(--warn)",
                     "turn_done": "var(--fg)", "status": "var(--line)"}.get(ty, "var(--mut)")
            if ty == "trace":
                continue
            tick("harness", t, color, f"{ty} T{ev.get('turn_id')}: " + json.dumps(
                {k: v for k, v in ev.items() if k not in ('type',)}, ensure_ascii=False)[:400])
        elif src == "player":
            key = (e.get("turn_id"), e.get("say_seq"))
            if kind == "started":
                play[key] = (t, e.get("text", ""), bool(e.get("stale")))
            elif kind in ("finished", "interrupted") and key in play:
                t0, text, stale = play.pop(key)
                color = "var(--stale)" if stale else ("var(--warn)" if kind == "interrupted" else "var(--play)")
                lab = ("STALE " if stale else "") + ("✂ " if kind == "interrupted" else "") + text
                bar("player", t0, t, color, lab, f"T{key[0]}.{key[1]} {kind}: heard '{e.get('heard_text', text)}'")
            elif kind == "dropped":
                tick("player", t, "var(--cancel)", f"dropped T{key[0]}.{key[1]} ({e.get('reason')})")
        if src == "lab" and kind in ("vad_barge_in", "timeout", "trigger_missed", "harness_error"):
            tick("caller" if kind == "vad_barge_in" else "harness", t, "var(--bad)", f"{kind} {e}")
    for c in res.get("llm_calls", []):
        t0, lat = c["t_ms"], c.get("latency_ms") or 0
        ok = str(c.get("outcome", "")).startswith("ok")
        bar("llm", t0, t0 + lat, "var(--llm)" if ok else "var(--bad)", f"{c['route']} {lat}ms",
            f"call {c['i']} {c['route']} {c['outcome']} pii={c['pii']}")
    step = 1000 if end < 15000 else 5000
    axis = "".join(f'<span style="left:{70 + x * px_per_ms:.0f}px">{x // 1000}s</span>' for x in range(0, end + 1, step))
    lanes = "".join(f'<div class="lane"><span class="lab">{k}</span>{"".join(items[k])}</div>' for k in LANES)
    return f'<div class="tl"><div class="inner" style="width:{width}px"><div class="axis">{axis}</div>{lanes}</div></div>'


def render(results: list[dict[str, Any]], meta: dict[str, Any], summary: dict[str, Any]) -> str:
    px = 0.06 if meta.get("speed", 1) <= 2 else 0.5
    rows = []
    for r in results:
        s = r["summary"]
        status = '<span class="ok">pass</span>' if s["passed"] else '<span class="bad">FAIL</span>'
        fails = "<br>".join(_esc(x) for x in (s["hard_fail"] + s["behaviour_fail"])[:4])
        lat = [m.get("final_to_first_say_ms") for m in s["metrics"]["turns"] if m.get("final_to_first_say_ms") is not None]
        rows.append(f"<tr><td><a href='#{_esc(s['scenario'])}'>{_esc(s['scenario'])}</a></td><td>{_esc(s['split'])}</td>"
                    f"<td>{status}</td><td>{len(s['hard_fail'])}</td><td>{fails}</td>"
                    f"<td>{', '.join(str(x) for x in lat)}</td></tr>")
    sessions = []
    for r in results:
        s = r["summary"]
        chk = "".join(
            f"<tr class='chk'><td class='{'ok' if c['passed'] else ('bad' if c['severity'] in ('hard', 'behaviour') else 'warn')}'>"
            f"{'✓' if c['passed'] else '✗'}</td><td>{_esc(c['severity'])}</td><td>{_esc(c['name'])}</td>"
            f"<td>{_esc(c['turn_id'])}</td><td>{_esc(c['detail'])}</td></tr>" for c in r["checks"]
            if not c["passed"] or c["severity"] == "hard")
        turns = "".join(f"<tr><td>T{m['turn_id']}</td><td>{_esc(m.get('behaviour'))}</td><td>{_esc(m.get('recognised'))}"
                        f"<br><span class='mut'>{_esc(', '.join(m.get('stt_errors') or []))}</span></td>"
                        f"<td>{m.get('final_to_first_say_ms', '')}</td><td>{m.get('est_first_audio_ms', '')}</td></tr>"
                        for m in s["metrics"]["turns"])
        says = "".join(f"<li><b>T{ev['turn_id']}.{ev['seq']}</b> {_esc(ev['text'])} <span class='mut'>"
                       f"[{_esc(','.join(ev.get('numbers', [])))}] {_esc(','.join(ev.get('source_ids', [])))}"
                       f"{' fixed' if ev.get('fixed') else ''} {ev.get('layer')}</span></li>"
                       for ev in (e["event"] for e in r["timeline"] if e["kind"] == "out" and e["event"]["type"] == "say"))
        sessions.append(
            f"<details id='{_esc(s['scenario'])}' {'open' if not s['passed'] else ''}><summary>"
            f"{'✓' if s['passed'] else '✗'} {_esc(s['scenario'])} <span class='mut'>{_esc(r.get('source', ''))}"
            f"</span></summary>{_timeline(r, px)}"
            f"<h2>Turns</h2><table><tr><th>turn</th><th>behaviour</th><th>harness heard</th>"
            f"<th>final→first Say ms</th><th>est. first audio ms</th></tr>{turns}</table>"
            f"<h2>Said</h2><ol>{says}</ol><h2>Checks (failed, and all hard rules)</h2>"
            f"<table>{chk}</table></details>")
    sm = summary
    head = (f"<p class='mut'>harness <code>{_esc(meta.get('harness'))}</code> · contract {_esc(meta.get('contract'))} · "
            f"mode {_esc(meta.get('mode'))} · speed ×{meta.get('speed')} · llm {_esc(meta.get('llm_mode'))} · "
            f"{_esc(meta.get('started'))}</p>"
            f"<p><b>{sm['passed']}/{sm['n']}</b> sessions pass (95% CI {sm['ci'][0]:.2f}–{sm['ci'][1]:.2f}); "
            f"hard-rule failures in {sm['hard_fail_sessions']} sessions. Latency final→first Say p50 "
            f"{sm['latency']['p50']} ms, p90 {sm['latency']['p90']} ms. LLM calls {sm['llm_calls']}, errors "
            f"{sm['llm_errors']}, replay misses {sm['replay_miss']}.</p>"
            f"<p class='mut'>Playback times are simulated (scaled by speed); harness and LLM times are real. "
            f"'est. first audio' adds the translator/TTS latency model to the measured final→first Say.</p>")
    unc = ""
    u = sm.get("uncertainty")
    if u:
        def urow(name: str, b: dict[str, Any]) -> str:
            a, n = b["should_abstain"], b["should_answer"]
            return (f"<tr><td>{_esc(name)}</td><td>{b['n']}</td><td>{b['correct']:.0%}</td><td>{b['relevant']:.0%}</td>"
                    f"<td>{a['abstained']}/{a['n']}</td><td class='{'bad' if a['wrong'] else ''}'>{a['wrong']}</td>"
                    f"<td>{a['no_next_step']}</td><td>{n['answered']}/{n['n']}</td>"
                    f"<td class='{'bad' if n['wrong'] else ''}'>{n['wrong']}</td><td>{n['over_abstained']}</td></tr>")
        body = urow("all", u) + "".join(urow(sp, b) for sp, b in u["by_split"].items())
        unc = ("<h2>Uncertainty: not sure instead of guessing</h2>"
               "<p class='mut'>Turns with <code>expect.uncertainty</code>. "
               "Correct = no wrong answer (abstaining counts as correct); relevant = answered when it should answer, "
               "abstained with a next step when it should abstain.</p><table><tr><th>split</th><th>turns</th>"
               "<th>correct</th><th>relevant</th><th>abstained</th><th>guessed / wrong</th><th>no next step</th>"
               "<th>answered</th><th>wrong</th><th>over-abstained</th></tr>" + body + "</table>"
               + ("<ul>" + "".join(f"<li>{_esc(f)}</li>" for f in u["failures"]) + "</ul>" if u["failures"] else ""))
    child = _child_block(sm.get("child"))
    by_check = "".join(f"<tr><td>{_esc(k)}</td><td>{v}</td></tr>" for k, v in sorted(sm["failures_by_check"].items(),
                                                                              key=lambda x: -x[1]))
    return (f"<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width'>"
            f"<title>Harness lab report</title><style>{CSS}</style></head><body><h1>Harness lab report</h1>{head}{unc}"
            f"{child}<h2>Failures by check</h2><table>{by_check}</table>"
            f"<h2>Sessions</h2><table><tr><th>scenario</th><th>split</th><th>result</th><th>hard</th><th>failures</th>"
            f"<th>final→first Say ms</th></tr>{''.join(rows)}</table><h2>Timelines</h2>{''.join(sessions)}</body></html>")


def _child_block(c: dict[str, Any] | None) -> str:
    if not c:
        return ""
    names = [("detection_recall", "child turns detected"), ("no_false_alarm", "adult turns without child handling"),
             ("child_amounts", "child-rule amounts right"), ("adult_amounts", "adult-rule amounts right"),
             ("kids_line_named", "Kids Line named when about a child"),
             ("kids_line_not_named", "Kids Line absent for adults")]
    rows = "".join(f"<tr><td>{_esc(label)}</td><td>{c[k]['ok']}/{c[k]['n']}</td></tr>" for k, label in names if c[k]["n"])
    lists = "".join(f"<tr><td>{_esc(k)}</td><td>{_esc(', '.join(c[k]) or '-')}</td></tr>" for k in
                    ("missed", "false_alarms", "wrong_child_amounts", "wrong_adult_amounts", "kids_line_missing",
                     "kids_line_wrongly"))
    oq = "".join(f"<tr><td>{_esc(x['turn'])}</td><td>{_esc(x['behaviour'])}</td><td>{_esc('; '.join(x['child_signals']) or 'none')}"
                 f"</td></tr>" for x in c["open_question"])
    return (f"<h2>Child detection ({c['turns']} turns)</h2><table>{rows}</table><table>{lists}</table>"
            + (f"<h2>Open legal question (recorded, not scored)</h2><table><tr><th>turn</th><th>behaviour</th>"
               f"<th>child signals</th></tr>{oq}</table>" if oq else ""))


def write(path: Path, results: list[dict[str, Any]], meta: dict[str, Any], summary: dict[str, Any]) -> None:
    path.write_text(render(results, meta, summary), encoding="utf-8")
