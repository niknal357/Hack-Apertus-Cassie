# Technical report — Cassie, `TODO: team name`

A voice assistant that explains Swiss health insurance costs in the caller's dialect.

- **Challenge partner:** CSS
- **Challenge:** Voicebot for Swiss Health Insurance Customers
- **Event:** On-site Basel
- **Team:** `TODO: team name` — `TODO: members`
- **Demo:** `TODO: link to video (max. 2 min)`

## 1. Summary

Young customers often meet the deductible (Franchise) and co-payment (Selbstbehalt) for the first time when a bill arrives. Cassie is a voice assistant inside mock-ups of the myCSS app and web portal. A caller asks a question in Swiss German. A local speech model turns it into Standard German text, and **Apertus v1.5 70B** reads it into an intent and the amounts the caller said. Code then routes the turn, does every calculation and checks every sentence. The answer is spoken in the caller's dialect, shown as captions and drawn as cost figures, with its sources. Ambiguous requests get one clarifying question. Recommendation requests get the relevant factors and a next step. Medical, emergency, account and unsupported questions are handed over with fixed texts. Headline result: on our own 119 labelled development cases, the harness with Apertus 70B gives the expected behaviour in 112 (94 %), with all 14 calculations right and all 8 emergencies sent to 144 ([results](css_harness/README.md#results)). Prompts were tuned on these cases, so this is a development score, not a held-out one. `TODO: end-to-end result on the 10 CSS voice clips through the full voice pipeline (not measured yet).`

## 2. Architecture

![Cassie voice pipeline](docs/architecture.svg)

One command, `./start.sh`, serves everything from one local FastAPI process at `http://127.0.0.1:8787`. A turn goes through these components (details in [ARCHITECTURE.md](ARCHITECTURE.md) and the README of each folder):

| Step | Component | Runs |
|---|---|---|
| Screen: myCSS app and web mock-ups and the `<css-voicebot>` element (orb, captions, cost cards) | [`src/mycss-mock/`](src/mycss-mock/) (Angular 22, Ionic 9) | Browser |
| Speech detection (Silero VAD v5 in WebAssembly); 16 kHz audio snapshots over one WebSocket `/ws` | `src/mycss-mock/.../live/` | Browser |
| Speech to Standard German text: `Flix-AI/flix-swissgerman-full` on MLX (Apple Silicon) or faster-whisper (CUDA, else CPU); number words to digits | [`demo-one/backend/`](demo-one/backend/) `stt_local.py`, `main.py` | Local server |
| Answer engine: removes ID numbers, Apertus reads the question, code routes, calculates and checks each sentence, BM25 retrieval over 99 dated source cards | [`css_harness/`](css_harness/), [`css_contract/`](css_contract/CONTRACT.md), [`css_deps/`](css_deps/), [`knowledge/`](knowledge/) | Local server; Apertus over the gateway |
| Optional (`BRIDGE_GUARD=1`): every non-fixed sentence is checked for medical advice before it is spoken | [`css_guard/`](css_guard/) | Local server; Apertus over the gateway |
| Standard German to the caller's dialect: 137 prepared sentences per dialect, otherwise a translator with a number guard | [`demo-one/backend/bridge.py`](demo-one/backend/bridge.py), [`translation/runtime/`](translation/runtime/) | Local server; Apertus over the gateway (or a local model, see §3) |
| Voice: Piper SwissDial voices for 8 dialects (AG, BE, BS, GR, LU, SG, VS, ZH); optionally `TTS=css-tts` (Qwen3-TTS voice clone, NVIDIA GPU) | `translation/runtime/`, [`css-tts/`](css-tts/) | Local server (CPU) |

The dialect is a setting (`DIALECT`, or the canton in a synthetic myCSS profile); it is not detected from the audio. French, Italian and English questions are understood, but the answers come as text only (no voice). Audio is processed in memory and not written to disk. The server writes a trace with labels, amounts and timings, never the caller's words, with ID-like numbers masked.

### Safety measures and uncertainty handling

