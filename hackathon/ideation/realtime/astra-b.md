# Let Cassie yield the floor, then answer in the caller’s dialect

Connect Sy101’s player to Samuel’s harness. The harness owns facts and handovers. The browser manages the floor. Target **0.32–0.62 s from the last phoneme to an acknowledgement** and **0.5–1.2 s to the first useful word on a prepared-answer hit**. These estimates assume warm models and incremental STT.

## 1. What a caller waits for today

| From the caller’s last phoneme | Evidence and order |
|---|---|
| Detect the endpoint and upload | After 750 ms below threshold on 32 ms frames, the browser uploads one 16 kHz mono WAV as base64 over WebSocket. Allow 30–150 ms for encode, LAN transfer and dispatch on a short question (estimate). No reader can start during speech. |
| Recognize the question | Local-STT branch reports ~1.2 s/question for gcoli on Windows/NVIDIA. It detects language, then decodes with beam 5 under a lock. On the M4, the separate benchmark puts Flix at 2–3 s/clip. |
| Start the answer | Sy101 launches an 8B phrase and an 8B JSON plan concurrently. Routing measured ~0.4 s on nine probes. After routing/calculation, the deep layer waits up to **another four seconds** for the phrase task, including ElevenLabs synthesis, before starting the 70B. Source passages go in the prompt. The 70B streams, but speech waits for a sentence boundary. Benaja measured 0.39 s warm / 1.53 s cold to first token, then ~0.5 s to a complete sentence. These include the gateway trip. |
| Make it audible | Sy101 starts MP3 synthesis per sentence, emits in order, and the browser decodes and plays behind any phrase already speaking. Budget 0.2–0.7 s for each remote synthesis and 0.04–0.15 s for delivery/playback start (estimates). An illustrative warm turn is 0.75 + 0.08 + 1.2 + max(0.4, 0.8 for phrase and synthesis) + 0.39 + 0.50 + 0.40 + 0.08 = **4.2 s**, plus any remaining phrase playback. The first sound in this example is ~2.9 s and the spoken answer is Standard German. |

Integrated dialect latency is unmeasured. Benaja’s **3.7 s** idle projection starts with captured audio, then adds STT 2.3, direct 70B 0.4 + 0.5, translation 0.3 and Piper 0.2 s. Adding Sy101’s endpoint and the illustrative transfer/playback gives **~4.6 s** before any filler obstruction or harness work. The loaded projection was 4.3–6.2 s before those additions. Filler file read took 0.3 ms. Samuel measured 0.77 s median / 1.9 s p90 from final text to **TurnDone** on dev cases with no early read. Sy101’s answer-fixes scoreboard measured 0.5 s median to the first answer sentence with speech disabled.

## 2. Budget the first useful word

| Warm path, proposed | Timing assumption |
|---|---|
| While listening | Send numbered 80–120 ms PCM packets on the open socket. One warm Whisper worker decodes overlapping windows and revises the uncommitted tail. Feed full-text partials and stable prefixes. After six words and a 250 ms pause in updates, the harness can start its sanitized 70B reader and input check. Buffer possible split identifiers locally before any speculative gateway call. Search the local source index concurrently. |
| Finish listening | Confident endpoint at 0.30–0.45 s. Target final ASR tail available by 0.25–0.55 s from last phoneme, including transport. Commit at the **later** of those times. Ambiguous endings keep the longer window. On final, reuse only a matching cleaned reading with unchanged session context. Changed amount or negation invalidates it. |
| Acknowledge or answer | After final, allow 20–70 ms for a predecoded browser clip to start. Skip it if substantive audio is ready. For a prepared hit, budget 0–0.15 s residual reader/input guard, 0.01–0.03 s routing, calculation and local checks, then a 0.12–0.21 s sentence guard (measured median/p90). Overlap the latter with approved-template audio preparation. |
| Speak | Fixed reviewed audio starts in 0.02–0.07 s locally. For dynamic amounts, budget 0.15–0.40 s to first playable Pocket PCM **as a target**; the benchmark measured 0.36× real time for full clips, not startup. Overlap with the sentence guard, keep PCM private until cleared. Allow ~0.03–0.10 s for delivery and device output. The prepared-path **0.5–1.2 s** assumes any acknowledgement ends at a natural boundary within that budget. |
| Write when needed | After routing, request one short, self-contained German sentence with a source ID on its first line. Run the grounding gate alongside the writer. Budget ~0.4 s warm TTFT + 0.2–0.5 s generation, 0.25–0.5 s local translation, then audio. Expect **~1.4–2.8 s** on a matching early read and a quiet gateway. A missed early read adds roughly 0.5–1.5 s (estimate). Cold, congested and corrected turns can take longer. |

