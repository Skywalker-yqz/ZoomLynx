# ZoomLynx 模型卡

[English](MODEL_CARD.md) · **简体中文**

ZoomLynx 是面向高分辨率图像的 4B 视觉推理智能体。它可以直接依据原图回答，放大局部区域获取证据，或在证据不足时停止。

[公开权重](https://huggingface.co/Skywalker0410/ZoomLynx)为 M2，由 Qwen3-VL-4B-Instruct（M1）经选择性放大训练得到。论文中的 DPO（M3）和 GSPO（M4）均从 M2 独立训练。[模型阶段与各项基准结果](docs/MODELS.zh-CN.md)

加载本地模型时，将 `MODEL` 设为检查点目录。加载 LoRA 适配器时，再用 `ADAPTER` 指定目录，并提供与其匹配的基座模型。[推理](inference/README.zh-CN.md) · [上游模型与条款](THIRD_PARTY.zh-CN.md)
