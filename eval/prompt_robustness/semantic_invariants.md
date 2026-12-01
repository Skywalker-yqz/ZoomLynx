# Zoom SR v1.2.2 Prompt Robustness Semantic Invariants

**English** · [简体中文](semantic_invariants.zh-CN.md)

P0–P4 must preserve all sixteen invariants in:

`protocols/zoom_sr_v1_2_2_train_prompts_v1/semantic_invariants.md`

In particular, v1.2.2 adds requirements that were absent or incomplete in the historical v1.2 robustness set:

1. pre-tool narration states current evidence, evidence gap, and a semantic target region;
2. pending observations are never anticipated, and a tool observation is analyzed only after its response;
3. exact indices, coordinates, pixel positions, and complete arguments occur only in the tool call;
4. all assistant prose follows the question's primary language;
5. stop reasoning explicitly states the stopping cause in the same language.

P0 is the training-seen canonical Chinese reference. P1–P4 are evaluation-only and must never appear in SFT/RL data, prompt augmentation, checkpoint/hyperparameter selection, or benchmark-driven prompt selection. A text that changes any invariant is a protocol variant, not a robustness paraphrase.
