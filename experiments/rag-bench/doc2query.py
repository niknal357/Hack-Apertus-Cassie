"""Let Apertus 8B write likely customer questions for every chunk (index-time only; nothing at query time).

    .venv/bin/python doc2query.py all-sec120      # writes cache/d2q.jsonl, keyed by md5 of the chunk view
"""
import hashlib
import json
import sys
import threading

import bench as B
import llm as L
import retrievers as R

PROMPT = ("Hier ist ein Abschnitt der Website der Schweizer Krankenversicherung CSS.\n\n{chunk}\n\n"
          "Schreibe 3 verschiedene kurze Fragen, die Kundinnen oder Kunden am Telefon stellen würden und die "
          "dieser Abschnitt beantwortet. Alltagssprache, wie Laien reden; kopiere keine Formulierungen aus dem "
          "Text. Eine Frage pro Zeile, ohne Nummerierung, sonst nichts.")

OUT = R.CACHE / "d2q.jsonl"


def key(view: str) -> str:
    return hashlib.md5(view.encode()).hexdigest()


def main(index="all-sec120"):
    idx = B.get_index(index)
    have = set()
    if OUT.exists():
        have = {json.loads(l)["k"] for l in open(OUT, encoding="utf-8")}
    todo = [(key(v), v) for v in dict.fromkeys(idx.view) if key(v) not in have]
    print(f"{len(todo)} chunks to do", flush=True)
    lock = threading.Lock()
    f = open(OUT, "a", encoding="utf-8")
    done = [0]

    def one(kv):
        k, v = kv
        try:
            txt, _ = L.chat(L.M8, [{"role": "user", "content": PROMPT.format(chunk=v[:2500])}], max_tokens=120,
                            temperature=0.3)
        except RuntimeError:
            return
        qs = [l.strip(" -•*0123456789.)").strip() for l in txt.splitlines() if "?" in l][:4]
        with lock:
            f.write(json.dumps({"k": k, "q": qs}, ensure_ascii=False) + "\n")
            done[0] += 1
            if done[0] % 1000 == 0:
                f.flush(); print(done[0], flush=True)

    L.pmap(one, todo, workers=32)
    f.close()


def load() -> dict[str, list[str]]:
    return {r["k"]: r["q"] for r in map(json.loads, open(OUT, encoding="utf-8"))} if OUT.exists() else {}


if __name__ == "__main__":
    main(*sys.argv[1:])
