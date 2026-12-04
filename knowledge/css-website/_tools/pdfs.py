"""Download the PDFs that css.ch pages link to and turn them into Markdown.

    python pdfs.py fetch     # _raw/pdf_links.json -> _raw/pdf/**.pdf (resumable)
    python pdfs.py extract   # _raw/pdf -> pdfs/**.md + pdf_manifest.jsonl

Only PDFs hosted on www.css.ch are fetched. Text is read with PyMuPDF
(pymupdf4llm when it is installed, for tables), no OCR.
"""
from __future__ import annotations

import json
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path
from urllib.parse import unquote, urlparse

import requests

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "_raw"
PDF = RAW / "pdf"
OUT = ROOT / "pdfs"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
MAX_BYTES = 40 * 1024 * 1024


def local_path(url: str) -> Path:
    path = unquote(urlparse(url).path).lstrip("/")
    path = re.sub(r"^content/dam/css/", "", path)
    path = re.sub(r'[<>:"|?*]', "_", path)
    return PDF / path


def links() -> dict[str, list[str]]:
    data = json.loads((RAW / "pdf_links.json").read_text(encoding="utf-8"))
    return {u: v for u, v in data.items() if urlparse(u).netloc == "www.css.ch"}


def fetch_one(session: requests.Session, url: str) -> dict:
    target = local_path(url)
    if target.exists():
        return {"url": url, "status": "cached"}
    last = ""
    for attempt in range(3):
        try:
            r = session.get(url, timeout=90, stream=True)
            if r.status_code == 200:
                data = b""
                for chunk in r.iter_content(1 << 16):
                    data += chunk
                    if len(data) > MAX_BYTES:
                        return {"url": url, "status": "too_large"}
                if not data.startswith(b"%PDF"):
                    return {"url": url, "status": "not_pdf"}
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                time.sleep(0.2)
                return {"url": url, "status": 200, "bytes": len(data)}
            last = f"http {r.status_code}"
            if r.status_code in (403, 404, 410):
                break
        except requests.RequestException as exc:
            last = type(exc).__name__
        time.sleep(2 * (attempt + 1))
    return {"url": url, "status": "failed", "error": last}


def cmd_fetch() -> None:
    todo = [u for u in links() if not local_path(u).exists()]
    print(f"{len(todo)} pdfs to fetch", flush=True)
    session = requests.Session()
    session.headers.update({"User-Agent": UA})
    log = (RAW / "pdf_fetch_log.jsonl").open("a", encoding="utf-8")
    done = bad = 0
    with ThreadPoolExecutor(4) as pool:
        for fut in as_completed([pool.submit(fetch_one, session, u) for u in todo]):
            res = fut.result()
            log.write(json.dumps(res, ensure_ascii=False) + "\n")
            log.flush()
            done += 1
            bad += res["status"] != 200
            if done % 100 == 0:
                print(f"{done}/{len(todo)}, {bad} not saved", flush=True)
    print(f"finished: {done} tried, {bad} not saved", flush=True)


def extract_one(args: tuple[str, list[str]]) -> dict | None:
    url, linked_from = args
    src = local_path(url)
    if not src.exists():
        return None
    done = OUT / src.relative_to(PDF).with_suffix(".md")
    if done.exists():  # already converted in an earlier run: rebuild the manifest row
        head = done.read_text(encoding="utf-8").split(chr(10) + "---" + chr(10), 1)[0].splitlines()[1:]
        meta = {ln.split(": ", 1)[0]: json.loads(ln.split(": ", 1)[1]) for ln in head if ": " in ln}
        meta["linked_from"] = linked_from[:8]
        meta["file"] = done.relative_to(ROOT).as_posix()
        meta["bytes"] = src.stat().st_size
        return meta
    import pymupdf

    try:
        doc = pymupdf.open(src)
    except Exception as exc:
        return {"url": url, "error": repr(exc)}
    pages = doc.page_count
    text = ""
    try:
        import pymupdf4llm

        if pages <= 60:
            text = pymupdf4llm.to_markdown(doc, show_progress=False)
    except Exception:
        text = ""
    if not text.strip():
        text = "\n\n".join(f"<!-- page {i + 1} -->\n\n{p.get_text('text')}" for i, p in enumerate(doc))
    text = text.replace("­", "").replace("\xa0", " ")
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    rel = src.relative_to(PDF).with_suffix(".md")
    lang = rel.parts[0] if rel.parts[0] in ("de", "fr", "it", "en") else "xx"
    title = (doc.metadata or {}).get("title") or ""
    if not title.strip() or title.lower().endswith((".indd", ".docx", ".doc", ".pdf")):
        first = next((ln.strip("# *") for ln in text.splitlines() if len(ln.strip("# *")) > 5), "")
        title = first[:120] or src.stem
    meta = {
        "url": url,
        "title": re.sub(r"\s+", " ", title).strip(),
        "lang": lang,
        "type": "pdf",
        "category": "/".join(rel.parts[1:-1]),
        "pages": pages,
        "words": len(text.split()),
        "retrieved": date.today().isoformat(),
        "linked_from": linked_from[:8],
    }
    out = OUT / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    front = "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in meta.items())
    out.write_text(f"---\n{front}\n---\n\n{text}\n", encoding="utf-8")
    meta["file"] = out.relative_to(ROOT).as_posix()
    meta["bytes"] = src.stat().st_size
    return meta


def cmd_extract() -> None:
    items = list(links().items())
    rows = []
    with ProcessPoolExecutor(6) as pool:
        for i, res in enumerate(pool.map(extract_one, items, chunksize=4), 1):
            if res:
                rows.append(res)
            if i % 200 == 0:
                print(f"{i}/{len(items)}", flush=True)
    with (ROOT / "pdf_manifest.jsonl").open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    ok = [r for r in rows if "error" not in r]
    print(f"{len(ok)} pdfs written, {len(rows) - len(ok)} unreadable, "
          f"{sum(1 for r in ok if r['words'] < 30)} with almost no text (scans or forms)")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "fetch":
        cmd_fetch()
    elif command == "extract":
        cmd_extract()
    else:
        print(__doc__)
