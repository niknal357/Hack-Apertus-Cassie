# Realtime Architecture Proposal: Sub-2 s Swiss German Voice Assistant

**Context:** Hack Apertus Basel (CSS challenge, Sat 5 Dec 2026, 14:30), 16 GB M4 Mac + hosted Apertus v1.5 70B/8B gateway.  
**Headline:** Naively merging today's branches leaves **3.2–7.2 s of silence** before the first real answer word (**2.7–4.5 s** before any sound). Streaming PCM audio, warm MLX Whisper on M4 GPU, active `css-harness` speculation, 8B input guard, un-buffered writer, pre-translated templates, and pre-rendered dialect fillers cut this to **0.40 s to first sound** and **1.03–1.44 s to first real dialect word** on the common path (**~2.38 s** on 70B-written turns) while keeping every team decision.

*([M] measured in repo · [C] configured · [E] estimate.)*

---

## 1. Latency Budget Today (Last Word → First Audible Word)

Tracing `t = 0.00 s` (last syllable) across today's branches reveals **five serial bottlenecks** and two overlap bugs.

| # | Stage & Code | Mode | Time | Root Cause Today |
|---|---|---|---|---|
| 1 | **VAD EOS** (`voice-session.service.ts:420-424`) | Serial | **0.75 s** [C] | Silero VAD holds `redemptionMs: 750` below `0.35` (+32 ms frame). |
| 2 | **WAV + WS upload** (`voice-session.service.ts:834-860`) | Serial | **0.05 s** LAN / **0.15 s** Wi-Fi [E] | Whole-utterance 16 kHz WAV Base64-JSON sent *after* EOS. |
| 3 | **Local Whisper STT** (`demo-one-local-stt:main.py:550-618`, `stt-results/`) | Serial | **4.0–7.0 s** CPU [E]<br>**2.55 s** `Flix` MPS [M]<br>**1.11 s** `gcoli` turbo MPS [M] | `faster-whisper` lacks Metal → M4 runs CPU `int8`, **2 encoder passes** (`detect_language` + `transcribe`), `beam_size=5`, redundant `vad_filter=True` on `large-v3`. Cold `Flix` MPS hit **305.7 s** [M] on clip 1. |
| 4 | **Speculation** (`css_harness/session.py:369-413`) | Dead | **0.00 s** [C] | Whole-utterance upload sends no `partial`/`stable` before `final`; `speculate_pause_ms: 250` never fires. |
| 5a | **`css-harness` calc/template** (99%: 236/238 in `dev_all.jsonl`; `session.py:445-482`) | Serial (70B ‖ 70B) | **0.77 s** p50 / **1.91 s** p90 / **2.72 s** p95 [M] | Parallel 70B reader + **70B** `_guard`. Busy gateway pushes 70B 1-token guard to **1.0–1.75 s p50 / 2.4–4.7 s p90** [M] (`guard_REPORT.md`). Code calc/checks: **<0.02 s** [M]. |
| 5b | **`css-harness` 70B writer** (`session.py:588-624`) | Serial (buffered) | **~3.25 s** (+2.50 s) [M/E] | 70B TTFT **0.39 s** warm (1.53 s cold) + 1st sent. **0.50 s** [M], **but `_write_plan()` buffers all sentences before `Say(seq=0)`** (full gen **2.2–3.1 s** [M]). |
| 5c | *(Alt)* **`demo-one` deep** (`demo-one/backend/main.py:776-895`) | Serial barrier | **~1.7 s** to 1st text [M/E] | `plan` (8B, **0.4 s** [M]) overlaps `fast_layer` (8B + ElevenLabs, ~0.8 s [E]), **then blocks on `await fast_task` (line 832)** before 70B. |
| 6 | **Translator + guard** (`dialect_voice/translator.py`) | Serial sent. 1 | **0.28 s** idle / **0.64–1.64 s** loaded [M] | 1.5B INT4 MLX + LoRA + KV prefix cache (+0.25 s [E] retry). Swap slows 3–8×. |
| 7 | **Piper TTS** (`dialect_voice/tts.py`) | Serial sent. 1 | **0.18 s** idle (5.7 s swap) [M] | Piper SwissDial CPU ONNX (0.02× RT, CC-BY-NC). Sent. 2+ overlaps playback (**0.0 s gap** [M]). |
| 8 | **WS + decode + output** (`audio-playback.service.ts`, `audio.md`) | Serial | **~0.10 s** [M/E] | Base64 + `decodeAudioData` (~0.05 s [E]) + `outputLatency` (**0.049 s** [M]). |

### Total Critical Path Today (Idle M4)

