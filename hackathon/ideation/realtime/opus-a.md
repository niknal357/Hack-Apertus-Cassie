# Realtime proposal (Opus A): from the caller's last word to the first dialect word

**Bottom line.** If the parts were glued together as they are now, the caller would hear the first sound **~3 s** after their last word and the first real answer word after **~4.5–6 s** (p90 7–9 s). Most of that time is not model time. It comes from three serial waits: the 750 ms end-of-speech hold, a whole-utterance STT pass that only starts after that hold, and demo-one's deep layer, which waits for the fast layer's own TTS before the 70B starts. With the changes below, the first sound comes at **~0.55 s** (a dialect filler clip) and the first real word at **~1.2–2.0 s** on prepared and calculation turns, **~2.5–3 s** on 70B-written turns. Every team decision stays: the 70B reads and answers in Standard German, code does the maths, the checks stay, and the caller only ever hears dialect.

M = measured in the repo (source given), E = my estimate.

---

## 1. Latency budget today

### 1a. demo-one as it runs (`origin/demo-one-local-stt`, Apertus mode, NVIDIA PC)

| # | Step (serial unless marked ∥) | Time | M/E | Source |
|---|---|---|---|---|
| 1 | Silero VAD: probability below 0.35, held for 750 ms | 0.75–0.78 s | M (config) | `docs/audio.md` |
| 2 | Encode the WAV, base64 it, upload it over the WebSocket (no streaming) | 0.05–0.2 s | E | `voice-session.service.ts` |
| 3 | STT: `detect_language` (one encoder pass) **then** `transcribe(beam_size=5, vad_filter=True)` (a second encoder pass) | ~1.2 s GPU; "several s" on CPU | M (README) | `main.py:595` |
| 4a ∥ | Fast layer: an 8B phrase of up to 80 tokens, then ElevenLabs TTS for it | 0.4–0.8 + 0.3–0.5 s | E (8B 1-token 0.14/0.26 s M, `guard_REPORT.md`) | `fast_layer` |
| 4b ∥ | Deep layer: 8B router | ~0.4 s | M (code comment) | `deep_layer` |
| 5 | **The deep layer waits for the whole fast layer, TTS included** (`wait_for(shield(fast_task), 4)`), because it needs the phrase text | +0.3–0.9 s | E | `main.py` deep_layer |
| 6 | 70B time to first token | 0.39 warm / 1.53 cold; 1–1.75 median under load | M | `translation/runtime/README.md`, `guard_REPORT.md` |
| 7 | 70B tokens until the first sentence is complete | ~0.5 s | M | runtime README |
| 8 | ElevenLabs TTS for sentence 1, then the browser decodes the MP3 | 0.3–0.5 s | E | |
| 9 | Plays after the fast phrase (~1.5–2.5 s of audio), plus a 120 ms gap | queue | M (gap) | `audio.md` |

- **First sound** ≈ 0.78 + 0.1 + 1.2 + 0.6 + 0.4 ≈ **3.0 s** (E).
- **First real word** ≈ 3.0 s plus the fast phrase's playback, or the deep layer's ready time (≈ 2.3 + 0.9 + 0.4 + 0.5 + 0.4 ≈ 4.5 s), whichever is later: **≈ 4.5–5.5 s** on a quiet gateway and 7–9 s on a busy one or with CPU STT (E).

### 1b. The whiteboard, glued naively from today's branches (M4, idle machine)

| Step | Time | M/E |
|---|---|---|
| VAD hold | 0.75 s | M |
| Upload | 0.1 s | E |
| STT: Whisper turbo on MPS (Benaja's path) / faster-whisper on CUDA (Sy101's path) | 2.0–2.6 / 1.2 s | M |
| Harness from `final` to the first `Say`: 70B reader ∥ 70B guard, then code (median 0.77 s and p90 1.9 s to TurnDone; first Say is a little earlier). **Speculation never fires**, because Sy101's STT sends only one final and no partials | 0.7 / 1.9 s (median / p90) | M (`css_harness/README.md`) |
| Writer path (when no prepared sentence fits): the writer streams, but `_write_plan` **collects every sentence before the first Say** | +2.2–3.1 s | M (70B full answer) + code |
| Translator 1.5B, sentence 1 | 0.25 s idle; 0.6–2.5 s while training runs | M |
| Piper, sentence 1 | 0.17–0.19 s | M |
| Harness ack "Einen Moment bitte." at 700 ms: Standard German, so it would have to be translated live | +0.45 s for the ack itself | E |

