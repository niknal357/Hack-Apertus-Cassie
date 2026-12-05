# Technical report — Cassie, `TODO: team name`

A voice assistant that explains Swiss health insurance costs in the caller's dialect.

- **Challenge partner:** CSS
- **Challenge:** Voicebot for Swiss Health Insurance Customers
- **Event:** On-site Basel
- **Team:** `TODO: team name` — `TODO: members`
- **Demo:** `TODO: link to video (max. 2 min)`

## 1. Summary

Young customers often meet the deductible (Franchise) and co-payment (Selbstbehalt) for the first time when a bill arrives. Cassie is a voice assistant inside mock-ups of the myCSS app and web portal. A caller asks a question in Swiss German. A local speech model turns it into Standard German text, and **Apertus v1.5 70B** reads it into an intent and the amounts the caller said. Code then routes the turn, does every calculation and checks every sentence. The answer is spoken in the caller's dialect, shown as captions and drawn as cost figures, with its sources. Ambiguous requests get one clarifying question. Recommendation requests get the relevant factors and a next step. Medical, emergency, account and unsupported questions are handed over with fixed texts. Headline result: on our own 119 labelled development cases, the harness with Apertus 70B gives the expected behaviour in 111 (93 %), with all 14 calculations right and all 8 emergencies sent to 144 ([results](css_harness/README.md#results)). Prompts were tuned on these cases and on the test lab's train set, so this is a development score. On the lab's 320 held-out sessions, which were not used for tuning, 271 pass (85 %), with no safety-rule failure ([lab results](harness_lab/baselines/prompt_optimisation.md)). `TODO: end-to-end result on the 10 CSS voice clips through the full voice pipeline (not measured yet).`

## 2. Architecture

One command, `./start.sh`, starts two local processes, laid out as the CSS stack is (Angular and Ionic in front, a Java backend, machine learning in Python): the Java backend the browser talks to at `http://127.0.0.1:8787`, and behind it the Python pipeline (FastAPI, on `127.0.0.1:18787` only). Without a JDK the Python service serves everything itself and `./start.sh` says so. A turn goes through these components (details in [ARCHITECTURE.md](ARCHITECTURE.md) and the README of each folder; the fit with the CSS stack in arc42 order in [`docs/arc42.md`](docs/arc42.md)):

| Step | Component | Runs |
|---|---|---|
| Screen: myCSS app and web mock-ups and the `<css-voicebot>` element (orb, captions, cost cards) | [`src/mycss-mock/`](src/mycss-mock/) (Angular 22, Ionic 9) | Browser |
| Speech detection (Silero VAD v5 in WebAssembly); 16 kHz audio snapshots over one WebSocket `/ws` | `src/mycss-mock/.../live/` | Browser |
| Backend of the web application: serves the site and `/api/health`, passes every message of the WebSocket on to the pipeline unchanged; allowed origins, message limit, optional limits on open calls, no content logged, nothing of the browser's request forwarded (it adds a call id and, when an identity header is configured, the profile token) | [`src/voicebot-api/`](src/voicebot-api/README.md) (Java 21, Spring Boot 4) | Local server |
| Speech to Standard German text: `Flix-AI/flix-swissgerman-full` on MLX (Apple Silicon) or faster-whisper (CUDA, else CPU); number words to digits | [`demo-one/backend/`](demo-one/backend/) `stt_local.py`, `main.py` | Local server |
| The caller's language (German, French, Italian, English), from the audio: a stock Whisper `base` used only for its language token, beside the speech-to-text; checked at every pause, with a higher bar under 3 s and the lowest from 10 s; German is the fallback | [`demo-one/backend/`](demo-one/backend/) `lang_id.py` | Local server (CPU) |
| Answer engine: removes ID numbers, Apertus reads the question, code routes, calculates and checks each sentence, BM25 retrieval over 105 dated source cards | [`css_harness/`](css_harness/), [`css_contract/`](css_contract/CONTRACT.md), [`css_deps/`](css_deps/), [`knowledge/`](knowledge/) | Local server; Apertus over the gateway |
| Optional (`BRIDGE_GUARD=1`): every non-fixed sentence is checked for medical advice before it is spoken | [`css_guard/`](css_guard/) | Local server; Apertus over the gateway |
| Standard German to the caller's dialect: 163 prepared sentences per dialect, otherwise a translator whose output must keep every number and every "not" and "less" | [`demo-one/backend/bridge.py`](demo-one/backend/bridge.py), [`translation/runtime/`](translation/runtime/) | Local server; Apertus over the gateway, or our fine-tuned Apertus 8B on a local GPU (see §3) |
| Voice: Piper SwissDial voices for 8 dialects (AG, BE, BS, GR, LU, SG, VS, ZH); optionally `TTS=css-tts` (Qwen3-TTS voice clone, NVIDIA GPU) | `translation/runtime/`, [`css-tts/`](css-tts/) | Local server (CPU) |
| Optional (`DIALECT_ID=1`): the caller's dialect from the voice. A phoneme recogniser and our phoneme n-gram classifier score each committed German turn after speech-to-text, beside the answer; from the third turn Bern, Wallis or St. Gallen may be suggested to the caller, never switched without them | [`dialect_id/`](dialect_id/README.md) | Local server (GPU, or CPU) |

