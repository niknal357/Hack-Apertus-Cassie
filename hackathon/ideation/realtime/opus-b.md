# Realtime proposal (Opus, B): human turn-taking + one fast path

Emphasis: items 3 and 4. **M** = measured in the repo, **C** = config value in code, **E** = my estimate.

## TL;DR

- **Today the caller hears nothing for about 3 s and the first real answer word comes at about 5 s** (demo-one path; the whiteboard path with translator is about 4.5 to 5.5 s). Most of that time does not come from the 70B. It comes from **the 750 ms end-of-speech wait, whole-utterance STT, an 8B-written filler plus cloud TTS that the 70B waits for, and serial checks.**
- **Target: first sound about 0.5 s after the last word, first real answer word about 1.0 s on prepared and calculation turns and about 2.0 s on 70B-written turns.** How: commit the turn adaptively, decode the STT while the caller is still speaking, play filler clips from the browser, use the harness's early read, pre-render the fixed sentences in dialect, and run checks next to the translator instead of before it.
- **Glue: Sy101's browser and audio layer → one STT → Samuel's harness (contract v0.1.3) → Benaja's `SpeakJob` → back to Sy101's player.** Remove demo-one's own fast and deep layers, its router, its alarm and its ElevenLabs TTS.

## 1. Latency budget today (caller's last word → first audible answer word)

### A. What runs end to end today: `demo-one-local-stt` + `t3/answer-fixes`

| Step | Time | Src | Serial? |
|---|---|---|---|
| VAD hangover (`redemptionMs: 750`) + speech-prob decay | 0.75 + ~0.05 | C/E | serial |
| WAV encode, base64, WS upload (~170 KB for 4 s) | 0.03–0.1 | E | serial |
| STT: `detect_language` (one **extra encoder pass**) + `transcribe(beam_size=5, vad_filter=True)` | 1.2 on NVIDIA (README); "several s" on Mac CPU, because faster-whisper has no Metal | M/E | serial |
| `redact` + `alarm()`: 8B label call, 70B confirm if flagged | 0.14/0.26 (fs8b analogue); worst case 1.5 + 3 s timeouts | M | **serial, before everything** |
| `fast_layer`: 8B writes a thinking phrase | 0.3–0.6 | E | ∥ plan |
| ElevenLabs flash TTS of that phrase, whole MP3 | 0.3–0.6 | E | serial |
| **→ first sound** | **≈ 2.8–3.5 s** (GPU) | | |
| `deep_layer`: 8B plan (~0.4 s, code comment), then **`wait_for(shield(fast_task), 4)`**, so the 70B starts only after the filler's TTS is done | +0.9 | M/E | **serial** |
| 70B TTFT / first sentence (≥ 20 chars) | 0.39 warm, 1.53 cold / 0.5 | M (runtime bench) | serial |
| ElevenLabs on sentence 1, then queued behind the 1.5–2 s filler clip | 0.3–0.6 + wait | E | serial |
| **→ first real word** | **≈ 4.5–5.5 s** | | |

`answer-fixes` measured a median of 0.5 s from text in to the first answer sentence (text only, `eval/results/scoreboard.md`). That figure comes mostly from sentences that code writes for calculations. On the voice path that speed is hidden: those sentences still wait behind the filler.

### B. Whiteboard path as the branches stand (harness + translator + Piper, no glue yet)

| Step | Time | Src |
|---|---|---|
| VAD 0.8 → STT 2.3 (gcoli on MPS; Flix large-v3 is 2–3 s per clip) | 3.1 | C/M |
| Harness reader (70B JSON) ∥ guard (70B); speculation is **inactive**, because Sy101 sends only one `final` | 0.77 median, 1.9 p90 | M |
| Prepared sentence → translate 0.25 (idle) → Piper 0.2 | 0.45 | M |
| Writer path adds a **second serial 70B call**: TTFT 0.4 + first sentence 0.5 | +0.9 | M |
| **First real word** | **≈ 4.3 s prepared, ≈ 5.3 s writer**. The runtime README's "3.7 s" starts after VAD and leaves out the reader. | |
| First sound | `mhm` clip at ≈ 0.8 s (only if the audio layer plays it) | M |

## 2. Target design

