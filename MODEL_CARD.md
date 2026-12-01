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

ZoomLynx learns when and where to zoom while answering questions about high-resolution images. The base model is Qwen3-VL-4B-Instruct (M1). Supervised fine-tuning (M2), preference optimization (M3) and optional reinforcement learning (M4) build on it. [Model stages and reference results](docs/MODELS.md)

To serve a local checkpoint, set `MODEL` to its directory. For a LoRA adapter, also set `ADAPTER` and use the matching base model. [Inference](inference/README.md) · [Upstream models and terms](THIRD_PARTY.md)
