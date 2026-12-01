# Zoom SR v1.2.2 Paper Prompt Robustness v2

**English** · [简体中文](README.zh-CN.md)

This directory provides the five prompts used for the prompt-robustness experiment. Build a runnable protocol directory for each prompt with `python eval/make_prompt_dirs.py`.

P0 to P4 share the same tool schema, call budget and coordinate convention as `protocols/zoom_sr_v1_2_2_natural_causal_tool_turn`.

## Prompt roles

| ID | File | Status |
|---|---|---|
| P0 | `P0_train_seen_zh_canonical.txt` | training-seen reference; byte-identical to canonical v1.2.2 Chinese prompt |
| P1 | `P1_heldout_zh_concise.txt` | evaluation-only unseen Chinese concise wording |
| P2 | `P2_heldout_zh_reordered.txt` | evaluation-only unseen Chinese reordered wording |
| P3 | `P3_heldout_en_equivalent.txt` | evaluation-only unseen English full wording |
| P4 | `P4_heldout_en_minimal.txt` | evaluation-only unseen English compact wording |

The training prompt pool is `protocols/zoom_sr_v1_2_2_train_prompts_v1/`. P1–P4 have no exact SHA collision with T0–T4. Normalized hash and n-gram/MinHash leakage checks must also run against the finalized training JSONL before data release.

## Evaluation policy

- Run Base + Tool and ZoomAgent + Tool with the same Pi, tool schema, executor, budget, decoding, samples, and scorer.
- P1–P4 results must not choose prompts, checkpoints, training mixtures, data revisions, or hyperparameters.
- Primary robustness estimand: mean over P1–P4 of `accuracy(ZoomAgent, Pi) - accuracy(Base, Pi)` on common sample IDs. The supplied statistics script reports a pooled effect and bootstraps sample–prompt pairs.
- Report protocol compliance, answer extraction failures, invalid calls, budget violations, tool-use rate, and average calls alongside accuracy.

Use `--base` to select a protocol template and `--prompt-dir` to select a directory of `P*.txt` files. Each generated directory contains the template protocol and its named prompt file. [Complete commands](../../docs/EVAL.md)