Keep the hosted 70B for understanding and free composition. Code computes in Rappen. Render approved fixed dialect lines ahead of time. For variable amounts use reviewed sentence frames, validate slots against the calculation card, then spell numbers for Pocket. Translate other checked sentences with one resident LoRA. Queue sentence N+1 while N plays. Use Pocket for the commercial runtime per the team’s licence decision. Its German voice can read dialect spelling, but native accent remains unverified. Consider matched native recordings for fixed lines. Existing Piper timings and NC filler assets belong to the prototype comparison.

## 3. How the conversation should feel

A pause after “mini Franchise isch …” is the caller searching for a number. Keep the orb listening, retain the 300 ms pre-roll, and let Cassie prepare silently. For a stable, complete question use the shorter endpoint. For a trailing conjunction, unfinished amount, noisy final frames or restarted speech use 650–900 ms (proposed). Reset the timer on resumed speech. Allow tap-to-finish. Show sanitized stable text and withhold unresolved identifier fragments. Move the orb into thinking on final and pulse it to actual playback.

Select one voice at session start. A saved explicit preference wins, then an editable suggestion from profile canton when available. The current profile contract provides a preferences map and no canton field. Offer the picker before the first question, with a visible session default for anonymous callers. Allow one-tap correction. Freeze the choice for the current turn across acknowledgement, translator, number pronunciation and TTS. Preserve French as French when recognized. Uncertain first-turn language gets a neutral “mhm” when eligible. Samuel’s audio test had 0/30 correct 70B dialect classifications. A future calibrated Whisper-encoder head may suggest a change between turns; it should never hold playback or silently override a selection.

Use one acknowledgement scheduler. Play a short, native-reviewed “mhm” on an ordinary slow turn. Save “i luege …” for an actual lookup, “i rächn(e) …” for confirmed calculation, and transfer language for a committed handover. Skip pleasantries for emergencies. Use one clip at most, remember the last two choices, and let several turns go straight to the answer. The current 0.9–2.3 s clips can bury a ready answer. Record short alternatives with an audible resting point at 250–400 ms and match voice, register and level to the next sentence. Speak the figure and its unit together. During a longer wait, reveal the validated cost split or source beside the orb when available. Highlight the caption on playback, keep the card readable through a pause, and clear superseded figures on correction.

A listener’s “ja” needs no reply. Preserve Sy101’s echo calibration, immediate tentative mute after ~100 ms of suspicious speech, and rollback on false alarms. A tap always interrupts. Confirm real speech using echo evidence and the contract’s two-word/700 ms distinction, with explicit stop intent handled promptly. Stop locally, flush decoded and queued audio, cancel upstream work, and reject late packets by turn/sequence. Report the last fully heard phrase against its German source span. Across a dialect paraphrase, resume from a clause boundary if word alignment is uncertain. “Weiter” can then continue without skipping an unheard amount.

## 4. Minimal branch glue

Use one session per WebSocket. Replace Sy101’s fast/deep orchestration with `create_session`, pass `SessionStart`, revisions and `Playback` in, and adapt `Status/Card/Say/Cancel/TurnDone` out. Start with whole WAV → final as the integration fallback. Reuse the privacy-filter and answer-fixes regression cases. Benaja’s Whisper benchmark supplies comparison data; Sy101 owns the single live recognizer. Standard German STT already performs input normalization.

