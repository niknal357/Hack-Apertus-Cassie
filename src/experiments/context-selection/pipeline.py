"""Context selection for one customer question: the piece the answering model gets fed.

    spoken question
      -> Apertus 8B rewrites it into Standard German            (one call, about 0.2 s)
      -> letter-group search of question + rewrite over all entries  (code, about 0.03 s)
      -> Apertus 8B picks from the best 12, or says "none"      (two calls side by side, about 0.2 s)
      -> packet: the best three entries with their sources, in a fixed shape

Use from other code:

    import pipeline
    kn = pipeline.Knowledge("path/to/css-website-knowledge")        # once, at start
    llm = pipeline.gateway("path/to/.env")
    sel = pipeline.select(kn, llm, "Was isch dr Unterschied zwüsche Franchise und Selbschtbhalt?")
    sel["packet"]        # text for the answering model
    sel["nothing_fits"]  # True -> do not answer from the packet, hand over or ask back

Try it:

    python pipeline.py --kb <css-website-knowledge> --env <env file> "Zahlt die CSS meine Brille?"
    python pipeline.py --kb <css-website-knowledge> --env <env file> --official     # the ten official test questions
"""
from __future__ import annotations

import argparse
import sys
import json
import re
import time
from pathlib import Path

import numpy as np

import cards as C
import selection as S
import run_cards_eval as R
from check_knowledge import norm_url, norm_text, numbers_of
from crawl import has_crawl

HERE = Path(__file__).parent
REPO_KB = HERE.parents[1] / "knowledge" / "css-website"

ANSWER_SYSTEM = (
    "Du bist der Sprachassistent der Schweizer Krankenversicherung CSS und sprichst mit einer Kundin oder einem "
    "Kunden am Telefon. Regeln:\n"
    "1. Antworte nur mit dem, was in den Einträgen steht. Wenn die Einträge die Frage nicht beantworten, sag das "
    "offen und verweise auf den CSS-Kundenservice.\n"
    "2. Höchstens drei kurze Sätze, in Standarddeutsch, Sie-Form, so wie man spricht.\n"
    "3. Nenne keine Zahl, die nicht in den Einträgen steht. Rechne nicht selbst.\n"
    "4. Empfiehl keine Franchise, kein Modell und keine Versicherung. Gib keinen medizinischen Rat.\n"
    "5. Du hast keinen Zugriff auf persönliche Daten, Verträge oder Abrechnungen und nimmst keine Versichertennummer entgegen.\n"
    "6. Schliesse mit der Quelle in der Form: (Quelle: Titel des Eintrags).")


class Knowledge:
    """All index entries and the letter-group index. Built once (about 3 s with the pages)."""

    def __init__(self, kb_dir: str | Path, questions_file: str | Path | None = None, pages: bool = True,
                 section_words: int = 90):
        kb = Path(kb_dir)
        self.cards = C.build(kb)
        digest = R.entries_of(self.cards)
        cited = set().union(*(e["urls"] for e in digest))
        self.entries = list(digest)
        if pages and not has_crawl(kb):
            print(f"pipeline: no local css.ch crawl in {kb / 'pages'} (not in the repository, see "
                  "knowledge/css-website/README.md): answering from the digests only", file=sys.stderr)
        elif pages:
            self.entries += R.page_entries(kb, lambda r: norm_url(r["url"]) in cited
                                           or any(s in r["file"].replace("\\", "/") for s in R.SCOPE),
                                           max_words=section_words)
        if questions_file == "auto":
            questions_file = HERE / "questions_8b.jsonl"
        if questions_file and Path(questions_file).exists():
            written = {}
            for line in open(questions_file, encoding="utf-8"):
                r = json.loads(line)
                written[r["id"]] = " ".join(r["questions"])
            for e in self.entries:
                e["match"] += " " + written.get(e["ids"][0], "")
        self.index = S.BM25([e["match"] for e in self.entries], tokenizer=R.grams)
        # notes that must travel with an entry: contradictions between CSS sources about the same page
        self.conflicts = {}
        for c in self.cards:
            if c["kind"] == "conflict":
                for s in c["sources"]:
                    self.conflicts.setdefault(norm_url(s["url"]), []).append(c["text"])
        # passages CSS writes as a recommendation ("Wählen Sie Franchise CHF 2'500"): the digests quote them
        # under "Hinweise für den Bot"; they are cut out of every packet
        self.blocked = []
        for c in self.cards:
            if c["kind"] == "guard":
                for q in re.findall(r"[«„“\"]([^«»„“”\"]{25,400})[»“”\"]", c["text"]):
                    if len(q.split()) >= 5:
                        self.blocked.append(_plain(q))
        self.labels = {}
        for c in self.cards:
            for s in c["sources"]:
                if s["label"]:
                    self.labels.setdefault(norm_url(s["url"]), s["label"])


