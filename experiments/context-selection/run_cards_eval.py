"""Stress test on the digest cards: does the right piece of knowledge reach the answering model?

Index entries (what a customer question is matched against):
    qa       one written-down customer question with its checked answer
    section  the facts and processes under one ### heading (cut at about 200 words)
    term     one glossary term

A test question was written for one web page. An entry counts as right when it cites that page
("cites the page"), and as strictly right when it also holds at least half of the words of the
sentence that answers the question ("holds the answer").

    python run_cards_eval.py --kb <css-website-knowledge> --env <file with LLM_BASE_URL, LLM_API_KEY>
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

import cards as C
import selection as S
from check_knowledge import norm_url

HERE = Path(__file__).parent
WORD = re.compile(r"[a-zäöüàâéèêçïôûß0-9]+")

REWRITE_SYSTEM = ("Du bekommst die gesprochene Frage einer Kundin oder eines Kunden einer Schweizer Krankenversicherung. "
                  "Sie kann in Mundart sein oder Fehler der Spracherkennung enthalten. Schreibe sie als eine klare Frage "
                  "in Standarddeutsch. Ändere den Inhalt nicht, füge nichts hinzu und beantworte sie nicht. Gib nur die "
                  "Frage aus.")
PICK_SYSTEM = ("Du wählst für die Schweizer Krankenversicherung CSS den Wissenseintrag aus, mit dem sich die gesprochene "
               "Frage einer Kundin oder eines Kunden beantworten lässt. Die Frage kann in Mundart sein oder Fehler der "
               "Spracherkennung enthalten. Achte darauf, worum es der Person wirklich geht. Antworte nur mit dem "
               "Buchstaben. Wenn kein Eintrag die Frage beantwortet, wähle den Buchstaben der letzten Zeile.")


def grams(text: str, n: int = 4) -> list:
    """Overlapping letter groups inside each word: 'Grundversicherig' still shares most of them
    with 'Grundversicherung'."""
    out = []
    for w in WORD.findall(text.lower()):
        if w in S.STOP:
            continue
        w = f"_{w}_"
        out.extend([w] if len(w) <= n else [w[i:i + n] for i in range(len(w) - n + 1)])
    return out


def entries_of(cards: list, max_words: int = 200) -> list:
    entries = []
    groups = defaultdict(list)
    for c in cards:
        urls = {norm_url(s["url"]) for s in c["sources"]}
        if c["kind"] == "qa":
            entries.append({"kind": "qa", "ids": [c["id"]], "topic": c["topic"], "urls": urls,
                            "match": f"{c['question']} {c['question']} {c['text']}",
                            "line": f"Frage: {c['question']} Antwort: {' '.join(c['text'].split()[:28])}",
                            "text": f"Frage: {c['question']}\nAntwort: {c['text']}"})
        elif c["kind"] == "term":
            entries.append({"kind": "term", "ids": [c["id"]], "topic": c["topic"], "urls": urls,
                            "match": f"{c.get('term', '')} {c['text']}", "line": f"Begriff: {c['text'][:220]}",
                            "text": c["text"]})
        elif c["kind"] in ("fact", "process"):
            groups[(c["topic"], c["section"])].append(c)
    for (topic, section), group in groups.items():
        title = group[0]["topic_title"]
        chunk, words = [], 0
        for c in group + [None]:
            if c is None or (chunk and words + c["words"] > max_words):
                body = "\n".join(x["text"] for x in chunk)
                entries.append({"kind": "section", "ids": [x["id"] for x in chunk], "topic": topic,
                                "urls": {norm_url(s["url"]) for x in chunk for s in x["sources"]},
                                "match": f"{title} {section} {section} {body}",
                                "line": f"{section} ({title[:50]}): {' '.join(body.split()[:36])}",
                                "text": f"{section}\n{body}"})
                chunk, words = [], 0
            if c is not None:
                chunk.append(c)
                words += c["words"]
    return entries


def pick(llm, model, question: str, lines: list) -> dict:
    """One closed choice among the lines plus 'none', asked in two opposite orders."""
    t0 = time.perf_counter()
    idx = list(range(len(lines)))

    def ask(order):
        letters = list(S.LETTERS[: len(order) + 1])
        listing = "\n".join(f"{l}) {lines[i]}" for l, i in zip(letters, order))
        listing += f"\n{letters[-1]}) Kein Eintrag beantwortet die Frage."
        msg = [{"role": "system", "content": PICK_SYSTEM},
               {"role": "user", "content": f"Frage: «{question}»\n\nEinträge:\n{listing}\n\nBuchstabe:"}]
        r = llm.chat(model, msg, max_tokens=2, top_logprobs=20)
        probs = S.option_probs(r["top"], letters)
        return {**{i: probs[l] for l, i in zip(letters, order)}, "none": probs[letters[-1]]}

    a, b = llm.pool.map(ask, [idx, idx[::-1]])
    return {"p": [(a[i] + b[i]) / 2 for i in idx], "p_none": (a["none"] + b["none"]) / 2,
            "seconds": time.perf_counter() - t0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kb", required=True)
    ap.add_argument("--env", default=None)
    ap.add_argument("--light", default="apertus-v1-5-8b")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--shortlist", type=int, default=8, help="how many entries Apertus chooses from")
    ap.add_argument("--tag", default="")
    args = ap.parse_args()
    kb = Path(args.kb)

    cards = C.build(kb)
    entries = entries_of(cards)
    n = len(entries)
    kinds = defaultdict(int)
    for e in entries:
        kinds[e["kind"]] += 1
    print(f"knowledge: {len(cards)} cards -> {n} index entries ({dict(kinds)})")
    t0 = time.perf_counter()
    words_index = S.BM25([e["match"] for e in entries])
    grams_index = S.BM25([e["match"] for e in entries], tokenizer=grams)
    stems = [set(S.tokens(e["text"])) for e in entries]
    print(f"index ready in {time.perf_counter() - t0:.1f}s")

    url_of = {}
    for line in open(kb / "manifest.jsonl", encoding="utf-8"):
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        url_of[r["file"].replace("\\", "/")] = norm_url(r["url"])
    cited = set().union(*(e["urls"] for e in entries))

    tests, out_of_scope = [], 0
    for f in sorted((HERE / "testset").glob("questions_part*.jsonl")):
        for line in open(f, encoding="utf-8"):
            r = json.loads(line)
            if r.get("skip"):
                continue
            gold = url_of.get(r["file"])
            if gold not in cited:
                out_of_scope += 2
                continue
            tests.append({"q": r["q_plain"], "kind": "plain", "gold": gold, "evidence": r.get("evidence_plain") or ""})
            tests.append({"q": r["q_hard"], "kind": r["hard_kind"], "gold": gold, "evidence": r.get("evidence_hard") or ""})
    off = [json.loads(l)["q"] for l in open(HERE / "testset" / "off_catalogue.jsonl", encoding="utf-8")]
    if args.limit:
        tests = tests[: args.limit]
    print(f"tests: {len(tests)} questions whose page the digests cite ({out_of_scope} questions are about pages "
          f"no digest cites and are left out), {len(off)} off-topic")

    llm = S.Apertus(*S.load_env(args.env))

    def order_of(scores):
        return np.argsort(-scores, kind="stable")

    def run(q: str):
        t = {}
        t0 = time.perf_counter()
        o_words, o_grams = order_of(words_index.scores(q)), order_of(grams_index.scores(q))
        both = S.rrf([o_words, o_grams])
        t["search"] = time.perf_counter() - t0
        t0 = time.perf_counter()
        r = llm.chat(args.light, [{"role": "system", "content": REWRITE_SYSTEM}, {"role": "user", "content": q}],
                     max_tokens=90, top_logprobs=0)
        rewrite = r["text"].strip().split("\n")[0][:400]
        t["rewrite"] = time.perf_counter() - t0
        fused = S.rrf([o_words, o_grams, order_of(words_index.scores(rewrite)), order_of(grams_index.scores(rewrite))])
        short = [int(i) for i in fused[: args.shortlist]]
        p = pick(llm, args.light, q, [entries[i]["line"] for i in short])
        t["pick"] = p["seconds"]
        ranked = [i for _, i in sorted(zip([-x for x in p["p"]], short), key=lambda z: z[0])]   # stable: ties keep search order
        final = ranked + [int(i) for i in fused[args.shortlist:]]
        return {"orders": {"words": o_words, "letter groups": o_grams, "both": both, "both + rewrite": fused,
                           "Apertus picks": np.array(final)},
                "rewrite": rewrite, "p_top": max(p["p"]), "p_none": p["p_none"], "seconds": t,
                "packet": final[:3]}

    methods = ["words", "letter groups", "both", "both + rewrite", "Apertus picks"]
    rows = []
    for k, test in enumerate(tests):
        res = run(test["q"])
        ev = set(S.tokens(test["evidence"]))
        loose = np.array([test["gold"] in e["urls"] for e in entries])
        strict = np.array([loose[i] and len(ev) > 0 and len(ev & stems[i]) / len(ev) >= 0.5 for i in range(n)])
        row = {"q": test["q"], "kind": test["kind"], "gold": test["gold"], "rewrite": res["rewrite"],
               "p_top": round(res["p_top"], 3), "p_none": round(res["p_none"], 3),
               "seconds": {a: round(b, 3) for a, b in res["seconds"].items()},
               "packet": [entries[i]["ids"][0] for i in res["packet"]], "has_strict": bool(strict.any()),
               "rank": {}, "rank_strict": {}}
        for m in methods:
            o = res["orders"][m]
            row["rank"][m] = int(np.argmax(loose[o])) + 1
            row["rank_strict"][m] = int(np.argmax(strict[o])) + 1 if strict.any() else 0
        rows.append(row)
        if (k + 1) % 25 == 0:
            print(f"  {k + 1}/{len(tests)} done, {llm.calls} gateway calls, {llm.errors} retries", flush=True)
    off_rows = []
    for q in off:
        res = run(q)
        off_rows.append({"q": q, "p_top": round(res["p_top"], 3), "p_none": round(res["p_none"], 3),
                         "top": entries[res["packet"][0]]["line"][:120]})

    def table(sel, key, title):
        if not sel:
            return {}
        print(f"\n{title} (n={len(sel)})")
        print(f"  {'method':<18}{'first':>7}{'in 3':>7}{'in 5':>7}")
        out = {}
        for m in methods:
            ranks = [r[key][m] for r in sel]
            hit = [sum(1 for x in ranks if 0 < x <= k) / len(sel) for k in (1, 3, 5)]
            out[m] = hit
            print(f"  {m:<18}" + "".join(f"{h:>7.0%}" for h in hit))
        return out

    summary = {"cites the page": {}, "holds the answer": {}}
    table(rows, "rank", "All questions: an entry that cites the right page")
    for kind in ("all", "plain", "dialect", "asr", "indirect"):
        sel = [r for r in rows if kind == "all" or r["kind"] == kind]
        summary["cites the page"][kind] = table(sel, "rank", f"{kind}: cites the right page") if kind != "all" else \
            {m: [sum(1 for r in sel if r["rank"][m] <= k) / len(sel) for k in (1, 3, 5)] for m in methods}
    strict_rows = [r for r in rows if r["has_strict"]]
    for kind in ("all", "plain", "dialect", "asr", "indirect"):
        sel = [r for r in strict_rows if kind == "all" or r["kind"] == kind]
        summary["holds the answer"][kind] = table(sel, "rank_strict", f"{kind}: an entry that also holds the answer sentence")

    caught = sum(1 for r in off_rows if r["p_none"] >= 0.5)
    flagged = [r for r in rows if r["p_none"] >= 0.5]
    print(f"\n'Nothing fits': off-topic questions caught {caught} of {len(off_rows)}; real questions flagged "
          f"{len(flagged)} of {len(rows)} (of those, first pick in fact wrong: "
          f"{sum(1 for r in flagged if r['rank']['Apertus picks'] > 1)})")
    lat = {}
    print("\nSeconds per step (median / 95th percentile):")
    for step in ("search", "rewrite", "pick"):
        v = sorted(r["seconds"][step] for r in rows)
        lat[step] = [statistics.median(v), v[int(len(v) * .95) - 1]]
        print(f"  {step:<9}{lat[step][0]:.2f} / {lat[step][1]:.2f}")
    tot = sorted(sum(r["seconds"].values()) for r in rows)
    lat["whole selection"] = [statistics.median(tot), tot[int(len(tot) * .95) - 1]]
    print(f"  whole selection: {lat['whole selection'][0]:.2f} / {lat['whole selection'][1]:.2f}")
    print(f"  gateway calls: {llm.calls}, retries {llm.errors}")

    name = args.light.split("-")[-1] + ("_" + args.tag if args.tag else "")
    (HERE / "results").mkdir(exist_ok=True)
    json.dump({"model": args.light, "cards": len(cards), "entries": n, "questions": len(rows),
               "left_out": out_of_scope, "summary": summary, "latency_s": lat, "off_caught": caught,
               "gateway_calls": llm.calls, "retries": llm.errors, "rows": rows, "off_rows": off_rows},
              open(HERE / "results" / f"cards_{name}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\nwritten: results/cards_{name}.json")


if __name__ == "__main__":
    main()