Own acknowledgements at the harness-to-player boundary using one fact-free fast event after final. Remove Sy101’s generated phrase, replace the harness’s 700 ms timer on this path, and suppress the runtime’s suggested second filler. Preserve `Say.seq`, numbers, source IDs and `fixed` through rendering. Cache clips by dialect, voice and approved text version. Feed each checked sentence directly to speech. Today `writer.write` yields lines, but `session._write_plan` collects them before emitting anything. Emit the source card and each approved sentence as soon as its checks clear, preserving final-sentence and cancellation semantics. For fixed legal text use a reviewed dialect equivalent keyed to its exact German version. On translation fallback, send the approved German text to screen and play a reviewed dialect repair line. Suppress the runtime’s current German-source speech fallback.

Keep one input decision and one output gate. The current contract reserves safety decisions for the deep route. Retain Samuel’s 70B guard alongside the reader for Saturday unless the team explicitly versions that contract and validates niknal’s few-shot 8B replacement on fresh cases. Preserve additive emergency rules and the reader’s flags. Place niknal’s sentence check inside the release gate alongside the deterministic checks, on the authorized route. The 0.12/0.21 s budget assumes approval for 8B. With the current deep route use 0.21/1.40 s median/p90, potentially adding ~1.2 s on tail turns. On unresolved checks use a reviewed fixed response. Render contract cards directly in the myCSS element. Disable its recorded example, retain the AI introduction, and keep generative UI off the audio path.

## 5. Ranked changes for the demo

Estimated seconds saved per affected turn per engineer-hour, by midpoint. Gains overlap. **S** = first sound, **A** = substantive word.

| Rank | Change and owner | Hours | Gain / hour | Main risk |
|---|---|---:|---:|---|
| 1 | Sy101 + Benaja, local-STT `backend/main.py` and main `fillers.py`: one cached acknowledgement | 1 | 1–2.5 s S/h | Clip queues ahead of answer |
| 2 | Benaja, main `pipeline.py`, `tts.py`: preload selected voice, translator and audio at session open | 0.75 | 0.5–1.7 s A/h on cold turns | M4 memory pressure |
| 3 | Samuel, css-harness `session.py`, `writer.py`: release first approved line | 2 | 0.4–1.0 s A/h on writer turns | Partial failure after first line |
| 4 | Sy101 + Samuel, local-STT `backend/main.py` → css-harness `session.py`: bypass duplicate planner and phrase wait | 2 | 0.2–0.7 s A/h | Missing playback feedback |
| 5 | Sy101, local-STT `voice-session.service.ts`: adaptive endpoint | 1.25 | 0.24–0.36 s A/h | Cuts hesitation |
| 6 | Sy101 + Samuel, same service and backend: stream frames, stable prefixes and revisions | 6 | 0.17–0.40 s A/h | Queue buildup or revised figures |
| 7 | Benaja, main `guard.py`, `pipeline.py`: reviewed first-line frames and number spelling | 2 | 0.12–0.25 s A/h | Dialect inflection |
| 8 | Samuel, css-harness `writer.py`: shorten opening line | 1 | 0.10–0.25 s A/h | Omits necessary assumption |
| 9 | niknal + Samuel, medical-advice-guardrails `guard_bench.py`, css-harness `checker.py`: overlap verdict with rendering | 2 | 0.05–0.11 s A/h | Premature audio release |
| 10 | Benaja + Samuel, main `voicebot.ts`, css-harness `events.py`: pin dialect and warm from picker | 1 | 0 s on current path | Canton mistaken for preference |

For rehearsal, timestamp acoustic end, final, first checked sentence, first sound and first substantive word at the player. Compare prepared/written and warm/cold turns separately. Replay a mid-number pause, “mhm”, a correction and an interruption on the actual phone. Count clipped endings, stale audio and incorrect figures alongside p50/p90. Defer classifier training, a second STT, token-by-token speech and a second visual-model request.

**Timing sources** include `demo-one/README.md`, `backend/eval/results/scoreboard.md` (answer-fixes), `css_harness/README.md`, `translation/runtime/README.md`, `experiments/arch-bench/results/guard_REPORT.md` and `hackathon/partners/css/speech-benchmark/README.md`.
