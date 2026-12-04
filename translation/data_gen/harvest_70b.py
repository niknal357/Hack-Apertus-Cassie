"""Harvest real Apertus v1.5 70B voicebot answers as translator training sources.

Step 1: python harvest_70b.py ask      -> harvest/answers.jsonl (resumable, appends)
Step 2: python harvest_70b.py split    -> sources_70b.jsonl

Keys come from the nearest .env (INFOMANIAK_API_KEY, INFOMANIAK_PRODUCT_ID) or the
environment; they are never printed. Client-side limit: 38 requests/minute.
"""

from __future__ import annotations

import json
import os
import re
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.request
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
HARVEST = HERE / "harvest"
QUESTIONS = HARVEST / "questions.jsonl"
ANSWERS = HARVEST / "answers.jsonl"
OUT = HERE / "sources_70b.jsonl"
MODEL = "swiss-ai/Apertus-v1.5-70B"
RPM = 38

SYSTEM = (
    "Du bist der telefonische Voicebot der CSS Krankenversicherung in der Schweiz. "
    "Du sprichst die Anrufenden höflich mit Sie an und antwortest auf Hochdeutsch. "
    "Deine Antwort wird vorgelesen: Antworte kurz in gesprochener Sprache, mit 2 bis 5 Sätzen, "
    "ohne Markdown, ohne Aufzählungen und ohne Überschriften. "
    "Erkläre Berechnungen Schritt für Schritt in ganzen Sätzen. "
    "Gib keine persönlichen Empfehlungen, zum Beispiel welche Franchise oder welches Modell jemand wählen soll, "
    "sondern erkläre neutral die Faktoren. "
    "Du hast keinen Zugriff auf persönliche Daten, Verträge oder Abrechnungen. Nimm keine Versichertennummern "
    "oder Rechnungsdaten entgegen, sondern verweise freundlich auf das Kundenportal myCSS oder die persönliche Beratung. "
    "Wenn eine Frage unklar ist, stelle eine gezielte Rückfrage."
)


def load_env() -> None:
    for d in [Path.cwd(), *Path.cwd().parents, HERE, *HERE.parents,
              Path("/Users/benajaheger/Documents/museum of failures/Apertus")]:
        f = d / ".env"
        if f.exists():
            for line in f.read_text().splitlines():
                if "=" in line and not line.lstrip().startswith("#"):
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
            if os.environ.get("INFOMANIAK_API_KEY"):
                return


class Limiter:
    def __init__(self, rpm: int):
        self.rpm, self.t, self.lock = rpm, deque(), threading.Lock()

    def acquire(self) -> None:
        while True:
            with self.lock:
                now = time.monotonic()
                while self.t and now - self.t[0] >= 60:
                    self.t.popleft()
                if len(self.t) < self.rpm:
                    self.t.append(now)
                    return
                wait = 60 - (now - self.t[0]) + 0.05
            time.sleep(wait)


LIM = Limiter(RPM)


