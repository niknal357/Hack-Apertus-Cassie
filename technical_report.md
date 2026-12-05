# Technical report — Cassie, `TODO: team name`

A voice assistant that explains Swiss health insurance costs in the caller's dialect.

- **Challenge partner:** CSS
- **Challenge:** Voicebot for Swiss Health Insurance Customers
- **Event:** On-site Basel
- **Team:** `TODO: team name` — `TODO: members`
- **Demo:** `TODO: link to video (max. 2 min)`

## 1. Summary

Young customers often meet the deductible (Franchise) and co-payment (Selbstbehalt) for the first time when a bill arrives. Cassie is a voice assistant inside mock-ups of the myCSS app and web portal. A caller asks a question in Swiss German. A local speech model turns it into Standard German text. **Apertus v1.5 70B** writes the answer from 53 dated rule cards. Its first line is a label that tells code what the turn is: an answer, a bill to calculate, an insurance question without a source, an unclear request, or another topic. Code does every calculation and checks every sentence before it is spoken. The answer is spoken in the caller's dialect, shown as captions and drawn as cost figures, with its sources. A missing amount is asked for, an unclear request gets a question back, and an answer ends with a follow-up question when a next step fits. Recommendation requests get the relevant factors and a next step. Medical, emergency and account questions get fixed texts and a handover. Headline result: in a live test of 63 turns Apertus chose the right label in 61, and in 25 of 27 calculations every figure was exact ([results](css_harness/README.md#measured-5-dec-2026-apertus-70b-on-keera-bm25-search)). The prompt was tuned on these turns, so this is a development score. On 100 hidden test personas, simulated callers in multi-turn conversations that the harness developers cannot read, 47 passed in the latest full run (36 in the first); a pass needs no critical failure such as a wrong amount, and the caller's goal reached ([`persona_lab`](persona_lab/README.md)). `TODO: end-to-end result on the 10 CSS voice clips through the full voice pipeline (not measured yet).`

## 2. Architecture

One command, `./start.sh`, starts two local processes, laid out as the CSS stack is (Angular and Ionic in front, a Java backend, machine learning in Python): the Java backend the browser talks to at `http://127.0.0.1:8787`, and behind it the Python pipeline (FastAPI, on `127.0.0.1:18787` only). Without a JDK the Python service serves everything itself and `./start.sh` says so. A turn goes through these components (details in [ARCHITECTURE.md](ARCHITECTURE.md) and the README of each folder; the fit with the CSS stack in arc42 order in [`docs/arc42.md`](docs/arc42.md)):

| Step | Component | Runs |
|---|---|---|
| Screen: myCSS app and web mock-ups and the `<css-voicebot>` element (orb, captions, cost cards) | [`src/mycss-mock/`](src/mycss-mock/) (Angular 22, Ionic 9) | Browser |
| Speech detection (Silero VAD v5 in WebAssembly); 16 kHz audio snapshots over one WebSocket `/ws` | `src/mycss-mock/.../live/` | Browser |
| Backend of the web application: serves the site and `/api/health`, passes every message of the WebSocket on to the pipeline unchanged; allowed origins, message limit, optional limits on open calls, no content logged, nothing of the browser's request forwarded (it adds a call id and, when an identity header is configured, the profile token) | [`src/voicebot-api/`](src/voicebot-api/README.md) (Java 21, Spring Boot 4) | Local server |
| Speech to Standard German text: `Flix-AI/flix-swissgerman-full` on MLX (Apple Silicon) or faster-whisper (CUDA, else CPU); number words to digits | [`demo-one/backend/`](demo-one/backend/) `stt_local.py`, `main.py` | Local server |
| The caller's language (German, French, Italian, English), from the audio: a stock Whisper `base` used only for its language token, beside the speech-to-text; checked at every pause, with a higher bar under 3 s and the lowest from 10 s; German is the fallback | [`demo-one/backend/`](demo-one/backend/) `lang_id.py` | Local server (CPU) |
| Answer engine: removes ID numbers, finds the rule cards (BM25 over 53 dated cards, 7 of them in every prompt), Apertus writes the answer, code calculates and checks each sentence | [`css_harness/`](css_harness/README.md), [`css_contract/`](css_contract/CONTRACT.md), [`css_deps/`](css_deps/), [`knowledge/cards/`](knowledge/cards/README.md) | Local server; Apertus over the gateway |
| Medical-advice guard: reads the question and every sentence Apertus wrote before it is spoken | [`css_guard/`](css_guard/) | Local server; Apertus over the gateway |
| Standard German to the caller's dialect: prepared sentences per dialect for the fixed texts and calculation sentences, otherwise a translator whose output must keep every number and every "not" and "less" | [`demo-one/backend/bridge.py`](demo-one/backend/bridge.py), [`translation/runtime/`](translation/runtime/) | Local server; Apertus over the gateway, or our fine-tuned Apertus 8B on a local GPU (see §3) |
| Voice: css-tts (Qwen3-TTS voice clone) reads the dialect sentences of all 8 dialects (AG, BE, BS, GR, LU, SG, VS, ZH) in two accents: Bernese for BE, a Lucerne speaker's for the other 7, one sentence at a time per call; a sentence it cannot voice (service down, busy or too slow) is shown as a caption only | [`css-tts/`](css-tts/), [`demo-one/backend/bridge.py`](demo-one/backend/bridge.py) | Local server (NVIDIA GPU) |
| Optional (`DIALECT_ID=1`): the caller's dialect from the voice. A phoneme recogniser and our phoneme n-gram classifier score each committed German turn after speech-to-text, beside the answer; the voice switches to the dialect heard most over the call's turns so far, any of the 8, without asking | [`dialect_id/`](dialect_id/README.md) | Local server (GPU, or CPU) |

