#!/usr/bin/env bash
# Serve a ZoomLynx checkpoint (or LoRA adapter) with vLLM on CUDA.
set -euo pipefail

MODEL=${MODEL:-Qwen/Qwen3-VL-4B-Instruct}
ADAPTER=${ADAPTER:-}
PORT=${PORT:-8000}
TP=${TP:-1}
MAX_LEN=${MAX_LEN:-49152}
MAX_NUM_SEQS=${MAX_NUM_SEQS:-64}
GPU_MEM=${GPU_MEM:-0.90}
MAX_IMAGES=${MAX_IMAGES:-40}
SERVED_NAME=${SERVED_NAME:-zoomlynx}
export CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0}

LORA_ARGS=()
if [[ -n "$ADAPTER" ]]; then
  LORA_ARGS=(--enable-lora --max-lora-rank "${MAX_LORA_RANK:-16}" --lora-modules "${SERVED_NAME}=${ADAPTER}")
fi

exec vllm serve "$MODEL" \
  --served-model-name "$SERVED_NAME" \
  --port "$PORT" \
  --tensor-parallel-size "$TP" \
  --dtype bfloat16 \
  --gpu-memory-utilization "$GPU_MEM" \
  --max-model-len "$MAX_LEN" \
  --max-num-seqs "$MAX_NUM_SEQS" \
  --limit-mm-per-prompt "{\"image\": ${MAX_IMAGES}}" \
  --trust-remote-code \
  "${LORA_ARGS[@]}" \
  --enable-auto-tool-choice \
  --tool-call-parser hermes
