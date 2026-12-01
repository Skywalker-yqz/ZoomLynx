# ZoomLynx 模型卡

[English](MODEL_CARD.md) · **简体中文**

ZoomLynx 学习在回答高分辨率图像问题时，判断何时放大以及放大哪个区域。基础模型为 Qwen3-VL-4B-Instruct（M1），后续阶段依次为监督微调（M2）、偏好优化（M3）和可选的强化学习（M4）。[模型阶段与参考结果](docs/MODELS.zh-CN.md)

加载本地模型时，将 `MODEL` 设为检查点目录。加载 LoRA 适配器时，再用 `ADAPTER` 指定目录，并提供与其匹配的基座模型。[推理](inference/README.zh-CN.md) · [上游模型与条款](THIRD_PARTY.zh-CN.md)