| Today's Stack | First Sound | First Real Word (p50) | First Real Word (p90) |
|---|---|---|---|
| Naive merge (`demo-one` CPU Whisper + `css-harness` tpl + `dialect_voice`) | ~4.5–7.0 s [E] | **~7.13 s** [E] | **~8.3 s** [E] |
| Naive merge (`Flix` MPS warm + `css-harness` tpl + `dialect_voice`) | ~4.5 s [M/E] | **4.68 s** [M/E] | **5.82 s** [M/E] |
| Naive merge (`Flix` MPS warm + `css-harness` **writer** buffered + `dialect_voice`) | ~4.5 s [M/E] | **~7.16 s** [M/E] | **~8.5 s** [E] |
| Naive merge (`gcoli` turbo MPS + `css-harness` tpl + `dialect_voice`) | ~3.0 s [M/E] | **3.24 s** [M/E] | **4.38 s** [M/E] |

**Where the seconds go (`Flix` tpl 4.68 s):** **70%** burns *before the core starts* (`0.75` VAD + `0.05` upload + `2.55` STT = `3.35 s`); writer buffering wastes another `2.0 s`.

---

## 2. Target Design (Fastest Compliant Architecture)

Keeps every decision: **Apertus v1.5 70B** reads/writes Standard German, **code calculates/routes**, **guards stay**, **caller hears only dialect**, **open-weights runtime only** (no ElevenLabs).

```
Mic ─▶ Silero VAD (stream 100 ms binary PCM 16 kHz over WS)
        ├─ soft pause 300 ms ─▶ pre-rendered "mhm" (0.3 ms) + MLX turbo partial ─▶ css-harness spec 70B reader
        └─ hard EOS 400 ms ──▶ final MLX Whisper tail (1-pass, beam=1, warm)
                                 ├─ encoder pool ─▶ async dialect-ID head (0 ms critical path)
                                 ├─ regex emergency (0.001 s) ─▶ pre-rendered 144 WAV (t ≈ 1.03 s)
                                 └─ parallel: [70B reader (spec hit)] ‖ [niknal fs8b guard (0.14 s)]
                                                ├─ 99% calc/tpl: Card WS (t≈1.2s) + dialect tpl (translate=False)
                                                └─ writer: stream ≤12-word sent. 1 ─▶ [1.5B MLX (0.25s)] ‖ [ogfs_8b (0.12s)]
                                                                         ▼
                                            Piper SwissDial (0.17 s) [or Pocket TTS] ─▶ binary PCM ─▶ speaker (0.07 s)
```

### Core Moves
1. **Binary PCM streaming + 2-tier VAD:** Stream 16 kHz int16 PCM from speech start (`0.00 s` post-EOS upload). Soft pause (`300 ms`) triggers partial STT + speculation; hard EOS at **`400 ms`** (`650 ms` on trailing *und/aber/oder/weil/wenn*) saves **0.35–0.40 s/turn**.
2. **Warm `mlx-whisper` (M4 GPU, 1-pass, greedy):** Replaces CPU `faster-whisper`; drops `detect_language()`, server `vad_filter`, `beam_size=5`→`1`. Rolling `gcoli` turbo partials (~0.25–0.45 s [E] every 0.7 s) wake speculation; hard EOS decodes only the unconfirmed tail (**~0.55 s** turbo / **~1.00 s** Flix [E]).
3. **Speculative reader + `fs8b` guard:** Partials wake `speculate_pause_ms: 250` (reader remainder **0.75 → ~0.25 s** [E]). Swap 70B `_guard` for **`fs8b`** (**0.14 / 0.26 s** [M], F1 0.91, 0 FP on q01–q10) — hidden in reader, halving 70B gateway load.
4. **Un-buffer `_write_plan()` + overlap `ogfs_8b`:** Stream each checked sentence immediately as `Say` with a **≤12-word lead sentence** (~0.30 s [E] after **0.39 s** TTFT [M]). Run `ogfs_8b` (**0.12 / 0.21 s** [M]) **in parallel** with 1.5B MLX translation (**0.25 s** [M]) — **+0.00 s** critical path; skip LLM output guard on deterministic templates (0 advice in ~1,500 rows [M]).
5. **Pre-translated templates, zero-ms DID, ≤8 GB RAM:** Pre-translate `texts.py` (~25 lines) for `bs, be, vs, lu` (`translate=False`, `pipeline.py:100`) and pre-render static WAVs (fillers, 144, handovers). Init dialect from myCSS profile/picker (**0 ms**) + async Whisper-encoder head (`<5 ms`). Keep M4 RAM **≤8 GB** (`mlx-whisper` 4-bit 0.5–1.6 GB + 1.5B INT4 1.2 GB + Piper 0.2 GB + browser/OS ~4.5 GB) so swap never triggers. Commercial TTS swap: **Kyutai Pocket TTS `german_24l`** (CC-BY-4.0, **0.36× RT CPU** [M], ~0.20 s first chunk [E]) + number-to-words.

