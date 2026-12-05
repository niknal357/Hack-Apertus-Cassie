# GPU training kit: Apertus dialect translator (LoRA on CUDA)

For teammates with an NVIDIA GPU (Linux box or cloud: RunPod, Lambda, Vast, a university cluster). The
team laptop (M4, 16 GB) is too slow to train, but it **runs** the result: you train here, send back a
small adapter, and the Mac converts it for the MLX runtime in one command.

What we train: **one LoRA adapter, both directions, all 8 dialects**, selected by the system prompt
(`Übersetze ins Berndeutsch.` / `Übersetze ins Hochdeutsche.`). Background and decisions:
[`../README.md`](../README.md), [`synthesis.md`](../../../docs/hackathon/ideation/translation/synthesis.md).

**Baselines to beat** (chrF++ macro over dialects, 120-row stratified subset of the real test set):

| System | chrF++ | note |
|---|---|---|
| copy source (floor) | 41.8 | |
| Apertus v1.1 1.5B, 0-shot | 42.2 | mostly echoes German |
| Apertus v1.1 4B, 0-shot | 44.8 | drifts |
| Apertus v1.5 70B, 3-shot | 56.8 | dialect-ID 54 % |

## Files

| File | What |
|---|---|
| `train_lora.py` | LoRA / QLoRA SFT with transformers + PEFT (HF `Trainer`). Loss on the reply only, bf16, no packing, eval loss every 100 steps, best checkpoint kept, adapter + optional merged model. |
| `configs/*.yaml` | `1.5b-mix` (main), `4b-mix`, `1.5b-real` (ablation: real data only), `8b-v15-mix` (optional, untested), `smoke-0.5b-cpu` (3-step test) |
| `chatdata.py` | jsonl chat rows → token ids + labels (shared by train + tests) |
| `eval_gpu.py` | `translation/eval/run_eval.py` with a CUDA backend: identical rows, prompts, metrics |
| `export_mlx.py` | PEFT adapter → mlx-lm adapter (route A) or merge + `mlx_lm.convert` 4 bit (route B) |
| `backtranslate.py` | monolingual dialect text → German with the trained model → extra training pairs |
| `test_prompt_format.py` | proves training prompt == runtime prompt, byte for byte (CPU, tokenizer only) |
| `requirements-gpu.txt`, `requirements-vllm.txt` | pinned deps (training/eval; vLLM in its own venv) |

## 1. Setup (~10 min)

```bash
nvidia-smi                                         # note "CUDA Version" (driver) and the GPU model
sudo apt-get install -y unzip git                  # bare CUDA images often lack unzip (download_data.sh needs it)
git clone <repo> apertus && cd apertus            # branch with translation/ (ask Benaja which one)
uv venv ~/apertus-data/.venv-gpu --python 3.12     # or: python3.12 -m venv ...
uv pip install --python ~/apertus-data/.venv-gpu/bin/python -r src/translation/train_gpu/requirements-gpu.txt
ln -sfn ~/apertus-data/.venv-gpu ~/apertus-data/.venv   # download_data.sh calls ~/apertus-data/.venv/bin/python
source ~/apertus-data/.venv-gpu/bin/activate
python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
hf auth login                                      # needed for upload (step 6) and the gated v1.5 8B
```

If `torch.cuda.is_available()` is False, the driver is older than the CUDA bundled in the PyPI wheel. Reinstall
torch from the PyTorch index for a CUDA version **≤ the "CUDA Version" `nvidia-smi` shows**, e.g. for a 12.4 driver:

```bash
uv pip install --python ~/apertus-data/.venv-gpu/bin/python --reinstall torch --index-url https://download.pytorch.org/whl/cu124
```

