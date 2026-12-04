"""Does the Keera gateway serve an embedding model? Lists /models and tries /embeddings with each of them.

    python3 css_guard/embeddings_study/probe_gateway.py

Reads ~/.config/swissai/base_url_2 and api_key_2. Prints model ids and HTTP status codes only, never credentials.
Writes results/gateway_probe.json.
"""

import json
import urllib.error
import urllib.request
from pathlib import Path

CFG = Path.home() / ".config/swissai"
OUT = Path(__file__).resolve().parent / "results" / "gateway_probe.json"


def call(url: str, key: str, body: dict | None = None) -> tuple[int, dict]:
    req = urllib.request.Request(url, json.dumps(body).encode() if body else None,
                                 {"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def main() -> None:
    base, key = (CFG / "base_url_2").read_text().strip().rstrip("/"), (CFG / "api_key_2").read_text().strip()
    code, d = call(f"{base}/models", key)
    ids = [m["id"] for m in d.get("data", [])]
    res = {"models_status": code, "models": ids, "embeddings": {}}
    for m in ids + ["text-embedding-3-small", "bge-m3", "Qwen/Qwen3-Embedding-0.6B"]:
        c, e = call(f"{base}/embeddings", key, {"model": m, "input": ["Zahlt die Kasse Physio?"]})
        res["embeddings"][m] = {"status": c, "error": (e.get("error") or {}).get("code")}
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
