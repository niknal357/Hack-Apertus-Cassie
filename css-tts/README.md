# css-tts: Swiss German read-aloud service

Reads the voicebot's answers aloud in Zurich German, English and French answers in their own language with the same voice, and Italian answers in Italian with an Italian voice. The prototype speaks through it (set `TTS_URL` if it runs on another machine): it is the only voice of the harness engine and the default of the legacy engine, see [`demo-one/README.md`](../demo-one/README.md#engines). The voicebot sends each call's sentences one at a time, in order; a sentence this service cannot voice (down, busy or too slow) is shown as a caption only. The open model [Qwen3-TTS-12Hz-1.7B-Base](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base) copies voice and accent from an 8-second recording plus its exact transcript. `dialect_text.py` turns text into something safe to speak (numbers to words) and holds the fixed bot sentences.

**Licence:** the model is Apache 2.0. The voice is a teammate's own recording, made with consent on the demo page (`voices/<name>/consent.txt` holds the date and wording). The Italian voice `voices/it-synth` is no person's: the model's VoiceDesign variant made it from a written description (`voices/it-synth/NOTE.txt`), so it is in git.
Two voices are made from CSS's challenge data (Apache 2.0, speaker consent noted by CSS): `voices/css-lu` (Lucerne, the default) and `voices/css-be` (Bern; demo-one asks for it for the dialect `be`). `css-be` is the same voice as `css-lu`: a Bernese speaker's recording converted to it with Chatterbox (MIT). The model copies the accent of the reference, so each dialect needs a speaker of that dialect. `css-be/ref.txt` is an unchecked draft: a Bernese speaker must correct it by ear (see its `NOTE.txt`).
**`voices/dev-*` is an ETH research sample for local testing only. Never publish it or audio made with it.** `.gitignore` excludes everything in `voices/` (recorded teammates too), `.venv/` and `cache/`.

## Setup (Windows, NVIDIA GPU with about 6 GB free, Python 3.12, [uv](https://docs.astral.sh/uv/))

```
cd css-tts
uv venv --python 3.12 .venv
uv pip install --python .venv -r requirements.txt --index-strategy unsafe-best-match
```

The first start downloads the model, about 4.5 GB. If the download stalls, set `HF_HUB_DISABLE_XET=1` and `HF_HUB_DOWNLOAD_TIMEOUT=30`, then try again. Once the model is cached, `HF_HUB_OFFLINE=1` skips the network. Keep `transformers==5.15.1`, because 5.24.1 crashes while loading. You can ignore the "SoX could not be found" warning.

## Run

```
.venv\Scripts\python server.py                   # http://127.0.0.1:8020, model ready after ~25 s
set CSS_TTS_FAKE=1 & .venv\Scripts\python server.py   # no GPU: plays a tone instead of a voice
.venv\Scripts\python smoke_test.py http://127.0.0.1:8020   # adds a voice: needs CSS_TTS_DEV=1 or CSS_TTS_ADMIN_TOKEN on both sides
.venv\Scripts\python test_server.py                  # no GPU and no server: token, busy answer, cache cap
```

Open http://127.0.0.1:8020 for the demo page. On it you can play a fixed sentence or free text, and record a new voice. The microphone only works on `localhost` or over https.

Environment variables:

| Variable | Effect |
|---|---|
| `CSS_TTS_VOICE` | Default voice. Without it: the first recorded voice, then `dev-*`. |
| `CSS_TTS_VOICE_IT` | Voice for `lang: "it"` when the request names none. Default `it-synth`; if it is not installed, the default voice. |
| `CSS_TTS_CORS` | Allowed browser origins, e.g. `http://localhost:4200`. Off by default. |
| `CSS_TTS_HOST`, `CSS_TTS_PORT` | Address and port. Default `127.0.0.1:8020`. |
| `CSS_TTS_WAIT` | Seconds a request waits for the GPU before it gets a 503. Default 8. |
| `CSS_TTS_MAX_QUEUE` | Requests that may wait for the GPU at once. One more gets a 503 at once. Default 4. |
| `CSS_TTS_MAX_CACHE_FILES` | Clips kept in `cache/`. The least recently used go first. Default 500. |
| `CSS_TTS_ADMIN_TOKEN` | `POST /voices` and `DELETE /voices/{name}` need `Authorization: Bearer <token>`. Without it both answer 403. |
| `CSS_TTS_DEV=1` | Developer machine without a token: adding and deleting voices is open, so the demo page can record. Never on a shared host. |
| `CSS_TTS_CACHE=0` | Turns off the on-disk audio cache. |
| `CSS_TTS_MODEL` | Swap the model, e.g. `Qwen/Qwen3-TTS-12Hz-0.6B-Base`. |

## API

| Call | What it does |
|---|---|
| `GET /health` | `status` (`loading`, `ready` or `error`), voices, whether the GPU is busy |
| `GET /voices` | Voices, the default voice, the sentence to read, the consent text |
| `GET /sentences` | Fixed sentences from `dialect_text.SENTENCES`, each with its `placeholders` |
| `POST /speak` | Returns `audio/wav` (24 kHz, 16-bit mono), streamed. See the body below. |
| `POST /voices` | Multipart form: `name`, `transcript`, `consent=true`, `audio` (wav, webm, ogg or mp4, 3-15 s of speech) |
| `DELETE /voices/{name}` | Deletes a voice. This and `POST /voices` need the admin token (see above). |

The `/speak` body has either `{"text": "..."}` or `{"sentence": "calculation", "values": {"bill": 1000, ...}}`. Optional fields:

