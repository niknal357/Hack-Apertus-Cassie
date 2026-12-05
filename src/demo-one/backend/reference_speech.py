"""Real Swiss German speakers next to our synthetic voice: is the speech-to-text worse at Bern and Valais in general,
or is our synthetic dialect the problem?
    ./.venv/Scripts/python reference_speech.py OUT_DIR        (OUT_DIR: css-speech-test/dialect-reference, never this repository)
1. FHNW All Swiss German Dialects Test Set (MIT): 30 read clips per dialect with their Standard German sentence, scored like try_dialects.
2. SwissDial public samples: the same 2 sentences read by a real speaker in each of the eight dialects, scored the same way.
3. Broadcast excerpts listed in sources-broadcast.json: 60 s each, only written down (there is no sentence to score against).
A second run skips what is already downloaded or written down. self-check: python reference_speech.py --check"""
import asyncio
import csv
import hashlib
import io
import json
import random
import re
import sys
import tarfile
import wave
import zipfile
from pathlib import Path

import av
import httpx
import numpy as np

import dialect

FHNW_URL = "https://www.dropbox.com/s/rfmjqkdjox7xstq/clickworker_collection_1.zip?dl=1"
SWISSDIAL = "https://gitlab.inf.ethz.ch/ou-mtc-public/swiss-dial-samples"
SWISSDIAL_PAGE = "https://gitlab.inf.ethz.ch/api/v4/projects/ou-mtc-public%2Fswiss-dial-samples/wikis/home"
# FHNW labels by canton of origin; BS speakers are labelled BL (its README). Other cantons (TG, SO, ZG, UR, ...) are left out.
CANTON = {"AG": "ag", "BE": "be", "BL": "bs", "GR": "gr", "LU": "lu", "SG": "sg", "VS": "vs", "ZH": "zh"}
LICENCE = {"fhnw": "MIT, free to use",
           "swissdial": "CC BY-NC 4.0 (parent dataset), non-commercial",
           "broadcast": "copyright of the broadcaster, private non-commercial listening only: do not train on it, do not commit or share it"}
PER_DIALECT, SEED, SR = 30, 20261204, 16000
RANGE_BYTES = 6_000_000  # about 6 min at 128 kbit/s: enough for a cut that starts 3 min in
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; research-script)"}


def code(canton: str) -> str | None:
    return CANTON.get(canton.strip().upper())


def cut(n: int, start_s: int = 180, secs: int = 60) -> tuple[int, int]:
    """Sample range of the excerpt: 60 s from 3 min in, or the last 60 s when the file is shorter, or all of it."""
    start = max(0, min(start_s * SR, n - secs * SR))
    return start, min(n, start + secs * SR)


def decode(src) -> np.ndarray:
    """Any audio PyAV reads -> 16 kHz mono int16. A cut-off MP3 (Range request) decodes up to where it stops."""
    out, res = [], av.AudioResampler(format="s16", layout="mono", rate=SR)
    with av.open(src) as c:
        try:
            for frame in c.decode(audio=0):
                out += [f.to_ndarray().reshape(-1) for f in res.resample(frame)]
        except av.FFmpegError:
            pass  # the truncated last frame
    out += [f.to_ndarray().reshape(-1) for f in res.resample(None)]
    return np.concatenate(out) if out else np.zeros(0, np.int16)


