# Realtime Swiss German Voice Architecture Proposal (Neon-B)

**Goal:** Cut **time to first dialect sound to ~0.40 s** and **first real answer word from ~4.3–5.4 s to ~2.0–2.3 s** (Saturday-safe) or **~1.1–1.4 s** (with rolling STT partials), while keeping every team decision: Apertus v1.5 70B reasons in Standard German, Python computes amounts, safety checks stay, and callers hear only dialect.

## 1. Latency Budget Today (Last Phoneme → First Audible Word)

Naively wiring `origin/demo-one-local-stt` → `origin/css-harness` → `origin/main:dialect_voice` runs stages **serially** and hits three code traps:

1. **M4 CPU Whisper + double encode:** `demo-one/backend/main.py:555` falls back to `cpu` on M4 (`faster-whisper` has no Metal) and calls `detect_language(x)` before `transcribe(..., beam_size=5, vad_filter=True)`.
2. **Dead speculation + 70B guard + buffered writer:** Whole-WAV upload starves `css_harness`'s `speculate_pause_ms=250`; `session.py:451` runs `_guard()` on **70B** (`route_deep`); `_write_plan()` (`session.py:613`) buffers every writer sentence before emitting `Say`.
3. **UI/audio padding:** `speaker` mode adds a **540–900 ms** inter-sentence gap (`echoMarginMs()+200`, `voice-session.service.ts:382`), and cards wait **~0.8 s** for orb docking (`look-and-motion.md:40`).

| Stage (`t=0` = last phoneme) | Today | Basis | Execution / Source |
|---|---:|---|---|
| Silero VAD (`redemptionMs`) | **0.75 s** | Measured (config) | Serial (`voice-session.service.ts:423`) |
| WAV encode + WS upload | **~0.05 s** | Estimate | Serial (`voice-session.service.ts:834`) |
| Local STT (Whisper whole clip) | **2.30 s** *(3–5 s CPU)* | Measured MPS / Est. CPU | Serial (`translation/runtime/README.md:90`; `main.py:595`) |
| 70B reader ∥ 70B guard | **0.74 s** p50 / **1.88 s** p90 *(**1.73 s** Q1–Q10)* | Measured (`dev_all.jsonl`, n=238) | Serial post-STT; busy 70B guard 1.0–1.75 s p50, 2.4–4.7 s p90 (`guard_REPORT.md:97`) |
| *If `explain.writer` (2/238)* | *+2.20–3.10 s* | Measured (70B full) | Serial buffer (`session.py:613`) |
| 1.5B MLX translate + Piper (sent. 1) | **0.42–0.69 s** idle *(0.8–2.1 s loaded)* | Measured | Serial s1; overlaps N+1 (`translation/runtime/README.md:93-95`) |
| WS audio + decode | **~0.05 s** | Estimate | Serial (`audio-playback.service.ts`) |
| **First sound (filler today)** | **~3.8–4.4 s** | Est. (8B+11Labs or `ack_ms=700`) | Post-STT only (`main.py:748`; `session.py:590`) |
| **First real answer word** | **~4.3–5.4 s** *(~6.6–8.5 s writer/busy)* | Sum | Nearly all serial |

## 2. Target Design: Fast Path Keeping All Team Rules

In `origin/css-harness:css_harness/evals/results/dev_all.jsonl`, **236/238 turns (99.2%)** come from deterministic `FIXED`, `TOPICS`, or `CALC` templates in `texts.py` (only **2/238** hit the 70B writer).

