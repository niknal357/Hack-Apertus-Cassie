"""Build the generated lists in reference/ from the crawl (no model involved).

    python build_reference.py

Writes: agenturen.md, seitenverzeichnis-de.md, gesundheitsmagazin-index.md,
sprachversionen.md, aktualitaet.md, pdf-verzeichnis.md, externe-links.md
"""
from __future__ import annotations

import collections
import gzip
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / "reference"
HTML = ROOT / "_raw" / "html"
STAND = "Stand: css.ch, abgerufen am 4.12.2026. Automatisch aus dem Crawl erzeugt, nicht von Hand geprüft."


def manifest() -> list[dict]:
    return [json.loads(l) for l in (ROOT / "manifest.jsonl").open(encoding="utf-8")]


def cell(text: str) -> str:
    return re.sub(r"\s+", " ", str(text)).replace("|", "\\|").strip()


def front_matter(path: Path) -> dict:
    head = path.read_text(encoding="utf-8").split("\n---\n", 1)[0].splitlines()[1:]
    out = {}
    for ln in head:
        if ": " in ln:
            key, val = ln.split(": ", 1)
            try:
                out[key] = json.loads(val)
            except json.JSONDecodeError:
                out[key] = val
    return out


def agenturen() -> None:
    rows, empty = [], []
    for gz in sorted((HTML / "de/privatkunden/schnell-erledigt/agenturen").glob("*.html.gz")):
        soup = BeautifulSoup(gzip.open(gz, "rb").read(), "lxml")
        url = f"https://www.css.ch/de/privatkunden/schnell-erledigt/agenturen/{gz.name[:-3]}"
        box = soup.find(class_="c-agency-detail")
        if box is None:
            h1 = soup.find("h1")
            empty.append((h1.get_text(" ", strip=True) if h1 else gz.name, url))
            continue

        def part(cls: str) -> str:
            el = box.find(class_=cls)
            return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip(" ,") if el else ""

        rows.append({
            "name": part("c-agency-detail__title"),
            "adresse": part("c-agency-detail__address"),
            "telefon": part("c-agency-detail__phone"),
            "zeiten": part("c-agency-detail__opening-hours"),
            "url": url,
        })
    lines = ["# CSS-Agenturen", "", f"> {STAND}", "",
             f"{len(rows)} Agenturen mit Adresse, Telefon und Öffnungszeiten, so wie sie auf den "
             "Agenturseiten stehen. Die Namen und Direktnummern der einzelnen Beraterinnen und Berater "
             "sind bewusst nicht übernommen.", "",
             "Allgemeine Nummer des Kundenservice und weitere Kanäle: siehe "
             "`topics/07_selber-erledigen-mycss-kontakt.md`.", "",
             "| Agentur | Adresse | Telefon | Öffnungszeiten | Seite |", "|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {cell(r['name'])} | {cell(r['adresse'])} | {cell(r['telefon'])} | "
                     f"{cell(r['zeiten'])} | [Seite]({r['url']}) |")
    if empty:
        lines += ["", "## Agenturseiten ohne Angaben", "",
                  "Diese Seiten stehen in der Sitemap, zeigen aber «Keine Agentur gefunden» "
                  "(vermutlich geschlossene oder zusammengelegte Standorte):", ""]
        lines += [f"- [{cell(n)}]({u})" for n, u in empty]
    (REF / "agenturen.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (REF / "agenturen.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"agenturen: {len(rows)} with data, {len(empty)} empty")


def seitenverzeichnis(rows: list[dict]) -> None:
    de = sorted((r for r in rows if r["lang"] == "de"), key=lambda r: r["file"])
    groups: dict[str, list[dict]] = collections.defaultdict(list)
    for r in de:
        parts = r["file"].split("/")[2:]  # after pages/de
        if "meine-gesundheit" in parts and not ({"beratung", "gesundheit-foerdern"} & set(parts)) and len(parts) > 3:
            continue  # magazine articles have their own index
        key = "/".join(parts[:3]) if parts[0] == "privatkunden" and len(parts) > 3 else "/".join(parts[:2])
        groups[key.removesuffix(".md")].append(r)
    lines = ["# Seitenverzeichnis (Deutsch)", "", f"> {STAND}", "",
             "Alle deutschen Seiten ausser den Magazin- und Lexikonartikeln von «Meine Gesundheit» "
             "(die stehen in `gesundheitsmagazin-index.md`). «Geändert» ist das Änderungsdatum aus der "
             "Sitemap von css.ch; leer heisst: Seite steht nicht in der Sitemap.", ""]
    for key in sorted(groups):
        items = groups[key]
        lines += [f"## {key}", "", f"{len(items)} Seiten, {sum(i['words'] for i in items):,} Wörter".replace(",", "'"), "",
                  "| Titel | Wörter | Geändert | Lokale Datei |", "|---|---|---|---|"]
        for i in items:
            lines.append(f"| [{cell(i['title'])}]({i['url']}) | {i['words']} | {i['lastmod']} | `{i['file']}` |")
        lines.append("")
    (REF / "seitenverzeichnis-de.md").write_text("\n".join(lines), encoding="utf-8")


