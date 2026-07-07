#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
echo "[init_fastapi_venv] 已迁移到 init_venv.sh，正在转发执行..."
exec "$SCRIPT_DIR/init_venv.sh" "$@"

