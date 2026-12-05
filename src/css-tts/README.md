# css-tts: Swiss German read-aloud service

Reads the voicebot's answers aloud in Swiss German (with the accent of the voice's speaker, see below), English and French answers in their own language with the same voice, and Italian answers in Italian with an Italian voice. The prototype speaks through it (set `TTS_URL` if it runs on another machine): it is the only voice of the harness engine and the default of the legacy engine, see [`demo-one/README.md`](../demo-one/README.md#engines). The voicebot sends each call's sentences one at a time, in order; a sentence this service cannot voice (down, busy or too slow) is shown as a caption only. The open model [Qwen3-TTS-12Hz-1.7B-Base](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base) copies voice and accent from an 8-second recording plus its exact transcript. `dialect_text.py` turns text into something safe to speak (numbers to words) and holds the fixed bot sentences.

**Licence:** the model is Apache 2.0. The Italian voice `voices/it-synth` is no person's: the model's VoiceDesign variant made it from a written description (`voices/it-synth/NOTE.txt`), so it is in git.
Two voices are made from CSS's challenge data (Apache 2.0): `voices/css-lu` (Lucerne, the default) and `voices/css-be` (Bern; demo-one asks for it for the dialect `be`). `css-be` is the same voice as `css-lu`: a Bernese speaker's recording converted to it with Chatterbox (MIT). The model copies the accent of the reference, so each dialect needs a speaker of that dialect. `css-be/ref.txt` is an unchecked draft: a Bernese speaker must correct it by ear (see its `NOTE.txt`).
So today only Bern (`be`) has its own accent. The other seven dialects, Basel (`bs`) and Zurich (`zh`) included, are spoken by the Lucerne speaker of `css-lu`: the words and spelling are the dialect's (demo-one translates each sentence into it), the accent is Lucerne's.
**`voices/dev-*` is an ETH research sample for local testing only. Never publish it or audio made with it.** `.gitignore` excludes everything in `voices/` (recorded teammates too), `.venv/` and `cache/`.

## Basel and Zurich voices: what to supply

Neither has a voice yet. For Basel, CSS's challenge data (github.com/HackApertus/basel-css) has a speaker ("B.", `data/01_basel_frage01.wav` and `02_basel_frage02.wav`, about 22 s each, 16 kHz mono, consent given): 6-10 s cut from it plus a Basel speaker's exact transcript would make `css-bs`, as `css-lu` was made. The challenge gives only a Standard German version of the words. It has no Zurich speaker. For each of `css-bs` and `css-zh`:

- **Speaker:** a native speaker of the dialect (Basel city, Zurich), who agrees that the recording is cloned and published in git (Apache 2.0, like the challenge data). No `dev-*` voice, and no speaker of another dialect (converting the timbre of a real Basel or Zurich speaker, as `css-be` does for Bern, is fine).
- **Audio:** one stretch of 6-10 s of natural speech in the dialect (`css-lu` has 6.95 s, `css-be` 7.64 s; the server accepts 3-15 s). Whole sentences, no cut words, no noise or music, at most 0.25 s of silence at either end. WAV, mono, 16-bit, 24 kHz (16 kHz works too), peak about 0.9.
- **`ref.txt`:** the exact words as spoken, in dialect spelling, one line, UTF-8. A speaker of the dialect must check it by ear: the model copies a wrong word.
- **`NOTE.txt`:** the source file and the seconds cut from it, the speaker's initial and dialect, the licence, and who checked `ref.txt` and when.

Put them in `voices/css-bs/` and `voices/css-zh/` (`ref.wav`, `ref.txt`, `NOTE.txt`); `.gitignore` already lets `voices/css-*` into git. Uploading with `POST /voices` (name `css-bs`) also trims, levels and stores the recording at 24 kHz; then add `NOTE.txt` by hand. A new folder never becomes the default voice (that stays `css-lu`), so nothing changes until the voices are switched on:

1. `demo-one/backend/dialect.py`: `VOICE = {"be": "css-be", "bs": "css-bs", "zh": "css-zh"}`. Only once both folders are on every css-tts in use: for a missing voice each sentence costs a second request.
2. Tests: `demo-one/backend/test_bridge.py` (`test_css_tts_asks_for_the_bernese_voice_and_falls_back_without_it`: `zh` then sends `css-zh`) and `test_tts.py` (the stand-in's `voices`, and the check that `zh` sends no voice).
3. This paragraph, the one above, and the voice row in [`technical_report.md`](../../technical_report.md).

## Setup (Windows, NVIDIA GPU with about 6 GB free, Python 3.12, [uv](https://docs.astral.sh/uv/))

```
cd src/css-tts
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
| `CSS_TTS_VOICE` | Default voice. Default `css-lu`. If it is not installed, the service warns at startup and refuses requests that name no voice (404). |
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
- `numbers` (only for German, with `dialect` true): another dialect's number words, shaped as `"numbers"` in [`demo-one/backend/dialects/<code>.json`](../demo-one/backend/dialects/) (`ones` 20, `tens` 8, `compound` 9 non-empty strings, `before_vowel`, `hundred`, `thousand`). Every number form (amounts, Rappen, decimals, %, dates, ordinals, times, years, millions, digit by digit) is then spoken with those words instead of Zurich's; month names and words such as "Prozänt", "Franke", "Uhr" stay Zurich German. A malformed table is answered with 422; a server from before this field ignores it and speaks Zurich numbers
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

French (`lang: "fr"`, css-lu voice), measured on 2026-12-05 with `eval/evaluate.py --lang fr`: 26 sentences (amounts, Swiss 70/80/90, centimes, percentages, dates, times, phone numbers), 3 takes each; every transcript is in [`eval/results_fr.txt`](eval/results_fr.txt). Both judges heard every amount right in 71 of the 75 clips that have numbers (160 of 165 single amounts). The 4 misses: "CHF 371.75" in all 3 takes (the judges wrote "370 et 1 franc" for "trois cent septante et un francs") and "81 francs" heard as "80" in 1 of 3 takes (in that take one judge also wrote "70 et 1 an" for 71). Phone numbers, dates and times were right in every take. "quote-part" was written as such by both judges in only 2 of 12 cases, otherwise "cote part", "cote par" or similar, which sound nearly the same in French. First audio after 0.33 s (median). The judges are Whisper large-v3 and large-v3-turbo; they are closely related and tend to make the same mistakes, so their agreement is weaker evidence than two unrelated recognisers. This replaces an earlier figure given here (84 of 84 amounts, against 48 of 84 "with the German setting"): it came from a one-off test whose sentences and transcripts were not kept and cannot be checked. To run it again, start the server with `CSS_TTS_CACHE=0` (see the top of `eval/evaluate.py`), then `<test env>\python eval\evaluate.py --lang fr --voice css-lu > eval\results_fr_new.txt` (a new file: the header of `results_fr.txt` is written by hand). French is spoken with the voice of the Swiss German speaker (css-lu); how it sounds to a French speaker is not known. No French speaker has listened yet; one should, before anyone relies on these numbers.

## How it works

- `engine.py` loads the model once and runs all GPU work on one thread. Each voice's clone prompt is computed once.
- Long text is split into sentences, with 0.3 s of silence between them. Each sentence has a length cap (at most 33 s), so a runaway generation stops.
- Only one answer is generated at a time. Up to `CSS_TTS_MAX_QUEUE` further requests wait up to `CSS_TTS_WAIT` seconds; then, or when the queue is full, they get a 503 with `Retry-After: 2`.
- If the client hangs up during a streamed answer, generation stops within about a second. A whole-file request (`stream: false`, which the voicebot sends) is generated to the end even when the client has gone.
- Complete answers are cached in `cache/`, keyed by model, voice recording, text, seed and settings, so fixed sentences play instantly the second time. Requests without a seed are not cached. Deleting a voice deletes its cached clips. At most `CSS_TTS_MAX_CACHE_FILES` clips are kept.

## Measured (RTX 5070 Ti, 1.7B model)

The table was measured on the research voice `dev-eth-zh`, which does not ship.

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

On that research voice, a Swiss German Whisper model heard the 5-sentence test answer correctly, word for word (translated to Standard German), with no repeated parts. Its full listening test is [`eval/results.txt`](eval/results.txt); those figures are not the product's.

**The shipped voice `css-lu`** (5 Dec 2026, with the audio levelling, [`eval/results_css-lu.txt`](eval/results_css-lu.txt)): 81 clips, seeds 1 2 3. Right for both Whisper judges: all amounts in 22 of 42 clips (196 of 231 single amounts), key words in 53 of 72, negation in 30 of 30. The calculation, half of the clips with amounts, is often wrong: amounts right in 7 of 21 clips, key words in 11 of 21. First audio after 0.42 s (median), generation 0.41 s per second of audio; other models shared the GPU. The run before the levelling and before 1200 and 1800 were said as hundreds ([`eval/results_css-lu_before-levelling.txt`](eval/results_css-lu_before-levelling.txt)) had 25 of 42, 198 of 231, 53 of 72, 30 of 30, and 10 of 21 amounts and 10 of 21 key words in the calculation. So the new run is not better. Whisper is an indicator, not proof.

Re-run on the shipped voice: `set CSS_TTS_CACHE=0& set HF_HUB_OFFLINE=1& .venv\Scripts\python server.py`, then `<test env>\python eval\evaluate.py --voice css-lu --seeds 1 2 3` (needs a test environment, see the top of [`eval/evaluate.py`](eval/evaluate.py)).

## Limits

- **Nobody has listened yet.** The fixed sentences are Zurich German words in the Lucerne speaker's accent; whether a Zurich listener accepts that is unknown. A native speaker must check every fixed sentence. Pin a good take with `seed`: the cache then keeps that take.
- **The machine judges often mishear amounts.** On the shipped voice both Whisper judges heard every amount in only 22 of 42 clips, in the calculation in 7 of 21 (see Measured).
- Needs an NVIDIA GPU. The fast library uses CUDA graphs and has no CPU mode.
- Mid-sentence pronunciation varies from take to take unless you pin a `seed`.
- No login for speaking. The service binds to 127.0.0.1 (`CSS_TTS_HOST` changes that), so keep it behind the Java backend. Adding and deleting voices needs `CSS_TTS_ADMIN_TOKEN`; the demo page sends no token, so it records only with `CSS_TTS_DEV=1`.
- Server error messages are in English, the page is in German.
