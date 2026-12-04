# demo-one: mobile voice-to-voice demo

A quick demo (built 4 Dec 2026, during the event) of a hands-free voice assistant for Franchise and Selbstbehalt questions. Mobile only. **Not the submission**: Claude mode and the voice (ElevenLabs text-to-speech) are closed APIs, used for speed; speech-to-text is an open model run locally by default (see "Models").

## What it does
- **Screen:** one continuous screen. A soft orb in the middle; when a picture helps (cost split, payment order, key figures, a line chart) it fills the stage and the orb travels into the top bar on the right. Two caption lines at the bottom with the current word highlighted. Text is never shown as a card.
- **Start:** after "Get Started" the assistant says and shows that it is an AI assistant giving general information; the notice then stays at the bottom.
- **Hands-free:** voice activity detection in the browser, no push-to-talk. You can interrupt the assistant at any time (barge-in); it stops talking and listens.
- **Audio modes** (DEV button, "Audio"):
  - `Lautsprecher` (default on phones): normal media mode, sound from the regular loudspeaker at media volume. The microphone runs without the phone's echo filter, so the app tells its own voice from the user's itself (`frontend/src/app/services/echo-detector.ts`): it compares the microphone spectrum with what it is playing, learned during the spoken intro. When someone talks over it, it mutes at once and checks for about 0.3 s whether the voice goes on. If so, the answer is cut; if not, it resumes where it was. A tap on the screen interrupts at once.
  - **What the assistant knows after a cut:** the phone reports the words that had been played and the time of the mute. The server keeps only that part in the conversation and tells the next answer that the rest was never heard.
  - `Anrufmodus`: the phone's echo filter is on, so you can talk over the assistant mid-sentence, but Android switches to call mode (call volume, call audio routing). Default on laptops and PCs, which have no call routing and need the browser's echo filter, noise suppression and gain control for their far-field microphone.
- **Two layers per turn:**
  1. *Fast layer* (small model): answers at once with one kind sentence, no facts.
  2. *Deep layer* (large model): reads the knowledge base (`backend/knowledge/passages.json`, 28 BAG/CSS passages), routes the request (answer, calculate, clarify, recommendation, handover), does the arithmetic **in code**, generates the UI cards and speaks the answer sentence by sentence.
- **Dev toggle** (DEV button): `Claude + ElevenLabs` or `Apertus + ElevenLabs` (ElevenLabs is the voice in both; speech-to-text is set on the server, see "Run").

## Look
The screen follows the team's CSS brand guide (`hackathon/partners/css/css-brand-style-guide.md` on `main`) and the myCSS mockups in `src/mycss-mock`: white screen, cyan wordmark, navy type in a light and a medium weight, quiet controls.
- **Tokens:** all colours, radii, shadows and motion values are custom properties in `frontend/src/styles.scss`. Components use the tokens and contain no colour values of their own.
- **Font:** Mulish (SIL Open Font License, bundled with `@fontsource-variable/mulish`) stands in for the commercial Museo Sans, which is not included.
- **Orb:** one sphere in the brand's blues, with its own tone for each state: waiting is the logo cyan over navy, listening is light cyan with a glow that follows the microphone, thinking is periwinkle with a circling highlight, speaking is deep blue with rings, muted or disconnected is grey. Tones and movement blend into each other; nothing jumps.
- **Motion:** things that travel (the orb into the top bar, the AI notice to the bottom edge) take about a second and start and stop gently (`--css-ease-in-out`); things that appear arrive fast and settle slowly (`--css-ease-out`). In the intro the question "Wie kann ich Ihnen helfen?" appears when the voice says it (timed from the length of the intro audio), and the top bar arrives only after the start screen has faded. Cards wait until the orb has left the middle, then arrive one after the other; chart lines draw themselves, bars and meters fill. Lines under the orb cross-fade. Elements that leave use Angular's `animate.leave`. With "reduce motion" set on the device everything simply appears.
- **Logo:** `frontend/public/brand/css-logo.svg` is the CSS wordmark from the public website. "CSS" and the logo are trademarks of CSS Versicherung, shown only to illustrate the idea; the start screen says "Hackathon-Prototyp · kein CSS-Service". They are not covered by this repository's licence.
- **Preview without a microphone:** `npx ng serve --port 4310` in `frontend/`; `/ws` and `/api` are proxied to the backend on 8787.

