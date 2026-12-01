# Training and adapter export

**English** · [简体中文](README.zh-CN.md)

The M2 and M3 launchers pass multimodal JSONL to ms-swift. Prepare your records and image paths first. [Data preparation](../data/README.md) · [Optional GSPO stage](rl/README.md)

## M2 supervised fine-tuning

```bash
MODEL=Qwen/Qwen3-VL-4B-Instruct DATASET=/path/to/sft.jsonl OUTPUT=outputs/m2 \
  NPROC=8 bash training/run_sft.sh
```

The default is LoRA with rank 16, alpha 32, a learning rate of 1e-4 and one epoch. For full-parameter language-model training on eight GPUs, set `TUNER=full EPOCHS=3 LR=5e-6 BATCH=1 GRAD_ACC=4`. Both modes freeze the vision encoder and aligner.

## M3 preference optimization

Merge the M2 adapter before using it as a standalone model.

```bash
bash training/merge_lora.sh "/path/to/m2 adapter" outputs/m2_merged
MODEL=outputs/m2_merged DATASET=/path/to/dpo.jsonl OUTPUT=outputs/m3 \
  LR=5e-7 BETA=0.1 bash training/run_dpo.sh
```

The DPO launcher uses LoRA. Leave `REF_MODEL` unset for versions of ms-swift that disallow an explicit reference with LoRA. When supplied, it is passed as `--ref_model`.

## Launcher parameters

| Setting | Meaning |
| --- | --- |
| `MODEL`, `DATASET`, `OUTPUT` | Local base checkpoint or Hugging Face model ID, training JSONL, output directory. Relative caller-supplied paths use the launch directory. DPO requires a model and dataset. |
| `DEEPSPEED_CONFIG` | DeepSpeed JSON path. Both launchers find the bundled [ZeRO-2 config](../configs/deepspeed_zero2.json) relative to the repository by default. |
| `SWIFT_BIN` | Path to the ms-swift executable for training or merging. Defaults to `swift` on PATH. |
| `NPROC`, `CUDA_VISIBLE_DEVICES` | Number of processes per node and visible device list. Match both to the allocation. |
| `LR`, `EPOCHS`, `MAX_LEN`, `BATCH`, `GRAD_ACC`, `SAVE_STEPS`, `SEED` | Learning rate, epochs, maximum sequence length, per-device batch size, gradient accumulation, save interval and seed. |
| `TUNER`, `LORA_RANK`, `LORA_ALPHA` | SFT tuning mode (`lora` or `full`) and LoRA parameters. |
| `BETA` | DPO preference strength. |

## Loss masks

Use per-message `loss` fields to supervise selected assistant responses and tool calls. Some versions of ms-swift reset explicit zero loss or discard it when combining tool calls. [patch_loss_mask.py](patch_loss_mask.py) applies the two source replacements to the Swift package imported by the selected Python interpreter. Run it against a task-local Swift installation if your version contains the matching source blocks.

```bash
/path/to/training-env/bin/python training/patch_loss_mask.py
```