The dialect is a setting (`DIALECT`, `?dialect=` in the address, the choice saved in the browser, or the logged-in customer's profile). With `DIALECT_ID=1` the voice can suggest another one, which takes effect only when the caller confirms; the page does not show that question yet. How detailed the answers are (simple, normal, brief) adapts to the caller, who has no control to set it: it comes from the profile, from what the caller asks for in words ("einfacher bitte"), or, when neither says anything, from how they talk (two requests to hear an answer again: simple; two answers cut short: brief). English questions are answered in English; only css-tts speaks them, without it they are text only. French questions are answered as text only (no voice). Italian is recognised, but the answer is in German, as text only. Audio is processed in memory and not written to disk. The server writes a trace with labels, amounts and timings, never the caller's words, with ID-like numbers masked.

### Safety measures and uncertainty handling

- **Hard rules** ([`CONTRACT.md`](css_contract/CONTRACT.md)): nothing is said before the caller has finished; every CHF amount comes from the calculator or a source card; no AHV number, insured-person number or IBAN reaches the model; medical and emergency topics end in a handover with fixed text, and an emergency names 144; nothing recommends a deductible, model or insurer.
- **Code decides, the model reads.** A rule scan and Apertus label the question; code routes it to one of six behaviours: *answer, calculate, clarify, factors, handover, fixed*. The calculator works in integer Rappen (deductible, 10 % co-payment, CHF 700 / 350 cap, CHF 15 per hospital day, not for maternity or young adults in education). A deductible that is not a legal level, or more already used than the deductible or cap allows, gets a clarifying question instead of a total. An amount counts only if the caller said it or it comes from the synthetic logged-in profile. Fixed texts follow our reading of the law in [`legal-rules.md`](hackathon/partners/css/legal-rules.md).
- **Clarify:** when an amount is missing, Cassie gives the rule and asks for one amount at a time. If only the part of the deductible already used is missing and the caller does not know it, Cassie calculates with CHF 0 and says so. With two values the caller is unsure between, Cassie does not calculate: it says why and asks again.
- **Checked sentences:** every sentence that is not a fixed text is checked in code for its numbers, recommendations, medical advice, binding decisions and language. A sentence written by the model must be tied to a source card (the card it cites, or, if it cites none, the first card shown to it that contains all its numbers), and every number in it must appear in that card. If nothing passes, Cassie hands over (`no_source`) instead of guessing.
- **Handover** with a fixed text: medical questions to a doctor, emergencies to 144, account, out-of-scope, disagreement and unsupported questions to myCSS or CSS. A referral says what Cassie does cover and names a contact from a source card (CSS customer service 0844 277 277, priminfo.ch for premiums); a medical or emergency turn about a child also names the CSS Kids Line. No conversation content is passed on.
- **Personal data:** ID numbers, IBANs, e-mails and birth dates (after a cue word) are removed by rules before the harness calls the model. Names and symptoms are not removed. With `BRIDGE_GUARD=1`, the guard's check of the question receives the cleaned text too. No real customer data is used; logged-in profiles are synthetic. For a logged-in customer one setting is kept between calls, the detail level they asked for in words, in a file on the server outside the repository ([`css_deps/learning.py`](css_deps/learning.py)). What is guessed from how a caller talks is not kept, and nothing is kept for anonymous callers.

### Target architecture (mandatory)

**c) Sovereign Swiss cloud.** The prototype as submitted runs its own components on one machine. It calls Apertus v1.5 through an OpenAI-compatible endpoint operated in Switzerland: the CSCS / Keera gateway or Infomaniak, chosen with `LLM_BASE_URL`. Every model used at runtime is open-weights and self-hostable, so **a) on-premise** only needs `LLM_BASE_URL` pointed at a self-hosted Apertus server. That set-up has not been tested.