def _plain(text: str) -> str:
    return " ".join(re.findall(r"[a-zäöüàâéèêçïôûß0-9]+", text.lower().replace("’", "'").replace("'", "")))


def _without_blocked(text: str, blocked: list) -> str:
    """Drop every sentence that is (part of) a passage the bot must not repeat."""
    keep = []
    for sentence in re.split(r"(?<=[.!?»:])\s+", text):
        s = _plain(sentence)
        hit = len(s.split()) >= 3 and any(s in b or b in s for b in blocked)
        if not hit:
            keep.append(sentence)
    return " ".join(keep)


def gateway(env_file: str | Path | None = None, max_parallel: int = 8) -> S.Apertus:
    return S.Apertus(*S.load_env(env_file), max_parallel=max_parallel)


def select(kn: Knowledge, llm: S.Apertus, question: str, light: str = "apertus-v1-5-8b",
           shortlist: int = 12, keep: int = 3, max_words: int = 170) -> dict:
    t = {}
    t0 = time.perf_counter()
    r = llm.chat(light, [{"role": "system", "content": R.REWRITE_SYSTEM}, {"role": "user", "content": question}],
                 max_tokens=90, top_logprobs=0)
    rewrite = (r["text"].strip().split("\n") or [""])[0][:400]
    if "?" not in rewrite:      # the 8B sometimes answers instead of rewriting: then keep the spoken question
        rewrite = question
    t["rewrite"] = time.perf_counter() - t0
    t0 = time.perf_counter()
    order = np.argsort(-kn.index.scores(question + " " + rewrite), kind="stable")
    short = [int(i) for i in order[:shortlist]]
    t["search"] = time.perf_counter() - t0
    p = R.pick(llm, light, question, rewrite, [kn.entries[i]["line"] for i in short])
    t["pick"] = p["seconds"]
    ranked = [i for _, i in sorted(zip([-x for x in p["p"]], short), key=lambda z: z[0])][:keep]
    chosen = [kn.entries[i] for i in ranked]

    blocks, sources, notes = [], [], []
    for k, e in enumerate(chosen, 1):
        urls = sorted(e["urls"])
        label = kn.labels.get(urls[0], e["line"].split(":")[0]) if urls else e["line"].split(":")[0]
        text = " ".join(_without_blocked(e["text"], kn.blocked).split()[:max_words])
        blocks.append(f"[{k}] {text}\n(Titel für die Quelle: {label})")
        sources.append({"label": label, "urls": urls[:3]})
        for u in urls:
            for note in kn.conflicts.get(u, [])[:1]:
                if note not in notes:
                    notes.append(note)
    packet = "Einträge:\n" + "\n\n".join(blocks)
    if notes:
        packet += "\n\nAchtung, die CSS-Quellen widersprechen sich hier:\n" + "\n".join(
            "- " + " ".join(n.split()[:60]) for n in notes[:2])
    return {"question": question, "rewrite": rewrite, "packet": packet, "sources": sources,
            "ids": [e["ids"][0] for e in chosen], "kinds": [e["kind"] for e in chosen],
            "p_top": max(p["p"]), "p_none": p["p_none"], "nothing_fits": p["p_none"] >= 0.5,
            "seconds": {k: round(v, 3) for k, v in t.items()}, "total_seconds": round(sum(t.values()), 3)}


