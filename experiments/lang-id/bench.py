"""Spoken language-ID benchmark (CPU only): which detector and thresholds decide de / fr / it / en.

Usage (after fetch.py):
  python bench.py prep                      # trim, cut 1/2/3/5/10 s + full, write data/conditions.jsonl
  python bench.py run whisper-tiny          # also whisper-base, whisper-small, whisper-medium, flix-head
  <venv>/python bench.py run speechbrain    # needs torch + speechbrain (research/lang-id/.venv)
  python bench.py latency <detector>        # median ms per call for 3 s and 10 s, model loaded
  python bench.py analyze                   # results/summary.json + tables printed

Runs append to results/probs_<detector>.jsonl and skip conditions already there, so a run can be stopped and
resumed; the conditions are ordered CSS first, then a seeded shuffle, so a partial run is a balanced subset.
Whisper detectors: one encoder pass on the 30 s-padded log-mel window, then detect_language (as stt_local.py does).
"""
import json
import os
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

# The data and the models are not in the repository. LANG_ID_ROOT: the folder that holds research/
# (default: the folder the repository lies in).
ROOT = Path(os.environ.get("LANG_ID_ROOT", Path(__file__).resolve().parents[3]))
DATA = ROOT / "research" / "lang-id" / "data"
AUDIO = DATA / "audio16k"
HERE = Path(__file__).resolve().parent
RES = HERE / "results"
SR = 16000
LENS = [1, 2, 3, 5, 10]
GERMANIC = ["de", "nl", "lb", "af", "yi", "gsw"]  # the "German group" when folding
NONDE = ["fr", "it", "en"]
FLIX_CT2 = ROOT / "research" / "lang-id" / "models" / "flix-ct2-int8"


# ---------------------------------------------------------------- prep
def trim_leading(x):
    """Energy gate: 20 ms frames, first frame above 10% of the 95th-percentile RMS, keep 100 ms before it."""
    f = 320
    n = len(x) // f
    if n == 0:
        return x
    rms = np.sqrt((x[: n * f].reshape(n, f) ** 2).mean(1))
    thr = max(1e-4, 0.1 * np.percentile(rms, 95))
    i = int(np.argmax(rms > thr))
    return x[max(0, i * f - 1600):]


def load16k(path):
    import librosa
    x, sr = librosa.load(path, sr=SR, mono=True)
    return x.astype(np.float32)


def prep():
    rows = [json.loads(l) for l in open(DATA / "manifest.jsonl", encoding="utf-8")]
    AUDIO.mkdir(parents=True, exist_ok=True)
    clips = {}
    for r in rows:
        p = AUDIO / f"{r['clip']}.npy"
        if not p.exists():
            np.save(p, trim_leading(load16k(r["path"])))
        clips[r["clip"]] = np.load(p)
    # same-language pools for 10 s concatenations: fhnw same speaker first then same region; fleurs same language;
    # css same dialect (01+02 Basel, ...) then any Swiss German css clip. 0.3 s silence between pieces.
    gap = np.zeros(int(0.3 * SR), np.float32)
    def pool(r):
        same = lambda q: q["clip"] != r["clip"] and q["set"] == r["set"] and q["true"] == r["true"]
        a = [q for q in rows if same(q) and r["set"] == "fhnw" and q["speaker"] == r["speaker"]]
        b = [q for q in rows if same(q) and q["dialect"] == r["dialect"] and q not in a]
        c = [q for q in rows if same(q) and q not in a and q not in b]
        rng = random.Random(r["clip"])
        rng.shuffle(b); rng.shuffle(c)
        return a + b + c
    order = [r for r in rows if r["set"] == "css"]
    rest = [r for r in rows if r["set"] != "css"]
    random.Random(0).shuffle(rest)
    order += rest
    with open(DATA / "conditions.jsonl", "w", encoding="utf-8") as f:
        for rank, r in enumerate(order):
            x = clips[r["clip"]]
            base = {k: r[k] for k in ("clip", "set", "true", "dialect")}
            for L in LENS:
                if len(x) >= L * SR:
                    f.write(json.dumps({**base, "len_s": L, "src": r["clip"], "n": L * SR, "concat": 0, "rank": rank}) + "\n")
                elif L == 10:
                    y, used = x, 0
                    for q in pool(r):
                        if len(y) >= 10 * SR:
                            break
                        y = np.concatenate([y, gap, clips[q["clip"]]]); used += 1
                    if len(y) >= 10 * SR:
                        np.save(AUDIO / f"{r['clip']}__c10.npy", y[: 10 * SR])
                        f.write(json.dumps({**base, "len_s": 10, "src": f"{r['clip']}__c10", "n": 10 * SR,
                                            "concat": used, "rank": rank}) + "\n")
            n = min(len(x), 30 * SR)
            f.write(json.dumps({**base, "len_s": "full", "full_s": round(n / SR, 2), "src": r["clip"], "n": n,
                                "concat": 0, "rank": rank}) + "\n")
    print("conditions:", sum(1 for _ in open(DATA / "conditions.jsonl")))


