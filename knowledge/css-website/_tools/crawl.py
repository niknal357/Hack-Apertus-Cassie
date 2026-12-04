"""Crawl the public css.ch website into Markdown.

Two steps, so the Markdown can be rebuilt without fetching again:

    python crawl.py fetch            # sitemaps -> _raw/html/**.html.gz (resumable)
    python crawl.py fetch --extra f  # also fetch the URLs listed in file f
    python crawl.py extract          # _raw/html -> pages/**.md + manifest.jsonl

Only public pages are read (robots.txt allows everything except /content/css/*).
No login, no forms, no customer data.
"""
from __future__ import annotations

import gzip
import json
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from markdownify import markdownify

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "_raw"
HTML = RAW / "html"
PAGES = ROOT / "pages"
HOST = "https://www.css.ch"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
LANGS = ["de", "fr", "it", "en"]
# Insurance and service sections first, health magazine and company pages after.
PRIORITY = [
    "richtig-versichert", "bien-assure", "ben-assicurati", "properly-insured",
    "schnell-erledigt", "vite-regle", "presto-fatto", "quick-easy",
]
WORKERS = 4
DELAY = 0.25  # seconds each worker waits between requests

_log_lock = threading.Lock()


def sitemap_urls() -> dict[str, str]:
    """url -> lastmod, in crawl order."""
    found: dict[str, str] = {}
    for lang in LANGS:
        xml = (RAW / "sitemaps" / f"{lang}.sitemap.xml").read_text(encoding="utf-8")
        for loc, rest in re.findall(r"<url><loc>(.*?)</loc>(.*?)</url>", xml, flags=re.S):
            m = re.search(r"<lastmod>(.*?)</lastmod>", rest)
            found[loc.strip()] = m.group(1) if m else ""

    def rank(url: str) -> tuple[int, int]:
        lang = LANGS.index(url.split("/")[3]) if url.split("/")[3] in LANGS else 9
        prio = 0 if any(f"/{p}" in url for p in PRIORITY) else 1
        # all languages of the insurance sections, then German rest, then the others
        return (prio, lang if prio else 0)

    return dict(sorted(found.items(), key=lambda kv: rank(kv[0])))


def cache_path(url: str) -> Path:
    path = urlparse(url).path.lstrip("/")
    if not path or path.endswith("/"):
        path += "index.html"
    return HTML / (path + ".gz")


def fetch_one(session: requests.Session, url: str) -> dict:
    target = cache_path(url)
    if target.exists():
        return {"url": url, "status": "cached"}
    last = ""
    for attempt in range(4):
        try:
            r = session.get(url, timeout=40, allow_redirects=True)
            if r.status_code == 200 and "text/html" in r.headers.get("content-type", ""):
                target.parent.mkdir(parents=True, exist_ok=True)
                with gzip.open(target, "wb") as fh:
                    fh.write(r.content)
                time.sleep(DELAY)
                return {"url": url, "status": 200, "final": r.url, "bytes": len(r.content)}
            last = f"http {r.status_code} {r.headers.get('content-type', '')}"
            if r.status_code in (404, 410, 403):
                break
        except requests.RequestException as exc:  # network hiccup: wait and retry
            last = type(exc).__name__
        time.sleep(2 * (attempt + 1))
    return {"url": url, "status": "failed", "error": last}


def cmd_fetch(extra: Path | None) -> None:
    urls = list(sitemap_urls())
    if extra:
        urls += [u.strip() for u in extra.read_text(encoding="utf-8").splitlines() if u.strip()]
    urls = list(dict.fromkeys(urls))
    todo = [u for u in urls if not cache_path(u).exists()]
    print(f"{len(urls)} urls, {len(todo)} to fetch", flush=True)
    session = requests.Session()
    session.headers.update({"User-Agent": UA, "Accept-Language": "de-CH,de;q=0.9"})
    log = (RAW / "fetch_log.jsonl").open("a", encoding="utf-8")
    done = failed = 0
    with ThreadPoolExecutor(WORKERS) as pool:
        for fut in as_completed([pool.submit(fetch_one, session, u) for u in todo]):
            res = fut.result()
            with _log_lock:
                log.write(json.dumps(res, ensure_ascii=False) + "\n")
                log.flush()
            done += 1
            failed += res["status"] == "failed"
            if done % 100 == 0:
                print(f"{done}/{len(todo)} fetched, {failed} failed", flush=True)
    print(f"finished: {done} fetched, {failed} failed", flush=True)


