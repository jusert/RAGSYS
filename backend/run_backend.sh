#!/usr/bin/env bash
set -euo pipefail

BACKEND_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT_DIR="$(cd "$BACKEND_DIR/.." && pwd)"
LOG_DIR="$BACKEND_DIR/logs"

mkdir -p "$LOG_DIR"

cd "$BACKEND_DIR"
export PYTHONPATH="$BACKEND_DIR"

STARTED_PIDS=()

is_port_open() {
  local host="$1"
  local port="$2"
  (echo >"/dev/tcp/${host}/${port}") >/dev/null 2>&1
}

wait_for_port() {
  local name="$1"
  local host="$2"
  local port="$3"
  local seconds="${4:-180}"

  for _ in $(seq 1 "$seconds"); do
    if is_port_open "$host" "$port"; then
      echo "[run_backend] ${name} is ready at ${host}:${port}"
      return 0
    fi
    sleep 1
  done

  echo "[run_backend] ERROR: ${name} did not become ready at ${host}:${port}" >&2
  return 1
}

start_service_if_needed() {
  local name="$1"
  local port="$2"
  local script="$3"
  local log_file="$4"

  if is_port_open "127.0.0.1" "$port"; then
    echo "[run_backend] ${name} already running on 127.0.0.1:${port}"
    return 0
  fi

  echo "[run_backend] starting ${name}; log: ${log_file}"
  (
    cd "$ROOT_DIR"
    exec "$script"
  ) >"$log_file" 2>&1 &
  STARTED_PIDS+=("$!")
  wait_for_port "$name" "127.0.0.1" "$port" "${RAGSYS_MODEL_START_TIMEOUT:-240}"
}

cleanup() {
  if [ "${#STARTED_PIDS[@]}" -gt 0 ]; then
    echo "[run_backend] stopping managed model services..."
    for pid in "${STARTED_PIDS[@]}"; do
      if kill -0 "$pid" >/dev/null 2>&1; then
        kill "$pid" >/dev/null 2>&1 || true
      fi
    done
  fi
}

trap cleanup EXIT INT TERM

if [ "${RAGSYS_AUTO_START_MODELS:-1}" = "1" ]; then
  start_service_if_needed "llm" "${RAGSYS_LLM_PORT:-8081}" "$ROOT_DIR/backend/run_llm.sh" "$LOG_DIR/llm.log"
  start_service_if_needed "embedding" "${RAGSYS_EMBED_PORT:-8082}" "$ROOT_DIR/backend/run_embed.sh" "$LOG_DIR/embed.log"
else
  echo "[run_backend] RAGSYS_AUTO_START_MODELS=0, skipping model auto-start"
fi

UVICORN_ARGS=()
if [ "${RAGSYS_BACKEND_RELOAD:-1}" = "1" ]; then
  UVICORN_ARGS+=(--reload)
fi

"${PYTHON:-python3}" -m uvicorn app.main:app \
  --host "${HOST:-0.0.0.0}" \
  --port "${PORT:-8000}" \
  "${UVICORN_ARGS[@]}"
