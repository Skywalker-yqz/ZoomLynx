#!/usr/bin/env bash
# M3: DPO on top of the M2 checkpoint on H800 (CUDA).
# DATASET rows follow ms-swift DPO format:
#   {"messages": [{"role":"user","content":"<image>\n..."}, {"role":"assistant","content":"..."}],
#    "images": ["..."], "rejected_response": "..."}
set -euo pipefail

repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
DEEPSPEED_CONFIG=${DEEPSPEED_CONFIG:-"$repo_root/configs/deepspeed_zero2.json"}

MODEL=${MODEL:?set MODEL to the M2 checkpoint or the HF model id}
DATASET=${DATASET:?set DATASET to the DPO jsonl}
OUTPUT=${OUTPUT:-outputs/m3_dpo_lora}
NPROC=${NPROC:-8}
EPOCHS=${EPOCHS:-1}
LR=${LR:-5e-7}
BETA=${BETA:-0.1}
MAX_LEN=${MAX_LEN:-8192}
BATCH=${BATCH:-1}
GRAD_ACC=${GRAD_ACC:-2}
SAVE_STEPS=${SAVE_STEPS:-200}
SEED=${SEED:-42}

# ms-swift >= 4.6 rejects --ref_model for LoRA DPO; set REF_MODEL only for full fine-tuning.
REF_ARGS=()
if [[ -n "${REF_MODEL:-}" ]]; then
  REF_ARGS=(--ref_model "$REF_MODEL")
fi

export CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0,1,2,3,4,5,6,7}
export TOKENIZERS_PARALLELISM=false
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True

NPROC_PER_NODE="$NPROC" "${SWIFT_BIN:-swift}" rlhf \
  --rlhf_type dpo \
  --model "$MODEL" \
  "${REF_ARGS[@]}" \
  --model_type qwen3_vl \
  --dataset "$DATASET" \
  --output_dir "$OUTPUT" \
  --tuner_type lora \
  --lora_rank 16 \
  --lora_alpha 32 \
  --lora_dropout 0.05 \
  --torch_dtype bfloat16 \
  --attn_impl flash_attention_2 \
  --num_train_epochs "$EPOCHS" \
  --per_device_train_batch_size "$BATCH" \
  --gradient_accumulation_steps "$GRAD_ACC" \
  --learning_rate "$LR" \
  --beta "$BETA" \
  --lr_scheduler_type cosine \
  --warmup_ratio 0.04 \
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
  --seed "$SEED"
