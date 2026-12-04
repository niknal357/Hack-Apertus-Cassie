# Hack Apertus Basel: CSS voicebot

Our team's work on the **CSS challenge** at [Hack Apertus Basel](https://hackapertus.ch/) (4–5 Dec 2026): a voicebot that helps Swiss health insurance customers understand the deductible (Franchise), co-payment (Selbstbehalt) and annual cap, with sources and clarifying questions, in Swiss German and French. Built on the Apertus v1.5 model family. The repo follows the [HackApertus/basel-css](https://github.com/HackApertus/basel-css) template layout: `README.md`, `technical_report.md`, `challenge_description.md`, `LICENSE`, `src/`.

| Path | What it is |
| --- | --- |
| `src/mycss-mock/` | **myCSS integration mockups** (Angular + Ionic): where the voice assistant lives in the myCSS app and web portal, and the `<css-voicebot>` custom element. Static design prototype. Run: `cd src/mycss-mock && npm ci && npm start`. |
| `demo-one/` | **Mobile voice-to-voice demo** (Ionic Angular + Python): hands-free conversation, instant first reply plus researched answer, amounts calculated in code, pictures such as the franchise comparison chart, talking over the assistant. Development demo with closed stand-ins for speech (ElevenLabs) and optionally Claude; not the submission. Start at [`demo-one/README.md`](demo-one/README.md). |
| `technical_report.md` | Technical report in arc42 format (sections 1–12). |
| `css_guard/` | **Medical-advice guardrail**: checks whether the question is about health (Apertus 70B classifier, run in parallel with the answer; no emergency triage) and whether each answer sentence gives medical advice (70B check), and reports violations. No keyword rules: the model decides. Detection only: the harness decides what to do about them. Stdlib, plugs into `deps.llm`. Start at [`css_guard/README.md`](css_guard/README.md). |
| `challenge_description.md` | The CSS challenge description incl. deliverables (from the [template](https://github.com/HackApertus/basel-css)). |
| `LICENSE` | Apache-2.0. |
| `harness/` | Apertus agent harness: OpenAI-compatible client, tool loop, hybrid retrieval, verified extraction, evals. Apache-2.0. |
| `hackathon/partners/css/` | CSS brief and test data notes (the brief itself is [`challenge_description.md`](challenge_description.md)), kickoff notes, official model rules, [legal rules for the bot's answers](hackathon/partners/css/legal-rules.md), speech-recognition and speech-synthesis documentation. |
| `hackathon/ideation/css/` | Ideation (two independent agents) and the synthesis/plan. |
| `translation/` | **Swiss German dialect translator + dialect voice**: Apertus v1.1 1.5B/4B LoRA (Standard German ⇄ 8 dialects), synthetic data, eval, streaming runtime (chunker → translator → number guard → Piper). Start at [`translation/README.md`](translation/README.md). |
| `hackathon/ideation/translation/` | Architecture decision for the translator (Astra + Neon proposals, synthesis). |
| `experiments/arch-bench/` | **Architecture bench** (4 Dec): five voicebot architectures and medical-advice guard classifiers on Apertus 8B/70B, 63 shared test cases. Finding: one Apertus call that reads the question, then code for routing, maths and fixed replies (94 % pass on 70B); errors come from model-written steps, not code steps. Start at [`experiments/arch-bench/README.md`](experiments/arch-bench/README.md). |
| `experiments/rag-bench/` | **Retrieval (RAG) bench** (4 Dec): 460 test questions (Swiss German, French, speech-recognition errors, indirect), 30+ retrieval variants, end-to-end check with Apertus 70B. Result: `rag.py`, bge-m3 dense search → bge-reranker-v2-m3 → about 350 words of context, 0.08 s, no gateway call; 93 % correct answers on held-out questions vs 87 % for `experiments/context-selection`. Start at [`experiments/rag-bench/README.md`](experiments/rag-bench/README.md). |

| `css_harness/` | **The voicebot harness** (the core): streaming transcripts in, checked sentences, cards, clarifying questions and handovers out. Apertus 70B reads the question; code routes, calculates and checks. Start at [`css_harness/README.md`](css_harness/README.md). |
| `harness_lab/` | **Test lab for the harness**: simulated streaming speech-to-text (with real Whisper errors), a player that reports what the caller heard, interruptions and "mhm", logged-in profiles, gateway faults, a deterministic oracle, train / validation / held-out scenarios, timeline reports. Start at [`harness_lab/README.md`](harness_lab/README.md). |
| `css_contract/` | The interface between harness and lab: event types, dependencies, hard rules ([`CONTRACT.md`](css_contract/CONTRACT.md)). |
| `css_deps/`, `knowledge/` | Real implementations of the harness's dependencies (Keera/CSCS gateway client with failover, profiles, clock, trace) and 99 dated source cards. |

Environment variables: `LLM_NAME`, `LLM_BASE_URL`, `LLM_API_KEY` (see `harness/README.md` for routes).

## Harness and test lab

The harness and its test lab live side by side on one branch and share one Python project (`pyproject.toml`, Python 3.12, [uv](https://docs.astral.sh/uv/)):

```sh
uv sync --group dev
uv run --group dev pytest                                                   # unit tests of harness, deps and lab
uv run python -m harness_lab conform --harness css_harness:create_session   # protocol + the 5 hard rules
uv run python -m harness_lab run --harness css_harness:create_session       # train split (add --split validation / heldout)
uv run python -m harness_lab run --harness css_harness:create_session --split validation --realtime --jobs 1   # latency
uv run python -m harness_lab chat --harness css_harness:create_session      # talk to it as the caller
```

The gateway key is read from `LLM_API_KEY` (or `~/.config/swissai/`). Without a key, `--llm replay` reuses recorded model answers (see the lab README for `--llm` modes). Each run writes a report with a timeline per conversation to `lab-runs/`.
