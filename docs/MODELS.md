# Model stages

**English** · [简体中文](MODELS.zh-CN.md)

| Stage | Starting point | Recipe |
| --- | --- | --- |
| M1 | Qwen3-VL-4B-Instruct | Base model with the zoom tool in the paper’s Agent setting. |
| M2 (SFT) | M1 | Selective Zoom Training on successful and repaired observation trajectories. This is the [released checkpoint](https://huggingface.co/Skywalker0410/ZoomLynx). |
| M3 (DPO) | M2 | Direct preference optimization on answer-level and decision-level pairs. |
| M4 (GSPO) | M2 | Group sequence policy optimization with rewards for answer correctness, protocol compliance, and tool-call cost. |

The M2 launcher uses bfloat16, FlashAttention-2, ZeRO-2 and gradient checkpointing. With LoRA it defaults to rank 16, alpha 32, dropout 0.05, a learning rate of 1e-4 and a maximum length of 16,384 tokens. Full language-model tuning defaults to a learning rate of 5e-6. M3 defaults to a learning rate of 5e-7, beta 0.1 and a maximum length of 8,192 tokens. [Training guide](../training/README.md) · [Configurations](../configs/README.md) · [Optional RL](../training/rl/README.md)

## Reference results

The table gives accuracy (%) for the Agent setting. Each model uses greedy decoding and may zoom up to three times per question. [Paper, Table 1](https://arxiv.org/pdf/2611.40816#page=8) · [Evaluation settings and scoring](EVAL.md)

| Model | ZoomBench | HR-Bench-4K | HR-Bench-8K | V\*Bench | ActiView | MME-RealWorld-Lite | Aperture-580 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M1 (base) | 47.10 | 77.07 | 72.91 | 80.10 | 67.38 | 60.21 | 60.86 |
| M2 (SFT) | 60.95 | 82.00 | 78.95 | 93.72 | 75.08 | 66.87 | 71.55 |
| M3 (DPO) | 62.60 | 82.60 | 79.32 | 94.76 | 75.08 | 65.00 | 66.72 |
| M4 (GSPO) | 61.18 | 83.87 | 78.25 | 94.24 | 74.46 | 67.20 | 64.83 |
