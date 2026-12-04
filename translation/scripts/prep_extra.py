"""Turn the extra real sources (download_data.sh, "extra" block) into chat-format pairs + dialect mono text.

Usage: python -I prep_extra.py DATA_DIR [--include-unlicensed]
  DATA_DIR = ~/apertus-data (reads raw/, data/real, data/mix, data/ntrex_test.jsonl)

Outputs
  DATA_DIR/data/extra/{train,test}.jsonl   parallel pairs, same format as prep_real.py
  DATA_DIR/data/mono/<dialect>.txt         dialect-labelled monolingual text (for back-translation on GPU)
  DATA_DIR/data/mono/unk.txt               Swiss German text without a dialect label

Rules
  - No source has a dialect label on the parallel side, so every new pair is gsw2de with dialect "unk"
    (system prompt "Übersetze ins Hochdeutsche."). A pair only becomes de2gsw when its dialect is known.
  - Dedupe (normalised text, either side) against data/real, data/mix, data/ntrex_test.jsonl and within.
  - 10% of each source goes to test (seeded), the rest to train.
  - Mono text is deduped against every gsw string used in pairs, so back-translation does not leak test text.
See translation/data_gen/DATA_SOURCES.md for what each source is and its licence.
"""
import argparse, collections, glob, gzip, json, random, re, sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prep_real import ex  # noqa: E402  same chat format and system prompts

# canton (ArchiMob residence) -> one of the 8 target dialects; same grouping as WIKI_MAP in prep_real.py
CANTON = {"AG": "ag", "BE": "be", "SO": "be", "FR": "be", "BS": "bs", "BL": "bs", "GR": "gr",
          "LU": "lu", "NW": "lu", "OW": "lu", "UR": "lu", "SZ": "lu", "ZG": "lu",
          "SG": "sg", "AR": "sg", "AI": "sg", "TG": "sg", "VS": "vs", "ZH": "zh", "SH": "zh"}


def norm(s: str) -> str:
    return re.sub(r"\W+", " ", s.lower()).strip()


def ok(s: str, lo=2, hi=400) -> bool:
    return isinstance(s, str) and lo <= len(s.strip()) <= hi


def seen_texts(data: Path) -> set:
    seen = set()
    files = glob.glob(str(data / "data/real/*.jsonl")) + glob.glob(str(data / "data/mix/*.jsonl")) \
        + [str(data / "data/ntrex_test.jsonl")]
    for f in files:
        if not Path(f).exists():
            continue
        for line in open(f):
            for m in json.loads(line)["messages"][1:]:
                seen.add(norm(m["content"]))
    ntrex = data / "raw/ntrex"  # whole NTREX file set is the held-out benchmark, never train on it
    for f in ntrex.glob("*.txt"):
        seen.update(norm(l) for l in open(f))
    return seen


def read_moses(d: Path):
    de = sorted(d.glob("*.de")); gsw = sorted(d.glob("*.gsw"))
    if not de or not gsw:
        return []
    return list(zip(open(gsw[0]).read().splitlines(), open(de[0]).read().splitlines()))


def parallel_sources(raw: Path, unlicensed: bool):
    """yield (source, dialect|None, gsw, de)."""
    for name in ("opus_tatoeba", "opus_wikimedia", "opus_wikimedia_2021"):
        for g, d in read_moses(raw / name):
            yield ("tatoeba" if "tatoeba" in name else "wikimedia"), None, g, d
    p = raw / "gsw_eval/probe_gsw_de.jsonl"  # newer Tatoeba gsw-de pairs (334)
    if p.exists():
        for line in open(p):
            r = json.loads(line)
            yield "tatoeba", None, r["gsw"], r["de"]
    p = raw / "did_ch/train.parquet"  # 1047 gsw/de pairs, provenance + licence unknown -> opt-in only
    if unlicensed and p.exists():
        import pandas as pd
        df = pd.read_parquet(p)
        for i in range(0, len(df) - 1, 2):
            a, b = df.iloc[i], df.iloc[i + 1]
            if a.label == 1 and b.label == 0:
                yield "did-ch", None, a.text, b.text