# ---------------------------------------------------------------- detectors
class FW:
    """faster-whisper language head: encoder + detect_language over all Whisper languages."""
    def __init__(self, name, threads):
        from faster_whisper import WhisperModel
        path = str(FLIX_CT2) if name == "flix-head" else name.split("-", 1)[1]
        self.m = WhisperModel(path, device="cpu", compute_type="int8", cpu_threads=threads)
        if name == "flix-head":  # large-v3 style 128 mel bins
            from faster_whisper.feature_extractor import FeatureExtractor
            n_mels = 128  # Flix config.json: num_mel_bins 128 (the CT2 config does not carry it)
            if self.m.feature_extractor.mel_filters.shape[0] != n_mels:
                self.m.feature_extractor = FeatureExtractor(feature_size=n_mels)

    def __call__(self, x):
        from faster_whisper.audio import pad_or_trim
        feats = pad_or_trim(self.m.feature_extractor(x)[:, :3000], 3000)
        enc = self.m.encode(feats)
        return {k.strip("<|>"): float(v) for k, v in self.m.model.detect_language(enc)[0]}


class SB:
    def __init__(self, threads):
        import torch
        torch.set_num_threads(threads)
        from speechbrain.inference.classifiers import EncoderClassifier
        from speechbrain.utils.fetching import LocalStrategy
        self.torch = torch
        self.m = EncoderClassifier.from_hparams(
            "speechbrain/lang-id-voxlingua107-ecapa", savedir=str(ROOT / "research/lang-id/models/sb-voxlingua107"),
            run_opts={"device": "cpu"}, local_strategy=LocalStrategy.COPY)
        self.labels = [self.m.hparams.label_encoder.decode_ndim(i).split(":")[0].strip()
                       for i in range(len(self.m.hparams.label_encoder.ind2lab))]

    def __call__(self, x):
        with self.torch.no_grad():
            out_prob, _, _, _ = self.m.classify_batch(self.torch.from_numpy(x).unsqueeze(0))
        p = self.torch.softmax(out_prob[0], -1).numpy()  # out_prob are log-posteriors; softmax renormalises
        return {self.labels[i]: float(p[i]) for i in range(len(p))}


def load_detector(name, threads):
    return SB(threads) if name == "speechbrain" else FW(name, threads)


def keep(probs, k=15):
    top = sorted(probs.items(), key=lambda kv: -kv[1])[:k]
    out = {a: round(b, 6) for a, b in top}
    for l in GERMANIC + NONDE:
        if l in probs:
            out[l] = round(probs[l], 6)
    return out