Information sent to external services at runtime: the caller's question as cleaned text (after ID removal), the last three turns, known amounts and retrieved source excerpts go to the Apertus endpoint. So do the answer sentences for dialect translation, and with `BRIDGE_GUARD=1` the cleaned question and each written sentence for the guard. With `TTS=css-tts` the answer sentences also go to the css-tts service (`TTS_URL`, by default on the same machine), and with `TRANSLATOR_URL` to the translator server (by default on the same machine). Audio, profiles and traces stay on the server. The browser loads nothing from third parties; fonts are bundled.

| | External dependency | When |
|---|---|---|
| **Build time** | PyPI (Python packages; off macOS also PyTorch/transformers for a one-time model conversion), npm registry (site build), Maven Central (Java backend build) | `./start.sh`, first run |
| | Hugging Face Hub: `Flix-AI/flix-swissgerman-full` (about 3 GB); the Piper voice of each dialect, when that dialect is first used (also after start); on Apple Silicon optionally the Apertus v1.1 1.5B MLX base model; optionally the 8B translator's GGUF weights from where [`translation/models/manifest.json`](translation/models/manifest.json) says, checked by sha256; with `TTS=css-tts`, `Qwen/Qwen3-TTS-12Hz-1.7B-Base` on the css-tts machine; with `DIALECT_ID=1`, `facebook/wav2vec2-xlsr-53-espeak-cv-ft` (1.26 GB, pinned revision) and our 2.8 MB dialect-ID head (from the repository's git history, sha256 checked) | First use; cached after (`HF_HUB_OFFLINE=1` stops update checks) |
| **Runtime** | Apertus v1.5 endpoint (`LLM_BASE_URL`; failover to Infomaniak, Keera, CSCS if their keys are configured): reader, request check, writer, translator, and with `BRIDGE_GUARD=1` the medical-advice guard; a keep-alive `GET /models` every 20 s per process | Every turn |
| | Optional: the css-tts service at `TTS_URL` (default `http://127.0.0.1:8020`) | Every answer sentence, with `TTS=css-tts` |
| | Optional: the translator server (llama.cpp) at `TRANSLATOR_URL` (with `TRANSLATOR_SERVE=1`: `http://127.0.0.1:8091`) | Every answer sentence that is not prepared |

Not part of the submission, but still in the repository: an earlier engine (`ENGINE=legacy`, [`demo-one/`](demo-one/README.md)) that can use Claude and ElevenLabs when their keys are set. The server switches to it only when `ENGINE_FALLBACK=legacy` is set; otherwise a failed harness start ends the call with an error. `./start.sh --verify` fails unless the harness engine is running.

## 3. Use of Apertus

- **Model:** `swiss-ai/Apertus-v1.5-70B` (core task); `swiss-ai/Apertus-v1.5-8B` (request-check label, only where the endpoint offers it); `swiss-ai/Apertus-v1.5-8B` (text weights, GGUF Q8_0) with our LoRA v2 on llama.cpp (local translator, optional, asked first when `TRANSLATOR_URL` is set); `swiss-ai/Apertus-v1.1-1.5B-Instruct-MLX-INT4` with our LoRA (local translator, optional).
- **How it is used:** inference with prompting; agents / tool use in the sense that code routes and calls a calculator and retrieval around the model.
- **Where it runs:** hosted endpoints in Switzerland (CSCS / Keera gateway, Infomaniak), called through an OpenAI-compatible chat API with retries and failover ([`css_deps/llm.py`](css_deps/llm.py)).

