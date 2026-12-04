# Architecture

How Cassie, the CSS voicebot, turns a caller's Swiss German question into a spoken answer in the caller's own dialect. This is the team layout agreed on 4 Dec 2026 ([original whiteboard](hackathon/ideation/realtime/whiteboard.jpg)).

![Cassie voice pipeline](docs/architecture.svg)

## One turn

1. **The caller speaks** Swiss German, in any of 8 dialects (AG, BE, BS, GR, LU, SG, VS, ZH).
2. **Two things start on the same audio:**
   - **STT** turns the speech into **Standard German text**. The Swiss German Whisper model translates while it transcribes, so dialect words are gone after this step.
   - **Dialect / language detection** estimates a probability per dialect. Because the STT text no longer shows the dialect, this has to come from the audio or from what we already know (the canton in the myCSS profile, a picker in the UI).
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
- **Never leave silence.** An instant acknowledgement plays when the caller stops talking; the screen shows that Cassie is thinking.

## Speed

How fast this can be, and what to change, is being worked out in [`hackathon/ideation/realtime/`](hackathon/ideation/realtime/): six independent proposals (Opus, Astra and Neon, two each) and a synthesis that compares this layout with the code on each branch. The numbers we already have:

| Step | Measured |
|---|---|
| Instant filler clip (pre-rendered, per dialect) | 0 ms |
| Request check, few-shot 8B, in parallel | 0.14 s median / 0.26 s p90 |
| Response check per sentence, few-shot 8B | 0.12 s / 0.21 s |
| Translator 1.5B per sentence (M4, MLX INT4) | ≈ 0.25 s (4B ≈ 0.75-0.9 s) |
| Idle to first dialect audio, translator runtime bench | ≈ 3.7 s |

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
