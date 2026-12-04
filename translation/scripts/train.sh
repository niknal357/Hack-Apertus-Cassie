#!/usr/bin/env bash
# Train a LoRA adapter with mlx-lm. Config files live in translation/configs/.
#
#   bash translation/scripts/train.sh lora-1.5b-mix      # -> ~/apertus-data/adapters/1.5b-mix
#
# Paths inside the configs (data/..., adapters/...) are relative to ~/apertus-data, so we cd there.
# Checkpoints are saved every 250 steps (NNNNNNN_adapters.safetensors); the latest is adapters.safetensors.
# On a 16 GB M4: 1.5B ~0.5 it/s, 4B ~0.2 it/s at batch 4 when nothing else uses the GPU.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
DATA="${APERTUS_DATA:-$HOME/apertus-data}"
cd "$DATA"
"$DATA/.venv/bin/python" -m mlx_lm lora -c "$REPO/translation/configs/$1.yaml" 2>&1 | tee "$DATA/logs-$1.txt"
