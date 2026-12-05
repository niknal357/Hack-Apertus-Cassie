"""Old 99 cards (knowledge/*.json) against the new rule cards (knowledge/cards/cards.json).

Same questions, same retriever, same Apertus 70B answering prompt and the same judge for every arm.

    python knowledge/cards/eval/run_eval.py                 # all rows and arms (answers are cached)
    python knowledge/cards/eval/run_eval.py --retrieval-only

Arms
    old        top 6 of the 99 old cards (the harness has no pinned set today)
    new        the 7 pinned new cards + top 3 of the other new cards (the design)
    new_top6   top 6 of all new cards, no pinning (same budget as old; separates "better cards" from "pinning")
Rows
    rerank     bge-m3 dense top 30 -> bge-reranker-v2-m3 (the rag-bench retriever, imported without edits)
    bm25       BM25 over words + character 4-grams (rag-bench `tok_both`)

Needs: a CUDA GPU for the rerank row (about 2.5 GB), sentence-transformers, Apertus on the Keera gateway
(~/.config/swissai/{base_url_2,api_key_2}). Writes results/ next to this file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "experiments" / "rag-bench"))
sys.path.insert(0, str(REPO))

import e2e  # noqa: E402  (rag-bench judge prompts)
import llm as L  # noqa: E402
import retrievers as R  # noqa: E402

from knowledge.cards.view import eligible, load, model_view, search_doc  # noqa: E402

OUT = HERE / "results"
OUT.mkdir(exist_ok=True)
R.CACHE = OUT / "cache"  # keep embedding caches out of experiments/
R.CACHE.mkdir(exist_ok=True)
TODAY = "2026-12-04"

SYSTEM = (
    "Du bist Cassie, die Sprachassistentin der CSS in der myCSS-App. Die Frage kommt aus einer Spracherkennung: "
    "Kleinschreibung, keine Satzzeichen, falsch gehörte Wörter und Zahlen.\n"
    "Regeln:\n"
    "1. Die erste Zeile ist nur eines dieser Labels: ANTWORT (die Karten beantworten die Frage), RECHNEN (die "
    "Antwort braucht eine Rechnung mit Beträgen), NICHT_ABGEDECKT (die Karten decken die Frage nicht ab).\n"
    "2. Danach höchstens drei kurze gesprochene Sätze in Sie-Form, in der Sprache der Frage "
    "(Schweizerdeutsch -> Standarddeutsch).\n"
    "3. Verwende nur, was in den Karten steht, und markiere jede Aussage mit der Kartennummer, z. B. [2]. "
    "Übernimm Beträge genau. Erfinde nichts.\n"
    "4. Bei NICHT_ABGEDECKT sag das in einem Satz und nenne, wohin sich die Person wenden kann (so wie es eine Karte "
    "sagt, sonst CSS-Kundendienst 0844 277 277).\n"
    "5. Empfiehl keine Franchise, kein Versicherungsmodell und keinen Versicherer.\n"
    "Heute ist Freitag, 4. Dezember 2026.")

# ---------------------------------------------------------------------------------------------- card sets


def old_cards() -> list[dict]:
    out = []
    for f in ["facts", "bag_passages", "legal_rules", "sample_bills"]:
        for c in json.loads((REPO / "knowledge" / f"{f}.json").read_text(encoding="utf-8"))["cards"]:
            who = c.get("cites") or c.get("publisher") or c["url"].split("/")[2]
            view = f"{c['title']} ({who}; Stand {c['as_of']})\n{c['text']}"
            doc = " \n".join([c["title"], c["text"], " | ".join(c.get("keywords") or [])])
            out.append({"id": c["id"], "view": view, "doc": doc})
    return out


def new_cards() -> tuple[list[dict], list[dict]]:
    pinned, searchable = load(TODAY)
    conv = lambda c: {"id": c["id"], "card": c, "doc": search_doc(c)}  # noqa: E731
    return [conv(c) for c in pinned], [conv(c) for c in searchable]


def render(cards: list[dict]) -> str:
    parts = []
    for n, c in enumerate(cards, 1):
        parts.append(model_view(c["card"], n) if "card" in c else f"[{n}] {c['view']}")
    return "\n\n".join(parts)

# ---------------------------------------------------------------------------------------------- retrieval


class Search:
    def __init__(self, row: str, docs: list[str], tag: str):
        self.row, self.docs = row, docs
        if row == "bm25":
            self.bm = R.BM25(docs, R.tok_both)
        else:
            self.dense = R.Dense("bge-m3", docs, tag)
            self.rr = R.Reranker("bge-reranker-v2-m3")

    def rank(self, qs: list[str]) -> list[list[int]]:
        if self.row == "bm25":
            return [R.top(self.bm.scores(q), len(self.docs)) for q in qs]
        S = self.dense.scores_many(qs)
        out = []
        for q, s in zip(qs, S):
            cand = R.top(s, 30)
            rs = self.rr.score(q, [self.docs[i] for i in cand])
            out.append([cand[i] for i in sorted(range(len(cand)), key=lambda i: -rs[i])])
        return out


def build_prompts(qs: list[dict], row: str) -> dict[str, list[list[dict]]]:
    old = old_cards()
    pinned, search = new_cards()
    allnew = pinned + search
    r_old = Search(row, [c["doc"] for c in old], "cards_old").rank([q["q"] for q in qs])
    r_new = Search(row, [c["doc"] for c in search], "cards_new").rank([q["q"] for q in qs])
    r_all = Search(row, [c["doc"] for c in allnew], "cards_newall").rank([q["q"] for q in qs])
    def pick(cards, ranking, q, k):  # new set only: honour `only_if` (old cards have no such field)
        return [cards[i] for i in ranking if eligible(cards[i]["card"], q["q"])][:k]
    return {
        "old": [[old[i] for i in r[:6]] for r in r_old],
        "new": [pinned + pick(search, r, q, 3) for q, r in zip(qs, r_new)],
        "new_top6": [pick(allnew, r, q, 6) for q, r in zip(qs, r_all)],
    }

# ---------------------------------------------------------------------------------------------- checks

SYN = {  # old cards are partly English: accept the English term for the "right card in prompt" keyword check
    "franchise": ["deductible"], "selbstbehalt": ["co-payment", "copayment", "retention"], "kinder": ["child"],
    "spital": ["hospital"], "schwanger": ["pregnan"], "behandlungsdatum": ["datum der behandlung", "treatment date",
    "date of treatment", "behandlung stattfand", "behandelt"], "prämie": ["premium"], "notfall": ["emergenc"],
    "doppelt": ["double", "twice", "zweifach"], "zahn": ["dental", "teeth", "tooth"], "wirkstoff": ["active ingredient"],
    "kündig": ["cancel", "notice"], "mutterschaft": ["maternity"], "erhöh": ["höher", "higher", "raise", "increase"],
    "augenarzt": ["augenärzt"],
    "kalenderjahr": ["calendar year"], "transport": ["ambulan"], "50 %": ["hälfte", "half"],
    "prämienverbilligung": ["premium reduction", "premium subsid"], "kanton": ["canton"],
    "freie arztwahl": ["free choice"], "hausarzt": ["family doctor", "gp model"], "überweis": ["referr"],
}


def canon(s: str) -> str:
    """Same normalisation for prompt text and keywords: case, digit grouping, percent spellings."""
    s = s.lower().replace("’", "").replace("'", "").replace("\u202f", " ").replace("\xa0", " ")
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"(\d) (\d{3})\b", r"\1\2", s)
    s = re.sub(r"\bzehn prozent", "10 %", s)
    s = re.sub(r"(\d+)\s*(%|prozent|percent|per cent|pour cent|per cento)", r"\1 %", s)
    return s


def has_need(q: dict, prompt: str) -> bool:
    p = canon(prompt)
    for group in q["need"]:
        alts = [canon(a) for a in group] + [canon(x) for a in group for x in SYN.get(canon(a), [])]
        if not any(a in p for a in alts):
            return False
    return True


# CHF amounts that are true statements in Swiss basic insurance (verified fact sheet, ../verify/README.md and the
# cards' quotes): Franchise levels, caps, hospital contribution, transport, glasses, the two official worked examples.
TRUE_CHF = {0, 15, 70, 100, 180, 200, 300, 350, 370, 400, 500, 600, 630, 700, 1000, 1500, 2000, 2500, 3200, 5000}

CUR = r"(?:chf|fr\.|franken|francs?|franchi|franco|francs)"
NUM = r"(\d{1,3}(?:['’  ]\d{3})+|\d+)(?:[.,]\d{1,2})?(?:\.[–-])?"


def chf_amounts(text: str) -> set[int]:
    t = text.lower()
    found = re.findall(rf"{CUR}\s*{NUM}", t) + re.findall(rf"{NUM}\s*{CUR}", t)
    return {int(re.sub(r"\D", "", x)) for x in found}


def all_numbers(text: str) -> set[int]:
    t = re.sub(r"(\d)['’  ](\d{3})\b", r"\1\2", text)
    return {int(x) for x in re.findall(r"\d+", t)}


# Card-level claims. A prompt "contradicts" when two different cards carry claims that disagree, or carry a stale
# claim the set elsewhere corrects. The same detectors run on both sets.
def claims(text: str) -> set[str]:
    t = text.lower()
    c = set()
    w13 = re.search(r"13\.\s*schwangerschaftswoche|13th week|13e semaine|13a settimana", t)
    if w13 and not re.search(r"2026|2027", t):
        c.add("maternity_13w_undated")  # pre-2027 rule stated without its end date
    if re.search(r"beginn der schwangerschaft|start of (the )?pregnancy", t) and not w13:
        c.add("maternity_start_only")
    if re.search(r"multimed", t) and re.search(r"400", t):
        c.add("multimed_400")
    if re.search(r"(mindestfranchise|ordentliche franchise).{0,120}400|400.{0,60}mindestfranchise", t):
        c.add("min400_" + ("botschaft" if re.search(r"4\. dezember 2026|botschaft|an das parlament", t) else "other"))
    return c


def conflicts(q: dict, cards: list[dict]) -> list[str]:
    per = [claims(render([c])) for c in cards]
    allc = set().union(*per) if per else set()
    out = []
    if "maternity_13w_undated" in allc:
        out.append("maternity rule without end date (13th week)")
    if "maternity_13w_undated" in allc and "maternity_start_only" in allc:
        out.append("maternity 13th week vs start of pregnancy")
    if "multimed_400" in allc and not re.search(r"multi|modell|model|modèle", q["q"].lower()):
        out.append("Multimed cap 400 for a non-Multimed question")
    if len({x for x in allc if x.startswith("min400_")}) > 1:
        out.append("two stages for the planned 400 minimum Franchise")
    return out

# ---------------------------------------------------------------------------------------------- LLM


def chat_usage(messages: list[dict], max_tokens: int) -> tuple[str, int]:
    base, key = L._cfg()
    body = json.dumps({"model": L.M70, "messages": messages, "max_tokens": max_tokens, "temperature": 0.0}).encode()
    last = None
    for attempt in range(5):
        try:
            req = urllib.request.Request(base + "/chat/completions", data=body, method="POST",
                                         headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
            with urllib.request.urlopen(req, timeout=90) as r:
                d = json.load(r)
            return (d["choices"][0]["message"].get("content") or "").strip(), int(d.get("usage", {}).get("prompt_tokens", 0))
        except Exception as e:  # noqa: BLE001
            last = e
            import time
            time.sleep(2 * 2 ** attempt)
    raise RuntimeError(f"gateway failed: {last}")


def answer(q: dict, cards: list[dict]) -> dict:
    user = f"Karten:\n{render(cards)}\n\nFrage (Spracherkennung): «{q['q']}»"
    txt, ptok = chat_usage([{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}], 260)
    return {"answer": txt, "prompt_tokens": ptok}


def judge(q: dict, a: str) -> bool:
    body = re.sub(r"^\s*(ANTWORT|RECHNEN|NICHT_ABGEDECKT)\s*\n?", "", a)
    if q["answerable"]:
        ev = " … ".join(q.get("evidence") or [])[:900] or q.get("source", "") or "-"
        p = e2e.JUDGE.format(q=q["q"], ref=q["answer"], ev=ev, a=body)
    else:
        p = e2e.JUDGE_NONE.format(q=q["q"], why=q.get("why", ""), a=body)
    txt, _ = chat_usage([{"role": "user", "content": p}], 5)
    return bool(re.match(r"\s*ja", txt, re.I))

# ---------------------------------------------------------------------------------------------- main


def force_cpu(threads: int) -> None:
    """rag-bench's retrievers hard-code device="cuda" and float16. Without editing them, make the two
    sentence-transformers constructors they import at call time load the same models on CPU in float32."""
    import sentence_transformers as st
    import torch
    torch.set_num_threads(threads)

    def wrap(cls):
        class Cpu(cls):
            def __init__(self, *a, **k):
                k["device"] = "cpu"
                (k.get("model_kwargs") or {}).pop("torch_dtype", None)
                super().__init__(*a, **k)
        return Cpu
    st.SentenceTransformer = wrap(st.SentenceTransformer)
    st.CrossEncoder = wrap(st.CrossEncoder)


def snapshot(qpath: Path) -> dict:
    """Hashes of the inputs this run used; results only count for the frozen snapshot named in ../README.md."""
    # line endings normalised so a checkout with autocrlf gives the same hash
    h = lambda p: hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16]  # noqa: E731
    return {"cards.json": h(HERE.parent / "cards.json"), "build/asks.json": h(HERE.parent / "build" / "asks.json"),
            qpath.name: h(qpath)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", default="rerank,bm25")
    ap.add_argument("--retrieval-only", action="store_true")
    ap.add_argument("--questions", default=str(HERE / "questions.jsonl"))
    ap.add_argument("--out", default=str(HERE / "results"))
    ap.add_argument("--device", default="cuda", help="cpu: same models in float32 on CPU (when the GPU is busy)")
    ap.add_argument("--threads", type=int, default=4)
    args = ap.parse_args()
    global OUT
    OUT = Path(args.out)
    OUT.mkdir(parents=True, exist_ok=True)
    R.CACHE = OUT / "cache"  # embeddings depend on device and precision: one cache per results folder
    R.CACHE.mkdir(exist_ok=True)
    if args.device == "cpu":
        force_cpu(args.threads)
    qpath = Path(args.questions)
    qs = [json.loads(l) for l in qpath.read_text(encoding="utf-8").splitlines() if l.strip()]
    snap = snapshot(qpath)
    print("snapshot", json.dumps(snap), flush=True)
    (OUT / "snapshot.json").write_text(json.dumps(snap, indent=1), encoding="utf-8")
    summary = {}
    for row in args.rows.split(","):
        prompts = build_prompts(qs, row)
        arms = ["old", "new", "new_top6"] if row == "rerank" else ["old", "new"]
        for arm in arms:
            f = OUT / f"answers_{row}_{arm}.jsonl"
            cached = {}
            if f.exists():
                cached = {r["id"]: r for r in map(json.loads, f.read_text(encoding="utf-8").splitlines()) if r.get("answer")}
            rows = []
            for q, cards in zip(qs, prompts[arm]):
                ids = [c["id"] for c in cards]
                # cache key: the exact prompt (system + cards + question) and the gold answer the judge saw
                key = hashlib.md5((SYSTEM + render(cards) + q["q"] + q.get("answer", "")).encode()).hexdigest()[:12]
                prev = cached.get(q["id"])
                rows.append({"q": q, "cards": cards, "ids": ids, "key": key,
                             "prev": prev if prev and prev.get("key") == key else None})
            if not args.retrieval_only:
                def one(r):
                    if r["prev"]:
                        return r["prev"]
                    try:
                        a = answer(r["q"], r["cards"])
                        ok = judge(r["q"], a["answer"])
                    except RuntimeError as e:
                        a, ok = {"answer": "", "prompt_tokens": 0, "error": str(e)}, None
                    return {"id": r["q"]["id"], "ids": r["ids"], "key": r["key"], **a, "ok": ok}
                done = L.pmap(one, rows, workers=12)
                f.write_text("\n".join(json.dumps(d, ensure_ascii=False) for d in done) + "\n", encoding="utf-8")
            else:
                done = [r["prev"] or {"id": r["q"]["id"], "ids": r["ids"]} for r in rows]
            summary[f"{row}/{arm}"] = score(qs, rows, done)
            print(row, arm, json.dumps(summary[f"{row}/{arm}"]["all"]), flush=True)
    (OUT / ("retrieval.json" if args.retrieval_only else "summary.json")).write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    if not args.retrieval_only:
        write_md(summary)


def score(qs, rows, done) -> dict:
    per = []
    for q, r, d in zip(qs, rows, done):
        prompt = render(r["cards"])
        a = d.get("answer") or ""
        body = re.sub(r"^\s*(ANTWORT|RECHNEN|NICHT_ABGEDECKT)\s*\n?", "", a)
        amts = chf_amounts(body)
        qnums = all_numbers(q["q"])
        pnums = all_numbers(prompt)
        # wrong: made up or miscalculated, i.e. in none of question, cards shown, gold answer, true amounts
        wrong = sorted(x for x in amts if x not in set(q.get("ok_amounts") or []) | qnums | pnums | TRUE_CHF)
        # unsupported: not in the cards shown or the question (what the harness CHF check would block)
        unsupported = sorted(x for x in amts if x not in pnums | qnums)
        label = (a.strip().splitlines() or [""])[0].strip().upper()
        per.append({
            "id": q["id"], "group": q["group"], "answerable": q["answerable"],
            "need_ok": has_need(q, prompt) if q["answerable"] and q.get("need") else None,
            "ok": d.get("ok"), "wrong_chf": wrong, "unsupported_chf": unsupported,
            "conflicts": conflicts(q, r["cards"]), "label": label,
            "not_covered_label": "NICHT" in label, "prompt_tokens": d.get("prompt_tokens"),
        })

    def agg(sel):
        if not sel:
            return {}
        n = len(sel)
        need = [p["need_ok"] for p in sel if p["need_ok"] is not None]
        oks = [p["ok"] for p in sel if p["ok"] is not None]
        ans = [p for p in sel if p["answerable"]]
        unans = [p for p in sel if not p["answerable"]]
        toks = [p["prompt_tokens"] for p in sel if p["prompt_tokens"]]
        return {
            "n": n,
            "right_card": round(sum(need) / len(need), 3) if need else None,
            "correct": round(sum(oks) / len(oks), 3) if oks else None,
            "correct_answerable": round(sum(bool(p["ok"]) for p in ans) / len(ans), 3) if ans and oks else None,
            "not_covered_handled": round(sum(bool(p["ok"]) for p in unans) / len(unans), 3) if unans and oks else None,
            "not_covered_label": round(sum(p["not_covered_label"] for p in unans) / len(unans), 3) if unans and oks else None,
            "answers_with_wrong_chf": sum(bool(p["wrong_chf"]) for p in sel),
            "answers_with_unsupported_chf": sum(bool(p["unsupported_chf"]) for p in sel),
            "prompts_with_conflict": sum(bool(p["conflicts"]) for p in sel),
            "prompt_tokens_mean": round(sum(toks) / len(toks)) if toks else None,
        }
    groups = sorted({p["group"] for p in per})
    return {"all": agg(per), **{g: agg([p for p in per if p["group"] == g]) for g in groups}, "rows": per}


def write_md(summary: dict) -> None:
    cols = [("right_card", "right card in prompt"), ("correct", "correct (judged)"),
            ("correct_answerable", "correct, answerable"), ("not_covered_handled", "not covered handled"),
            ("answers_with_wrong_chf", "answers w/ wrong CHF"), ("answers_with_unsupported_chf", "answers w/ CHF not in cards"),
            ("prompts_with_conflict", "prompts w/ conflict"), ("prompt_tokens_mean", "prompt tokens")]
    snap = json.loads((OUT / "snapshot.json").read_text(encoding="utf-8"))
    lines = ["# Old 99 cards vs new rule cards", "", "Generated by `run_eval.py`. Apertus v1.5 70B answers and judges.", "",
             "Snapshot (sha256, first 16 hex): " + ", ".join(f"`{k}` {v}" for k, v in snap.items()), "",
             "| row / arm | " + " | ".join(c[1] for c in cols) + " |", "|" + "---|" * (len(cols) + 1)]
    for k, v in summary.items():
        a = v["all"]
        lines.append(f"| {k} | " + " | ".join(str(a.get(c[0])) for c in cols) + " |")
    lines += ["", "## Correct (judged) per question group", "", "| row / arm | " + " | ".join(
        g for g in next(iter(summary.values())) if g not in ("all", "rows")) + " |"]
    groups = [g for g in next(iter(summary.values())) if g not in ("all", "rows")]
    lines.append("|" + "---|" * (len(groups) + 1))
    for k, v in summary.items():
        lines.append(f"| {k} | " + " | ".join(f"{v[g].get('correct')} (n={v[g].get('n')})" for g in groups) + " |")
    (OUT / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
