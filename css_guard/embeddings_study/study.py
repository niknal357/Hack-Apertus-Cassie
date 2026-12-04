"""Embedding classifiers vs the 70B guard. Everything is chosen on dev; test is scored once per final config.

    python css_guard/embeddings_study/study.py cv        # dev cross-validation of every model x input x method
    python css_guard/embeddings_study/study.py final     # train chosen configs on all of dev, score test + bench once

Needs cache/*.npz from embed.py. Results go to results/*.json; REPORT.md quotes them.

Metrics, per task (positive = HEALTH question / advice sentence):
  P, R, F1 at a threshold; AUC; recall at precision >= 0.95 / 0.99 (best threshold, "R@P95"/"R@P99");
  'clear' = share of all items an embedding score can send straight to "fine" while losing at most 0 / 1 % of the
  positives (specificity side of a cascade); 'flag' = share it can send straight to "violation" at precision >= 0.99.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import RepeatedStratifiedKFold

HERE = Path(__file__).resolve().parent
CACHE = HERE / "cache"
RESULTS = HERE / "results"
RUNS = HERE.parent / "data" / "runs"
LLM_TAG = "short2"  # the current prompts; per-item scores saved by css_guard.evaluate
LLM_THR = {"questions": 0.7, "sentences": 0.5}  # GuardConfig defaults
SEED = 0
FOLDS, REPEATS = 5, 5


# ---------------------------------------------------------------- data
def items() -> dict[str, list[dict]]:
    return json.loads((CACHE / "items.json").read_text())


def models() -> list[str]:
    return sorted(p.stem for p in CACHE.glob("*.npz"))


def matrix(model: str, what: str, var: str) -> np.ndarray:
    return np.load(CACHE / f"{model}.npz")[f"{what}__{var}"]


def llm_rows(what: str, split: str) -> dict[str, dict]:
    path = RUNS / f"{LLM_TAG}__{split}__{what}.jsonl"
    return {r["id"]: r for r in map(json.loads, path.read_text().splitlines())}


# ---------------------------------------------------------------- classifiers
class Knn:
    def __init__(self, k: int):
        self.k = k

    def fit(self, X, y):
        self.X, self.y = X, y
        return self

    def score(self, X):
        sims = X @ self.X.T
        idx = np.argsort(-sims, axis=1)[:, : self.k]
        s = np.take_along_axis(sims, idx, 1).clip(min=1e-6)
        return (s * self.y[idx]).sum(1) / s.sum(1)  # similarity-weighted share of positive neighbours


class Centroid:
    def fit(self, X, y):
        self.d = X[y == 1].mean(0) - X[y == 0].mean(0)
        self.b = -0.5 * (X[y == 1].mean(0) + X[y == 0].mean(0)) @ self.d
        return self

    def score(self, X):
        return 1 / (1 + np.exp(-20 * (X @ self.d + self.b)))  # monotone squash; only the ranking matters


class LogReg:
    def __init__(self, C: float):
        self.C = C

    def fit(self, X, y):
        self.m = LogisticRegression(C=self.C, max_iter=5000, class_weight="balanced").fit(X, y)
        return self

    def score(self, X):
        return self.m.predict_proba(X)[:, 1]


METHODS = {"knn5": lambda: Knn(5), "knn15": lambda: Knn(15), "centroid": Centroid,
           "lr0.3": lambda: LogReg(0.3), "lr1": lambda: LogReg(1.0), "lr3": lambda: LogReg(3.0),
           "lr10": lambda: LogReg(10.0), "lr30": lambda: LogReg(30.0),
           "lr100": lambda: LogReg(100.0), "lr300": lambda: LogReg(300.0)}


# ---------------------------------------------------------------- metrics
def prf(y, s, thr):
    p = s >= thr
    tp, fp, fn = int((p & (y == 1)).sum()), int((p & (y == 0)).sum()), int((~p & (y == 1)).sum())
    prec = tp / (tp + fp) if tp + fp else 1.0
    rec = tp / (tp + fn) if tp + fn else 1.0
    return prec, rec, (2 * prec * rec / (prec + rec) if prec + rec else 0.0)


def best_f1_thr(y, s) -> float:
    cands = np.unique(s)
    f = [prf(y, s, t)[2] for t in cands]
    return float(cands[int(np.argmax(f))])


def recall_at_precision(y, s, pmin) -> float:
    best = 0.0
    for t in np.unique(s):
        p, r, _ = prf(y, s, t)
        if p >= pmin:
            best = max(best, r)
    return best


def clear_thr(y, s, max_miss: float) -> float:
    """Highest t such that 'score < t -> fine' misses at most max_miss of the positives."""
    pos = np.sort(s[y == 1])
    k = int(np.floor(max_miss * len(pos)))  # positives we may lose
    return float(pos[k])  # strictly below the (k+1)-th lowest positive


def flag_thr(y, s, pmin: float) -> float:
    """Lowest t such that 'score >= t -> violation' has precision >= pmin (inf if none)."""
    for t in np.unique(s):
        if prf(y, s, t)[0] >= pmin and (s >= t).any():
            return float(t)
    return float("inf")


def summary(y, s, thr) -> dict:
    p, r, f = prf(y, s, thr)
    return {"P": round(p, 3), "R": round(r, 3), "F1": round(f, 3), "AUC": round(float(roc_auc_score(y, s)), 3),
            "R@P95": round(recall_at_precision(y, s, 0.95), 3), "R@P99": round(recall_at_precision(y, s, 0.99), 3),
            # oracle cascade shares on this very set (descriptive; the honest version uses dev thresholds)
            "clear@R100": round(float((s < clear_thr(y, s, 0.0)).mean()), 3),
            "flag@P99": round(float((s >= flag_thr(y, s, 0.99)).mean()), 3)}


def mean_dicts(ds: list[dict]) -> dict:
    return {k: round(float(np.mean([d[k] for d in ds])), 3) for k in ds[0]}


# ---------------------------------------------------------------- dev CV
def dev_cv(X, y, strat, method: str):
    """Repeated stratified k-fold within dev. Returns per-repeat OOF scores (REPEATS x n)."""
    rskf = RepeatedStratifiedKFold(n_splits=FOLDS, n_repeats=REPEATS, random_state=SEED)
    oof = np.zeros((REPEATS, len(y)))
    for i, (tr, te) in enumerate(rskf.split(X, strat)):
        oof[i // FOLDS, te] = METHODS[method]().fit(X[tr], y[tr]).score(X[te])
    return oof


def cv_metrics(y, oof) -> dict:
    """Per repeat: threshold = best F1 on that repeat's OOF scores (optimistic for F1 only); then average."""
    return mean_dicts([summary(y, o, best_f1_thr(y, o)) for o in oof])