The dialect is a setting (`DIALECT`, `?dialect=` in the address, the choice saved in the browser, or the logged-in customer's profile). With `DIALECT_ID=1` the voice switches by itself to the dialect heard most in the caller's German turns, from the first turn on. How detailed the answers are (simple, normal, brief) adapts to the caller, who has no control to set it: it comes from the profile, from what the caller asks for in words ("einfacher bitte"), or, when neither says anything, from how they talk (two requests to hear an answer again: simple; two answers cut short: brief). English and French questions are answered in that language; only css-tts speaks them, without it they are text only. Sentences the harness gives in Italian (its fixed texts, such as the emergency notice) are spoken by a synthetic Italian voice of css-tts; where it answers an Italian caller in German, that answer is shown as text. Audio is processed in memory and not written to disk. The server writes a trace with labels, amounts and timings, never the caller's words, with ID-like numbers masked.

### Safety measures and uncertainty handling

- **Hard rules** ([`CONTRACT.md`](css_contract/CONTRACT.md)): nothing is said before the caller has finished; every CHF amount comes from the calculator or a source card; no AHV number, insured-person number or IBAN reaches the model; medical and emergency topics end in a handover with fixed text, and an emergency names 144; nothing recommends a deductible, model or insurer.
- **The model writes, code decides and checks.** Word lists answer four kinds of question without the model: emergencies (the 144 sentence first; thoughts of suicide get the helpline 143 before it), "which deductible should I take?" (the fixed factors reply), "show me all levels" (a table from the calculator) and a request for a person (handover). Everything else goes to Apertus, whose label line selects the behaviour (*answer, calculate, clarify, factors, handover, fixed* in the contract). The calculator works in integer Rappen (deductible, 10 % co-payment, CHF 700 / 350 cap, CHF 15 per hospital day, not for young adults in education) and keeps the state within a call, per person and treatment year, so a second bill counts on top of the first and a what-if does not. An amount counts only if the caller said it or it comes from the synthetic logged-in profile. Fixed texts follow our reading of the law in [`legal-rules.md`](hackathon/partners/css/legal-rules.md).
- **Uncertainty:** a missing amount is asked for, once. If the deductible still does not come, Cassie calculates with the ordinary CHF 300 and says so; if only the part already used is unknown, she calculates with CHF 0 and says so. A calculation is called a non-binding estimate (said once per call), and the statement from CSS is named as the one that counts. An insurance question the rule cards do not cover is not answered: Cassie says so and names CSS customer service. When Apertus cannot tell what a request means ("Can I still switch?": the deductible, the model or the insurer?), it asks one question back that names the possible meanings, and not twice in a row.
- **Follow-up questions:** Cassie ends a turn with one question when a next step fits (after the deductible: the co-payment; after a rule: a calculation with the caller's bill; after a calculation: the same bill at every deductible level). Code picks and words it from a fixed list, each with an action behind it, so a "yes" or "no" is read without a model call; in a live trial Apertus, told to ask when natural, asked in 0 of 7 answers. No follow-up question comes after an emergency, a health question, a handover or a refusal, and none in the answer after a "no" ([details](css_harness/README.md#follow-up-questions)).
- **Checked sentences:** every sentence Apertus writes is checked in code before it is spoken. Each number must stand in a rule card shown to the model, in the calculation, in what the caller said or in the profile. No recommendation, no binding promise, no question about the caller's health or identity, no control label, no sentence already said in the last turns. A near-copy of a fixed legal sentence is replaced by the exact wording. A sentence that fails is not spoken.
- **Medical advice:** [`css_guard`](css_guard/) reads the question while the answer is being written; nothing is spoken before its verdict. A flagged question gets fixed sentences only (144 first, then "I cannot judge that medically, please see a doctor") and its wording enters no later prompt. A flagged question that is also about costs is answered, and the doctor and 144 sentences follow. A flagged sentence stops the answer: Apertus is given the reason only, never the flagged text, closes in one or two checked sentences, and code adds the fixed sentences. If the guard was sure the question was not about health, only the flagged sentence is left out.
- **Handover** with a fixed text: medical questions to a doctor, emergencies to 144, account questions to myCSS, uncovered insurance questions and a request for a person to CSS customer service. Cassie never says a phone number except 144 and 143: she says where to look, and the screen opens CSS's own contact options (the same two as in the myCSS help panel), each a link that calls. Other topics get one friendly sentence and no handover. No conversation content is passed on.
- **Personal data:** ID numbers, IBANs, phone numbers, e-mails and dates of birth are removed by rules before any model sees the text. Names and symptoms are not removed. No real customer data is used; logged-in profiles are synthetic and hold nothing medical. Only for a logged-in customer who said yes to a separate question (off by default), how they like things explained is kept between calls, in one file on the server outside the repository ([`css_deps/learning.py`](css_deps/learning.py)): the detail level and preferences such as "short", "with examples" and the terms already explained. These are preferences, never a judgement of the person; the customer can see them, and they are deleted when the yes is withdrawn. The page does not ask that question yet, so nothing is kept in the demo. Nothing is kept for anonymous callers.

### Target architecture (mandatory)

**c) Sovereign Swiss cloud.** The prototype as submitted runs its own components on one machine. It calls Apertus v1.5 through an OpenAI-compatible endpoint operated in Switzerland: the CSCS / Keera gateway or Infomaniak, chosen with `LLM_BASE_URL`. Every model used at runtime is open-weights and self-hostable, so **a) on-premise** only needs `LLM_BASE_URL` pointed at a self-hosted Apertus server. That set-up has not been tested.

