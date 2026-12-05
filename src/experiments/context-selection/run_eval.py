"""Stress test of the context selection with the real Apertus gateway and the crawled CSS pages.

  python run_eval.py --kb <css-website-knowledge> --env <file with LLM_BASE_URL and LLM_API_KEY>

For every test question it runs the votes (search, tree walk, pick one page, confirm), then reports
how often the page the question was written for comes out on top, how long each step takes, and
whether agreement between the votes predicts a correct pick.
"""
from __future__ import annotations

import argparse
import json
import statistics
import time
from pathlib import Path

import numpy as np

import selection as S

HERE = Path(__file__).parent
METHODS = ["keyword search", "meaning search", "both searches", "both + Apertus search words",
           "search, chosen branch first", "Apertus picks from search", "pick, chosen branch preferred"]


def load_tests() -> tuple:
    tests, skipped = [], 0
    for part in sorted((HERE / "testset").glob("questions_part*.jsonl")):
        for line in open(part, encoding="utf-8"):
            if not line.strip():
                continue
            r = json.loads(line)
            if "skip" in r:
                skipped += 1
                continue
            tests.append({"gold": r["file"], "kind": "plain", "q": r["q_plain"]})
            tests.append({"gold": r["file"], "kind": r["hard_kind"], "q": r["q_hard"]})
    off = [json.loads(l) for l in open(HERE / "testset" / "off_catalogue.jsonl", encoding="utf-8") if l.strip()]
    return tests, off, skipped