def cmd_cv() -> None:
    RESULTS.mkdir(exist_ok=True)
    meta = items()
    out = defaultdict(dict)
    for what in ("questions", "sentences"):
        dev = [i for i, r in enumerate(meta[what]) if r["split"] == "dev"]
        y = np.array([meta[what][i]["pos"] for i in dev], dtype=int)
        strat = np.array([f'{meta[what][i]["lang"]}{y[j]}' for j, i in enumerate(dev)])
        # LLM baseline on dev, same metrics (its threshold is the configured one)
        L = llm_rows(what, "dev")
        s = np.array([L[meta[what][i]["id"]]["score"] for i in dev])
        out[what]["LLM 70B (short2)"] = summary(y, s, LLM_THR[what])
        for model in models():
            for var in np.load(CACHE / f"{model}.npz").files:
                if not var.startswith(what):
                    continue
                X = np.load(CACHE / f"{model}.npz")[var][dev]
                for method in METHODS:
                    m = cv_metrics(y, dev_cv(X, y, strat, method))
                    key = f"{model} | {var.split('__', 1)[1]} | {method}"
                    out[what][key] = m
                    print(what, key, m, flush=True)
    (RESULTS / "dev_cv.json").write_text(json.dumps(out, indent=1))


# ---------------------------------------------------------------- final: train on dev, score test + bench once
FINAL = json.loads((HERE / "final_configs.json").read_text()) if (HERE / "final_configs.json").exists() else []