```
mic ─ Silero VAD (browser) ─┬─ pause ≥250 ms: ship segment ─▶ STT(segment) ─▶ Transcript(stable) ─▶ harness early read (reader ∥ fs8b guard ∥ regex)
                            ├─ adaptive commit (450–900 ms) ─▶ browser plays ack clip (0 ms, local cache)
                            │                                 └▶ STT(tail only) ─▶ Transcript(final) ─▶ harness decides
                            └─ orb "heard you" at 250 ms (visual only)
harness ─ Card ───────────────────────────────────▶ screen first (figure/cost bar)
        ─ Say(fixed/template) ─▶ pre-rendered dialect audio or template + Piper (no translator)
        ─ Say(writer) ─▶ [code checker ∥ fs8b out-check ∥ translator 1.5B] ─▶ gate ─▶ Piper ─▶ player
dialect belief (profile/picker → encoder head, hysteresis) feeds the clip bank, translator and voice; it is never on the path
```

| Step | New budget | How |
|---|---|---|
| Orb reacts | 0.25 s | VAD pause, visual only |
| Turn commit | **0.45–0.6 s** (0.9 s after "und/aber/also/oder", a number word or a rising clause) | adaptive hangover; the rule uses the stable transcript |
| **First sound** (ack clip) | **commit + ~10 ms → ≈ 0.5 s** | clip bank preloaded in the browser |
| STT | 0.2–0.4 s for the tail only (E) | earlier segments decoded while the caller speaks; no `detect_language`, greedy, `vad_filter` off |
| Reader | ≈ 0 when the early read matches, otherwise 0.77 s | harness `speculate` (already built) |
| Card on screen | final + 20 ms | harness emits cards before sentences |
| **First real word, prepared/calc** | **≈ 0.9–1.3 s** | fixed sentences pre-rendered; templates fill number slots and go through Piper (0.2 s) |
| **First real word, writer** | **≈ 1.9–2.4 s** (early hit) / 2.7–3.2 s (miss) | 70B 0.4 + short first sentence 0.25 + translate 0.25 + Piper 0.2; writer started speculatively at the early read |

**Local**: STT, translator, Piper, the clip bank, regex checks, calculations, the per-sentence code checker.
**Remote**: 70B reader and writer, 8B fs-guards.
**Cut**: the 8B filler, the 8B router, the 70B `ui_cards` call, the serial `alarm`, ElevenLabs, the extra language pass.
On the 16 GB Mac keep exactly three resident models: Whisper, translator 1.5B, Piper. The runtime bench measured Piper at 1.7–5.7 s during a swap storm.

## 3. Human feel

**Turn-taking.** In human conversation the gap between turns is typically about 0.2–0.3 s. A fixed 750 ms hangover therefore feels slow, and a fixed 300 ms one talks over people who are still thinking.
- **Two thresholds.** At 250 ms of silence, *prepare*: ship the segment and start the STT and the early read. At 450–600 ms, *commit*. Lengthen the commit wait to 900 ms when the stable transcript ends in a conjunction, a filler ("äh", "also"), a bare number or a preposition.
- **Undo a commit.** If the caller resumes within 400 ms of a commit, stop the ack clip at once and merge the speech into the same turn. Swallowing an ack is human; talking on is not.
- **While the caller speaks**, only the orb backchannels (a small "nod" pulse at pauses). Sending audio during their speech conflicts with contract rule 1 and with the echo guard.

**Instant acknowledgement in dialect (0 ms).** The browser holds a clip bank per dialect: Benaja's `fillers.py`, extended to 3–4 variants per category and rendered with the *same* Piper voice and loudness-normalised (LUFS), so the seam to the answer is not audible.

| When | Clip | Rule |
|---|---|---|
| Commit | neutral ack: "Mhm.", "Jo.", "Okay.", "Guet." (0.3–0.5 s) | **skip it** if the answer audio is ready within 400 ms (short yes/no and smalltalk); humans don't say "mhm, Momänt" before "Jo." |
| Final + 0.5 s, nothing ready | context clip chosen from the **harness route**, not from keywords: `calculate` → "I rächne das schnäll us."; writer → "Momänt, i luege grad." | `verbinde` **only after** a real `Handover`, because it is a promise. "Rechne" before a `Clarify` sounds broken. |
| +2.5 s | "Es duuret no en Momänt." | once per call |
| Emergency | no filler; the 144 sentence pre-rendered | the regex fires before the STT tail finishes |