- **Hard rules** ([`CONTRACT.md`](css_contract/CONTRACT.md)): nothing is said before the caller has finished; every CHF amount comes from the calculator or a source card; no AHV number, insured-person number or IBAN reaches the model; medical and emergency topics end in a handover with fixed text, and an emergency names 144; nothing recommends a deductible, model or insurer.
- **Code decides, the model reads.** A rule scan and Apertus label the question; code routes it to one of six behaviours: *answer, calculate, clarify, factors, handover, fixed*. The calculator works in integer Rappen (deductible, 10 % co-payment, CHF 700 / 350 cap, CHF 15 per hospital day). A figure counts only if the caller said it. Fixed texts follow our reading of the law in [`legal-rules.md`](hackathon/partners/css/legal-rules.md).
- **Clarify:** when an amount is missing, Cassie gives the rule and asks for one amount at a time.
- **Checked sentences:** each sentence is checked in code for its numbers, recommendations, medical advice, binding decisions and language. A sentence written by the model must cite a source card, and every number in it must appear in that card. If nothing passes, Cassie hands over (`no_source`) instead of guessing.
- **Handover** to the existing CSS channels (customer service, 24/7 medical advice line, 144) for medical, emergency, account, out-of-scope, disagreement and unsupported questions. No conversation content is passed on.
- **Personal data:** ID numbers, IBANs, e-mails and birth dates (after a cue word) are removed by rules before any model call. Names and symptoms are not removed. No real customer data is used; logged-in profiles are synthetic.

### Target architecture (mandatory)

**c) Sovereign Swiss cloud.** The prototype as submitted runs its own components on one machine. It calls Apertus v1.5 through an OpenAI-compatible endpoint operated in Switzerland: the CSCS / Keera gateway or Infomaniak, chosen with `LLM_BASE_URL`. Every model used at runtime is open-weights and self-hostable, so **a) on-premise** only needs `LLM_BASE_URL` pointed at a self-hosted Apertus server. That set-up has not been tested.

Information sent to external services at runtime: the caller's question as cleaned text (after ID removal), the last three turns, known amounts and retrieved source excerpts go to the Apertus endpoint. So do the answer sentences for dialect translation. Audio, profiles and traces stay on the server. The browser loads nothing from third parties; fonts are bundled.

| | External dependency | When |
|---|---|---|
| **Build time** | PyPI (Python packages; off macOS also PyTorch/transformers for a one-time model conversion), npm registry (site build) | `./start.sh`, first run |
| | Hugging Face Hub: `Flix-AI/flix-swissgerman-full` (about 3 GB), the Piper voice of the chosen dialect, on Apple Silicon optionally the Apertus v1.1 1.5B MLX base model | First start; cached after (`HF_HUB_OFFLINE=1` stops update checks) |
| **Runtime** | Apertus v1.5 endpoint (`LLM_BASE_URL`; failover to Infomaniak, Keera, CSCS if their keys are configured): reader, request check, writer, translator; a keep-alive `GET /models` every 20 s | Every turn |
| | None other in the default path | |

Not part of the submission, but still in the repository: an earlier engine (`ENGINE=legacy`, [`demo-one/`](demo-one/README.md)) that can use Claude and ElevenLabs when their keys are set. The server switches to it on its own if the harness engine fails to start. `./start.sh --verify` fails unless the harness engine is running.

## 3. Use of Apertus

- **Model:** `swiss-ai/Apertus-v1.5-70B` (core task); `swiss-ai/Apertus-v1.5-8B` (request-check label, only where the endpoint offers it); `swiss-ai/Apertus-v1.1-1.5B-Instruct-MLX-INT4` with our LoRA (local translator, optional).
- **How it is used:** inference with prompting; agents / tool use in the sense that code routes and calls a calculator and retrieval around the model.
- **Where it runs:** hosted endpoints in Switzerland (CSCS / Keera gateway, Infomaniak), called through an OpenAI-compatible chat API with retries and failover ([`css_deps/llm.py`](css_deps/llm.py)).

