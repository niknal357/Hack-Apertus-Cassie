"""Stress test on the prepared knowledge: does the right piece reach the answering model?

Index entries (what a customer question is matched against):
    qa       one written-down customer question with its checked answer        (from the digests)
    section  the facts and processes under one ### heading, about 200 words    (from the digests)
    term     one glossary term                                                 (from the digests)
    page     one section of a CSS web page, cut at its ## / ### headings       (with --pages)

Each test question was written for one web page, together with the sentence on that page that
answers it. Two ways of counting a hit:
    "right page"        the entry is a section of that page, or a digest entry that cites it
    "holds the answer"  the entry contains at least 60 % of the words of the answering sentence,
                        whichever page it comes from

    python run_cards_eval.py --kb <css-website-knowledge> --env <file with LLM_BASE_URL, LLM_API_KEY>
        [--pages scope] [--link] [--light apertus-v1-5-70b]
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
from crawl import need_crawl

HERE = Path(__file__).parent
WORD = re.compile(r"[a-zäöüàâéèêçïôûß0-9]+")
HOLDS = 0.6
# the part of the site the bot answers from (the health magazine is left out on purpose)
SCOPE = ("privatkunden/richtig-versichert/", "privatkunden/schnell-erledigt/",
         "privatkunden/meine-gesundheit/beratung", "privatkunden/meine-gesundheit/gesundheit-foerdern")

REWRITE_SYSTEM = ("Du bekommst die gesprochene Frage einer Kundin oder eines Kunden einer Schweizer Krankenversicherung. "
                  "Sie kann in Mundart sein oder Fehler der Spracherkennung enthalten. Schreibe sie in Standarddeutsch "
                  "um: ein oder zwei klare Sätze, die alle wichtigen Angaben behalten (worum es geht, die Situation, "
                  "Beträge, Begriffe wie Franchise oder Selbstbehalt). Ändere den Inhalt nicht, füge nichts hinzu und "
                  "beantworte die Frage nicht. Gib nur die umgeschriebene Frage aus.")
PICK_SYSTEM = ("Du wählst für die Schweizer Krankenversicherung CSS den Wissenseintrag aus, mit dem sich die gesprochene "
               "Frage einer Kundin oder eines Kunden beantworten lässt. Die Frage kann in Mundart sein oder Fehler der "
               "Spracherkennung enthalten; darunter steht sie noch einmal bereinigt. Achte darauf, worum es der Person "
               "wirklich geht. Antworte nur mit dem Buchstaben. Wenn kein Eintrag die Frage beantwortet, wähle den "
               "Buchstaben der letzten Zeile.")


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
            entries.append({"kind": "qa", "ids": [c["id"]], "urls": urls,
                            "match": f"{c['question']} {c['question']} {c['text']}",
                            "line": f"Frage: {c['question']} Antwort: {' '.join(c['text'].split()[:28])}",
                            "text": f"Frage: {c['question']}\nAntwort: {c['text']}"})
        elif c["kind"] == "term":
            entries.append({"kind": "term", "ids": [c["id"]], "urls": urls,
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
                entries.append({"kind": "section", "ids": [x["id"] for x in chunk],
                                "urls": {norm_url(s["url"]) for x in chunk for s in x["sources"]},
                                "match": f"{title} {section} {section} {body}",
                                "line": f"{section} ({title[:50]}): {' '.join(body.split()[:36])}",
                                "text": f"{section}\n{body}"})
                chunk, words = [], 0
            if c is not None:
                chunk.append(c)
                words += c["words"]
    return entries


def page_entries(kb: Path, wanted, max_words: int = 200) -> list:
    """Sections of the crawled German pages, cut at ## and ### headings."""
    need_crawl(kb)
    entries = []
    for line in open(kb / "manifest.jsonl", encoding="utf-8"):
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if r.get("lang") != "de" or not wanted(r):
            continue
        rel = r["file"].replace("\\", "/")
        try:
            body = S._strip_front_matter((kb / rel).read_text(encoding="utf-8"))
        except OSError:
            continue
        title, url = r.get("title") or rel, norm_url(r["url"])
        heads, buf, parts = ["", ""], [], []
        for ln in body.splitlines() + ["## "]:
            m = re.match(r"(#{1,3})\s+(.*)", ln)
            if m:
                parts.append((" › ".join(h for h in heads if h), " ".join(buf)))
                buf = []
                if len(m.group(1)) <= 2:
                    heads = [m.group(2).strip(), ""]
                else:
                    heads[1] = m.group(2).strip()
            elif ln.strip():
                buf.append(re.sub(r"[*_`|>]+", " ", C.LINK.sub(r"\1", ln)).strip())
        k = 0
        for head, text in parts:
            words = text.split()
            if len(words) < 8:
                continue
            for i in range(0, len(words), max_words):
                piece = " ".join(words[i:i + max_words])
                k += 1
                entries.append({"kind": "page", "ids": [f"{rel}#{k}"], "urls": {url},
                                "match": f"{title} {head} {head} {piece}",
                                "line": f"{title}{' › ' + head if head else ''}: {' '.join(piece.split()[:36])}",
                                "text": f"{title}{' › ' + head if head else ''}\n{piece}"})
    return entries


