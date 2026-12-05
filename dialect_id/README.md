# Dialect from the caller's voice (optional)

The pipeline knows the caller's dialect from a setting: the myCSS profile, `?dialect=` or `DIALECT`. With
`DIALECT_ID=1` it also listens for it. This folder contains the Dialect-ID v5 runtime. The
inference code and our trained head are here.

```
turn audio (16 kHz) ─▶ phoneme recogniser ─▶ phoneme 1-3-grams ─▶ our classifier ─▶ 8 regions + "Other"
                       (XLSR-53 espeak)                           (TF-IDF + logistic    │
                                                                   regression, 2.8 MB)  ▼
                                                    per call: all turns combined ─▶ policy ─▶ dialect or none
```

## What it says

| | |
|---|---|
| Names | the dialect heard most over **all** of the call's German turns: any of the 8 regions, from the 1st turn, no threshold (`Policy.most_heard`, the team's choice) |
| Standard German | when "Other" (French or Standard German speech) holds at least `DIALECT_ID_OTHER_TAU` (0.5) of the call's evidence, the caller speaks Standard German: **no translation**, css-tts reads the answer as written, with Standard German fillers. Below it the best of the 8 regions is named, even where "Other" alone is the strongest label |
| `switch` | always `auto`: the voice switches without asking; a tie keeps the dialect in use |
| Held out, top guess after 10 turns | right for about half of the callers: balanced accuracy 0.47 (FHNW); per region on FHNW from 20 % (Basel) to 71 % (Zürich). Fewer turns: less often right |
| Held out, the research policy | the model's own policy (`.json`: only Bern, Wallis, St. Gallen from the 3rd turn at ≥ 0.70, confirm first) named a dialect for 37 % of FHNW callers (90 % right). Not used by the pipeline |
| Time | 21-32 ms per turn on a GPU (measured on the CSS clips); slower on a CPU |

The numbers are mildly optimistic (the recipe was chosen on the same folds), and telephone audio was tested on v3 only. Feed it only turns that speech-to-text recognised as
German.

## In the pipeline (`demo-one/backend/main.py`)

- Loaded at start, after speech-to-text, on a thread of its own (with `DIALECT_ID_URL`: at once, nothing to load). A
  failed load is logged; the dialect stays a setting.
- Each committed turn that speech-to-text heard as German with words is scored on that thread (the final audio, or
  the last snapshot when its turn is committed). Turns in another language are never scored, and never translated.
  At most `DIALECT_ID_BACKLOG` (4) turns wait; further ones are not scored.
- The call's first scored turn holds its answer's voice until the score is in, at most `DIALECT_ID_WAIT_S` (1.5 s);
  the 70B writes meanwhile, so this rarely costs time. Later turns never wait. No decision yet (service away, slow, or
  no evidence): the dialect setting, as without `DIALECT_ID`.
- The decision gates the translator (`HarnessEngine.set_standard`): a Standard German speaker gets the answer as
  written, a dialect speaker gets it translated. It may change at any turn as the evidence grows.
- Every decision goes to the harness trace (`stage: "dialect_id"`, via `HarnessEngine.on_dialect_id`) and to the log.
- When the dialect heard most is not the one in use, the voice switches to it (`HarnessEngine.set_dialect`: same
  conversation, new voice and fillers from the next sentence on) and the browser gets `dialect_heard`
  ([protocol](../demo-one/docs/protocol.md)). Nobody is asked. A tie keeps the dialect in use.
- `/api/ready` reports `dialect_id: {enabled, loaded, loading, failed, model, device, policy}`. It is optional and
  never makes the pipeline not ready.
- `reset`, a new profile or a new engine start the evidence anew.

## On another computer

The classifier can run on a second computer's GPU (the demo: an RTX 4080 beside the RTX 5080 that runs the pipeline
and the translator), so the pipeline needs no torch. Only each German turn's audio goes there and only its 9 scores
come back; the per-call decision stays with the pipeline. Join both computers to the same Tailscale network (venue
Wi-Fi often blocks traffic between computers) and keep the GPU computer from sleeping.