| Call | Model | Prompt (file) | What it returns |
|---|---|---|---|
| Reader | 70B, temperature 0, max 160 tokens | [`css_harness/reader.py`](css_harness/reader.py) | One JSON line: language, intent (19), emergency and health flags, topics, amounts the caller said |
| Request check | 70B few-shot label, plus 8B with log-probabilities when a fast route exists; a late 70B flag cancels the answer | `css_harness/reader.py` | EMERGENCY / MEDICAL / MIXED / OK |
| Writer | 70B: yes/no grounding gate, then 2–4 sentences with card citations, one repair per failed sentence; only when no prepared sentence fits | [`css_harness/writer.py`](css_harness/writer.py) | Cited sentences |
| Translator | 70B, 3-shot; or locally the Apertus v1.1 1.5B MLX INT4 model with our LoRA (macOS only, adapter weights not in the repo) | [`demo-one/backend/bridge.py`](demo-one/backend/bridge.py) | The sentence in the caller's dialect, numbers checked |
| Medical-advice guard (`BRIDGE_GUARD=1`) | 70B, first-token log-probabilities | [`css_guard/prompts.py`](css_guard/prompts.py) | Health question yes/no; sentence gives medical advice yes/no |

Apertus does not calculate. Calculation answers are templates filled by the calculator, and most explanations come from prepared sentences, so the model writes text only when nothing prepared fits.

**Every model used** (model rule 6):

| Model, version | Licence | Role |
|---|---|---|
| Apertus v1.5 70B (`apertus-v1-5-70b` on Keera, `swiss-ai/Apertus-v1.5-70B` on Infomaniak and CSCS) | Apache-2.0 | Runtime, core task (see above). Development: data generation, benchmark judge |
| Apertus v1.5 8B (`apertus-v1-5-8b`) | Apache-2.0 | Runtime: fast request-check label. Development: benchmarks, test-question generation |
| Apertus v1.1 1.5B Instruct (MLX INT4) + LoRA `1.5b-mix`; 4B and 0.5B Instruct; v1.5 8B as training bases | Apache-2.0 | Runtime, optional: local dialect translator. Development: training kit, tested on CPU only ([`translation/`](translation/README.md)) |
| `Flix-AI/flix-swissgerman-full` (Whisper large-v3 fine-tune, no revision pinned) | Apache-2.0 | Runtime: speech-to-text |
| Silero VAD v5 (`@ricky0123/vad-web` 0.0.31; the copy in faster-whisper) | MIT | Runtime: speech detection |
| Piper SwissDial voices `d41k4n/piper-swissdial` (medium) | CC BY-NC 4.0 | Runtime: dialect voice; recorded welcome and showcase |
| `Qwen/Qwen3-TTS-12Hz-1.7B-Base` | Apache-2.0 | Runtime, optional (`TTS=css-tts`): voice clone |
| `gcoli/whisper-large-v3-turbo-swiss-german-mit`, `openai/whisper-large-v3-turbo`, `nvidia/parakeet-tdt-0.6b-v3`, Flurin17 Swiss German fine-tunes (Cohere Transcribe, Parakeet, Whisper), `faster-whisper-large-v3` | MIT / CC-BY-4.0 / CC-BY-NC | Development: speech-to-text benchmark; Whisper models also judge the voice round trips |
| Kyutai Pocket TTS, Qwen3-TTS CustomVoice, Chatterbox Multilingual | CC-BY-4.0 / Apache-2.0 / MIT | Development: text-to-speech benchmark |
| `BAAI/bge-m3`, `bge-reranker-v2-m3`, Qwen3-Embedding 0.6B / 4B, Qwen3-Reranker, `multilingual-e5-large-instruct`, `paraphrase-multilingual-MiniLM-L12-v2`, `bge_multilingual_gemma2` | Open weights, see model cards | Development: retrieval and guard benchmarks, standalone harness; not used at runtime |
| Character n-gram dialect classifier (scikit-learn, trained by us) | — | Development: translator evaluation |
| DeepSeek (version unspecified for these datasets) | Licence unspecified | Development: generated dialect training pairs, simulated callers and call labels, evaluation questions and website digests; classified answers in the blind card evaluation |
| Claude Opus 5.5, Claude Fable 5.2, Claude Sonnet 5.5 (Anthropic) | Proprietary | Development: coding, review, documentation |
| GPT-6.2 Sol, GPT-6.2 Astra, GPT-6 Luna (OpenAI) | Proprietary | Development: coding, review, ideation |
| Gemini 4 Neon (Google) | Proprietary | Development: ideation, review |
| `claude-haiku-5-5`, `claude-sonnet-5-5`; ElevenLabs `eleven_flash_v2_5`, `scribe_v1` | Proprietary | Development only: the earlier `ENGINE=legacy` (see §2); not in the submitted runtime |

