"""Merge synthetic dialect translations with the real data into a training mix.

Usage: python prep_mix.py REPO_TRANSLATION_DIR REAL_DIR OUT_DIR

- Synthetic sources: every ``translation/data_gen/sources*.jsonl`` (rows: id, de, [family], ...).
- Synthetic translations: every ``translation/data_gen/out/*.jsonl`` (``<d>.jsonl``, ``<d>_2.jsonl``,
  ``<d>_70b.jsonl`` ...), matched to sources by ``id``; the dialect comes from the row's ``dialect``
  field (file-name prefix as fallback). Exact duplicates (same id, dialect, text) are dropped.
- Split by template family so variants of one sentence never cross train/valid/test: the ``family``
  field if present, else the number-masked, lower-cased German text. The split is a stable hash of
  that key (~6.7 % test, ~3.3 % valid), so adding data never moves existing families between splits.
- Drops lines whose numbers differ from the source (shared parser, runtime/dialect_voice/numparse.py)
  and low-confidence lines.
- Adds ~25 % reverse (gsw2de) pairs from the synthetic train split.
- Appends the real train/valid data (prep_real.py output); real test stays separate.
- Writes train.jsonl, valid.jsonl, test_synth.jsonl (de2gsw) and test_synth_gsw2de.jsonl (reverse).
"""
import hashlib, json, random, re, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime"))
from prep_real import DIALECTS, ex  # noqa: E402
from dialect_voice.numparse import numbers as nums  # noqa: E402

TEST_PER_MILLE, VALID_PER_MILLE = 67, 33


def family_key(src: dict) -> str:
    if src.get("family"):
        return "fam:" + str(src["family"])
    return "de:" + re.sub(r"\s+", " ", re.sub(r"\d[\d'’.,]*", "#", src["de"].lower())).strip()


def split_of(key: str) -> str:
    h = int(hashlib.md5(key.encode()).hexdigest(), 16) % 1000
    return "test" if h < TEST_PER_MILLE else "valid" if h < TEST_PER_MILLE + VALID_PER_MILLE else "train"


def read_jsonl(p: Path):
    with open(p) as f:
        return [json.loads(l) for l in f if l.strip()]


def load_sources(tdir: Path) -> dict:
    src = {}
    for f in sorted((tdir / "data_gen").glob("sources*.jsonl")):
        for r in read_jsonl(f):
            if r["id"] in src and src[r["id"]]["de"] != r["de"]:
                raise SystemExit(f"duplicate source id {r['id']} with different text in {f.name}")
            src[r["id"]] = r
    return src


def load_translations(tdir: Path):
    seen = set()
    for f in sorted((tdir / "data_gen/out").glob("*.jsonl")):
        prefix = f.stem.split("_")[0]
        for r in read_jsonl(f):
            d = r.get("dialect") or prefix
            key = (r.get("id"), d, (r.get("gsw") or "").strip())
            if key in seen:
                continue
            seen.add(key)
            yield f.name, d, r


def main(tdir: Path, real: Path, out: Path):
    rng = random.Random(0)
    src = load_sources(tdir)
    rows = {"train": [], "valid": [], "test": [], "test_rev": []}
    stats = Counter()
    for fname, d, r in load_translations(tdir):
        s = src.get(r.get("id"))
        if d not in DIALECTS or not s or not r.get("gsw"):
            stats["bad"] += 1; continue
        if nums(s["de"]) != nums(r["gsw"]):
            stats["num_mismatch"] += 1; continue
        if r.get("confidence") == "low":
            stats["low_conf"] += 1; continue
        split = split_of(family_key(s))
        rows[split].append(ex("de2gsw", d, s["de"], r["gsw"], "synth"))
        if split == "test":
            rows["test_rev"].append(ex("gsw2de", d, r["gsw"], s["de"], "synth"))
        elif split == "train" and rng.random() < 0.25:
            rows[split].append(ex("gsw2de", d, r["gsw"], s["de"], "synth"))
        stats[f"ok_{d}"] += 1
        stats[f"file_{fname}"] += 1
    print(dict(stats))
    fams = Counter(split_of(family_key(s)) for s in src.values())
    print("source sentences by split:", dict(fams))
    out.mkdir(parents=True, exist_ok=True)
    for split in ("train", "valid"):
        rows[split] += read_jsonl(real / f"{split}.jsonl")
    names = {"train": "train", "valid": "valid", "test": "test_synth", "test_rev": "test_synth_gsw2de"}
    for split, rs in rows.items():
        rng.shuffle(rs)
        with open(out / f"{names[split]}.jsonl", "w") as fh:
            for r in rs:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(names[split], len(rs), Counter(r["meta"]["source"] for r in rs))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
