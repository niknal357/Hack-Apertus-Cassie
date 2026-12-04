# Fast and human: synthesis of six proposals (4 Dec 2026)

Six agents worked independently from the same [brief](brief.md): two each from Opus, Astra and Neon. One of each pair focused on the critical path in seconds, the other on human feel and on wiring the branches together. Their full proposals: [opus-a](opus-a.md), [opus-b](opus-b.md), [astra-a](astra-a.md), [astra-b](astra-b.md), [neon-a](neon-a.md), [neon-b](neon-b.md). This page keeps what most of them agree on, settles or flags where they differ, and ranks the changes.

![Latency today vs target](../../../docs/latency.svg)

## Where the time goes today

All six land in the same place. Gluing the branches together as they are now, the caller hears the **first sound after ~3 s** and the **first real answer word after ~4.2–5.5 s** (warm). That rises to 6.5–9 s when the gateway is busy, STT runs on the CPU, or the 70B writes the answer. Most of that time is **waiting in series, not model speed**:

| Cause | Where | Cost |
|---|---|---|
| End of speech: silence held for 750 ms before anything starts | `demo-one/docs/audio.md`, `voice-session.service.ts` | 0.75 s |
| Whole-utterance upload, then STT with two encoder passes (`detect_language`, then `transcribe` with `beam_size=5`, `vad_filter=True`) | `demo-one/backend/main.py:603-607` | 1.2 s on a GPU, 2–5 s on the M4 CPU |
| The 70B waits for the 8B "thinking phrase" **and its TTS** to finish | `main.py:832`, `await asyncio.wait_for(asyncio.shield(fast_task), 4)` | 0.3–1.4 s |
| The harness collects **every** sentence the 70B writes before the first one is spoken | `css_harness/session.py`, `_write_plan` | 1.5–2.5 s on writer turns |
| The harness can start reading while the caller pauses, but never does: demo-one sends only one final transcript | contract `partial/stable/final` vs demo-one | 0.5–1 s lost |
| 70B check call in parallel with the reader: on a busy gateway its p90 is the turn's p90 | `css_harness` `_guard`, `guard_REPORT.md` | 0.5–3 s at p90 |
| Cold gateway connection and cold models on the first question | `css_deps/llm.py`; MPS first-load stall | ~1.1 s (1.53 vs 0.39 s measured); far more on a cold model |

The translator and Piper are a small part (≈ 0.25 + 0.2 s per sentence).

**The finding that changes the plan:** in Samuel's dev set, **118 of 119 turns** are answered from prepared sentences: fixed legal texts, topic explanations, calculation templates, medical and emergency handovers (`dev_all.jsonl`; only `explain.writer` uses the 70B as writer). Those sentences can be translated, checked by a native speaker and **voiced in advance per dialect**. Then most turns need no live translation and no live TTS for their first sentence. Caveat: the dev set leans towards edge cases (35 medical, 9 emergency), so measure the writer share on the 10 official questions.

## Target

| | Today | Target, safe for Saturday | Stretch (streaming STT) |
|---|---|---|---|
| First sound (dialect "mhm") | ~3.0 s | **~0.45 s** | ~0.45 s |
| First real word, prepared or calculated answer | ~4.5 s | **~2.1 s** | **~1.1 s** |
| First real word, 70B writes the answer | 6.5–8 s | ~3.1 s | ~2.1 s |

Estimates, built from measured parts. Measure them on the demo machine (rank 0 below).

**The principle (all six):** start working at the first sign of an end; start speaking only when the turn is confirmed. Early work computes but never talks.

## Ranked changes

Ranked by seconds saved per hour of work. The number of agents that proposed each change is shown in brackets.

