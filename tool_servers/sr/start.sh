#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PYTHONPATH="${ROOT}/..:${ROOT}:${PYTHONPATH:-}"

exec "${PYTHON_BIN:-python3}" -m sr_server.server \
  --host "${HOST:-0.0.0.0}" \
  --port "${PORT:-9049}" \
  --device "${DEVICE:-cuda}" \
  --dtype "${DTYPE:-fp16}" \
  --max-concurrency "${MAX_CONCURRENCY:-1}" \
  --log-jsonl "${LOG_JSONL:-${ROOT}/logs/sr_server.jsonl}" \
  "$@"
