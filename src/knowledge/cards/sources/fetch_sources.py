"""Fetch the external sources the rule cards rely on and save their text here, so `validate.py` runs offline.

    python knowledge/cards/sources/fetch_sources.py            # (re)fetch everything listed in SOURCES
    python knowledge/cards/sources/fetch_sources.py --only kvg  # one source

Fedlex laws: the consolidated HTML version named in SOURCES (found with the Fedlex SPARQL endpoint), cut to the
articles the cards cite. Web pages (BAG, ch.ch): the visible text of the page. Each output file starts with
`# key: value` header lines (url, version, retrieved), then the text. Standard library only.
"""
from __future__ import annotations

import argparse
import re
import sys
import urllib.request
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
FS = "https://fedlex.data.admin.ch/filestore/fedlex.data.admin.ch/eli"

# id: (url, version label, articles to keep or None for a web page, human-readable page url)
SOURCES: dict[str, tuple[str, str, list[str] | None, str]] = {
    "kvg": (f"{FS}/cc/1995/1328_1328_1328/20260701/de/html/fedlex-data-admin-ch-eli-cc-1995-1328_1328_1328-20260701-de-html-2.html",
            "KVG (SR 832.10), Fassung vom 1. Juli 2026",
            ["1a", "7", "25", "29", "31", "34", "41", "62", "64", "65"],
            "https://www.fedlex.admin.ch/eli/cc/1995/1328_1328_1328/de"),
    "kvv": (f"{FS}/cc/1995/3867_3867_3867/20261022/de/html/fedlex-data-admin-ch-eli-cc-1995-3867_3867_3867-20261022-de-html.html",
            "KVV (SR 832.102), Fassung vom 22. Oktober 2026",
            ["36", "93", "94", "95", "99", "100", "101a", "103", "104", "104a", "105"],
            "https://www.fedlex.admin.ch/eli/cc/1995/3867_3867_3867/de"),
    "klv": (f"{FS}/cc/1995/4964_4964_4964/20260801/de/html/fedlex-data-admin-ch-eli-cc-1995-4964_4964_4964-20260801-de-html-1.html",
            "KLV (SR 832.112.31), Fassung vom 1. August 2026",
            ["5", "12a", "12e", "13", "14", "15", "16", "17", "18", "19", "19a", "20", "20a", "26", "27", "38a"],
            "https://www.fedlex.admin.ch/eli/cc/1995/4964_4964_4964/de"),
    "atsg": (f"{FS}/cc/2002/510/20240101/de/html/fedlex-data-admin-ch-eli-cc-2002-510-20240101-de-html-4.html",
             "ATSG (SR 830.1), Fassung vom 1. Januar 2024",
             ["49", "51", "52"],
             "https://www.fedlex.admin.ch/eli/cc/2002/510/de"),
    "uvv": (f"{FS}/cc/1983/38_38_38/20260101/de/html/fedlex-data-admin-ch-eli-cc-1983-38_38_38-20260101-de-html.html",
            "UVV (SR 832.202), Fassung vom 1. Januar 2026",
            ["13"],
            "https://www.fedlex.admin.ch/eli/cc/1983/38_38_38/de"),
    "as-2026-294": (f"{FS}/oc/2026/294/de/html/fedlex-data-admin-ch-eli-oc-2026-294-de-html.html",
                    "AS 2026 294 (Änderung KVG, Kostenbeteiligung bei Mutterschaft)", None,
                    "https://www.fedlex.admin.ch/eli/oc/2026/294/de"),
}
WEB: dict[str, tuple[str, str]] = {}  # filled by add_web() below for BAG / ch.ch / priminfo pages


def add_web(key: str, url: str, label: str) -> None:
    WEB[key] = (url, label)


add_web("bag-kostenbeteiligung", "https://www.bag.admin.ch/de/krankenversicherung-kostenbeteiligung-fuer-in-der-schweiz-wohnhafte-versicherte",
        "BAG: Kostenbeteiligung für in der Schweiz wohnhafte Versicherte")
add_web("bag-franchise-anpassung", "https://www.bag.admin.ch/de/kvg-aenderung-anpassung-der-franchise",
        "BAG: KVG-Änderung Anpassung der Franchise")
add_web("bag-mm-mutterschaft-2027", "https://www.bag.admin.ch/de/newnsb/s9YnGAWYCA0X",
        "BAG Medienmitteilung 25.11.2026: Neue Regeln ... Mutterschaftsleistungen ab 1. Januar 2027")
add_web("bag-impfungen", "https://www.bag.admin.ch/de/prophylaktische-impfungen",
        "BAG: Prophylaktische Impfungen (Kostenübernahme)")
add_web("chch-praemien", "https://www.ch.ch/de/pramien-krankenkasse", "ch.ch: Prämien Krankenkasse")
add_web("bag-wahlfranchisen", "https://www.bag.admin.ch/de/krankenversicherung-wahlfranchisen", "BAG: Wahlfranchisen")
add_web("priminfo", "https://www.priminfo.admin.ch/de/praemien", "BAG priminfo: Prämienrechner")


class _Text(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header", "form", "button"}
    BLOCK = {"p", "div", "li", "dd", "dt", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "br", "section", "article", "table"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.skip = 0
        self.fn = 0  # inside a footnote reference <sup><a href="#fn-…">

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in self.SKIP:
            self.skip += 1
        if tag == "a" and (a.get("href") or "").startswith("#fn-"):
            self.fn += 1
        if tag in self.BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1
        if tag == "a" and self.fn:
            self.fn -= 1
        if tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip and not self.fn:
            self.out.append(data)


def to_text(fragment: str) -> str:
    p = _Text()
    p.feed(fragment)
    t = "".join(p.out).replace("\xa0", " ")
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in t.splitlines()]
    out, blank = [], False
    for ln in lines:
        if ln:
            out.append(ln)
            blank = False
        elif not blank:
            out.append("")
            blank = True
    return "\n".join(out).strip() + "\n"


def get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (knowledge-card source fetch)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read()
        enc = r.headers.get_content_charset() or "utf-8"
    return raw.decode(enc, errors="replace")


def fedlex(key: str) -> str:
    url, label, arts, page = SOURCES[key]
    s = get(url)
    if arts is None:
        body = re.search(r"<body.*?</body>", s, re.S)
        text = to_text(body.group(0) if body else s)
    else:
        parts = []
        for a in arts:
            aid = re.sub(r"(\d)([a-z])", r"\1_\2", a)
            m = re.search(rf'<article id="art_{re.escape(aid)}">.*?</article>', s, re.S)
            if not m:
                raise ValueError(f"article {a} not found")
            parts.append(to_text(m.group(0)))
        text = "\n".join(parts)
    return f"# url: {page}\n# file: {url}\n# version: {label}\n# retrieved: {date.today().isoformat()}\n\n{text}"


def web(key: str) -> str:
    url, label = WEB[key]
    s = get(url)
    main = re.search(r"<main.*?</main>", s, re.S)
    text = to_text(main.group(0) if main else s)
    return f"# url: {url}\n# version: {label}\n# retrieved: {date.today().isoformat()}\n\n{text}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    args = ap.parse_args()
    keys = [args.only] if args.only else list(SOURCES) + list(WEB)
    for k in keys:
        try:
            txt = fedlex(k) if k in SOURCES else web(k)
        except Exception as e:  # noqa: BLE001 - report and continue
            print(f"FAIL {k}: {e}", file=sys.stderr)
            continue
        (HERE / f"{k}.txt").write_text(txt, encoding="utf-8")
        print(f"ok   {k}: {len(txt):,} chars")


if __name__ == "__main__":
    main()
