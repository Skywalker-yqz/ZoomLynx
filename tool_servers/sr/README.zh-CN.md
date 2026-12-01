# 超分辨率服务

[English](README.md) · **简体中文**

将 `SR_MODEL_DIR` 指向含有 `RealESRGAN_x2.pth`、`RealESRGAN_x4.pth`、`RealESRGAN_x8.pth` 的目录。可以直接使用已有权重，或用[权重下载脚本](../../scripts/README.zh-CN.md)补齐三个文件。从仓库根目录运行以下命令。

```bash
export SR_MODEL_DIR="/path/to/SR weights"
bash tool_servers/sr/start.sh --device cuda --dtype fp16 --port 9049
```

| 命令行参数 | 对应环境变量 | 默认值与用途 |
|---|---|---|
| `--model-dir` | 依次读取 `SR_MODEL_DIR`、`REALESRGAN_DIR` | 仓库根目录下的 `weights/RealESRGAN` |
| `--host`、`--port` | `HOST`、`PORT` | HTTP 监听地址 `0.0.0.0`、端口 `9049` |
| `--device`、`--dtype` | `DEVICE`、`DTYPE` | `cuda`、`fp16`。CPU 使用 `--device cpu --dtype fp32` |
| `--log-jsonl` | `LOG_JSONL` | 仓库根目录下的 `tool_servers/sr/logs/sr_server.jsonl` |
| `--max-concurrency` | `MAX_CONCURRENCY` | 同时处理 1 个请求 |
| `--max-input-side` | — | 输入图像最长边为 1024 像素 |
| `--max-queue-size` | — | 默认 256，显示在 `/config`。等待行为由工作线程配额和每次请求的 `queue_timeout_s` 控制 |
| `--eager-load` | — | 启动时加载三个网络。默认在首次收到 `realesrgan` 请求时加载 |

`start.sh` 优先使用显式命令行参数。可用 `PYTHON_BIN` 选择安装服务依赖的解释器。从外部传入的相对路径以调用者的工作目录为基准。

客户端向 `/v1/sr/upscale` 发送图像 data URL 和倍率（2、4 或 8）。ZoomLynx 协议指定 `method=realesrgan`。HTTP API 在请求省略方法时默认使用 `lanczos`。`/health` 返回加载状态，`/config` 返回实际使用的路径、并发和输入尺寸配置。

## 冒烟测试

冒烟客户端使用 API 默认的 Lanczos 方法请求裁剪图放大，写入裁剪图和放大后的 PNG 并检查输出尺寸。运行时传入自己的图像和服务基础 URL。

```bash
python tool_servers/sr/smoke.py --image "$IMAGE" --url http://127.0.0.1:9049 \
  --crop 0,0,64,48 --scale 2 --out-dir outputs/sr-smoke
```

`--crop` 是原图上的 xyxy 像素坐标，默认裁出图像中心 160 × 120 像素。`--out-dir` 默认值为 `tool_servers/sr/smoke_out`。在[推理示例](../../inference/README.zh-CN.md)或[评测](../../eval/README.zh-CN.md)中使用服务时，`--sr-url` 需要包含 `/v1/sr/upscale` 的完整 URL。
