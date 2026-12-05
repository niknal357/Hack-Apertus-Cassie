# demo-one: the pipeline of the prototype

A hands-free voice assistant for questions about Franchise (deductible) and Selbstbehalt (co-payment) in Swiss health insurance. You talk, it answers by voice, and when a picture helps it draws one on the screen: who pays which part of a bill, or which franchise is cheapest at which yearly health costs.

Built on 4 Dec 2026 during Hack Apertus Basel for the CSS challenge.

> **Status.** This service is the Python pipeline of the team's prototype. [`./start.sh`](../../start.sh) at the repo root starts it behind the Java backend ([`src/voicebot-api`](../voicebot-api/README.md)), which serves the myCSS voice agent (`src/mycss-mock`) and passes the WebSocket on to it; the pipeline then listens on this computer only and serves no page (`FRONTEND=none`). It answers through the **harness engine**: local speech-to-text, `css_harness` with Apertus, the dialect translator and an open dialect voice. No closed API is used on that path.
>
> It began as a demo of its own, and that demo is still here: the **legacy engine** (`ENGINE=legacy`) and the older screen (`FRONTEND=demo-one`). The legacy engine uses closed cloud APIs as development stand-ins (ElevenLabs text-to-speech and, in one of its two modes, Claude). Most of this README below "What it does" describes that first demo; where the two differ, it says so. See [Engines](#engines) and [What has to change for the submission](#what-has-to-change-for-the-submission).

## What it does

- **One screen, made for a phone.** An orb shows the state (waiting, listening, thinking, speaking). Two caption lines at the bottom follow the voice word by word. Pictures appear above; text is never shown as a card.
- **Hands-free.** The browser detects speech itself (Silero VAD), there is no push-to-talk button.
- **Two layers per turn.** A small model says a short "let me think" phrase at once. A large model then answers from a small knowledge base of passages from BAG, CSS and other public sources. All amounts are calculated in code, never by a model.
- **Pictures on request or when they help.** Bill split, payment order, key figures, and a line chart that compares franchise levels.
- **You can talk over it.** The assistant mutes at once, checks that it really was you, and remembers which of its words you had heard.
- **It says what it is.** After the start it says and shows that it is an AI assistant giving general information; the notice stays on screen.
- **Two engines** (DEV button): `Claude + ElevenLabs` or `Apertus + ElevenLabs`. ElevenLabs is the voice in both with `TTS=elevenlabs`, otherwise css-tts; speech-to-text is set on the server (see [Speech-to-text](#speech-to-text)).

Things to say:

| You say | What happens |
| --- | --- |
| "Meine Franchise ist 300, die Rechnung 1000 Franken. Was zahle ich?" | Calculated in code: CHF 300 franchise + CHF 70 co-payment. A bar shows who pays what. |
| "Ab wie viel Gesundheitskosten pro Jahr lohnt sich welche Franchise?" | Line chart of the yearly cost for franchise 300, 1500 and 2500 with the break-even point. |
| "Was ist der Selbstbehalt?" | Spoken answer from the sources; a small picture only if it helps. |
| "Zeig mir das als Bild." | Always gets a picture. |
| "Welche Franchise soll ich nehmen?" | No personal recommendation: neutral factors, the comparison chart and a next step. |
| "Meine Versichertennummer ist …" | Declines personal data and points to myCSS or CSS customer service. |

It understands Swiss German, German, French, Italian and English, and answers in Standard German, French, Italian or English.

## Quick start

From the repo root, one command builds what is missing and serves everything on http://127.0.0.1:8787:

```bash
./start.sh            # then, in a second terminal: ./start.sh --verify
```

Requirements: Python 3.12, Node.js 22 or newer with npm, and a key for an Apertus endpoint in `demo-one/.env` (see [Configuration](#configuration)). Speech-to-text runs on the Mac GPU (Apple Silicon) or an NVIDIA GPU (see [Speech-to-text](#speech-to-text)). ElevenLabs and Claude keys are only for the legacy engine.

`./start.sh --verify` asks the running prototype a calculation, an emergency and a question from the sources (with `--wav question.wav` also a recorded one) and checks the pictures, the amounts, the dialect and the voice ([`backend/check_prototype.py`](backend/check_prototype.py)). `./start.sh --test` runs the test suites of the parts (the harness ones need `uv`; it says so when they were left out).

The same by hand:

```bash
# 1. backend: API, WebSocket and the built frontend on http://127.0.0.1:8787
cd src/demo-one/backend
python -m venv .venv
./.venv/Scripts/python -m pip install -r requirements.txt -r requirements-harness.txt    # Linux/macOS: ./.venv/bin/python
./.venv/Scripts/python -m uvicorn main:app --host 127.0.0.1 --port 8787

# 2. frontend: the myCSS voice agent <css-voicebot> (src/mycss-mock); build once, and again after every change
cd src/mycss-mock
npm ci
npm run build
```

Open http://127.0.0.1:8787 in Chrome. The backend serves the myCSS site of `src/mycss-mock` (`dist/site`): the voice agent is at `/element/` (or `/web/voice-agent/`, or in the app mockup at `/mobile/` under "?"). Served by this backend, the element finds the service (`live="auto"`) and talks for real: tap the screen once, allow the microphone, and speak. Its orb, captions and figures replace the screen of `demo-one/frontend`; the backend's pictures (`ui` cards) become figures of the orb (`src/mycss-mock/projects/voicebot-element/src/app/live/cards.ts`). The older screen in `demo-one/frontend` is still there: build it and start the backend with `FRONTEND=demo-one`.

**On a phone** the microphone needs HTTPS. With Tailscale on both devices:

```bash
tailscale serve --bg --https=8787 http://127.0.0.1:8787
```

Then open `https://<machine>.<tailnet>.ts.net:8787` on the phone.

On Windows with Git Bash, `bash backend/restart.sh` restarts the backend and writes its output to `backend/server.log` (the file starts empty on every restart).

## Speech-to-text

The backend runs an open Whisper model locally (`backend/stt_local.py`). It turns Swiss German speech into Standard German text and also accepts French, Italian and English. Each utterance costs one encoder pass, then a greedy decode (beam 1, no VAD filter) in the caller's language (see [The caller's language](#the-callers-language)). Silence and noise give no text (level gate plus Whisper's no-speech rule).

| Variable | Default | Meaning |
| --- | --- | --- |
| `LOCAL_STT_MODEL` | `Flix-AI/flix-swissgerman-full` (Apache-2.0) | Hugging Face repo or local folder. `gcoli/whisper-large-v3-turbo-swiss-german-mit` is faster but turned 1000 into "einhausend" in our test |
| `STT_BACKEND` | `mlx` on Apple Silicon, else `faster-whisper` | `mlx`: mlx-whisper on the Mac GPU (a plain Hugging Face checkpoint is converted once into `~/.cache/demo-one-stt/`). `faster-whisper`: NVIDIA GPU, else CPU (uses the repo's `ct2/` folder, or converts once with `transformers` + `torch`) |
| `STT_WORKERS` | `1` | Parallel faster-whisper workers. MLX always runs on one thread. |
| `STT_MAX_QUEUE` | `8` | Waiting audio requests across calls. Finals go before snapshots. A full queue drops new snapshots and reports `busy` on final audio or a dropped snapshot's commit. |
| `STT_OFFLINE` | `0` | `1` loads STT from local files and caches. `HF_HUB_OFFLINE=1` also enables this. |

Measured on the shared M4 (16 GB, other jobs running), 2 to 5 s synthetic dialect questions, warm: Flix on MLX 1.7 to 2.3 s per question, every amount right; gcoli turbo on MLX 1.3 to 2.1 s; gcoli turbo with transformers on MPS 1.7 to 2.1 s. `backend/bench_stt.py clip.wav …` measures it.

- **First start:** downloads the model (3 GB for Flix). Calls wait for the model to warm up. The pipeline serves its HTTP probes during warm-up.
- **Cloud instead:** `STT=elevenlabs` sends the recorded audio to ElevenLabs (closed API, development only). It is never used unless you set it.
- **Privacy:** either way the server writes no audio and no transcripts to disk or to the log. The routing line in the log (`plan {…}`) can contain amounts from the question.

## The caller's language

One caller, one conversation, one language: German (every Swiss German dialect and Standard German), French, Italian or English. `backend/lang_id.py` decides it from the audio, beside the transcription. German is where a conversation starts and what it falls back to.

- **A look at every pause.** The browser sends the utterance so far at every pause. A small detector (a stock Whisper `base`, used only for its language token; it never transcribes) listens to all of it on its own thread while the speech-to-text model encodes the same audio, so it adds no wait. Dutch, Luxembourgish, Afrikaans and Yiddish scores count as German: Whisper has no Swiss German label and spreads Swiss German over them.
- **How much a look may decide grows with what it heard.** Under 3 s only a very clear result counts (0.90). From 3 s the look may settle the language (0.85). From 10 s the bar is lowest (0.60). The look on the last audio of a turn is the look on the whole utterance.
- **The newest look decides the turn.** If it gives another language than an earlier piece of the turn was decoded in (the first pause came after one second, the caller is French after all), the whole utterance is decoded again in the right one.
- **A look counts only when words were found.** A cough or background noise that sounds French to the detector does not move the language: the look is kept only if speech-to-text found words in the same audio.
- **The conversation keeps its language.** Once a look of 3 s or more has backed it, "Oui" or "Ja genau" keep it (the detector is not even asked), and only a clear utterance of 3 s or more in another language changes it. Going back to German needs less than leaving it.
- **A one-word greeting is not enough.** "Bonjour." as the first thing a caller says is answered in German; the first full sentence moves the conversation.

**Not fully tested.** The language recognition was measured on recordings and synthetic voices ([`experiments/lang-id/`](../experiments/lang-id/README.md)). With a live microphone it was tried once, on a laptop over an SSH tunnel: French was recognised in both calls. Nothing more is known about live use, and nothing was tried on the demo Mac.

**When css-tts is away.** English and French answers are then written, not spoken. In the live try, when French had no voice yet, this looked as if nothing happened: the caption with the answer was taken for the caller's own words, and talking while it was shown cut it, as it cuts a spoken answer. A clearer screen for a written answer is still to do; Italian callers of the harness engine always get one.
- **What follows from it.** The harness gets the turn's language with a real confidence (before: always 0.8). Dialect fillers and the dialect voice are for German callers. English and French callers hear css-tts with fillers in their language; Italian callers read the answer and get no fillers. Italian is still answered in German: the harness has no Italian texts.

| Variable | Default | Meaning |
| --- | --- | --- |
| `LANG_ID` | `whisper-base` | The detector: `whisper-tiny`, `whisper-base`, `whisper-small` (faster-whisper on the CPU, MIT), or `stt` for none. Without one, or if it cannot be loaded, the speech-to-text model's own language scores are used with the same rules, and while the language is open the whole utterance is decoded again at 3 s (and at 10 s if the 3 s result was unclear) |
| `LANG_ID_THREADS` | `4` | CPU threads for the detector |

The server log shows every look: `language: turn 2, early look at 4.1s (whisper-base, 60 ms): de 0.03 fr 0.91 it 0.01 en 0.00 -> fr`. Measurements and the thresholds: [`experiments/lang-id/`](../experiments/lang-id/README.md).

## Engines

The **harness engine** is the default: it answers with Samuel's `css_harness` through `backend/bridge.py`, in the caller's dialect (`DIALECT`, default `be`, or `?dialect=zh` in the address, or the dialect chips in the DEV sheet of the older screen). `ENGINE=legacy` (or `?engine=legacy`) is the first demo's own engine described above; it can take over after a harness startup failure when you set `ENGINE_FALLBACK=legacy`. By default a failed startup sends `engine_unavailable` and closes the call. See [docs/protocol.md](docs/protocol.md#engines).

What the harness engine uses, and its switches:

- **Apertus:** the endpoint named by `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_NAME` / `LLM_FAST_NAME` answers first. If the team's Infomaniak key is found (`INFOMANIAK_API_KEY`, `INFOMANIAK_PRODUCT_ID` in a `.env`), Infomaniak is the failover; `BRIDGE_GATEWAY=infomaniak` puts it first instead.
- **Medical-advice guard:** the harness itself calls the team's `css_guard` on the question (beside the answer; nothing is spoken before its verdict) and on every sentence the 70B wrote. A flagged question gets the fixed "Das kann ich medizinisch nicht beurteilen …" with the handover card; a flagged sentence is not spoken, and one that could not be checked is not spoken either. Fixed texts are not put to the guard. It costs one 70B call per question and one per written sentence.
- **Dialect text:** a sentence prepared in advance (193 per dialect, `translation/runtime`), else the translator: first the team's fine-tuned Apertus 8B + LoRA behind llama.cpp's `llama-server` when `TRANSLATOR_URL` names one (`TRANSLATOR_SERVE=1 ./start.sh` fetches the weights and starts it on an NVIDIA GPU, see [`translation/models/README.md`](../translation/models/README.md)), then the local Apertus 1.5B with the team's LoRA when its weights are on the machine (`~/apertus-data/adapters/1.5b-mix`, or the folder named by `BRIDGE_ADAPTER`; Apple Silicon), else Apertus 70B over the `LLM_*` endpoint and Infomaniak, in the order above. A number and negation guard checks every translation.
- **Voice:** the team's css-tts service (`css-tts/`, Qwen3-TTS voice clone on an NVIDIA GPU, `TTS_URL`) speaks the answers, the prepared sentences and the fillers. The bridge sends a call's sentences to it one at a time, in order, so one call cannot keep it busy alone. Start it separately, see [`css-tts/README.md`](../css-tts/README.md#run). A sentence that finds it busy asks again for up to 6 s (`TTS_BUSY_WAIT_S`), and the fillers, which are voiced in the background, wait while an answer is voiced. A sentence it still cannot voice (not running, busy or too slow) is shown as a caption only, with a line in the log; no other voice stands in.
- **Customer:** callers are anonymous. `PROFILE=lea` (or `?profile=lea` in the address) logs every caller in as a synthetic myCSS customer from `css_deps/profiles.json`; then "Wie viel von meiner Franchise habe ich schon bezahlt?" is answered from that profile.
- **User customization** (`backend/personal.py`): Cassie adapts to the caller; there is nothing a caller can set. The dialect is the logged-in customer's own (`preferences.dialect` in `css_deps/profiles.json`: Lea Basel, Anna Bern, Noah St. Gallen, Marco Zurich, Rosa Lucerne) unless the address names one with `?dialect=`. The detail level (simple, normal, brief) comes, strongest first, from what the caller asks for in words ("einfacher bitte", "kürzer"), from what the same customer asked for in an earlier call, from the profile (Rosa: simple), and otherwise from how they talk in this call: two requests to hear an answer again make the answers simple, two answers cut short by talking over them make them brief (a cut counts only when the caller talked or tapped after at least 1 s of the answer and their next turn has words, so her own echo, a cough or a typed message never does) (`BRIDGE_ADAPT=0` turns these two off). Only for a logged-in customer who said yes (`config.consent`, off by default; the pages do not ask the question yet), what they asked for in words and how they like things explained (shorter, simpler, with examples, terms already explained) is kept for the next call, in `~/apertus-data/runs/learning.json` (`css_deps/learning.py`; never words from a call). Taking the yes back deletes it. Before a demo, `python -m css_deps forget` from the repository root empties it. Nothing is kept for anonymous callers.

**Dialect voice for the legacy engine.** The legacy engine speaks through the same css-tts service. German answers are still shown in Standard German. For the voice, Apertus translates each sentence into the dialect chosen for the connection (ag be bs gr lu sg vs zh: `backend/dialect.py`, one file per dialect in `backend/dialects/`). A guard falls back to the Standard German sentence when the translation changes a number or a negation, fails or takes longer than 4 s. `dialect.for_voice` respells "ch" for the voice only ("Chind" as "chind", "ich" with a Cyrillic "х"), because the voice reads dialect spelling by Standard German and English rules; the article "dr" as "der" (else it says "Doktor"); for Bern also "säuber" as "sälber" (easier to understand) and "Ching" as "chind" (else it says "tsching"), while "Öich" is left as written (respelled, the voice breaks it in two). Nobody sees that spelling. The voice copies the accent of its reference recording, so Bern (`be`) asks css-tts for the Bernese voice `css-be` (`dialect.VOICE`, in both engines); every other dialect gets the service's default voice (`css-lu`, a Lucerne speaker), so Basel and Zurich answers have a Lucerne accent (what a Basel or Zurich voice needs: [`css-tts/README.md`](../css-tts/README.md#basel-and-zurich-voices-what-to-supply)). A css-tts without `css-be` answers 404 and is asked again without a voice. English and French answers are spoken as they are, in the default voice, and Italian ones in css-tts's Italian voice. `TTS=elevenlabs` gives it the ElevenLabs voice instead, in all four languages.

## Fixed replies and personal numbers

**Personal numbers.** The caption and harness use `css_harness.sanitize.clean` to remove identifiers, including IBANs and birth dates that follow a birth-date cue. The harness receives the original recognition result so it can detect that an identifier was spoken. The legacy engine also uses `backend/privacy.py` for split identifiers and its language-specific notice. Names and health details can remain in text. Speech recognition receives the audio.

**Emergencies:** before anything else, the small model checks every turn for an acute emergency and the large one confirms an alarm (`Session.alarm`). Then the assistant says 144 first, or 144 and 143 in a crisis, and nothing about costs. Keywords in `backend/replies.py` are the safety net when the models miss one or do not answer. This adds one short model call per turn.

**Fixed replies:** `backend/replies.py` recognises questions about changing the franchise (what is still possible today, from the server's date) and about franchise and co-payment during a pregnancy, and it holds the reply to "Which franchise should I take?". `backend/calc_speech.py` speaks the result of a calculation or a franchise comparison. These are finished sentences in German, French, Italian or English without the large model, because it got them wrong. The recognition works by keywords: wordings it does not know go to the model as before.

## Configuration

Keys and settings go into `demo-one/.env` (git-ignored, never commit it). The backend reads it at start.

| Variable | Needed | Default | Meaning |
| --- | --- | --- | --- |
| `ENGINE` | no | `harness` | `legacy` picks the first demo's own engine |
| `ENGINE_FALLBACK` | no | | Set to `legacy` to allow fallback after a harness startup failure. |
| `ALLOW_CLIENT_CONTROLS` | no | `1` | Set to `0` to ignore engine, mode and profile choices in browser config. The Java handshake's `X-Voicebot-Profile-Token` takes precedence in both settings. |
| `MODE` | no | `apertus` | `ENGINE=legacy MODE=claude` selects the development mode when its key is present. |
| `DIALECT` | no | `be` | The dialect Cassie speaks: `ag be bs gr lu sg vs zh` |
| `DIALECT_ID` | no | off | `1`: the caller's dialect is also heard from the voice ([`dialect_id/`](../dialect_id/README.md)). The voice speaks the dialect heard most in the caller's German turns so far (any of the 8, from the first turn, without asking); each switch is sent to the page as `dialect_heard`. Needs `backend/requirements-dialect-id.txt` (torch, transformers); the phoneme recogniser (1.26 GB) is downloaded on first start. |
| `DIALECT_ID_DEVICE` | no | `cuda` if there is one, else `cpu` | Where the dialect classifier runs |
| `DIALECT_ID_BACKLOG` | no | `4` | Turns that may wait for the dialect classifier; further turns are not scored |
| `DIALECT_ID_MODEL` | no | manifest default | Entry of the `dialect_id` section of `translation/models/manifest.json` |
| `PROFILE` | no | | A synthetic myCSS customer every caller is logged in as (`lea`, `anna`, … in `css_deps/profiles.json`). Harness engine |
| `BRIDGE_LEARNING` | no | on | `0`: nothing is kept between calls, whatever the customer agreed to. Harness engine |
| `BRIDGE_ADAPT` | no | on | `0`: the detail level no longer follows how the caller talks (asking again, cutting answers short). Harness engine |
| `CSS_LEARNING_PATH` | no | `~/apertus-data/runs/learning.json` | The file with what is kept per logged-in customer who agreed (detail level and explanation preferences) |
| `BRIDGE_GATEWAY` | no | `env` | `infomaniak` lets the Infomaniak endpoint answer before the `LLM_*` one. Harness engine |
| `TRANSLATOR_URL` | no | — | The fine-tuned translator's llama-server (for example `http://127.0.0.1:8091`), asked before the other translators. Harness engine |
| `TRANSLATOR_SERVE` | no | — | `1`: `./start.sh` fetches the translator's LoRA (from the GitHub release; build its base model once first with `src/translation/models/build_base.sh`) and starts its llama-server (needs llama.cpp and an NVIDIA GPU, about 9 GB) |
| `TRANSLATOR_MODEL` | no | manifest default | Entry of `translation/models/manifest.json` whose prompt format the server's model was trained with |
| `BRIDGE_ADAPTER` | no | `~/apertus-data/adapters/1.5b-mix` | Folder with the local translator's LoRA weights. Harness engine |
| `ELEVENLABS_API_KEY` | legacy engine: for the voice | | Text-to-speech, and speech-to-text with `STT=elevenlabs`. Without it the legacy engine has captions but no voice |
| `STT` | no | local Whisper | `elevenlabs` switches speech-to-text to the ElevenLabs cloud |
| `ECHO_RATIO` | no | `0.7` | Server echo check: a transcript is dropped as Cassie's own voice when this share of its words repeats, in runs of 3+ words, what she was saying or had just said when the audio arrived ([audio.md](docs/audio.md#server-echo-check-second-line)). Above `1` switches it off |
| `ECHO_MIN_WORDS` | no | `6` | Shorter transcripts are never dropped by the echo check |
| `LLM_BASE_URL` | for `ENGINE=legacy` | `http://127.0.0.1:18173/v1` (legacy only) | OpenAI-compatible endpoint that serves Apertus. The harness engine uses it only when it is set together with `LLM_API_KEY`; without it, it asks Infomaniak and the team gateways it finds |
| `LLM_API_KEY` | yes | `local` | Key for that endpoint |
| `LLM_NAME` | no | `apertus-v1-5-70b` | Large model (answers, pictures) |
| `LLM_FAST_NAME` | no | `apertus-v1-5-8b` | Small model (instant phrase, routing) |
| `ANTHROPIC_API_KEY` | for Claude mode | | Without it only Apertus mode is offered |
| `CLAUDE_FAST_MODEL`, `CLAUDE_DEEP_MODEL` | no | `claude-haiku-5-5`, `claude-sonnet-5-5` | Models of Claude mode |
| `ELEVENLABS_VOICE_ID` | no | `rf6om1hG105SScFBBLVW` | Voice |
| `ELEVENLABS_TTS_MODEL`, `ELEVENLABS_STT_MODEL` | no | `eleven_flash_v2_5`, `scribe_v1` | Speech models |
| `TTS` | no | `css-tts` | Both engines speak through the css-tts service in the connection's dialect. `elevenlabs` gives the legacy engine the ElevenLabs voice; the harness engine needs `css-tts` and does not start with another value |
| `TTS_URL` | no | `http://127.0.0.1:8020` | Address of the css-tts service |
| `TTS_SPEED` | no | `1.2` | Speaking rate, 0.7 to 1.2 (1.2 is the fastest ElevenLabs allows) |

`LLM_NAME`, `LLM_BASE_URL` and `LLM_API_KEY` are the names the hackathon template asks for.

## Models

Harness engine (the prototype):

| Role | Model |
| --- | --- |
| Writing the answer, medical-advice guard | Apertus v1.5 70B |
| Speech-to-text | Flix-AI/flix-swissgerman-full (open weights, Apache-2.0, local) |
| The caller's language (German, French, Italian, English) | Whisper base, stock, language token only (open weights, MIT, local on the CPU) |
| Dialect translation | prepared sentences; Apertus v1.1 1.5B + LoRA locally when its weights are there, else Apertus v1.5 70B |
| Text-to-speech | Qwen3-TTS 1.7B voice clone through css-tts (open weights, Apache-2.0) |
| Speech detection in the browser | Silero VAD v5 (open weights) |
| The caller's dialect from the voice, only with `DIALECT_ID=1` | facebook/wav2vec2-xlsr-53-espeak-cv-ft phoneme recogniser (open weights, Apache-2.0, local) + our dialect-ID v5 head (phoneme n-grams, 2.8 MB) |

Legacy engine:

| Role | Claude mode | Apertus mode |
| --- | --- | --- |
| Instant phrase and routing | claude-haiku-5-5 | apertus-v1-5-8b |
| Answer and pictures | claude-sonnet-5-5 | apertus-v1-5-70b |
| Speech-to-text | Flix-AI/flix-swissgerman-full (open weights, Apache-2.0, local) | same |
| Text-to-speech | Qwen3-TTS 1.7B through css-tts; ElevenLabs eleven_flash_v2_5 with `TTS=elevenlabs` | same |
| Speech detection in the browser | Silero VAD v5 (open weights) | Silero VAD v5 (open weights) |

Claude and ElevenLabs are closed cloud APIs and are used for development only. With `STT=elevenlabs` speech-to-text is ElevenLabs scribe_v1 instead. The DEV sheet names the engine and the speech service that are active.

## Documentation

| File | Content |
| --- | --- |
| [docs/architecture.md](docs/architecture.md) | Parts, what happens in one turn, routing, the calculations, the rules enforced in code |
| [docs/audio.md](docs/audio.md) | Microphone modes, speech detection, talking over the assistant, what it remembers after a cut, log lines for diagnosis |
| [docs/protocol.md](docs/protocol.md) | WebSocket messages and the picture (card) formats |
| [docs/look-and-motion.md](docs/look-and-motion.md) | Brand look, orb states, motion, logo and font notes |

## Folder layout

```
demo-one/
  .env                      keys (git-ignored)
  backend/
    main.py                 the whole backend: models, speech, routing, calculations, pictures, WebSocket
    knowledge/passages.json 28 short passages from public sources (BAG, CSS, ch.ch, FMH, Fedlex) with links
    wstest.py               sends one question over the WebSocket and prints the replies
    privacy.py              removes insurance, phone and other personal numbers before any model sees them
    personal.py             user customization: how Cassie adapts detail level and dialect to the caller, and what is kept for a customer's next call
    replies.py              fixed replies: emergencies, changing the franchise, pregnancy
    calc_speech.py          the spoken sentences for a calculation or a franchise comparison
    test_stt.py             self-check of the speech-to-text
    lang_id.py              the caller's language from the audio: German, French, Italian or English
    test_lang_id.py         self-check of the language rules, no model needed
    dialect.py, dialects/   Standard German to Swiss German for the css-tts voice, one file per dialect
    test_dialect.py         self-check of the dialects' number words, no model needed
    test_tts.py             self-check of the css-tts voice path, no model needed
    try_dialects.py         sample clips of every dialect from the css-tts voice, written down by the speech-to-text
    reference_speech.py     scores real speakers of every dialect the same way, to compare with
    test_privacy.py, test_replies.py, test_calc_speech.py   self-checks of the three files above, no model needed
    eval/                   answer test: the 10 official and 24 own questions against the live models (see its README)
    restart.sh              restarts the backend (Git Bash on Windows)
  frontend/                 Ionic Angular app (standalone components)
    src/app/services/       voice session, audio playback, echo detector
    src/app/components/     orb, captions, picture cards, DEV sheet
    src/app/models/         message and card types
    src/styles.scss         design tokens
  docs/                     this documentation
```

## Check that it works

Run the backend checks from `demo-one/backend`:

- **Speech-to-text:** `./.venv/Scripts/python test_stt.py` checks the language choice, number words, WAV decoding, and that silence and noise give no text.
- **The caller's language:** `./.venv/Scripts/python test_lang_id.py` checks the rules with a scripted detector (no model). `experiments/lang-id/replay.py` and `e2e.py` run recorded clips through the real detector and the real speech-to-text.
- **Backend alone, typed question** (no microphone, no browser):
  `./.venv/Scripts/python wstest.py apertus "Meine Franchise ist 300, die Rechnung 1000. Was zahle ich?"`
  It prints every message with its time. `--wav file.wav` in place of the question sends a recording (16 kHz mono 16-bit WAV, like the browser). `WSTEST_URL` selects another server.
- **Pipeline probes.** `/api/live` reports liveness. `/api/ready` reports STT, queue depth and capacity, gateway configuration, voice availability and harness dependencies. It returns HTTP 503 until these checks pass. The voice is the css-tts service at `TTS_URL`. The harness also reports `fewshot_loaded`; translation can proceed without examples.
- **Health:** `curl http://127.0.0.1:8787/api/health` lists the active models and the speech-to-text in use.
- **Typed question in the app:** DEV button, "Test ohne Mikrofon".
- **Frontend with live reload:** `npx ng serve --port 4310` in `frontend/`; `/ws` and `/api` are passed on to the backend on 8787.
- **Browser without a real microphone:** headless Chrome with `--use-fake-device-for-media-stream --use-file-for-fake-audio-capture=<file.wav>` plays a recording as the microphone. Two address flags help: `?debug=1` exposes the voice service as `window.__voice` (for example `window.__voice.sendTypedMessage("…")`), and `?echosim=1` mixes the assistant's own output into the microphone to imitate a loudspeaker.

## Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| The page asks for the microphone but nothing is heard | Look at `backend/server.log`. The browser reports the microphone in use and, for the first minute, its level every 10 s (`client: mic: …`). See [docs/audio.md](docs/audio.md#reading-the-log). |
| No microphone prompt on the phone | The page is not on HTTPS, or it runs in an in-app browser. Open the Tailscale HTTPS address in Chrome or Samsung Internet. |
| Sound comes from the earpiece at call volume (Android) | The audio mode is "Anrufmodus". Switch to "Lautsprecher normal" in the DEV sheet. |
| The assistant cuts itself off | Loudspeaker mode and a loud echo. The log shows `echo-canceller:` and `talk-over:` lines with the reason. "Anrufmodus" avoids it. |
| Old screen after a rebuild | Reload. `index.html` is sent with `no-store`, so one reload is enough. |
| Only Apertus mode is offered | `ANTHROPIC_API_KEY` is missing. |
| The server takes long to start, or stops at once | It loads the speech-to-text model first (the first start downloads it). If loading fails, the log names the cause. |
| Transcription takes several seconds | `STT WARNING: running on CPU` in the log: no usable NVIDIA GPU. Otherwise another program is using the GPU. |
| Captions but no voice | Legacy engine: `TTS failed` in the log; harness engine: a log line for each sentence without audio. css-tts is not running (`TTS_URL`), busy or too slow, or with `TTS=elevenlabs` the key or quota. Italian has a css-tts voice in the legacy engine only (the harness answers Italian callers in German). English, French and Italian need a css-tts that knows the language: update the service if the log says it is too old (harness engine: `NoEnglish`). |

## Known limits

- Tested on one Android phone (Samsung S25 Ultra, Chrome) and in headless Chrome. Talking over the assistant in loudspeaker mode was tuned with a simulated echo and a few runs on that phone, not measured across devices.
- The legacy engine answers in Standard German. The harness engine answers in the caller's dialect (the team's translator from [`translation/`](../translation/README.md), spoken by css-tts); German, English and French answers are spoken by css-tts only (captions while it is away), Italian callers get the German answer as captions, and the dialect texts are not reviewed by native speakers.
- The dialect is a setting (`DIALECT`, `?dialect=`, the profile). With `DIALECT_ID=1` the voice switches to the dialect heard most in the caller's speech; its top guess after 10 turns is right for about half of the callers (balanced accuracy 0.47 on FHNW; from about 20 % for Basel to about 70 % for Zürich on FHNW), and less often after fewer turns.
- The legacy engine's knowledge base is 28 hand-written passages that are all given to the model on every turn, with no retrieval step and no check that the spoken sentence matches the sources beyond the rules in [docs/architecture.md](docs/architecture.md#rules-enforced-in-code). The harness engine retrieves from the 105 source cards in `knowledge/` and checks every sentence.
- Answers can exceed the 50-word limit they are asked to keep, more often in Apertus mode.
- Started on its own (`uvicorn main:app`, `restart.sh`, or `DIRECT=1 ./start.sh`), the Python service serves the page itself and the browser talks to it directly. That is the way of the first demo and of a computer without a JDK; the prototype (`./start.sh`) puts the Java backend of the CSS stack in between.
- The franchise comparison covers adults and assumes the legal maximum premium discount unless the customer names their own premium difference.
- Conversations are kept in memory per connection and are gone on reload. Nothing is stored.

## What has to change for the submission

- Text-to-speech must become an open-weights model, and the `STT=elevenlabs` option must go (the team's tests and choices are in `hackathon/partners/css/rules-and-voice-stack.md` and `hackathon/partners/css/speech-benchmark/`).
- Claude mode must be removed or disabled; Apertus does the core task.
- Done: the Java backend of the CSS stack is between browser and Python service ([`src/voicebot-api`](../voicebot-api/README.md)). The calculations and the answer rules stay in the pipeline, next to the model steps they run between (in the harness engine: `css_harness/calc.py`); the reasons are in the technical report, ADR-5.
- Every model used has to be listed with version and role in the technical report.

## Data and trademarks

No real customer or health data is used. The sample bill ("Lea") is synthetic. The assistant gives general information, not medical, legal or personal insurance advice; the rules it follows are in [`hackathon/partners/css/legal-rules.md`](../../docs/hackathon/partners/css/legal-rules.md).

"CSS" and the CSS logo are trademarks of CSS Versicherung, shown only to illustrate the idea. The start screen says "Hackathon-Prototyp · kein CSS-Service". They are not covered by this repository's licence.
