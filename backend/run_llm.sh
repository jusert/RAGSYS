#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
exec ./llama.cpp/build/bin/llama-server \
  -m ./models/Qwen_Qwen2.5-VL-3B-Instruct-Q4_K_M.gguf \
  --mmproj ./models/mmproj-model-f16.gguf \
  --host 127.0.0.1 \
  --port 8081 \
  -c 8192 \
  --threads "$(nproc)" \
  --no-webui