def run(name, threads=int(os.environ.get("THREADS", 6)), max_rank=None):
    det = load_detector(name, threads)
    RES.mkdir(exist_ok=True)
    out = RES / f"probs_{name}.jsonl"
    done = set()
    if out.exists():
        done = {(d["clip"], str(d["len_s"])) for d in map(json.loads, open(out, encoding="utf-8"))}
    conds = [json.loads(l) for l in open(DATA / "conditions.jsonl", encoding="utf-8")]
    if max_rank is not None:
        conds = [c for c in conds if c["rank"] < max_rank]
    if os.environ.get("ONLY_LENS"):  # e.g. ONLY_LENS=3,10,full for the slow detectors (the three looks)
        only = set(os.environ["ONLY_LENS"].split(","))
        conds = [c for c in conds if str(c["len_s"]) in only]
    cache = {}
    t_start = time.time()
    with open(out, "a", encoding="utf-8") as f:
        for i, c in enumerate(conds):
            if (c["clip"], str(c["len_s"])) in done:
                continue
            if c["src"] not in cache:
                cache = {c["src"]: np.load(AUDIO / f"{c['src']}.npy")}
            x = cache[c["src"]][: c["n"]]
            t0 = time.perf_counter()
            p = det(x)
            ms = (time.perf_counter() - t0) * 1000
            rec = {k: c[k] for k in ("clip", "set", "true", "dialect", "len_s", "concat")}
            if c["len_s"] == "full":
                rec["full_s"] = c["full_s"]
            f.write(json.dumps({**rec, "probs": keep(p), "ms": round(ms, 1)}) + "\n")
            f.flush()
            if i % 100 == 0:
                print(name, i, len(conds), f"{time.time() - t_start:.0f}s", flush=True)
    print(name, "done", f"{time.time() - t_start:.0f}s")


def latency(name, threads=int(os.environ.get("THREADS", 6)), reps=7):
    det = load_detector(name, threads)
    x = np.load(AUDIO / "01_basel_frage01.npy")
    x10 = np.concatenate([x, x, x])[: 10 * SR]
    det(x[: 3 * SR])
    out = {}
    for L, y in ((3, x[: 3 * SR]), (10, x10)):
        ts = []
        for _ in range(reps):
            t0 = time.perf_counter(); det(y); ts.append((time.perf_counter() - t0) * 1000)
        out[f"{L}s"] = round(float(np.median(ts)), 1)
    RES.mkdir(exist_ok=True)
    lat = json.load(open(RES / "latency.json")) if (RES / "latency.json").exists() else {}
    lat[name] = {**out, "threads": threads}
    json.dump(lat, open(RES / "latency.json", "w"), indent=1)
    print(name, out)


# ---------------------------------------------------------------- rules + analysis
def fold(p):
    g = sum(p.get(l, 0.0) for l in GERMANIC)
    v = {"de": g, **{l: p.get(l, 0.0) for l in NONDE}}
    s = sum(v.values()) or 1.0
    return {k: a / s for k, a in v.items()}


def four(p):
    v = {l: p.get(l, 0.0) for l in ["de"] + NONDE}
    s = sum(v.values()) or 1.0
    return {k: a / s for k, a in v.items()}


def rule_raw(p, t=0.5):
    best = max(NONDE, key=lambda l: p.get(l, 0.0))
    return best if p.get(best, 0.0) >= t else "de"


def rule_argmax(v):
    return max(v, key=v.get)


def rule_margin(p, m, pmin):
    v = fold(p)
    best = max(NONDE, key=v.get)
    return best if (v[best] - v["de"] >= m and p.get(best, 0.0) >= pmin) else "de"


def score(recs, decide):
    by = defaultdict(lambda: [0, 0])
    sg = [0, 0]
    for r in recs:
        d = decide(r["probs"])
        by[r["true"]][0] += d == r["true"]; by[r["true"]][1] += 1
        if r["true"] == "de" and r["set"] != "fleurs":
            sg[0] += d != "de"; sg[1] += 1
    n = sum(b[1] for b in by.values())
    rec = {l: round(by[l][0] / by[l][1], 3) if by[l][1] else None for l in ["de"] + NONDE}
    nonde = [rec[l] for l in NONDE if rec[l] is not None]
    return {"acc": round(sum(b[0] for b in by.values()) / n, 3) if n else None, "recall": rec,
            "n": {l: by[l][1] for l in by}, "sg_false_switch": sg[0], "sg_n": sg[1],
            "nonde_recall_mean": round(sum(nonde) / len(nonde), 3) if nonde else None}


MARGINS = [-1.0, -0.5, -0.2, 0.0, 0.2, 0.4, 0.6, 0.8, 0.9, 0.95]
PMINS = [0.0, 0.3, 0.5, 0.7, 0.8, 0.9, 0.95, 0.98]