**First real dialect word ≈ 4.4 s median on the M4 and 3.3 s with a CUDA STT. The p90 is 5.5–6.5 s, and writer turns take 6.5–8 s.** Benaja's own sum (≈ 3.7 s) leaves out the VAD hold and the harness.

**Where the seconds go:** STT 30–45 %, end-of-speech hold 15–20 %, 70B round trips 15–40 % (they dominate the p90), translator and TTS under 10 %. Local dialect synthesis is not the problem.

---

## 2. Target design

Principle: **start working at the first sign of an end, start speaking only at commit.** Every expensive step runs speculatively while the caller may still continue. Only audio output waits for a confirmed end of turn.

```
mic ─▶ browser VAD ──PCM frames (stream, 20 ms)──▶ STT worker (incremental, local)
          │ silence onset 250 ms ─▶ "stable" ─────────▶ harness: reader ∥ fs8b guard ∥ regex (speculative)
          │ silence 550 ms (commit) ─▶ "final" ───────▶ harness reuses the reading → Card/Say
          └▶ commit: play dialect filler clip (0 ms, from disk)
harness Say (Standard German) ─▶ [pretranslated? clip/template] or translator 1.5B ─▶ number guard ─▶ Piper ─▶ WAV ─▶ browser
harness Card ─▶ UI at once (before speech); orb figure matches the filler ("rechne" → calculator figure)
dialect = profile canton / picker (0 ms); audio dialect-ID only as an offline/background refinement
```

| Step | Today | Target | How | M/E |
|---|---|---|---|---|
| End of speech → work starts | 0.75 s | **0.25 s** | Treat silence onset (250 ms) as `stable`: finish the STT and start the reader | E |
| STT after silence | 1.2–2.6 s | **0.3–0.5 s**, overlapping the commit wait | Audio streamed during speech, partial decodes every ~1 s; at 250 ms only the tail is decoded (whisper `prefix` = stable text). One encoder pass, greedy, no server VAD | E |
| Commit (end of turn) | 0.75 s | **0.55 s**; 0.8 s if the text ends mid-clause | Adaptive hold: shorter after a complete question, longer after "und", "äh" or a number | E |
| First sound | ~3.0 s | **~0.55 s** | Pre-rendered dialect `mhm`/`luege` at commit (0.3 ms, M) | M/E |
| Reader + guard | 0.7/1.9 s after final | **0–0.4 s after commit** | Speculative read from 0.25 s, warm keep-alive connection, fs8b guard instead of the 70B guard, hedged request on p90 | E |
| Prepared/calc sentence → audio | translate 0.25 + TTS 0.2 | **0–0.2 s** | Fixed/legal sentences pre-translated and pre-rendered per dialect; calc sentences as reviewed dialect templates (`translate=False`) + Piper | M (Piper)/E |
| Writer turns | +2.2–3.1 s, buffered | **+0.9–1.2 s** | Stream each sentence as soon as `check_written` passes; the gate stays in parallel and vetoes before sentence 1 plays | E |
| First real word | 4.4–6 s | **1.2–2.0 s** (prepared/calc), **2.5–3 s** (writer) | | E |

**Physics floor:** commit hold (~0.5 s) + one warm 70B round trip (0.39 s M) + Piper (0.17 s M) ≈ **1.1 s** without speculation and ≈ 0.7 s when the speculative read hits.

**Local:** VAD, STT, translator, Piper, fillers, code checks. **Remote:** the 70B reader and writer, and the 8B guard. On the M4, STT and translation hardly overlap in time, so one GPU is enough, **as long as no LoRA training runs on it** (M: 3–8× slower).

**What gets cut:** demo-one's 8B fast-phrase layer, ElevenLabs (TTS and STT), the 8B router, the second 70B call for picture proposals (`ui_cards`, 10 s timeout), the harness's Standard German ack, and any dialect detection on the hot path.

