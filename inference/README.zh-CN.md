# 推理

[English](README.md) · **简体中文**

以下命令从仓库根目录运行。先启动[超分辨率服务](../tool_servers/sr/README.zh-CN.md)处理小裁剪，再打开第二个终端启动模型服务。

```bash
MODEL=Qwen/Qwen3-VL-4B-Instruct PORT=8000 bash inference/serve_vllm.sh
```

使用本地完整模型时，`MODEL` 指向模型目录。使用 LoRA 时，`MODEL` 指向匹配的基座模型，`ADAPTER` 指向适配器目录。如果修改 `SERVED_NAME`，请在演示或评测客户端通过 `--model` 显式传入同一个名称。

```bash
MODEL="$BASE_MODEL" ADAPTER="$ADAPTER_DIR" SERVED_NAME=zoomlynx \
  bash inference/serve_vllm.sh
```

| 启动变量 | 默认值 | vLLM 配置 |
|---|---|---|
| `MODEL` / `ADAPTER` | `Qwen/Qwen3-VL-4B-Instruct` / 未设置 | 模型目录或 Hub ID / 可选 LoRA 目录 |
| `SERVED_NAME` / `PORT` | `zoomlynx` / `8000` | API 模型名 / HTTP 端口 |
| `MAX_LORA_RANK` | `16` | 使用适配器时允许的最大 LoRA 秩 |
| `CUDA_VISIBLE_DEVICES` / `TP` | `0` / `1` | 可见 GPU / 张量并行度 |
| `MAX_LEN` / `MAX_NUM_SEQS` | `49152` / `64` | 上下文长度上限 / 最大并发序列数 |
| `GPU_MEM` / `MAX_IMAGES` | `0.90` / `40` | GPU 显存利用率 / 每条提示的图像数上限 |

启动脚本启用自动工具选择和 Hermes 解析器，使 API 返回结构化工具调用。

## 单图推理

将 `IMAGE` 设为本地文件。示例会在 `--output-dir` 下保存裁剪图，并在收到终止响应后写入 `trace.json`。

```bash
python inference/run_demo.py --image "$IMAGE" --question "标牌上写着什么？" \
  --output-dir outputs/demo --base-url http://127.0.0.1:8000/v1 --model zoomlynx
```

`--base-url` 包括模型 API 前缀。`--protocol` 指向含 `protocol.json` 及对应提示词的目录。超分辨率服务默认读取所选协议的端点，也可通过 `--sr-url` 传入完整 URL。仓库协议的默认值为 `http://127.0.0.1:9049/v1/sr/upscale`。`--max-turns` 控制最大模型轮数（默认 8），`--max-new-tokens` 控制每轮输出 token 数上限（默认 1024）。JSONL 批处理见[批量评测](../eval/README.zh-CN.md)。

## 单独调用裁剪执行器

```bash
python inference/zoom_sr_executor.py --image "$IMAGE" --output-dir outputs/crop \
  --arguments '{"image_idx":0,"bbox_2d":[200,200,700,700]}'
```

执行器的 `--protocol` 接受 **JSON 文件**，`--sr-url` 接受完整端点。默认配置见[随仓库发布的协议](../protocols/zoom_sr_v1_2_2_natural_causal_tool_turn/protocol.json)。`bbox_2d` 为相对于 `image_idx` 的 xyxy 整数坐标，范围 0 至 1000。每个会话最多调用三次，参数无效也会消耗一次。每个有效裁剪都会加入可见图像列表，并记录父图像和原图坐标。对于小裁剪，执行器还会请求超分辨率服务并在成功后返回增强图。
