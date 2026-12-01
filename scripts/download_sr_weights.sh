#!/usr/bin/env bash
# Fetch the flat x2/x4/x8 state dictionaries expected by the SR runtime.
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
dest=${1:-${SR_MODEL_DIR:-${REALESRGAN_DIR:-"$repo_root/weights/RealESRGAN"}}}
base_url=${SR_WEIGHTS_BASE_URL:-https://huggingface.co/ai-forever/Real-ESRGAN/resolve/8110204ebf8d25c031b66c26c2d1098aa831157e}
mkdir -p "$dest"
for scale in 2 4 8; do
  name="RealESRGAN_x${scale}.pth"
  if [[ -e "$dest/$name" ]]; then
    echo "Keeping $dest/$name"
    continue
  fi
  pending=$(mktemp "$dest/.$name.XXXXXX")
  trap 'rm -f "$pending"' EXIT
  curl -fL "${base_url%/}/$name" -o "$pending"
  mv -n "$pending" "$dest/$name"
  rm -f "$pending"
  trap - EXIT
done
echo "Weights directory: $dest"
