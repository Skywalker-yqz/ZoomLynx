# Zoom-SR protocols

**English** · [简体中文](README.zh-CN.md)

- The [canonical interaction protocol](zoom_sr_v1_2_2_natural_causal_tool_turn/README.md) defines the tool, how images are addressed, and how an episode ends. Pass a directory containing its JSON contract and system prompt via `--protocol` in the demo or evaluation runner.
- The [training prompt pool](zoom_sr_v1_2_2_train_prompts_v1/README.md) contains alternative wordings of that contract and their SHA-256 digests.
- The [prompt robustness suite](../eval/prompt_robustness/README.md) contains a reference prompt and held-out evaluation variants.
