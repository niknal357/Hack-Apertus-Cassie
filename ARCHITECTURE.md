# Architecture

How Cassie, the CSS voicebot, turns a caller's Swiss German question into a spoken answer in the caller's own dialect. This is the team layout agreed on 4 Dec 2026 ([original whiteboard](hackathon/ideation/realtime/whiteboard.jpg)).

![Cassie voice pipeline](docs/architecture.svg)

## One turn

1. **The caller speaks** Swiss German, in any of 8 dialects (AG, BE, BS, GR, LU, SG, VS, ZH).
2. **Two things start on the same audio:**
   - **STT** turns the speech into **Standard German text**. The Swiss German Whisper model translates while it transcribes, so dialect words are gone after this step.
   - **Dialect / language detection** estimates a probability per dialect. Because the STT text no longer shows the dialect, this comes from what we already know (the canton in the myCSS profile, a dialect chip in the UI), decided before the first answer and kept for the call. A classifier on the audio can refine it later, between turns ([speed plan](#speed), decision 1).
3. **The Standard German text goes three ways at once:**
   - **RAG** finds the CSS source cards for the question.
   - The **request checker** looks for emergencies and medical questions, in parallel with the answer. It can stop the answer and hand over.
   - **Apertus v1.5 70B** reads the question with the sources. Code routes and does every calculation; the model never does arithmetic.
4. **The Standard German answer goes three ways:**
   - **Animations / visuals:** orb, live captions, cost cards on screen. The Standard German text is the authoritative version.
   - The **response checker** clears each sentence before it is spoken.
   - The **translator** turns each sentence into the caller's dialect.
5. **TTS** speaks the dialect sentences one by one, in a voice for that dialect. The caller hears only dialect: the Standard German voice was dropped.

The dialect probabilities feed both the translator (which dialect to write) and the TTS (which voice to use), so the two always agree.

## Who builds what

| Part | Owner | Where | Status |
|---|---|---|---|
| Browser audio (speech detection, echo guard, talk-over), STT, TTS | Sy101 | branch `demo-one-local-stt`: `demo-one/backend/main.py`, `demo-one/docs/{architecture,audio,protocol}.md` | working demo. TTS is ElevenLabs as a stand-in, to be replaced with a dialect voice |
| Backend: transcript in, checked sentences and cards out (reader, router, calculator, writer, per-sentence checker, RAG over source cards) | Samuel | branch `css-harness`: `css_contract/`, `css_harness/`, `css_deps/`, `harness_lab/` | working, with a test lab |
| Dialect / language detection | Samuel | branch `t3/c29d9263`: `experiments/dialect-id/README.md` | in progress. Apertus cannot classify dialect from audio. Plan: profile canton + UI picker, then a small classifier on the Whisper encoder |
| Request and response checks (emergency, medical advice) | niknal | `experiments/arch-bench/` (main), `results/guard_REPORT.md` | measured. The input check runs in parallel with the answer; the output check runs per sentence |
| Translator (Standard German → 8 dialects) and the dialect voice runtime | Benaja | `translation/` (main), training kit `translation/train_gpu/` | data and GPU kit ready, training on teammates' GPUs |
| UI: voicebot element, orb, captions, cards | Benaja | `src/mycss-mock/` (main) | working |

## Rules everyone builds to

- **Standard German is the working language.** STT output, the 70B, the checks, RAG and the screen all use Standard German. Only the last two steps (translator, TTS) are in dialect.
- **Code calculates, the model reads and writes.** Every amount comes from code (`css_harness/calc.py`). The translator's number guard makes sure no digit changes on the way to speech.
- **Checks never block the fast path without a reason.** The request check runs at the same time as the answer. The response check runs on each sentence while the next one is generated.
- **One dialect per call.** It is decided early in the call and then kept, so the voice does not switch mid-call. The caller can correct it.
- **Stream sentences, never whole answers.** Each stage hands on one sentence at a time, so the first sentence plays while the rest is still being written.
- **Never leave silence.** An instant dialect acknowledgement plays when the turn is confirmed (skipped if the answer is already there); the screen shows that Cassie is thinking.
- **Prepared sentences are voiced in advance.** Fixed texts, topic explanations and handovers exist per dialect as reviewed WAVs; calculation sentences are dialect templates with code-filled amounts. The live translator is for what the 70B writes freely.

## Speed

Six independent proposals (Opus, Astra and Neon, two each) and their synthesis are in [`hackathon/ideation/realtime/`](hackathon/ideation/realtime/synthesis.md).

![Latency today vs target](docs/latency.svg)

**Today** the parts glued together as they are give the first sound after ~3 s and the first real word after ~4.5 s. Most of it is waiting in series: a 750 ms silence hold, an STT pass that starts only after it (two encoder passes), the 70B waiting for an 8B "thinking phrase" and its TTS, and the harness holding back written sentences until all are done. **Target:** first sound ~0.45 s, first real word ~2.1 s (≈ 1.1 s with streaming STT), +1 s when the 70B writes the answer.

| # | Change | Owner | Saves |
|---|---|---|---|
| 0 | Measure with the 10 CSS clips on the real demo setup | all | – |
| 1 | Drop the 8B thinking phrase and the wait for it; dialect filler from browser memory at commit | Sy101, Samuel, Benaja | first sound 3 s → 0.45 s |
| 2 | Warm gateway connection and models at call start | Samuel, Sy101, Benaja | ~1 s on the first question |
| 3 | One STT pass, greedy, warm on the GPU (Flix if it keeps the amounts right) | Sy101 | 0.3–1.2 s |
| 4 | `bridge.py`: demo-one audio → harness → dialect voice → player | Sy101, Benaja | one path, no Standard German audio |
| 5 | Adaptive end of speech (400–900 ms) + early `stable` transcript | Sy101 | 0.2–0.5 s + early read |
| 6 | Stream the 70B writer sentence by sentence | Samuel | 1.5–2.5 s on writer turns |
| 7 | Prepared sentences translated, reviewed and voiced per dialect in advance | Benaja, Samuel | 0.25–0.45 s, safer legal text |
| 8 | Regex + 8B check in parallel (70B check: team decision) | Samuel, niknal | 0.5–3 s at p90 |
| 9 | Human barge-in: duck, don't cut on "mhm", resume, report what was heard | Sy101 | no false resets |
| 10 | Streaming STT with partials (last, riskiest) | Sy101 | 0.7–1.2 s |

**Decisions for the team:**
1. The dialect is a session setting: profile canton + UI chip, kept for the call; audio detection only later and only between turns.
2. Request check: 8B + regex for speed vs the 70B for recall. Suggested: run both, OR the flags, let a late 70B flag still hand over. Samuel and niknal decide.
3. Benaja's voicebot element is the UI; port Sy101's three audio services into it (both Angular).

Measured so far:

| Step | Measured |
|---|---|
| Instant filler clip (pre-rendered, per dialect) | 0 ms |
| Request check, few-shot 8B, in parallel | 0.14 s median / 0.26 s p90 |
| Response check per sentence, few-shot 8B | 0.12 s / 0.21 s |
| Translator 1.5B per sentence (M4, MLX INT4) | ≈ 0.25 s (4B ≈ 0.75-0.9 s) |
| Piper, one sentence | ≈ 0.17-0.19 s |
| 70B time to first token, warm / cold connection | 0.39 s / 1.53 s |

<details>
<summary>Editable diagram (Mermaid)</summary>

The sketch above is generated by [`docs/architecture_sketch.py`](docs/architecture_sketch.py). The same graph in Mermaid:

```mermaid
flowchart TD
  caller([Caller speaks Swiss German]) -->|audio| stt[STT<br/>Swiss German Whisper → Standard German]
  caller -->|audio| did[Detect dialect / language<br/>probabilities]:::wip
  stt -->|text| rag[RAG<br/>CSS source cards]
  stt -->|text| req[Request checker]:::check
  stt -->|Standard German| llm[Apertus v1.5 70B<br/>code routes and calculates]
  rag -->|sources| llm
  req -.->|ok / hand over| llm
  llm -->|text| vis[Animations / visuals]
  llm -->|text| resp[Response checker]:::check
  llm -->|Standard German| tr[Translator<br/>Apertus 1.5B / 4B + LoRA]
  resp -.->|ok per sentence| tr
  did -.->|dialect probabilities| tr
  did -.->|dialect probabilities| tts
  tr -->|Swiss German| tts[TTS<br/>dialect voice]
  tts -->|audio| out([Caller hears + sees])
  vis -->|screen| out
  classDef wip stroke-dasharray: 5 5
  classDef check fill:#FFF3DE,stroke:#C2780A
```

</details>