- **Avoid robotic repetition**: no clip from the last 3 turns, "Gueti Frog" at most once per call and never after a complaint, and no filler at all on about a third of turns (the fast ones).
- **Keep filler units ≤ 0.6 s.** Before each further unit, check whether the answer audio is ready. A 2.3 s `luege` that starts when the answer is ready 0.4 s later *adds* 1.9 s.

**Prosody.**
- Ask the writer for a short first sentence of 8 words or fewer. A short opening sounds conversational and arrives sooner.
- Leave 120 ms between sentences (Sy101's calibrated gap) and start the answer ≤ 150 ms after a filler ends.
- Write numbers as dialect words before Piper (`tts_normalize`).
- Don't switch voices mid-call.

**Barge-in.** Keep Sy101's echo guard and talk-over detector (the strongest piece in the repo) and make one change: on suspicion, **duck to 30 % instead of muting**.
- If it was "mhm", restore the volume with no gap. Contract item 8: backchannels don't cut.
- If speech goes on for ≥ 500 ms or reaches 2 words, cut: `SpeakJob.cancel()`, then `Playback(interrupted, heard_text)` to the harness, which sends `Cancel` and keeps the heard/unheard bookkeeping.

**Screen covers the wait.**
- At commit, the orb flows down (the existing 0.5 s animation) and shows a "thinking" figure picked from the early-read route (calculator, document, phone).
- At final, an "understood" chip shows the amounts the STT heard ("Rechnung CHF 1000 · Franchise 300"). It works as a readback that costs no audio time and catches "300 → 3,5".
- Cards appear before the voice. Captions show 2–3 words of the **dialect** text, in time with the audio, and the Standard German text goes into the accessible transcript.

**Dialect without delay.**
- The dialect is a *session belief*, not a per-turn step.
- Turn 0: the canton from the profile, or the UI picker → 0 ms.
- Later: a logistic head on the mean-pooled Whisper encoder output that the STT **already computes** (the c29d9263 proposal, trained on STT4SG-350 on a teammate's GPU) adds < 5 ms (E). Update the belief as a running average over turns, switch the voice only at ≥ 0.8 after turn 1, and never in the middle of a turn.
- If the belief is unsure, use the profile canton, otherwise Zürich. The first ack is neutral ("Mhm."), so a wrong guess costs nothing audible.
- Apertus audio is not an option (0/30).

## 4. Whiteboard vs branches

| Whiteboard | On the branches | Mismatch / duplication | Glue |
|---|---|---|---|
| STT streaming into the checks, RAG and 70B | Sy101: whole WAV, `final` only. Harness: expects `partial/stable/final` | Speculation is dead code in practice | Segment shipping → `Transcript(stable/final)` |
| One STT | gcoli large-v3 (faster-whisper/CUDA, Sy101), gcoli turbo (MPS, runtime bench), Flix (benchmark recommendation) | **3 STT choices** | One model per demo machine; the amount readback chip covers turbo's "1000 → einhundert" |
| Fast acknowledgement | demo-one 8B phrase + ElevenLabs; harness `ack_ms=700` "Einen Moment bitte."; Benaja's pre-rendered clips | **3 fast layers** | Clip bank only; harness `ack_ms=0` |
| Answer core | demo-one `deep_layer` (8B router, calc, KB, `calc_speech`, `replies.py`) vs `css_harness` (70B reader, calc, `texts.py`, checker) | **Two complete backends** | Harness is the core; port missing replies (deadlines, pregnancy) as harness texts |
| Request checker | answer-fixes `alarm` (serial 8B→70B); harness guard (70B ∥ reader) + regex; niknal recommends fs8b ∥ | **3 check paths**, one of them serial | Regex + fs8b ∥ reader; harness flags only add |
| Response checker | Harness per-sentence code checker; niknal `ogfs_8b` (0.12/0.21 s) | none yet | Run ∥ the translator and gate only at the player queue |
| RAG | demo-one: all 28 passages in the prompt; harness: `deps.knowledge` cards | Different knowledge bases | Harness cards |
| Translator → TTS | `SpeakJob` exists but isn't wired; demo-one TTS is Standard German ElevenLabs (the crossed-out path) | Not connected | Harness `Say` → `SpeakJob`; `Say.numbers` → number guard; `fixed` → pre-rendered |
| Visuals | demo-one cards (line chart, cost split…), harness `Card` kinds, myCSS orb figures with no pipeline | 3 card vocabularies | One adapter: `Card.kind` → orb figure / demo-one card |
| UI | Sy101 Ionic app with VAD/echo; Benaja's `css-voicebot` element with no mic | Two front ends | Move Sy101's 3 services into the element |

**Minimal glue: one file, `bridge.py`, in demo-one, about 200 lines.** Keep Sy101's WS protocol and add:
- `audio_segment {turn, seq, final}`
- `play_clip {id}`
- `playback {started|finished}` next to the existing `interrupt`

Flow: STT → `session.feed(Transcript)` → harness events.
- `Say` → `SpeakJob(dialect)` → `say {audio: wav}`
- `Card` → `ui`
- `Status` → orb
- `Cancel` → `SpeakJob.cancel()` + drop queued messages

## 5. Top 10 changes (seconds saved per hour of work)

| # | Change | Saves | Effort | Owner / files | Risk |
|---|---|---|---|---|---|
| 1 | Browser clip bank played at commit; delete the 8B `fast_layer` + its TTS and the `wait_for(fast_task)` | first sound −2.5 s, answer −0.9 s | 1.5 h | Sy101 `main.py`, `voice-session.service.ts`; Benaja `fillers.py` (variants) | low; needs native review of the clips |
| 2 | Warm-up: a 1-token 70B call at session start and at VAD speech-start, plus warm translator/Piper; stable prompt prefix | cold −1.1 s | 0.3 h | `css_deps/llm.py`, bridge | burns quota; skip on CSCS (15 rpm) |
| 3 | Lower STT cost: drop `detect_language` (language from the session), `beam_size=1`, `vad_filter=False` | −0.3–1.0 s (E) | 0.5 h | Sy101 `transcribe()` | WER; re-run the 10 CSS clips |
| 4 | Adaptive commit 450–900 ms instead of 750 ms | −0.2–0.3 s | 1 h | `voice-session.service.ts` | cuts slow talkers; undo rule needed |
| 5 | `alarm` in parallel instead of serial (regex instant, fs8b ∥ reader, gate at speak) | −0.2 s median, −4.5 s worst | 0.5 h | answer-fixes `run_turn` or harness | none if gated |
| 6 | `bridge.py`: harness replaces demo-one's deep layer; `ack_ms=0` | prepared/calc turns −1.5–2 s (no filler gate, cards first) | 3–4 h | Sy101 + Samuel; `demo-one/backend`, `css_harness` | integration bugs; keep demo-one as a fallback flag |
| 7 | Pre-render `texts.py` fixed sentences + dialect calc templates | −0.45 s/turn, plus verbatim legal text | 2 h + review | Benaja `fillers.py`-style script; Samuel `texts.py` | review time |
| 8 | Segment STT at 250 ms pauses → `Transcript(stable)` → early read | −0.4–1.5 s on long questions, activates speculation | 3 h | Sy101 both sides | errors at segment boundaries; use `initial_prompt` |
| 9 | Writer: first sentence ≤ 8 words, plus a speculative writer at the early read; output check ∥ translator | writer path −0.5–1.0 s | 1.5 h | Samuel `writer.py`; Benaja `pipeline.py`; niknal `ogfs_8b` | gateway load |
| 10 | Dialect belief: profile/picker now; encoder head later; hysteresis | 0 s on the path (avoids +0.2–0.5 s); right voice | 1 h (picker) + training on a teammate's GPU | Samuel `experiments/dialect-id`; Benaja UI | wrong canton; picker as override |

**Not worth it:**
- Dialect → Standard German hop on the voice path (+0.3–0.8 s; `synthesis.md`).
- 70B per-sentence output guard (0.21/1.40 s).
- 70B 1-token checks in series.
- Fillers written by an LLM.
- Apertus for dialect ID (0/30).
- Audio while the caller speaks.
- Fillers longer than the expected wait.
- Switching the voice mid-call.
- A fourth model, or LoRA training, on the demo Mac (translation measured 3–8× slower under load).
- Word-level streaming TTS: Piper at 0.2 s per sentence is already off the critical path.
