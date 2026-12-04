# From the caller’s last word to Cassie’s first answer

For Saturday, put Sy101’s microphone and player around Samuel’s harness. Give the harness one output queue and let Benaja’s dialect runtime voice each approved sentence. The largest repeatable saving comes from recognizing speech while the caller is speaking. The cheapest saving is to remove the wait for the thinking phrase. A cached, checked answer can then beat the acknowledgement to the speaker.

## 1. Where the seconds go today

Start the clock at the acoustic end of the caller’s last word. Stop it at the first audible word conveying an answer, clarification or handover. Record the first acknowledgement separately. These branches implement different paths. **M** below means a repository measurement or reported machine timing, **C** a code setting and **E** an estimate. There is no integrated microphone-to-dialect-speaker measurement.

| Elapsed step | Sy101’s running demo on the local-STT branch |
|---|---|
| End detection and upload | **0.75 s C** below Silero’s threshold, quantized in 32 ms frames. The browser then encodes the whole utterance as 16 kHz mono WAV and base64 JSON. Allow **0.02–0.12 s E** on a good LAN, depending on duration. |
| STT | Language detection, then beam-5 transcription, collected to completion under a single lock. The README reports **~1.2 s M** per question on NVIDIA. The Mac would use the slower CT2 CPU path. No partial reaches the answer core. |
| Plan and acknowledgement | An 8B router (**~0.4 s M** on nine probes) runs beside a fast phrase model and its remote ElevenLabs synthesis. After routing and calculation, `deep_layer` waits up to **another 4 s C** for that phrase before starting the 70B. On an ordinary turn allow **~1.0 s E** for the slower parallel leg, including acknowledgement synthesis. |
| Answer and playout | Benaja measured **0.39 s warm / 1.53 s cold M** to the first 70B token and **0.50 s M** more to the first sentence on a different prompt and endpoint. Use these as proxies. Sy101 waits for a sentence boundary after ≥20 characters, fetches its entire MP3 (**0.25–0.80 s E**), then sends it to the browser to decode/play (**0.04–0.12 s E**, wired speaker). The fast phrase may still occupy the player. |

A worked warm turn gives **3.06 s to acknowledgement** (0.75 + 0.05 + 1.20 + 1.00 + 0.06), and **4.35 s to answer** (0.75 + 0.05 + 1.20 + 1.00 + 0.39 + 0.50 + 0.40 + 0.06), or later if the phrase and configured inter-clip gap finish later. These are estimates for Sy101’s existing voice, without a dialect translation step. Remote call timings include network and service time.

Benaja’s separate benchmark budgets **3.7 s** from available utterance through batch STT to ready dialect PCM. Its idle components are 2.3 + 0.4 + 0.5 + 0.3 + 0.2 s. Adding Sy101’s endpoint, LAN and playback gives **~4.6 s E**, before adding a harness. Its “0 ms” filler is a **0.3 ms file read M**. Loaded translation took **0.6–2.5 s M** per sentence and Piper **0.16–0.50 s M** outside a swap storm. Pipelining sentence two hides later gaps only.

Samuel’s measured text path is faster for prepared answers. Across 238 dev rows, `first_deep_say_after_final` is **0.75 s median / 1.90 s p90 M**. Swiss German calculation case Q2 took **0.953 and 1.875 s M**. A batch-input integration with NVIDIA STT would therefore give **~3.46–4.39 s E** for those two cases (0.75 + 0.05 + 1.20 + Q2 + 0.25 translation + 0.20 Piper + 0.06 playback). This assumes a warm adapter and no queued filler. The reader and medical classifier run together. The reader needs complete JSON, so adding a separate TTFT would count part of it twice. On uncommon writer routes, `writer.write` yields checked lines, but `_write_plan` collects them all. That delays the first `Say` until the writer finishes or times out.

## 2. What should be on the critical path

Stream timestamped 16 kHz PCM over the existing WebSocket. Keep one warm recognizer on the demo GPU host. Decode overlapping windows during speech, reconcile consecutive hypotheses, and send full-text `partial/stable/final` updates with increasing sequence numbers. Keep a bounded queue with the newest audio and prioritize the final tail. A stream of packets alone saves only the upload. The recognizer must produce useful text before the endpoint.

