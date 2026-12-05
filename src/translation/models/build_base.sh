#!/usr/bin/env bash
# Builds the dialect translator's base model, apertus-v1.5-8b-text-q8_0.gguf (8.6 GB), into CSS_MODELS_DIR,
# the way it was built for training and serving: the public swiss-ai/Apertus-v1.5-8B at revision 1519de0,
# repacked to its text-only decoder (repack_text.py), converted to GGUF Q8_0 with llama.cpp b12845.
# The LoRA itself is fetched by `python -m dialect_voice.models fetch` from the GitHub release.
#
# Needs: Python 3.11+, git, about 45 GB of free disk while it runs, and a Hugging Face login that has accepted
# the model's terms on https://huggingface.co/swiss-ai/Apertus-v1.5-8B (`hf auth login` or HF_TOKEN).
# No GPU. Takes about 20 to 40 minutes, most of it the 16 GB download.
#
#   bash src/translation/models/build_base.sh
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=${CSS_MODELS_DIR:-$HOME/.cache/css-voicebot/models}
WORK=${BUILD_DIR:-$OUT/build-base}
REV=1519de0ae7f3d114879291810a58259966f64c99
LLAMA_TAG=${LLAMA_TAG:-b12845}
NAME=apertus-v1.5-8b-text-q8_0.gguf
mkdir -p "$OUT" "$WORK"
[ -f "$OUT/$NAME" ] && { echo "$OUT/$NAME is there already"; exit 0; }

"${PYTHON:-python3}" -m venv "$WORK/venv"
PY="$WORK/venv/bin/python"; [ -x "$PY" ] || PY="$WORK/venv/Scripts/python.exe"
[ -d "$WORK/llama.cpp" ] || git clone -q --depth 1 --branch "$LLAMA_TAG" https://github.com/ggml-org/llama.cpp "$WORK/llama.cpp"
"$PY" -m pip install -q --upgrade pip
"$PY" -m pip install -q torch --index-url https://download.pytorch.org/whl/cpu
"$PY" -m pip install -q "$WORK/llama.cpp/gguf-py" sentencepiece safetensors "transformers==5.24.1" "huggingface_hub>=0.30"

echo "== download swiss-ai/Apertus-v1.5-8B@${REV:0:7}"
"$PY" - "$WORK/src" "$REV" <<'PY'
import sys
from huggingface_hub import snapshot_download
snapshot_download("swiss-ai/Apertus-v1.5-8B", revision=sys.argv[2], local_dir=sys.argv[1],
                  allow_patterns=["*.safetensors", "*.json", "*.jinja"])
PY
echo "== text-only repack"
"$PY" "$HERE/repack_text.py" --source "$WORK/src" --dest "$WORK/apertus-8b-text"
rm -rf "$WORK/src"
echo "== GGUF Q8_0"
"$PY" "$WORK/llama.cpp/convert_hf_to_gguf.py" "$WORK/apertus-8b-text" --outtype q8_0 --outfile "$WORK/$NAME"
mv "$WORK/$NAME" "$OUT/$NAME"
rm -rf "$WORK"
echo "done: $OUT/$NAME"
echo "The original build had sha256 5080780d520d2e2595b0955fa5b1ffaa227cd63a2652d9cb1da00ff3e739d147; a different one"
echo "(for example from another llama.cpp version) works too. Next: python -m dialect_voice.models fetch (the LoRA)."