## Models
| Role | Claude mode | Apertus mode |
| --- | --- | --- |
| Fast layer + routing | claude-haiku-5-5 | apertus-v1-5-8b (Keera gateway) |
| Deep layer (answer, UI cards) | claude-sonnet-5-5 | apertus-v1-5-70b (Keera gateway) |
| Speech-to-text | gcoli/whisper-large-v3-swiss-german-mit (open weights, MIT, run locally with faster-whisper) | same |
| Text-to-speech | ElevenLabs eleven_flash_v2_5 | ElevenLabs eleven_flash_v2_5 |
| Voice activity detection | Silero VAD (open weights, in the browser) | same |

Claude and ElevenLabs text-to-speech are closed cloud APIs: **development only**. Speech-to-text is open and local by default: the Whisper model turns Swiss German speech into Standard German text (French, Italian and English work too). With `STT=elevenlabs` it is ElevenLabs scribe_v1 (closed cloud API) instead. The DEV panel shows which one the server runs. The submission must run Apertus plus open-weights STT/TTS; text-to-speech is still missing.

## Run
```bash
# backend (Python 3.12): serves the API, the WebSocket and the built frontend on 127.0.0.1:8787
cd demo-one/backend
uv venv --python 3.12 .venv && uv pip install --python .venv/Scripts/python.exe -r requirements.txt
#   (plain `python -m venv .venv && ./.venv/Scripts/python -m pip install -r requirements.txt` works too)
./.venv/Scripts/python test_stt.py   # self-check of the speech-to-text setup
./.venv/Scripts/python test_privacy.py   # self-check of the removal of personal numbers (no model needed)
./.venv/Scripts/python test_replies.py   # self-check of the fixed replies (no model needed)
bash restart.sh            # or: ./.venv/Scripts/python -m uvicorn main:app --port 8787

# frontend (Ionic Angular), only needed after UI changes
cd demo-one/frontend && npm install && npm run build
```
**Speech-to-text:** by default the server runs the Whisper model on this PC. It needs an NVIDIA GPU with about 4.3 GB free memory (about 1.2 s per question). The first start downloads the model (about 3 GB) from Hugging Face; it is loaded and warmed up when the server starts. Without a usable NVIDIA GPU it falls back to the CPU, which is slow (on Linux the pip CUDA libraries must be on `LD_LIBRARY_PATH`, see the faster-whisper README; only Windows was tested). Without a GPU you can set `STT=elevenlabs`: then the recorded audio is sent to ElevenLabs' cloud for transcription (closed API, development only). It is never used unless you set it. Either way the server writes no audio and no transcripts to disk or to the log.

**Personal numbers:** `backend/privacy.py` removes AHV, insurance, phone and other long numbers and email addresses from the recognised text before any language model, the screen or the conversation history gets it. The assistant then says so in a fixed sentence and still answers the question. It works by rules, so names, birth dates and health details are **not** removed, and the audio itself still reaches the speech-to-text.

**Fixed replies:** `backend/replies.py` recognises acute emergencies (144, or 143 in a crisis), questions about changing the franchise (what is still possible today, from the server's date) and about franchise and co-payment during a pregnancy. These get finished sentences in German, French, Italian or English and no model is called, because the models got them wrong. It works by keywords: wordings it does not know go to the model as before.

Keys and settings go into `demo-one/.env` (git-ignored) or the process environment: `ANTHROPIC_API_KEY`, `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID`, `LLM_BASE_URL`, `LLM_API_KEY`, optional `LLM_NAME` (deep), `LLM_FAST_NAME` and `STT` (`elevenlabs` for cloud speech-to-text; unset = local Whisper).

Open http://127.0.0.1:8787 on the PC. On a phone the microphone needs HTTPS: `tailscale serve --bg --https=8787 http://127.0.0.1:8787`, then open `https://<machine>.<tailnet>.ts.net:8787` with Tailscale on.

Test without a microphone (server running; `WSTEST_URL` overrides the default `ws://127.0.0.1:8787/ws`):
- typed: `./.venv/Scripts/python wstest.py apertus "Meine Franchise ist 300, die Rechnung 1000. Was zahle ich?"`
- spoken: `./.venv/Scripts/python wstest.py apertus --wav question.wav` (16 kHz mono 16-bit WAV, what the browser sends)

## WebSocket protocol (`/ws`, JSON)
Client: `config {mode}`, `hello`, `audio {turn, mime, data(base64 wav)}`, `text {turn, text}`, `interrupt`, `reset`, `client_log {message}` (phone-side errors and audio notes, printed to `backend/server.log` as `client: ...`).
Server: `ready`, `intro {text, audio}`, `transcript`, `status`, `say {layer: fast|deep, text, audio(base64 mp3)}`, `ui {replace, cards[]}`, `done`, `error`.
Cards (pictures only): `cost_split`, `progress`, `key_facts`, `flow`, `sources`.
