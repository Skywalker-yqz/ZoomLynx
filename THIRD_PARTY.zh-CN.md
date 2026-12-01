# 第三方组件与许可证

[English](THIRD_PARTY.md) · **简体中文**

[RRDBNet 实现](tool_servers/sr/sr_server/rrdbnet.py)沿用 [BasicSR 的网络结构](https://github.com/XPixelGroup/BasicSR/blob/master/basicsr/archs/rrdbnet_arch.py)，支持 ai-forever Real-ESRGAN 的 x2、x4 和 x8 超分权重。BasicSR 采用 Apache-2.0 许可，版权归 BasicSR Authors 所有（2018–2022）。Real-ESRGAN 的两份 BSD 3-Clause 声明分别保留 Sberbank AI 和 Xintao Wang 的署名。[BasicSR 许可证](tool_servers/sr/LICENSE.BasicSR) · [Sberbank AI 许可证](tool_servers/sr/LICENSE.ai-forever) · [Xintao Wang 许可证](tool_servers/sr/LICENSE.Real-ESRGAN)

[损失掩码补丁](training/patch_loss_mask.py)引用了 ms-swift 的源码片段，并调整训练时显式损失掩码的处理方式。Copyright (c) ModelScope Contributors. All rights reserved. 单独安装的 ms-swift、vLLM 和 verl 均采用 Apache-2.0 许可。[ms-swift 许可证](https://github.com/modelscope/ms-swift/blob/main/LICENSE) · [vLLM 许可证](https://github.com/vllm-project/vllm/blob/main/LICENSE) · [verl 许可证](https://github.com/verl-project/verl/blob/main/LICENSE)

模型权重单独获取。Qwen3-VL-4B-Instruct 采用 Apache-2.0 许可，超分权重由 ai-forever 提供。[Qwen 模型卡](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct) · [超分权重模型卡](https://huggingface.co/ai-forever/Real-ESRGAN)

作者对自制的 Aperture-580 标注采用 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 公共领域贡献声明。数据集提供标注、图像校验清单和本地准备工具。580 张 Objects365 原图由使用者单独获取，版权归各自权利人。[Objects365 条款](https://www.objects365.org/download.html)规定其数据集仅供学术用途，并禁止再分发原图。
