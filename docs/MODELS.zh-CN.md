# 模型阶段

[English](MODELS.md) · **简体中文**

| 阶段 | 起点 | 方法 |
| --- | --- | --- |
| M1 | Qwen3-VL-4B-Instruct | 基础模型，在论文的 Agent 设置下可调用放大工具。 |
| M2（SFT） | M1 | 使用成功及经修正的观察轨迹进行选择性放大训练，对应[公开权重](https://huggingface.co/Skywalker0410/ZoomLynx)。 |
| M3（DPO） | M2 | 使用答案级和决策级偏好对进行直接偏好优化。 |
| M4（GSPO） | M2 | 使用组序列策略优化，奖励考虑答案正确性、协议遵循情况与工具调用成本。 |

M2 启动脚本采用 bfloat16、FlashAttention-2、ZeRO-2 和梯度检查点。LoRA 默认秩为 16，alpha 为 32，dropout 为 0.05，学习率为 1e-4，最大序列长度为 16,384。语言模型全参数微调默认学习率为 5e-6。M3 默认学习率为 5e-7，beta 为 0.1，最大序列长度为 8,192。[训练指南](../training/README.zh-CN.md) · [配置说明](../configs/README.zh-CN.md) · [可选 RL](../training/rl/README.zh-CN.md)

## 参考结果

下表为 Agent 设置下的准确率（%）。各模型均采用贪心解码，每题最多调用三次放大工具。[论文表 1](https://arxiv.org/pdf/2611.40816#page=8) · [评测设置与计分](EVAL.zh-CN.md)

| 模型 | ZoomBench | HR-Bench-4K | HR-Bench-8K | V\*Bench | ActiView | MME-RealWorld-Lite | Aperture-580 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M1（基座） | 47.10 | 77.07 | 72.91 | 80.10 | 67.38 | 60.21 | 60.86 |
| M2（SFT） | 60.95 | 82.00 | 78.95 | 93.72 | 75.08 | 66.87 | 71.55 |
| M3（DPO） | 62.60 | 82.60 | 79.32 | 94.76 | 75.08 | 65.00 | 66.72 |
| M4（GSPO） | 61.18 | 83.87 | 78.25 | 94.24 | 74.46 | 67.20 | 64.83 |