On the GPU computer (Windows, PowerShell; Python 3.12 and [uv](https://docs.astral.sh/uv/)):

```powershell
git clone https://github.com/justmycode37/Hack-Apertus-CSS-Voice-Bot.git; cd Hack-Apertus-CSS-Voice-Bot
uv venv --python 3.12 .venv-did
uv pip install --python .venv-did\Scripts\python.exe torch --index-url https://download.pytorch.org/whl/cu128
uv pip install --python .venv-did\Scripts\python.exe "transformers>=4.45,<5" "huggingface_hub>=0.23" numpy
tailscale ip -4                                    # this computer's address, 100.x.y.z
.venv-did\Scripts\python.exe -m dialect_id serve --host 100.x.y.z --port 8093   # first start downloads 1.26 GB
```

Windows asks once whether Python may accept connections: allow it (private networks). Check from the pipeline
computer with `curl http://100.x.y.z:8093/health`, then start the pipeline with
`DIALECT_ID_URL=http://100.x.y.z:8093 ./start.sh`. `/api/ready` shows `dialect_id.last_ok`, the last turn the
service scored. A turn the service does not score within `DIALECT_ID_TIMEOUT_S` (3 s) carries no evidence.

| Setting | Default | Where | Meaning |
|---|---|---|---|
| `DIALECT_ID_URL` | — | pipeline | the service; turns `DIALECT_ID` on, no torch needed |
| `DIALECT_ID_OTHER_TAU` | 0.5 | pipeline | share of "Other" from which the caller speaks Standard German (above 1: never) |
| `DIALECT_ID_WAIT_S` | 1.5 | pipeline | how long the call's first German answer waits for the first decision |
| `DIALECT_ID_TIMEOUT_S` | 3 | pipeline | one turn's request to the service |
| `DIALECT_ID_RETRY_S` | 30 | pipeline | after a failed request the service is not asked (and no answer waits for it) for this long |
| `DIALECT_ID_HOST`, `DIALECT_ID_PORT` | 127.0.0.1, 8093 | service | where `serve` listens (also `--host`, `--port`) |
| `DIALECT_ID_DEVICE` | cuda if present | service | `cpu` to keep the GPU free |
| `DIALECT_ID_TOKEN` | — | both | shared secret: the service answers `POST /score` only with `Authorization: Bearer <token>`, the pipeline sends it |

Measured on the RTX 5080 through the service: 27 to 48 ms per turn. On a handful of clips, two real Swiss German speakers
and four synthetic voices, Swiss German scored 0.01 to 0.14 for "Other" and synthetic Standard German 0.92 to 0.97.

### Over a Cloudflare quick tunnel

When the two computers are on different networks (or different tailnets): keep the service on `127.0.0.1` and put
a quick tunnel in front of it. The address is public, so set a token on both ends:

```powershell
# on the GPU computer
$env:DIALECT_ID_TOKEN = "<shared secret>"
.venv-did\Scripts\python.exe -m dialect_id serve --port 8093
cloudflared tunnel --url http://127.0.0.1:8093          # prints https://<name>.trycloudflare.com
```

On the voicebot's computer, in `demo-one/.env`: `DIALECT_ID_URL=https://<name>.trycloudflare.com` and the same
`DIALECT_ID_TOKEN`. `POST /score` without the token answers 401 (the pipeline logs "set DIALECT_ID_TOKEN"); `/health`
stays open. The address changes every time `cloudflared` restarts. Measured through a quick tunnel: about 0.08 s per
turn.

## Weights

| File | Size | Where | Licence |
|---|---|---|---|
| `facebook/wav2vec2-xlsr-53-espeak-cv-ft` (phoneme recogniser) | 1.26 GB | Hugging Face cache, pinned revision | Apache-2.0 |
| `dialect-id-v5.npz`, `dialect-id-v5.json` (our head) | 2.8 MB | in this repository, [`models/`](models/) | Apache-2.0 |

`translation/models/manifest.json`, section `dialect_id`, names both with revision or sha256. The head is read in
place from `models/` (`repo:<path>`) and checked against its sha256; nothing is downloaded for it. Only the
phoneme recogniser downloads, on the first start with `DIALECT_ID=1`. A retrained head can come from anywhere the
translator's tool fetches from (`git:<commit>:<path>`, `CSS_MODELS_MIRROR`, `sources.local.json`, hf://, https://;
[README](../translation/models/README.md)).

```bash
python -m dialect_id status            # at the repository root: what is fetched, torch / transformers present
python -m dialect_id fetch             # the head, sha256 checked
python -m dialect_id try a.wav b.wav c.wav   # one caller's turns through the whole model (downloads the recogniser)
```

Packages: `demo-one/backend/requirements-dialect-id.txt` (torch, transformers).

**Training data.** Our v1 head, trained only on the FHNW All Swiss German Dialects Test Set (MIT), supplied the
teacher labels. Dialect speech came from FHNW speakers, including 12 from Basel-Landschaft, and from the
Gemeinderat Zürich Audio Corpus (MIT, 1,208 hours in the corpus). German and French recordings from Common
Voice (CC0) supplied the “Other” class. [FHNW dataset catalogue](https://cs.technik.fhnw.ch/i4ds-datasets)

## Tests

`python -m pytest -q dialect_id/tests` (part of `./start.sh --test`): the policy against the experiment's reference
code, the Standard German gate, the head maths, the weights tool and the HTTP service with a fake model, all without
weights. `test_smoke.py` uses the real head (in the repository),
and the whole model when torch, the cached recogniser and `DIALECT_ID_SMOKE_WAV=a.wav:b.wav:c.wav` are there. The
pipeline wiring is tested with a fake classifier in `demo-one/backend/test_ws_v2.py`.
