# Third-party notices

**English** · [简体中文](THIRD_PARTY.zh-CN.md)

The [RRDBNet implementation](tool_servers/sr/sr_server/rrdbnet.py) follows the [BasicSR architecture](https://github.com/XPixelGroup/BasicSR/blob/master/basicsr/archs/rrdbnet_arch.py) and supports the x2, x4 and x8 ai-forever Real-ESRGAN checkpoints. BasicSR is licensed under Apache-2.0, © 2018–2022 BasicSR Authors. The BSD 3-Clause notices for Real-ESRGAN credit Sberbank AI and Xintao Wang. [BasicSR license](tool_servers/sr/LICENSE.BasicSR) · [Sberbank AI notice](tool_servers/sr/LICENSE.ai-forever) · [Xintao Wang notice](tool_servers/sr/LICENSE.Real-ESRGAN)

The [loss-mask patch](training/patch_loss_mask.py) includes source excerpts from ms-swift and modifies how training handles explicit loss masks. Copyright (c) ModelScope Contributors. All rights reserved. The separately installed ms-swift, vLLM and verl frameworks use Apache-2.0. [ms-swift license](https://github.com/modelscope/ms-swift/blob/main/LICENSE) · [vLLM license](https://github.com/vllm-project/vllm/blob/main/LICENSE) · [verl license](https://github.com/verl-project/verl/blob/main/LICENSE)

Model weights are obtained separately. Qwen3-VL-4B-Instruct is licensed under Apache-2.0. The SR checkpoints are provided by ai-forever. [Qwen model card](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct) · [SR checkpoint model card](https://huggingface.co/ai-forever/Real-ESRGAN)

The authors dedicate their original Aperture-580 annotations to the public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The dataset provides annotations, an image checksum manifest and local preparation tools. Users obtain the 580 source images separately from Objects365. Each image remains subject to its original rights and the [Objects365 terms](https://www.objects365.org/download.html). Those terms limit the use of Objects365 to academic purposes and prohibit redistribution of its images.