- `voice`
- `lang`: `"de"` (default), `"en"`, `"fr"` or `"it"`. English goes through `english_text.py`, French through `french_text.py`, Italian through `italian_text.py`; all three write every number, amount and date as words, because the model garbles digits (in Italian, `CHF 1'234.50` and `1.1.2027` were misheard in 3 of 3 takes as digits, no number in 73 takes as words). French numbers are Swiss (septante, quatre-vingts, nonante; "huitante" was misheard); for French the model gets only the sound of the voice, without the Swiss German sentence of the recording. Italian is spoken in the `CSS_TTS_VOICE_IT` voice unless `voice` names another: the German clone said "francigia" for *franchigia*. `"text"` only, the fixed sentences are German
- `raw: true` skips `prepare()`
- `dialect: false` (only for German) for Standard German text, so numbers and dates are spoken in Standard German instead of Zurich German
- `seed` (int) gives the same audio for the same seed. Fixed sentences use seed 0 unless you send another; free text without a seed differs each time and is not cached
- `stream: false` returns the whole file with exact sizes in the header

Response headers:

- `X-Spoken-Text`: the text that was actually spoken, percent-encoded
- `Content-Language`: the `lang` the server used. A server from before `lang` ignores the field and sends no such header, so a client that asks for another language than German must check it. A server that knows `lang` but not the language answers 422
- `X-Display-Text`: the Standard German text for the screen (fixed sentences only)

Errors are JSON `{"detail": "..."}` with status 400, 401, 403, 404, 409, 413 or 503. 503 means the model is still loading or busy, and comes with a `Retry-After` header (2 s when busy).

A streamed WAV header gives the length as "unknown" (`0xFFFFFFFF`). Browsers and Python's `wave` module play it. If a client needs exact sizes, send `"stream": false`.

```
curl -o answer.wav -H "Content-Type: application/json" --data-binary @body.json http://127.0.0.1:8020/speak
# body.json (UTF-8): {"sentence": "franchise_used_up", "values": {"deductible": 300}}
```

On Windows, put text with umlauts in a UTF-8 file as above. `curl -d '...'` sends it in the wrong encoding and gets a 400.

Java backend (Java 11+). The backend can pass the stream on to Angular unchanged:

```java
var client = HttpClient.newHttpClient();
var req = HttpRequest.newBuilder(URI.create("http://127.0.0.1:8020/speak"))
    .header("Content-Type", "application/json")
    .POST(HttpRequest.BodyPublishers.ofString("{\"sentence\":\"franchise_used_up\",\"values\":{\"deductible\":300}}"))
    .build();
HttpResponse<InputStream> res = client.send(req, HttpResponse.BodyHandlers.ofInputStream());
if (res.statusCode() != 200) { /* JSON {"detail": ...}; on 503 retry after Retry-After seconds */ }
res.body().transferTo(servletResponse.getOutputStream());  // audio/wav, plays while it arrives
```

Use Jackson to build the JSON when the values come from the user.

French (`lang: "fr"`, 24 sentences, 3 takes each, css-lu voice): Whisper large-v3 and Parakeet both heard 84 of 84 amounts right, against 48 of 84 with the German setting. First audio after 0.37 s (median). The weakest word is "quote-part" (18 of 21). No French speaker has listened yet.

## How it works

- `engine.py` loads the model once and runs all GPU work on one thread. Each voice's clone prompt is computed once.
- Long text is split into sentences, with 0.3 s of silence between them. Each sentence has a length cap (at most 33 s), so a runaway generation stops.
- Only one answer is generated at a time. Up to `CSS_TTS_MAX_QUEUE` further requests wait up to `CSS_TTS_WAIT` seconds; then, or when the queue is full, they get a 503 with `Retry-After: 2`.
- If the client hangs up during a streamed answer, generation stops within about a second. A whole-file request (`stream: false`, which the voicebot sends) is generated to the end even when the client has gone.
- Complete answers are cached in `cache/`, keyed by model, voice recording, text, seed and settings, so fixed sentences play instantly the second time. Requests without a seed are not cached. Deleting a voice deletes its cached clips. At most `CSS_TTS_MAX_CACHE_FILES` clips are kept.

## Measured (RTX 5070 Ti, 1.7B model, dev voice)

| | Result |
|---|---|
| Cold start | Server start to ready: 17-31 s. This includes the first generation, which captures the CUDA graphs. |
| GPU memory | 4.9 GB allocated by PyTorch, 5.4 GB reserved |
| Short sentence (2.1-2.3 s of audio) | First audio after 0.35-0.41 s, done after 0.8 s |
| 5 sentences (13.4-13.7 s of audio) | First audio after 0.34-0.51 s, done after 4.3-4.4 s (about 3x real time) |
| Streaming | Yes. 1 s chunks arrive every ~0.3 s. In the 5-sentence answer, 4.6 s of audio had arrived after 1.5 s, while generation took 4.3 s in total. |
| Two requests at once | The second waits: first audio after 1.1 s instead of 0.36 s |
| Cache hit | Under 10 ms |
| Same seed | Same audio, byte for byte |

A Swiss German Whisper model heard the 5-sentence test answer correctly, word for word (translated to Standard German), with no repeated parts.

## Limits

- **Nobody has listened yet.** Whether it sounds like Zurich German is unknown. A native speaker must check every fixed sentence. Pin a good take with `seed`: the cache then keeps that take.
- Needs an NVIDIA GPU. The fast library uses CUDA graphs and has no CPU mode.
- Mid-sentence pronunciation varies from take to take unless you pin a `seed`.
- No login for speaking. The service binds to 127.0.0.1 (`CSS_TTS_HOST` changes that), so keep it behind the Java backend. Adding and deleting voices needs `CSS_TTS_ADMIN_TOKEN`; the demo page sends no token, so it records only with `CSS_TTS_DEV=1`.
- Server error messages are in English, the page is in German.
