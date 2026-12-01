# Inference

**English** · [简体中文](README.zh-CN.md)

Run these commands from the repository root. Start the [SR service](../tool_servers/sr/README.md) for small crops, then start the model server in a second terminal.

```bash
MODEL=Qwen/Qwen3-VL-4B-Instruct PORT=8000 bash inference/serve_vllm.sh
```

For a local checkpoint, set `MODEL` to its directory. For LoRA, set `MODEL` to the matching base and `ADAPTER` to the adapter directory. If you change `SERVED_NAME`, pass the same value to the demo or evaluation client with `--model`.

```bash
MODEL="$BASE_MODEL" ADAPTER="$ADAPTER_DIR" SERVED_NAME=zoomlynx \
  bash inference/serve_vllm.sh
```

| Launcher variable | Default | vLLM setting |
|---|---|---|
| `MODEL` / `ADAPTER` | `Qwen/Qwen3-VL-4B-Instruct` / unset | Model path or Hub ID / optional LoRA path |
| `SERVED_NAME` / `PORT` | `zoomlynx` / `8000` | API model name / HTTP port |
| `MAX_LORA_RANK` | `16` | LoRA rank limit when an adapter is supplied |
| `CUDA_VISIBLE_DEVICES` / `TP` | `0` / `1` | Visible GPUs / tensor parallel size |
| `MAX_LEN` / `MAX_NUM_SEQS` | `49152` / `64` | Maximum context length / concurrent sequences |
| `GPU_MEM` / `MAX_IMAGES` | `0.90` / `40` | GPU memory utilization / images per prompt |

The launcher enables automatic tool selection and the Hermes parser so the API returns structured tool calls.

## Run a single image

Set `IMAGE` to a local file. The demo saves cropped images and, on a terminal response, writes `trace.json` under `--output-dir`.

```bash
python inference/run_demo.py --image "$IMAGE" --question "What is written on the sign?" \
  --output-dir outputs/demo --base-url http://127.0.0.1:8000/v1 --model zoomlynx
```

`--base-url` includes the model API prefix. `--protocol` selects a directory containing `protocol.json` and its prompt. The demo uses that protocol's SR endpoint unless you pass the full endpoint URL with `--sr-url`. The shipped protocol uses `http://127.0.0.1:9049/v1/sr/upscale`. Use `--max-turns` (default 8) for the limit on model rounds and `--max-new-tokens` (default 1024) for the output budget per round. For JSONL input, see [batch evaluation](../eval/README.md).

## Call the crop executor directly

```bash
python inference/zoom_sr_executor.py --image "$IMAGE" --output-dir outputs/crop \
  --arguments '{"image_idx":0,"bbox_2d":[200,200,700,700]}'
```

The executor accepts a **JSON file** for `--protocol` and a full endpoint for `--sr-url`. It defaults to the [released protocol](../protocols/zoom_sr_v1_2_2_natural_causal_tool_turn/protocol.json). `bbox_2d` uses integer xyxy coordinates from 0 to 1000 relative to `image_idx`. The policy allows three calls per episode. An invalid call uses one call. Each valid crop joins the visible-image registry with its parent and original-image coordinates. For small crops the executor also requests super-resolution and returns the enhanced crop when available.
