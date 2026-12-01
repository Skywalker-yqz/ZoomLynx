# 训练配置

[English](README.md) · **简体中文**

[deepspeed_zero2.json](deepspeed_zero2.json) 定义 ZeRO stage 2 配置。SFT 和 DPO 启动器默认使用此文件。要使用本地配置副本，调用启动器时通过 `DEEPSPEED_CONFIG` 传入路径。

[m2_sft_lora.yaml](m2_sft_lora.yaml) 列出 SFT LoRA 的参考配置。Shell 启动器根据自身默认值及环境变量生成参数，模型、数据、输出与训练选项见[训练指南](../training/README.zh-CN.md)。可选的 [GSPO 配置](../training/rl/gspo_config.yaml) 和路径覆盖方式见[强化学习指南](../training/rl/README.zh-CN.md)。
