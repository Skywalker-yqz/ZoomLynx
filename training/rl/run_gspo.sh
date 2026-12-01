#!/usr/bin/env bash
# M4: GSPO fine-tuning with VERL. Requires a working VERL installation.
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
CONFIG=${CONFIG:-"$script_dir/gspo_config.yaml"}
config_dir="$(cd -- "$(dirname -- "$CONFIG")" && pwd)"
NNODES=${NNODES:-1}
NPROC=${NPROC:-8}

export CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0,1,2,3,4,5,6,7}
export TOKENIZERS_PARALLELISM=false

output_args=()
if [[ -n "${OUTPUT:-}" ]]; then
  export OUTPUT
  output_args=('++trainer.default_local_dir=${oc.env:OUTPUT}')
fi

"${PYTHON_BIN:-python3}" -m verl.trainer.main_ppo \
  --config-path "$config_dir" \
  --config-name "$(basename "$CONFIG" .yaml)" \
  trainer.nnodes="$NNODES" \
  trainer.n_gpus_per_node="$NPROC" \
  "${output_args[@]}" "$@"
