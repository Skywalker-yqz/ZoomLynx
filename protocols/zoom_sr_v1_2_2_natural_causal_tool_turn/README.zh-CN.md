# Zoom-SR v1.2.2 交互协议

[English](README.md) · **简体中文**

[protocol.json](protocol.json) 定义工具、执行策略、观测和最终回答的格式。默认入口读取[中文系统提示词](system_prompt_zh.txt)。如需英文协议，可复制整个目录，将副本中 `system_prompt_file` 设为 `system_prompt_en.txt`，并通过 `--protocol` 传入副本目录。[英文系统提示词](system_prompt_en.txt)

一次调用选择一张已可见的图像。工具 `zoom_and_super_resolve(image_idx, bbox_2d)` 使用相对于该图像的归一化整数坐标，范围为 0–1000，顺序为 `[x1, y1, x2, y2]`，要求 `x1 < x2` 且 `y1 < y2`。每个样本的整段交互最多调用三次，预算内的失败尝试也消耗一次机会。

调用前，模型描述现有证据、证据缺口和想查看的区域。执行器返回原始裁剪图作为事实依据，并根据配置决定是否附加超分辨率图像。最终的紧凑 JSON 使用 `answer` 或 `stop` 动作，回答字段依次包含 `<reasoning>` 和 `<answer>`。评测读取后者。

修改协议语义时请建立新版本目录，并将对应摘要记录在使用它的数据或评测清单中。