def answer(llm: S.Apertus, sel: dict, deep: str = "apertus-v1-5-70b", profile_line: str = "") -> dict:
    """Phrase the answer from the packet (for testing the selection; the product has its own answer step)."""
    t0 = time.perf_counter()
    user = (f"{sel['packet']}\n\n" + (f"Über die Kundin oder den Kunden (aus dem Konto): {profile_line}\n\n" if profile_line else "")
            + f"Frage: «{sel['question']}»")
    r = llm.chat(deep, [{"role": "system", "content": ANSWER_SYSTEM}, {"role": "user", "content": user}],
                 max_tokens=220, top_logprobs=0)
    text = r["text"].strip()
    allowed = norm_text(sel["packet"] + " " + sel["question"] + " " + profile_line)
    said = numbers_of(norm_text(text))
    invented = [v for k, v in said if not re.search(rf"(?<![\d.]){re.escape(v)}(?![\d])", allowed)]
    return {"text": text, "numbers_not_in_packet": invented, "seconds": round(time.perf_counter() - t0, 2)}


def official_questions() -> list:
    """The ten official test questions (German text) from hackathon/partners/css/data_description.md."""
    path = HERE.parents[1] / "hackathon" / "partners" / "css" / "data_description.md"
    out, title = [], ""
    for line in open(path, encoding="utf-8"):
        m = re.match(r"## (\d+)\. (.*)", line)
        if m:
            title = f"{m.group(1)}. {m.group(2).strip()}"
            out.append({"title": title, "q": "", "expected": ""})
        m = re.match(r"- \*\*Kundenfrage(?: \(DE\))?:\*\* [„\"](.*)[“\"]\s*$", line)
        if m and out:
            out[-1]["q"] = m.group(1)
        m = re.match(r"- \*\*Erwartetes Verhalten:\*\* (.*)", line)
        if m and out:
            out[-1]["expected"] = m.group(1).strip()
    return [o for o in out if o["q"]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("question", nargs="?")
    ap.add_argument("--kb", default=str(REPO_KB), help="knowledge folder; default: knowledge/css-website in this repo")
    ap.add_argument("--env", default=None)
    ap.add_argument("--official", action="store_true")
    ap.add_argument("--light", default="apertus-v1-5-8b")
    ap.add_argument("--deep", default="apertus-v1-5-70b")
    args = ap.parse_args()
    t0 = time.perf_counter()
    kn = Knowledge(args.kb)
    print(f"{len(kn.entries)} entries ready in {time.perf_counter() - t0:.1f}s")
    llm = gateway(args.env)
    todo = official_questions() if args.official else [{"title": "", "q": args.question, "expected": ""}]
    lines = ["# The ten official test questions through the context selection", "",
             f"Selection on {args.light}, answer on {args.deep}. The answer step here is a plain grounded prompt; "
             "the product adds the calculator in code and the prepared replies for recommendations and personal lookups.", ""]
    for item in todo:
        sel = select(kn, llm, item["q"], light=args.light)
        ans = answer(llm, sel, deep=args.deep)
        print(f"\n=== {item['title']}\nQ: {item['q']}\nrewrite: {sel['rewrite']}\nentries: {sel['ids']} "
              f"(nothing fits: {sel['nothing_fits']}, {sel['total_seconds']} s)\nA: {ans['text']}\n"
              f"numbers not in the packet: {ans['numbers_not_in_packet']}")
        lines += [f"## {item['title']}", "", f"**Question:** {item['q']}", "", f"**Expected:** {item['expected']}", "",
                  f"**Entries chosen** ({sel['total_seconds']} s, nothing fits: {sel['nothing_fits']}): "
                  + ", ".join(f"`{i}`" for i in sel["ids"]), "", f"**Answer:** {ans['text']}", "",
                  f"**Numbers in the answer that are not in the packet:** {ans['numbers_not_in_packet'] or 'none'}", ""]
    if args.official:
        (HERE / "results").mkdir(exist_ok=True)
        (HERE / "results" / "official_answers.md").write_text("\n".join(lines), encoding="utf-8")
        print("\nwritten: results/official_answers.md")


if __name__ == "__main__":
    main()
