"""Evaluate a translator (local MLX model [+ LoRA adapter] or OpenAI-compatible API) on a chat-format test set.

Examples
  # fine-tuned adapter on the real test set (all rows)
  python translation/eval/run_eval.py --model swiss-ai/Apertus-v1.1-1.5B-Instruct-MLX-INT4 --adapter ~/apertus-data/adapters/1.5b-mix
  # stratified 120-row subset, 3-shot retrieval
  python translation/eval/run_eval.py --model swiss-ai/Apertus-v1.1-4B-Instruct-MLX-INT4 --limit 120 --fewshot 3
  # Apertus v1.5 70B via Infomaniak (keys from the repo .env)
  python translation/eval/run_eval.py --api --model swiss-ai/Apertus-v1.5-70B --limit 120 --fewshot 3
  # floor: copy the source unchanged
  python translation/eval/run_eval.py --model copy --limit 120

Writes ~/apertus-data/evals/<name>/{outputs.jsonl,summary.json,summary.md}.
Output post-processing: first non-empty line of the reply, stripped (one sentence in, one line out).

Scores are reported twice: "raw" (the model's first line) and "guarded" (after the runtime number
guard, dialect_voice.guard.guarded_translate: one placeholder retry, then fallback to the source).
Number score: rows whose numbers are all kept (missing) and rows with numbers the source does not
have (inserted), parser shared with the runtime (dialect_voice/numparse.py).
Dialect-ID needs ~/apertus-data/models/dialect_id.joblib (python translation/eval/dialect_id.py train);
without it the metric is skipped. API keys: env vars or the repo-root .env.
"""
import argparse, json, math, os, random, re, sys, time, urllib.error, urllib.request
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from number_guard import extract_numbers, number_diff, numbers_match  # noqa: E402  (puts runtime/ on sys.path)
from dialect_voice.guard import guarded_translate  # noqa: E402

DATA = Path.home() / "apertus-data"
ENV_FILE = Path(os.environ.get("APERTUS_ENV_FILE", Path(__file__).resolve().parents[2] / ".env"))
API_BASE = "https://api.infomaniak.com/2/ai/{pid}/openai/v1"


def read_jsonl(p):
    with open(p) as f:
        return [json.loads(l) for l in f if l.strip()]


def stratified(rows, limit, seed=0):
    """Round-robin over (dialect, dir) groups so every group gets ~limit/n_groups rows."""
    if not limit or limit >= len(rows):
        return rows
    rng = random.Random(seed)
    groups = defaultdict(list)
    for r in rows:
        groups[(r["meta"]["dialect"], r["meta"]["dir"])].append(r)
    for g in groups.values():
        rng.shuffle(g)
    out, i = [], 0
    keys = sorted(groups)
    while len(out) < limit:
        added = False
        for k in keys:
            if i < len(groups[k]) and len(out) < limit:
                out.append(groups[k][i]); added = True
        if not added:
            break
        i += 1
    return out


# ---------------- few-shot retrieval (BM25 over same dialect + direction) ----------------
_TOK = re.compile(r"\w+", re.UNICODE)


def toks(s):
    return _TOK.findall(s.lower())


def drop_test_overlap(pool, test_rows):
    """Remove few-shot pool rows whose source or target equals any test source or target."""
    banned = {norm(t) for r in test_rows for t in (r["messages"][1]["content"], r["messages"][2]["content"])}
    keep = [r for r in pool if norm(r["messages"][1]["content"]) not in banned
            and norm(r["messages"][2]["content"]) not in banned]
    return keep, len(pool) - len(keep)


class Retriever:
    def __init__(self, train_rows):
        from rank_bm25 import BM25Okapi
        self.idx = {}
        groups = defaultdict(list)
        for r in train_rows:
            groups[(r["meta"]["dialect"], r["meta"]["dir"])].append(r)
        for k, rs in groups.items():
            self.idx[k] = (rs, BM25Okapi([toks(r["messages"][1]["content"]) for r in rs]))

    def get(self, row, k):
        key = (row["meta"]["dialect"], row["meta"]["dir"])
        if key not in self.idx or k <= 0:
            return []
        rs, bm = self.idx[key]
        src = row["messages"][1]["content"]
        scores = bm.get_scores(toks(src))
        order = sorted(range(len(rs)), key=lambda i: -scores[i])
        out = []
        for i in order:
            if rs[i]["messages"][1]["content"].strip() == src.strip():
                continue  # never show the test sentence itself
            out.append(rs[i])
            if len(out) == k:
                break
        return out[::-1]  # most similar example closest to the query