def chat(question: str, temperature: float) -> str:
    url = f"https://api.infomaniak.com/2/ai/{os.environ['INFOMANIAK_PRODUCT_ID']}/openai/v1/chat/completions"
    body = json.dumps({
        "model": MODEL, "temperature": temperature, "max_tokens": 400,
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}],
    }).encode()
    for attempt in range(5):
        LIM.acquire()
        req = urllib.request.Request(url, data=body, headers={
            "Authorization": f"Bearer {os.environ['INFOMANIAK_API_KEY']}",
            "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            print(f"  HTTP {e.code} (attempt {attempt + 1})", file=sys.stderr)
            time.sleep(15 * (attempt + 1) if e.code == 429 else 5)
        except Exception as e:  # noqa: BLE001
            print(f"  {type(e).__name__} (attempt {attempt + 1})", file=sys.stderr)
            time.sleep(5)
    return ""


def ask(extra_temp: float | None = None) -> None:
    load_env()
    qs = [json.loads(l) for l in QUESTIONS.open(encoding="utf-8")]
    done = set()
    if ANSWERS.exists():
        for l in ANSWERS.open(encoding="utf-8"):
            a = json.loads(l)
            done.add((a["qid"], a["temperature"]))
    jobs = []
    de = [q for q in qs if q["lang"] == "de"]
    for i, q in enumerate(de):
        temps = [extra_temp] if extra_temp is not None else ([0.7, 0.2] if i % 2 == 0 else [0.7])
        jobs += [(q, t) for t in temps if (q["id"], t) not in done]
    print(f"{len(jobs)} requests to send", file=sys.stderr)
    lock = threading.Lock()
    n = [0]

    def run(job):
        q, t = job
        t0 = time.monotonic()
        ans = chat(q["text"], t)
        if not ans:
            return
        with lock, ANSWERS.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"qid": q["id"], "category": q["category"], "temperature": t,
                                "question": q["text"], "answer": ans,
                                "latency_s": round(time.monotonic() - t0, 2)}, ensure_ascii=False) + "\n")
            n[0] += 1
            if n[0] % 20 == 0:
                print(f"  {n[0]}/{len(jobs)}", file=sys.stderr)

    with ThreadPoolExecutor(8) as ex:
        list(ex.map(run, jobs))


# ---------------------------------------------------------------------------- split
MD_RE = [
    (re.compile(r"\*\*(.+?)\*\*"), r"\1"), (re.compile(r"__(.+?)__"), r"\1"),
    (re.compile(r"(?<!\w)\*(?!\s)(.+?)(?<!\s)\*(?!\w)"), r"\1"),
    (re.compile(r"`([^`]*)`"), r"\1"), (re.compile(r"\[([^\]]+)\]\([^)]+\)"), r"\1"),
    (re.compile(r"^\s{0,3}#{1,6}\s*", re.M), ""),
    (re.compile(r"^\s*(?:[-*•–]|\d{1,2}[.)])\s+", re.M), ""),
]
NUM_RE = re.compile(r"\d")


def strip_md(s: str) -> str:
    for rx, rep in MD_RE:
        s = rx.sub(rep, s)
    return re.sub(r"[ \t]+", " ", s).strip()


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).lower()
    s = s.replace("’", "'")
    return re.sub(r"[^\w']+", " ", s).strip()


def split() -> None:
    sys.path.insert(0, str(HERE.parent / "runtime"))
    from dialect_voice.chunker import SentenceChunker

    seen, rows = set(), []
    stats = {"answers": 0, "raw_sents": 0, "too_long": 0, "too_short": 0, "dupes": 0}
    for l in ANSWERS.open(encoding="utf-8"):
        a = json.loads(l)
        stats["answers"] += 1
        ch = SentenceChunker()
        sents = ch.feed(a["answer"]) + ch.flush()
        for s in sents:
            # a chunk can still hold several list lines: split on newlines after stripping bullets
            for part in strip_md(s).split("\n"):
                part = part.strip().strip('"„“').strip()
                if not part:
                    continue
                stats["raw_sents"] += 1
                w = len(part.split())
                if w > 45:
                    stats["too_long"] += 1
                    continue
                if w < 3:
                    stats["too_short"] += 1
                    continue
                k = norm(part)
                if k in seen:
                    stats["dupes"] += 1
                    continue
                seen.add(k)
                rows.append({"de": part, "family": "q" + a["qid"][1:], "has_numbers": bool(NUM_RE.search(part))})
    with OUT.open("w", encoding="utf-8") as f:
        for i, r in enumerate(rows, 1):
            f.write(json.dumps({"id": f"a{i:04d}", "de": r["de"], "domain": "css70b", "family": r["family"],
                                "has_numbers": r["has_numbers"]}, ensure_ascii=False) + "\n")
    stats["kept"] = len(rows)
    print(json.dumps(stats))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "ask"
    if cmd == "ask":
        ask(float(sys.argv[2]) if len(sys.argv) > 2 else None)
    elif cmd == "split":
        split()
