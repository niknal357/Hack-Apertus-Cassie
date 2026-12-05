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
| Never names | "Other" (French or Standard German speech): the dialect in use stays |
| `switch` | always `auto`: the voice switches without asking; a tie keeps the dialect in use |
| Held out, top guess after 10 turns | right for about half of the callers: balanced accuracy 0.47 (FHNW); per region on FHNW from 20 % (Basel) to 71 % (Zürich). Fewer turns: less often right |
| Held out, the research policy | the model's own policy (`.json`: only Bern, Wallis, St. Gallen from the 3rd turn at ≥ 0.70, confirm first) named a dialect for 37 % of FHNW callers (90 % right). Not used by the pipeline |
| Time | 21-32 ms per turn on a GPU (measured on the CSS clips); slower on a CPU |

The numbers are mildly optimistic (the recipe was chosen on the same folds), and telephone audio was tested on v3 only. Feed it only turns that speech-to-text recognised as
German.

## In the pipeline (`demo-one/backend/main.py`)

- Loaded at start, after speech-to-text, on a thread of its own. A failed load is logged; the dialect stays a setting.
- Each committed turn that speech-to-text heard as German with words is scored on that thread (the final audio, or
  the last snapshot when its turn is committed). The answer never waits for it. At most `DIALECT_ID_BACKLOG` (4) turns
  wait; further ones are not scored.
- Every decision goes to the harness trace (`stage: "dialect_id"`, via `HarnessEngine.on_dialect_id`) and to the log.
- When the dialect heard most is not the one in use, the voice switches to it (`HarnessEngine.set_dialect`: same
  conversation, new voice and fillers from the next sentence on) and the browser gets `dialect_heard`
  ([protocol](../demo-one/docs/protocol.md)). Nobody is asked. A tie keeps the dialect in use.
- `/api/ready` reports `dialect_id: {enabled, loaded, loading, failed, model, device, policy}`. It is optional and
  never makes the pipeline not ready.
- `reset`, a new profile or a new engine start the evidence anew.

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
code, the head maths, the weights tool, all without weights. `test_smoke.py` uses the real head (in the repository),
and the whole model when torch, the cached recogniser and `DIALECT_ID_SMOKE_WAV=a.wav:b.wav:c.wav` are there. The
pipeline wiring is tested with a fake classifier in `demo-one/backend/test_ws_v2.py`.
