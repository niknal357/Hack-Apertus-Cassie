# Hack Apertus Basel: CSS voicebot

Our team's work on the **CSS challenge** at [Hack Apertus Basel](https://hackapertus.ch/) (4–5 Dec 2026): a voicebot that helps Swiss health insurance customers understand the deductible (Franchise), co-payment (Selbstbehalt) and annual cap, with sources and clarifying questions, in Swiss German and French. Built on the Apertus v1.5 model family.

| Path | What it is |
| --- | --- |
| `src/mycss-mock/` | **myCSS integration mockups** (Angular + Ionic): where the voice assistant lives in the myCSS app and web portal, and the `<css-voicebot>` custom element. Static design prototype. Run: `cd src/mycss-mock && npm ci && npm start`. |
| `technical_report.md` | Technical report in arc42 format (sections 1–12). |
| `css_guard/` | **Medical-advice guardrail**: checks whether the question is about health (Apertus 70B classifier, run in parallel with the answer; no emergency triage) and whether each answer sentence gives medical advice (70B check), and reports violations. No keyword rules: the model decides. Detection only: the harness decides what to do about them. Stdlib, plugs into `deps.llm`. Start at [`css_guard/README.md`](css_guard/README.md). |
| `harness/` | Apertus agent harness: OpenAI-compatible client, tool loop, hybrid retrieval, verified extraction, evals. Apache-2.0. |
| `hackathon/partners/css/` | CSS brief and test data notes (from [HackApertus/basel-css](https://github.com/HackApertus/basel-css)), kickoff notes, official model rules, [legal rules for the bot's answers](hackathon/partners/css/legal-rules.md), speech-recognition and speech-synthesis documentation. |
| `hackathon/ideation/css/` | Ideation (two independent agents) and the synthesis/plan. |
| `translation/` | **Swiss German dialect translator + dialect voice**: Apertus v1.1 1.5B/4B LoRA (Standard German ⇄ 8 dialects), synthetic data, eval, streaming runtime (chunker → translator → number guard → Piper). Start at [`translation/README.md`](translation/README.md). |
| `hackathon/ideation/translation/` | Architecture decision for the translator (Astra + Neon proposals, synthesis). |
| `experiments/arch-bench/` | **Architecture bench** (4 Dec): five voicebot architectures and medical-advice guard classifiers on Apertus 8B/70B, 63 shared test cases. Finding: one Apertus call that reads the question, then code for routing, maths and fixed replies (94 % pass on 70B); errors come from model-written steps, not code steps. Start at [`experiments/arch-bench/README.md`](experiments/arch-bench/README.md). |

Environment variables: `LLM_NAME`, `LLM_BASE_URL`, `LLM_API_KEY` (see `harness/README.md` for routes).