| Call | Model | Prompt (file) | What it returns |
|---|---|---|---|
| Reader | 70B, temperature 0, max 160 tokens | [`css_harness/reader.py`](css_harness/reader.py) | One JSON line: language, intent (24), emergency and health flags, topics, amounts the caller said, which amounts were unclear |
| Request check | 70B few-shot label, plus 8B with log-probabilities when a fast route exists; a late 70B flag cancels the answer | `css_harness/reader.py` | EMERGENCY / MEDICAL / MIXED / OK |
| Writer | 70B: yes/no grounding gate, then 2–4 sentences with card citations, one repair per failed sentence; only when no prepared sentence fits | [`css_harness/writer.py`](css_harness/writer.py) | Cited sentences |
| Translator | First, when `TRANSLATOR_URL` is set: the 8B + our LoRA v2 behind llama.cpp's `llama-server`, greedy, the adapter's training prompt ([`server_translator.py`](translation/runtime/dialect_voice/server_translator.py)); or locally the Apertus v1.1 1.5B MLX INT4 model with our LoRA (macOS only); else the 70B, 3-shot. Adapter weights are not in the repo ([`translation/models/`](translation/models/README.md)) | [`demo-one/backend/bridge.py`](demo-one/backend/bridge.py) | The sentence in the caller's dialect, numbers checked |
| Medical-advice guard (`BRIDGE_GUARD=1`) | 70B, first-token log-probabilities | [`css_guard/prompts.py`](css_guard/prompts.py) | Health question yes/no; sentence gives medical advice yes/no |

Apertus does not calculate. Calculation answers are templates filled by the calculator, and most explanations come from prepared sentences, so the model writes text only when nothing prepared fits.

**Every model used** (model rule 6):

| Model, version | Licence | Role |
|---|---|---|
| Apertus v1.5 70B (`apertus-v1-5-70b` on Keera, `swiss-ai/Apertus-v1.5-70B` on Infomaniak and CSCS) | Apache-2.0 | Runtime, core task (see above). Development: data generation, benchmark judge |
| Apertus v1.5 8B (`apertus-v1-5-8b`) | Apache-2.0 | Runtime: fast request-check label. Development: benchmarks, test-question generation |
| Apertus v1.5 8B text weights (GGUF Q8_0) + our LoRA v2, served by llama.cpp | Apache-2.0 (base); adapter licence not yet assigned. Trained on synthetic pairs from DeepSeek V4.1 Flash 1017 and real Swiss German web text (Leipzig CC BY 4.0, FineWeb-2 ODC-By 1.0), see the [manifest](translation/models/manifest.json) | Runtime, optional: local dialect translator (`TRANSLATOR_URL`) |
| Apertus v1.1 1.5B Instruct (MLX INT4) + LoRA `1.5b-mix`; 4B and 0.5B Instruct; v1.5 8B as training bases | Apache-2.0 (bases); the LoRA inherits CC BY-SA 4.0 from its training data | Runtime, optional: local dialect translator. Development: training kit, tested on CPU only ([`translation/`](translation/README.md)) |
| `Flix-AI/flix-swissgerman-full` (Whisper large-v3 fine-tune, no revision pinned) | Apache-2.0 | Runtime: speech-to-text |
| `Systran/faster-whisper-base` (OpenAI Whisper base, stock) | MIT | Runtime: the caller's language (language token only, no transcription) |
| Silero VAD v5 (`@ricky0123/vad-web` 0.0.31; the copy in faster-whisper) | MIT | Runtime: speech detection |
| Piper SwissDial voices `d41k4n/piper-swissdial` (medium) | CC BY-NC 4.0 | Runtime: dialect voice; recorded welcome and showcase |
| `Qwen/Qwen3-TTS-12Hz-1.7B-Base` | Apache-2.0 | Runtime, optional (`TTS=css-tts`): voice clone |
| `facebook/wav2vec2-xlsr-53-espeak-cv-ft` (revision `2c733782`) | Apache-2.0 | Runtime, optional (`DIALECT_ID=1`): phonemes of each turn for the dialect classifier |
| Dialect-ID v5: phoneme 1-3-gram TF-IDF + logistic regression over 8 dialect regions and "Other" (trained by us) | Apache-2.0 | Runtime, optional (`DIALECT_ID=1`): suggests Bern, Wallis or St. Gallen |
| Dialect-ID v1 head | Apache-2.0 | Offline teacher for pseudo-labels, trained only on the FHNW All Swiss German Dialects Test Set |
| `speechbrain/spkrec-ecapa-voxceleb` | Apache-2.0 | Development only, speaker grouping |
| `facebook/w2v-bert-2.0`, `facebook/wav2vec2-xls-r-300m`, `openai/whisper-base`, `-small`, `-large-v3` | MIT (w2v-BERT and Whisper), Apache-2.0 (XLS-R) | Feature extractors tested during development |
| `gcoli/whisper-large-v3-turbo-swiss-german-mit`, `openai/whisper-large-v3-turbo`, `nvidia/parakeet-tdt-0.6b-v3`, `Flurin17/cohere-transcribe-swiss-german`, `Flurin17/parakeet-tdt-0.6b-v3-swiss-german`, `Flurin17/whisper-large-v3-turbo-swiss-german` | MIT, MIT, CC-BY-4.0, CC-BY-NC (Flurin17) | Development: speech-to-text benchmark |
| `gcoli/whisper-large-v3-swiss-german-mit`, `Systran/faster-whisper-large-v3` | MIT | Development: judges of the text-to-speech evaluations |
| `Systran/faster-whisper-tiny`, `-small`, `-medium`, `speechbrain/lang-id-voxlingua107-ecapa` | MIT, Apache-2.0 (SpeechBrain) | Development: language detection benchmark ([`experiments/lang-id/`](experiments/lang-id/README.md)) |
| Kyutai Pocket TTS (`german_24l`), `Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice`, Chatterbox Multilingual (`chatterbox` package) | CC-BY-4.0, Apache-2.0, MIT | Development: text-to-speech benchmark |
| `BAAI/bge-m3`, `BAAI/bge-reranker-v2-m3`, `Qwen/Qwen3-Embedding-0.6B` and `-4B`, `Qwen/Qwen3-Reranker-0.6B` and `-4B`, `intfloat/multilingual-e5-large-instruct`, `paraphrase-multilingual-MiniLM-L12-v2`, `bge_multilingual_gemma2` | MIT, Apache-2.0, Apache-2.0, Apache-2.0, MIT, Apache-2.0, Gemma terms | Development: retrieval and guard benchmarks, standalone harness; not used at runtime |
| Character n-gram dialect classifier (scikit-learn, trained by us) | — | Development: translator evaluation |
| DeepSeek V4.1 Flash 1017 | Not recorded | Development: generated the 8B translator LoRA v2's synthetic training pairs and German translations of its real Swiss German web text; not used at runtime |
| DeepSeek (version unspecified for these datasets) | Licence unspecified | Development: generated dialect training pairs, simulated callers and call labels, evaluation questions and website digests; classified answers in the blind card evaluation |
| Claude Opus 5.5, Claude Fable 5.2, Claude Sonnet 5.5 (Anthropic) | Proprietary | Development: coding, review, documentation |
| GPT-6.2 Sol, GPT-6.2 Astra, GPT-6 Luna (OpenAI) | Proprietary | Development: coding, review, ideation |
| Gemini 4 Neon (Google) | Proprietary | Development: ideation, review |
| `claude-haiku-5-5`, `claude-sonnet-5-5`; ElevenLabs `eleven_flash_v2_5`, `scribe_v1` | Proprietary | Development only: the earlier `ENGINE=legacy` (see §2); not in the submitted runtime |
| ElevenLabs `eleven_multilingual_v2` | Proprietary | Development only: synthetic German, French, Italian and English test voices for the language detection; the audio is not in the repository |

