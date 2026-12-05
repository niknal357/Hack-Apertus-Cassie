# dialect_voice: Standard German LLM stream → Swiss German dialect text for a voice

Runtime for the voicebot's spoken reply. Apertus v1.5 70B writes the answer in Standard German
(streamed); this package cuts the stream into sentences, translates each one into the caller's
dialect with the local Apertus v1.1 + LoRA translator, checks the numbers, and hands the sentence to
the host's voice. It also holds the prepared dialect sentences and the filler texts. The package has
no voice of its own: in the prototype the voice is the team's css-tts service
([`css-tts/README.md`](../../css-tts/README.md)), called by the voice bridge `demo-one/backend/bridge.py`.
Sentence N+1 is translated while sentence N is spoken. Architecture:
[`hackathon/ideation/translation/synthesis.md`](../../hackathon/ideation/translation/synthesis.md).

```
LLM tokens ─▶ chunker ─▶ translator (1.5B + LoRA) ─▶ number guard ─▶ tts_normalize ─▶ voice ─▶ on_audio
            (reader thread)        (translator thread)                       (tts thread)
```

Environment: `~/apertus-data/.venv` (mlx-lm 0.32, torch + transformers for the Whisper bench). Run
everything from `translation/runtime/` (or put it on `PYTHONPATH`).

## Modules

