"""Context selection for the CSS voicebot: which pages does a question need?

Three independent votes pick the pages (see mockups/context-pipeline):
  1. tree walk   Apertus chooses a branch of the site tree, one level at a time
  2. search      keyword (BM25) and meaning (open-weights embedding) match
  3. yes/no      Apertus says for each candidate page whether it answers the question

Apertus is only ever asked closed questions (a letter, or Ja/Nein) and the probability of each
allowed answer is read from the token log-probabilities, so nothing here depends on the model's
own wording or its self-reported confidence.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from crawl import need_crawl

import numpy as np

LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
STOP = set(
    """der die das den dem des ein eine einen einem einer eines und oder aber auch als am an auf aus bei bin bis
    da dann dass doch du er es für hat habe haben ich ihr im in ist ja kann man mein meine mit nach nicht noch nur
    ob sich sie sind so um von vom was wenn wer wie wir wird zu zum zur über unter mir mich dir dich uns
    äh ähm also halt eigentlich mal""".split()
)


# ---------------------------------------------------------------- corpus

@dataclass
class Page:
    file: str            # e.g. pages/de/privatkunden/richtig-versichert/.../franchise.md
    title: str
    breadcrumb: list
    description: str
    words: int
    parts: tuple         # path below pages/<lang>/, without ".md"
    body: str = ""


@dataclass
class Chunk:
    page: int            # index into Corpus.pages
    heading: str
    text: str


def _strip_front_matter(text: str) -> str:
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[end + 4:]
    return text


def _chunks_of(page_idx: int, page: Page, max_words: int = 160) -> list:
    out = [Chunk(page_idx, "", f"{page.title}. {' › '.join(page.breadcrumb)}. {page.description}")]
    heading, buf, n = "", [], 0

    def flush():
        nonlocal buf, n
        if buf:
            out.append(Chunk(page_idx, heading, f"{page.title}. {heading}. " + " ".join(buf)))
        buf, n = [], 0

    for line in page.body.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("#"):
            new_heading = line.lstrip("# ").strip()
            if n >= 40:
                flush()
            if new_heading:
                heading = new_heading if not buf else heading
                if buf:
                    buf.append(new_heading + ":")
            continue
        words = line.split()
        while words:
            room = max_words - n
            buf.append(" ".join(words[:room]))
            n += min(room, len(words))
            words = words[room:]
            if n >= max_words:
                flush()
    flush()
    return out


class Corpus:
    def __init__(self, kb_dir: str | Path, lang: str = "de"):
        kb = Path(kb_dir)
        need_crawl(kb)
        self.pages: list[Page] = []
        for line in open(kb / "manifest.jsonl", encoding="utf-8"):
            # the crawl may be writing while we read: skip a half-written line or a page not on disk yet
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if r.get("lang") != lang or not r.get("file"):
                continue
            rel = r["file"].replace("\\", "/")
            parts = tuple(rel[: -len(".md")].split("/")[2:])
            try:
                body = _strip_front_matter((kb / rel).read_text(encoding="utf-8"))
            except OSError:
                continue
            self.pages.append(Page(rel, r.get("title") or parts[-1], r.get("breadcrumb") or [],
                                   r.get("description") or "", r.get("words") or 0, parts, body))
        self.index_of = {p.file: i for i, p in enumerate(self.pages)}
        self.chunks: list[Chunk] = []
        self.head_chunk = []
        for i, p in enumerate(self.pages):
            self.head_chunk.append(len(self.chunks))
            self.chunks.extend(_chunks_of(i, p))
        self.chunk_page = np.array([c.page for c in self.chunks])
        # one short text per page for the meaning search (the embedding model reads about 90 words)
        self.heads = [f"{p.title}. {' › '.join(p.breadcrumb[:-1])}. {p.description} "
                      + " ".join(re.sub(r"[#*_>|]", " ", p.body).split()[:50]) for p in self.pages]


# ---------------------------------------------------------------- keyword search (BM25)

def tokens(text: str) -> list:
    out = []
    for t in re.findall(r"[a-zäöüàâéèêçïôûß0-9]+", text.lower()):
        if t in STOP or len(t) < 2:
            continue
        out.append(t)
        if len(t) > 6:
            out.append("p:" + t[:6])   # crude stem, helps with German compounds and endings
    return out


class BM25:
    def __init__(self, texts: list, k1: float = 1.4, b: float = 0.7, tokenizer=None):
        self.k1, self.b = k1, b
        self.tok = tokenizer or tokens
        self.n = len(texts)
        self.postings: dict = {}
        self.len = np.zeros(self.n)
        for i, text in enumerate(texts):
            tf: dict = {}
            for t in self.tok(text):
                tf[t] = tf.get(t, 0) + 1
            self.len[i] = sum(tf.values())
            for t, f in tf.items():
                self.postings.setdefault(t, []).append((i, f))
        self.avg = float(self.len.mean())
        self.idf = {t: math.log(1 + (self.n - len(p) + 0.5) / (len(p) + 0.5)) for t, p in self.postings.items()}

    def scores(self, query: str) -> np.ndarray:
        s = np.zeros(self.n)
        for t in set(self.tok(query)):
            for i, f in self.postings.get(t, ()):
                s[i] += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg))
        return s


# ---------------------------------------------------------------- meaning search (embeddings)

class Embedder:
    """Open-weights sentence embedding on the CPU (fastembed / ONNX)."""

    def __init__(self, model: str, cache_dir: str | Path):
        from fastembed import TextEmbedding
        self.model_name = model
        self.e5 = "e5" in model.lower()
        self.model = TextEmbedding(model)
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _norm(self, a: np.ndarray) -> np.ndarray:
        return a / np.clip(np.linalg.norm(a, axis=1, keepdims=True), 1e-9, None)

    def passages(self, texts: list, block: int = 128) -> np.ndarray:
        """Embeds in blocks and keeps every finished block on disk, so an interrupted run resumes."""
        parts = []
        for start in range(0, len(texts), block):
            chunk = texts[start:start + block]
            key = hashlib.sha1(("\n".join(chunk) + self.model_name).encode("utf-8")).hexdigest()[:16]
            path = self.cache_dir / f"emb_{key}.npy"
            if path.exists():
                parts.append(np.load(path))
                continue
            t0 = time.perf_counter()
            prefixed = [("passage: " + t) if self.e5 else t for t in chunk]
            arr = self._norm(np.array(list(self.model.embed(prefixed, batch_size=32)), dtype=np.float32))
            np.save(path, arr)
            parts.append(arr)
            rate = len(chunk) / (time.perf_counter() - t0)
            print(f"  embedded {start + len(chunk)}/{len(texts)} ({rate:.1f} texts/s)", flush=True)
        return np.vstack(parts)

    def query(self, text: str) -> np.ndarray:
        q = ("query: " + text) if self.e5 else text
        return self._norm(np.array(list(self.model.embed([q])), dtype=np.float32))[0]


def page_ranking(chunk_scores: np.ndarray, chunk_page: np.ndarray, n_pages: int) -> tuple:
    """Best chunk per page. Returns (page order best first, best chunk index per page)."""
    best = np.full(n_pages, -1e9)
    best_chunk = np.full(n_pages, -1)
    order = np.argsort(-chunk_scores)
    for c in order:
        p = chunk_page[c]
        if best_chunk[p] == -1:
            best[p] = chunk_scores[c]
            best_chunk[p] = c
    return np.argsort(-best, kind="stable"), best_chunk


def rrf(orders: list, k: int = 60) -> np.ndarray:
    n = len(orders[0])
    score = np.zeros(n)
    for order in orders:
        rank = np.empty(n)
        rank[order] = np.arange(n)
        score += 1.0 / (k + 1 + rank)
    return np.argsort(-score, kind="stable")


# ---------------------------------------------------------------- Apertus client

class Apertus:
    """OpenAI-compatible chat client with retries, a concurrency cap and an optional disk cache."""

    def __init__(self, base_url: str, api_key: str, cache_file: str | Path | None = None, max_parallel: int = 8):
        self.base, self.key = base_url.rstrip("/"), api_key
        self.sem = threading.Semaphore(max_parallel)
        self.pool = ThreadPoolExecutor(max_workers=max_parallel * 2)
        self.cache_file = Path(cache_file) if cache_file else None
        self.cache: dict = {}
        self.lock = threading.Lock()
        self.calls = 0
        self.errors = 0
        if self.cache_file and self.cache_file.exists():
            for line in open(self.cache_file, encoding="utf-8"):
                rec = json.loads(line)
                self.cache[rec["k"]] = rec["v"]

    def chat(self, model: str, messages: list, max_tokens: int = 2, top_logprobs: int = 10, **extra) -> dict:
        body = {"model": model, "messages": messages, "temperature": 0, "max_tokens": max_tokens, **extra}
        if top_logprobs:
            body.update(logprobs=True, top_logprobs=top_logprobs)
        key = hashlib.sha1(json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
        if self.cache_file and key in self.cache:
            return self.cache[key]
        data = json.dumps(body).encode("utf-8")
        last = None
        for attempt in range(4):
            req = urllib.request.Request(self.base + "/chat/completions", data=data, headers={
                "Authorization": "Bearer " + self.key, "Content-Type": "application/json"})
            try:
                with self.sem:
                    t0 = time.perf_counter()
                    resp = json.load(urllib.request.urlopen(req, timeout=60))
                    dt = time.perf_counter() - t0
                choice = resp["choices"][0]
                top = []
                if top_logprobs and choice.get("logprobs") and choice["logprobs"].get("content"):
                    top = [(t["token"], t["logprob"]) for t in choice["logprobs"]["content"][0]["top_logprobs"]]
                out = {"text": choice["message"].get("content") or "", "top": top, "seconds": dt,
                       "prompt_tokens": (resp.get("usage") or {}).get("prompt_tokens")}
                with self.lock:
                    self.calls += 1
                    if self.cache_file:
                        self.cache[key] = out
                        with open(self.cache_file, "a", encoding="utf-8") as f:
                            f.write(json.dumps({"k": key, "v": out}, ensure_ascii=False) + "\n")
                return out
            except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError) as e:
                last = e
                with self.lock:
                    self.errors += 1
                time.sleep(0.5 * (attempt + 1) ** 2)
        raise RuntimeError(f"gateway call failed after retries: {last!r}")


def option_probs(top: list, options: list) -> dict:
    """Probability of each allowed answer, from the first token's top log-probabilities."""
    mass = {o: 0.0 for o in options}
    for tok, lp in top:
        t = tok.strip().lower()
        for o in options:
            if t and (t == o.lower() or (len(o) > 1 and t.startswith(o.lower()))):
                mass[o] += math.exp(lp)
                break
    total = sum(mass.values())
    if total <= 0:
        return {o: 1.0 / len(options) for o in options}
    return {o: m / total for o, m in mass.items()}