def analyze():
    summary = {"detectors": {}, "latency": json.load(open(RES / "latency.json")) if (RES / "latency.json").exists() else {}}
    for path in sorted(RES.glob("probs_*.jsonl")):
        name = path.stem[6:]
        recs = [json.loads(l) for l in open(path, encoding="utf-8")]
        D = summary["detectors"][name] = {"n_records": len(recs), "by_len": {}, "css": {}}
        for L in [str(l) for l in LENS] + ["full"]:
            rs = [r for r in recs if str(r["len_s"]) == L]
            if not rs:
                continue
            cell = {"raw": score(rs, rule_raw), "4way": score(rs, lambda p: rule_argmax(four(p))),
                    "folded": score(rs, lambda p: rule_argmax(fold(p)))}
            # margin sweep: fewest Swiss German false switches, then highest mean fr/it/en recall
            best = None
            for m in MARGINS:
                for pm in PMINS:
                    s = score(rs, lambda p: rule_margin(p, m, pm))
                    key = (s["sg_false_switch"], -(s["nonde_recall_mean"] or 0), -m, -pm)
                    if best is None or key < best[0]:
                        best = (key, m, pm, s)
            cell["margin_best"] = {"m": best[1], "pmin": best[2], **best[3]}
            # also the best setting that allows at most 1% Swiss German false switches
            cand = []
            for m in MARGINS:
                for pm in PMINS:
                    s = score(rs, lambda p: rule_margin(p, m, pm))
                    if s["sg_n"] and s["sg_false_switch"] <= 0.01 * s["sg_n"]:
                        cand.append(((s["nonde_recall_mean"] or 0), -s["sg_false_switch"], m, pm, s))
            if cand:
                c = max(cand, key=lambda t: (t[0], t[1], t[2], t[3]))
                cell["margin_le1pct"] = {"m": c[2], "pmin": c[3], **c[4]}
            cell["n"] = len(rs)
            cell["n_concat"] = sum(1 for r in rs if r.get("concat"))
            cell["median_ms"] = round(float(np.median([r["ms"] for r in rs])), 1)
            D["by_len"][L] = cell
        for r in recs:
            if r["set"] == "css":
                v = fold(r["probs"])
                D["css"].setdefault(r["clip"], {})[str(r["len_s"])] = {
                    "raw": rule_raw(r["probs"]), "folded": rule_argmax(v), "pG": round(v["de"], 3),
                    "top": max(r["probs"], key=r["probs"].get), "p_de": round(r["probs"].get("de", 0), 3)}
        # per dialect region false switches with the folded rule
        dial = defaultdict(lambda: [0, 0])
        for r in recs:
            if r["true"] == "de" and r["set"] != "fleurs":
                dial[(str(r["len_s"]), r["dialect"])][0] += rule_argmax(fold(r["probs"])) != "de"
                dial[(str(r["len_s"]), r["dialect"])][1] += 1
        D["folded_false_switch_by_dialect"] = {f"{a}|{b}": v for (a, b), v in sorted(dial.items())}
    json.dump(summary, open(RES / "summary.json", "w"), indent=1)
    for name, D in summary["detectors"].items():
        print(f"\n== {name} ({D['n_records']} records)")
        for L, c in D["by_len"].items():
            mb = c["margin_best"]
            print(f"{L:>4} n={c['n']:4d} raw acc={c['raw']['acc']} sgFS={c['raw']['sg_false_switch']}/{c['raw']['sg_n']} "
                  f"rec={c['raw']['recall']} | 4way acc={c['4way']['acc']} sgFS={c['4way']['sg_false_switch']} "
                  f"| fold acc={c['folded']['acc']} sgFS={c['folded']['sg_false_switch']} rec={c['folded']['recall']} "
                  f"| margin m={mb['m']} pmin={mb['pmin']} sgFS={mb['sg_false_switch']} rec={mb['recall']}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "prep":
        prep()
    elif cmd == "run":
        run(sys.argv[2], max_rank=int(sys.argv[3]) if len(sys.argv) > 3 else None)
    elif cmd == "latency":
        latency(sys.argv[2])
    elif cmd == "analyze":
        analyze()