| Module | What it does |
|---|---|
| `chunker.py` | `SentenceChunker().feed(token) -> [sentences]`, `.flush()`. Never splits decimals (0.05, 3,5), Swiss thousands (1'200, 1’200), abbreviations (z. B., Dr., Art., Abs., bzw., ca., Nr., inkl., usw. …), ordinals/dates (1. Januar, 1. Jan., 31.12.2026, 3. Säule, Beim 2. Arztbesuch, Ab dem 65. Altersjahr), list numbering, `…` + lowercase. Does split after sentence-final numbers (`370.50. Die`, `300. 10 Prozent`, `2025. 2026`) and dot-less acronyms (`KVG. Die`). Waits for the next word before deciding on `"Dr."` / `"1."`. Blank lines and list bullets are boundaries; over-long chunks are cut at a comma if possible. |
| `numparse.py` | Shared number parser (also used by `eval/` and `scripts/prep_mix.py`): digit boundaries (`11i`, `3a`, `50mg`), 1'200 = 1’200 = 1 200 (NBSP/thin space) = 1.200 = 1200, 1'200.50 = 1.200,50, 3,5 = 3.5, 1,250 = 1.25 (comma is always decimal), dates split into parts with leading zeros kept (31.10.2026 → 31, 10, 2026; 0844 stays 0844), sign kept (-300). |
| `translator.py` | `Translator(model, adapter_path=None)`: `None` = `~/apertus-data/adapters/1.5b-mix` if it has `adapters.safetensors`, else the base model with a warning; `''` = base model on purpose; `~` is expanded. `translate(text, dialect, direction='de2gsw') -> str`, `translate_ex(...) -> TranslationResult` (with `finish_reason`: `stop` / `length`). Prompt = training format (system `Übersetze ins Berndeutsch.` etc., or `Übersetze ins Hochdeutsche.` for `gsw2de`), greedy, `max_tokens = max(24, 2.5 × source tokens)`, stops at end of turn. KV cache of the fixed prompt prefix per dialect (measured: median 0.59 → 0.49 s/sentence). One model, calls serialised by a lock. |
| `guard.py` | `guarded_translate(fn, source)`: number multiset check (`numparse`), missing *and* inserted numbers count; on mismatch one retry with `⟦1⟧` placeholders restored afterwards; else returns the Standard German source with `fallback=True`. Negations are counted the same way (`negations_match`: nicht/kein/nie/ohne against nid/nöd/net/ke/kei/nüm/nüme/ohni …), per clause for a negated multi-clause source, requiring matching clause counts (split at `,` `;` and aber/mais/but), else in total: a dropped, added or moved negation retries once, then falls back with `reason="negation"`. `facts_match` adds the dialect files' word lists and "less" (a "weniger" turned into "meh" is refused); "weder" after a comparative is "than" when the source compares too ("mehr als 300 Franken" → "meh weder 300 Franke" passes, like "meh wie" / "meh als"). Empty output, output > max(3 × source, 30 chars) or cut off by `max_tokens` fall back directly (`reason`); output identical to the source is kept but flagged (`identical`). `strip_markdown(text)` runs before translation. `tts_normalize(text, dialect)`: rewrite for the voice only (markdown stripped; whole amounts first: `CHF 1 200` → `1200 Franke`, `CHF 1'200.50` → `1200 Franke 50`, `CHF 0.05` → `5 Rappe`; 1'200 → 1200, % / Prozent → Prozänt, KVG → K V G, z. B. → zum Bischpiil, Franchise → Franschiise …). Extend `DIALECT_TTS[d]` per voice; only `be` Franschiise is round-trip verified. |
| `tts.py` | `Audio(pcm, sample_rate, seconds)` (int16 mono; `.duration`, `.wav_bytes()`) and `pcm_to_wav(pcm, sample_rate)`. No voice: the host passes its own (`synthesize(text, d) -> Audio`). |
| `fillers.py` | Filler texts per dialect: `FILLERS` (id → dialect → text), grouped in `FILLER_KINDS` (ack / think / calc / handover); the 5 original ids `mhm`, `luege`, `guetfrog`, `rechne`, `verbinde` stay. `pick_filler(transcript_de)`: handover/personal data → `verbinde`, amounts/bill → `rechne`, else `luege`; `kind_of(id)`, `pick_kind(transcript_de)`. **All phrases need native review.** |
| `prepared.py` | `PreparedVoice(d).lookup(text_de) -> Prepared(text, source, …) or None`: the harness's fixed sentences, already in the dialect ([`prepared_data/README.md`](dialect_voice/prepared_data/README.md)). `filler_texts() -> {kind: [(id, dialect text)]}`. |
| `pipeline.py` | `speak_stream(...)` (blocking), `SpeakJob` (background + `cancel()` for barge-in), `speak_stream_async(...)`, `PlaybackClock` (simulated real-time playback for gap measurement). Workers poll with a timeout, so barge-in works even when the LLM stream hangs; the caller's cancel event is only read. `tts` is the host's voice (`synthesize(text, d) -> Audio`). A translator error on one sentence → that sentence in Standard German (`error`, `guard_fallback`); a voice error → sentence skipped (`skipped`); an upstream stream error → `result.error`, the truncated last fragment is not spoken; an `on_audio` exception → `result.error`, pipeline stops. |
| `server_translator.py` | `LlamaServerTranslator(url, prompt="apertus-8b-gsw")`: the team's fine-tuned translator (Apertus 8B + LoRA) behind llama.cpp's `llama-server`, over HTTP (standard library only). `translate_ex(text, d, timeout=None) -> TranslationResult` (`finish_reason` `length` when the output limit cut it), `health() -> ok / loading / down`, `adapters()` (the LoRA the server loaded). `PROMPTS` holds each adapter's training prompt by name; the manifest says which one a model uses. Greedy, prompt cache on. Raises `ServerUnavailable` while the server loads or does not answer. |
| `models.py` | Weights outside git ([`../models/README.md`](../models/README.md)): `python -m dialect_voice.models status / fetch / serve / pin / upload`. Reads [`../models/manifest.json`](../models/manifest.json), downloads into `CSS_MODELS_DIR` (resumes a broken download), checks every sha256, builds the `llama-server` command. |
| `bench.py` | Latency benchmark of the text path (below). |

`guard.py` also has `untranslated(source, output)`: 6+ words in a row copied from the source and at least half of
it (a translator that stopped halfway). The voicebot applies it to the server translator's output.

Dialect codes: `ag` Aargau, `be` Bern, `bs` Basel, `gr` Graubünden, `lu` Luzern/Innerschweiz, `sg` St. Gallen, `vs` Wallis, `zh` Zürich.

## Using it from the voicebot

The prototype's bridge (`demo-one/backend/bridge.py`) uses `PreparedVoice`, the fillers, the translator and the guard
directly and speaks with css-tts. With the streaming pipeline it looks like this:

```python
from dialect_voice.translator import Translator
from dialect_voice.fillers import pick_kind
from dialect_voice.prepared import PreparedVoice
from dialect_voice.pipeline import SpeakJob

# once at startup
tr = Translator("swiss-ai/Apertus-v1.1-1.5B-Instruct-MLX-INT4",
                adapter_path="~/apertus-data/adapters/1.5b-mix")   # ~ is expanded; None = this default if present
voice = MyVoice()                       # yours: synthesize(text, dialect) -> dialect_voice.tts.Audio
fillers = PreparedVoice(d).filler_texts()   # {kind: [(id, dialect text)]}

# end of caller speech
text_de = whisper(audio)                # gcoli fine-tune, outputs Standard German
say(fillers[pick_kind(text_de)][0][1])  # covers the 70B + first translation

def on_audio(pcm: bytes, sample_rate: int, info):       # called in sentence order, from a worker thread
    player.enqueue_pcm(pcm, sample_rate)                # must not block for the clip's duration
    screen.append(info.source_de)                       # Standard German stays the authoritative text

tokens = (c.choices[0].delta.content or "" for c in apertus_70b_stream)   # any iterator of str
job = SpeakJob(tokens, d, on_audio, translator=tr, tts=voice)
# barge-in (VAD detects caller speech):  job.cancel(); player.stop()
result = job.wait()             # SpeakResult: .sentences[i] timings, guard flags, .cancelled, .error
```

- Async (FastAPI/websocket): `await speak_stream_async(async_token_iter, d, on_audio, translator=tr, tts=voice, cancel=event)`; `cancel` may be a `threading.Event` or `asyncio.Event`; `on_audio` may be a coroutine: it is awaited in sentence order on your loop, its exceptions end the job and land in `.error`, and the call returns only after the last clip was delivered.
- Reviewed dialect templates (calculation sentences): `speak_stream(iter([template]), d, on_audio, translator=tr, tts=voice, translate=False)`.
- `info.guard_fallback == True` means the sentence was spoken in Standard German (`info.guard_reason`: `numbers`, `empty`, `too_long`, `max_tokens` or `error`). `info.identical` flags an echoed translation; `info.skipped` a sentence without audio.

## Benchmark

```bash
cd translation/runtime
PY=~/apertus-data/.venv/bin/python
$PY -m pytest -q tests                                    # numparse, chunker, guard, pipeline, prepared, translator, models
$PY -m dialect_voice.bench mock    --dialect be --runs 3 [--adapter DIR | --base]   # default: 1.5b-mix adapter if present
$PY -m dialect_voice.bench apertus --dialect be --runs 2  # Apertus v1.5 70B via Infomaniak (env vars or repo-root .env)
$PY -m dialect_voice.bench whisper --clip q2_bern.wav     # gcoli Swiss German Whisper on MPS (needs a caller recording)
$PY -m dialect_voice.bench all [--clip WAV] --json ~/apertus-data/bench/all.json
```

`mock` streams a fixed 4-sentence CSS answer at 30 tok/s; `apertus` asks the 70B the Q2-style
franchise question. The pipeline runs with a silent stand-in voice, so the bench measures the text path:
when each sentence is complete in the stream, its translation time, and when it is ready for the voice.
Timings are seconds from the start of the LLM request. The voice is measured in css-tts.

## Measured translation latency (2026-12-04, M4 16 GB, base 1.5B without adapter)

**Conditions:** a LoRA training run was using the GPU, and memory was under pressure (11–20 % free,
8 GB swap in use). Translation numbers are therefore 3–8× the idle figure. Idle reference from
`synthesis.md`: 1.5B ≈ 0.25 s per sentence. Re-run the bench once training has finished.

| Stage | Measured (this run, loaded machine) | Idle / reference | Notes |
|---|---|---|---|
| STT (gcoli Whisper turbo, MPS fp16) | not re-run | not measured in this run | no CSS clip on disk + memory pressure |
| 70B time to first token (Infomaniak) | **0.39 s** warm, 1.53 s cold | | full answer 2.2–3.1 s |
| First token → first sentence complete | 0.5 s (70B), 0.73 s (mock 30 tok/s) | | 1st sentence was 20–25 words |
| Translate, per sentence | **0.6–2.5 s** (median 0.64–1.64) | **~0.25 s** | GPU shared with training; prefix cache on |

Knobs if it is too slow: ask the 70B for a short first sentence (system prompt), use the 1.5B instead
of the 4B, or speak a reviewed dialect template for the first sentence (`translate=False`).

## Caveats

- Without the adapter the 1.5B mostly echoes Standard German (see bench output); the latency is still
  representative because output length is similar. The bench and `Translator` pick up
  `~/apertus-data/adapters/1.5b-mix` automatically once `adapters.safetensors` exists there.
- Filler phrases and the per-dialect pronunciation map are hand-written approximations: native review needed.