---

## 3. Human feel

- **Turn-taking.** Two thresholds: *think* at 250 ms of silence, *talk* at 550–800 ms (adaptive). If the caller resumes during the filler, stop the filler at once and drop the speculative results. Never start an answer sentence while the VAD shows speech.
- **Instant acknowledgement in dialect.** Play `mhm` (0.9 s, M) at commit. Play a context filler only if nothing is ready by ~1.3 s: `rechne` for amounts, `verbinde` for a handover, `luege` otherwise (Benaja's `pick_filler`). Better still, pick it from the reader's intent once that has arrived (it usually has by then). **Skip the filler entirely** when the first sentence is ready within 0.6 s, because a filler in front of an instant answer sounds robotic.
- **No repetition.** 3 variants per filler category per dialect (today there are 5 clips in total per dialect). Rotate them, never repeat consecutively, at most one filler per turn.
- **Prosody.** A short first sentence (≤ 12 words, the result first: "Du zahlsch 370 Franke."), then the walk-through. Piper `length_scale` slightly below 1. Write numbers as words before TTS (`tts_normalize`).
- **Barge-in.** Keep Sy101's echo guard and talk-over detector, which are the best audio code on the branches. Map their `interrupt{heard}` to harness `Playback(interrupted, heard_text)`, so the harness cancels and keeps the unheard part ("weiter" resumes it). "mhm"/"ja" while the bot speaks must not cut it (contract rule 8; the player requires ≥2 words or ≥700 ms).
- **The screen covers the wait.** At commit the orb goes from listening to thinking with no delay. Calculation cards are emitted **before** their sentences (harness rule), so the bar chart appears while `rechne` plays. The orb figure matches the filler. Captions show the Standard German source (authoritative, as in `on_audio`), timed per sentence. Per-word karaoke timing will not line up with dialect audio, so highlight per sentence.

---

## 4. Whiteboard vs branches

| Whiteboard element | On the branches | Mismatch / duplicate |
|---|---|---|
| Caller audio → STT | demo-one: whole-utterance WAV, faster-whisper gcoli large-v3 (CUDA). Benaja: gcoli turbo on MPS. Benchmark: Flix (Apache-2.0) | **Two (three) STT paths.** Neither streams, but the harness contract expects `partial/stable/final` |
| Dialect detection → translator/TTS | dialect-id README: Apertus 0/30; propose profile + picker or a Whisper-encoder head | Fine: take the profile/picker for the demo; the head is optional and off the hot path |
| STT → RAG → 70B | Harness: 70B reader → code → prepared sentences / writer over source cards. demo-one: all 27 passages in the prompt, no retrieval | **Two answer cores** (demo-one deep layer + `t3/answer-fixes` vs css_harness). Keep the harness |
| Request checker | Harness: regex guards + parallel **70B** guard call. niknal: fs8b 0.14/0.26 s M, regex 8/8 emergencies | **Two check paths**; the harness uses the slow classifier |
| Response checker | Harness `checker.py` (code, ~0 ms) + writer gate. niknal: ogfs_8b 0.12/0.21 s per sentence | Fine if the 8B output check runs ∥ to translation |
| Fast layer (not drawn) | demo-one 8B phrase + ElevenLabs; harness `ack_ms` Standard German; Benaja pre-rendered fillers | **Three fast layers.** Keep Benaja's fillers, triggered by audio/harness events |
| Translator → TTS | Benaja `SpeakJob` (chunker, 1.5B+LoRA, number guard, Piper) | Harness `Say` is already sentence-level, so the chunker is not needed after the harness; use `translate=False` for fixed text |
| Animations/visuals | demo-one Ionic cards (`cost_split.parts`, `line_chart`); harness `Card` kinds with fixed keys; mycss-mock voicebot-element (orb, figures, **no backend connection**) | **Two UIs, two card schemas** |
| Interrupt bookkeeping | demo-one `note_interrupt` vs harness `Playback` ledger | Duplicate: keep the harness one |

**Minimal glue (one process, ~200–300 lines, owner Sy101 + Benaja):** keep demo-one's `ws_endpoint`, STT and browser audio services. Replace `Session.run_turn` with an adapter: STT → `Transcript` events → `css_harness` session. Consume `session.events()`: `Card` → `ui` (map to the Ionic card schema), `Say` → `dialect_voice` (pretranslated clip, template, or translator) → Piper WAV → `say`; `Status` → orb; `Cancel` → `SpeakJob.cancel()` + browser `stop`; `Handover` → card + fixed sentence. Browser `interrupt` → `Playback(interrupted)`. Use the harness's `deps.llm` for all gateway calls.

---

## 5. Top 10 changes, ranked by seconds saved per hour

| # | Change | Owner / files | Effort | Saves | s/h | Risk |
|---|---|---|---|---|---|---|
| 1 | Delete the fast layer and the deep layer's wait on it; play a pre-rendered dialect filler at commit | Sy101 `demo-one/backend/main.py` (`fast_layer`, `wait_for(shield(fast_task),4)`), Benaja `fillers.py` | 1 h | First sound 3.0 → 0.55 s; first word −0.3–0.9 s | **~2.5** | Low |
| 2 | Gateway warm-up at session start + every 20 s, one keep-alive client | Samuel `css_deps/llm.py` | 0.5 h | ~1.1 s on cold turns (1.53 vs 0.39 M), always on the demo's first question | **~2** | Low (gateway etiquette) |
| 3 | Glue harness ↔ audio ↔ translator (section 4) | Sy101 + Benaja, new `demo-one/backend/voice_bridge.py` | 3 h | Prerequisite; removes ElevenLabs and the Standard German path | n/a | Medium |
| 4 | STT single pass: no separate `detect_language` (use `transcribe`'s `info.language_probability`), `beam_size=1`, `vad_filter=False` | Sy101 `main.py:595` | 0.5 h | 0.3–0.6 s (E) | ~1 | Low–medium (re-check WER on the 10 CSS clips) |
| 5 | Stream writer sentences as they pass `check_written`; gate before sentence 1 | Samuel `css_harness/session.py` `_write_plan` | 1.5 h | 1.5–2.5 s on writer turns | ~1.2 | Medium (source line and `allowed` set computed per sentence) |
| 6 | Guard: fs8b + regex instead of the 70B `guard_call` | Samuel `session.py`, niknal `guard_bench.py` prompt | 1 h | p90 0.5–3 s under load (M: 70B 1-token 1.4/4.0 s vs 8B 0.22/1.14 s) | ~1 | Medium: recall 0.86 vs 0.93; re-run the 119 cases |
| 7 | Speculative endpoint: send `stable` at 250 ms of silence, commit at 550–800 ms | Sy101 `voice-session.service.ts`, bridge | 2 h | 0.45–1.2 s (STT and reader hidden in the hold) | ~0.4 | Medium (wasted calls when the caller resumes) |
| 8 | Pre-translate and pre-render fixed harness texts and calc templates per dialect (demo dialects first) | Benaja, `texts.py` → dialect table, script like `fillers.py` | 2.5 h | 0.25–0.45 s per first sentence; no translator risk on legal text | ~0.15 | Low (needs native review) |
| 9 | Hedge the reader across Keera + Infomaniak (first answer wins, cancel the other) | Samuel `css_deps/llm.py` | 1.5 h | p90 ~1 s (E) | ~0.5 (p90) | Medium (double load) |
| 10 | Streaming partial STT (incremental decode, `prefix` = stable text) | Sy101 + bridge | 5 h | 0.3–1.5 s more (reader done at commit) | ~0.2 | High (M4 GPU contention, flicker) |

**Do not:**
- Run audio dialect-ID on the hot path. Apertus scored 0/30; use the profile and the picker.
- Put a 70B output check per sentence in series (0.21/1.40 s M, 6 s p90 under load).
- Let anything Standard German reach the speaker. That includes the harness's "Einen Moment bitte." and translator fallbacks: speak a pre-rendered dialect clip instead of a failed translation.
- Use the 4B translator if the 1.5B passes, or train on the M4 during the demo (3–8× slower, M).
- Speak before `final`. Speculation computes; it never talks (contract rule 1).
