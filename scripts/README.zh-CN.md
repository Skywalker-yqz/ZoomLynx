# 环境检查与超分辨率权重

[English](README.md) · **简体中文**

在仓库根目录运行 `python scripts/check_env.py` 可查看依赖版本与 CUDA 设备信息。脚本检查支持 CUDA 的 PyTorch、vLLM 和 ms-swift，任一项检查失败时返回状态码 1。

## 下载可选权重

```bash
export SR_MODEL_DIR="/path/to/SR weights"
bash scripts/download_sr_weights.sh "$SR_MODEL_DIR"
bash tool_servers/sr/start.sh --model-dir "$SR_MODEL_DIR"
```

复现以前的运行时，直接使用当时的权重目录。下载脚本只补齐缺失文件并保留已有文件。脚本获取 ai-forever 提供的 x2、x4、x8 三组 RRDBNet 扁平状态字典。服务要求使用 `RealESRGAN_x2.pth`、`RealESRGAN_x4.pth`、`RealESRGAN_x8.pth` 三个文件名，初始化时会读取全部文件。[固定版本的上游权重](https://huggingface.co/ai-forever/Real-ESRGAN/tree/8110204ebf8d25c031b66c26c2d1098aa831157e) · [服务配置](../tool_servers/sr/README.zh-CN.md)

第一个位置参数指定下载目录。省略时依次读取 `SR_MODEL_DIR`、`REALESRGAN_DIR`，再回退到仓库根目录下的 `weights/RealESRGAN`，与服务默认目录一致。使用镜像时，设置 `SR_WEIGHTS_BASE_URL` 为包含上述三个同名文件的目录 URL。
