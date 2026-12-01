# Training and evaluation workflow

**English** · [简体中文](REPRODUCTION.zh-CN.md)

Run the commands from the repository root. Supply your paths as shell variables. Use an absolute directory for `WORK` so that checkpoints and prepared records can be reused from another shell.

## Environment

Install the dependencies appropriate to your CUDA environment from [requirements.txt](../requirements.txt). Install a FlashAttention-2 build compatible with your PyTorch and CUDA versions before training (for a source build, `python -m pip install flash-attn --no-build-isolation`). The H800 version list and environment checker are documented separately. [H800 environment](H800_NOTES.md) · [Environment checker](../scripts/README.md)

## Prepare records

Set `SFT_SOURCE` and `PAIR_SOURCE` to your input JSONL files, and `IMAGE_ROOT` to the directory containing their images. The prepared records resolve relative image names against this directory. [Schemas and validation](../data/README.md)

```bash
python data/prepare_sft.py --input "$SFT_SOURCE" --image-root "$IMAGE_ROOT" \
  --output "$WORK/sft.jsonl"
python data/prepare_dpo.py --input "$PAIR_SOURCE" --image-root "$IMAGE_ROOT" \
  --output "$WORK/dpo.jsonl"
```

## Train and export

Set `BASE_MODEL` to a checkpoint directory or Qwen/Qwen3-VL-4B-Instruct. Run the first command, then set `M2_ADAPTER` to the checkpoint subdirectory you want to merge. These example batch settings use eight GPUs. [Training options](../training/README.md) · [Optional M4 recipe](../training/rl/README.md)

```bash
MODEL="$BASE_MODEL" DATASET="$WORK/sft.jsonl" OUTPUT="$WORK/m2" \
  NPROC=8 BATCH=1 GRAD_ACC=4 bash training/run_sft.sh
bash training/merge_lora.sh "$M2_ADAPTER" "$WORK/m2_merged"
MODEL="$WORK/m2_merged" DATASET="$WORK/dpo.jsonl" OUTPUT="$WORK/m3" \
  NPROC=8 BATCH=1 GRAD_ACC=2 bash training/run_dpo.sh
```

## Serve and evaluate

For M3, set `M3_ADAPTER` to the selected checkpoint directory under `$WORK/m3`. The adapter uses the merged M2 model as its base. Start the SR service in one terminal and vLLM in another.

Merge the selected adapter, then serve the result.

```bash
bash training/merge_lora.sh "$M3_ADAPTER" "$WORK/m3_merged"
MODEL="$WORK/m3_merged" bash inference/serve_vllm.sh
```

Supply the benchmark JSONL as `BENCHMARK`, its image directory as `BENCH_IMAGE_ROOT`, the model API base (e.g. `http://127.0.0.1:8000/v1`) as `MODEL_API`, and the full SR route (e.g. `http://127.0.0.1:9049/v1/sr/upscale`) as `SR_ENDPOINT`. If the vLLM served name is different from `zoomlynx`, also supply `--model`. [SR service](../tool_servers/sr/README.md) · [Inference](../inference/README.md) · [Benchmark schema](../data/benchmarks/README.md) · [Evaluation](EVAL.md)

```bash
python eval/run_agent_eval.py --benchmark "$BENCHMARK" --image-root "$BENCH_IMAGE_ROOT" \
  --base-url "$MODEL_API" --sr-url "$SR_ENDPOINT" --output-dir "$WORK/eval" --workers 8
python eval/summarize.py --rollout "$WORK/eval/rollout.jsonl" --benchmark "$BENCHMARK"
```

## Verify argument forwarding locally

From the repository root, run the command below with Pillow, requests, NumPy, PyTorch, FastAPI, Pydantic 2 and hydra-core installed. The tests use temporary files, generated images and local service doubles.

```bash
python -B -m unittest discover -s tests -v
```