Let the consented, sanitized transcript drive local source-card lookup, the 70B reader and the independent request check concurrently. Reuse the harness’s 250 ms pause, six-word minimum and bounded speculations. A partial cannot release a fact. At final, require a matching cleaned hypothesis, session context and source revision. A late “nicht erreicht” or corrected amount invalidates dependent results. Code chooses the route and calculates. Prepared German sentences cover routine routes. For open explanations, stream a short, self-contained first German sentence with its source ID, perform grounding and sentence checks, and release it immediately. Maintain the calculation card’s required ordering and send `last` exactly once.

| Step after the last word | Warm demo budget, seconds E |
|---|---|
| Confirm turn and final transcript | **0.25–0.35** endpoint on completed thoughts, **0.55–0.75** on hesitation. Target **0.15–0.35** for final ASR tail including uplink, concurrent with endpoint. Final at the later event. |
| Reader, request check, retrieval, arithmetic | **0–0.20** residual on a matching early read, plus **0.01–0.03** for local checks/route. On a miss, budget **0.75–1.90** using harness dev timings as a proxy, longer under load. |
| Produce first answer sentence | Prepared German line **~0**. Writer adds **~0.6–1.1** for warm TTFT, short cited line and parallel grounding gate. A failed gate selects the reviewed fallback. |
| Check and voice it | Exact reviewed German/dialect/audio mapping **~0.01** to select. Dynamic line uses **~0.25–0.35** translation plus **0.16–0.25** synthesis. Private translation can overlap an output check. Release only after every required verdict and number check. |
| Wire and speaker | **0.03–0.09** for first audio delivery, scheduling and leading silence on the demo device. Predecode fixed clips and unlock audio on call start. |

**Expected on a confident endpoint and speculation hit:** first sound **~0.28–0.45 s**, either the answer itself or a short neutral acknowledgement after final. First real word **~0.30–0.70 s** for a reviewed cached sentence, **~0.7–1.3 s** for a dynamic prepared sentence, **~1.3–2.4 s** for a streamed writer sentence. With a changed final, a dynamic prepared answer can take **~1.5–3.0 s**. These are engineering targets. Gateway congestion, a fading filler or an ambiguous pause can extend them.

## 3. How the caller experiences the wait

Keep the orb listening during a hesitation. A completed question plus a quiet tail can commit early. A trailing conjunction, unfinished amount or continued voicing keeps the floor open. After final, skip the filler when an approved answer is ready. Otherwise use one short, native-reviewed acknowledgement in the selected voice. Reserve “I’ll calculate that” for a confirmed calculation. Give an emergency handover priority over every filler. Rotate clips across turns, keep a short natural breath between clauses, and record a short ending where playback can fade gracefully. The existing 0.9–2.3 s clips can otherwise delay a faster answer.

Keep the listening transcript visually provisional. Show the checked German caption and sourced amounts with their sentence, animate the orb from actual output level, and synchronize word highlighting with playback. On suspected talk-over, duck promptly and preserve microphone pre-roll. Use Sy101’s echo verification and distinguish “mhm” from a real interruption. Resume on false alarm. On confirmed interruption stop scheduled audio locally, cancel synthesis and reject late frames by turn and sequence. Send the heard prefix through `Playback` so Samuel can resume accurately.

## 4. Four ownership boundaries

