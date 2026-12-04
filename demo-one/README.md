# demo-one: mobile voice-to-voice demo

A quick demo (built 4 Dec 2026, during the event) of a hands-free voice assistant for Franchise and Selbstbehalt questions. Mobile only. **Not the submission**: it uses closed APIs for speed (see "Models").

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
  2. *Deep layer* (large model): reads the knowledge base (`backend/knowledge/passages.json`, 27 BAG/CSS passages), routes the request (answer, calculate, clarify, recommendation, handover), does the arithmetic **in code**, generates the UI cards and speaks the answer sentence by sentence.
- **Dev toggle** (DEV button): `Claude + ElevenLabs` or `Apertus + ElevenLabs`.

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
| Speech-to-text | ElevenLabs scribe_v1 | ElevenLabs scribe_v1 |
| Text-to-speech | ElevenLabs eleven_flash_v2_5 | ElevenLabs eleven_flash_v2_5 |
| Voice activity detection | Silero VAD (open weights, in the browser) | same |

Claude and ElevenLabs are closed cloud APIs: **development only**. The submission must run Apertus plus open-weights STT/TTS.

## Run
```bash
# backend (Python 3.11): serves the API, the WebSocket and the built frontend on 127.0.0.1:8787
cd demo-one/backend
python -m venv .venv && ./.venv/Scripts/python -m pip install -r requirements.txt
bash restart.sh            # or: ./.venv/Scripts/python -m uvicorn main:app --port 8787

# frontend (Ionic Angular), only needed after UI changes
cd demo-one/frontend && npm install && npm run build
```
Keys go into `demo-one/.env` (git-ignored): `ANTHROPIC_API_KEY`, `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID`, `LLM_BASE_URL`, `LLM_API_KEY`, optional `LLM_NAME` (deep) and `LLM_FAST_NAME`.

Open http://127.0.0.1:8787 on the PC. On a phone the microphone needs HTTPS: `tailscale serve --bg --https=8787 http://127.0.0.1:8787`, then open `https://<machine>.<tailnet>.ts.net:8787` with Tailscale on.

Test without a microphone: `./.venv/Scripts/python wstest.py apertus "Meine Franchise ist 300, die Rechnung 1000. Was zahle ich?"`

## WebSocket protocol (`/ws`, JSON)
Client: `config {mode}`, `hello`, `audio {turn, mime, data(base64 wav)}`, `text {turn, text}`, `interrupt`, `reset`, `client_log {message}` (phone-side errors and audio notes, printed to `backend/server.log` as `client: ...`).
Server: `ready`, `intro {text, audio}`, `transcript`, `status`, `say {layer: fast|deep, text, audio(base64 mp3)}`, `ui {replace, cards[]}`, `done`, `error`.
Cards (pictures only): `cost_split`, `progress`, `key_facts`, `flow`, `sources`.
