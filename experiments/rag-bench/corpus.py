"""Load the CSS website knowledge (pages + PDF texts), clean it, and cut it into chunks.

The pages and PDF texts are a local crawl of css.ch that is not in the repository; `load_docs` stops with
`CrawlMissing` until it is built (knowledge/css-website/README.md).

A chunk is a dict: id, doc (path relative to knowledge/css-website), title, url, head (heading path),
text (clean text, original case), pos (index inside its document).
"""
from __future__ import annotations

import collections
import re
from pathlib import Path

KB = Path(__file__).resolve().parents[2] / "knowledge" / "css-website"


class CrawlMissing(FileNotFoundError):
    """The css.ch crawl (pages/, pdfs/) is not in the repository: it has to be built locally first."""


# The files the bench indexed: the German part of the crawl that was in the repository on 4 Dec 2026. A rebuilt crawl
# holds the whole site in four languages; only these files are read, so the index stays the one the bench measured.
FILES = set((Path(__file__).with_name("corpus_files.txt")).read_text(encoding="utf-8").split())


def need_crawl() -> None:
    if next((KB / "pages").rglob("*.md"), None) is None:
        raise CrawlMissing(f"This needs a local crawl of css.ch in {KB / 'pages'}, which is not in the repository. "
                           "Build it first: see knowledge/css-website/README.md, 'Rebuilding the crawl'.")

# Documents a customer voicebot should not answer from: annual / sustainability reports, magazines,
# studies, chronicles, job pages. Kept out by the "core" scope.
NOISE = re.compile(r"publikationen|kampagne/hallo-leben|gesundheitsstudie|/karriere|/arbeiten/|"
                   r"swisshealth-ventures|/innovationen/|fuehrungsgremien|medien-publikationen")


def _front(text: str) -> tuple[dict, str]:
    meta = {}
    if text.startswith("---"):
        end = text.find("\n---", 3)
        for line in text[3:end].splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip().strip('"')
        text = text[end + 4:]
    return meta, text


def clean(body: str) -> str:
    t = body.replace("­", "")
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t)                     # images
    # link-only lines that are buttons ("Mehr erfahren", "Jetzt lesen"): short, no digits. Phone numbers stay.
    t = re.sub(r"^\s*\[([^\]\d]*)\]\([^)]*\)\s*$", lambda m: "" if len(m.group(1).split()) <= 4 else m.group(0),
               t, flags=re.M)
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)                   # inline links -> text
    t = re.sub(r"<br\s*/?>", " ", t)
    t = re.sub(r"\*\*|__", "", t)
    t = re.sub(r"^\|?\s*-{3,}.*$", "", t, flags=re.M)                 # table rule rows
    t = re.sub(r"\|\|+", "| ", t)
    t = re.sub(r"[ \t  ]+", " ", t)
    t = re.sub(r"\n\s*\n+", "\n\n", t)
    return t.strip()


# --- repair of PDF word breaks ("Grund versicherung" -> "Grundversicherung") ---------------------
_WORD = re.compile(r"[A-Za-zÄÖÜäöüß]+")


def build_vocab(texts) -> collections.Counter:
    c = collections.Counter()
    for t in texts:
        c.update(w.lower() for w in _WORD.findall(t))
    return c


def repair(text: str, vocab: collections.Counter) -> str:
    """Join two adjacent word pieces when the joined word is common in the corpus and the second piece
    on its own is rare or lowercase-only (typical PDF hyphenation artefact)."""
    def sub(m):
        a, b = m.group(1), m.group(2)
        joined = (a + b).lower()
        if vocab.get(joined, 0) >= 3 and (vocab.get(b.lower(), 0) < vocab[joined] or len(b) <= 3):
            return a + b
        return m.group(0)
    return re.sub(r"\b([A-Za-zÄÖÜäöüß]{2,}) ([a-zäöüß]{2,})\b", sub, text)


def load_docs(scope: str = "all") -> list[dict]:
    need_crawl()
    docs = []
    for sub in ("pages", "pdfs"):
        for p in sorted((KB / sub).rglob("*.md")):
            rel = p.relative_to(KB).as_posix()
            if rel not in FILES:
                continue
            if scope == "core" and NOISE.search(rel):
                continue
            meta, body = _front(p.read_text(encoding="utf-8"))
            docs.append({"doc": rel, "title": meta.get("title", p.stem), "url": meta.get("url", ""),
                         "kind": "pdf" if sub == "pdfs" else "page", "text": clean(body)})
    return docs


_SENT = re.compile(r"(?<=[.!?:])\s+(?=[A-ZÄÖÜ0-9«„\"])")