def build_messages(row, shots):
    m = row["messages"]
    msgs = [m[0]]
    for s in shots:
        msgs += [{"role": "user", "content": s["messages"][1]["content"]},
                 {"role": "assistant", "content": s["messages"][2]["content"]}]
    msgs.append({"role": "user", "content": m[1]["content"]})
    return msgs


def first_line(s):
    for line in s.strip().splitlines():
        if line.strip():
            return line.strip()
    return ""


# ---------------- backends ----------------
class MLXBackend:
    def __init__(self, model, adapter=None):
        from mlx_lm import load
        self.model, self.tok = load(model, adapter_path=adapter) if adapter else load(model)

    def __call__(self, msgs, src):
        from mlx_lm import generate
        prompt = self.tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False)
        max_tokens = 2 * len(self.tok.encode(src)) + 16
        return generate(self.model, self.tok, prompt=prompt, max_tokens=max_tokens, verbose=False)


def load_env(path=ENV_FILE):
    env = {}
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


class APIBackend:
    """OpenAI-compatible chat completions; greedy (temperature 0); paced for ~40 req/min."""

    def __init__(self, model, base_url=None, rpm=38):
        env = {**load_env(), **os.environ}
        self.key = env.get("INFOMANIAK_API_KEY")
        if not self.key:
            sys.exit("INFOMANIAK_API_KEY missing (env or .env)")
        self.url = (base_url or API_BASE.format(pid=env.get("INFOMANIAK_PRODUCT_ID", ""))).rstrip("/") + "/chat/completions"
        self.model, self.gap, self.last = model, 60.0 / rpm, 0.0

    def __call__(self, msgs, src):
        body = json.dumps({"model": self.model, "messages": msgs, "temperature": 0,
                           "max_tokens": 2 * len(src.split()) * 3 + 32}).encode()
        for attempt in range(6):
            wait = self.gap - (time.time() - self.last)
            if wait > 0:
                time.sleep(wait)
            self.last = t0 = time.time()
            req = urllib.request.Request(self.url, data=body, method="POST", headers={
                "Authorization": f"Bearer {self.key}", "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    txt = json.loads(r.read())["choices"][0]["message"]["content"] or ""
                    self.latency = time.time() - t0  # excludes pacing/backoff sleeps
                    return txt
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 502, 503, 504) and attempt < 5:
                    time.sleep(min(60, 5 * 2 ** attempt)); continue
                raise RuntimeError(f"API HTTP {e.code}: {e.read()[:300]!r}") from None
            except (urllib.error.URLError, TimeoutError):
                if attempt < 5:
                    time.sleep(5 * 2 ** attempt); continue
                raise
        return ""


# ---------------- metrics ----------------
def corpus_scores(hyps, refs):
    import sacrebleu
    chrf = sacrebleu.metrics.CHRF(word_order=2).corpus_score(hyps, [refs]).score
    bleu = sacrebleu.metrics.BLEU(effective_order=True).corpus_score(hyps, [refs]).score
    return round(chrf, 2), round(bleu, 2)


def summarize(recs):
    def rate(xs):
        xs = list(xs)
        return round(sum(xs) / len(xs), 3) if xs else None

    def block(rs):
        chrf, bleu = corpus_scores([r["hyp"] for r in rs], [r["ref"] for r in rs])
        num_rows = [r for r in rs if r["src_numbers"]]
        out = {"n": len(rs), "chrf++": chrf, "bleu": bleu,
               "dialect_id_acc": rate(r["id_ok"] for r in rs if r["id_ok"] is not None),
               "identical_to_source": rate(r["identical"] for r in rs),
               # raw: all source numbers kept (none missing)
               "numbers_preserved": rate(not r["num_missing"] for r in num_rows),
               # raw: output has numbers the source does not have (any row)
               "numbers_inserted_rate": rate(bool(r["num_inserted"]) for r in rs),
               "numbers_exact": rate(r["numbers_ok"] for r in rs),
               "n_with_numbers": len(num_rows)}
        if any("hyp_guarded" in r for r in rs):
            gchrf, gbleu = corpus_scores([r["hyp_guarded"] for r in rs], [r["ref"] for r in rs])
            out["guarded"] = {"chrf++": gchrf, "bleu": gbleu,
                              "numbers_preserved": rate(not r["g_num_missing"] for r in num_rows),
                              "numbers_inserted_rate": rate(bool(r["g_num_inserted"]) for r in rs),
                              "numbers_exact": rate(r["g_numbers_ok"] for r in rs),
                              "retry_rate": rate(r["guard_retried"] for r in rs),
                              "fallback_rate": rate(r["guard_fallback"] for r in rs)}
        return out

    s = {"overall": block(recs), "by_dir": {}, "by_dir_dialect": {}, "by_source": {}}
    for d in sorted({r["dir"] for r in recs}):
        rs = [r for r in recs if r["dir"] == d]
        s["by_dir"][d] = block(rs)
        per = {dia: block([r for r in rs if r["dialect"] == dia]) for dia in sorted({r["dialect"] for r in rs})}
        s["by_dir_dialect"][d] = per
        if d == "de2gsw" or len(per) > 1:
            macro = sum(v["chrf++"] for v in per.values()) / len(per)
            worst = min(per, key=lambda k: per[k]["chrf++"])
            s["by_dir"][d]["macro_chrf++"] = round(macro, 2)
            s["by_dir"][d]["macro_bleu"] = round(sum(v["bleu"] for v in per.values()) / len(per), 2)
            s["by_dir"][d]["worst_dialect"] = f"{worst} ({per[worst]['chrf++']})"
    for src in sorted({r["source"] for r in recs}):
        s["by_source"][src] = block([r for r in recs if r["source"] == src])
    lat = sorted(r["latency_s"] for r in recs)
    s["latency_s"] = {"mean": round(sum(lat) / len(lat), 3),
                      "p50": round(lat[len(lat) // 2], 3),
                      "p95": round(lat[min(len(lat) - 1, math.ceil(.95 * len(lat)) - 1)], 3)}
    return s


def to_markdown(name, cfg, s):
    L = [f"# Eval: {name}", "", "```", json.dumps(cfg, ensure_ascii=False), "```", ""]
    o = s["overall"]
    L += [f"**Overall** n={o['n']}: chrF++ {o['chrf++']}, BLEU {o['bleu']}, dialect-ID {o['dialect_id_acc']}, "
          f"identical-to-source {o['identical_to_source']}, numbers preserved {o['numbers_preserved']} "
          f"(n={o['n_with_numbers']}), numbers inserted {o['numbers_inserted_rate']}, "
          f"latency mean {s['latency_s']['mean']} s / p95 {s['latency_s']['p95']} s", ""]
    if "guarded" in o:
        g = o["guarded"]
        L += [f"**Guarded** (runtime number guard): chrF++ {g['chrf++']}, BLEU {g['bleu']}, numbers preserved "
              f"{g['numbers_preserved']}, numbers inserted {g['numbers_inserted_rate']}, retry {g['retry_rate']}, "
              f"fallback to source {g['fallback_rate']}", ""]
    for d, b in s["by_dir"].items():
        L += [f"## {d}: macro chrF++ {b.get('macro_chrf++', b['chrf++'])}, worst {b.get('worst_dialect', '-')}", "",
              "| dialect | n | chrF++ | BLEU | dialect-ID | identical | numbers kept | numbers inserted "
              "| guarded chrF++ | guarded numbers kept | fallback |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for dia, v in s["by_dir_dialect"][d].items():
            g = v.get("guarded", {})
            L.append(f"| {dia} | {v['n']} | {v['chrf++']} | {v['bleu']} | {v['dialect_id_acc']} | "
                     f"{v['identical_to_source']} | {v['numbers_preserved']} | {v['numbers_inserted_rate']} | "
                     f"{g.get('chrf++', '-')} | {g.get('numbers_preserved', '-')} | {g.get('fallback_rate', '-')} |")
        L.append("")
    L += ["## By data source", "", "| source | n | chrF++ | BLEU | dialect-ID |", "|---|---|---|---|---|"]
    for src, v in s["by_source"].items():
        L.append(f"| {src} | {v['n']} | {v['chrf++']} | {v['bleu']} | {v['dialect_id_acc']} |")
    return "\n".join(L) + "\n"


def norm(s):
    return re.sub(r"\s+", " ", s.strip().lower())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True)
    ap.add_argument("--adapter", default=None)
    ap.add_argument("--test", type=Path, default=DATA / "data/real/test.jsonl")
    ap.add_argument("--train", type=Path, default=DATA / "data/real/train.jsonl", help="pool for few-shot retrieval")
    ap.add_argument("--fewshot", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0, help="stratified subset size (by dialect x direction), seed 0")
    ap.add_argument("--api", action="store_true", help="OpenAI-compatible endpoint (Infomaniak by default)")
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--name", default=None)
    ap.add_argument("--out-root", type=Path, default=DATA / "evals")
    ap.add_argument("--no-guard", action="store_true", help="skip the guarded (runtime number guard) scores")
    a = ap.parse_args()

    all_test = read_jsonl(a.test)
    rows = stratified(all_test, a.limit)
    name = a.name or "_".join(filter(None, [
        Path(a.model).name.replace("Apertus-v", "").replace("-Instruct-MLX-INT4", ""),
        Path(a.adapter).name if a.adapter else None, f"{a.fewshot}shot", a.test.stem, f"n{len(rows)}"]))
    out = a.out_root / name
    out.mkdir(parents=True, exist_ok=True)
    cfg = {k: str(v) for k, v in vars(a).items()} | {"n": len(rows)}
    print(f"[eval] {name}: {len(rows)} rows -> {out}", flush=True)

    retr = None
    if a.fewshot:
        pool, dropped = drop_test_overlap(read_jsonl(a.train), all_test)
        if dropped:
            print(f"[warn] few-shot pool: dropped {dropped} rows whose source/target appears in {a.test.name}",
                  flush=True)
        cfg["fewshot_pool_dropped"] = str(dropped)
        retr = Retriever(pool)
    from dialect_id import MODEL as DID_MODEL, DialectID
    did = None
    if DID_MODEL.exists():
        did = DialectID()
    else:
        print(f"[warn] {DID_MODEL} missing: dialect-ID metric skipped. Build it with\n"
              "       bash translation/scripts/download_data.sh   # once, needs raw/statworx.parquet + data/real\n"
              "       python translation/eval/dialect_id.py train", flush=True)
    if a.model == "copy":  # trivial baseline: output = source
        backend = lambda msgs, src: src
    else:
        backend = APIBackend(a.model, a.base_url) if a.api else MLXBackend(a.model, a.adapter)
    if not a.api and a.model != "copy":  # warm-up so the first latency isn't compile time
        backend([{"role": "user", "content": "Hallo"}], "Hallo")

    recs = []
    with open(out / "outputs.jsonl", "w") as f:
        for i, r in enumerate(rows):
            src, ref = r["messages"][1]["content"], r["messages"][2]["content"]
            shots = retr.get(r, a.fewshot) if retr else []
            msgs = build_messages(r, shots)
            t = time.time()
            try:
                raw = backend(msgs, src)
            except Exception as e:  # keep going; record the failure
                raw = ""; print(f"[warn] row {i}: {e}", flush=True)
            dt = getattr(backend, "latency", None) or (time.time() - t)
            if hasattr(backend, "latency"):
                backend.latency = None
            hyp = first_line(raw)
            meta = r["meta"]
            want = meta["dialect"] if meta["dir"] == "de2gsw" else "de"
            missing, inserted = number_diff(src, hyp)
            rec = {"i": i, "dir": meta["dir"], "dialect": meta["dialect"], "source": meta.get("source", "?"),
                   "src": src, "ref": ref, "hyp": hyp, "raw": raw, "latency_s": round(dt, 3),
                   "src_numbers": sorted(extract_numbers(src).elements()),
                   "hyp_numbers": sorted(extract_numbers(hyp).elements()),
                   "num_missing": sorted(missing.elements()), "num_inserted": sorted(inserted.elements()),
                   "numbers_ok": numbers_match(src, hyp), "identical": norm(hyp) == norm(src)}
            if not a.no_guard:
                def tr(text, _r=r, _shots=shots, _hyp=hyp):
                    if text == src:
                        return _hyp                      # first attempt = the raw output above
                    try:
                        m2 = build_messages({**_r, "messages": [_r["messages"][0], {"role": "user", "content": text},
                                                                _r["messages"][2]]}, _shots)
                        return first_line(backend(m2, text))
                    except Exception as e:  # noqa: BLE001
                        print(f"[warn] row {i} guard retry: {e}", flush=True)
                        return ""
                g = guarded_translate(tr, src)
                if hasattr(backend, "latency"):
                    backend.latency = None               # don't let a retry's latency leak into the next row
                gm, gi = number_diff(src, g.text)
                rec.update(hyp_guarded=g.text, guard_retried=g.retried, guard_fallback=g.fallback,
                           guard_reason=g.reason, g_num_missing=sorted(gm.elements()),
                           g_num_inserted=sorted(gi.elements()), g_numbers_ok=not gm and not gi)
            rec["id_pred"] = (did.predict([hyp])[0] if hyp else "empty") if did else None
            rec["id_ok"] = (rec["id_pred"] == want) if did else None
            recs.append(rec)
            f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush()
            if i % 20 == 0:
                print(f"[{i}/{len(rows)}] {dt:.2f}s {meta['dialect']} | {hyp[:90]}", flush=True)

    s = summarize(recs)
    (out / "summary.json").write_text(json.dumps({"name": name, "config": cfg, **s}, indent=1, ensure_ascii=False))
    md = to_markdown(name, cfg, s)
    (out / "summary.md").write_text(md)
    print(md)


if __name__ == "__main__":
    main()
