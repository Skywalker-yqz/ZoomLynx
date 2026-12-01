# Training configurations

**English** · [简体中文](README.zh-CN.md)

[deepspeed_zero2.json](deepspeed_zero2.json) configures ZeRO stage 2. SFT and DPO use this file by default. To use a local copy, pass its path as `DEEPSPEED_CONFIG` when invoking either launcher.

[m2_sft_lora.yaml](m2_sft_lora.yaml) lists the SFT LoRA recipe values for reference. The shell launcher builds its arguments from its own defaults and environment variables. Set model, dataset, output and training options as described in the [training guide](../training/README.md). The optional [GSPO configuration](../training/rl/gspo_config.yaml) and its path overrides are covered in the [RL guide](../training/rl/README.md).
