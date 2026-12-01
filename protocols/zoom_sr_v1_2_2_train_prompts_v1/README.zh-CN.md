# 训练提示词池

[English](README.md) · **简体中文**

这五个提示词描述同一套 [Zoom-SR v1.2.2 交互协议](../zoom_sr_v1_2_2_natural_causal_tool_turn/README.zh-CN.md)。[清单](manifest.json)列出每个提示词的 ID、文件名、语言、变体及 SHA-256 摘要。

| ID | 语言 | 表述 |
| --- | --- | --- |
| T0 | 中文 | 标准版 |
| T1 | 中文 | 精简版 |
| T2 | 中文 | 调整顺序版 |
| T3 | 英文 | 标准版 |
| T4 | 英文 | 精简版 |

T0 与 T3 分别和标准中文、英文提示词逐字节一致。准备自己的样本时可选择一个提示词，并记录对应 ID。[语义约束](semantic_invariants.zh-CN.md)说明各变体共用的行为规则。[鲁棒性评测](../../eval/prompt_robustness/README.zh-CN.md)中的 P1–P4 专供评测使用。