def _sections(text: str):
    """Yield (heading path, paragraph list) for each heading section."""
    path: list[tuple[int, str]] = []
    paras: list[str] = []
    for block in re.split(r"\n\s*\n", text):
        lines = block.strip().splitlines()
        if not lines:
            continue
        m = re.match(r"^(#{1,6})\s+(.*)", lines[0])
        if m:
            if paras:
                yield [h for _, h in path], paras
                paras = []
            lvl, h = len(m.group(1)), m.group(2).strip()
            path = [(l, x) for l, x in path if l < lvl] + [(lvl, h)]
            rest = "\n".join(lines[1:]).strip()
            if rest:
                paras.append(rest)
        else:
            paras.append(block.strip())
    if paras:
        yield [h for _, h in path], paras


def _split_long(p: str, max_words: int) -> list[str]:
    if len(p.split()) <= max_words:
        return [p]
    out, cur = [], []
    units = _SENT.split(p) if "\n" not in p else p.splitlines()
    for s in units:
        if cur and len(" ".join(cur).split()) + len(s.split()) > max_words:
            out.append(" ".join(cur)); cur = []
        cur.append(s)
    if cur:
        out.append(" ".join(cur))
    # a single overlong sentence/line: hard cut
    res = []
    for o in out:
        w = o.split()
        res += [" ".join(w[i:i + max_words]) for i in range(0, len(w), max_words)] if len(w) > max_words * 1.5 else [o]
    return res


def chunk_sections(docs, max_words=120, min_words=8):
    """Heading sections, paragraphs packed up to max_words. Headers travel as a prefix."""
    chunks = []
    for d in docs:
        pos = 0
        for heads, paras in _sections(d["text"]):
            pieces = [x for p in paras for x in _split_long(p, max_words)]
            cur: list[str] = []
            def flush():
                nonlocal pos, cur
                body = "\n".join(cur).strip()
                if len(body.split()) >= min_words:
                    chunks.append({"doc": d["doc"], "title": d["title"], "url": d["url"], "head": heads,
                                   "text": body, "pos": pos})
                    pos += 1
                cur = []
            for x in pieces:
                if cur and len(" ".join(cur).split()) + len(x.split()) > max_words:
                    flush()
                cur.append(x)
            flush()
    for i, c in enumerate(chunks):
        c["id"] = i
    return chunks


def chunk_windows(docs, size=100, stride=50):
    """Fixed word windows with overlap, ignoring structure (the classic baseline)."""
    chunks = []
    for d in docs:
        w = re.sub(r"^#+\s*", "", d["text"], flags=re.M).split()
        for pos, i in enumerate(range(0, max(1, len(w) - size + stride), stride)):
            piece = w[i:i + size]
            if len(piece) >= 8:
                chunks.append({"doc": d["doc"], "title": d["title"], "url": d["url"], "head": [],
                               "text": " ".join(piece), "pos": pos})
    for i, c in enumerate(chunks):
        c["id"] = i
    return chunks


def digest_chunks(max_words=120) -> list[dict]:
    """The 14 digests (topics/) as entries: one Q&A pair, one glossary term, or a group of facts each.
    Reuses the card builder of experiments/context-selection."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "context-selection"))
    import cards as CARDS
    import run_cards_eval as RCE
    out = []
    for e in RCE.entries_of(CARDS.build(KB), max_words=max_words):
        urls = sorted(e["urls"])
        title = {"qa": "Häufige Frage", "term": "Begriff", "section": "Zusammenfassung"}[e["kind"]]
        out.append({"doc": "topics/" + e["ids"][0], "title": title, "url": urls[0] if urls else "", "urls": urls,
                    "head": [], "kind": e["kind"], "text": clean(e["text"]), "pos": 0})
    return out


# CSS's own pages give choice advice ("Unter CHF 2'000? Wählen Sie Franchise CHF 2'500."). The bot must not
# recommend a franchise, model or insurer, so such sentences are cut from what the answering model sees.
ADVICE = re.compile(
    r"wählen sie (die |eine |den )?(jahres)?(franchise|modell|versicherung)|wählen sie chf|"
    r"empfehlen wir( ihnen)?|empfehle ich|ideal,? (für sie|wenn|bei)|lohnt sich (eine|die) (hohe|tiefe|höhere|tiefere)|"
    r"(unter|höher als|über) chf [\d'’.]+\s*\?", re.I)


def strip_advice(text: str) -> str:
    keep = []
    for line in text.splitlines():
        parts = re.split(r"(?<=[.!?])\s+", line)
        parts = [p for p in parts if not ADVICE.search(p)]
        if parts:
            keep.append(" ".join(parts))
    return "\n".join(keep)


def header(c) -> str:
    """Short context line put in front of a chunk for embedding / reranking / the answer prompt."""
    hs = [h for h in c["head"] if h and h.lower() != c["title"].lower()][-2:]
    return " › ".join([c["title"]] + hs)


def chunk_view(c, with_header=True) -> str:
    return (header(c) + "\n" + c["text"]) if with_header else c["text"]
