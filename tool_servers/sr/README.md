# Super-resolution service

**English** · [简体中文](README.zh-CN.md)

Set `SR_MODEL_DIR` to a directory containing `RealESRGAN_x2.pth`, `RealESRGAN_x4.pth`, and `RealESRGAN_x8.pth`. You can point directly at your existing weights or fetch the three files with the [weight download script](../../scripts/README.md). Run from the repository root.

```bash
export SR_MODEL_DIR="/path/to/SR weights"
bash tool_servers/sr/start.sh --device cuda --dtype fp16 --port 9049
```

| CLI flag | Environment setting | Default and purpose |
|---|---|---|
| `--model-dir` | `SR_MODEL_DIR`, then `REALESRGAN_DIR` | `weights/RealESRGAN` under the repository root |
| `--host`, `--port` | `HOST`, `PORT` | `0.0.0.0`, `9049` for the HTTP listener |
| `--device`, `--dtype` | `DEVICE`, `DTYPE` | `cuda`, `fp16`. For CPU, use `--device cpu --dtype fp32` |
| `--log-jsonl` | `LOG_JSONL` | `tool_servers/sr/logs/sr_server.jsonl` under the repository root |
| `--max-concurrency` | `MAX_CONCURRENCY` | `1` active request |
| `--max-input-side` | — | `1024` pixels on the longest input side |
| `--max-queue-size` | — | `256`, reported by `/config`. Worker slots and each request's `queue_timeout_s` govern waiting |
| `--eager-load` | — | Load all three networks at startup. By default the first `realesrgan` request loads them |

For `start.sh`, explicit flags take precedence over environment settings. Set `PYTHON_BIN` to the interpreter for the SR environment if needed. Relative paths supplied from outside the launcher resolve against the caller's working directory.

Clients POST to `/v1/sr/upscale` with an image data URL and scale 2, 4, or 8. The ZoomLynx protocol supplies `method=realesrgan`. The HTTP API defaults to `lanczos` when the caller omits the method. Inspect `/health` for load status and `/config` for resolved paths, concurrency and input size.

## Smoke test

The smoke client sends a crop to the server using the API's default Lanczos method. It writes the raw and resized PNGs and checks the returned dimensions. Supply your own image and the service base URL.

```bash
python tool_servers/sr/smoke.py --image "$IMAGE" --url http://127.0.0.1:9049 \
  --crop 0,0,64,48 --scale 2 --out-dir outputs/sr-smoke
```

`--crop` uses source-image pixels in xyxy order and defaults to a centered 160 × 120 crop. The default output directory is `tool_servers/sr/smoke_out`. To connect the [demo](../../inference/README.md) or [evaluation runner](../../eval/README.md), pass the full URL including `/v1/sr/upscale` as `--sr-url`.
