# Training prompt pool

**English** · [简体中文](README.zh-CN.md)

These five prompts express the same [Zoom-SR v1.2.2 interaction contract](../zoom_sr_v1_2_2_natural_causal_tool_turn/README.md). The [manifest](manifest.json) maps each prompt ID to its file, language, variant and SHA-256 digest.

| ID | Language | Wording |
| --- | --- | --- |
| T0 | Chinese | Canonical |
| T1 | Chinese | Compact |
| T2 | Chinese | Reordered |
| T3 | English | Canonical |
| T4 | English | Compact |

T0 and T3 match the canonical Chinese and English prompt files byte for byte. For your own examples, select one prompt and record its ID alongside the sample. The [semantic invariants](semantic_invariants.md) define the behavior shared by all variants. P1–P4 in the [robustness suite](../../eval/prompt_robustness/README.md) are reserved for evaluation.