def magazin(rows: list[dict]) -> None:
    de = [r for r in rows if r["lang"] == "de" and "/meine-gesundheit/" in r["file"]
          and "/beratung/" not in r["file"] and "/gesundheit-foerdern/" not in r["file"]]
    groups: dict[str, list[dict]] = collections.defaultdict(list)
    for r in de:
        parts = r["file"].split("/")[4:]
        groups["/".join(parts[:2]).removesuffix(".md") if len(parts) > 2 else parts[0].removesuffix(".md")].append(r)
    lines = ["# Gesundheitsmagazin und Gesundheitslexikon: Index", "", f"> {STAND}", "",
             f"{len(de)} deutsche Artikel aus «Meine Gesundheit» (Ernährung, Bewegung, Körper, Psyche, "
             "Familie, Lexikon der Krankheitsbilder, Hausmittel). Das ist medizinischer Ratgeberinhalt.",
             "",
             "**Für den Bot:** Er darf keinen medizinischen Rat geben. Diese Artikel sind deshalb kein "
             "Antwortmaterial. Sie taugen höchstens als Verweis («Dazu hat die CSS einen Artikel») "
             "zusammen mit dem Hinweis auf die medizinische Beratung der CSS.", ""]
    lines += ["| Bereich | Artikel | Wörter |", "|---|---|---|"]
    for key in sorted(groups):
        lines.append(f"| {key} | {len(groups[key])} | {sum(i['words'] for i in groups[key])} |")
    lines.append("")
    for key in sorted(groups):
        lines += [f"## {key}", ""]
        lines += [f"- [{cell(i['title'])}]({i['url']})" for i in sorted(groups[key], key=lambda i: i["title"])]
        lines.append("")
    (REF / "gesundheitsmagazin-index.md").write_text("\n".join(lines), encoding="utf-8")


def sprachversionen(rows: list[dict]) -> None:
    by_url = {r["url"]: r for r in rows}
    de = sorted((r for r in rows if r["lang"] == "de" and ("richtig-versichert" in r["file"] or "schnell-erledigt" in r["file"])
                 and "/agenturen/" not in r["file"]), key=lambda r: r["file"])
    lines = ["# Sprachversionen der Versicherungs- und Service-Seiten", "", f"> {STAND}", "",
             "Titel derselben Seite auf Deutsch, Französisch, Italienisch und Englisch, so wie css.ch sie "
             "über `hreflang` verknüpft. «–» heisst: keine Sprachversion verknüpft. Nützlich, um für eine "
             "französische oder italienische Antwort die passende Quelle zu finden.", "",
             "| Deutsch | Français | Italiano | English |", "|---|---|---|---|"]
    missing = collections.Counter()
    for r in de:
        cells = [f"[{cell(r['title'])}]({r['url']})"]
        for lang in ("fr", "it", "en"):
            alt = by_url.get(r["alternates"].get(lang, ""))
            if alt:
                cells.append(f"[{cell(alt['title'])}]({alt['url']})")
            else:
                cells.append("–")
                missing[lang] += 1
        lines.append("| " + " | ".join(cells) + " |")
    lines += ["", f"Ohne Gegenstück: Französisch {missing['fr']}, Italienisch {missing['it']}, Englisch {missing['en']} "
              f"von {len(de)} deutschen Seiten.", ""]
    (REF / "sprachversionen.md").write_text("\n".join(lines), encoding="utf-8")


