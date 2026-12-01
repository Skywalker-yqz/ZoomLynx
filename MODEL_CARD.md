---
language: en
license: apache-2.0
tags:
- visual-question-answering
- tool-use
- high-resolution
- multimodal
library_name: transformers
---

# ZoomLynx model card

**English** · [简体中文](MODEL_CARD.zh-CN.md)

ZoomLynx is a 4B visual reasoning agent for high-resolution images. It can answer from the original image, zoom in for local evidence, or stop when the available evidence is insufficient.

The [released checkpoint](https://huggingface.co/Skywalker0410/ZoomLynx) is M2, obtained by applying Selective Zoom Training to Qwen3-VL-4B-Instruct (M1). In the paper, DPO (M3) and GSPO (M4) are independent branches trained from M2. [Model stages and benchmark results](docs/MODELS.md)

To serve a local checkpoint, set `MODEL` to its directory. For a LoRA adapter, also set `ADAPTER` and use the matching base model. [Inference](inference/README.md) · [Upstream models and terms](THIRD_PARTY.md)
