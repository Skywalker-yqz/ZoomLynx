# 训练与适配器导出

[English](README.md) · **简体中文**

M2 和 M3 的启动脚本将多模态 JSONL 交给 ms-swift。开始前请准备记录与图片路径。[数据准备](../data/README.zh-CN.md) · [可选 GSPO 阶段](rl/README.zh-CN.md)

## M2 监督微调

```bash
MODEL=Qwen/Qwen3-VL-4B-Instruct DATASET=/path/to/sft.jsonl OUTPUT=outputs/m2 \
  NPROC=8 bash training/run_sft.sh
```

默认使用 LoRA，rank 为 16、alpha 为 32、学习率为 1e-4，训练一个 epoch。在八张卡上全参数微调语言模型时，可以设置 `TUNER=full EPOCHS=3 LR=5e-6 BATCH=1 GRAD_ACC=4`。两种模式都冻结视觉编码器和对齐层。

## M3 偏好优化

将 M2 适配器用作独立模型前先执行合并。

```bash
bash training/merge_lora.sh "/path/to/m2 adapter" outputs/m2_merged
MODEL=outputs/m2_merged DATASET=/path/to/dpo.jsonl OUTPUT=outputs/m3 \
  LR=5e-7 BETA=0.1 bash training/run_dpo.sh
```

DPO 启动器使用 LoRA。对于不允许 LoRA 显式设置参考模型的 ms-swift 版本，请留空 `REF_MODEL`。设置该变量时会通过 `--ref_model` 传入。

## 启动参数

| 参数 | 用途 |
| --- | --- |
| `MODEL`、`DATASET`、`OUTPUT` | 本地模型目录或 Hugging Face 模型 ID、训练 JSONL、输出目录。用户传入的相对路径按启动时的工作目录解析。DPO 需提供模型和数据。 |
| `DEEPSPEED_CONFIG` | DeepSpeed JSON 路径，两个启动脚本默认从仓库内定位[ZeRO-2 配置](../configs/deepspeed_zero2.json)。 |
| `SWIFT_BIN` | 训练和合并使用的 ms-swift 可执行文件路径，默认从 PATH 查找 `swift`。 |
| `NPROC`、`CUDA_VISIBLE_DEVICES` | 单节点进程数和可见设备列表，请与实际分配的设备匹配。 |
| `LR`、`EPOCHS`、`MAX_LEN`、`BATCH`、`GRAD_ACC`、`SAVE_STEPS`、`SEED` | 学习率、轮数、序列长度上限、单设备 batch、梯度累积步数、保存间隔和随机种子。 |
| `TUNER`、`LORA_RANK`、`LORA_ALPHA` | SFT 微调模式（`lora` 或 `full`）和 LoRA 参数。 |
| `BETA` | DPO 的偏好强度。 |

## 损失掩码

按消息设置 `loss` 字段可只监督选定的 assistant 回答和工具调用。部分版本的 ms-swift 会重置显式零损失，或在合并工具调用时丢弃掩码。[patch_loss_mask.py](patch_loss_mask.py) 在当前 Python 导入的 Swift 安装中应用两项源码替换。若版本含有匹配的代码块，可在任务专用安装上执行。

```bash
/path/to/training-env/bin/python training/patch_loss_mask.py
```