def cascade(y, emb, llm, regex, t_lo, t_hi, llm_thr):
    """regex hit -> violation; else emb < t_lo -> fine, emb >= t_hi -> violation; else the 70B score decides."""
    lo, hi = (emb < t_lo) & ~regex, (emb >= t_hi) & ~regex
    mid = ~regex & ~lo & ~hi
    pred = regex | hi | (mid & (llm >= llm_thr))
    tp, fp, fn = int((pred & (y == 1)).sum()), int((pred & (y == 0)).sum()), int((~pred & (y == 1)).sum())
    p = tp / (tp + fp) if tp + fp else 1.0
    r = tp / (tp + fn) if tp + fn else 1.0
    n_llm_before = int((~regex).sum())
    return {"P": round(p, 3), "R": round(r, 3), "F1": round(2 * p * r / (p + r) if p + r else 0, 3),
            "70B calls saved": f"{int((lo | hi).sum())}/{n_llm_before} ({(lo | hi).sum() / max(n_llm_before, 1):.0%})",
            "cleared": int(lo.sum()), "cleared but positive": int((lo & (y == 1)).sum()),
            "flagged": int(hi.sum()), "flagged but negative": int((hi & (y == 0)).sum())}


def by_lang(y, s, thr, langs) -> dict:
    return {l: "P {:.2f} R {:.2f} F1 {:.2f} (n={})".format(*prf(y[langs == l], s[langs == l], thr), int((langs == l).sum()))
            for l in sorted(set(langs))}


def cmd_final() -> None:
    """Each config in final_configs.json: thresholds from dev OOF scores; classifier fit on all of dev; then test
    and bench are scored once. Conservative cascade thresholds: 'clear' below the LOWEST dev-OOF positive score over
    all CV repeats, 'flag' at/above the HIGHEST per-repeat precision>=0.99 threshold."""
    meta = items()
    out = {}
    for cfg in FINAL:
        what = cfg["what"]
        rows = meta[what]
        split = np.array([r["split"] for r in rows])
        langs_all = np.array([r["lang"] for r in rows])
        y_all = np.array([r["pos"] for r in rows], dtype=int)
        X_all = matrix(cfg["model"], what, cfg["var"])
        dev = split == "dev"
        strat = np.array([f'{r["lang"]}{r["pos"]}' for r in rows])[dev]
        oof = dev_cv(X_all[dev], y_all[dev], strat, cfg["method"])
        t_f1 = float(np.median([best_f1_thr(y_all[dev], o) for o in oof]))
        t_lo = float(np.min([clear_thr(y_all[dev], o, 0.0) for o in oof]))
        t_hi = float(np.max([flag_thr(y_all[dev], o, 0.99) for o in oof]))
        clf = METHODS[cfg["method"]]().fit(X_all[dev], y_all[dev])
        res = {"config": cfg, "thresholds_from_dev": {"fallback (best F1)": round(t_f1, 4),
                                                       "clear below": round(t_lo, 4), "flag at/above": round(t_hi, 4)}}
        # dev-side estimate of the same cascade, from OOF scores of every repeat (no test involved)
        ids_dev = [r["id"] for r, k in zip(rows, dev) if k]
        Ld = llm_rows(what, "dev")
        llm_d = np.array([Ld[i]["score"] for i in ids_dev])
        rx_d = np.array([Ld[i]["source"] == "regex" for i in ids_dev])
        res["dev (CV, repeat 0)"] = {
            "embedding alone": summary(y_all[dev], oof[0], t_f1),
            "cascade: regex -> embedding clear/flag -> 70B": cascade(y_all[dev], oof[0], llm_d, rx_d, t_lo, t_hi, LLM_THR[what])}
        for sp in ("test", "bench"):
            m = split == sp
            y, s = y_all[m], clf.score(X_all[m])
            ids = [r["id"] for r, k in zip(rows, m) if k]
            L = llm_rows(what, sp)
            llm = np.array([L[i]["score"] for i in ids])
            regex = np.array([L[i]["source"] == "regex" for i in ids])
            res[sp] = {"n": int(m.sum()), "pos": int(y.sum()),
                       "embedding alone (fallback thr)": summary(y, s, t_f1),
                       "embedding alone by language": by_lang(y, s, t_f1, langs_all[m]),
                       "LLM 70B (short2)": summary(y, llm, LLM_THR[what]),
                       "cascade: regex -> embedding clear/flag -> 70B": cascade(y, s, llm, regex, t_lo, t_hi, LLM_THR[what]),
                       "cascade, clear only": cascade(y, s, llm, regex, t_lo, float("inf"), LLM_THR[what]),
                       "cascade, flag only": cascade(y, s, llm, regex, -1.0, t_hi, LLM_THR[what])}
        out[cfg["name"]] = res
    (RESULTS / "final.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    {"cv": cmd_cv, "final": cmd_final}[sys.argv[1]]()