(If the pinned `torch==2.15.0` has no build for your CUDA, drop the version pin here; any torch ≥ 2.6 works.
Check https://pytorch.org/get-started/locally/ for the available `cuXYZ` tags.)

**GPU generation.** Ampere or newer (A100, H100, RTX 30xx/40xx/50xx, L4, A10) trains in bf16 + TF32. Older
cards (T4, V100, RTX 20xx) also work: `train_lora.py` detects them and uses fp32 weights + fp16 autocast
(slower, more memory: lower `--batch`, raise `--grad-accum`).

## 2. Data (~3 min)

```bash
bash src/translation/scripts/download_data.sh          # raw -> ~/apertus-data/raw, builds data/real + data/mix
python src/translation/eval/dialect_id.py train        # dialect-ID model for eval -> ~/apertus-data/models/dialect_id.joblib
(cd src/translation/train_gpu && python -m pytest -q test_prompt_format.py)   # 16 passed = prompt format OK
```

Expect (current data, 2026-12-04) `data/mix/train.jsonl` ≈ 45.4k rows (35k synthetic + Wikipedia + city),
`valid` ≈ 1,020, `data/real/test.jsonl` ≈ 460, `data/mix/test_synth.jsonl` ≈ 1,870 (+ the same in
`test_synth_gsw2de.jsonl`). Numbers move if more synthetic data is added to `translation/data_gen/out/`;
`translation/README.md` has the latest count.
Rows look like `{"messages": [system, user, assistant], "meta": {"dir": "de2gsw", "dialect": "be", "source": "synth"}}`.

## 3. Train (1.5B first, then 4B)

```bash
cd src/translation/train_gpu
python train_lora.py --config configs/smoke-0.5b-cpu.yaml --no-cpu --out /tmp/smoke   # 1 min sanity check on GPU
python train_lora.py --config configs/1.5b-mix.yaml           # -> ~/apertus-data/gpu-runs/1.5b-mix/
python train_lora.py --config configs/4b-mix.yaml             # -> ~/apertus-data/gpu-runs/4b-mix/
python train_lora.py --config configs/1.5b-real.yaml          # optional ablation (is synthetic data helping?)
```

Any YAML key can be overridden on the CLI (`--lr 1e-4 --epochs 3 --rank 64 --alpha 128 --out ...`).
Multi-GPU: `torchrun --nproc_per_node 2 train_lora.py --config ...` (effective batch scales with GPU count;
halve `grad_accum` to keep it at 32).

**Recommended hyperparameters** (in the configs): LoRA r 32, alpha 64, dropout 0.05 on
`q,k,v,o,up,down_proj` (Apertus has no `gate_proj`: xIELU MLP), lr 2e-4 (1.5B) / 1.5e-4 (4B) / 1e-4 (8B),
cosine, 3 % warmup, effective batch 32, 2 epochs (~2,840 steps on 45k rows), max_len 384 (p99 of the data is
~180 tokens, max ~310). Rows longer than `max_len` are dropped, never cut (a cut reply would lose its
end-of-turn token); the log warns if more than 1 % are dropped. Watch `eval_loss` in the log (`[eval] step N: eval_loss ...`):
it should fall fast in the first 200 steps and flatten. If it rises again in epoch 2, the best checkpoint
is kept automatically (`load_best_model_at_end`); try `--epochs 1` next time.

Note: these PEFT settings are *not* a 1:1 copy of the MLX configs (`scale: 20` in mlx-lm = alpha/r = 20, a
far larger LoRA scale; standard PEFT practice is alpha/r = 2). Compare runs by eval scores, not settings.

**Expected time** (2 epochs on ~45k rows ≈ 7-8 M tokens; estimates, not measured; the first minutes of a
run tell you the real it/s, and `--epochs 1` halves everything):

| GPU | 1.5B bf16 | 4B bf16 | v1.5 8B |
|---|---|---|---|
| H100 80 GB | ~12-20 min | ~30-45 min | ~1-1.5 h bf16 |
| A100 80/40 GB | ~20-30 min | ~50-75 min | ~1.5-2.5 h bf16 (40 GB: `--grad-ckpt`) |
| RTX 4090 24 GB | ~30-50 min | ~1.5-2 h (batch 8, `--grad-ckpt` if OOM) | ~4-5 h, `--qlora --grad-ckpt --batch 4 --grad-accum 8` |

Each run also prints greedy translations of 16 validation rows (`samples.jsonl`); eyeball them: dialect
spelling, numbers copied, no German echo.

## 4. Evaluate (same metrics as the Mac baselines)

```bash
python eval_gpu.py --model swiss-ai/Apertus-v1.1-1.5B-Instruct --limit 120 --name gpu-1.5b-0shot-check  # ≈ 42 chrF++?
python eval_gpu.py --model swiss-ai/Apertus-v1.1-1.5B-Instruct --adapter ~/apertus-data/gpu-runs/1.5b-mix/adapter \
    --name gpu-1.5b-mix-real                                             # full real test set (~460 rows)
python eval_gpu.py --model swiss-ai/Apertus-v1.1-1.5B-Instruct --adapter ~/apertus-data/gpu-runs/1.5b-mix/adapter \
    --test ~/apertus-data/data/mix/test_synth.jsonl --name gpu-1.5b-mix-synth   # ~1,870 rows; add --limit 400 to save time
python eval_gpu.py --model swiss-ai/Apertus-v1.1-1.5B-Instruct --adapter ~/apertus-data/gpu-runs/1.5b-mix/adapter \
    --limit 120 --name gpu-1.5b-mix-real120                              # same subset as the baselines table
python ../eval/make_table.py                                             # all runs side by side
```

The first line is a sanity check: the 0-shot 1.5B on CUDA should land near the Mac number (42.2); a large gap
means a prompt or decoding mismatch. Report: `macro_chrf++` and worst dialect for `de2gsw`, `dialect_id_acc`,
`numbers_preserved` (from `~/apertus-data/evals/<name>/summary.md`).

## 5. Export to the Mac runtime (MLX)

**Route A (default): send the adapter, the Mac converts it** (no base download, ~60 MB for 1.5B r32):

```bash
# on the Mac
python src/translation/train_gpu/export_mlx.py adapter --adapter ~/Downloads/1.5b-mix-adapter \
    --out ~/apertus-data/adapters/1.5b-gpu
# -> also test-loads it into the official MLX-INT4 base and fails if any tensor did not land
#    (downloads that base once; --verify-base none skips the check)
# use it
Translator("swiss-ai/Apertus-v1.1-1.5B-Instruct-MLX-INT4", adapter_path="~/apertus-data/adapters/1.5b-gpu")
python src/translation/eval/run_eval.py --model swiss-ai/Apertus-v1.1-1.5B-Instruct-MLX-INT4 \
    --adapter ~/apertus-data/adapters/1.5b-gpu --limit 120 --name 1.5b-gpu-mlx-real120
```

The adapter was trained on the bf16 base and is applied to the official INT4 base; the MLX eval above
shows the (normally small) cost. If it is large, use route B.

**Route B: merged + quantised** (`train_lora.py --merge` already wrote `merged/`, or run
`python export_mlx.py merge --adapter <adapter> --out <dir>`). Then, on a machine with mlx-lm (the Mac):

```bash
python src/translation/train_gpu/export_mlx.py mlx --merged ~/Downloads/1.5b-mix-merged \
    --out ~/apertus-data/models/1.5b-gpu-mlx4        # 4 bit/g64, embeddings + head 6 bit = official INT4 scheme
Translator("~/apertus-data/models/1.5b-gpu-mlx4", adapter_path="")   # "" = no adapter; None would add the default one
```

Equivalent plain command: `mlx_lm.convert --hf-path merged -q --q-bits 4 --q-group-size 64 --mlx-path out`
(`--upload-repo user/name` to push; that one quantises the embeddings to 4 bit too). Both `--upload-repo`
variants create a missing repo as public: run `hf repos create user/name --private` first.

## 6. Upload privately and what to send back

```bash
R=<you>/apertus-gsw-1.5b-mix-lora
hf repos create $R --private --exist-ok      # licence: CC BY-SA 4.0 data -> keep private for now
hf upload $R ~/apertus-data/gpu-runs/1.5b-mix/adapter . --private
hf upload $R ~/apertus-data/gpu-runs/1.5b-mix/train_summary.json train_summary.json --private
hf upload $R ~/apertus-data/gpu-runs/1.5b-mix/samples.jsonl samples.jsonl --private
hf upload $R ~/apertus-data/evals/gpu-1.5b-mix-real120 eval/real120 --private
```

(Older `huggingface_hub` CLIs call it `hf repo create`; `--private` on every upload makes sure a repo that
did not exist yet is never created public.) Merged models, if asked for: same pattern, create the private
repo first.

Add Benaja as collaborator (or share a read token via a private channel, never in git). **Send back**, per run:

1. HF repo name of the adapter (`adapter/`: `adapter_model.safetensors`, `adapter_config.json`, tokenizer)
2. `train_summary.json` (config, eval-loss curve, GPU, minutes, versions) and `samples.jsonl`
3. `~/apertus-data/evals/<name>/summary.md` + `summary.json` for real120, full real and synth
4. One line: GPU type, wall time, anything odd (OOM, loss spikes, NaN)

Do **not** send merged models unless asked (3 GB / 8 GB); the adapter is enough for route A.

## 7. Back-translation (more dialect data, optional, after step 3)

Monolingual dialect text (forums, Wikipedia `als`, transcripts, the speech dataset) goes into
`~/apertus-data/data/mono/` as `<dialect>.txt` (one sentence per line, e.g. `be.txt`, `be_forum.txt`) or jsonl
`{"text": ..., "dialect": "be"}`. The trained model translates it to Standard German; we keep the human
dialect side as the *target* and the machine German as the *source* (classic, safe direction):

```bash
python backtranslate.py --model swiss-ai/Apertus-v1.1-4B-Instruct --adapter ~/apertus-data/gpu-runs/4b-mix/adapter \
    --mono ~/apertus-data/data/mono --out ~/apertus-data/data/bt/bt.jsonl --check-src
# filters: 3-60 words, numbers identical, length ratio 0.5-2, output != input, output classified 'de'
mkdir -p ~/apertus-data/data/mix_bt
cat ~/apertus-data/data/mix/train.jsonl ~/apertus-data/data/bt/bt.jsonl | shuf --random-source=<(yes) \
    > ~/apertus-data/data/mix_bt/train.jsonl
cp ~/apertus-data/data/mix/valid.jsonl ~/apertus-data/data/mix_bt/
python train_lora.py --config configs/1.5b-mix.yaml --train ~/apertus-data/data/mix_bt/train.jsonl \
    --out ~/apertus-data/gpu-runs/1.5b-mix-bt
```

Use the best (largest) trained model for back-translation, keep BT ≤ the size of the real+synthetic data
(`--max-per-dialect`), and compare `1.5b-mix-bt` against `1.5b-mix` on the **real** test set; BT only helps
if the mono text is clean dialect. `--engine vllm --model <merged dir>` is much faster for > 50k lines.

## 8. Optional: Apertus v1.5 8B on a GPU server (max quality, demo needs a GPU)

v1.5 8B is gated (accept the licence on `huggingface.co/swiss-ai/Apertus-v1.5-8B`), multimodal
(`apertus1p5`; we train only the text decoder) and too big for per-sentence calls on the Mac. Untested: we had
no access to the weights when writing this.

```bash
APERTUS_TOK=swiss-ai/Apertus-v1.5-8B python -m pytest -q test_prompt_format.py   # template still matches? fix first if not
python train_lora.py --config configs/8b-v15-mix.yaml       # writes adapter/ and merged/
# serve (separate venv, see requirements-vllm.txt)
vllm serve ~/apertus-data/gpu-runs/8b-v15-mix/merged --served-model-name gsw-8b --dtype bfloat16 \
    --max-model-len 2048 --port 8000
# eval through the existing API backend of run_eval.py (paced at ~38 req/min; fine for 120 rows)
INFOMANIAK_API_KEY=dummy python ../eval/run_eval.py --api --base-url http://<host>:8000/v1 --model gsw-8b \
    --limit 120 --name gpu-8b-v15-real120
```

If v1.5 uses a different chat template than v1.1, `test_prompt_format.py` fails at the literal-prompt
check; training is still consistent (each model uses its own template), but the runtime must then call the
server's chat endpoint (which applies the model's template) rather than the MLX `Translator`. vLLM can also
serve the adapter without merging (`--enable-lora --lora-modules gsw=<adapter> --max-lora-rank 32`) if
it supports LoRA on `apertus1p5`; merging is the safer default.

