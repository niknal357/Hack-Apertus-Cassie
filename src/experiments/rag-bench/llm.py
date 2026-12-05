"""Minimal client for Apertus on the Keera gateway (OpenAI-compatible), plus the query rewrites we test.

Credentials: LLM_BASE_URL / LLM_API_KEY from the environment, else ~/.config/swissai/{base_url_2,api_key_2}.
Never logged.
"""
from __future__ import annotations

import json
import os
import random
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CFG = Path.home() / ".config" / "swissai"
M8, M70 = "apertus-v1-5-8b", "apertus-v1-5-70b"


def _cfg():
    base = os.environ.get("LLM_BASE_URL") or (CFG / "base_url_2").read_text().strip()
    key = os.environ.get("LLM_API_KEY") or (CFG / "api_key_2").read_text().strip()
    return base.rstrip("/"), key


def chat(model: str, messages: list[dict], max_tokens: int = 200, temperature: float = 0.0, retries: int = 4):
    base, key = _cfg()
    body = json.dumps({"model": model, "messages": messages, "max_tokens": max_tokens,
                       "temperature": temperature}).encode()
    for attempt in range(retries + 1):
        t = time.time()
        try:
            req = urllib.request.Request(base + "/chat/completions", data=body, method="POST",
                                         headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.load(r)
            msg = d["choices"][0]["message"]
            return (msg.get("content") or "").strip(), time.time() - t
        except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError) as e:
            if attempt == retries:
                raise RuntimeError(f"gateway failed: {e}") from e
            time.sleep(1.5 * 2 ** attempt + random.random())


def pmap(fn, items, workers=16):
    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(fn, items))


REWRITE = ("Du bekommst eine Kundenfrage an die Schweizer Krankenversicherung CSS. Sie kann auf Schweizerdeutsch, "
           "Französisch oder fehlerhaft aus der Spracherkennung sein. Schreibe sie als eine klare Frage auf "
           "Standarddeutsch um. Verwende die Fachbegriffe der Krankenversicherung (z. B. Franchise, Selbstbehalt, "
           "Grundversicherung, Zusatzversicherung, Prämie, Hausarztmodell, Telmed), wo sie passen. "
           "Antworte nur mit der umgeschriebenen Frage.")

HYDE = ("Du schreibst Texte für die Website der Schweizer Krankenversicherung CSS. Schreibe den kurzen Abschnitt "
        "(2 bis 3 Sätze, Standarddeutsch, sachlich), der auf der CSS-Website die folgende Kundenfrage beantworten "
        "würde. Verwende die Fachbegriffe der Krankenversicherung. Erfinde keine Zahlen; wenn du eine Zahl nicht "
        "sicher weisst, lass sie weg. Antworte nur mit dem Abschnitt.")


def rewrite(q: str, model: str = M8):
    return chat(model, [{"role": "system", "content": REWRITE}, {"role": "user", "content": q}], max_tokens=80)


def hyde(q: str, model: str = M8):
    return chat(model, [{"role": "system", "content": HYDE}, {"role": "user", "content": q}], max_tokens=140)


def cached_transform(kind: str, model: str, questions: list[dict], cache_dir: Path) -> dict[str, dict]:
    """{id: {"text":..., "sec":...}} for every question, cached on disk."""
    f = cache_dir / f"qt_{kind}_{model}.json"
    have = json.loads(f.read_text()) if f.exists() else {}
    todo = [q for q in questions if q["id"] not in have]
    fn = {"rewrite": rewrite, "hyde": hyde}[kind]

    def one(q):
        try:
            txt, sec = fn(q["q"], model)
        except RuntimeError:
            txt, sec = "", None
        return q["id"], {"text": txt, "sec": sec}

    if todo:
        for qid, v in pmap(one, todo):
            have[qid] = v
        f.write_text(json.dumps(have, ensure_ascii=False, indent=0))
    return have