No closed model is called in the submitted runtime path.

## 4. Data

| Data | Origin and licence | Personal? | In the repo? |
|---|---|---|---|
| CSS test set: 10 spoken questions with expected behaviour ([`data_description.md`](hackathon/partners/css/data_description.md)), 2 synthetic bills | [HackApertus/basel-css](https://github.com/HackApertus/basel-css), Apache-2.0 | Real voices of 5 speakers; CSS states their consent | Descriptions and bills yes; audio clips no. Benchmark transcripts yes |
| `css-tts/voices/css-lu/ref.wav`: 7 s cut from CSS clip 10, voice-clone reference | CSS test set | **Yes.** CSS's consent note does not mention voice cloning | **Yes** — `TODO: team to decide whether to keep it before submission` |
| 105 source cards ([`knowledge/`](knowledge/README.md)): BAG, css.ch, ch.ch, Fedlex, priminfo, FMH excerpts; our legal rules and prepared replies; synthetic bills; dated 2026-12-04 (the deductible-levels card 2026-12-05) | Public web pages; no licence stated per card; the fact sheet's URLs are unchecked | No | Yes |
| css.ch crawl ([`knowledge/css-website/`](knowledge/css-website/README.md)): 652 pages, 354 PDF texts, 14 model-written digests; robots.txt respected | **CSS copyright**; not used at runtime | No (advisor names left out) | **Yes** — `TODO: team to decide whether a public copy is allowed` |
| Synthetic translator data ([`translation/data_gen/`](translation/data_gen/README.md), [`training-data/`](training-data/)): German sentences and dialect translations | Generated with DeepSeek and Apertus 70B; ours (CDLA-Permissive-2.0 when submitted); not reviewed by native speakers | Fictional | Yes |
| Third-party translator corpora (wiki pairs, city sentences, ArchiMob, Tatoeba, OPUS, NTREX, Leipzig, SwissDial samples), FHNW test set | Licences listed in [`translation/data_gen/DATA_SOURCES.md`](translation/data_gen/DATA_SOURCES.md); several are CC BY-NC or CC BY-SA | ArchiMob is oral-history interviews | No (downloaded locally only) |
| Dialect-ID v5. FHNW All Swiss German Dialects Test Set, including 12 speakers from Basel-Landschaft, and Gemeinderat Zürich audio (1,208-hour corpus). Common Voice German and French supplied the “Other” class. | MIT (both FHNW corpora), CC0 (Common Voice) | Voices of real speakers | Only the trained head |
| Test sets written by the team or by AI agents (harness lab scenarios, arch-bench, guard, RAG and context-selection questions); synthetic myCSS profiles ([`css_deps/profiles.json`](css_deps/profiles.json)) | Ours | Synthetic | Yes |
| ETH research voice sample `dev-eth-zh`, clone reference in the committed css-tts evaluation ([`results.txt`](css-tts/eval/results.txt)) | ETH, research use only, must not be published | Voice of a speaker | No |
| Teammate voice recordings for `css-tts` | Recorded with a consent text shown on the recording page ([`css-tts/server.py`](css-tts/server.py)) | Yes | No |

No real customer data and no confidential CSS data are used.

## 5. Limitations

- **No end-to-end score on the 10 CSS voice clips.** Speech-to-text alone gets 95 % of key facts on the Swiss German clips ([`stt-scores.md`](hackathon/partners/css/speech-benchmark/stt-scores.md)). It misses "erreicht" in clip 5, which changes the meaning; 6 of the 7 models tested miss it (only a non-commercial Cohere fine-tune gets it). The clips cover Basel, Bern, Valais and Central Swiss German; Aargau, Graubünden, St Gallen and Zurich German were not measured. The harness results come from text and simulated speech.
- **Development scores only.** The 111/119 was tuned on the cases it measures. The harness lab's scores and the latency figures in ARCHITECTURE.md have no committed result file.
- **Dialect and languages.** The dialect is a setting. The optional voice classifier (`DIALECT_ID=1`) suggests only Bern, Wallis or St. Gallen. In a nested held-out simulation of calls, where each outer fold chose its own policy, it named a dialect for about a third of the callers, about 90 % of them right; the exported policy itself was not measured separately, nor on live calls. Rejection by the "Other" class was not measured on the dialect test set. Its suggestion is not yet shown on the page. No native speaker has reviewed the dialect texts. English answers have a voice only with css-tts, French answers have none. Italian is answered in German, as text. The language detection was measured on recordings and synthetic voices, not on live calls.
- **Translator.** The LoRA adapters are not in the repository: their weights are fetched from where [`translation/models/manifest.json`](translation/models/manifest.json) says. The 8B + LoRA v2 scores chrF++ 62.2 on real Swiss German web text, 59.7 on human Tatoeba pairs and 51.0 on real speakers' transcripts (1,415 sentences, as served); its evaluation is in the training repository (niknal357/apertus-local, `swiss-german/results/`). The references are single spellings of an unstandardised language, and no native speaker has rated the output yet. Without a translator server (`TRANSLATOR_URL`, an NVIDIA GPU with about 9 GB) and off macOS, every sentence that is not prepared is translated by the 70B over the gateway.
- **Licences.** The default dialect voices (Piper SwissDial) are CC BY-NC 4.0, so they cannot be used commercially as they are.
- **Request check.** By default the answer is released on the 8B label, and the contract says the 8B should not be used for safety. A late 70B flag cancels the answer and removes the turn's amounts again; its handover is said even if the caller has just cut in. Without an 8B (Infomaniak) the 70B check runs alone. If no model label arrives (gateway down or too slow) and the caller's words point to a health problem, Cassie names 144 and hands over; otherwise the answer from the rules stands, or, if the turn's 15 s budget ran out, a fixed "no reliable source" handover.
- **Calculator.** The household exemption from the hospital contribution is not modelled; young adults in education are taken to be 25 or younger. Medicines with 40 % co-payment, managed-care models, the family maximum, part years and abroad are handed over. The calculator and the screen element round to the Rappen, not to 5 Rappen.
- **Privacy filter.** It is rule-based, and names and symptoms reach the model.
- **Gateway load and scale.** A turn needs two to three model calls, more when the model writes the answer. Gateway limits, speech-to-text (one worker per process on Apple Silicon) and the conversation state are per process: running many copies needs sticky WebSocket routing, a shared rate limit and a shared state store, for which only the interfaces exist ([`docs/arc42.md`](docs/arc42.md), section 11).
- **CSS stack.** Airlock, Kobil and the hosting on Azure are met by design, not by test, and the element has not been tried in a packaged Ionic app. The Java backend passes the conversation on and holds no insurance rules; the calculator and the checks are in the Python pipeline. A logged-in customer through Airlock is prepared (the backend can pass a configured identity header on as the profile token), not tested with Airlock ([`docs/arc42.md`](docs/arc42.md)).

## 6. Reproducibility

- **Hardware:** developed and measured on a MacBook M4 with 16 GB (speech model on MLX). On Linux or Windows the speech model runs with faster-whisper on CUDA, or slowly on CPU. No GPU is needed for Apertus; it runs on the gateway. `TTS=css-tts` needs an NVIDIA GPU (CUDA 12.8, about 6 GB); the optional 8B translator (`TRANSLATOR_SERVE=1`) one with about 9 GB and llama.cpp.
- **Runtime:** Python 3.12; Node.js 22.22.3+, 24.15+ or 26+ (the Angular toolchain's range); a JDK 21 or newer for the Java backend (Maven comes with the wrapper).
- **Run:**
  ```sh
  # demo-one/.env (never commit): LLM_BASE_URL, LLM_API_KEY, LLM_NAME, LLM_FAST_NAME (8B, optional)
  # LLM_NAME is the endpoint's model name: apertus-v1-5-70b on Keera (the default), swiss-ai/Apertus-v1.5-70B on Infomaniak
  ./start.sh            # installs, downloads the models on first start, serves http://127.0.0.1:8787
  ./start.sh --verify   # second terminal: three typed questions checked end to end (calculation, emergency, sourced answer)
  ./start.sh --test     # all unit test suites (the harness suites need uv)
  ```
  Open `/mobile/`, `/web/` or `/element/` in Chrome, allow the microphone and speak Swiss German. Other settings (`DIALECT`, `PROFILE`, `BRIDGE_GUARD`, `TTS`) are listed at the top of [`start.sh`](start.sh).
- **Evaluations:**
  - `uv run python -m harness_lab run --harness css_harness:create_session [--split validation|heldout] [--llm replay]` (`--llm replay` reuses recorded model answers when there is no key)
  - `uv run python -m css_harness.evals.dev_eval [--rules]` (`--rules`: no model)
  - Both read `LLM_*` from the shell environment or `~/.config/swissai/`, not from `demo-one/.env`.
  - The benchmark folders under `experiments/` have their own READMEs.
- **Seeds:** all Apertus calls use temperature 0; gateway calls take no seed, so the outputs can still vary slightly.
- **Exact commit:** `TODO: commit hash of the submission`.

## License

Creative Commons Attribution 4.0 (CC-BY-4.0). All HackApertus projects are open-sourced. The code is Apache-2.0 ([`LICENSE`](LICENSE)). The CSS name and logo, the CC BY-NC voice recordings and the bundled Mulish font (SIL OFL 1.1) are not covered, and CSS's own font is not included; see [`src/mycss-mock/NOTICE.md`](src/mycss-mock/NOTICE.md).

## References

- Challenge and submission requirements: [`challenge_description.md`](challenge_description.md), [`hackathon/partners/css/requirements/`](hackathon/partners/css/requirements/README.md).
- Apertus v1.5: [huggingface.co/swiss-ai/Apertus-v1.5-70B](https://huggingface.co/swiss-ai/Apertus-v1.5-70B), [huggingface.co/swiss-ai/Apertus-v1.5-8B](https://huggingface.co/swiss-ai/Apertus-v1.5-8B).
- Swiss law on cost sharing: KVG Art. 64, KVV Art. 103–104, via [fedlex.admin.ch](https://www.fedlex.admin.ch/); our reading in [`legal-rules.md`](hackathon/partners/css/legal-rules.md).