No closed model is called in the submitted runtime path.

## 4. Data

| Data | Origin and licence | Personal? | In the repo? |
|---|---|---|---|
| CSS test set: 10 spoken questions with expected behaviour ([`data_description.md`](hackathon/partners/css/data_description.md)), 2 synthetic bills | [HackApertus/basel-css](https://github.com/HackApertus/basel-css), Apache-2.0 | Real voices of 5 speakers; CSS states their consent | Descriptions and bills yes; audio clips no. Benchmark transcripts yes |
| `css-tts/voices/css-lu/ref.wav`: 7 s cut from CSS clip 10, voice-clone reference | CSS test set | **Yes.** CSS's consent note does not mention voice cloning | **Yes** — `TODO: team to decide whether to keep it before submission` |
| 99 source cards ([`knowledge/`](knowledge/README.md)): BAG, css.ch, ch.ch, Fedlex, priminfo, FMH excerpts; our legal rules and prepared replies; synthetic bills; all dated 2026-12-04 | Public web pages; no licence stated per card; the fact sheet's URLs are unchecked | No | Yes |
| css.ch crawl ([`knowledge/css-website/`](knowledge/css-website/README.md)): 652 pages, 354 PDF texts, 14 model-written digests; robots.txt respected | **CSS copyright**; not used at runtime | No (advisor names left out) | **Yes** — `TODO: team to decide whether a public copy is allowed` |
| Synthetic translator data ([`translation/data_gen/`](translation/data_gen/README.md), [`training-data/`](training-data/)): German sentences and dialect translations | Generated with DeepSeek and Apertus 70B; ours (CDLA-Permissive-2.0 when submitted); not reviewed by native speakers | Fictional | Yes |
| Third-party translator corpora (wiki pairs, city sentences, ArchiMob, Tatoeba, OPUS, NTREX, Leipzig, SwissDial samples), FHNW test set | Licences listed in [`translation/DATA_SOURCES.md`](translation/DATA_SOURCES.md); several are CC BY-NC or CC BY-SA | ArchiMob is oral-history interviews | No (downloaded locally only) |
| Test sets written by the team or by AI agents (harness lab scenarios, arch-bench, guard, RAG and context-selection questions); synthetic myCSS profiles ([`css_deps/profiles.json`](css_deps/profiles.json)) | Ours | Synthetic | Yes |
| Teammate voice recordings for `css-tts` | Recorded with a consent text shown on the recording page ([`css-tts/server.py`](css-tts/server.py)) | Yes | No |

No real customer data and no confidential CSS data are used.

## 5. Limitations

- **No end-to-end score on the 10 CSS voice clips.** Speech-to-text alone gets 95 % of key facts on the Swiss German clips ([`stt-scores.md`](hackathon/partners/css/speech-benchmark/stt-scores.md)). It flips the meaning of "erreicht" in clip 5, and every model tested does the same. The harness results come from text and simulated speech. The held-out lab split has not been run.
- **Development scores only.** The 112/119 and the lab's 480/481 were tuned on the cases they measure. Validation is 43/43, but there are only 43 sessions. The latency figures in ARCHITECTURE.md have no committed result file.
- **Dialect and languages.** The dialect is a setting, not detected. No native speaker has reviewed the dialect texts. French and English answers have no voice. Italian is answered in German.
- **Translator.** The LoRA adapter is not in the repository, and no fine-tuned result exists. Off macOS every sentence that is not prepared is translated by the 70B over the gateway.
- **Licences.** The default dialect voices (Piper SwissDial) are CC BY-NC 4.0, so they cannot be used commercially as they are.
- **Request check.** By default the answer is released on the 8B label, and the contract says the 8B should not be used for safety. A late 70B flag cancels the answer. Without an 8B (Infomaniak) the 70B check runs alone.
- **Calculator.** Deductible values are not checked against the legal levels. Hospital-day exemptions and maternity are not modelled. Medicines with 40 % co-payment, managed-care models, the family maximum, part years and abroad are handed over. The screen element rounds to the Rappen, not to 5 Rappen.
- **Privacy filter.** It is rule-based, and names and symptoms reach the model.
- **Gateway limits.** The Infomaniak key allows about 50 calls per window for the whole team. A turn needs two to three calls, more when the model writes the answer.
- **Fallback engine.** The legacy engine can start with closed services (§2).

## 6. Reproducibility

- **Hardware:** developed and measured on a MacBook M4 with 16 GB (speech model on MLX). On Linux or Windows the speech model runs with faster-whisper on CUDA, or slowly on CPU. No GPU is needed for Apertus; it runs on the gateway. `TTS=css-tts` needs an NVIDIA GPU (CUDA 12.8, about 6 GB).
- **Runtime:** Python 3.12, Node.js 22 or newer.
- **Run:**
  ```sh
  # demo-one/.env (never commit): LLM_BASE_URL, LLM_API_KEY, LLM_NAME (default apertus-v1-5-70b), LLM_FAST_NAME (8B, optional)
  ./start.sh            # installs, downloads the models on first start, serves http://127.0.0.1:8787
  ./start.sh --verify   # second terminal: three typed questions checked end to end (calculation, emergency, sourced answer)
  ./start.sh --test     # all unit test suites (the harness suites need uv)
  ```
  Open `/mobile/`, `/web/` or `/element/` in Chrome, allow the microphone and speak Swiss German. Other settings (`DIALECT`, `PROFILE`, `BRIDGE_GUARD`, `TTS`) are listed at the top of [`start.sh`](start.sh).
- **Evaluations:**
  - `uv run python -m harness_lab run --harness css_harness:create_session [--split validation|heldout]`
  - `uv run python -m css_harness.evals.dev_eval`
  - `--llm replay` reuses recorded model answers when there is no key.
  - The benchmark folders under `experiments/` have their own READMEs.
- **Seeds:** all Apertus calls use temperature 0; gateway calls take no seed, so the outputs can still vary slightly.
- **Exact commit:** `TODO: commit hash of the submission`.

## License

Creative Commons Attribution 4.0 (CC-BY-4.0). All HackApertus projects are open-sourced. The code is Apache-2.0 ([`LICENSE`](LICENSE)). The CSS name, logo and font, and the CC BY-NC voice recordings, are not covered; see [`src/mycss-mock/NOTICE.md`](src/mycss-mock/NOTICE.md).

## References

- Challenge and submission requirements: [`challenge_description.md`](challenge_description.md), [`hackathon/partners/css/requirements/`](hackathon/partners/css/requirements/README.md).
- Apertus v1.5: [huggingface.co/swiss-ai/Apertus-v1.5-70B](https://huggingface.co/swiss-ai/Apertus-v1.5-70B), [huggingface.co/swiss-ai/Apertus-v1.5-8B](https://huggingface.co/swiss-ai/Apertus-v1.5-8B).
- Swiss law on cost sharing: KVG Art. 64, KVV Art. 103–104, via [fedlex.admin.ch](https://www.fedlex.admin.ch/); our reading in [`legal-rules.md`](hackathon/partners/css/legal-rules.md).