def aktualitaet(rows: list[dict]) -> None:
    de = [r for r in rows if r["lang"] == "de" and ("richtig-versichert" in r["file"] or "schnell-erledigt" in r["file"])
          and "/agenturen/" not in r["file"] and r["lastmod"]]
    years = collections.Counter(r["lastmod"][:4] for r in de)
    old = sorted((r for r in de if r["lastmod"] < "2025-01-01"), key=lambda r: r["lastmod"])
    lines = ["# Aktualität der Versicherungs- und Service-Seiten", "", f"> {STAND}", "",
             "Letztes Änderungsdatum laut Sitemap von css.ch. Ein altes Datum heisst nicht, dass der Inhalt "
             "falsch ist, aber Beträge und Fristen auf diesen Seiten sollte man vor dem Verwenden prüfen.", "",
             "| Jahr der letzten Änderung | Seiten |", "|---|---|"]
    lines += [f"| {y} | {n} |" for y, n in sorted(years.items())]
    lines += ["", "## Seiten, die vor 2025 zuletzt geändert wurden", "", "| Geändert | Titel | Wörter |", "|---|---|---|"]
    lines += [f"| {r['lastmod']} | [{cell(r['title'])}]({r['url']}) | {r['words']} |" for r in old]
    (REF / "aktualitaet.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def pdf_verzeichnis() -> None:
    metas = []
    for md in sorted((ROOT / "pdfs").rglob("*.md")):
        meta = front_matter(md)
        meta["file"] = md.relative_to(ROOT).as_posix()
        metas.append(meta)
    (ROOT / "pdf_manifest.jsonl").write_text(
        "\n".join(json.dumps(m, ensure_ascii=False) for m in metas) + "\n", encoding="utf-8")
    lines = ["# PDF-Verzeichnis", "", f"> {STAND}", "",
             f"{len(metas)} PDFs von www.css.ch, auf die die gecrawlten Seiten verlinken, als Text in `pdfs/`. "
             "Darunter Produktblätter, Versicherungsbedingungen (AVB, ZB), Reglemente, Merkblätter und Formulare. "
             "PDFs mit sehr wenig Text sind Formulare oder Scans.", "",
             "| Sprache | PDFs | Seiten | Wörter |", "|---|---|---|---|"]
    by_lang = collections.defaultdict(list)
    for m in metas:
        by_lang[m.get("lang", "xx")].append(m)
    for lang in sorted(by_lang):
        ms = by_lang[lang]
        lines.append(f"| {lang} | {len(ms)} | {sum(m.get('pages', 0) for m in ms)} | {sum(m.get('words', 0) for m in ms)} |")
    lines.append("")
    for lang in sorted(by_lang):
        lines += [f"## {lang}", ""]
        cats = collections.defaultdict(list)
        for m in by_lang[lang]:
            cats[m.get("category", "")].append(m)
        for cat in sorted(cats):
            lines += [f"### {cat or '(ohne Ordner)'}", "", "| Titel | Seiten | Wörter | Lokale Datei |", "|---|---|---|---|"]
            for m in sorted(cats[cat], key=lambda m: m["file"]):
                name = Path(m["file"]).stem
                lines.append(f"| [{cell(m.get('title') or name)}]({m.get('url', '')}) | {m.get('pages', '')} | "
                             f"{m.get('words', '')} | `{m['file']}` |")
            lines.append("")
    (REF / "pdf-verzeichnis.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"pdf-verzeichnis: {len(metas)} pdfs")


def externe_links() -> None:
    hosts: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for md in (ROOT / "pages" / "de").rglob("*.md"):
        body = md.read_text(encoding="utf-8").split("\n---\n", 1)[-1]
        for url in re.findall(r"\]\((https?://[^)\s]+)\)", body):
            host = urlparse(url).netloc.lower()
            if host and host != "www.css.ch":
                hosts[host][url.split("?")[0]] += 1
    lines = ["# Externe Links auf den deutschen Seiten", "", f"> {STAND}", "",
             "Alle Domains ausserhalb von www.css.ch, auf die die deutschen Seiten im Inhaltsbereich verlinken, "
             "mit Anzahl Links und dem häufigsten Ziel. Zeigt, welche anderen CSS-Dienste und Partner es gibt.", "",
             "| Domain | Links | Häufigstes Ziel |", "|---|---|---|"]
    for host, urls in sorted(hosts.items(), key=lambda kv: -sum(kv[1].values())):
        top = urls.most_common(1)[0][0]
        lines.append(f"| {host} | {sum(urls.values())} | {top[:110]} |")
    (REF / "externe-links.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"externe-links: {len(hosts)} hosts")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    REF.mkdir(exist_ok=True)
    rows = manifest()
    agenturen()
    seitenverzeichnis(rows)
    magazin(rows)
    sprachversionen(rows)
    aktualitaet(rows)
    pdf_verzeichnis()
    externe_links()
    print("done")
