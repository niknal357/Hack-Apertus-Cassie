# demo-one: mobile voice-to-voice demo

A hands-free voice assistant for questions about Franchise (deductible) and Selbstbehalt (co-payment) in Swiss health insurance. You talk, it answers by voice, and when a picture helps it draws one on the screen: who pays which part of a bill, or which franchise is cheapest at which yearly health costs.

Built on 4 Dec 2026 during Hack Apertus Basel for the CSS challenge.

> **Status: demo, not the submission.** To move fast it uses closed cloud APIs for speech (ElevenLabs) and, in one of its two modes, for the language model (Claude). Both are development stand-ins. The hackathon rules allow only Apertus plus open-weights helper models at runtime; see [What has to change for the submission](#what-has-to-change-for-the-submission).

## What it does

- **One screen, made for a phone.** An orb shows the state (waiting, listening, thinking, speaking). Two caption lines at the bottom follow the voice word by word. Pictures appear above; text is never shown as a card.
- **Hands-free.** The browser detects speech itself (Silero VAD), there is no push-to-talk button.
- **Two layers per turn.** A small model says a short "let me think" phrase at once. A large model then answers from a small knowledge base of passages from BAG, CSS and other public sources. All amounts are calculated in code, never by a model.
- **Pictures on request or when they help.** Bill split, payment order, key figures, and a line chart that compares franchise levels.
- **You can talk over it.** The assistant mutes at once, checks that it really was you, and remembers which of its words you had heard.
- **It says what it is.** After the start it says and shows that it is an AI assistant giving general information; the notice stays on screen.
- **Two engines** (DEV button): `Claude + ElevenLabs` or `Apertus + ElevenLabs`.

Things to say:

| You say | What happens |
| --- | --- |
| "Meine Franchise ist 300, die Rechnung 1000 Franken. Was zahle ich?" | Calculated in code: CHF 300 franchise + CHF 70 co-payment. A bar shows who pays what. |
| "Ab wie viel Gesundheitskosten pro Jahr lohnt sich welche Franchise?" | Line chart of the yearly cost for franchise 300, 1500 and 2500 with the break-even point. |
| "Was ist der Selbstbehalt?" | Spoken answer from the sources; a small picture only if it helps. |
| "Zeig mir das als Bild." | Always gets a picture. |
| "Welche Franchise soll ich nehmen?" | No personal recommendation: neutral factors, the comparison chart and a next step. |
| "Meine Versichertennummer ist …" | Declines personal data and points to myCSS or CSS customer service. |

It understands Swiss German, German, French and English, and answers in Standard German, French or English.

## Quick start

Requirements: Python 3.11, a current Node.js with npm (built with Node 26 and Angular 22), and keys for ElevenLabs and at least one language model (see [Configuration](#configuration)).

```bash
# 1. backend: API, WebSocket and the built frontend on http://127.0.0.1:8787
cd demo-one/backend
python -m venv .venv
./.venv/Scripts/python -m pip install -r requirements.txt     # Linux/macOS: ./.venv/bin/python
./.venv/Scripts/python -m uvicorn main:app --host 127.0.0.1 --port 8787

# 2. frontend: build once, and again after every frontend change
cd demo-one/frontend
npm install
npm run build
```

Open http://127.0.0.1:8787 in Chrome and allow the microphone.

**On a phone** the microphone needs HTTPS. With Tailscale on both devices:

```bash
tailscale serve --bg --https=8787 http://127.0.0.1:8787
```

Then open `https://<machine>.<tailnet>.ts.net:8787` on the phone.

On Windows with Git Bash, `bash backend/restart.sh` restarts the backend and writes its output to `backend/server.log` (the file starts empty on every restart).

## Configuration

Keys and settings go into `demo-one/.env` (git-ignored, never commit it). The backend reads it at start.

| Variable | Needed | Default | Meaning |
| --- | --- | --- | --- |
| `ELEVENLABS_API_KEY` | yes | | Speech-to-text and text-to-speech |
| `LLM_BASE_URL` | for Apertus mode | `http://127.0.0.1:18173/v1` | OpenAI-compatible endpoint that serves Apertus |
| `LLM_API_KEY` | for Apertus mode | `local` | Key for that endpoint |
| `LLM_NAME` | no | `apertus-v1-5-70b` | Large model (answers, pictures) |
| `LLM_FAST_NAME` | no | `apertus-v1-5-8b` | Small model (instant phrase, routing) |
| `ANTHROPIC_API_KEY` | for Claude mode | | Without it only Apertus mode is offered |
| `CLAUDE_FAST_MODEL`, `CLAUDE_DEEP_MODEL` | no | `claude-haiku-5-5`, `claude-sonnet-5-5` | Models of Claude mode |
| `ELEVENLABS_VOICE_ID` | no | `rf6om1hG105SScFBBLVW` | Voice |
| `ELEVENLABS_TTS_MODEL`, `ELEVENLABS_STT_MODEL` | no | `eleven_flash_v2_5`, `scribe_v1` | Speech models |
| `TTS_SPEED` | no | `1.2` | Speaking rate, 0.7 to 1.2 (1.2 is the fastest ElevenLabs allows) |

`LLM_NAME`, `LLM_BASE_URL` and `LLM_API_KEY` are the names the hackathon template asks for.

## Models

| Role | Claude mode | Apertus mode |
| --- | --- | --- |
| Instant phrase and routing | claude-haiku-5-5 | apertus-v1-5-8b |
| Answer and pictures | claude-sonnet-5-5 | apertus-v1-5-70b |
| Speech-to-text | ElevenLabs scribe_v1 | ElevenLabs scribe_v1 |
| Text-to-speech | ElevenLabs eleven_flash_v2_5 | ElevenLabs eleven_flash_v2_5 |
| Speech detection in the browser | Silero VAD v5 (open weights) | Silero VAD v5 (open weights) |

Claude and ElevenLabs are closed cloud APIs and are used for development only. The DEV sheet names the engine and the speech service that are active.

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
    knowledge/passages.json 27 short passages from public sources (BAG, CSS, ch.ch, FMH, Fedlex) with links
    wstest.py               sends one question over the WebSocket and prints the replies
    restart.sh              restarts the backend (Git Bash on Windows)
  frontend/                 Ionic Angular app (standalone components)
    src/app/services/       voice session, audio playback, echo detector
    src/app/components/     orb, captions, picture cards, DEV sheet
    src/app/models/         message and card types
    src/styles.scss         design tokens
  docs/                     this documentation
```

## Check that it works

There are no automated tests in this folder. These checks were used during the build:

- **Backend alone, typed question** (no microphone, no browser):
  `./.venv/Scripts/python wstest.py apertus "Meine Franchise ist 300, die Rechnung 1000. Was zahle ich?"`
  It prints every message with its time. `--wav file.wav` in place of the question sends a recording.
- **Health:** `curl http://127.0.0.1:8787/api/health` lists the active models.
- **Typed question in the app:** DEV button, "Test ohne Mikrofon".
- **Frontend with live reload:** `npx ng serve --port 4310` in `frontend/`; `/ws` and `/api` are passed on to the backend on 8787.
- **Browser without a real microphone:** headless Chrome with `--use-fake-device-for-media-stream --use-file-for-fake-audio-capture=<file.wav>` plays a recording as the microphone. Two address flags help: `?debug=1` exposes the voice service as `window.__voice` (for example `window.__voice.sendTypedMessage("…")`), and `?echosim=1` mixes the assistant's own output into the microphone to imitate a loudspeaker.

## Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| The page asks for the microphone but nothing is heard | Look at `backend/server.log`. The browser reports the microphone in use and, for the first minute, its level every 10 s (`client: mic: …`). See [docs/audio.md](docs/audio.md#reading-the-log). |
| No microphone prompt on the phone | The page is not on HTTPS, or it runs in an in-app browser. Open the Tailscale HTTPS address in Chrome or Samsung Internet. |
| Sound comes from the earpiece at call volume (Android) | The audio mode is "Anrufmodus". Switch to "Lautsprecher normal" in the DEV sheet. |
| The assistant cuts itself off | Loudspeaker mode and a loud echo. The log shows `talk-over:` lines with the reason. "Anrufmodus" avoids it. |
| Old screen after a rebuild | Reload. `index.html` is sent with `no-store`, so one reload is enough. |
| Only Apertus mode is offered | `ANTHROPIC_API_KEY` is missing. |
| Captions but no voice | The ElevenLabs call failed (`TTS failed` in the log): key or quota. |

## Known limits

- Tested on one Android phone (Samsung S25 Ultra, Chrome) and in headless Chrome. Talking over the assistant in loudspeaker mode was tuned with a simulated echo and a few runs on that phone, not measured across devices.
- Swiss German is understood, but the answer is in Standard German. CSS asked for answers in the customer's own dialect; the team's dialect translator lives in [`translation/`](../translation/README.md) and is not wired in here.
- The knowledge base is 27 hand-written passages that are all given to the model on every turn. There is no retrieval step and no check that the spoken sentence matches the sources beyond the rules in [docs/architecture.md](docs/architecture.md#rules-enforced-in-code).
- Answers can exceed the 50-word limit they are asked to keep, more often in Apertus mode.
- The browser talks to the Python service directly. The CSS stack puts a Java backend in between; this demo leaves that hop out.
- The franchise comparison covers adults and assumes the legal maximum premium discount unless the customer names their own premium difference.
- Conversations are kept in memory per connection and are gone on reload. Nothing is stored.

## What has to change for the submission

- Speech-to-text and text-to-speech must become open-weights models (the team's tests and choices are in `hackathon/partners/css/rules-and-voice-stack.md` and `hackathon/partners/css/speech-benchmark/`).
- Claude mode must be removed or disabled; Apertus does the core task.
- The Java backend of the CSS stack belongs between browser and Python service, with the deterministic calculations (`calculate`, `compare_franchises`) and the answer rules moved into it.
- Every model used has to be listed with version and role in the technical report.

## Data and trademarks

No real customer or health data is used. The sample bill ("Lea") is synthetic. The assistant gives general information, not medical, legal or personal insurance advice; the rules it follows are in [`hackathon/partners/css/legal-rules.md`](../hackathon/partners/css/legal-rules.md).

"CSS" and the CSS logo are trademarks of CSS Versicherung, shown only to illustrate the idea. The start screen says "Hackathon-Prototyp · kein CSS-Service". They are not covered by this repository's licence.
