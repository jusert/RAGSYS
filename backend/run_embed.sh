#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
exec ./llama.cpp/build/bin/llama-server \
  -m ./models/bge-small-q8-zh-v1.5.gguf \
  --embedding \
  --pooling cls \
  --host 127.0.0.1 \
  --port 8082 \
  -c 512 \
  --threads "$(nproc)" \
  --no-webui

