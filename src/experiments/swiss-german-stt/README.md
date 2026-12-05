# Swiss German speech-to-text benchmark

Run on 4 December 2026 on an RTX 5070 Ti. 13 open-weights models listen to Swiss German and write Standard German. The full tables are in `results.txt`.

## Results

Word error rate on the 203 public dialect clips, lower is better, with the 95% range:

| Model | Error rate |
|---|---|
| `cohere-swissgerman-flurin17` (non-commercial licence) | 20.3% (17.5 to 23.2) |
| `gcoli-swissgerman-mit` | 22.5% (19.7 to 25.7) |
| `flix-swissgerman` (the app's speech-to-text) | 22.7% (19.3 to 26.7) |
| `whisper-large-v3` | 24.5% (21.7 to 27.4) |
| `voxtral-mini-3b` | 26.5% (23.4 to 29.7) |
| `whisper-large-v3-turbo` | 27.6% (24.5 to 30.9) |
| The other five non-Apertus models | 33% to 57% |
| Apertus 1.5 8B / 70B | 69.2% / 71.9% |

- The ranges of the first four overlap, so their order is not certain.
- Apertus cannot replace a speech-to-text model for Swiss German. On Standard German it gets 15.5% (8B) and 15.8% (70B) with its best prompt, Whisper large-v3 2.7%.

## Score again (no audio or GPU needed)

```bash
uv run --no-project --with jiwer --with sacrebleu --with num2words --with numpy python score.py css public public_dev control_fleurs_de
```

## Files

| File | What it is |
|---|---|
| `manifests/` | Clip lists with reference text: `public` (203 clips), `public_dev` (20, only for choosing settings), `css` (8), `control_fleurs_de` (40, Standard German control) |
| `out/<set>/<model>.jsonl` | What each model wrote, unedited. For Apertus, `run_apertus.py` strips labels and quotes by one fixed rule |
| `score.py` | Word error rate with 95% range, plus other measures |
| `run_apertus.py` | Apertus 1.5 through the gateway, key from `LLM_API_KEY`. Settings used: 8B `en-24k-af`, 70B `en-16k-af` |
| `run_local.py` | Used for the Voxtral models |
| `run_others.py` | Used for all other local models |
| `make_*.py` | Build the clip lists and WAV files from the original downloads |

## Run the models again

The audio is not included. The manifests expect it in `audio/<set>/`; the `make_*.py` scripts write their own paths into new manifests.

- `public`, `public_dev`: All Swiss German Dialects Test Set, FHNW i4ds, MIT: <https://www.cs.technik.fhnw.ch/i4ds-datasets>
- `css`: <https://github.com/HackApertus/basel-css>
- `control_fleurs_de`: Google FLEURS, CC BY 4.0: <https://huggingface.co/datasets/google/fleurs>

Local models ran with torch 2.11.0+cu128, transformers 5.26.0, accelerate 1.16.0, faster-whisper 1.2.1, ctranslate2 4.9.1 and mistral-common 1.13.1. The scripts load Whisper models from the Hugging Face cache only, so download them first.

## Limits

- Correct rewording counts as an error.
- In the public set, people read a Standard German sentence and said it in dialect. It is not phone conversation.
- `css` has only 8 clips.
- The seconds per clip are rough, because other jobs were using the GPU.
- The run was stopped before the last extras: a Swiss German prompt for Gemma, and the Standard German control for Voxtral, Parakeet, Qwen and Gemma. `run_others.py` was still being edited then, so its Gemma part may differ from the code that produced the Gemma results.
