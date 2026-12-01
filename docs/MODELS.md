# Model stages

**English** · [简体中文](MODELS.zh-CN.md)

| Stage | Starting point | Recipe |
| --- | --- | --- |
| M1 | Qwen3-VL-4B-Instruct | Serve the unmodified base model. |
| M2 | M1 | Supervised fine-tuning with LoRA or full language-model tuning. The vision encoder and aligner stay frozen. |
| M3 | M2 checkpoint | Optimize answer-level or decision-level preferences with DPO and export the adapter. |
| M4 (optional) | M3 checkpoint | Run GSPO with VERL. |

The M2 launcher uses bfloat16, FlashAttention-2, ZeRO-2 and gradient checkpointing. With LoRA it defaults to rank 16, alpha 32, dropout 0.05, a learning rate of 1e-4 and a maximum length of 16,384 tokens. Full language-model tuning defaults to a learning rate of 5e-6. M3 defaults to a learning rate of 5e-7, beta 0.1 and a maximum length of 8,192 tokens. [Training guide](../training/README.md) · [Configurations](../configs/README.md) · [Optional RL](../training/rl/README.md)

## Reference results

The figures below are those reported in the source release. Image resizing, decoding and the judge can affect comparisons. [Evaluation settings and scoring](EVAL.md)


| Model | ZoomBench-845 | HR-4K | HR-8K | Aperture-600 |
| --- | ---: | ---: | ---: | ---: |
| M1 (base) | 0.6095 | 0.8200 | 0.7887 | 0.6966 |
| M2 (SFT) | 0.6213 | 0.7937 | 0.7775 | 0.7052 |
| M3 (DPO, answer level) | 0.6260 | 0.8263 | 0.7925 | 0.7103 |
| M3 (DPO, decision level) | 0.6331 | 0.8213 | 0.7887 | 0.7103 |