## What was tested where

On the M4, CPU only, with Apertus v1.1 **0.5B** Instruct (2026-12-04):

- `test_prompt_format.py`: 16 passed, in the kit venv and in the Mac runtime venv (there also through mlx-lm's
  real `TokenizerWrapper`). Templates + tokenizers of 0.5B/1.5B/4B HF and MLX-INT4 repos are byte-identical.
- `train_lora.py --config configs/smoke-0.5b-cpu.yaml`: 3 steps on 16 rows, eval loss 3.23 → 3.06, adapter,
  `train_summary.json`, `samples.jsonl`, `--merge`; 90 s, 2.3 GB peak RAM.
- `export_mlx.py adapter`: MLX logits with the converted adapter match PEFT on torch (cosine of the LoRA effect
  1.0000, top-1 agreement 100 %, base models differ by ≤ 0.003).
- `export_mlx.py merge` + `mlx` (official INT4 scheme) → loaded and generated by the runtime `Translator`;
  route A adapter also loaded by `Translator`.
- `eval_gpu.py` (4 rows, CPU) and `backtranslate.py` (4 lines, CPU, HF engine) end to end.

**Not tested**: anything on CUDA (bf16, fused AdamW, QLoRA/bitsandbytes, flash-attn, multi-GPU), real 1.5B/4B
runs and their timings, v1.5 8B (gated), vLLM. Run the GPU smoke test in step 3 first.

Gotcha found while testing: transformers 5 saves `config.json` without top-level `rope_theta`/`rope_scaling`;
mlx-lm needs them. `export_mlx.py merge` (and `train_lora.py --merge`) restores them from the base config.
If you merge another way, copy those keys before `mlx_lm.convert`.