- **Pre-compute:** (1) Push the active dialect's filler pack (~16 WAVs, ~350 KB) into browser RAM on WS `ready` (**0 ms** playback). (2) Pre-translate (native-reviewed) and pre-synthesize `texts.py`'s `FIXED` + `TOPICS` (~45 lines × 8 dialects) to a disk WAV cache — **0 ms translate + 0 ms TTS** on ~85–90% of turns, with verified legal wording.
- **Local vs. remote:** Move M4 STT to **MPS/MLX** running `Flix-AI/flix-swissgerman-full` (Apache-2.0, 95% key facts vs `gcoli`'s Q9 `1000→100` miss) at `beam_size=1`, `vad_filter=False`, **single encoder pass** (shared with dialect head). Keep 1.5B INT4 MLX translator + Piper local; keep Apertus 70B + 8B remote on Keera.
- **Parallel & streamed:** Run niknal's **`fs8b` input guard** (0.14/0.26 s quiet; 0.22/1.14 s loaded; F1 0.91 at 0.1) parallel to the 70B reader. Emit `Card` right after `make_plan()`. Stream `writer.write()` sentence-by-sentence into `dialect_voice`, running optional `ogfs_8b` (0.12 s) parallel to 1.5B translation (0.25 s).
- **Speculative (stretch):** Stream 250 ms audio chunks for rolling partials on pauses, waking `css_harness`'s `speculate_pause_ms=250` so the 70B reader completes before `final`.
- **Cut:** Delete `demo-one`'s LLM `fast_layer`, `css_harness`'s `ack_ms=700`, default LLM output guard on templates (`guard_REPORT.md`), double Whisper encode, and the 0.8 s card delay.

| Stage | Sat-safe (whole-clip MLX) | + Rolling partials | Basis |
|---|---:|---:|---|
| VAD endpoint (`redemptionMs`) | **0.40 s** *(0.30/0.60 adaptive)* | **0.40 s** | Config |
| **→ FIRST SOUND (Beat-1 backchannel)** | **0.40 s** | **0.40 s** | Browser RAM (0 ms net) |
| Upload + single-pass MLX `Flix` (`beam=1`) + dialect head | **~1.00–1.20 s** | **~0.45 s** (tail) | Est. (~50% cut from 2.3 s double-pass) |
| 70B reader ∥ `fs8b` guard (0.14 s) | **0.74 s** p50 *(0 ms emergency)* | **0.10–0.25 s** (spec hit) | Measured (`dev_all.jsonl`, `guard_REPORT.md`) |
| **→ FIRST CARD visible** | **~2.35 s** (sent ~2.1 + 0.25 s) | **~1.25 s** | Parallel orb dock + fade |
| Sent. 1: `FIXED`/`TOPICS` cache / `CALC` template / Live 1.5B+Piper | **0.00 s** / **0.17 s** / **0.42 s** *(writer +0.75 s)* | same | Measured idle refs |
| WS WAV + decode | **~0.04 s** | **~0.04 s** | Estimate |
| **→ FIRST REAL WORD (95% turns)** | **~2.1–2.4 s** *(emergency **~1.5 s**)* | **~1.1–1.4 s** | Covered by Beat 1+2 |
| **→ FIRST REAL WORD (rare 70B writer)** | **~3.1–3.4 s** | **~2.1–2.4 s** | Covered by Beat 1+2 + Card |

## 3. Making the Conversation Feel Human

Human phone gaps average **200–350 ms**. Natural feel requires coordinating turn-taking, dialect backchannels, prosody, barge-in, and visual motion together.

### 3.1 Adaptive Turn-Taking (No Long Silence, No Mid-Sentence Cutoffs)
- Cut default `redemptionMs` in `voice-session.service.ts` from `750 ms` to **`400 ms`**.
- **State-aware hold:** After `Clarify(missing=[...])` (`"Drühundert"`, `"Nei, no nüt"`), tighten to **`300 ms`** and skip Beat-1 fillers so the answer snaps back. On utterances < 1.5 s or mid-clause pauses (trailing conjunctions or `css_harness`'s `"incomplete": true`), hold **`600 ms`** so thinkers aren't cut off.

### 3.2 Two-Beat Dialect Acknowledgements & Anti-Repetition
Never burn an LLM call on fillers (`demo-one`'s `fast_layer` adds ~1 s and needed `RISKY_ACK` regexes to stop unsafe promises). Play **two pre-rendered dialect beats from browser RAM**:

- **Beat 1 (`t = 0.40 s`, 0 ms net, 0.4–0.6 s):** Plays at VAD end *only if* utterance > 1.2 s and no clarifying-number prompt is open: `"Mhm."`, `"Jo."`, `"Okay."`, `"Aha."` (native-reviewed per dialect).
- **Beat 2 (`t ≈ 1.4 s`, post-STT, 1.2–1.8 s):** Plays *only if* Beat 1 ended and sentence 1 is > 250 ms away, routed by `guards.scan(text)` + `fillers.py` keywords:
  - **Emergency regex hit:** **ZERO filler** → play pre-rendered dialect `144/143` WAV at once.
  - **Calc / numbers:** `"I rächne das grad schnäll us."` / `"Luege mer das grad dure."`
  - **Handover / medical / account:** `"Momänt, für das verbind i Öich gärn wiiter."` (never promise a lookup).
  - **General:** `"Gueti Frag, i luege das grad aa."` / `"E chliine Momänt, i luege na."`
- **Anti-repetition:** Expand `fillers.py` to **3–4 variants per bucket × 8 dialects** (~20 s batch render), enforce a 4-turn no-repeat ring buffer, and stay silent before fast follow-ups.

### 3.3 Prosody, Barge-In & Not Talking Over the Caller
- **Prosody:** Piper `length_scale=0.92`, **90 ms breath pause** between sentences in `call` mode, drop `speaker` mode's initial 540–900 ms gap to `120 ms` (`TALK_OVER_GAP_MS`) once the 2 s intro calibrates `EchoDetector`, cross-fade Beat 2 into sentence 1 (25 ms), and cap sentence 1 at **≤ 12 words** (headline answer first).
- **Barge-in + backchannels:** Keep Sy101's `call` (AEC) + `speaker` (`EchoDetector` 8-band check + 250 ms rewind). On speech-start, **duck/pause immediately** — never talk over the caller. If the short transcript matches `css_harness`'s `guards.backchannel()` (`"mhm"`, `"ja genau"`), resume 250 ms back (`AudioPlaybackService` already supports rewind-resume). On real words, call `SpeakJob.cancel()`, emit WS `stop`, and send `Playback(kind="interrupted", heard_text=...)` via `spokenMs()` so `css_harness` splits `heard` vs `unheard` without apologizing or repeating heard facts.

### 3.4 Screen Covering Waits (Orb, Cards, Captions)
- **`t = 0.40 s`:** Orb shifts immediately from cyan *listening* to periwinkle *understanding* pulse.
- **`t ≈ 1.4 s`:** Show status (`"Rächne…"` / `"Luege na…"`) + cleaned transcript pill so callers verify numbers (`CHF 1'000`) immediately.
- **`t ≈ 2.1 s` (Card BEFORE voice):** Emit `cost_split`, `progress`, `line_chart`, or niknal's pulsing `need` tiles (`Rechnung CHF 1'000 | Franchise ?` from `origin/gen-ui-demo`) straight from `make_plan()`. **Cut the 0.8 s serial wait** in `demo-one`: animate orb docking and card fade-in **concurrently in 250 ms** so callers read the split while Beat 2 finishes.
- **Captions:** Authoritative Standard German word-synced to dialect audio (`translation/runtime/README.md:53`).

## 4. Whiteboard vs. Branches Today — Mismatches, Dialect ID & Minimal Glue

| Whiteboard Box | Built Today (Branches) | Mismatch / Duplication | Minimal Glue |
|---|---|---|---|
| `audio → STT` | **Sy101** `demo-one-local-stt` (`faster-whisper` `gcoli`, M4 CPU, double pass); **Speech bench** picks `Flix-AI/flix-swissgerman-full` (Apache-2.0, 95% key facts) | Two STT models; CPU runtime; no partials | Single-pass MPS/MLX `Flix` (`beam=1`, `vad_filter=False`) |
| `audio+text → dialect/lang` | **Samuel** `t3/c29d9263`: Apertus audio ID **0/30**; recommends profile canton + UI picker + Whisper-encoder head (STT4SG-350). `profiles.json` lacks `canton` | Text arrow helps **language** (DE/FR/EN/IT), not dialect (STT outputs Standard DE); unwired | **3-tier zero-delay dialect pipeline** (below) |
| `RAG → 70B` | **Sy101** `passages.json` (27); **Samuel** `css_deps/knowledge.py` (deterministic lookup) | Vector RAG unnecessary (0 ms lookup) | Keep `css_deps/knowledge.py`; drop `passages.json` |
| `req. checker` | **niknal** `guard_REPORT.md` (`regex`+`fs8b`, 0.14 s, F1 0.91); **Samuel** `_guard` (**70B**); **Sy101** `t3/answer-fixes` (`replies.py`) | **Three** check paths; `css_harness` calls slow 70B | Point `css_harness._guard()` to `apertus-v1-5-8b` + `fs8b` (`0.1`) + regex |
| `Apertus 70B` | **Samuel** `css-harness` (98.3% incl. by-design, 28/28 calc, 68/68 med/mix); **Sy101** `demo-one` + `t3/answer-fixes` (`calc_speech.py`, `privacy.py`, `replies.py`) | **Two competing backends** | Make **`css_harness`** the sole brain; strip routing/calc/LLM from `main.py` |
| `resp. checker` | **niknal** `ogfs_8b` (0.12 s, **off by default**); **Samuel** `checker.py` (0 ms code checks) | Whiteboard checks every turn | Keep 0-ms `checker.py` + `dialect_voice/guard.py`; `ogfs_8b` **only** on `writer` turns (∥ translate) |
| `visuals` | **Sy101** `demo-one/frontend` (live VAD/WS/EchoDetector/6 cards); **Benaja** `mycss-mock` (`<css-voicebot>`, design-only); **niknal** `gen-ui-demo` (`need`/`split`) | **Three UIs** | Keep **`demo-one/frontend`**; add dialect pill + `need` tiles; cut 0.8 s wait |
| `translator→TTS` | **Benaja** `main:dialect_voice/` (1.5B MLX+LoRA, number guard, Piper, fillers, `SpeakJob`); **Sy101** ElevenLabs DE | Unwired; two filler layers | Replace `demo-one` `tts()`/`fast_layer()` with `dialect_voice` + WAV cache (Pocket/11Labs for FR/EN/IT) |

### Zero-Delay Dialect Detection (`0 ms` Added)
1. **Tier 0 — Prior (`0 ms`):** Add `canton`/`dialect` to `css_deps/profiles.json` (`lea→bs`, `anna→be`, `marco→zh`, `rosa→lu`) + a 1-tap top-bar dialect pill (manual pick locks dialect; anonymous defaults to `bs` in Basel).
2. **Tier 1 — Shared Whisper-encoder head (`~1–2 ms`):** Mean-pool encoder hidden states already computed by STT and run Samuel's STT4SG-350 linear/MLP head for `P(dialect | audio)` alongside `(text, lang)`. Cross-check `lang` with `guards.lang_scores(text)`: if `lang ∈ {fr, en, it}`, bypass dialect translation + SwissDial Piper for non-dialect TTS.
3. **Tier 2 — Bayesian smoothing:** Update `P_t(d) ∝ P_{t-1}(d)·P(d | audio_t)` on turns > 2 s; switch voice only between turns when `max P_t(d) > 0.75` and unlocked. Beat 1 uses the prior at `t = 0.40 s` (**0 ms** added).

### Minimal Glue (~250 Lines, One FastAPI Process)
Keep **Sy101's FastAPI `/ws` shell** (`demo-one/backend/main.py`) hosting **one `HarnessBridge` (~150 lines)** on the 16 GB M4: resident MPS/MLX Whisper + dialect head, 1.5B INT4 MLX `Translator` (~1.2 GB), lazy Piper voices (~60 MB each), warmed prefix caches (`bs`/`be`/`zh`/`lu`), and `fillers/` + `cache/` WAVs. On `ready`, send the active dialect's filler pack to browser RAM. Per turn: WAV → `stt_with_dialect()` → `session.feed(Transcript(final))` → consume `session.events()`: map `Card`→`ui` immediately; serve cached `FIXED`/`TOPICS` WAVs in 0 ms; pipe `CALC` (`translate=False`) and streamed `writer` sentences through `speak_stream_async()` → WS raw WAV (native `decodeAudioData`); route `interrupt(spoken_ms)` → `SpeakJob.cancel()` + `Playback(interrupted)`.

## 5. Top 10 Changes (Ranked by Seconds Saved / Hour)

| # | Change | Saved | Effort | Owner Branch & Files | Risk |
|---:|---|---|---:|---|---|
| **1** | **Browser-RAM Beat-1/2 dialect fillers; delete `fast_layer` + `ack_ms`** | **~3.4–4.0 s** to first sound (0.40 s) | 1.0 h | `main:fillers.py`; `demo-one-local-stt:voice-session.service.ts`, `main.py` | Low |
| **2** | **Pre-render `texts.py` `FIXED`+`TOPICS` to dialect WAV cache** | **~0.45–0.70 s** real (85–90% turns; 0 ms emergency) | 1.5 h | `css-harness:texts.py`; `main:dialect_voice/` | Low |
| **3** | **M4 STT: CPU `faster-whisper` → single-pass MPS/MLX `Flix` (`beam=1`, `vad_filter=False`)** | **~1.2–2.5 s** real + fixes Q9 `1000→100` | 1.5 h | `demo-one-local-stt:main.py:544-619` | Med (16 GB RAM) |
| **4** | **Switch `css_harness._guard()` from 70B to niknal `fs8b` (8B) parallel** | **~0.8–3.0 s** busy-gateway p90 | 0.5 h | `css-harness:session.py:446`, `reader.py`; `arch-bench/guard_bench.py` | Very low |
| **5** | **VAD `redemptionMs` 750→400 ms (300/600 adaptive) + card wait 0.8→0.25 s** | **0.35 s** real + **0.55 s** faster card | 0.75 h | `demo-one-local-stt:voice-session.service.ts:423`, `app.ts` | Low |
| **6** | **Build `HarnessBridge` (`demo-one` WS → `css_harness` → `dialect_voice`)** | Unlocks #1–#5 + 98.3% accuracy | 2.5 h | `demo-one-local-stt:main.py`; `css-harness:session.py`; `main:pipeline.py` | Med (Card map) |
| **7** | **Stream `css_harness` `writer.write()` sentences + `ogfs_8b` ∥ translate** | **~1.5–2.0 s** on writer turns | 0.75 h | `css-harness:session.py:604-640` | Low |
| **8** | **Zero-delay dialect ID: profile `canton` + UI pill + Whisper-encoder head + Bayesian smoothing** | **0 ms** added; auto dialect match | 2.0 h | `css-harness:profiles.json`; `t3/c29d9263:dialect-id/`; `demo-one` UI | Med (pill fallback) |
| **9** | **Wire `Playback` heard/unheard + `backchannel` 250 ms rewind + `SpeakJob.cancel()`** | Stops false barge-in resets | 1.0 h | `demo-one-local-stt:voice-session/audio-playback`; `css-harness:session.py` | Low |
| **10** | **Rolling 250 ms partial STT snapshots to wake `css_harness` speculation** | **~0.7–1.2 s** real | 3.5 h | `demo-one` WS streaming + STT worker | **High** (M4 GPU — *last!*) |

**What NOT to do before Saturday 14:30:** No LLM output guard on templated replies (`guard_REPORT.md`: advice happened 1/1,500 times); no migrating `demo-one/frontend` into `src/mycss-mock`'s `<css-voicebot>` (no mic/VAD/WS/echo code); no 4B translator + fp16 Whisper large-v3 together on 16 GB M4 (8 GB swap storms — stay on **1.5B INT4 MLX**); no Apertus audio dialect ID (0/30), no LLM-generated fillers, and no vector RAG.