# ---------------------------------------------------------------- extraction

DROP_TAGS = ["script", "style", "noscript", "svg", "iframe", "picture", "img",
             "video", "audio", "button", "input", "select", "textarea", "template"]
DROP_CLASSES = ["breadcrumb-wrapper", "m-breadcrumb", "sr-only", "c-rating", "m-rating",
                "m-share", "c-share", "m-newsletter", "c-social-share", "m-calculator",
                "m-agency-typeahead", "agency-search-map", "skeleton-wrapper"]


def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("­", "").replace("​", "")).strip()


def complex_tables(main) -> None:
    """Turn the product comparison grids (divs, not <table>) into real tables.

    Each row has a label in a <button>, then per column an icon cell (tick or
    dash) and a text cell.
    """
    for block in main.find_all(class_="m-complex-table"):
        grid = block.find(class_="table-grid")
        if grid is None:
            continue
        cols = [clean_text(c.find(class_="text-wrapper").get_text(" ")) if c.find(class_="text-wrapper")
                else clean_text(c.get_text(" ")) for c in grid.find_all(class_="table-category")]
        n = max(len(cols), 1)
        rows = ["<tr><th>Leistung</th>" + "".join(f"<th>{c}</th>" for c in cols) + "</tr>"]
        for el in grid.find_all(class_=["table-service-block-title", "table-service-row"]):
            if "table-service-block-title" in el.get("class", []):
                rows.append(f"<tr><td><strong>{clean_text(el.get_text(' '))}</strong></td>" + "<td></td>" * n + "</tr>")
                continue
            label = el.find(class_="table-service-title")
            cells = el.find_all(class_="service-info")
            icons = [c for c in cells if "is-description" not in c.get("class", [])]
            texts = [clean_text(c.get_text(" ")) for c in cells if "is-description" in c.get("class", [])]
            marks = []
            for c in icons:
                svg = c.find("svg")
                cls = " ".join(svg.get("class", [])) if svg else ""
                marks.append("ja" if "checkmark" in cls else "nein" if "minus" in cls else "")
            if len(texts) == 1 and n > 1:
                texts = texts * n  # one text that applies to every column
            out = []
            for i in range(n):
                mark = marks[i] if i < len(marks) else ""
                text = texts[i] if i < len(texts) else ""
                out.append(f"{mark}: {text}" if mark and text else mark or text)
            rows.append(f"<tr><td>{clean_text(label.get_text(' ')) if label else ''}</td>"
                        + "".join(f"<td>{o}</td>" for o in out) + "</tr>")
        table = BeautifulSoup("<table>" + "".join(rows) + "</table>", "lxml").table
        grid.replace_with(table)


