#!/usr/bin/env bash
# Merge a LoRA adapter into a standalone checkpoint for serving.
set -euo pipefail
ADAPTER=${1:?usage: merge_lora.sh <adapter_dir> <merged_dir>}
MERGED=${2:?usage: merge_lora.sh <adapter_dir> <merged_dir>}
"${SWIFT_BIN:-swift}" export --adapters "$ADAPTER" --merge_lora true --output_dir "$MERGED"
