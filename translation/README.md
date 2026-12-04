# Swiss German dialect translator + dialect voice

> **Training is done on a teammate's NVIDIA GPU, not on the Mac.** Follow [`train_gpu/TRAINING.md`](train_gpu/TRAINING.md). Current data: ~45k training pairs (35k synthetic across all 8 dialects + real Wikipedia/city pairs), built by `scripts/download_data.sh`.

This folder holds everything for the **spoken reply in the caller's dialect**: a small Apertus model, fine-tuned to translate Standard German ⇄ 8 Swiss German dialects sentence by sentence, plus the streaming runtime that turns the 70B's Standard German answer into Piper dialect audio.

**Why and how it was decided:** [`hackathon/ideation/translation/synthesis.md`](../hackathon/ideation/translation/synthesis.md) (independent proposals: [astra.md](../hackathon/ideation/translation/astra.md), [neon.md](../hackathon/ideation/translation/neon.md)).

## The pipeline in one picture

```
caller audio ─▶ VAD ─▶ Swiss German Whisper (gcoli) ─▶ Standard German text ─────────────────┐
   │                                                                                        ▼
   └─▶ filler clip, 0 ms ("Momänt, ich luege das grad aa", pre-rendered per dialect)    Apertus v1.5 70B
                                                                                   (streams Standard German)
                                                                                            │
 Piper SwissDial voice ◀─ pronunciation map ◀─ number guard ◀─ translator (Apertus v1.1 1.5B/4B + LoRA) ◀─ sentence chunker
```

Key decisions (details in synthesis.md):

- **One model, one LoRA adapter, both directions, all 8 dialects.** The dialect is chosen by the system prompt: `Übersetze ins Berndeutsch.` / `Übersetze ins Hochdeutsche.`
- **No dialect → Standard German step on the voice path.** The Swiss German Whisper fine-tune already outputs Standard German. The reverse direction is still trained, for typed dialect input.
- **Numbers are never trusted to the model.** `guard.py` checks that every number survives; otherwise it retries with placeholders, then falls back to the Standard German sentence.
- **Latency is hidden** with pre-rendered filler clips and sentence-level pipelining (sentence N+1 is translated while N plays).

Dialect codes everywhere: `ag` Aargau · `be` Bern · `bs` Basel · `gr` Graubünden · `lu` Luzern · `sg` St. Gallen · `vs` Wallis · `zh` Zürich.

## Folder map

| Path | What | Who to ask / status |
|---|---|---|
| [`profiles/`](profiles/README.md) | One spelling + grammar card per dialect (used to generate the synthetic data). Uncertain forms marked `(?)`. | **Needs native review**, VS least certain |
| [`data_gen/`](data_gen/README.md) | `sources_de.jsonl`: 900 Standard German sentences (CSS insurance, small talk, fillers, general). `out/<d>.jsonl`: the same 900 in each dialect (DeepSeek, dev-time only, disclosed). `TRANSLATOR_BRIEF.md`: the exact brief used. | done |
| [`scripts/`](scripts/) | `download_data.sh` (open datasets + build datasets), `prep_real.py` (real pairs + human-reference test files), `prep_mix.py` (all `sources*.jsonl` + all `out/*.jsonl`, number/confidence filter, split by template family), `train.sh` | done |
| [`configs/`](configs/) | mlx-lm LoRA configs: `lora-1.5b-mix.yaml` (main), `lora-4b-mix.yaml`, `lora-1.5b-real.yaml` (real-data-only baseline) | training |
| [`eval/`](eval/) | `run_eval.py` (chrF++/BLEU per dialect, numbers kept / inserted, raw vs. guarded, dialect-ID of output, latency; local MLX or 70B API), `dialect_id.py` (char n-gram classifier, [report](eval/DIALECT_ID.md)), `number_guard.py` (wrapper around the shared `runtime/dialect_voice/numparse.py`), `make_table.py` | baselines running |
| [`runtime/`](runtime/README.md) | `dialect_voice` package: chunker, translator, number parser + guard, Piper TTS, fillers, `SpeakJob` pipeline, latency bench. 170 tests. **This is what the voicebot imports.** | done |
| [`train_gpu/`](train_gpu/TRAINING.md) | **Training on NVIDIA GPUs (start here if you train):** PEFT LoRA/QLoRA for Apertus v1.1 1.5B/4B and v1.5 8B, CUDA eval, export back to MLX for the Mac runtime, back-translation. Step-by-step in `TRAINING.md`. | CPU-smoke-tested only |

## Setup (Apple Silicon, ~15 min)

All commands in this README run **from the repo root**, in this order.

```bash
uv venv ~/apertus-data/.venv
uv pip install --python ~/apertus-data/.venv/bin/python -r translation/requirements.txt
bash translation/scripts/download_data.sh          # raw data -> ~/apertus-data/raw, datasets -> ~/apertus-data/data
~/apertus-data/.venv/bin/python translation/eval/dialect_id.py train   # needs download_data.sh first; -> ~/apertus-data/models/dialect_id.joblib
```

`run_eval.py` skips the dialect-ID metric (with a hint) if `dialect_id.joblib` is missing.

Everything large lives in **`~/apertus-data/`** and is *not* in git:

