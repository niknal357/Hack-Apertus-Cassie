# Hack Apertus Basel: CSS voicebot

Repository history and benchmark revision references: [history notes](docs/HISTORY.md).

Our team's work on the **CSS challenge** at [Hack Apertus Basel](https://hackapertus.ch/) (4–5 Dec 2026): a voicebot that helps Swiss health insurance customers understand the deductible (Franchise), co-payment (Selbstbehalt) and annual cap, with sources and clarifying questions, in Swiss German and French. Built on the Apertus v1.5 model family. The repo follows the [HackApertus/basel-css](https://github.com/HackApertus/basel-css) template layout: `README.md`, `technical_report.md`, `challenge_description.md`, `LICENSE`, all code in `src/`, the challenge's test set in `data/` and diagrams and notes in `docs/`.

## Run the prototype

One command starts everything behind one address, laid out like the CSS stack: an Angular and Ionic frontend, a Java backend the browser talks to, and the Python pipeline behind it.

```sh
./start.sh            # builds the myCSS site and the Java backend if needed, then serves http://127.0.0.1:8787
./start.sh --verify   # in a second terminal: asks the running prototype and checks the answers
./start.sh --test     # the test suites of the parts (the harness ones need uv), starts nothing
```

Open `http://127.0.0.1:8787/mobile/` (the myCSS app, "?" opens Cassie), `/web/` (the myCSS web login, help panel, third entry) or `/element/` (the voice agent alone) in Chrome, tap the screen once, allow the microphone and speak Swiss German. Cassie answers by voice in dialect, and the orb turns into the figure of what she says.

