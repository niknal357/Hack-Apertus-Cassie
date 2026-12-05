# Architecture

How Cassie, the CSS voicebot, turns a caller's Swiss German question into a spoken answer in the caller's own dialect. This is the team layout agreed on 4 Dec 2026 ([original whiteboard](docs/hackathon/ideation/realtime/whiteboard.jpg)). The parts run together as one prototype: `./start.sh` at the repo root ([README](../README.md#run-the-prototype) lists which file fills which box).

![Cassie voice pipeline](architecture.svg)

## Where it runs (the CSS stack)

| Layer | CSS stack | Here |
|---|---|---|
| Screen | Angular web portal, Ionic apps | `<css-voicebot>`, one Angular element for both (`src/mycss-mock/`) |
| Backend the browser talks to | Java | `src/voicebot-api/` (Spring Boot): the site, `/api/health`, `/api/live`, `/api/ready`, the WebSocket `/ws`; who may connect and how many calls |
| Machine learning | Python | everything in the picture below (`src/demo-one/backend`, `src/css_harness/`, `src/translation/`, `src/css-tts/`), reachable from the Java backend only |

The Java backend passes the conversation on unchanged; the boxes below are all in the Python pipeline. The cheat sheet line by line, the deployment behind Airlock and the decision: [`docs/arc42.md`](arc42.md).

## One turn

1. **The caller speaks** Swiss German, in any of 8 dialects (AG, BE, BS, GR, LU, SG, VS, ZH).
2. **Two things start on the same audio:**
   - **STT** turns the speech into **Standard German text**. The Swiss German Whisper model translates while it transcribes, so dialect words are gone after this step.
   - **Dialect / language detection.** The language (German, French, Italian or English) is decided from the audio: a small detector looks at the utterance so far at every pause, beside the transcription, and the conversation keeps its language once a look of 3 s or more has backed it ([`src/demo-one/backend/lang_id.py`](../src/demo-one/backend/lang_id.py), [README](../src/demo-one/README.md#the-callers-language)). German is the fallback. The dialect is not heard: because the STT text no longer shows it, it comes from what we already know (the dialect in the myCSS profile, `preferences.dialect` in `src/css_deps/profiles.json`, standing in for the canton; `?dialect=` in the address or `DIALECT` otherwise), decided before the first answer and kept for the call. With `DIALECT_ID=1` (or `DIALECT_ID_URL`, the classifier as a service on a second GPU computer) a classifier on the audio ([`src/dialect_id/`](../src/dialect_id/README.md): a pretrained phoneme recogniser and our phoneme n-gram model) hears each committed turn that speech-to-text recognised as German, after STT and beside the answer, and combines the turns of the call. It decides whether the translator runs: when "Other" (Standard German speech) holds at least half of the call's evidence the caller is answered in Standard German, untranslated; otherwise the voice takes the dialect heard most, any of the 8, from the first turn, without asking. The call's first German answer waits up to 1.5 s for the first decision; without one (service away or slow) the dialect setting stays. Turns in other languages are neither classified nor translated.
3. **The Standard German text goes three ways at once:**
   - **RAG** finds the CSS source cards for the question.
   - The **request checker** looks for emergencies and medical questions, in parallel with the answer. It can stop the answer and hand over.
   - **Apertus v1.5 70B** reads the question with the sources. Code routes and does every calculation; the model never does arithmetic.
4. **The Standard German answer goes three ways:**
   - **Animations / visuals:** orb, live captions, cost cards on screen. The Standard German text is the authoritative version.
   - The **response checker** clears each sentence before it is spoken.
   - The **translator** turns each sentence into the caller's dialect (only for a German caller the classifier did not hear speaking Standard German): the fine-tuned Apertus 8B + LoRA behind llama.cpp's `llama-server` on a team GPU (`TRANSLATOR_URL`; weights outside git, see [`src/translation/models/README.md`](../src/translation/models/README.md)), else the 70B over the gateway.
5. **TTS** speaks the dialect sentences one by one: css-tts, the team's Qwen3-TTS voice clone, reads the dialect text. A dialect speaker hears only dialect. A caller the dialect classifier hears speaking Standard German, or a French or English caller who asks for German, hears the Standard German sentence as written, untranslated.

The one dialect of the call feeds both the translator (which dialect to write) and the TTS (how to spell it for the voice), so the two always agree.

## Who builds what

| Part | Owner | Where | Status |
|---|---|---|---|
| Java backend in front of the pipeline (site, health, WebSocket, origins, limits, log) | Benaja | `src/voicebot-api/` (main) | working, started by `./start.sh` |
| Browser audio (speech detection, echo guard, talk-over), STT, TTS | Sy101 | branch `demo-one-local-stt`: `src/demo-one/backend/main.py`, `src/demo-one/docs/{architecture,audio,protocol}.md` | working. The harness engine is the default: it answers through `bridge.py` in the caller's dialect (css-tts; a sentence it cannot voice is shown as a caption only); the legacy engine (`ENGINE=legacy`) uses css-tts too, or ElevenLabs with `TTS=elevenlabs` |
| Backend: transcript in, checked sentences and cards out. Apertus 70B writes the answer after a label line; code calculates, checks every sentence and builds every card; RAG over 53 rule cards ([`src/css_harness/README.md`](../src/css_harness/README.md)) | Samuel | `src/css_contract/`, `src/css_harness/`, `src/css_deps/`, `src/knowledge/cards/`, `src/persona_lab/` | working, with a hidden persona test set |
| Dialect detection | Samuel | `src/dialect_id/` (runtime, opt-in `DIALECT_ID=1`); [classifier documentation](../src/dialect_id/README.md) | optional: the voice takes the dialect heard most in the caller's German turns (any of the 8, from the first turn, without asking). Apertus cannot classify dialect from audio |
| Language detection (German / French / Italian / English) | Sy101 | `src/demo-one/backend/lang_id.py`, measurements in `src/experiments/lang-id/` | working: a stock Whisper `base` as detector, a look at every pause, the language kept for the conversation |
| Request and response checks (emergency, medical advice) | niknal | `src/experiments/arch-bench/` (main), `results/guard_REPORT.md` | measured. The input check runs in parallel with the answer; the output check runs per sentence |
| Translator (Standard German → 8 dialects) and the dialect voice runtime | Benaja | `src/translation/` (main), training kit `src/translation/train_gpu/` | data and GPU kit ready, training on teammates' GPUs |
| UI: voicebot element, orb, captions, cards | Benaja | `src/mycss-mock/` (main) | working |

## Rules everyone builds to

- **Standard German is the working language.** STT output, the 70B, the checks, RAG and the screen all use Standard German. Only the last two steps (translator, TTS) are in dialect.
- **Code calculates, the model writes.** Every amount comes from code (`src/css_harness/calc.py`) or a rule card, and code checks each sentence's numbers before it is spoken. The translator's number guard makes sure no digit changes on the way to speech.
- **Checks never block the fast path without a reason.** The request check runs while the answer is being written; the first written sentence waits for its verdict. The response check runs on each sentence while the next one is generated.
- **One dialect at a time.** It starts from the setting (profile, address, `DIALECT`). With `DIALECT_ID=1` the voice follows the dialect heard most over the call so far, so it may switch mid-call, from the next sentence on, when the balance of the evidence changes; a tie keeps the dialect in use.
- **Stream sentences, never whole answers.** Each stage hands on one sentence at a time, so the first sentence plays while the rest is still being written.
- **Never leave silence.** An instant dialect "Mhm" (never "Okay" or "Jo", which sound like agreeing before any check) plays when the turn is confirmed (skipped if the answer is already there); the screen shows that Cassie is thinking.
- **Prepared sentences are translated in advance.** Fixed texts, topic explanations and handovers exist per dialect as reviewed text, which css-tts speaks and caches; calculation sentences are dialect templates with code-filled amounts. The live translator is for what the 70B writes freely.

## Speed

Six independent proposals (Opus, Astra and Neon, two each) and their synthesis are in [`docs/hackathon/ideation/realtime/`](docs/hackathon/ideation/realtime/synthesis.md).

![Latency, measured](latency.svg)

**Measured on `t3/fast-voice`** (all parts merged: Sy101's demo-one with protocol v2, Samuel's harness, the bridge, prepared dialect sentences). The [bench](../src/experiments/fast-voice-bench/) replays the 8 German official questions in Basel and Bern German (synthetic voices, 0.5 s pauses between sentences) in real time over the WebSocket, the way the browser sends them. Warm M4, Flix STT on MLX, Infomaniak 70B. Seconds after the caller's last word:

| | First sound | Transcript ready | First answer word | p90 |
|---|---|---|---|---|
| Parts glued as they were (estimate) | ~3.0 | – | ~4.5 | – |
| First merge: STT of the whole question after the pause | 0.76 | ~3.9 | 4.8 | 5.6 |
| STT piece by piece (each pause-snapshot decoded once) | 0.75 | 2.07 | 2.58 | 3.49 |
| + 10 s encoder window, ack at commit (now) | **0.55** | **1.13** | **1.9** | 3.2 |

The first sound is a prepared dialect "mhm" the browser plays at the commit. All 16 turns were prepared or calculated answers (no 70B-written answer among the official questions); harness + dialect voice took 0.34–1.9 s after the transcript, mostly the 70B request check. These runs spoke with an earlier local CPU voice (about 0.2 s per sentence); css-tts takes about 1.2 s for a short sentence, and the end-to-end latency with it is not measured yet. Speech-to-text is the largest remaining part. Rerun after the last review fixes (4 Dec, 78a4c3a6): first word median 1.95 s (Basel) and 1.86 s (Bern), unchanged; one Basel turn waited 10.8 s on a single 70B read (shared gateway), 2.75 s when repeated.

These bench runs used the earlier harness (an 8B reader, a planner and a 70B writer). The harness now on main lets the 70B write every answer that is not a fixed text or a calculation; it has not been rerun on this bench. In the persona test (100 simulated calls, 5 Dec) its first sentence came 1.06 s (median) and 2.35 s (p90) after the transcript.

| # | Change | Owner | Status |
|---|---|---|---|
| 0 | Measure on the real setup | all | done: `src/experiments/fast-voice-bench/` (real CSS clips still need an HF login) |
| 1 | Drop the 8B thinking phrase and the wait for it; dialect filler from browser memory at commit | Sy101, Samuel, Benaja | done: legacy engine no longer waits; harness engine plays an `ack` clip at commit, `think`/`calc`/`handover` fillers from the harness |
| 2 | Warm gateway connection and models at call start | Samuel, Sy101, Benaja | done: `GatewayLLM.warm()`, keep-alive, voice and STT warm-up |
| 3 | One STT pass, greedy, warm on the GPU | Sy101 | done: one encoder pass, Silero noise gate, Flix on MLX |
| 3b | STT piece by piece + 10 s encoder window for short pieces (`STT_WINDOW_S`) | Benaja | done: first word 4.8 → 1.9 s. The window costs ~2.6 points WER on the bench tails; `STT_WINDOW_S=30` turns it off |
| 4 | `bridge.py`: demo-one audio → harness → dialect voice → player | Benaja | done: the default engine, started with `./start.sh` |
| 5 | Adaptive end of speech (400–900 ms) + early `stable` transcript | Sy101 | done, but the hint arrives after STT, so the commit is usually the 550 ms default |
| 6 | Stream the 70B answer sentence by sentence | Samuel | done: each sentence is checked and handed on while the next one is written |
| 7 | Prepared sentences translated per dialect in advance | Benaja, Samuel | done: 193 sentences × 8 dialects + filler texts, **native review pending** (the Bernese fillers are checked by ear). css-tts voices them when they are said (the fillers once per dialect, in the background at the start of a call) |
| 8 | Request check while the answer is being written | Samuel, niknal | done: emergency word lists in code first, then `src/css_guard` (70B) beside the answer call; nothing Apertus wrote is spoken before its verdict |
| 9 | Human barge-in: duck, don't cut on "mhm", resume, report what was heard | Sy101 | done |
| 10 | Streaming STT with partials | Sy101 | open: would take the first word to ~1.1 s |

Limits: the Infomaniak key allows about 50 model calls per window for the whole team (a turn uses ~2); English, French and Italian answers are caption-only while css-tts does not answer, and the harness answers Italian callers in German, as captions; dialect texts are not native-reviewed.

**Decisions for the team:**
1. The dialect is a session setting: profile canton + UI chip, kept for the call; audio detection (`DIALECT_ID=1`) runs beside the answer and switches the voice to the dialect heard most over the call.
2. Request check: emergency word lists in code, plus `src/css_guard` (Apertus 70B) while the answer is being written; nothing is spoken before its verdict. Every sentence is checked before it is spoken; a sentence that could not be checked is not spoken.
3. Benaja's voicebot element is the UI; port Sy101's three audio services into it (both Angular).

Single steps:

| Step | Measured |
|---|---|
| Instant filler clip (from css-tts, held in the browser, per dialect) | 0 ms |
| STT, Flix large on MLX (M4): whole 17 s question / one 4 s sentence, 30 s window / one sentence, 10 s window | 3.3 s / 1.5 s / 0.7 s |
| Harness first sentence after the final transcript, 70B over the gateway (persona test, 100 calls) | 1.06 s median, 2.35 s p90 |
| Request check on the first turn (`src/css_guard`, 70B), beside the answer call | 0.30 s median (persona test) |
| Response check per sentence, few-shot 8B (arch-bench; the harness uses the 70B) | 0.12 s / 0.21 s |
| Translator 1.5B per sentence (M4, MLX INT4) | ≈ 0.25 s (4B ≈ 0.75-0.9 s) |
| Translator 8B + LoRA, first sentence (RTX 5080, llama.cpp Q8_0) | ≈ 0.3 s (measured in apertus-local) |
| Voice, one sentence (css-tts: Qwen3-TTS 1.7B on an NVIDIA GPU, asked over the network, 5 Dec) | ≈ 1.1-1.4 s for a 2-3 s sentence, 2.8 s for an 8 s one; not measured end to end yet |
| 70B time to first token, warm / cold connection | 0.39 s / 1.53 s |

<details>
<summary>Editable diagram (Mermaid)</summary>

The sketch above is generated by [`docs/architecture_sketch.py`](architecture_sketch.py). The same graph in Mermaid:

```mermaid
flowchart TD
  caller([Caller speaks Swiss German]) -->|audio| stt[STT<br/>Swiss German Whisper → Standard German]
  caller -->|audio| did[Detect dialect / language<br/>dialect: optional, heard most]:::wip
  stt -->|text| rag[RAG<br/>CSS source cards]
  stt -->|text| req[Request checker]:::check
  stt -->|Standard German| llm[Apertus v1.5 70B<br/>code routes and calculates]
  rag -->|sources| llm
  req -.->|ok / hand over| llm
  llm -->|text| vis[Animations / visuals]
  llm -->|text| resp[Response checker]:::check
  llm -->|Standard German| tr[Translator<br/>Apertus 8B + LoRA, llama.cpp]
  resp -.->|ok per sentence| tr
  did -.->|dialect heard most| tr
  did -.->|dialect heard most| tts
  tr -->|Swiss German| tts[TTS<br/>dialect voice]
  tts -->|audio| out([Caller hears + sees])
  vis -->|screen| out
  classDef wip stroke-dasharray: 5 5
  classDef check fill:#FFF3DE,stroke:#C2780A
```

</details>