def rank_of(order, idx) -> int:
    pos = np.where(np.asarray(order) == idx)[0]
    return int(pos[0]) + 1 if len(pos) else 10**6


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p / 100 * (len(xs) - 1))))] if xs else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kb", required=True)
    ap.add_argument("--env", default=None)
    ap.add_argument("--light", default="apertus-v1-5-8b", help="model for the live votes")
    ap.add_argument("--deep", default="apertus-v1-5-70b", help="model that writes the folder descriptions once")
    ap.add_argument("--embed", default="none",
                    help="'none' (default): every model call goes to the gateway. Or the name of an open-weights "
                         "embedding model to run on this machine, e.g. "
                         "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 (needs fastembed)")
    ap.add_argument("--index-only", action="store_true", help="build the search index and stop")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--cache", action="store_true", help="reuse earlier gateway answers (timings are then not live)")
    ap.add_argument("--tag", default="")
    args = ap.parse_args()

    t0 = time.perf_counter()
    corpus = S.Corpus(args.kb)
    root = S.build_tree(corpus)
    n_pages = len(corpus.pages)
    bm25 = S.BM25([c.text for c in corpus.chunks])
    emb = head_vecs = None
    if args.embed != "none":
        emb = S.Embedder(args.embed, HERE / ".cache")
        head_vecs = emb.passages(corpus.heads)
    print(f"corpus: {n_pages} pages, {len(corpus.chunks)} chunks, index ready in {time.perf_counter() - t0:.1f}s", flush=True)
    if args.index_only:
        return
    head_chunk = np.array(corpus.head_chunk)

    base, key = S.load_env(args.env)
    llm = S.Apertus(base, key, cache_file=(HERE / ".cache" / "gateway.jsonl") if args.cache else None)
    made = S.describe_tree(llm, args.deep, corpus, root, HERE / "tree_descriptions.json")
    print(f"folder descriptions: {made} newly written by {args.deep}", flush=True)
    build_calls = llm.calls

    tests, off, skipped = load_tests()
    known = [t for t in tests if t["gold"] in corpus.index_of]
    if args.limit:
        known, off = known[: args.limit], off[: max(2, args.limit // 8)]
    print(f"tests: {len(known)} questions with a known page ({skipped} pages skipped by the writers), "
          f"{len(off)} off-catalogue", flush=True)

    def keyword(q):
        scores = bm25.scores(q)
        order, best = S.page_ranking(scores, corpus.chunk_page, n_pages)
        return order, np.where(scores[best] > 0, best, head_chunk)   # no keyword hit: show the page summary

    def meaning(q):
        return np.argsort(-(head_vecs @ emb.query(q)), kind="stable")

    def run(q: str) -> dict:
        sec = {}
        t = time.perf_counter()
        o_kw, _ = keyword(q)
        o_me = meaning(q) if emb else o_kw
        o_both = S.rrf([o_kw, o_me]) if emb else o_kw
        sec["search"] = time.perf_counter() - t
        ex = S.search_words(llm, args.light, q)
        sec["search words"] = ex["seconds"]
        t = time.perf_counter()
        q2 = q + " " + ex["words"]
        o_kw2, best_chunk = keyword(q2)
        o_words = S.rrf([o_kw, o_me, o_kw2, meaning(q2)]) if emb else S.rrf([o_kw, o_kw2])
        sec["search"] += time.perf_counter() - t
        tw = S.tree_walk(llm, args.light, corpus, root, q)
        sec["tree walk"] = tw["seconds"]
        in_tree = set(tw["pages"])
        o_tree = [i for i in o_words if i in in_tree] + [i for i in o_words if i not in in_tree]
        cand = [int(i) for i in dict.fromkeys(list(o_words[:9]) + [i for i in o_words if i in in_tree][:3])]
        pk = S.pick_best(llm, args.light, corpus, q, cand, best_chunk)
        sec["pick"] = pk["seconds"]
        pos = {int(i): n for n, i in enumerate(o_words)}
        o_pick = sorted(cand, key=lambda i: (-round(pk["p"][i], 3), pos[i]))
        o_pick_tree = sorted(cand, key=lambda i: (-(round(pk["p"][i], 3) + (0.15 if i in in_tree else 0.0)), pos[i]))
        top = o_pick[0]
        cf = S.judge_pages(llm, args.light, corpus, q, [top], best_chunk)
        sec["confirm"] = cf["seconds"]
        return {"orders": dict(zip(METHODS, [o_kw, o_me, o_both, o_words, o_tree, o_pick, o_pick_tree])),
                "tree": tw, "in_tree": in_tree, "words": ex["words"], "top": top, "p_top": pk["p"][top],
                "p_none": pk["p_none"], "p_yes": cf["p_yes"][top], "top_in_tree": top in in_tree,
                "top_in_search3": top in [int(i) for i in o_words[:3]], "seconds": sec,
                "calls": 1 + tw["calls"] + pk["calls"] + cf["calls"]}

    def flat(r: dict, total: float) -> dict:
        return {"tree_path": r["tree"]["path"], "tree_p": round(r["tree"]["p_path"], 3), "tree_calls": r["tree"]["calls"],
                "tree_size": len(r["in_tree"]), "words": r["words"], "top": corpus.pages[r["top"]].file,
                "p_top": round(r["p_top"], 3), "p_none": round(r["p_none"], 3), "p_yes": round(r["p_yes"], 3),
                "top_in_tree": r["top_in_tree"], "top_in_search3": r["top_in_search3"],
                "seconds": {k: round(v, 3) for k, v in r["seconds"].items()}, "total_seconds": round(total, 3),
                "parallel_seconds": round(max(r["seconds"]["search words"], r["seconds"]["tree walk"])
                                          + r["seconds"]["search"] + r["seconds"]["pick"] + r["seconds"]["confirm"], 3),
                "calls": r["calls"]}

    rows = []
    for n, tcase in enumerate(known):
        t = time.perf_counter()
        r = run(tcase["q"])
        total = time.perf_counter() - t
        g = corpus.index_of[tcase["gold"]]
        row = {"q": tcase["q"], "kind": tcase["kind"], "gold": tcase["gold"],
               "rank": {m: rank_of(r["orders"][m], g) for m in METHODS},
               "tree_hit": g in r["in_tree"],
               "tree_levels": [[g in lv, len(lv)] for lv in r["tree"]["levels"]], **flat(r, total)}
        rows.append(row)
        if (n + 1) % 20 == 0:
            print(f"  {n + 1}/{len(known)} done, {llm.calls - build_calls} gateway calls, {llm.errors} retries", flush=True)
    off_rows = []
    for tcase in off:
        t = time.perf_counter()
        r = run(tcase["q"])
        off_rows.append({"q": tcase["q"], **flat(r, time.perf_counter() - t)})

    # ------------------------------------------------------------ report
    def table(sel, label):
        print(f"\n{label} (n={len(sel)})")
        print(f"  {'method':32s}  top1   top3   top5")
        out = {}
        for m in METHODS:
            hit = [sum(1 for r in sel if r["rank"][m] <= k) / max(1, len(sel)) for k in (1, 3, 5)]
            out[m] = hit
            print(f"  {m:32s}  {hit[0]:5.0%}  {hit[1]:5.0%}  {hit[2]:5.0%}")
        return out

    summary = {"all": table(rows, "All questions")}
    for kind in ["plain", "dialect", "asr", "indirect"]:
        summary[kind] = table([r for r in rows if r["kind"] == kind], kind)

    print(f"\nTree walk (page still reachable after each choice, and how many pages are left of {n_pages}):")
    tree_levels = []
    for d in range(max(len(r["tree_levels"]) for r in rows)):
        at = [r["tree_levels"][d] for r in rows if len(r["tree_levels"]) > d]
        hit, size = sum(a[0] for a in at) / len(at), statistics.median(a[1] for a in at)
        tree_levels.append({"choice": d + 1, "n": len(at), "hit": hit, "median_pages_left": size})
        print(f"  after choice {d + 1}: {hit:5.0%} of {len(at)} questions, median {size:.0f} pages left")
    tree_hit = sum(r["tree_hit"] for r in rows) / len(rows)
    print(f"  final branch contains the page: {tree_hit:.0%}")

    def agree(r, with_tree):
        ok = r["p_top"] >= 0.5 and r["p_none"] < 0.5 and r["p_yes"] >= 0.5 and r["top_in_search3"]
        return ok and (r["top_in_tree"] or not with_tree)

    correct = lambda sel: sum(1 for r in sel if r["rank"]["Apertus picks from search"] == 1) / max(1, len(sel))
    agreement = {}
    for with_tree, label in [(False, "pick, search and confirmation agree"), (True, "the same, and the tree branch too")]:
        ag = [r for r in rows if agree(r, with_tree)]
        dis = [r for r in rows if not agree(r, with_tree)]
        off_ag = sum(1 for r in off_rows if agree(r, with_tree))
        agreement[label] = {"agree_n": len(ag), "agree_correct": correct(ag), "disagree_n": len(dis),
                            "disagree_correct": correct(dis), "off_catalogue_agree": off_ag}
        print(f"\nAgreement: {label}")
        print(f"  agree:    {len(ag):3d} of {len(rows)} ({len(ag) / len(rows):.0%}), top pick correct {correct(ag):.0%}")
        print(f"  disagree: {len(dis):3d} of {len(rows)} ({len(dis) / len(rows):.0%}), top pick correct {correct(dis):.0%}")
        print(f"  off-catalogue questions that still pass as agreed: {off_ag} of {len(off_rows)}")

    nothing = lambda r: r["p_none"] >= 0.5 or r["p_yes"] < 0.5
    off_caught = sum(1 for r in off_rows if nothing(r))
    false_nothing = sum(1 for r in rows if nothing(r))
    print(f"\n'Nothing fits' (none-of-these chosen, or the confirmation says no):")
    print(f"  off-catalogue questions caught: {off_caught} of {len(off_rows)}")
    print(f"  real questions wrongly flagged: {false_nothing} of {len(rows)} "
          f"(of those, pick was in fact wrong: {sum(1 for r in rows if nothing(r) and r['rank']['Apertus picks from search'] != 1)})")

    print("\nSeconds per step (median / 95th percentile):")
    lat = {}
    for step in ["search", "search words", "tree walk", "pick", "confirm"]:
        xs = [r["seconds"][step] for r in rows]
        lat[step] = [statistics.median(xs), pct(xs, 95)]
        print(f"  {step:14s} {lat[step][0]:.2f} / {lat[step][1]:.2f}")
    for name, field in [("one step after the other", "total_seconds"), ("search words and tree walk side by side", "parallel_seconds")]:
        xs = [r[field] for r in rows]
        lat[name] = [statistics.median(xs), pct(xs, 95)]
        print(f"  whole selection, {name}: {lat[name][0]:.2f} / {lat[name][1]:.2f}")
    live_calls = llm.calls - build_calls
    print(f"  gateway calls per question: median {statistics.median(r['calls'] for r in rows):.0f}; "
          f"total {live_calls}, retries {llm.errors}")

    out = {"model": args.light, "folder_descriptions_by": args.deep, "embedding": args.embed, "pages": n_pages,
           "chunks": len(corpus.chunks), "questions": len(rows), "summary": summary, "tree_levels": tree_levels,
           "tree_hit": tree_hit, "agreement": agreement,
           "nothing_fits": {"off_caught": off_caught, "off_n": len(off_rows), "real_flagged": false_nothing},
           "latency_s": lat, "gateway_calls": live_calls, "retries": llm.errors, "live_timings": not args.cache,
           "rows": rows, "off_rows": off_rows}
    name = f"results_{args.light.replace('apertus-v1-5-', '')}{('_' + args.tag) if args.tag else ''}.json"
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / name).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nwritten: results/{name}")


if __name__ == "__main__":
    main()