Information sent to external services at runtime: the caller's question as cleaned text (after ID removal), the last six turns, the rule cards and, for a logged-in customer, the deductible, the amounts paid this year, the insurance model and the stored preferences go to the Apertus endpoint. So do the answer sentences for dialect translation and for the guard, and after the call of a customer who agreed, the cleaned conversation once more to update the preferences. The answer sentences also go to the css-tts service (`TTS_URL`, by default on the same machine), and with `TRANSLATOR_URL` to the translator server (by default on the same machine). Audio, profiles and traces stay on the server. The browser loads nothing from third parties; fonts are bundled.

| | External dependency | When |
|---|---|---|
| **Build time** | PyPI (Python packages; off macOS also PyTorch/transformers for a one-time model conversion), npm registry (site build), Maven Central (Java backend build) | `./start.sh`, first run |
| | Hugging Face Hub: `Flix-AI/flix-swissgerman-full` (about 3 GB); on Apple Silicon optionally the Apertus v1.1 1.5B MLX base model; optionally the 8B translator's GGUF weights from where [`translation/models/manifest.json`](translation/models/manifest.json) says, checked by sha256; `Qwen/Qwen3-TTS-12Hz-1.7B-Base` on the css-tts machine; with `DIALECT_ID=1`, `facebook/wav2vec2-xlsr-53-espeak-cv-ft` (1.26 GB, pinned revision) (our 2.8 MB dialect-ID head is in the repository, sha256 checked) | First use; cached after (`HF_HUB_OFFLINE=1` stops update checks) |
| **Runtime** | Apertus v1.5 endpoint (`LLM_BASE_URL`; failover to Infomaniak, Keera, CSCS if their keys are configured): answer, medical-advice guard, translator; a keep-alive `GET /models` every 20 s per process | Every turn |
| | The css-tts service at `TTS_URL` (default `http://127.0.0.1:8020`) | Every answer sentence |
| | Optional: the translator server (llama.cpp) at `TRANSLATOR_URL` (with `TRANSLATOR_SERVE=1`: `http://127.0.0.1:8091`) | Every answer sentence that is not prepared |