# ---------------------------------------------------------------- vote 1: tree walk

@dataclass
class Node:
    parts: tuple
    label: str = ""
    description: str = ""
    children: dict = field(default_factory=dict)   # slug -> Node
    direct: list = field(default_factory=list)     # page indices directly in this folder
    landing: int | None = None                     # the folder's own page, if any
    route: str = ""                                # written once by Apertus: which questions belong here
    size: int = 0                                  # pages in the subtree

    def subtree(self) -> list:
        out = list(self.direct) + ([self.landing] if self.landing is not None else [])
        for c in self.children.values():
            out += c.subtree()
        return out


def build_tree(corpus: Corpus) -> Node:
    root = Node(parts=(), label="CSS")
    folders = {p.parts[:d] for p in corpus.pages for d in range(1, len(p.parts))}
    for i, p in enumerate(corpus.pages):
        node = root
        is_landing = p.parts in folders
        path = p.parts if is_landing else p.parts[:-1]
        for d, slug in enumerate(path):
            if slug not in node.children:
                node.children[slug] = Node(parts=p.parts[: d + 1])
            node = node.children[slug]
            if not node.label and d < len(p.breadcrumb):
                node.label = p.breadcrumb[d]
        if is_landing:
            node.landing = i
            node.label = node.label or p.title
            node.description = (f"{p.title}. " if p.title and p.title != node.label else "") + p.description
        else:
            node.direct.append(i)

    def finish(n: Node) -> int:
        n.size = len(n.direct) + (1 if n.landing is not None else 0) + sum(finish(c) for c in n.children.values())
        if not n.label:
            n.label = n.parts[-1] if n.parts else "CSS"
        return n.size

    finish(root)
    return root