def pick(llm, model, question: str, rewrite: str, lines: list) -> dict:
    """One closed choice among the lines plus 'none', asked in two opposite orders."""
    t0 = time.perf_counter()
    idx = list(range(len(lines)))

    def ask(order):
        letters = list(S.LETTERS[: len(order) + 1])
        listing = "\n".join(f"{l}) {lines[i]}" for l, i in zip(letters, order))
        listing += f"\n{letters[-1]}) Kein Eintrag beantwortet die Frage."
        msg = [{"role": "system", "content": PICK_SYSTEM},
               {"role": "user", "content": f"Frage (gesprochen): «{question}»\nFrage (bereinigt): «{rewrite}»\n\n"
                                           f"Einträge:\n{listing}\n\nBuchstabe:"}]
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
    ap.add_argument("--pages", choices=["none", "scope"], default="none",
                    help="scope: also index the sections of the pages the digests cite and of the product's part of the site")
    ap.add_argument("--no-digests", action="store_true", help="index page sections only")
    ap.add_argument("--link", action="store_true",
                    help="a digest entry that matches pulls up the sections of the pages it cites")
    ap.add_argument("--search", choices=["four", "rewrite", "spoken+rewrite"], default="spoken+rewrite",
                    help="spoken+rewrite: letter groups of the spoken question and its Standard German rewrite as one "
                         "query (default; survives a rewrite that drops something); rewrite: the rewrite only; "
                         "four: words and letter groups of both, fused")
    ap.add_argument("--questions", default=None,
                    help="questions_<model>.jsonl from write_questions.py: customer questions written down per entry")
    ap.add_argument("--section-words", type=int, default=200, help="largest page section, in words")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--shortlist", type=int, default=12, help="how many entries Apertus chooses from")
    ap.add_argument("--tag", default="")
    args = ap.parse_args()
    kb = Path(args.kb)

    cards = C.build(kb)
    digest_entries = entries_of(cards)
    cited = set().union(*(e["urls"] for e in digest_entries))
    entries = [] if args.no_digests else list(digest_entries)
    if args.pages == "scope":
        entries += page_entries(kb, lambda r: norm_url(r["url"]) in cited
                                or any(s in r["file"].replace("\\", "/") for s in SCOPE), max_words=args.section_words)
    if args.questions:
        written = {}
        for line in open(args.questions, encoding="utf-8"):
            r = json.loads(line)
            written[r["id"]] = " ".join(r["questions"])
        for e in entries:
            if e["ids"][0] in written:
                e["match"] += " " + written[e["ids"][0]]
        print(f"written-down questions added to {sum(1 for e in entries if e['ids'][0] in written)} entries")
    n = len(entries)
    kinds = defaultdict(int)
    for e in entries:
        kinds[e["kind"]] += 1
    print(f"knowledge: {n} index entries ({dict(kinds)})")
    t0 = time.perf_counter()
    words_index = S.BM25([e["match"] for e in entries])
    grams_index = S.BM25([e["match"] for e in entries], tokenizer=grams)
    stems = [set(S.tokens(e["text"])) for e in entries]
    is_digest = np.array([e["kind"] != "page" for e in entries])
    by_url = defaultdict(list)
    for i, e in enumerate(entries):
        for u in e["urls"]:
            by_url[u].append(i)
    print(f"index ready in {time.perf_counter() - t0:.1f}s")

    url_of = {}
    for line in open(kb / "manifest.jsonl", encoding="utf-8"):
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        url_of[r["file"].replace("\\", "/")] = norm_url(r["url"])

    tests, left_out = [], 0
    for f in sorted((HERE / "testset").glob("questions_part*.jsonl")):
        for line in open(f, encoding="utf-8"):
            r = json.loads(line)
            if r.get("skip"):
                continue
            gold = url_of.get(r["file"])
            if gold not in cited:          # same 122 questions for every variant: pages a digest cites
                left_out += 2
                continue
            tests.append({"q": r["q_plain"], "kind": "plain", "gold": gold, "evidence": r.get("evidence_plain") or ""})
            tests.append({"q": r["q_hard"], "kind": r["hard_kind"], "gold": gold, "evidence": r.get("evidence_hard") or ""})
    off = [json.loads(l)["q"] for l in open(HERE / "testset" / "off_catalogue.jsonl", encoding="utf-8")]
    if args.limit:
        tests = tests[: args.limit]
    print(f"tests: {len(tests)} questions about pages the digests cite ({left_out} questions about other pages, "
          f"mostly the health magazine, are left out), {len(off)} off-topic")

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
        rewrite = (r["text"].strip().split("\n") or [""])[0][:400]
        t["rewrite"] = time.perf_counter() - t0
        t0 = time.perf_counter()
        fused = S.rrf([o_words, o_grams, order_of(words_index.scores(rewrite)), order_of(grams_index.scores(rewrite))])
        orders = {"words": o_words, "letter groups": o_grams, "both": both, "both + rewrite": fused}
        final_search = fused
        if args.search == "rewrite":
            final_search = order_of(grams_index.scores(rewrite))
            orders["rewrite, letters"] = final_search
        elif args.search == "spoken+rewrite":
            final_search = order_of(grams_index.scores(q + " " + rewrite))
            orders["rewrite, letters"] = final_search
        if args.link:
            # every entry inherits the best position of a digest entry that shares a page with it
            pos = np.empty(n)
            pos[fused] = np.arange(n)
            best = np.full(n, float(n))
            for i in fused[:200]:
                if is_digest[i]:
                    for u in entries[i]["urls"]:
                        for j in by_url[u]:
                            best[j] = min(best[j], pos[i])
            final_search = S.rrf([fused, np.argsort(best, kind="stable")])
            orders["+ link"] = final_search
        t["search"] += time.perf_counter() - t0
        short = [int(i) for i in final_search[: args.shortlist]]
        p = pick(llm, args.light, q, rewrite, [entries[i]["line"] for i in short])
        t["pick"] = p["seconds"]
        ranked = [i for _, i in sorted(zip([-x for x in p["p"]], short), key=lambda z: z[0])]
        orders["Apertus picks"] = np.array(ranked + [int(i) for i in final_search[args.shortlist:]])
        ps = sorted(p["p"], reverse=True)
        # smaller packet: entries two and three only come along when Apertus gave them a real share
        small = [ranked[0]] + [ranked[j] for j in (1, 2) if j < len(ranked) and ps[j] >= max(0.10, 0.3 * ps[0])]
        return {"orders": orders, "rewrite": rewrite, "p_top": max(p["p"]), "p_none": p["p_none"], "seconds": t,
                "packet": ranked[:3], "small": small}

    methods = (["words", "letter groups", "both", "both + rewrite"] + (["rewrite, letters"] if args.search != "four" else [])
               + (["+ link"] if args.link else []) + ["Apertus picks"])
    rows = []
    for k, test in enumerate(tests):
        res = run(test["q"])
        ev = set(S.tokens(test["evidence"]))
        page = np.array([test["gold"] in e["urls"] for e in entries])
        holds = np.array([len(ev) >= 4 and len(ev & s) / len(ev) >= HOLDS for s in stems])
        row = {"q": test["q"], "kind": test["kind"], "gold": test["gold"], "rewrite": res["rewrite"],
               "p_top": round(res["p_top"], 3), "p_none": round(res["p_none"], 3),
               "seconds": {a: round(b, 3) for a, b in res["seconds"].items()},
               "packet": [entries[i]["ids"][0] for i in res["packet"]],
               "packet_kinds": [entries[i]["kind"] for i in res["packet"]],
               "answer_exists": bool(holds.any()), "rank": {}, "rank_holds": {},
               "small_size": len(res["small"]), "small_holds": bool(holds[res["small"]].any())}
        for m in methods:
            o = res["orders"][m]
            row["rank"][m] = int(np.argmax(page[o])) + 1 if page.any() else 0
            row["rank_holds"][m] = int(np.argmax(holds[o])) + 1 if holds.any() else 0
        rows.append(row)
        if (k + 1) % 25 == 0:
            print(f"  {k + 1}/{len(tests)} done, {llm.calls} gateway calls, {llm.errors} retries", flush=True)
    off_rows = []
    for q in off:
        res = run(q)
        off_rows.append({"q": q, "p_top": round(res["p_top"], 3), "p_none": round(res["p_none"], 3),
                         "top": entries[res["packet"][0]]["line"][:120]})

    def table(sel, key, title):
        print(f"\n{title} (n={len(sel)})")
        print(f"  {'method':<18}{'first':>7}{'in 3':>7}{'in 5':>7}{'in 12':>7}")
        out = {}
        for m in methods:
            ranks = [r[key][m] for r in sel]
            out[m] = [sum(1 for x in ranks if 0 < x <= k) / max(len(sel), 1) for k in (1, 3, 5, 12)]
            print(f"  {m:<18}" + "".join(f"{h:>7.0%}" for h in out[m]))
        return out

    summary = {"right page": {}, "holds the answer": {}}
    exists = sum(1 for r in rows if r["answer_exists"])
    print(f"\nthe answering sentence is in some index entry for {exists} of {len(rows)} questions "
          f"({exists / max(len(rows), 1):.0%}); the tables below count all {len(rows)}")
    for kind in ("all", "plain", "dialect", "asr", "indirect"):
        sel = [r for r in rows if kind == "all" or r["kind"] == kind]
        summary["right page"][kind] = table(sel, "rank", f"{kind}: an entry from the right page")
        summary["holds the answer"][kind] = table(sel, "rank_holds", f"{kind}: an entry that holds the answer sentence")

    print()
    print(f"Packet handed to the answering model: three entries hold the answer for "
          f"{sum(1 for r in rows if 0 < r['rank_holds']['Apertus picks'] <= 3) / len(rows):.0%}; the smaller packet "
          f"(on average {sum(r['small_size'] for r in rows) / len(rows):.1f} entries) for "
          f"{sum(1 for r in rows if r['small_holds']) / len(rows):.0%}; the first entry alone for "
          f"{sum(1 for r in rows if r['rank_holds']['Apertus picks'] == 1) / len(rows):.0%}")
    caught = sum(1 for r in off_rows if r["p_none"] >= 0.5)
    flagged = [r for r in rows if r["p_none"] >= 0.5]
    print(f"\n'Nothing fits': off-topic questions caught {caught} of {len(off_rows)}; real questions flagged "
          f"{len(flagged)} of {len(rows)} (of those, the first pick did not hold the answer: "
          f"{sum(1 for r in flagged if r['rank_holds']['Apertus picks'] != 1)})")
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
    json.dump({"model": args.light, "pages": args.pages, "link": args.link, "digests": not args.no_digests,
               "search": args.search, "shortlist": args.shortlist, "written_questions": bool(args.questions),
               "entries": n, "entry_kinds": dict(kinds), "questions": len(rows), "left_out": left_out,
               "answer_exists": exists, "summary": summary, "latency_s": lat, "off_caught": caught,
               "gateway_calls": llm.calls, "retries": llm.errors, "rows": rows, "off_rows": off_rows},
              open(HERE / "results" / f"cards_{name}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\nwritten: results/cards_{name}.json")


if __name__ == "__main__":
    main()
