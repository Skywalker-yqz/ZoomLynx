# 训练与评测流程

[English](REPRODUCTION.md) · **简体中文**

以下命令从仓库根目录运行。通过 shell 变量传入实际路径。将 `WORK` 设为绝对目录，便于从其他终端复用处理后的数据和检查点。

## 环境

按当前 CUDA 环境安装 [requirements.txt](../requirements.txt) 中所需的依赖。训练前还需安装与当前 PyTorch 和 CUDA 兼容的 FlashAttention-2；从源码构建可用 `python -m pip install flash-attn --no-build-isolation`。H800 版本记录和环境检查命令见对应指南。[H800 环境](H800_NOTES.zh-CN.md) · [环境检查](../scripts/README.zh-CN.md)

## 准备数据

将 `SFT_SOURCE`、`PAIR_SOURCE` 设为输入 JSONL 文件路径，`IMAGE_ROOT` 设为图片目录。处理后的记录会将相对图片名解析到该目录。[数据格式与校验](../data/README.zh-CN.md)

```bash
python data/prepare_sft.py --input "$SFT_SOURCE" --image-root "$IMAGE_ROOT" \
  --output "$WORK/sft.jsonl"
python data/prepare_dpo.py --input "$PAIR_SOURCE" --image-root "$IMAGE_ROOT" \
  --output "$WORK/dpo.jsonl"
```

## 训练与导出

将 `BASE_MODEL` 设为本地检查点目录或 Qwen/Qwen3-VL-4B-Instruct。先执行第一条命令，再将 `M2_ADAPTER` 设为要合并的检查点子目录。示例的批量设置适用于八卡。[训练参数](../training/README.zh-CN.md) · [可选 M4 配方](../training/rl/README.zh-CN.md)

```bash
MODEL="$BASE_MODEL" DATASET="$WORK/sft.jsonl" OUTPUT="$WORK/m2" \
  NPROC=8 BATCH=1 GRAD_ACC=4 bash training/run_sft.sh
bash training/merge_lora.sh "$M2_ADAPTER" "$WORK/m2_merged"
MODEL="$WORK/m2_merged" DATASET="$WORK/dpo.jsonl" OUTPUT="$WORK/m3" \
  NPROC=8 BATCH=1 GRAD_ACC=2 bash training/run_dpo.sh
```

## 部署与评测

评测 M3 时，将 `M3_ADAPTER` 设为 `$WORK/m3` 下要评测的检查点子目录。该适配器的基座是已合并的 M2。分别在两个终端启动超分服务和 vLLM。

先合并选中的适配器，再部署合并后的模型。

```bash
bash training/merge_lora.sh "$M3_ADAPTER" "$WORK/m3_merged"
MODEL="$WORK/m3_merged" bash inference/serve_vllm.sh
```

用 `BENCHMARK` 指定评测 JSONL，`BENCH_IMAGE_ROOT` 指定其图片目录，`MODEL_API` 指定模型 API 前缀（如 `http://127.0.0.1:8000/v1`），`SR_ENDPOINT` 指定完整超分接口（如 `http://127.0.0.1:9049/v1/sr/upscale`）。如 vLLM 服务模型名与 `zoomlynx` 不同，另传 `--model`。[超分服务](../tool_servers/sr/README.zh-CN.md) · [推理](../inference/README.zh-CN.md) · [评测数据格式](../data/benchmarks/README.zh-CN.md) · [评测](EVAL.zh-CN.md)

```bash
python eval/run_agent_eval.py --benchmark "$BENCHMARK" --image-root "$BENCH_IMAGE_ROOT" \
  --base-url "$MODEL_API" --sr-url "$SR_ENDPOINT" --output-dir "$WORK/eval" --workers 8
python eval/summarize.py --rollout "$WORK/eval/rollout.jsonl" --benchmark "$BENCHMARK"
```

## 在本地验证参数传递

安装 Pillow、requests、NumPy、PyTorch、FastAPI、Pydantic 2 和 hydra-core 后，从仓库根目录运行以下命令。测试使用临时文件、合成图片和本地服务替身。

```bash
python -B -m unittest discover -s tests -v
```
