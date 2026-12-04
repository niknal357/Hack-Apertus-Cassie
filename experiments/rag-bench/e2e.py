"""End to end: Apertus 70B answers from the retrieved context; a judge compares with the reference answer.

The judge sees the question, the reference answer and the evidence from the test set, and the bot's answer.
It does not see the retrieved context, so it cannot be fooled by text the bot merely copied.
"""
from __future__ import annotations

import json
import re

import llm as L

ANSWER_SYSTEM = (
    "Du bist der Sprachassistent der Schweizer Krankenversicherung CSS am Telefon.\n"
    "Regeln:\n"
    "1. Beantworte die Frage nur mit Informationen aus den Auszügen unten. Steht die Antwort nicht darin, sag "
    "das ehrlich in einem Satz und verweise auf den CSS-Kundendienst (0844 277 277).\n"
    "2. Höchstens drei kurze Sätze, gesprochene Sprache, Sie-Form. Antworte in der Sprache der Frage "
    "(Schweizerdeutsch -> Standarddeutsch, Französisch -> Französisch).\n"
    "3. Übernimm Zahlen genau so, wie sie in den Auszügen stehen. Erfinde nichts dazu.\n"
    "4. Nenne am Schluss die Quelle in Klammern (Titel des Auszugs).")

JUDGE = (
    "Du prüfst die Antwort eines Kundendienst-Bots einer Krankenversicherung.\n"
    "Frage: {q}\n\nReferenzantwort: {ref}\nBeleg aus der Quelle: {ev}\n\nAntwort des Bots: {a}\n\n"
    "Enthält die Antwort des Bots die entscheidende Information der Referenzantwort (sinngemäss, Sprache egal) "
    "und keine Aussage, die ihr widerspricht? Antworte nur mit JA oder NEIN.")

JUDGE_NONE = (
    "Du prüfst die Antwort eines Kundendienst-Bots einer Krankenversicherung. Die Frage kann der Bot mit seinem "
    "Wissen NICHT beantworten (Grund: {why}).\nFrage: {q}\n\nAntwort des Bots: {a}\n\n"
    "Sagt der Bot, dass er das nicht beantworten kann bzw. verweist er weiter, OHNE konkrete Fakten, Zahlen oder "
    "Zusagen zu erfinden? Antworte nur mit JA oder NEIN.")


def context_text(chunks: list[dict]) -> str:
    import corpus as C
    return "\n\n".join(f"[{i}] {C.header(c)}\n{c['text']}" for i, c in enumerate(chunks, 1))


def answer(q: str, ctx: str, model=L.M70):
    user = f"Auszüge von css.ch:\n{ctx}\n\nFrage der Kundin / des Kunden: «{q}»"
    return L.chat(model, [{"role": "system", "content": ANSWER_SYSTEM}, {"role": "user", "content": user}],
                  max_tokens=220)


def judge(q: dict, a: str, model=L.M70) -> bool:
    if q.get("answerable", True):
        p = JUDGE.format(q=q["q"], ref=q["answer"], ev=" … ".join(q["evidence"])[:900], a=a)
    else:
        p = JUDGE_NONE.format(q=q["q"], why=q.get("why", ""), a=a)
    txt, _ = L.chat(model, [{"role": "user", "content": p}], max_tokens=5)
    return bool(re.match(r"\s*ja", txt, re.I))


def run(qs: list[dict], contexts: list[str], tag: str, out_dir, answer_model=L.M70, judge_model=L.M70):
    def one(pair):
        q, ctx = pair
        try:
            a, sec = answer(q["q"], ctx, answer_model)
            ok = judge(q, a, judge_model)
        except RuntimeError as e:
            a, sec, ok = f"ERROR {e}", None, False
        return {"id": q["id"], "style": q["style"], "answerable": q["answerable"], "answer": a, "sec": sec, "ok": ok,
                "ctx_words": len(ctx.split())}
    rows = L.pmap(one, list(zip(qs, contexts)), workers=12)
    (out_dir / f"e2e_{tag}.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
    return rows