| Path | Content |
|---|---|
| `raw/` | downloaded parquet files |
| `data/real/`, `data/mix/` | chat-format `train/valid/test*.jsonl` (`{"messages": [...], "meta": {dir, dialect, source}}`) |
| `adapters/<run>/` | LoRA weights (`adapters.safetensors` + checkpoints every 250 steps) |
| `voices/`, `fillers/` | Piper voices (auto-downloaded) and pre-rendered filler WAVs |
| `evals/<name>/`, `bench/` | eval outputs and latency benchmark JSON |

Keys for the 70B (only for `--api` evals and the `apertus` bench) come from environment variables or the team `.env` at the repo root (`INFOMANIAK_API_KEY`, `INFOMANIAK_PRODUCT_ID`; override the file with `APERTUS_ENV_FILE=/path/.env`). Never commit them.

## Common tasks

```bash
PY=~/apertus-data/.venv/bin/python

# Train (main run: 1.5B on real + synthetic data, ~2 h on an idle M4)
bash translation/scripts/train.sh lora-1.5b-mix

# Evaluate an adapter: real test set, human-reference sets, held-out synthetic sets (both directions)
$PY translation/eval/run_eval.py --model swiss-ai/Apertus-v1.1-1.5B-Instruct-MLX-INT4 \
    --adapter ~/apertus-data/adapters/1.5b-mix --name 1.5b-mix-real
$PY translation/eval/run_eval.py --model swiss-ai/Apertus-v1.1-1.5B-Instruct-MLX-INT4 \
    --adapter ~/apertus-data/adapters/1.5b-mix --test ~/apertus-data/data/real/test_human.jsonl --name 1.5b-mix-human
$PY translation/eval/run_eval.py --model swiss-ai/Apertus-v1.1-1.5B-Instruct-MLX-INT4 \
    --adapter ~/apertus-data/adapters/1.5b-mix --test ~/apertus-data/data/mix/test_synth.jsonl --name 1.5b-mix-synth
$PY translation/eval/run_eval.py --model swiss-ai/Apertus-v1.1-1.5B-Instruct-MLX-INT4 \
    --adapter ~/apertus-data/adapters/1.5b-mix --test ~/apertus-data/data/mix/test_synth_gsw2de.jsonl --name 1.5b-mix-synth-rev
$PY translation/eval/make_table.py                      # comparison table of all runs

# Try a translation by hand (the runtime package lives in translation/runtime)
PYTHONPATH=translation/runtime $PY -c "
from dialect_voice.translator import Translator
t = Translator('swiss-ai/Apertus-v1.1-1.5B-Instruct-MLX-INT4')   # adapter_path=None: ~/apertus-data/adapters/1.5b-mix if it exists, else base model + warning
print(t.translate('Ihre Franchise beträgt 300 Franken.', 'be'))"

# Tests + latency benchmark
(cd translation/runtime && $PY -m pytest -q tests)
(cd translation/runtime && $PY -m dialect_voice.bench mock --dialect be --runs 3)
```

Each eval reports raw scores and "guarded" scores (after the runtime number guard), plus numbers kept
and numbers inserted.

## Using it from the voicebot

See [`runtime/README.md`](runtime/README.md#using-it-from-the-voicebot). In short: create one `Translator` and one `DialectTTS` at startup, play `load_filler(d, "mhm")` at end of speech, then `SpeakJob(llm_token_iter, d, on_audio, translator=tr, tts=tts)`; `job.cancel()` on barge-in. The Standard German text stays the authoritative on-screen answer; sentences that explain a bill calculation should come from reviewed templates (`translate=False`).

## Data and licences (for the technical report, rule 6)

| Item | Role | Licence |
|---|---|---|
| Apertus v1.1 1.5B / 4B Instruct (MLX INT4) | translator base (supporting task) | Apache-2.0 |
| Apertus v1.5 70B | core answer (Standard German); optional eval baseline | Apache-2.0 |
| `absolak/swiss-german-wiki-pairs` | training (German side machine-generated, never used as reference) | CC BY-SA 4.0 → adapter inherits share-alike |
| `i4ds/swiss-german-city-sentences_val` | training + test | not stated, confirm |
| `statworx/swiss-dialects` (ArchiMob) | dialect-ID classifier only | CC BY-NC 4.0 |
| Synthetic pairs in `data_gen/out/` | training + held-out test | generated with DeepSeek at dev time (rule 2), disclose |
| Piper SwissDial voices `d41k4n/piper-swissdial` | TTS | **CC BY-NC 4.0, non-commercial** |
| ETH SwissDial v1.1 | requested, not yet used | CC BY-NC 4.0 |

## Known gaps / where help is welcome

1. **Native review.** Profiles, filler phrases and the per-dialect pronunciation map (`runtime/dialect_voice/guard.py: DIALECT_TTS`) are written by non-natives. A 10-minute check per dialect by someone from BE, BS, VS, LU (the official CSS clip dialects) is the highest-value help.
2. **Synthetic data is uniform.** ~25 % of sentences come from number templates, so wording repeats.
3. **Dialect-ID is weak for LU and GR** (few real examples), so its score on those dialects is only indicative.
4. **SwissDial** (the Piper voices' own spelling) would be the best training data; access is requested via ETH's form.
