"""Check knowledge/cards/cards.json. Exits 1 on any problem.

    python knowledge/cards/validate.py            # offline checks (sources saved under sources/ or in the repo)
    python knowledge/cards/validate.py --online   # also check that every source URL answers (HTTP < 400)

Checks: schema, unique ids, one owner per fact, every quote found word for word in its source file (quotes from
css.ch pages only when the local crawl is there: it is not in the repository, see knowledge/css-website/README.md),
every number in
the model-visible text explained (CHF amount listed in `amounts`, or listed in `other_numbers`, or a percentage, date,
year or phone number), every listed amount backed by a quote of the card or recomputed from `derived`, the same amount
key has the same value on every card whose validity overlaps, fixed texts identical to legal-rules.md, length limits,
every boundary/scope/contact card names a next step, no recommendation wording, no near-duplicate cards, the pinned
set within its word budget. Standard library only.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
import urllib.request
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
LEGAL_RULES = ROOT.parent / "docs" / "hackathon" / "partners" / "css" / "legal-rules.md"
CRAWL = re.compile(r"css-website/(pages|pdfs)/")  # source files of the local css.ch crawl, not in the repository

KINDS = {"rule", "reply", "boundary", "scope", "contact", "example"}
REQUIRED = ["id", "kind", "pinned", "title", "text", "limits", "owns", "amounts", "valid", "sources", "fixed",
            "asks", "aliases", "checked"]
MAX_TEXT_WORDS = {"default": 75, "scope": 95, "reply": 95, "boundary": 75}
MAX_LIMITS_WORDS = 30
PINNED_WORD_BUDGET = 450          # model-visible words of all pinned cards (≈ 700 Apertus tokens)
NEXT_STEP = re.compile(r"CSS|myCSS|priminfo|0844|058 277|144|Ärztin|Arzt|Kanton", re.I)
ADVICE = re.compile(
    r"\b(empfehle|empfehlen wir|wir empfehlen|ich rate|lohnt sich|am günstigsten)\b(?!\s+(keine|nicht|ihnen keine))"
    r"|w[äa]hlen sie (die|eine) (franchise|höhere|tiefere)|sie sollten .{0,30}(franchise|modell|versicherer)", re.I)
MONTHS = "Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember"
NUM = re.compile(r"(?<![\w.'’])\d{1,3}(?:[ '’]\d{3})+(?!\d)|(?<![\w.'’])\d+(?:[.,]\d+)?(?![\d])")


def norm_ws(s: str) -> str:
    s = unicodedata.normalize("NFC", s).replace("\xa0", " ").replace("­", "")
    return re.sub(r"\s+", " ", s).strip()


def to_int(tok: str) -> int | None:
    t = re.sub(r"[ '’]", "", tok)
    if re.fullmatch(r"\d+", t):
        return int(t)
    m = re.fullmatch(r"(\d+)[.,]00", t)
    return int(m.group(1)) if m else None


def numbers_in(text: str) -> list[int]:
    """Numbers in model-visible text that need explaining: not percentages, dates, years, times or phone numbers."""
    t = norm_ws(text)
    t = re.sub(r"(\+41|plus 41)?[ ]?0?\d{2,3} \d{3} \d{2,3}( \d{2})?", " ", t)            # phone numbers
    t = re.sub(rf"\b\d{{1,2}}\. ({MONTHS})( \d{{4}})?", " ", t)                              # dates
    t = re.sub(r"\b\d+(?:[.,]\d+)? ?(Prozent|%)", " ", t)                                    # percentages
    t = re.sub(r"\b\d+ (statt|oder) \d+ Prozent", " ", t)
    t = re.sub(r"\b(19[5-9]\d|20[1-3]\d)\b", " ", t)                                        # years
    return [n for n in (to_int(m.group(0)) for m in NUM.finditer(t)) if n is not None]


def quote_numbers(q: str) -> set[int]:
    return {n for n in (to_int(m.group(0)) for m in NUM.finditer(norm_ws(q))) if n is not None}


def load_source(spec: str) -> str | None:
    path, _, field = spec.partition("#")
    f = (HERE / path).resolve()
    if not f.exists():
        return None
    text = f.read_text(encoding="utf-8")
    if field:
        cid, _, key = field.partition(".")
        data = json.loads(text)
        hit = next((c for c in data.get("cards", []) if c.get("id") == cid), None)
        return None if hit is None else str(hit.get(key or "text", ""))
    return text


def safe_eval(expr: str) -> int | None:
    if not re.fullmatch(r"[\d +\-*/()]+", expr):
        return None
    try:
        return int(eval(expr, {"__builtins__": {}}))  # noqa: S307 - digits and + - * / ( ) only
    except Exception:  # noqa: BLE001
        return None


def overlaps(a: dict, b: dict) -> bool:
    lo = max(a.get("from") or "0000", b.get("from") or "0000")
    hi = min(a.get("to") or "9999", b.get("to") or "9999")
    return lo <= hi


def words(s: str) -> int:
    return len(s.split())


def main() -> int:
    online = "--online" in sys.argv
    data = json.loads((HERE / "cards.json").read_text(encoding="utf-8"))
    cards = data["cards"]
    errs: list[str] = []
    legal = norm_ws(LEGAL_RULES.read_text(encoding="utf-8"))

    ids = [c.get("id") for c in cards]
    for i in {x for x in ids if ids.count(x) > 1}:
        errs.append(f"duplicate id {i}")
    owners: dict[str, str] = {}
    amount_keys: dict[str, list[tuple[str, int, dict]]] = {}
    no_crawl = 0
    has_crawl = next((ROOT / "knowledge" / "css-website" / "pages").rglob("*.md"), None) is not None

    for c in cards:
        cid = c.get("id", "?")
        for k in REQUIRED:
            if k not in c:
                errs.append(f"{cid}: missing key {k}")
        if errs and errs[-1].startswith(f"{cid}: missing"):
            continue
        if c["kind"] not in KINDS:
            errs.append(f"{cid}: unknown kind {c['kind']}")
        # one owner per fact
        for o in c["owns"]:
            if o in owners:
                errs.append(f"{cid}: fact '{o}' already owned by {owners[o]}")
            owners[o] = cid
        if not c["owns"]:
            errs.append(f"{cid}: owns nothing")
        # lengths
        limit = MAX_TEXT_WORDS.get(c["kind"], MAX_TEXT_WORDS["default"])
        if words(c["text"]) > limit:
            errs.append(f"{cid}: text has {words(c['text'])} words (max {limit})")
        if words(c["text"]) < 8:
            errs.append(f"{cid}: text too short")
        if words(c["limits"]) > MAX_LIMITS_WORDS:
            errs.append(f"{cid}: limits has {words(c['limits'])} words (max {MAX_LIMITS_WORDS})")
        if len(c["title"]) > 90:
            errs.append(f"{cid}: title longer than 90 characters")
        # validity
        v = c["valid"]
        if v.get("basis") not in ("treatment_date", "today"):
            errs.append(f"{cid}: valid.basis must be treatment_date or today")
        if v.get("from") and v.get("to") and v["from"] > v["to"]:
            errs.append(f"{cid}: valid.from after valid.to")
        for d in (v.get("from"), v.get("to"), c["checked"]):
            if d:
                try:
                    date.fromisoformat(d)
                except ValueError:
                    errs.append(f"{cid}: bad date {d}")
        # sources and quotes
        if not c["sources"]:
            errs.append(f"{cid}: no source")
        quoted: set[int] = set()
        for s in c["sources"]:
            for k in ("file", "url", "label", "quote"):
                if not s.get(k):
                    errs.append(f"{cid}: source without {k}")
            src = load_source(s.get("file", ""))
            if src is None and CRAWL.search(s.get("file", "")) and not has_crawl:
                no_crawl += 1  # the quote's numbers still back the amounts; its wording is checked with the crawl
                quoted |= quote_numbers(s["quote"])
                continue
            if src is None:
                errs.append(f"{cid}: source file not found: {s.get('file')}")
                continue
            if norm_ws(s["quote"]) not in norm_ws(src):
                errs.append(f"{cid}: quote not found in {s['file']}: «{s['quote'][:70]}…»")
            quoted |= quote_numbers(s["quote"])
        # numbers: every number in the visible text is explained; every amount is quoted or derived
        listed = {a["chf"] for a in c["amounts"]}
        other = set(c.get("other_numbers", []))
        for n in numbers_in(c["title"] + " . " + c["text"] + " . " + c["limits"]):
            if n not in listed and n not in other:
                errs.append(f"{cid}: number {n} in text is neither in amounts nor in other_numbers")
        visible = norm_ws(c["title"] + " " + c["text"] + " " + c["limits"])
        for a in c["amounts"]:
            if not isinstance(a.get("chf"), int) or not a.get("what"):
                errs.append(f"{cid}: amount needs integer chf and what")
                continue
            if a["chf"] not in numbers_in(visible):
                errs.append(f"{cid}: amount {a['chf']} ({a['what']}) not in the visible text")
            if "derived" in a:
                if safe_eval(a["derived"]) != a["chf"]:
                    errs.append(f"{cid}: amount {a['chf']} != derived {a['derived']}")
            elif a["chf"] not in quoted:
                errs.append(f"{cid}: amount {a['chf']} ({a['what']}) not found in any quote of the card")
            if not a["what"].startswith("example"):
                amount_keys.setdefault(a["what"], []).append((cid, a["chf"], v))
        # fixed texts
        if c["fixed"] and norm_ws(c["text"]) not in legal:
            errs.append(f"{cid}: fixed text differs from docs/hackathon/partners/css/legal-rules.md")
        # next step
        if c["kind"] in ("boundary", "scope", "contact"):
            tos = (c.get("handover") or {}).get("to") or []
            if not tos and not NEXT_STEP.search(c["text"]):
                errs.append(f"{cid}: {c['kind']} card names no next step")
            if not NEXT_STEP.search(c["text"] + " " + " ".join(tos)):
                errs.append(f"{cid}: next step not recognisable (CSS, myCSS, priminfo, phone, doctor, canton)")
        # no recommendation wording
        for field in ("title", "text", "limits"):
            m = ADVICE.search(c[field])
            if m:
                errs.append(f"{cid}: recommendation wording in {field}: «{m.group(0)}»")
        # retrieval phrases
        if c.get("search", True):
            if len(c["asks"]) < 5 or len(c["aliases"]) < 3:
                errs.append(f"{cid}: needs at least 5 asks and 3 aliases")
            for a in c["asks"]:
                if c["id"] != "reply-which-deductible" and ADVICE.search(a):
                    errs.append(f"{cid}: recommendation wording in asks: «{a}»")
            # a gated card must still be reachable by its own questions
            gate = c.get("only_if")
            if gate is not None:
                if not (isinstance(gate, list) and gate and all(isinstance(w, str) and w == w.lower() for w in gate)):
                    errs.append(f"{cid}: only_if must be a non-empty list of lower-case words")
                else:
                    blocked = [a for a in c["asks"] if not any(w in a.lower() for w in gate)]
                    if blocked:
                        errs.append(f"{cid}: only_if blocks its own asks: {blocked[:3]}")

    # same amount key, same value, where validity overlaps
    for what, rows in amount_keys.items():
        for i, (c1, v1, p1) in enumerate(rows):
            for c2, v2, p2 in rows[i + 1:]:
                if c1 != c2 and v1 != v2 and overlaps(p1, p2):
                    errs.append(f"contradiction: {what} = {v1} on {c1} but {v2} on {c2}")

    # near-duplicate cards (word-set overlap of the visible text)
    def wset(c):
        return {w for w in re.findall(r"\w+", c["text"].lower()) if len(w) > 3}
    for i, a in enumerate(cards):
        for b in cards[i + 1:]:
            sa, sb = wset(a), wset(b)
            if a["kind"] == b["kind"] == "example":
                continue  # worked examples share their wording on purpose; their facts are owned separately
            if sa and sb and len(sa & sb) / min(len(sa), len(sb)) > 0.7:
                errs.append(f"near-duplicate: {a['id']} and {b['id']}")

    pinned_words = sum(words(c["title"]) + words(c["text"]) + words(c["limits"]) for c in cards if c.get("pinned"))
    if pinned_words > PINNED_WORD_BUDGET:
        errs.append(f"pinned cards have {pinned_words} visible words (budget {PINNED_WORD_BUDGET})")

    if online:
        # Links into this (private) repository cannot be fetched anonymously; their local file is the evidence.
        own = "github.com/justmycode37/Hack-Apertus-CSS-Voice-Bot/"
        urls = {s["url"] for c in cards for s in c["sources"] if s["url"].startswith("http")}
        skipped = sorted(u for u in urls if own in u)
        if skipped:
            print(f"--online: skipped {len(skipped)} link(s) into this private repo (local file checked instead)")
        for u in sorted(urls - set(skipped)):
            try:
                req = urllib.request.Request(u, method="GET", headers={"User-Agent": "Mozilla/5.0 (card link check)"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    if r.status >= 400:
                        errs.append(f"dead link {u}: HTTP {r.status}")
            except Exception as e:  # noqa: BLE001
                errs.append(f"dead link {u}: {e}")

    kinds: dict[str, int] = {}
    for c in cards:
        kinds[c["kind"]] = kinds.get(c["kind"], 0) + 1
    print(f"{len(cards)} cards ({', '.join(f'{k} {n}' for k, n in sorted(kinds.items()))}), "
          f"{sum(1 for c in cards if c.get('pinned'))} pinned, {pinned_words} pinned words, "
          f"{sum(len(c['sources']) for c in cards)} quotes")
    if no_crawl:
        print(f"{no_crawl} quote(s) from css.ch not checked word for word: no local crawl in knowledge/css-website/pages "
              "(to build one, see knowledge/css-website/README.md)")
    for e in errs:
        print("FAIL", e)
    print("OK" if not errs else f"{len(errs)} problem(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