def mono_sources(raw: Path):
    """yield (source, dialect|'unk', text)."""
    p = raw / "gdi2017/GDI-TRAIN.txt.gz"  # VarDial 2017 GDI train (ArchiMob), labels BE/BS/LU/ZH
    if p.exists():
        for line in gzip.open(p, "rt"):
            t, _, lab = line.rstrip("\n").rpartition("\t")
            if lab.lower() in ("be", "bs", "lu", "zh"):
                yield "gdi2017", lab.lower(), t
    x = raw / "archimob_r1/ArchiMob_Release1_160812/XML"
    if x.exists():
        ns = "{http://www.tei-c.org/ns/1.0}"
        xmlid = "{http://www.w3.org/XML/1998/namespace}id"
        canton = {}
        for per in ET.parse(x / "person_file.xml").iter():
            if per.tag.endswith("person"):
                res = per.find(f"{ns}residence")
                if res is None:
                    res = per.find("residence")
                txt = "".join(res.itertext()) if res is not None else ""
                m = re.search(r",\s*([A-Z]{2})\s*$", txt.strip())
                if m:
                    canton[per.get(xmlid)] = m.group(1)
        for f in sorted((x / "Content").glob("*.xml")):
            for u in ET.parse(f).iter(f"{ns}u"):
                who = (u.get("who") or "").split("#")[-1]
                d = CANTON.get(canton.get(who, ""))
                if d is None:
                    continue  # interviewer or unmapped canton
                words = [w.text for w in u.iter(f"{ns}w") if w.text]
                if len(words) >= 4:
                    yield "archimob-r1", d, " ".join(words)
    p = raw / "noah/dataset.jsonl"
    if p.exists():
        for line in open(p):
            r = json.loads(line)  # Schobinger's crime novels are written in Zürichdeutsch
            yield "noah-" + r["source"], ("zh" if r["source"] == "schobinger" else "unk"), r["text"]
    p = raw / "kenshiii/swiss-german-dialect.jsonl"
    if p.exists():
        for r in json.load(open(p)):
            for t in [r.get("question", "")] + list(r.get("answers", [])):
                yield "kenshiii", "unk", t
    try:
        import pandas as pd
    except ImportError:
        return
    p = raw / "sgtext.parquet"  # mischeiwiller/swiss-german-text: Leipzig web 100k + als-wiki + tatoeba
    if p.exists():
        df = pd.read_parquet(p, columns=["text", "source"])
        for t in df[df.source == "leipzig-gsw-web"].text:
            yield "leipzig-web", "unk", t
    p = raw / "leipzig_hf/train.parquet"  # statworx/leipzip-swiss: gsw_wikipedia_2021 sentences
    if p.exists():
        for t in pd.read_parquet(p).sentence:
            yield "leipzig-wiki", "unk", t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data", type=Path)
    ap.add_argument("--include-unlicensed", action="store_true", help="also use ashabrawy/did-ch_DE")
    a = ap.parse_args()
    raw, rng = a.data / "raw", random.Random(0)
    seen = seen_texts(a.data)
    n_seen = len(seen)
    by_src = collections.defaultdict(list)
    drop = collections.Counter()
    for src, d, g, de in parallel_sources(raw, a.include_unlicensed):
        g, de = (g or "").strip(), (de or "").strip()
        short = src == "wikimedia" and len(g.split()) < 3  # section headings like "Litäratur"
        if not (ok(g) and ok(de)) or norm(g) == norm(de) or short:
            drop[src + ":bad"] += 1; continue
        if norm(g) in seen or norm(de) in seen:
            drop[src + ":dup"] += 1; continue
        seen.add(norm(g)); seen.add(norm(de))
        by_src[src].append((d, g, de))
    out = a.data / "data/extra"; out.mkdir(parents=True, exist_ok=True)
    rows = {"train": [], "test": []}
    for src, items in sorted(by_src.items()):
        rng.shuffle(items)
        nt = max(1, round(len(items) * .1))
        for split, part in (("test", items[:nt]), ("train", items[nt:])):
            for d, g, de in part:
                rows[split].append(ex("gsw2de", d or "unk", g, de, src))
                if d:  # dialect known -> also the de2gsw direction
                    rows[split].append(ex("de2gsw", d, de, g, src))
    for split, rs in rows.items():
        rng.shuffle(rs)
        with open(out / f"{split}.jsonl", "w") as f:
            for r in rs:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        c = collections.Counter(f'{r["meta"]["source"]}:{r["meta"]["dialect"]}:{r["meta"]["dir"]}' for r in rs)
        print(split, len(rs), dict(c))
    print("dropped", dict(drop), f"(dedupe set had {n_seen} existing texts)")
    # mono
    mdir = a.data / "data/mono"; mdir.mkdir(parents=True, exist_ok=True)
    mono = collections.defaultdict(list); msrc = collections.Counter()
    for src, d, t in mono_sources(raw):
        for line in str(t).splitlines():
            line = line.strip()
            if not ok(line, 8, 600) or "|" in line or line.startswith(("Kategorie:", "Datei:")):
                continue
            k = norm(line)
            if k in seen:
                continue
            seen.add(k)
            mono[d].append(line); msrc[f"{src}:{d}"] += 1
    for d, lines in sorted(mono.items()):
        (mdir / f"{d}.txt").write_text("\n".join(lines) + "\n")
        print("mono", d, len(lines))
    print("mono by source", dict(msrc))


if __name__ == "__main__":
    main()
