#!/usr/bin/env bash
# M2: supervised fine-tuning on H800 (CUDA). Requires ms-swift >= 3.6.
set -euo pipefail

repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
DEEPSPEED_CONFIG=${DEEPSPEED_CONFIG:-"$repo_root/configs/deepspeed_zero2.json"}

MODEL=${MODEL:-Qwen/Qwen3-VL-4B-Instruct}
DATASET=${DATASET:-data/m2_sft/train.jsonl}
OUTPUT=${OUTPUT:-outputs/m2_sft_lora}
NPROC=${NPROC:-8}
TUNER=${TUNER:-lora}
EPOCHS=${EPOCHS:-1}
LR=${LR:-}
MAX_LEN=${MAX_LEN:-16384}
LORA_RANK=${LORA_RANK:-16}
LORA_ALPHA=${LORA_ALPHA:-32}
SAVE_STEPS=${SAVE_STEPS:-200}
BATCH=${BATCH:-1}
GRAD_ACC=${GRAD_ACC:-2}
SEED=${SEED:-42}

if [[ "$TUNER" == "lora" ]]; then
  LR=${LR:-1e-4}
  TUNER_ARGS=(--tuner_type lora --lora_rank "$LORA_RANK" --lora_alpha "$LORA_ALPHA" --lora_dropout 0.05)
else
  LR=${LR:-5e-6}
  EPOCHS=${EPOCHS:-3}
  TUNER_ARGS=(--tuner_type full)
fi

export CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0,1,2,3,4,5,6,7}
export TOKENIZERS_PARALLELISM=false
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True

NPROC_PER_NODE="$NPROC" "${SWIFT_BIN:-swift}" sft \
  --model "$MODEL" \
  --model_type qwen3_vl \
  --dataset "$DATASET" \
  --output_dir "$OUTPUT" \
  "${TUNER_ARGS[@]}" \
  --torch_dtype bfloat16 \
  --attn_impl flash_attention_2 \
  --num_train_epochs "$EPOCHS" \
  --per_device_train_batch_size "$BATCH" \
  --gradient_accumulation_steps "$GRAD_ACC" \
  --learning_rate "$LR" \
  --lr_scheduler_type cosine \
  --warmup_ratio 0.04 \
  --weight_decay 0.1 \
  --max_grad_norm 1.0 \
  --max_length "$MAX_LEN" \
  --truncation_strategy delete \
  --gradient_checkpointing true \
  --freeze_vit true \
  --freeze_aligner true \
  --deepspeed "$DEEPSPEED_CONFIG" \
  --save_steps "$SAVE_STEPS" \
  --save_total_limit 100 \
  --logging_steps 1 \
  --report_to tensorboard \
  --dataset_num_proc 8 \
  --dataloader_num_workers 0 \
  --seed "$SEED"