### Target Latency Budget (Last Word → First Audible Audio)

| Stage | Emergency / Handover | Calc / Template (Spec / Cold) | 70B Writer (Spec / Cold) |
|---|---|---|---|
| Hard EOS + streamed PCM upload | 0.40 s [C] | 0.40 s [C] | 0.40 s [C] |
| Final MLX STT tail (`turbo` / *`Flix`*) | 0.55 s *(1.00 s)* [E] | 0.55 s *(1.00 s)* [E] | 0.55 s *(1.00 s)* [E] |
| Rules + `fs8b` (0.14 s ‖) + 70B reader | 0.01 s [M] | 0.25 s [E] / 0.75 s [M] | 0.25 s [E] / 0.75 s [M] |
| 70B writer TTFT + ≤12-word sent. 1 | — | — | 0.39 s [M] + 0.30 s [E] |
| 1.5B MLX translate (‖ `ogfs_8b`) | 0.00 s (WAV) | 0.00 s (tpl) / 0.25 s [M] | 0.25 s [M] (`ogfs_8b` hidden) |
| Piper TTS + binary PCM playback | 0.07 s [M/E] | 0.17 + 0.07 s [M/E] | 0.17 + 0.07 s [M/E] |
| **First Real Answer Word** | **1.03 s** *(1.48 s)* | **1.44 s** *(1.89 s)* / **2.20 s** cold | **2.38 s** *(2.83 s)* / **2.88 s** cold |
| **First Audible Sound** | **0.40 s** (no filler) | **0.40 s** (`mhm` WAV) | **0.40 s** (`mhm`) → **1.1 s** (`luege`) |

---

## 3. Human Feel & Turn-Taking

- **Zero-silence fillers without repetition:** Play 0.8 s dialect `"Mhm"` at `0.40 s` only on utterances ≥ 2 s. Skip any second filler if real audio arrives by `1.1 s`; else play one context clip (`rechne`/`verbinde`/`luege` — **never** on emergencies/medical). Expand `fillers.py` to 3–4 native-reviewed variants/dialect with LRU rotation (`Session.acks`, `demo-one/main.py:711`).
- **Prosody & barge-in:** Piper `length_scale=0.90`, `120 ms` calibrated gaps (`audio.md`), `tts_normalize()` (`Franchise → Franschiise`) across `bs, be, vs, lu`. Keep Sy101's `EchoDetector` (`speaker` mode) + AEC (`call` mode) + `Playback(interrupted, heard_text)`. Keep `guards.backchannel()` so *"mhm/ja/genau"* never cancels playback; real barge-in fires `SpeakJob.cancel()` + Web Audio `stop()`.
- **Visual cover:** `0.30 s` `<css-voicebot>` orb pulses; `~0.95 s` amount chips (`Franchise 300 · Rechnung 1'000`) confirm ASR visually (catching Q2/Q5 flips); `~1.20 s` `cost_split`/`line_chart` renders *before sentence 1 finishes TTS*. Standard German captions + sources accompany dialect audio.

---

## 4. Whiteboard vs. Branches Now & Minimal Glue

| Layer | Whiteboard | Branches Today | Verdict |
|---|---|---|---|
| **Dialect ID** | `audio` + `STT text` | `t3/c29d9263`: Apertus 0/30 audio; STT drops dialect | **Drop text arrow.** Profile/picker + async Whisper-encoder head. |
| **Core** | `STT → RAG → 70B` | **Dup:** `demo-one` (`t3/answer-fixes`) vs `css-harness` (94%) | **Winner: `css-harness`.** Port `compare_franchises` & deadline/pregnancy rules. |
| **STT** | Single box | **Dup:** `demo-one-local-stt` (CPU) vs `speech-benchmark` | **Winner:** One `mlx-whisper` service (turbo partials + `Flix` option). |
| **Fast Layer** | Omitted | **Trip:** `demo-one` 8B + `ack_ms=700` + `fillers.py` | **Winner: `fillers.py`** (`0.3 ms`). Disable LLM `fast_layer` & `ack_ms=0`. |
| **Guardrails** | Req + Resp every turn | **Dup:** 70B `_guard` + `answer-fixes` vs niknal `fs8b`/`ogfs_8b` | **Winner:** Regex + `fs8b` (‖ reader) + `ogfs_8b` (writer only, ‖ translator). |
| **UI / Audio** | `animations/visuals` | **Dup:** `demo-one/frontend` (VAD/WS/cards) vs `mycss-mock` | **Winner:** `demo-one/frontend` engine + cards; embed `<css-voicebot>` orb. |

