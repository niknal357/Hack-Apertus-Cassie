"""Cut the German topic digests into small cards that can be fed to Apertus one by one.

A digest (css-website-knowledge/topics/NN_*.md) has these parts: Kurzüberblick, Fakten (bullets and
tables under ### headings), Typische Kundenfragen (**F:** / A:), Abläufe, Hinweise für den Bot,
Widersprüche, Quellenverzeichnis. Each part becomes cards of its own kind:

    overview  the topic's summary (used to describe the topic when routing)
    fact      one bullet, one paragraph, one small table, or one row of a large table
    term      one glossary row (German term, short explanation, the term in fr / it / en)
    qa        one customer question with its checked answer
    process   one step-by-step entry from "Abläufe und nächste Schritte"
    guard     a note for the bot (never spoken; rules such as "do not repeat this recommendation")
    conflict  a contradiction between CSS sources

    python cards.py --kb <css-website-knowledge> --out cards.jsonl
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
SOURCE_ONLY = re.compile(r"\(\s*(?:\[[^\]]+\]\(https?://[^)\s]+\)\s*[,;]?\s*)+\)")
NUMBER = re.compile(r"CHF\s?[\d'’]+(?:\.\d+)?|\d+(?:[.,]\d+)?\s?%|\d+\s?(?:Tage?n?|Monate?n?|Jahre?n?)\b")
BULLET = re.compile(r"^(?:[-*]|\d+\.)\s+")
REF_LINK = re.compile(r"\[([^\]]+)\]\[([^\]]+)\]")            # [label][key], defined as "[key]: url" elsewhere
REF_DEF = re.compile(r"^\[([^\]]+)\]:\s*(https?://\S+)")
BARE_URL = re.compile(r"(?<![(\[`])https?://[^\s)|,;`]+")

SECTION_KIND = [("kurzüberblick", "overview"), ("fakten", "fact"), ("typische kundenfragen", "qa"),
                ("abläufe", "process"), ("hinweise für den bot", "guard"), ("widersprüche", "conflict"),
                ("achtung: abweichende", "conflict"), ("quellenverzeichnis", None), ("nicht gelesen", None)]

# words that tell which customers a card talks about (signals only, not a filter by themselves)
MENTIONS = {
    "model:standard": r"standard-?modell|obligatorische krankenpflegeversicherung",
    "model:hausarzt": r"hausarzt-?modell|hausarztversicherung|\bprofit\b",
    "model:hmo": r"\bhmo\b|gesundheitspraxis",
    "model:telmed": r"telmed|callmed",
    "model:multimed": r"multimed",
    "age:child": r"\bkind(?:er|ern|es|s)?\b|minderjährig|bis (?:zum vollendeten )?18",
    "age:young": r"junge erwachsene|in ausbildung|19 bis 25|bis 25",
    "product:myflex": r"myflex",
    "product:livo": r"\blivo\b",
}


def section_kind(heading: str):
    h = re.sub(r"^\d+\.\s*", "", heading).lower()
    for key, kind in SECTION_KIND:
        if h.startswith(key):
            return kind
    return "fact"          # digests 13 and 14 use their own section names


def clean(text: str):
    """Text for the model (no URLs, no Markdown marks) and the sources that were in it."""
    sources = [{"label": l, "url": u} for l, u in LINK.findall(text)]
    seen = {s["url"] for s in sources}
    sources += [{"label": "", "url": u.rstrip(".")} for u in BARE_URL.findall(LINK.sub("", text))
                if u.rstrip(".") not in seen]
    text = SOURCE_ONLY.sub("", text)
    text = LINK.sub(r"\1", text)
    text = re.sub(r"\*\*|`", "", text)
    text = re.sub(r"\s+([.,;:])", r"\1", re.sub(r"[ \t]+", " ", text))
    return text.strip(), sources


def table_rows(lines: list):
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lines]
    rows = [r for r in rows if not all(re.fullmatch(r":?-{2,}:?", c or "--") for c in r)]
    return (rows[0], rows[1:]) if rows else ([], [])


def blocks_of(lines: list):
    """Group the lines under one heading into blocks: ('item' | 'para' | 'table', [lines])."""
    out, cur, kind = [], [], None

    def flush():
        nonlocal cur, kind
        if cur:
            out.append((kind, cur))
        cur, kind = [], None

    for line in lines:
        if not line.strip():
            if kind != "item":          # a blank line inside a list does not end the list entry
                flush()
            continue
        if line.lstrip().startswith("|"):
            if kind != "table":
                flush()
                kind = "table"
            cur.append(line)
        elif BULLET.match(line):         # a new top-level list entry
            flush()
            kind = "item"
            cur.append(BULLET.sub("", line))
        elif kind == "item" and line[:1] in " \t":     # nested bullet or continuation
            cur.append(line.strip())
        else:
            if kind != "para":
                flush()
                kind = "para"
            cur.append(line.strip())
    flush()
    return out


def cards_of(path: Path):
    num = path.name[:2]
    lines = path.read_text(encoding="utf-8").splitlines()
    # digest 06 writes its sources as [label][key] with the URLs listed at the end: make them inline links
    refs = {m.group(1).lower(): m.group(2) for m in map(REF_DEF.match, lines) if m}
    if refs:
        lines = [REF_LINK.sub(lambda m: f"[{m.group(1)}]({refs[m.group(2).lower()]})"
                              if m.group(2).lower() in refs else m.group(0), l)
                 for l in lines if not REF_DEF.match(l)]
    title = next((l[2:].strip() for l in lines if l.startswith("# ")), path.stem)
    cards, counter = [], Counter()
    last = {"section": None, "sources": []}      # the source named last in this section ("ebd." means this one)

    def add(kind, section, text, extra=None):
        text, sources = clean(text)
        if last["section"] != section:
            last.update(section=section, sources=[])
        inherited = False
        if sources:
            last["sources"] = sources
        elif last["sources"]:
            sources, inherited = last["sources"], True
        if len(text.split()) < 3:
            return
        extra = {**(extra or {}), **({"source_inherited": True} if inherited else {})}
        counter[kind] += 1
        low = text.lower()
        card = {"id": f"{num}-{kind[0]}{counter[kind]:03d}", "topic": path.stem, "topic_title": title,
                "section": section, "kind": kind, "text": text, "words": len(text.split()),
                "numbers": NUMBER.findall(text), "sources": sources,
                "mentions": [k for k, pat in MENTIONS.items() if re.search(pat, low)]}
        card.update(extra or {})
        cards.append(card)

    # split into (h2, h3, lines)
    parts, h2, h3, buf = [], "", "", []
    for line in lines:
        if line.startswith("## "):
            parts.append((h2, h3, buf))
            h2, h3, buf = line[3:].strip(), "", []
        elif line.startswith("### ") or line.startswith("#### "):
            parts.append((h2, h3, buf))
            sub = line.lstrip("#").strip()
            h3 = sub if line.startswith("### ") else f"{h3.split(' › ')[0]} › {sub}"
            buf = []
        else:
            buf.append(line)
    parts.append((h2, h3, buf))

    for h2, h3, buf in parts:
        if not h2:
            continue
        kind = section_kind(h2)
        if kind is None:
            continue
        section = h3 or re.sub(r"^\d+\.\s*", "", h2)

        if kind == "qa":
            q, a = None, []
            for line in buf + ["**F: end**"]:
                m = re.match(r"\*\*F:\s*(.+?)\*\*\s*$", line.strip())
                if m:
                    if q and a:
                        qq, _ = clean(q)
                        add("qa", section, " ".join(a), {"question": qq})
                    q, a = m.group(1), []
                elif q and line.strip():
                    a.append(re.sub(r"^A:\s*", "", line.strip()))
            continue

        if kind == "overview":
            add("overview", section, " ".join(l.strip() for l in buf if l.strip()))
            continue

        lead = ""
        for bkind, blines in blocks_of(buf):
            if bkind == "table":
                header, rows = table_rows(blines)
                glossary = "Deutsch" in header and "Kurzerklärung" in header
                rendered = []
                for r in rows:
                    cells = dict(zip(header, r))
                    if glossary:
                        add("term", section, f"{cells.get('Deutsch', '')}: {cells.get('Kurzerklärung', '')} "
                            f"({cells.get('Quelle', '')})",
                            {"term": clean(cells.get("Deutsch", ""))[0],
                             "fr": cells.get("Français", ""), "it": cells.get("Italiano", ""),
                             "en": cells.get("English", "")})
                    else:
                        rendered.append("; ".join(f"{h}: {c}" if h else c for h, c in cells.items() if c))
                if rendered and len(rows) <= 8:
                    add(kind, section, (lead + "\n" if lead else "") + "\n".join(rendered))
                else:
                    for line in rendered:
                        add(kind, section, (lead + " " if lead else "") + line)
                lead = ""
            else:
                text = " ".join(blines)
                plain = clean(text)[0]
                # a short line ending in a colon introduces the table or list that follows
                if bkind == "para" and plain.endswith(":") and len(plain.split()) < 40:
                    lead = text
                    continue
                if bkind == "para" and plain.lower().startswith(("quelle:", "quellen:")):
                    add(kind, section, text + " – –")      # only remembers the sources for what follows
                    cards.pop()
                    counter[kind] -= 1
                    continue
                add(kind, section, (lead + " " if lead and bkind == "item" else "") + text)
                if bkind == "para":
                    lead = ""
    return cards


def build(kb_dir: str | Path):
    cards = []
    for path in sorted((Path(kb_dir) / "topics").glob("[0-9][0-9]_*.md")):
        cards.extend(cards_of(path))
    return cards


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kb", required=True)
    ap.add_argument("--out", default="cards.jsonl")
    args = ap.parse_args()
    cards = build(args.kb)
    with open(args.out, "w", encoding="utf-8") as f:
        for c in cards:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    by_topic = Counter((c["topic"][:2], c["kind"]) for c in cards)
    kinds = ["overview", "fact", "term", "qa", "process", "guard", "conflict"]
    print(f"{len(cards)} cards -> {args.out}")
    print("topic " + " ".join(f"{k:>8}" for k in kinds))
    for t in sorted({c["topic"][:2] for c in cards}):
        print(f"{t:<5} " + " ".join(f"{by_topic.get((t, k), 0):>8}" for k in kinds))
    words = sorted(c["words"] for c in cards if c["kind"] in ("fact", "qa", "process"))
    if words:
        print(f"words per card (fact, qa, process): median {words[len(words) // 2]}, "
              f"90th percentile {words[int(len(words) * .9)]}, largest {words[-1]}")
    spoken = [c for c in cards if c["kind"] in ("fact", "qa", "process")]
    print(f"of {len(spoken)} fact, qa and process cards: {sum(1 for c in spoken if c.get('source_inherited'))} "
          f"take their source from the line before, {sum(1 for c in spoken if not c['sources'])} have none")


if __name__ == "__main__":
    main()