def to_markdown(main) -> str:
    complex_tables(main)
    # Accordion questions are buttons: keep their text, drop every other button.
    for btn in main.find_all("button"):
        cls = " ".join(btn.get("class", []))
        if "trigger" in cls or "toggle" in cls:
            btn.unwrap()
    # Agency pages list every advisor with name, direct phone and e-mail. The
    # knowledge base keeps the agency (address, phone, hours) and leaves the
    # people out: a bot has no reason to hand out employees' personal contacts.
    if main.find(class_="m-agency-detail"):
        for tag in main.find_all(class_="m-cards--persons"):
            tag.decompose()
    # The page header often carries a rotating promotion for the premium calculator.
    for stage in main.find_all(class_="m-stage-overview"):
        for promo in stage.find_all(class_="target-wrapper"):
            if promo.find("a", href=re.compile(r"calculator\.css\.ch")):
                promo.decompose()
    for tag in main.find_all(DROP_TAGS):
        tag.decompose()
    for cls in DROP_CLASSES:
        for tag in main.find_all(class_=cls):
            tag.decompose()
    for a in main.find_all("a", href=True):
        href = a["href"]
        if href.startswith(("#", "javascript:")):
            a.unwrap()
        else:
            a["href"] = urljoin(HOST, href)
    text = markdownify(str(main), heading_style="ATX", bullets="-", escape_asterisks=False,
                       escape_underscores=False)
    text = text.replace("­", "").replace("​", "").replace("\xa0", " ")
    lines = [ln.rstrip() for ln in text.splitlines()]
    out: list[str] = []
    for ln in lines:
        if not ln.strip() and out and not out[-1].strip():
            continue
        out.append(ln)
    return "\n".join(out).strip() + "\n"


def form_fields(main) -> list[str]:
    """Labels of the online form on a page (the fields are Vue components, so
    they would otherwise vanish). Feedback and premium-calculator forms are skipped."""
    out: list[str] = []
    for form in main.find_all(["simple-form", "vee-form"]):
        if form.find_parent(["feedback-form"]) or form.find_parent(class_=["m-calculator", "c-calculator"]):
            continue
        for el in form.find_all(True):
            if not el.name.startswith("input-") or not el.get("label"):
                continue
            label = clean_text(BeautifulSoup(el["label"], "lxml").get_text(" "))
            options = el.get(":options") or el.get("options") or ""
            try:
                opts = [clean_text(str(o.get("label", ""))) for o in json.loads(options)] if options else []
            except (json.JSONDecodeError, AttributeError, TypeError):
                opts = []
            opts = [o for o in opts if o]
            entry = f"{label} ({' / '.join(opts[:12])})" if opts and len(opts) <= 12 else label
            if label and entry not in out:
                out.append(entry)
    return out


def yaml_value(value) -> str:
    return json.dumps(value, ensure_ascii=False)


