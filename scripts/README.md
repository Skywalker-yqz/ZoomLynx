# Environment check and SR weights

**English** · [简体中文](README.zh-CN.md)

From the repository root, run `python scripts/check_env.py` to print package versions and CUDA device information. The check expects PyTorch with CUDA, vLLM, and ms-swift and exits with status 1 if one of those checks fails.

## Download optional weights

```bash
export SR_MODEL_DIR="/path/to/SR weights"
bash scripts/download_sr_weights.sh "$SR_MODEL_DIR"
bash tool_servers/sr/start.sh --model-dir "$SR_MODEL_DIR"
```

Use the weight directory from your original run for reproducibility. The downloader fills missing files and preserves existing files. It fetches the x2, x4 and x8 flat RRDBNet state dictionaries provided by ai-forever. The service expects these exact names: `RealESRGAN_x2.pth`, `RealESRGAN_x4.pth`, and `RealESRGAN_x8.pth`. The loader reads all three when it initializes. [Pinned upstream weights](https://huggingface.co/ai-forever/Real-ESRGAN/tree/8110204ebf8d25c031b66c26c2d1098aa831157e) · [Service options](../tool_servers/sr/README.md)

The first positional argument selects the destination. When omitted, the script reads `SR_MODEL_DIR`, then `REALESRGAN_DIR`, then uses `weights/RealESRGAN` under the repository root, matching the server. To download from a mirror, set `SR_WEIGHTS_BASE_URL` to the directory URL containing all three named files.
