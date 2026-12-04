"""End-to-end latency benchmark.

    python -m dialect_voice.bench mock   [--dialect be] [--adapter DIR] [--runs 3]
    python -m dialect_voice.bench apertus [--dialect be] [--adapter DIR]      # Infomaniak 70B stream
    python -m dialect_voice.bench whisper [--clip WAV]                         # Swiss German STT
    python -m dialect_voice.bench all     --json out.json

All times in seconds. "t_*" are relative to the start of the LLM stream.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import sys
import time
from pathlib import Path

CSS_ANSWER = ("Ihre Franchise beträgt 300 Franken, und diese haben Sie mit der Arztrechnung bereits ganz bezahlt. "
              "Von den restlichen 700 Franken übernehmen Sie 10 % als Selbstbehalt, also 70 Franken. "
              "Insgesamt bezahlen Sie damit 370 Franken selbst. "
              "Die Krankenkasse übernimmt die übrigen 630 Franken.")

CSS_QUESTION = ("Meine Franchise ist 300 Franken und ich habe eine Arztrechnung von 1000 Franken bekommen. "
                "Wie viel muss ich selber bezahlen?")
CSS_SYSTEM = ("Du bist der telefonische Sprachassistent einer Schweizer Krankenversicherung. Antworte auf "
              "Hochdeutsch in drei bis vier kurzen, gesprochenen Sätzen, ohne Aufzählungen, ohne Markdown. "
              "Rechne mit 10 % Selbstbehalt.")

# team .env at the repo root (translation/runtime/dialect_voice/bench.py -> parents[3]); env vars win
ENV_FILE = Path(os.environ.get("APERTUS_ENV_FILE", Path(__file__).resolve().parents[3] / ".env"))
WHISPER_MODEL = "gcoli/whisper-large-v3-turbo-swiss-german-mit"


def _pieces(text: str):
    """Split like a BPE tokenizer would, roughly: words plus their spaces, long words in ~4-char parts."""
    for w in re.findall(r"\s*\S+", text):
        while len(w) > 6:
            yield w[:4]
            w = w[4:]
        yield w


def mock_stream(text: str = CSS_ANSWER, tok_per_s: float = 30.0, ttft: float = 0.0):
    if ttft:
        time.sleep(ttft)
    dt = 1.0 / tok_per_s
    nxt = time.perf_counter()
    for p in _pieces(text):
        nxt += dt
        time.sleep(max(0.0, nxt - time.perf_counter()))
        yield p


def apertus_stream(question: str = CSS_QUESTION, stats: dict | None = None):
    """Stream Standard German tokens from Apertus v1.5 70B on Infomaniak (key from .env)."""
    from dotenv import load_dotenv
    from openai import OpenAI

    load_dotenv(ENV_FILE, override=False)
    if not os.environ.get("INFOMANIAK_API_KEY") or not os.environ.get("INFOMANIAK_PRODUCT_ID"):
        raise SystemExit(f"INFOMANIAK_API_KEY / INFOMANIAK_PRODUCT_ID missing (env or {ENV_FILE})")
    base = f"https://api.infomaniak.com/2/ai/{os.environ['INFOMANIAK_PRODUCT_ID']}/openai/v1"
    client = OpenAI(base_url=base, api_key=os.environ["INFOMANIAK_API_KEY"], timeout=60, max_retries=1)
    t0 = time.perf_counter()
    stream = client.chat.completions.create(
        model="swiss-ai/Apertus-v1.5-70B", stream=True, temperature=0.0, max_tokens=220,
        messages=[{"role": "system", "content": CSS_SYSTEM}, {"role": "user", "content": question}])
    n = 0
    for ev in stream:
        if not ev.choices:
            continue
        d = ev.choices[0].delta.content or ""
        if d:
            if stats is not None and "ttft" not in stats:
                stats["ttft"] = time.perf_counter() - t0
            n += 1
            yield d
    if stats is not None:
        stats["chunks"] = n
        stats["total"] = time.perf_counter() - t0


def _summary(res, clock) -> dict:
    s = res.sentences
    if not s:
        return {"error": repr(res.error)}
    gaps = clock.gaps()
    return {
        "t_first_token": round(res.t_first_token or 0, 3),
        "t_first_sentence": round(s[0].t_sentence, 3),
        "translate_s_first": round(s[0].translate_s, 3),
        "translate_s_median": round(statistics.median(x.translate_s for x in s), 3),
        "tts_s_first": round(s[0].tts_s, 3),
        "tts_s_median": round(statistics.median(x.tts_s for x in s), 3),
        "t_first_audio": round(s[0].t_audio, 3),
        "first_audio_after_first_sentence": round(s[0].t_audio - s[0].t_sentence, 3),
        "t_llm_done": round(res.t_llm_done or 0, 3),
        "t_last_audio_ready": round(s[-1].t_audio, 3),
        "playback_end": round(clock.ends[-1], 3),
        "audio_total_s": round(sum(x.audio_s for x in s), 2),
        "gaps": [round(g, 3) for g in gaps],
        "max_gap": round(max(gaps), 3) if gaps else 0.0,
        "guard": [("SKIPPED" if x.skipped else "ok" if x.guard_ok and not x.guard_retried
                   else "retry" if x.guard_ok else f"FALLBACK:{x.guard_reason}") for x in s],
        "error": repr(res.error) if res.error else None,
        "sentences": [{"de": x.source_de, "gsw": x.text_gsw, "t_sentence": round(x.t_sentence, 3),
                       "translate_s": round(x.translate_s, 3), "tts_s": round(x.tts_s, 3),
                       "t_audio": round(x.t_audio, 3), "audio_s": round(x.audio_s, 2)} for x in s],
    }


def _load(args):
    from .translator import Translator
    from .tts import DialectTTS

    t = time.perf_counter()
    tr = Translator(args.model, adapter_path=args.adapter, prefix_cache=not args.no_prefix_cache)
    load_tr = time.perf_counter() - t
    tts = DialectTTS()
    t = time.perf_counter()
    tts.voice(args.dialect)
    load_tts = time.perf_counter() - t
    # warm both (first MLX call compiles kernels, first ONNX run allocates)
    tr.translate("Guten Tag, wie kann ich helfen?", args.dialect)
    tts.synthesize("Grüessech mitenand.", args.dialect)
    print(f"[load] translator {load_tr:.2f}s, voice {load_tts:.2f}s (adapter={tr.adapter_path or 'none (base)'})", file=sys.stderr)
    return tr, tts


def bench_pipeline(args, tr, tts, source: str) -> list[dict]:
    from .pipeline import PlaybackClock, speak_stream

    out = []
    for i in range(args.runs):
        clock = PlaybackClock()
        stats: dict = {}
        it = mock_stream(tok_per_s=args.tok_per_s) if source == "mock" else apertus_stream(stats=stats)
        res = speak_stream(it, args.dialect, clock, translator=tr, tts=tts)
        s = _summary(res, clock)
        s.update(run=i, source=source, dialect=args.dialect, **{f"llm_{k}": round(v, 3) for k, v in stats.items()
                                                                 if isinstance(v, float)})
        out.append(s)
        print(json.dumps({k: v for k, v in s.items() if k != "sentences"}, ensure_ascii=False))
    for x in (out[-1].get("sentences", []) if out else []):
        print(f"  [{x['t_sentence']:.2f}s → audio {x['t_audio']:.2f}s] {x['de']}\n      ⇒ {x['gsw']}")
    return out


def _make_clip(path: Path, dialect: str = "be") -> Path:
    """Stand-in caller clip (Piper dialect voice) when no CSS recording is available locally."""
    from .tts import DialectTTS

    DialectTTS().to_wav("Grüessech. Mini Franchise isch drüühundert Franke und i ha e Dokterrächnig vo "
                        "tuusig Franke übercho. Wie viu mues i sälber zahle?", dialect, path)
    return path


def bench_whisper(args) -> dict:
    import numpy as np
    import soundfile as sf
    import torch
    from transformers import pipeline

    clip = Path(args.clip) if args.clip else None
    synthetic = False
    if clip is None or not clip.exists():
        clip = _make_clip(Path(os.path.expanduser("~/apertus-data/bench/caller_be.wav")))
        synthetic = True
    audio, sr = sf.read(str(clip), dtype="float32")
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    if sr != 16000:
        idx = np.linspace(0, len(audio) - 1, int(len(audio) * 16000 / sr))
        audio, sr = np.interp(idx, np.arange(len(audio)), audio).astype("float32"), 16000
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    t = time.perf_counter()
    asr = pipeline("automatic-speech-recognition", model=WHISPER_MODEL, device=dev,
                   torch_dtype=torch.float16 if dev == "mps" else torch.float32)
    load_s = time.perf_counter() - t
    kw = dict(generate_kwargs={"language": "de", "task": "transcribe"})
    t = time.perf_counter(); asr({"raw": audio, "sampling_rate": sr}, **kw); first = time.perf_counter() - t
    times, text = [], ""
    for _ in range(args.runs):
        t = time.perf_counter()
        text = asr({"raw": audio, "sampling_rate": sr}, **kw)["text"]
        times.append(time.perf_counter() - t)
    from .fillers import pick_filler
    r = {"clip": str(clip), "synthetic_clip": synthetic, "clip_s": round(len(audio) / sr, 2), "device": dev,
         "load_s": round(load_s, 2), "first_call_s": round(first, 3),
         "warm_median_s": round(statistics.median(times), 3), "text": text.strip(),
         "filler": pick_filler(text)}
    print(json.dumps(r, ensure_ascii=False))
    return r


def bench_filler(args) -> dict:
    from .fillers import filler_path, load_filler, render_all

    render_all(dialects=[args.dialect])
    t = time.perf_counter()
    b = load_filler(args.dialect, "luege")
    r = {"filler_load_ms": round((time.perf_counter() - t) * 1000, 2), "bytes": len(b),
         "path": str(filler_path(args.dialect, "luege"))}
    print(json.dumps(r))
    return r


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["mock", "apertus", "whisper", "filler", "all"])
    ap.add_argument("--dialect", default="be")
    ap.add_argument("--model", default="swiss-ai/Apertus-v1.1-1.5B-Instruct-MLX-INT4")
    ap.add_argument("--adapter", default=None, help="LoRA dir (default: ~/apertus-data/adapters/1.5b-mix if present)")
    ap.add_argument("--base", action="store_true", help="base model, no adapter")
    ap.add_argument("--no-prefix-cache", action="store_true")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--tok-per-s", type=float, default=30.0)
    ap.add_argument("--clip", default=None)
    ap.add_argument("--json", default=None)
    args = ap.parse_args(argv)
    if args.base:
        args.adapter = ""
    elif args.adapter:
        args.adapter = os.path.expanduser(args.adapter)
    report: dict = {"args": vars(args)}
    if args.what in ("filler", "all"):
        report["filler"] = bench_filler(args)
    if args.what in ("mock", "apertus", "all"):
        tr, tts = _load(args)
        if args.what in ("mock", "all"):
            report["mock"] = bench_pipeline(args, tr, tts, "mock")
        if args.what in ("apertus", "all"):
            report["apertus"] = bench_pipeline(args, tr, tts, "apertus")
        del tr
    if args.what in ("whisper", "all"):
        report["whisper"] = bench_whisper(args)
    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