**Minimal glue (`bridge/main.py`, ~180 LOC):** FastAPI WS server taking Sy101's binary PCM + `interrupt`/`ui` → feeds `mlx-whisper` `partial`/`stable`/`final` into `css_harness.create_session()` → emits `Card` immediately, routes `Say` into `dialect_voice.SpeakJob` (`translate=False` for dialect templates) streaming binary WAV/PCM back, links `interrupt` ↔ `SpeakJob.cancel()` + `Playback(interrupted)`, and binds `fs8b` to `deps.llm` route `"fast"`.

---

## 5. Top 10 Changes (Ranked by Seconds Saved / Hour)

| # | Change | Saved | Effort | ROI | Branch & Files | Risk |
|---|---|---|---|---|---|---|
| **1** | Pre-rendered dialect fillers at EOS (`0.3 ms`); kill `await fast_task` barrier & `ack_ms=0` | **2.5–4.0 s** (1st sound), **0.4–0.8 s** (deep) | 0.5 h | **~6.0 s/hr** | `main`: `fillers.py`; `demo-one-local-stt`: `main.py:831-834`; `css-harness`: `session.py:38` | Low (skip on emergency) |
| **2** | Switch CPU `faster-whisper` (2-pass, beam=5) → warm `mlx-whisper` GPU (1-pass, beam=1) | **3.5–5.5 s** vs CPU, **1.4 s** vs Flix, kills 305 s cold start | 1.5 h | **~3.0 s/hr** | `demo-one-local-stt`: `main.py:544-618`; `speech-benchmark/run_hf.py` | Low–Med (keep readback) |
| **3** | Swap `css-harness` 70B `_guard` → niknal `fs8b` parallel input guard | **0.5–1.1 s** p90 (**3 s** busy) | 0.5 h | **~2.0 s/hr** | `css-harness`: `session.py:445-458`, `reader.py`; `main`: `guard_bench.py` | Low (0.97 P, 0 FP) |
| **4** | Un-buffer `css_harness._write_plan()` + prompt ≤12-word lead sentence | **1.6–2.0 s** (writer) | 1.0 h | **~1.8 s/hr** | `css-harness`: `session.py:588-624`, `writer.py` | Low (await `gate`) |
| **5** | Lower VAD `redemptionMs` `750 → 400 ms` (650 ms conjunctions) + binary PCM | **0.35–0.40 s** (all turns) | 1.0 h | **~0.38 s/hr** | `demo-one-local-stt`: `voice-session.service.ts:420-425,834-860` | Med (slow speakers) |
| **6** | Pre-translate `texts.py` (`bs, be, vs, lu`) + pre-render static WAVs (144/handover/clarify) | **0.28–0.46 s** (~99% turns) | 1.5 h | **~0.28 s/hr** | `css-harness`: `texts.py`; `main`: `pipeline.py` (`translate=False`) | Low (native check) |
| **7** | Stream PCM + rolling partials to wake `speculate_pause_ms=250` | **0.50–0.75 s** | 2.5 h | **~0.26 s/hr** | `voice-session.service.ts`; `bridge/main.py`; `css-harness`: `session.py:369-413` | Med (throttle ≥0.7 s) |
| **8** | Overlap `ogfs_8b` with 1.5B MLX translator (writer only) + ≤8 GB RAM boot script | **0.15–0.21 s** + kills **2–5 s** swap | 1.0 h | **~0.20 s/hr** | `main`: `pipeline.py`, `guard_bench.py` | Low (verify 0 swap) |
| **9** | Build `bridge/main.py` gluing WS → `css-harness` → `SpeakJob` + emit `Card` before TTS | **~0.4 s** perceived + stack | 2.5 h | **Enabler** | New `bridge/main.py` | Med (test barge-in) |
| **10** | Dialect ID via myCSS profile + picker (0 ms); optional async Whisper-encoder head | **0.3–1.0 s** avoided | 0.5 h *(+2 h)* | **Avoidance** | `t3/c29d9263`: `dialect-id/README.md`; `main`: `mycss-mock` | Low (additive) |

### What NOT to Do
- **No ElevenLabs STT/TTS at runtime** (violates Rule 3; disqualifies awards).
- **No Apertus 70B/8B audio dialect ID** (0/30, 6/30 [M]) and **no `dialect → Standard German` voice hop** (Whisper already outputs Standard German; wastes 0.3–0.8 s).
- **No LLM output guard on template/calc turns** and **no serial 70B `og_70b`** (0.21–1.40 s/sentence for zero gain).
- **No local Apertus 4B translator on 16 GB M4** unless 1.5B fails gates (3× slower: 0.75–0.90 s vs 0.25 s [M], risks swap).
- **No extra 70B `ui_cards` call** (`css-harness` emits `Card` in 0 ms) and **no local Qwen3-TTS (1.4× RT) or Chatterbox (4–14× RT)** — keep Piper (0.02× RT, CC-BY-NC disclosed) + Pocket TTS (0.36× RT, CC-BY-4.0) swap.