TREE_SYSTEM = ("Du bist der Wegweiser der Schweizer Krankenversicherung CSS. Eine Kundin oder ein Kunde stellt "
               "eine gesprochene Frage, manchmal in Mundart oder mit Fehlern der Spracherkennung. Wähle den Bereich "
               "der Website, in dem die Antwort am ehesten steht. Antworte nur mit dem Buchstaben.")


def _sample_titles(corpus: Corpus, node: Node, n: int) -> list:
    """Page titles spread evenly over the folder, so one sub-folder does not fill the sample."""
    sub = node.subtree()
    step = max(1, len(sub) // n)
    titles = []
    for i in sub[::step]:
        t = corpus.pages[i].title
        if t and t != node.label and t not in titles:
            titles.append(t)
    return titles[:n]


def _option_line(corpus: Corpus, node: Node, samples: int = 4) -> str:
    if node.route:
        return f"{node.label}: {node.route}"
    desc = (node.description[:140] + " ") if node.description else ""
    return f"{node.label} ({node.size} Seiten). {desc}Z. B.: {'; '.join(_sample_titles(corpus, node, samples))}"


DESCRIBE_SYSTEM = ("Du schreibst Wegweiser für die Website der Schweizer Krankenversicherung CSS. Du bekommst einen "
                   "Bereich der Website mit seinen Unterbereichen und einer Auswahl seiner Seiten. Schreibe in einem "
                   "Satz mit höchstens 35 Wörtern, mit welchen Anliegen und Fragen eine Kundin oder ein Kunde in diesem "
                   "Bereich richtig ist. Nenne konkrete Themen in Alltagssprache, keine Werbesprache, keine "
                   "Produktnamen ohne Erklärung. Beginne mit «Fragen zu». Nur der Satz.")


def describe_tree(llm: Apertus, model: str, corpus: Corpus, root: Node, cache_file: str | Path) -> int:
    """Build time: let Apertus write for every folder which customer questions belong there."""
    cache_file = Path(cache_file)
    known = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.exists() else {}
    nodes = []

    def collect(n: Node):
        for c in n.children.values():
            nodes.append(c)
            collect(c)

    collect(root)

    def one(n: Node):
        key = "/".join(n.parts)
        if key in known:
            return key, known[key], False
        subs = ", ".join(c.label for c in sorted(n.children.values(), key=lambda c: -c.size)[:12]) or "keine"
        pages = []
        for i in n.subtree()[:: max(1, n.size // 24)][:24]:
            pg = corpus.pages[i]
            pages.append(f"- {pg.title}: {pg.description[:110]}")
        user = f"Bereich: {n.label}\nUnterbereiche: {subs}\nSeiten (Auswahl von {n.size}):\n" + "\n".join(pages)
        r = llm.chat(model, [{"role": "system", "content": DESCRIBE_SYSTEM}, {"role": "user", "content": user}],
                     max_tokens=90, top_logprobs=0)
        return key, " ".join(r["text"].split()), True

    made = 0
    for key, text, new in llm.pool.map(one, nodes):
        known[key] = text
        made += new
    cache_file.write_text(json.dumps(known, ensure_ascii=False, indent=1), encoding="utf-8")
    for n in nodes:
        n.route = known["/".join(n.parts)]
    return made


def _options(corpus: Corpus, node: Node) -> list:
    """The choices offered at one folder. Folders too broad to describe are replaced by their parts,
    and folders with one or two pages are offered together as one last choice."""
    kids = []
    own = list(node.direct) + ([node.landing] if node.landing is not None else [])
    for k in sorted(node.children.values(), key=lambda c: -c.size):
        if k.size > 600 and 0 < len(k.children) <= 4 and not k.direct:
            kids += list(k.children.values())
            if k.landing is not None:
                own.append(k.landing)
        else:
            kids.append(k)
    kids.sort(key=lambda c: -c.size)
    rest = list(node.direct)
    for k in kids:
        if k.size <= 2:
            rest += k.subtree()
    options = [("folder", k, _option_line(corpus, k)) for k in kids if k.size > 2][:24]
    if rest:
        titles = "; ".join(corpus.pages[i].title for i in rest[:5])
        pages = list(dict.fromkeys(own + rest))
        options.append(("direct", pages, f"Übriges zu «{node.label}» ({len(pages)} Seiten). Z. B.: {titles}"))
    return options


def tree_walk(llm: Apertus, model: str, corpus: Corpus, root: Node, question: str,
              max_depth: int = 2, stop_size: int = 25, beam_p: float = 0.25, max_beam: int = 2) -> dict:
    """Walk down the site tree for at most `max_depth` choices. Returns the pages still reachable,
    the path taken and its probability. A second branch is kept when the model is undecided."""
    t0 = time.perf_counter()
    finals, trace, calls, levels = [], [], 0, []
    frontier = [(root, 1.0)]
    while frontier:
        next_frontier = []

        def ask(item):
            node, p_node = item
            if not node.children or node.size <= stop_size or len(levels) >= max_depth:
                return ("final", node, p_node, None)
            options = _options(corpus, node)
            if len(options) == 1 and options[0][0] == "folder":
                return ("descend", [(options[0][1], p_node)], None, None)
            letters = list(LETTERS[: len(options)])
            listing = "\n".join(f"{l}) {o[2]}" for l, o in zip(letters, options))
            msg = [{"role": "system", "content": TREE_SYSTEM},
                   {"role": "user", "content": f"Frage: «{question}»\n\nBereiche:\n{listing}\n\nBuchstabe:"}]
            r = llm.chat(model, msg, max_tokens=2, top_logprobs=20)
            probs = option_probs(r["top"], letters)
            ranked = sorted(zip(letters, options), key=lambda lo: -probs[lo[0]])
            keep = [ranked[0]] + [x for x in ranked[1:max_beam] if probs[x[0]] >= beam_p]
            return ("asked", node, [(o, p_node * probs[l]) for l, o in keep], probs[ranked[0][0]])

        results = list(llm.pool.map(ask, frontier))
        for res in results:
            kind = res[0]
            if kind == "final":
                finals.append((res[1].subtree(), res[2], res[1].parts))
            elif kind == "descend":
                next_frontier += res[1]
            else:
                calls += 1
                trace.append({"at": "/".join(res[1].parts) or "(root)", "p_top": round(res[3], 3)})
                for opt, p in res[2]:
                    if opt[0] == "direct":
                        finals.append((opt[1], p, res[1].parts + ("(übriges)",)))
                    else:
                        next_frontier.append((opt[1], p))
        frontier = sorted(next_frontier, key=lambda x: -x[1])[:max_beam]
        if any(r[0] == "asked" for r in results):
            # everything still reachable after this choice (to see how deep the walk can be trusted)
            now = set()
            for sub, _, _ in finals:
                now.update(sub)
            for node, _ in frontier:
                now.update(node.subtree())
            levels.append(now)
    pages, seen = [], set()
    for sub, p, parts in sorted(finals, key=lambda f: -f[1]):
        # the overview page of every folder on the way down stays a candidate
        node, along = root, []
        for slug in parts:
            node = node.children.get(slug) if node else None
            if node is None:
                break
            if node.landing is not None:
                along.append(node.landing)
        for i in list(sub) + along:
            if i not in seen:
                seen.add(i)
                pages.append(i)
    best = max(finals, key=lambda f: f[1]) if finals else ([], 0.0, ())
    return {"pages": pages, "levels": levels, "p_path": best[1], "path": "/".join(best[2]), "calls": calls,
            "trace": trace, "seconds": time.perf_counter() - t0}


# ---------------------------------------------------------------- vote 3: yes or no per page

JUDGE_SYSTEM = ("Du prüfst für die Schweizer Krankenversicherung CSS, ob eine Webseite die gesprochene Frage einer "
                "Kundin oder eines Kunden beantwortet. Die Frage kann in Mundart sein oder Fehler der Spracherkennung "
                "enthalten. Antworte nur mit Ja oder Nein.")


def judge_pages(llm: Apertus, model: str, corpus: Corpus, question: str, candidates: list, best_chunk) -> dict:
    """P(Ja) for each candidate page, all asked at the same time."""
    t0 = time.perf_counter()

    def one(i):
        p = corpus.pages[i]
        c = int(best_chunk[i]) if best_chunk[i] >= 0 else None
        excerpt = " ".join(corpus.chunks[c].text.split()[:150]) if c is not None else p.description
        user = (f"Frage: «{question}»\n\nSeite: {p.title}\nBereich: {' › '.join(p.breadcrumb)}\n"
                f"Beschreibung: {p.description[:300]}\nAuszug: {excerpt}\n\n"
                "Steht die Antwort auf die Frage auf dieser Seite? Ja oder Nein:")
        r = llm.chat(model, [{"role": "system", "content": JUDGE_SYSTEM}, {"role": "user", "content": user}], max_tokens=2)
        return i, option_probs(r["top"], ["ja", "nein"])["ja"]

    scores = dict(llm.pool.map(one, candidates))
    return {"p_yes": scores, "seconds": time.perf_counter() - t0, "calls": len(candidates)}


# ---------------------------------------------------------------- vote 3b: pick one page from a short list

PICK_SYSTEM = ("Du wählst für die Schweizer Krankenversicherung CSS die Webseite aus, auf der die Antwort auf die "
               "gesprochene Frage einer Kundin oder eines Kunden steht. Die Frage kann in Mundart sein oder Fehler "
               "der Spracherkennung enthalten. Achte darauf, worum es der Person wirklich geht. Antworte nur mit dem "
               "Buchstaben. Wenn keine der Seiten die Frage beantwortet, wähle den Buchstaben der letzten Zeile.")


def pick_best(llm: Apertus, model: str, corpus: Corpus, question: str, candidates: list, best_chunk,
              excerpt_words: int = 55) -> dict:
    """One closed choice among the candidates plus "none of these". Asked twice, in opposite order,
    so that a preference for early letters cancels out."""
    t0 = time.perf_counter()
    candidates = [int(i) for i in candidates]

    def line(i):
        p = corpus.pages[i]
        c = int(best_chunk[i])
        excerpt = " ".join(corpus.chunks[c].text.split()[:excerpt_words])
        return f"{p.title} ({' › '.join(p.breadcrumb[:-1][-2:])}). {p.description[:160]} … {excerpt}"

    lines = {i: line(i) for i in candidates}

    def ask(order):
        letters = list(LETTERS[: len(order) + 1])
        listing = "\n".join(f"{l}) {lines[i]}" for l, i in zip(letters, order))
        listing += f"\n{letters[-1]}) Keine dieser Seiten beantwortet die Frage."
        msg = [{"role": "system", "content": PICK_SYSTEM},
               {"role": "user", "content": f"Frage: «{question}»\n\nSeiten:\n{listing}\n\nBuchstabe:"}]
        r = llm.chat(model, msg, max_tokens=2, top_logprobs=20)
        probs = option_probs(r["top"], letters)
        return {**{i: probs[l] for l, i in zip(letters, order)}, "none": probs[letters[-1]]}

    a, b = llm.pool.map(ask, [candidates, candidates[::-1]])
    p = {i: (a[i] + b[i]) / 2 for i in candidates}
    return {"p": p, "p_none": (a["none"] + b["none"]) / 2, "seconds": time.perf_counter() - t0, "calls": 2}


# ---------------------------------------------------------------- optional: search words from Apertus

EXPAND_SYSTEM = ("Du hilfst der Suche einer Schweizer Krankenversicherung. Eine Kundin oder ein Kunde stellt eine "
                 "gesprochene Frage, manchmal in Mundart oder mit Fehlern der Spracherkennung. Nenne drei bis fünf "
                 "Suchbegriffe auf Hochdeutsch, mit denen man die passende Webseite findet. Nur die Begriffe, durch "
                 "Komma getrennt, keine Sätze.")


def search_words(llm: Apertus, model: str, question: str) -> dict:
    t0 = time.perf_counter()
    r = llm.chat(model, [{"role": "system", "content": EXPAND_SYSTEM}, {"role": "user", "content": question}],
                 max_tokens=40, top_logprobs=0)
    words = re.sub(r"[\n\r]+", ", ", r["text"]).strip()[:200]
    return {"words": words, "seconds": time.perf_counter() - t0}


def load_env(path: str | Path | None) -> tuple:
    env = dict(os.environ)
    if path and Path(path).exists():
        for line in open(path, encoding="utf-8"):
            m = re.match(r"\s*([A-Z_]+)\s*=\s*(.*?)\s*$", line)
            if m:
                env.setdefault(m.group(1), m.group(2).strip("\"'"))
    return env["LLM_BASE_URL"], env["LLM_API_KEY"]