Not part of the submission, but still in the repository: an earlier engine (`ENGINE=legacy`, [`demo-one/`](demo-one/README.md)) that can use Claude and ElevenLabs when their keys are set. The server switches to it only when `ENGINE_FALLBACK=legacy` is set; otherwise a failed harness start ends the call with an error. `./start.sh --verify` fails unless the harness engine is running.

## 3. Use of Apertus

- **Model:** `swiss-ai/Apertus-v1.5-70B` (core task: it writes every answer that is not a fixed text); `swiss-ai/Apertus-v1.5-8B` (text weights, GGUF Q8_0) with our LoRA v2 on llama.cpp (local translator, optional, asked first when `TRANSLATOR_URL` is set); `swiss-ai/Apertus-v1.1-1.5B-Instruct-MLX-INT4` with our LoRA (local translator, optional).
- **How it is used:** inference with prompting and retrieval (RAG over rule cards); tool use in the sense that the model's label line makes code call the calculator. Each prompt is one user message without a system prompt of our own; all prompts are in [`css_harness/prompt.py`](css_harness/prompt.py).
- **Where it runs:** hosted endpoints in Switzerland (CSCS / Keera gateway, Infomaniak), called through an OpenAI-compatible chat API with retries and failover ([`css_deps/llm.py`](css_deps/llm.py)).

| Call | Model | Prompt (file) | What it returns |
|---|---|---|---|
| Answer | 70B, streamed, temperature 0, max 230 tokens; rules, 7 pinned and 3 searched rule cards, membership and preferences, the last 6 turns | [`css_harness/prompt.py`](css_harness/prompt.py) | A label line (`@ANTWORT`, `@RECHNEN` with the figures, `@KEINE_QUELLE`, `@ANDERES_THEMA`, `@RUECKFRAGE`), then up to 3 sentences with source marks |
| Closing after a guard flag | 70B, given the reason only | `css_harness/prompt.py` | One or two sentences, checked like any other |
| Preference update after the call (logged in, with consent) | 70B, max 160 tokens | `css_harness/prompt.py` | JSON; code keeps the valid preference fields |
| Translator | First, when `TRANSLATOR_URL` is set: the 8B + our LoRA v2 behind llama.cpp's `llama-server`, greedy, the adapter's training prompt ([`server_translator.py`](translation/runtime/dialect_voice/server_translator.py)); or locally the Apertus v1.1 1.5B MLX INT4 model with our LoRA (macOS only); else the 70B, 3-shot. Adapter weights are not in the repo ([`translation/models/`](translation/models/README.md)) | [`demo-one/backend/bridge.py`](demo-one/backend/bridge.py) | The sentence in the caller's dialect, numbers checked |
| Medical-advice guard | 70B, first-token log-probabilities | [`css_guard/prompts.py`](css_guard/prompts.py) | Health question yes/no; sentence gives medical advice yes/no |

Apertus does not calculate. On `@RECHNEN` the stream is cut, and the calculator produces the cost figures, the result sentence and the sentences that explain the steps.

**Every model used** (model rule 6):