It needs Python 3.12, Node.js 22 or newer, a JDK 21 or newer (`brew install openjdk@21`, `sudo apt install openjdk-21-jdk`; without one the Python service serves the page itself, as `DIRECT=1` does, which works the same but is not the CSS stack) and a key for an Apertus v1.5 endpoint in `src/demo-one/.env` (`LLM_BASE_URL`, `LLM_API_KEY`, `LLM_NAME`, `LLM_FAST_NAME`; never commit it). The first start installs the Python packages into `src/demo-one/backend/.venv` and downloads the speech-to-text model (3 GB). The voice is the css-tts service, which needs an NVIDIA GPU: start it as [`src/css-tts/README.md`](src/css-tts/README.md#run) says and set `TTS_URL` if it runs on another machine; while it does not answer, Cassie's sentences are captions only. Developed on a MacBook M4 with 16 GB; the rest needs no NVIDIA GPU. Settings such as `DIALECT=zh` or `PROFILE=lea` are listed at the top of [`start.sh`](start.sh) and in [`src/demo-one/README.md`](src/demo-one/README.md#configuration).

What runs in one turn, and where it lives:

| Step | Part | Where |
| --- | --- | --- |
| Screen: myCSS app and web mockups, the voice agent with orb, captions and figures | `<css-voicebot>` | `src/mycss-mock/` |
| Microphone, speech detection, talking over the assistant | the element's live session | `src/mycss-mock/projects/voicebot-element/src/app/live/` |
| One address for the site, `/api/health` and the WebSocket `/ws`; who may connect, message limits, a log without content | the Java backend (Spring Boot) | `src/voicebot-api/` |
| The pipeline's end of the WebSocket: turns, snapshots, the engine | FastAPI service, on this computer only | `src/demo-one/backend/main.py` |
| Swiss German speech to Standard German text, locally | Whisper (Flix) on MLX or faster-whisper | `src/demo-one/backend/stt_local.py` |
| Personal numbers removed, emergencies caught by word lists, the answer written by Apertus after a label line, bills calculated by code, every sentence checked before it is spoken | the harness with Apertus v1.5 70B | `src/css_harness/`, `src/css_contract/`, `src/css_deps/` |
| Sources | 53 dated rule cards, each quoted from its source | `src/knowledge/cards/` |
| The question and every sentence the model wrote are read for medical advice before anything is spoken | the medical-advice guard with Apertus v1.5 70B, called by the harness | `src/css_guard/` |
| Harness events to spoken dialect sentences and pictures | the bridge | `src/demo-one/backend/bridge.py` |
| Standard German to the caller's dialect, numbers checked | prepared sentences, else the translator (local Apertus 1.5B + LoRA once its weights are there, else Apertus 70B over the gateway) | `src/translation/runtime/` |
| Voice | css-tts: our Qwen3-TTS voice clone on an NVIDIA machine; a sentence it cannot voice is shown as a caption only | `src/css-tts/` |
| Pictures to orb figures | card mapping | `src/mycss-mock/projects/voicebot-element/src/app/live/cards.ts` |

Not part of a running turn, by design: the test lab (`src/harness_lab/`), the benchmarks (`src/experiments/`), the training kit and data (`src/translation/train_gpu/`, `src/translation/data_gen/`, `src/training-data/`), the standalone harness (`src/harness/`) and the first demo's own screen and engine (`src/demo-one/frontend`, `ENGINE=legacy`), which stay available behind their switches.

## What is in this repository

| Path | What it is |
| --- | --- |
| `start.sh` | **Starts the prototype** (see above). |
| `src/` | All the code; the rows below say what each folder is. |
| `data/` | The challenge's test set as the template ships it: the 10 spoken questions (audio and transcript), [`data_description.md`](data/data_description.md), the two synthetic bills, the challenge slides and the explanation video. |
| `docs/` | Diagrams, the architecture ([`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md), [`docs/arc42.md`](docs/arc42.md)), the pitch deck (`docs/pitch/`) and the hackathon notes (`docs/hackathon/`). |
| `src/mycss-mock/` | **myCSS integration mockups** (Angular + Ionic): where the voice assistant lives in the myCSS app and web portal, and the `<css-voicebot>` custom element. It is the prototype's screen; on its own (`cd src/mycss-mock && npm ci && npm start`) it is a static design prototype with a recorded welcome. |
| `src/voicebot-api/` | **The Java backend** (Spring Boot, Java 21): the one address the browser talks to. Serves the site, answers `/api/health`, holds the WebSocket `/ws` and passes it on to the Python pipeline. Start at [`src/voicebot-api/README.md`](src/voicebot-api/README.md). |
| `src/demo-one/` | **The pipeline** (Python) behind the Java backend: speech-to-text, the WebSocket protocol, the bridge to the harness and the dialect voice. It began as a mobile voice-to-voice demo with its own screen (`src/demo-one/frontend`) and its own engine with closed stand-ins (ElevenLabs, optionally Claude); both are still there behind `FRONTEND=demo-one` and `ENGINE=legacy` and are not the submission. Start at [`src/demo-one/README.md`](src/demo-one/README.md). |
| `technical_report.md` | Technical report, in the template's sections (what it must contain: [`docs/hackathon/partners/css/requirements/`](docs/hackathon/partners/css/requirements/README.md)). |
| `docs/arc42.md` | The architecture in arc42 order, with the weight on the fit with the CSS stack (Angular, Ionic, Java backend, Python pipeline, Airlock, Kobil, Azure). |
| `src/css_guard/` | **Medical-advice guardrail**: checks whether the question is about health (Apertus 70B classifier, run in parallel with the answer; no emergency triage) and whether each answer sentence gives medical advice (70B check), and reports violations. No keyword rules: the model decides. Detection only: the harness decides what to do about them. Stdlib, plugs into `deps.llm`. Start at [`src/css_guard/README.md`](src/css_guard/README.md). |
| `challenge_description.md` | The CSS challenge description incl. deliverables (from the [template](https://github.com/HackApertus/basel-css)). |
| `LICENSE` | Apache-2.0. |
| `src/harness/` | Apertus agent harness: OpenAI-compatible client, tool loop, hybrid retrieval, verified extraction, evals. Apache-2.0. |
| `docs/hackathon/partners/css/` | The [submission requirements](docs/hackathon/partners/css/requirements/README.md) copied from the organisers, CSS brief and test data notes (the brief itself is [`challenge_description.md`](challenge_description.md)), kickoff notes, official model rules, [legal rules for the bot's answers](docs/hackathon/partners/css/legal-rules.md), speech-recognition and speech-synthesis documentation. |
| `docs/hackathon/ideation/css/` | Ideation (two independent agents) and the synthesis/plan. |
| `src/translation/` | **Swiss German dialect translator + dialect voice**: Apertus v1.1 1.5B/4B LoRA (Standard German ⇄ 8 dialects), synthetic data, eval, streaming runtime (chunker → translator → number guard). Start at [`src/translation/README.md`](src/translation/README.md). |
| `docs/hackathon/ideation/translation/` | Architecture decision for the translator (Astra + Neon proposals, synthesis). |
| `src/experiments/arch-bench/` | **Architecture bench** (4 Dec): five voicebot architectures and medical-advice guard classifiers on Apertus 8B/70B, 63 shared test cases. Finding: one Apertus call that reads the question, then code for routing, maths and fixed replies (94 % pass on 70B); errors come from model-written steps, not code steps. Start at [`src/experiments/arch-bench/README.md`](src/experiments/arch-bench/README.md). |
| `src/experiments/rag-bench/` | **Retrieval (RAG) bench** (4 Dec): 460 test questions (Swiss German, French, speech-recognition errors, indirect), 30+ retrieval variants, end-to-end check with Apertus 70B. Result: `rag.py`, bge-m3 dense search → bge-reranker-v2-m3 → about 350 words of context, 0.08 s, no gateway call; 93 % correct answers on held-out questions vs 87 % for `src/experiments/context-selection`. Needs a local css.ch crawl, which is not in the repo. Start at [`src/experiments/rag-bench/README.md`](src/experiments/rag-bench/README.md). |
| `src/css_harness/` | **The voicebot harness** (the core): streaming transcripts in, checked sentences, cards, clarifying questions and handovers out. Apertus 70B reads the question; code routes, calculates and checks. Start at [`src/css_harness/README.md`](src/css_harness/README.md). |
| `src/harness_lab/` | **Test lab for the harness**: simulated streaming speech-to-text (with real Whisper errors), a player that reports what the caller heard, interruptions and "mhm", logged-in profiles, gateway faults, a deterministic oracle, train / validation / held-out scenarios, timeline reports. Start at [`src/harness_lab/README.md`](src/harness_lab/README.md). |
| `src/css_contract/` | The interface between harness and lab: event types, dependencies, hard rules ([`CONTRACT.md`](src/css_contract/CONTRACT.md)). |
| `src/css_deps/`, `src/knowledge/` | Real implementations of the harness's dependencies (Keera/CSCS gateway client with failover, profiles, clock, trace) and 105 dated source cards. |

Environment variables: `LLM_NAME`, `LLM_BASE_URL`, `LLM_API_KEY` (see `src/css_deps/llm.py` for the gateways, their routes and failover).

## Harness and test lab

The harness and its test lab live side by side on one branch and share one Python project (`src/pyproject.toml`, Python 3.12, [uv](https://docs.astral.sh/uv/)); run it from `src/`:

```sh
cd src
uv sync --group dev
uv run --group dev pytest                                                   # unit tests of harness, deps and lab
uv run python -m harness_lab conform --harness css_harness:create_session   # protocol + the 5 hard rules
uv run python -m harness_lab run --harness css_harness:create_session       # train split (add --split validation / heldout)
uv run python -m harness_lab run --harness css_harness:create_session --split validation --realtime --jobs 1   # latency
uv run python -m harness_lab chat --harness css_harness:create_session      # talk to it as the caller
```

The gateway key is read from `LLM_API_KEY` (or `~/.config/swissai/`). Without a key, `--llm replay` reuses recorded model answers (see the lab README for `--llm` modes). Each run writes a report with a timeline per conversation to `src/lab-runs/`.