| # | Change | Owner, files | Saves | Effort | Risk |
|---|---|---|---|---|---|
| 0 | **Measure first.** Play the 10 CSS clips into the real speaker/mic setup and log time to first sound, first answer word, false cuts and wrong amounts, warm and cold separately (2) | everyone, small script | enables everything | 1 h | none |
| 1 | **Drop the 8B thinking phrase and the 70B's wait for it.** Play a pre-rendered dialect filler from browser memory the moment the turn is confirmed; skip it when the answer is ready within ~0.6 s; drop the harness's Standard German "Einen Moment bitte." (6) | Sy101 `main.py` `fast_layer`/`deep_layer`; Samuel `ack_ms`; Benaja `fillers.py` | first sound 3 s → 0.45 s; answer −0.3–1.4 s | 1 h | low |
| 2 | **Warm everything at call start**: one keep-alive gateway client with a ping every ~20 s, STT and translator models loaded and run once, voices loaded (4) | Samuel `css_deps/llm.py`; Sy101 STT; Benaja `translator.py`, `tts.py` | ~1.1 s on the first question, more if a model is cold | 0.5–1.5 h | low |
| 3 | **One STT pass**: no separate `detect_language` (use `transcribe`'s language probability), `beam_size=1`, `vad_filter=False`, warm on the GPU/MPS. Use the Flix model if it keeps amounts and negations correct on the 10 clips (benchmark: Flix 95 % key facts, gcoli turned 1000 into 100 on Q9) (4) | Sy101 `main.py:595-619` | 0.3–1.2 s (up to 2.5 s vs the CPU) | 0.5–1.5 h | medium: re-check amounts |
| 4 | **The bridge**: one ~200–300 line module. demo-one WebSocket and audio → harness `Transcript` events → `session.events()`: `Card` → UI at once, `Say` → dialect clip cache or `dialect_voice` → player, `Cancel` → `SpeakJob.cancel()`, browser interrupt → `Playback(heard)` (6) | Sy101 + Benaja, new `bridge.py` next to `demo-one/backend/main.py`; Samuel's contract unchanged | removes the second backend, ElevenLabs and every Standard German audio path | 2.5–3 h | medium (card mapping) |
| 5 | **Adaptive end of speech**: 750 → ~400–550 ms after a complete question, 600–900 ms after "und", "aber", "äh" or a number; send a `stable` transcript at 250 ms of silence so the harness starts reading (6) | Sy101 `voice-session.service.ts` (`redemptionMs`), bridge | 0.2–0.5 s, plus the harness's early read | 1–2 h | medium: cutting the caller off |
| 6 | **Stream the 70B writer**: speak each sentence as soon as it passes `check_written`; the gate still runs before sentence 1 (6) | Samuel `session.py` `_write_plan`, `writer.py` | 1.5–2.5 s on writer turns | 1–2 h | medium (source line, `allowed` numbers per sentence) |
| 7 | **Pre-translate and pre-voice the prepared sentences** (`texts.py` FIXED + TOPICS, handovers) per dialect, native-reviewed. Calculation sentences become reviewed dialect templates with the amounts filled in by code (`translate=False`), then Piper (4) | Benaja, `texts.py` → dialect table + WAV cache; Samuel `texts.py` ids | 0.25–0.45 s per first sentence; no translator risk on legal text | 1.5–2.5 h | low; needs native review |
| 8 | **Fast check path**: regex + niknal's few-shot 8B check in parallel with the reader (0.14/0.26 s). Disputed, see below (4 for, 2 against) | Samuel `session.py` `_guard`; niknal `guard_bench.py` | 0.5–3 s at p90 under load | 0.5–1 h | medium: recall 0.86 vs 0.93 |
| 9 | **Barge-in that feels human**: keep Sy101's echo guard and talk-over detector; on suspected talk-over turn the voice down instead of muting; a "mhm" or "ja" never cuts (≥ 2 words or ≥ 500–700 ms does); after a false alarm resume 250 ms earlier; send what was actually heard to the harness (6) | Sy101 `audio-playback.service.ts`, `echo-detector.ts`; bridge | no false resets | 1 h | low |
| 10 | **Streaming STT**: PCM frames during speech, partial decodes, only the tail decoded at the end; feeds the harness's early read. Last, because it competes for the M4 GPU and can flicker (6) | Sy101 + bridge | another 0.7–1.2 s | 3.5–5 h | high |

### Human feel, in one list

- **Turn-taking:** think at 250 ms of silence, talk at 400–900 ms depending on how the sentence ended. If the caller starts again during the filler, stop it at once and drop the early work.
- **Fillers:** at most one per turn, ≤ 0.6 s, 3–4 variants per kind per dialect, never the same twice in a row. Pick the kind from the harness's route once it is known ("rechne" only for a real calculation, "verbinde" only for a handover). Never play a filler before an emergency handover.
- **First sentence short, result first** ("Du zahlsch 370 Franke."), then the explanation. Numbers spoken as words (`tts_normalize`). Piper slightly faster (`length_scale` ≈ 0.92), short breath pauses between sentences.
- **The screen covers the wait:** the orb switches to thinking the moment the turn is confirmed; cost cards appear **before** the sentence that explains them (the harness already emits `Card` first; cut demo-one's 0.8 s card delay to ~0.25 s); captions highlight per sentence (word timing does not match dialect audio); the orb moves with the actual output level.

## Decisions for the team

1. **The dialect box on the whiteboard becomes a session dialect, decided before the first answer (all six).** Use the canton from the myCSS profile plus a one-tap dialect chip in the UI, then keep it for the whole call so translator and voice always agree. Apertus cannot detect the dialect from audio (0/30, Samuel's test). A small head on the Whisper encoder output, trained on STT4SG-350, can come later as a background suggestion that only switches the voice between turns and only when very confident (> 0.75). The text arrow on the whiteboard helps detect the **language** (French, Italian, English), not the dialect, because STT outputs Standard German.
2. **Request check: 8B or 70B?** Four agents say to use regex + few-shot 8B in parallel (much faster p90). The two Astra agents say to keep the 70B verdict authoritative until the 8B is validated, because the 8B's recall is lower (0.86 vs 0.93). Suggested compromise: run both, combine with OR ("flags only add"). Release the first sentence on regex + 8B + reader; a late 70B flag can still cut the answer and hand over. **Samuel and niknal decide.**
3. **UI: Benaja's voicebot element is the face; Sy101's audio code is the ears.** Only demo-one's frontend has microphone, VAD, echo guard and talk-over detection today. Both are Angular, so port the three services (`voice-session.service.ts`, `audio-playback.service.ts`, `echo-detector.ts`) into `src/mycss-mock/projects/voicebot-element` instead of rewriting them.
4. **Translator role shifts.** If the prepared sentences are voiced in advance, the live translator mostly handles 70B-written answers (rare) and the offline pre-translation. Keep the 1.5B (≈ 0.25 s); do not load the 4B next to Whisper on the 16 GB M4.
5. **ElevenLabs goes.** The caller hears only dialect from our own voices (Piper SwissDial for the demo; it is CC BY-NC, see the speech benchmark for commercial options).

## Do not, before Saturday

- Detect the dialect from audio on the hot path, or with Apertus.
- Put a 70B check in series in front of every sentence (0.21 s median, 1.4 s p90, worse under load).
- Let any Standard German reach the speaker, including fallbacks: use a dialect clip or a dialect handover instead.
- Generate fillers with an LLM, add a vector database, or add a fourth model on the M4.
- Train on the M4 during the demo (3–8× slower inference measured).
- Speak before the turn is confirmed.
