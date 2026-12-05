"""Char 1-5-gram TF-IDF + LogisticRegression dialect classifier (8 Swiss dialects + 'de').

Train:   python dialect_id.py train   [--data ~/apertus-data] [--out ~/apertus-data/models/dialect_id.joblib]
Predict: from dialect_id import DialectID; DialectID().predict(["Mir fahre morn noch Bälike."])

Training data (real text only, never test rows):
  - data/real/train.jsonl: dialect side of de2gsw rows (wiki-labelled via WIKI_MAP + city), dialect side of
    city gsw2de rows; German side of all rows -> 'de'. Wiki gsw2de rows are unlabelled -> skipped.
  - raw/statworx.parquet (ArchiMob BE/BS/LU/ZH), 85 % train / 15 % held out.
Held-out report: dialect targets + German sources of data/real/test.jsonl, plus the 15 % statworx split.
"""
import argparse, json, random, sys
from pathlib import Path

DATA = Path.home() / "apertus-data"
MODEL = DATA / "models" / "dialect_id.joblib"
LABELS = ["ag", "be", "bs", "gr", "lu", "sg", "vs", "zh", "de"]


def _jsonl(p):
    with open(p) as f:
        return [json.loads(l) for l in f if l.strip()]


def _pairs(rows):
    """Yield (text, label) from chat rows; dialect side gets its dialect, German side 'de'."""
    for r in rows:
        m, meta = r["messages"], r["meta"]
        src, tgt = m[1]["content"], m[2]["content"]
        if meta["dir"] == "de2gsw":
            yield tgt, meta["dialect"]; yield src, "de"
        elif meta["source"] != "wiki":  # wiki gsw2de rows have no dialect label
            yield src, meta["dialect"]; yield tgt, "de"
        else:
            yield tgt, "de"


def build_sets(data: Path):
    import pandas as pd
    test_rows = _jsonl(data / "data/real/test.jsonl")
    test = list(dict.fromkeys(_pairs(test_rows)))
    test_texts = {t for t, _ in test}
    train = [(t, l) for t, l in _pairs(_jsonl(data / "data/real/train.jsonl")) if t not in test_texts]
    sw = pd.read_parquet(data / "raw/statworx.parquet").sample(frac=1, random_state=0)
    sw["label"] = sw.label.str.lower()
    cut = int(len(sw) * .85)
    train += [(t, l) for t, l in zip(sw.sentence[:cut], sw.label[:cut]) if t not in test_texts]
    sw_test = list(zip(sw.sentence[cut:], sw.label[cut:]))
    # cap the 'de' class so it doesn't dominate
    rng = random.Random(0)
    de = [x for x in train if x[1] == "de"]; rest = [x for x in train if x[1] != "de"]
    rng.shuffle(de)
    train = rest + de[:3000]
    return list(dict.fromkeys(train)), test, sw_test


def make_pipeline():
    from sklearn.pipeline import make_pipeline
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    return make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(1, 5), min_df=2, sublinear_tf=True, lowercase=True,
                        max_features=400_000),
        LogisticRegression(C=10, max_iter=2000, class_weight="balanced"))


def report(clf, items, name):
    from sklearn.metrics import balanced_accuracy_score, confusion_matrix, accuracy_score
    X, y = [t for t, _ in items], [l for _, l in items]
    p = clf.predict(X)
    labs = [l for l in LABELS if l in set(y) | set(p)]
    cm = confusion_matrix(y, p, labels=labs)
    lines = [f"### {name} (n={len(y)})", f"accuracy {accuracy_score(y, p):.3f}, balanced accuracy "
             f"{balanced_accuracy_score(y, p):.3f}", "", "| gold \\ pred | " + " | ".join(labs) + " |",
             "|---" * (len(labs) + 1) + "|"]
    for l, row in zip(labs, cm):
        lines.append(f"| {l} | " + " | ".join(str(v) for v in row) + " |")
    return "\n".join(lines)


def train(data: Path, out: Path):
    import joblib
    tr, te, swte = build_sets(data)
    from collections import Counter
    print("train", len(tr), dict(Counter(l for _, l in tr)))
    clf = make_pipeline().fit([t for t, _ in tr], [l for _, l in tr])
    out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(clf, out)
    rep = "\n\n".join([report(clf, te, "real test.jsonl (dialect targets + German sources)"),
                       report(clf, [x for x in te if x[1] != "de"], "real test.jsonl, dialect side only"),
                       report(clf, swte, "statworx/ArchiMob 15 % held out")])
    print(rep)
    (Path(__file__).parent / "DIALECT_ID.md").write_text("# Dialect-ID classifier: held-out report\n\n"
        f"Train n={len(tr)}: {dict(Counter(l for _, l in tr))}\n\n" + rep + "\n")
    print("saved", out)


class DialectID:
    def __init__(self, path: Path = MODEL):
        import joblib
        self.clf = joblib.load(path)

    def predict(self, texts):
        return list(self.clf.predict(list(texts)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["train", "predict"])
    ap.add_argument("--data", type=Path, default=DATA)
    ap.add_argument("--out", type=Path, default=MODEL)
    ap.add_argument("text", nargs="*")
    a = ap.parse_args()
    if a.cmd == "train":
        train(a.data, a.out)
    else:
        print(DialectID(a.out).predict(a.text or [l.strip() for l in sys.stdin]))