def extract_one(gz: Path, lastmods: dict[str, str]) -> dict | None:
    rel = gz.relative_to(HTML).as_posix()[:-3]  # de/privatkunden/....html
    url = f"{HOST}/{rel}"
    soup = BeautifulSoup(gzip.open(gz, "rb").read(), "lxml")
    main = soup.find("main")
    if main is None:
        return None
    lang = rel.split("/")[0]
    title_tag = soup.find("title")
    h1 = main.find("h1")
    title = clean_text(h1.get_text(" ")) if h1 else clean_text(title_tag.get_text()) if title_tag else rel
    desc = soup.find("meta", attrs={"name": "description"})
    crumbs: list[str] = []
    faq: list[dict] = []
    for js in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(js.string or "")
        except (json.JSONDecodeError, TypeError):
            continue
        for node in data if isinstance(data, list) else [data]:
            if not isinstance(node, dict):
                continue
            if node.get("@type") == "BreadcrumbList":
                crumbs = [clean_text(i["item"]["name"]) for i in node.get("itemListElement", [])
                          if isinstance(i.get("item"), dict) and i["item"].get("name")]
            if node.get("@type") == "FAQPage":
                for q in node.get("mainEntity", []):
                    ans = (q.get("acceptedAnswer") or {}).get("text", "")
                    faq.append({"q": clean_text(q.get("name", "")),
                                "a": clean_text(BeautifulSoup(ans, "lxml").get_text(" "))})
    alternates = {l.get("hreflang"): l.get("href") for l in soup.find_all("link", rel="alternate")
                  if l.get("hreflang") in LANGS}
    links = sorted({urljoin(HOST, a["href"]).split("#")[0] for a in soup.find_all("a", href=True)})
    pdfs = sorted({u for u in links if u.lower().split("?")[0].endswith(".pdf")})
    main_pdfs = sorted({urljoin(HOST, a["href"]).split("#")[0] for a in main.find_all("a", href=True)
                        if a["href"].lower().split("?")[0].split("#")[0].endswith(".pdf")})
    fields = form_fields(main)
    body = to_markdown(main)
    if fields:
        head = {"de": "Formularfelder auf dieser Seite", "fr": "Champs du formulaire sur cette page",
                "it": "Campi del modulo su questa pagina", "en": "Form fields on this page"}.get(lang, "Form fields")
        body += f"\n## {head}\n\n" + "\n".join(f"- {f}" for f in fields) + "\n"
    words = len(body.split())
    parts = rel[:-5].split("/")  # drop .html
    section = "/".join(parts[1:3]) if len(parts) > 2 else "/".join(parts[1:]) or "home"
    meta = {
        "url": url,
        "title": title,
        "lang": lang,
        "section": section,
        "breadcrumb": crumbs,
        "description": clean_text(desc["content"]) if desc and desc.get("content") else "",
        "lastmod": lastmods.get(url, ""),
        "retrieved": date.today().isoformat(),
        "alternates": alternates,
        "pdfs": main_pdfs,
        "words": words,
    }
    out = PAGES / (rel[:-5] + ".md")
    out.parent.mkdir(parents=True, exist_ok=True)
    front = "\n".join(f"{k}: {yaml_value(v)}" for k, v in meta.items())
    extra = ""
    if faq:
        extra = "\n## FAQ (structured data of the page)\n\n" + "\n\n".join(
            f"**{f['q']}**\n\n{f['a']}" for f in faq) + "\n"
    content = f"---\n{front}\n---\n\n{body}{extra}"
    # Leave unchanged files alone, so a re-run doesn't disturb anyone reading them.
    if not out.exists() or out.read_text(encoding="utf-8") != content:
        out.write_text(content, encoding="utf-8")
    meta["file"] = out.relative_to(ROOT).as_posix()
    meta["in_sitemap"] = url in lastmods
    meta["all_pdfs"] = pdfs
    meta["links"] = [u for u in links if u.startswith(HOST)]
    meta["faq_count"] = len(faq)
    return meta


def cmd_extract() -> None:
    lastmods = sitemap_urls()
    files = sorted(HTML.rglob("*.html.gz"))
    print(f"{len(files)} cached pages", flush=True)
    manifest, pdfs, links = [], {}, set()
    for i, gz in enumerate(files, 1):
        try:
            meta = extract_one(gz, lastmods)
        except Exception as exc:  # one broken page must not stop the run
            print(f"error {gz}: {exc!r}", flush=True)
            continue
        if meta is None:
            continue
        for p in meta.pop("all_pdfs"):
            pdfs.setdefault(p, []).append(meta["url"])
        links.update(meta.pop("links"))
        manifest.append(meta)
        if i % 500 == 0:
            print(f"{i}/{len(files)}", flush=True)
    with (ROOT / "manifest.jsonl").open("w", encoding="utf-8") as fh:
        for m in manifest:
            fh.write(json.dumps(m, ensure_ascii=False) + "\n")
    (RAW / "pdf_links.json").write_text(json.dumps(pdfs, ensure_ascii=False, indent=1), encoding="utf-8")
    known = {m["url"] for m in manifest}
    new = sorted(u for u in links if u not in known and re.match(
        rf"{HOST}/(de|fr|it|en)/[^?]*\.html$", u))
    (RAW / "discovered_links.txt").write_text("\n".join(new), encoding="utf-8")
    print(f"{len(manifest)} pages written, {len(pdfs)} pdf links, {len(new)} html links not yet fetched")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "fetch":
        extra = Path(sys.argv[sys.argv.index("--extra") + 1]) if "--extra" in sys.argv else None
        cmd_fetch(extra)
    elif command == "extract":
        cmd_extract()
    else:
        print(__doc__)