def write_wav(path: Path, x: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes(x.astype(np.int16).tobytes())


async def download(client: httpx.AsyncClient, url: str, path: Path) -> None:
    if path.exists():
        return
    part = path.with_suffix(path.suffix + ".part")
    path.parent.mkdir(parents=True, exist_ok=True)
    async with client.stream("GET", url) as r:
        r.raise_for_status()
        with part.open("wb") as f:
            async for chunk in r.aiter_bytes(1 << 20):
                f.write(chunk)
    part.replace(path)


def fhnw(out: Path, zpath: Path) -> list[dict]:
    """30 clips per dialect, the same ones on every run; their WAVs are written once."""
    with zipfile.ZipFile(zpath) as z:
        rows = list(csv.DictReader(io.TextIOWrapper(z.open("Clickworker_Test_Set/all.tsv"), encoding="utf-8"), delimiter="\t"))
        rows = [r for r in rows if code(r["accent"]) and r["sentence"].strip() and "�" not in r["sentence"]]
        rng, picked = random.Random(SEED), []
        for d in dialect.CODES:
            mine = sorted((r for r in rows if code(r["accent"]) == d), key=lambda r: r["path"])
            picked += [{"source": "fhnw", "dialect": d, "id": Path(r["path"]).stem, "de": r["sentence"], "speaker": r["client_id"],
                        "from": f"FHNW All Swiss German Dialects Test Set, canton {r['accent']}, speaker {r['client_id']}",
                        "wav": f"{d}/fhnw_{Path(r['path']).stem}.wav"} for r in rng.sample(mine, min(PER_DIALECT, len(mine)))]
        todo = {f"clips/{Path(r['wav']).stem[5:]}.flac": r for r in picked if not (out / r["wav"]).exists()}
        if todo:  # one pass through the 1.6 GB tar inside the zip
            with tarfile.open(fileobj=z.open("Clickworker_Test_Set/clips.tar"), mode="r|") as tar:
                for m in tar:
                    if m.name in todo:
                        write_wav(out / todo.pop(m.name)["wav"], decode(io.BytesIO(tar.extractfile(m).read())))
            if todo:
                print("fhnw: not found in clips.tar:", list(todo)[:5])
    return picked


async def swissdial(out: Path, client: httpx.AsyncClient) -> list[dict]:
    page = (await client.get(SWISSDIAL_PAGE)).raise_for_status().json()["content"]
    rows = []
    for block in page.split("### Sample ")[1:]:  # the "ch_" recordings: real speakers. Files without ch_ are their TTS.
        de = re.search(r"\*\*High German Sentence:\*\* (.+?)\\?\n", block)[1]
        for d, gsw, name in re.findall(r"\*\*(\w\w):\*\* _(.+?)_\\?\n!\[(ch_\w\w_\d+\.wav)\]", block):
            d = d.lower()
            row = {"source": "swissdial", "dialect": d, "id": Path(name).stem, "de": de, "gsw": gsw,
                   "from": f"SwissDial sample {name} ({SWISSDIAL})", "wav": f"{d}/swissdial_{name}"}
            raw = out / "swissdial" / name
            await download(client, f"{SWISSDIAL}/-/wikis/samples/{name}", raw)
            if not (out / row["wav"]).exists():
                write_wav(out / row["wav"], decode(str(raw)))
            rows.append(row)
    return rows


async def broadcast(out: Path, client: httpx.AsyncClient, sources: list[dict]) -> list[dict]:
    rows = []
    for s in sources:
        for m in s.get("sample_media_urls") or []:
            key = hashlib.md5(m["url"].encode()).hexdigest()[:8]
            row = {"source": "broadcast", "dialect": m["dialect"], "id": key, "de": None, "url": m["url"],
                   "from": f"{s['name']}: {m['episode']}" + (f" ({m['speaker']})" if m.get("speaker") else ""),
                   "why": m.get("why"), "wav": f"{m['dialect']}/broadcast_{key}.wav"}
            rows.append(row)
            if (out / row["wav"]).exists():
                continue
            try:
                buf = bytearray()
                async with client.stream("GET", m["url"], headers={"Range": f"bytes=0-{RANGE_BYTES - 1}"}) as r:
                    r.raise_for_status()
                    async for chunk in r.aiter_bytes(1 << 16):
                        buf += chunk
                        if len(buf) >= RANGE_BYTES:
                            break  # the server ignored the Range header
                x = decode(io.BytesIO(bytes(buf)))
                a, b = cut(len(x))
                if b - a < 5 * SR:
                    raise ValueError(f"only {len(x) / SR:.0f} s of audio decoded")
                mmss = lambda n: f"{n // SR // 60}:{n // SR % 60:02}"
                row["excerpt"] = f"{mmss(a)} to {mmss(b)} of the first {mmss(len(x))} fetched"
                write_wav(out / row["wav"], x[a:b])
            except Exception as e:  # one dead link must not lose the rest
                row["error"] = repr(e)[:300]
                print("broadcast failed:", m["url"][:90], row["error"])
            await asyncio.sleep(1)
    return rows


def readme(out: Path, rows: list[dict], synthetic: dict) -> None:
    mean = lambda xs: f"{sum(xs) / len(xs):.0%}" if xs else "-"
    lines = ["# Real Swiss German speech next to our synthetic voice", "",
             "Written by demo-one/backend/reference_speech.py. `words heard`: share of the Standard German sentence's words the demo's "
             "speech-to-text wrote down (as try_dialects.py scores the synthetic clips). Broadcast excerpts have no sentence, so no score.",
             "FHNW speakers are mapped by canton of origin: " + ", ".join(f"{k}->{v}" for k, v in CANTON.items())
             + " (BS speakers are labelled BL; sg is canton SG only, TG/AR/AI/GL/SH are not used).", "",
             "| Dialect | Real speakers (FHNW): clips, speakers, words heard | SwissDial sample (2 clips) | Our synthetic voice (dialect-trial) |",
             "|---|---|---|---|"]
    for d in dialect.CODES:
        f = [r for r in rows if r["dialect"] == d and r["source"] == "fhnw" and "words_heard" in r]
        sd = [r["words_heard"] for r in rows if r["dialect"] == d and r["source"] == "swissdial" and "words_heard" in r]
        lines.append(f"| {d} | {len(f)}, {len({r['speaker'] for r in f})}, {mean([r['words_heard'] for r in f])} "
                     f"| {mean(sd)} | {mean(synthetic.get(d, []))} |")
    lines += ["", "Licences: " + "; ".join(f"{k}: {v}" for k, v in LICENCE.items()) + ".", ""]
    for d in dialect.CODES:
        lines += [f"## {d}: {dialect.spec(d)['name']}", "", "| Clip | From | Licence | Sentence | Heard | Words heard |", "|---|---|---|---|---|---|"]
        for r in (r for r in rows if r["dialect"] == d):
            clip = f"[{Path(r['wav']).stem}]({r['wav']})" if (out / r["wav"]).exists() else "failed: " + r.get("error", "no audio")
            frm = r["from"] + (f", {r['excerpt']}" if r.get("excerpt") else "")
            sentence = (r["de"] or "") + (f" / *{r['gsw']}*" if r.get("gsw") else "")
            lines.append(f"| {clip} | {frm} | {LICENCE[r['source']]} | {sentence} | {r.get('heard', '')} | {r.get('words_heard', '')} |"
                         .replace("\n", " "))
        lines.append("")
    (out / "README.md").write_text("\n".join(lines), encoding="utf-8")


async def run(out: Path) -> None:
    import main  # reads demo-one/.env; only its local speech-to-text is used
    if main.STT == "elevenlabs":
        raise SystemExit("STT=elevenlabs in .env: this script must not send the audio to the cloud")
    log = out / "results.jsonl"
    done = {f"{r['source']}-{r['id']}": r for r in map(json.loads, log.read_text(encoding="utf-8").splitlines())} if log.exists() else {}
    async with httpx.AsyncClient(headers=HEADERS, follow_redirects=True, timeout=httpx.Timeout(120, connect=20)) as client:
        await download(client, FHNW_URL, out / "fhnw" / "clickworker_collection_1.zip")
        rows = fhnw(out, out / "fhnw" / "clickworker_collection_1.zip")
        rows += await swissdial(out, client)
        rows += await broadcast(out, client, json.loads((out / "sources-broadcast.json").read_text(encoding="utf-8")))
    for r in rows:  # keep what earlier runs heard
        old = done.get(f"{r['source']}-{r['id']}", {})
        r.update({k: old[k] for k in ("heard", "excerpt") if k in old and k not in r})
    main.whisper = main.load_whisper()
    print("speech-to-text on", main.whisper.device)
    write = lambda: log.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    for i, r in enumerate(rows):
        if (out / r["wav"]).exists() and "heard" not in r:
            r["heard"], _ = await main.stt((out / r["wav"]).read_bytes(), "audio/wav")
            write()
        if r["de"] and "heard" in r:
            r["words_heard"] = dialect.words_heard(r["de"], r["heard"])
        if i % 20 == 0:
            print(i, "of", len(rows))
    write()
    trial = out.parent / "dialect-trial" / "results.jsonl"
    synthetic = {}
    for r in map(json.loads, trial.read_text(encoding="utf-8").splitlines()):
        if "words_heard" in r:
            synthetic.setdefault(r["dialect"], []).append(r["words_heard"])
    readme(out, rows, synthetic)
    print("written:", out / "README.md")


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        assert [code(c) for c in ("ZH", "BL", "vs", "TG", "SO")] == ["zh", "bs", "vs", None, None]
        assert set(CANTON.values()) == set(dialect.CODES)
        assert cut(300 * SR) == (180 * SR, 240 * SR) and cut(200 * SR) == (140 * SR, 200 * SR) and cut(30 * SR) == (0, 30 * SR)
        assert dialect.words_heard("Die Franchise ist hoch.", "die franchise wäre tief") == 0.5
        print("reference_speech: ok")
    else:
        asyncio.run(run(Path(sys.argv[1])))