| Model, version | Licence | Role |
|---|---|---|
| Apertus v1.5 70B (`apertus-v1-5-70b` on Keera, `swiss-ai/Apertus-v1.5-70B` on Infomaniak and CSCS) | Apache-2.0 | Runtime, core task (see above). Development: data generation, benchmark judge |
| Apertus v1.5 8B (`apertus-v1-5-8b`) | Apache-2.0 | Development: benchmarks, test-question generation; not called at runtime |
| Apertus v1.5 8B text weights (GGUF Q8_0) + our LoRA v2, served by llama.cpp | Apache-2.0 (base); adapter licence not yet assigned. Trained on synthetic pairs from DeepSeek V4.1 Flash 1017 and real Swiss German web text (Leipzig CC BY 4.0, FineWeb-2 ODC-By 1.0), see the [manifest](translation/models/manifest.json) | Runtime, optional: local dialect translator (`TRANSLATOR_URL`) |
| Apertus v1.1 1.5B Instruct (MLX INT4) + LoRA `1.5b-mix`; 4B and 0.5B Instruct; v1.5 8B as training bases | Apache-2.0 (bases); the LoRA inherits CC BY-SA 4.0 from its training data | Runtime, optional: local dialect translator. Development: training kit, tested on CPU only ([`translation/`](translation/README.md)) |
| `Flix-AI/flix-swissgerman-full` (Whisper large-v3 fine-tune, no revision pinned) | Apache-2.0 | Runtime: speech-to-text |
| `Systran/faster-whisper-base` (OpenAI Whisper base, stock) | MIT | Runtime: the caller's language (language token only, no transcription) |
| Silero VAD v5 (`@ricky0123/vad-web` 0.0.31; the copy in faster-whisper) | MIT | Runtime: speech detection |
| `Qwen/Qwen3-TTS-12Hz-1.7B-Base` | Apache-2.0 | Runtime: voice clone (css-tts); the recorded welcome and showcase clips of the screen element |
| `facebook/wav2vec2-xlsr-53-espeak-cv-ft` (revision `2c733782`) | Apache-2.0 | Runtime, optional (`DIALECT_ID=1`): phonemes of each turn for the dialect classifier |
| Dialect-ID v5: phoneme 1-3-gram TF-IDF + logistic regression over 8 dialect regions and "Other" (trained by us) | Apache-2.0 | Runtime, optional (`DIALECT_ID=1`): picks the dialect of the voice |
| Dialect-ID v1 head | Apache-2.0 | Offline teacher for pseudo-labels, trained only on the FHNW All Swiss German Dialects Test Set |
| `speechbrain/spkrec-ecapa-voxceleb` | Apache-2.0 | Development only, speaker grouping |
| `facebook/w2v-bert-2.0`, `facebook/wav2vec2-xls-r-300m`, `openai/whisper-base`, `-small`, `-large-v3` | MIT (w2v-BERT and Whisper), Apache-2.0 (XLS-R) | Feature extractors tested during development |
| `gcoli/whisper-large-v3-turbo-swiss-german-mit`, `openai/whisper-large-v3-turbo`, `nvidia/parakeet-tdt-0.6b-v3`, `Flurin17/cohere-transcribe-swiss-german`, `Flurin17/parakeet-tdt-0.6b-v3-swiss-german`, `Flurin17/whisper-large-v3-turbo-swiss-german` | MIT, MIT, CC-BY-4.0, CC-BY-NC (Flurin17) | Development: speech-to-text benchmark |
| `gcoli/whisper-large-v3-swiss-german-mit`, `Systran/faster-whisper-large-v3` | MIT | Development: judges of the text-to-speech evaluations |
| `Systran/faster-whisper-tiny`, `-small`, `-medium`, `speechbrain/lang-id-voxlingua107-ecapa` | MIT, Apache-2.0 (SpeechBrain) | Development: language detection benchmark ([`experiments/lang-id/`](experiments/lang-id/README.md)) |
| Kyutai Pocket TTS (`german_24l`), `Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice`, Chatterbox Multilingual (`chatterbox` package) | CC-BY-4.0, Apache-2.0, MIT | Development: text-to-speech benchmark |
| Chatterbox voice conversion (`chatterbox-tts` 0.1.7, ChatterboxVC, weights revision `5bb1f6ee`); `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign` | MIT; Apache-2.0 | Development: made the reference recordings of two css-tts voices, the Bernese one (`css-be`) and the synthetic Italian one (`it-synth`), see their `NOTE.txt` in [`css-tts/voices/`](css-tts/voices/) |
| `audeering/wav2vec2-large-robust-12-ft-emotion-msp-dim`; `microsoft/wavlm-base-plus-sv`, DNSMOS P.835 (`speechmos`) | CC BY-NC-SA 4.0 (non-commercial); not checked | Development only: scoring a voice-steering study ([`experiments/emotive-tts/`](experiments/emotive-tts/README.md)); nothing computed with them is in the submission |
| `BAAI/bge-m3`, `BAAI/bge-reranker-v2-m3` | MIT, Apache-2.0 | Runtime, optional (`CASSIE_RAG=1`, CUDA GPU): neural search over the rule cards and the css.ch pages; not tested end to end, the default is BM25 without a model. Development: retrieval benchmarks |
| `Qwen/Qwen3-Embedding-0.6B` and `-4B`, `Qwen/Qwen3-Reranker-0.6B` and `-4B`, `intfloat/multilingual-e5-large-instruct`, `paraphrase-multilingual-MiniLM-L12-v2`, `bge_multilingual_gemma2` | Apache-2.0, Apache-2.0, MIT, Apache-2.0, Gemma terms | Development: retrieval and guard benchmarks, standalone harness; not used at runtime |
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
| CSS test set: 10 spoken questions with expected behaviour ([`data_description.md`](hackathon/partners/css/data_description.md)), 2 synthetic bills | [HackApertus/basel-css](https://github.com/HackApertus/basel-css), Apache-2.0 | Real voices of 5 speakers | Descriptions and bills yes; audio clips no. Benchmark transcripts yes |
| `css-tts/voices/css-lu/ref.wav`: 7 s cut from CSS clip 10, and `css-be/ref.wav`: 8 s from CSS clip 05 converted to the voice of clip 10 with Chatterbox (MIT); voice-clone references | CSS test set | **Yes**, two speakers | **Yes**, and so are recordings made with the `css-lu` voice (the screen element's welcome and showcase clips, `src/mycss-mock/**/welcome.mp3`, `site/showcase/reel/`) |
| 53 rule cards ([`knowledge/cards/`](knowledge/cards/README.md)): law (Fedlex), BAG, ch.ch and css.ch excerpts, each quoted word for word with its source; our legal rules and fixed replies; two synthetic bills. The 99 earlier cards in [`knowledge/`](knowledge/README.md) are not read by the answer engine | Public web pages; no licence stated per card | No | Yes |
| css.ch crawl ([`knowledge/css-website/`](knowledge/css-website/README.md)): 652 pages, 354 PDF texts, 14 model-written digests; robots.txt respected | **CSS copyright**; read at runtime only with the optional neural search | No (advisor names left out) | **Yes** — `TODO: team to decide whether a public copy is allowed` |
| Synthetic translator data ([`translation/data_gen/`](translation/data_gen/README.md), [`training-data/`](training-data/)): German sentences and dialect translations | Generated with DeepSeek and Apertus 70B; ours (CDLA-Permissive-2.0 when submitted); not reviewed by native speakers | Fictional | Yes |
| Third-party translator corpora (wiki pairs, city sentences, ArchiMob, Tatoeba, OPUS, NTREX, Leipzig, SwissDial samples), FHNW test set | Licences listed in [`translation/data_gen/DATA_SOURCES.md`](translation/data_gen/DATA_SOURCES.md); several are CC BY-NC or CC BY-SA | ArchiMob is oral-history interviews | No (downloaded locally only) |
| Dialect-ID v5. FHNW All Swiss German Dialects Test Set, including 12 speakers from Basel-Landschaft, and Gemeinderat Zürich audio (1,208-hour corpus). Common Voice German and French supplied the “Other” class. | MIT (both FHNW corpora), CC0 (Common Voice) | Voices of real speakers | Only the trained head |
| Test sets written by the team or by AI agents (harness lab scenarios, 100 test personas in [`persona_lab/`](persona_lab/README.md), arch-bench, guard, RAG and context-selection questions); synthetic myCSS profiles ([`css_deps/profiles.json`](css_deps/profiles.json)) | Ours | Synthetic | Yes |
| ETH research voice sample `dev-eth-zh`, clone reference in the committed css-tts evaluation ([`results.txt`](css-tts/eval/results.txt)) | ETH, research use only, must not be published | Voice of a speaker | No |
| EmoDB (Berlin Database of Emotional Speech), 535 acted clips; development only, voice-steering study | database.syntheticspeech.de states no licence (citation requested); Zenodo record of EmoDB 2.0: CC-BY-4.0 | Voices of 10 actors | No |
| Teammate voice recordings for `css-tts` | Recorded with a consent text shown on the recording page ([`css-tts/server.py`](css-tts/server.py)) | Yes | No |

No real customer data and no confidential CSS data are used.

## 5. Limitations

- **No end-to-end score on the 10 CSS voice clips.** Speech-to-text alone gets 95 % of key facts on the Swiss German clips ([`stt-scores.md`](hackathon/partners/css/speech-benchmark/stt-scores.md)). It misses "erreicht" in clip 5, which changes the meaning; 6 of the 7 models tested miss it (only a non-commercial Cohere fine-tune gets it). The clips cover Basel, Bern, Valais and Central Swiss German; Aargau, Graubünden, St Gallen and Zurich German were not measured. The harness results come from text and simulated speech.
- **Development scores.** The label test was tuned on the turns it measures. The persona lab's callers are simulated and judged by a model, and the harness was changed between runs using the failure patterns it reported (never the test cases). In the latest run (47 of 100 passed) 14 conversations had a wrong amount, half of them from the calculation state and half from sentences Apertus wrote, and 8 had a statement about cover that was too certain. Later changes (rules taken over from the earlier engine) are not in that run. The latency figures in ARCHITECTURE.md were measured with the earlier answer engine.
- **What the checks cannot see.** The number check cannot catch a wrong statement without a number, and nothing else does: letting Apertus check its own sentences against the sources was measured and dropped, it rejected too many correct ones ([details](css_harness/README.md#measured-5-dec-2026-apertus-70b-on-keera-bm25-search)). The language of what Apertus writes is not checked. Emergencies, thoughts of suicide and recommendation requests are found by word lists; a phrasing they miss goes to Apertus and the guard.
- **Reading the caller.** The calculator's arithmetic is exact, but which bill is new, whose it is and what was already paid are read from the caller's words by rules. An unusual phrasing can be read wrongly; Cassie says what she assumed.
- **Dialect and languages.** The dialect is a setting. The optional voice classifier (`DIALECT_ID=1`) switches the voice to the dialect heard most, without asking: held out, its top guess after 10 turns is right for about half of the callers (balanced accuracy 0.47 on FHNW; from about 20 % for Basel to about 70 % for Zürich on FHNW), and less often after fewer turns, so the voice will often speak another dialect than the caller's. Not measured on live calls. Rejection by the "Other" class was not measured on the dialect test set. No native speaker has reviewed the dialect texts. English and French answers are voiced by css-tts too (machine listeners understood the French; no French speaker has checked it); the harness answers Italian callers in German, as captions. The language detection was measured on recordings and synthetic voices, not on live calls.
- **Translator.** The LoRA adapters are not in the repository: their weights are fetched from where [`translation/models/manifest.json`](translation/models/manifest.json) says. The 8B + LoRA v2 scores chrF++ 62.2 on real Swiss German web text, 59.7 on human Tatoeba pairs and 51.0 on real speakers' transcripts (1,415 sentences, as served); its evaluation is in the training repository (niknal357/apertus-local, `swiss-german/results/`). The references are single spellings of an unstandardised language, and no native speaker has rated the output yet. Without a translator server (`TRANSLATOR_URL`, an NVIDIA GPU with about 9 GB) and off macOS, every sentence that is not prepared is translated by the 70B over the gateway.
- **Calculator.** Young adults in education are taken to be 25 or younger. A maternity bill is not calculated: Cassie explains the rule (no cost sharing) from its rule card. The household exemption from the hospital contribution is not modelled. Medicines with 40 % co-payment, dentist, glasses, the family maximum, part years and abroad are explained as a rule without an amount, or handed over. Whether a new bill counts on top of the last one or replaces it is decided by word lists. The state lasts for one call. The calculator and the screen element round to the Rappen, not to 5 Rappen.
- **Privacy filter.** It is rule-based, and names and symptoms reach the model.
- **Gateway load and scale.** A turn needs one answer call, one guard call for the question and one per written sentence, and one translator call per sentence that is not prepared. css-tts generates one sentence at a time on one GPU; a sentence it cannot voice in time is shown as a caption only. Gateway limits, speech-to-text (one worker per process on Apple Silicon) and the conversation state are per process: running many copies needs sticky WebSocket routing, a shared rate limit and a shared state store, for which only the interfaces exist ([`docs/arc42.md`](docs/arc42.md), section 11).
- **Fallback engine.** The legacy engine can start with closed services (§2).
- **CSS stack.** Airlock, Kobil and the hosting on Azure are met by design, not by test, and the element has not been tried in a packaged Ionic app. The Java backend passes the conversation on and holds no insurance rules; the calculator and the checks are in the Python pipeline. A logged-in customer through Airlock is prepared (the backend can pass a configured identity header on as the profile token), not tested with Airlock ([`docs/arc42.md`](docs/arc42.md)).

## 6. Reproducibility

- **Hardware:** developed and measured on a MacBook M4 with 16 GB (speech model on MLX). On Linux or Windows the speech model runs with faster-whisper on CUDA, or slowly on CPU. No GPU is needed for Apertus; it runs on the gateway. The voice (css-tts) needs an NVIDIA GPU (CUDA 12.8, about 6 GB); the optional 8B translator (`TRANSLATOR_SERVE=1`) one with about 9 GB and llama.cpp.
- **Runtime:** Python 3.12; Node.js 22.22.3+, 24.15+ or 26+ (the Angular toolchain's range); a JDK 21 or newer for the Java backend (Maven comes with the wrapper).
- **Run:**
  ```sh
  # demo-one/.env (never commit): LLM_BASE_URL, LLM_API_KEY, LLM_NAME, LLM_FAST_NAME (8B, optional)
  # LLM_NAME is the endpoint's model name: apertus-v1-5-70b on Keera (the default), swiss-ai/Apertus-v1.5-70B on Infomaniak
  # the voice: start css-tts first on an NVIDIA machine (css-tts/README.md#run); TTS_URL if it runs elsewhere
  ./start.sh            # installs, downloads the models on first start, serves http://127.0.0.1:8787
  ./start.sh --verify   # second terminal: three typed questions checked end to end (calculation, emergency, sourced answer)
  ./start.sh --test     # all unit test suites (the harness suites need uv)
  ```
  Open `/mobile/`, `/web/` or `/element/` in Chrome, allow the microphone and speak Swiss German. Other settings (`DIALECT`, `PROFILE`, `TTS_URL`) are listed at the top of [`start.sh`](start.sh).
- **Evaluations:**
  - `uv run python -m css_harness.evals.labels` (the 63-turn label test, live against the gateway)
  - `uv run python -m css_harness.lab "Was ist eine Franchise?"` (a typed chat with the answer engine)
  - `uv run python -m harness_lab conform --harness css_harness:create_session` (protocol checks against the contract)
  - The persona lab: [`persona_lab/README.md`](persona_lab/README.md).
  - All read `LLM_*` from the shell environment or `~/.config/swissai/`, not from `demo-one/.env`.
  - The benchmark folders under `experiments/` have their own READMEs.
- **Seeds:** runtime Apertus calls use temperature 0 without a seed. The standalone [harness benchmark reruns](harness/README.md#evals-5-december-2026) send completion seed 7 and use case-order seed 7; provider-side determinism has not been tested.
- **Exact commit:** `TODO: commit hash of the submission`.

## License

Creative Commons Attribution 4.0 (CC-BY-4.0). All HackApertus projects are open-sourced. The code is Apache-2.0 ([`LICENSE`](LICENSE)). The CSS name and logo, the recordings of the cloned voice and the bundled Mulish font (SIL OFL 1.1) are not covered, and CSS's own font is not included; see [`src/mycss-mock/NOTICE.md`](src/mycss-mock/NOTICE.md).

## References

- Challenge and submission requirements: [`challenge_description.md`](challenge_description.md), [`hackathon/partners/css/requirements/`](hackathon/partners/css/requirements/README.md).
- Apertus v1.5: [huggingface.co/swiss-ai/Apertus-v1.5-70B](https://huggingface.co/swiss-ai/Apertus-v1.5-70B), [huggingface.co/swiss-ai/Apertus-v1.5-8B](https://huggingface.co/swiss-ai/Apertus-v1.5-8B).
- Swiss law on cost sharing: KVG Art. 64, KVV Art. 103–104, via [fedlex.admin.ch](https://www.fedlex.admin.ch/); our reading in [`legal-rules.md`](hackathon/partners/css/legal-rules.md).
