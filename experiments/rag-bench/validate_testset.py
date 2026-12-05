"""Check a test-set JSONL file: schema, and that every evidence quote really appears in its source file.

    python3 experiments/rag-bench/validate_testset.py experiments/rag-bench/testset/part1.jsonl [...]

Stdlib only. Prints one line per problem and a summary; exit code 1 if anything is wrong.
"""
import json
import re
import sys
from pathlib import Path

KB = Path(__file__).resolve().parents[2] / "knowledge" / "css-website"
STYLES = {"plain", "dialect", "asr", "indirect", "fr"}


def norm(text: str) -> str:
    """Make quoting forgiving about markup, quotes, dashes, case and spacing."""
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)          # images
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)            # links -> their text
    t = re.sub(r"[*_`#>|]+", " ", t)                          # emphasis, headings, tables
    t = t.replace("­", "")                               # soft hyphen
    t = re.sub(r"[’‘'`´]", "'", t)
    t = re.sub(r"[“”„«»\"]", '"', t)
    t = re.sub(r"[‐-―−]", "-", t)
    t = re.sub(r"[   ]", " ", t)
    t = re.sub(r"\s+", " ", t)
    return t.strip().lower()


_cache: dict[str, str] = {}


def source_text(rel: str) -> str | None:
    if rel not in _cache:
        p = KB / rel
        _cache[rel] = norm(p.read_text(encoding="utf-8")) if p.is_file() else None
    return _cache[rel]


def check(path: Path) -> tuple[int, int]:
    n = bad = 0
    ids = set()
    for ln, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        n += 1
        where = f"{path.name}:{ln}"
        try:
            r = json.loads(line)
        except json.JSONDecodeError as e:
            print(f"{where}: not JSON ({e})"); bad += 1; continue
        errs = []
        if not r.get("id"):
            errs.append("missing id")
        elif r["id"] in ids:
            errs.append(f"duplicate id {r['id']}")
        ids.add(r.get("id"))
        if not isinstance(r.get("q"), str) or len(r["q"].split()) < 3:
            errs.append("q missing or too short")
        if r.get("style") not in STYLES:
            errs.append(f"style must be one of {sorted(STYLES)}")
        if r.get("answerable", True):
            srcs, evs = r.get("sources"), r.get("evidence")
            if not srcs or not isinstance(srcs, list):
                errs.append("sources: non-empty list of paths relative to knowledge/css-website")
            if not evs or not isinstance(evs, list):
                errs.append("evidence: non-empty list of verbatim quotes")
            if not r.get("answer"):
                errs.append("answer missing")
            if srcs and evs and isinstance(srcs, list) and isinstance(evs, list):
                texts = []
                for s in srcs:
                    t = source_text(s)
                    if t is None:
                        errs.append(f"source not found: {s}")
                    else:
                        texts.append(t)
                for e in evs:
                    ne = norm(e)
                    if len(ne.split()) < 6:
                        errs.append(f"evidence too short (<6 words): {e[:60]!r}")
                    elif texts and not any(ne in t for t in texts):
                        errs.append(f"evidence not found verbatim in its sources: {e[:80]!r}")
        else:
            if not r.get("why"):
                errs.append("unanswerable question needs 'why'")
        for e in errs:
            print(f"{where} [{r.get('id')}]: {e}")
        bad += bool(errs)
    return n, bad


if __name__ == "__main__":
    if next((KB / "pages").rglob("*.md"), None) is None:
        sys.exit(f"This needs a local crawl of css.ch in {KB / 'pages'}, which is not in the repository. "
                 "Build it first: see knowledge/css-website/README.md, 'Rebuilding the crawl'.")
    total = total_bad = 0
    for f in sys.argv[1:]:
        n, b = check(Path(f))
        total += n; total_bad += b
    print(f"{total} rows, {total_bad} with problems")
    sys.exit(1 if total_bad else 0)