- **Sy101, audio.** Keep VAD, echo detection, WebSocket and one playback clock. Replace the demo’s fast/deep orchestration with a harness adapter. Use the privacy-filter and answer-fixes branches as regression cases. Compare Flix against the deployed gcoli on amounts and negation before a model change. The speech benchmark gives Flix 4/5 critical facts. Running both recognizers per turn spends compute the final tail needs.
- **Samuel, decisions.** One harness owns request routing, code arithmetic, prepared German, writer and handovers. Its local BM25 card index supplies RAG. Pass `Card/Say/Cancel` to the client and `Playback` back. Let niknal’s UI render the same card values as myCSS. Keep generated pictures off the answer’s gateway queue.
- **niknal, checks.** Integrate at the existing request and sentence boundaries. The guard report measures 8B few-shot input at **0.14/0.26 s** median/p90 and output at **0.12/0.21 s**. Input recall was 0.74. The contract reserves safety decisions for the deep route. Keep its 70B verdict and local rules authoritative. Evaluate the 8B in shadow until a contract change and regression results justify using it. For generated sentences requiring a model verdict, the 70B output probe measured **0.21/1.40 s**. Its median fits under translation, its p90 adds roughly a second. Keep source and number checks on release.
- **Benaja, dialect and UI.** Resolve profile canton plus explicit picker at session start and share one dialect code between translator and TTS. Samuel’s audio-ID test scored 0/30 on 70B. Defer an encoder head to later. Map each checked `Say` directly to one clip. Guard all quantities, roles and negations. On translation failure or German echo use reviewed dialect wording or a dialect handover. The current runtime can speak its German fallback. Keep the authoritative German caption. Piper SwissDial is NC; the commercial benchmark identifies Pocket TTS with number-word normalization as a path needing dialect listening tests.

## 5. Ranked changes for the demo

Estimates rank midpoint seconds saved **per affected turn per engineer-hour**. Gains overlap. Rank 10 enables measurement across every route. S = Sy101’s `demo-one-local-stt`, H = Samuel’s `css-harness`, B = Benaja’s `main`, N = niknal’s `t3/medical-advice-guardrails`. File names below refer to the components described above.

| Rank | Change, owner and file | Seconds saved / hours ≈ s per hour | Main risk |
|---|---|---|---|
| 1 | Remove deep answer’s wait for generated filler, S `backend/main.py` | 0.4–1.4 / 0.5 ≈ 1.8 | Late filler arriving after answer |
| 2 | Shorten or skip occupied filler playback, S+B `audio-playback.service.ts`, `fillers.py` | 0.3–1.3 / 0.75 ≈ 1.07 | Audible cut |
| 3 | Release first approved writer line, H `session.py`, `writer.py` | 0.8–2.4 / 2 ≈ 0.80 | Premature release or duplicate `last` |
| 4 | Warm adapter, chosen voice and gateway during call setup, B+H `translator.py`, `tts.py`, `css_deps/llm.py` | 0.6–1.4 / 1.5 ≈ 0.67 on cold calls | Memory pressure |
| 5 | Adaptive endpoint, S `voice-session.service.ts` | 0.35–0.50 / 1 ≈ 0.43 | Splitting natural pauses |
| 6 | Cache reviewed first sentences by exact text, dialect and version, B+H `pipeline.py`, `texts.py` | 0.35–0.55 / 1.5 ≈ 0.30 | Stale content or wrong voice |
| 7 | Send rolling PCM and decode during speech, S `voice-session.service.ts`, `backend/main.py` | 0.7–1.1 / 4 ≈ 0.23 | Incorrect final amounts |
| 8 | Feed partials to existing speculation, S+H `main.py`, `session.py` | 0.25–0.85 / 2.5 ≈ 0.22 | Obsolete reads, gateway saturation |
| 9 | Overlap required sentence check with private translation, N+B `guard_bench.py`, `pipeline.py` | 0.12–0.25 / 2 ≈ 0.09 | Unapproved audio escapes |
| 10 | Stamp last voiced frame and actual answer playback, S+H `audio-playback.service.ts`, `session.py` | 0 direct / 1 | Counting filler or leading silence |

Instrument first despite its zero direct saving. Replay the ten challenge clips plus mid-number pauses, revised negation and barge-in on the actual demo speaker. Report first sound, first answer word, false cuts, speculation hits and incorrect amounts, with warm and cold runs separate. Use acoustic loopback to validate the browser clock. Skip dialect-classifier training, another vector database and token-by-token speech before Saturday.

Timing sources include S `demo-one/README.md`, `docs/audio.md`, `backend/main.py`, H `css_harness/evals/results/dev_all.jsonl`, and B `translation/runtime/README.md`, `experiments/arch-bench/results/guard_REPORT.md`. The ten-clip comparison is in `hackathon/partners/css/speech-benchmark/README.md` on `docs/stt-tts-commercial-benchmark`.
