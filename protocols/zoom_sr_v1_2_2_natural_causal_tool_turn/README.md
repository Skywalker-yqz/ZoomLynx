# Zoom-SR v1.2.2 interaction protocol

**English** · [简体中文](README.zh-CN.md)

This directory freezes the prompt and the machine-checkable interaction contract
used by every stage of ZoomLynx.

## Files

| File | Content |
|---|---|
| `system_prompt_zh.txt` | Chinese system prompt used for training and evaluation |
| `system_prompt_en.txt` | English equivalent |
| `protocol.json` | tool schema, executor policy, observation contract, terminal contract |

## What the system prompt specifies

The prompt describes runtime behaviour only. Before a call, the assistant states
the currently visible evidence, the evidence gap and the semantic region it wants
to inspect. Exact parameters such as `image_idx` and `bbox_2d` appear only in the
tool call, never in the assistant prose. The prompt does not describe future
observations, and it does not expose annotations, teacher metadata or
localization aids.

## Contract highlights

- one tool, `zoom_and_super_resolve(image_idx, bbox_2d)`;
- `bbox_2d` is integer xyxy in 0–1000 relative to `image_idx`, with `x1 < x2`
  and `y1 < y2`;
- at most three calls per episode, and every attempt charges one call;
- the raw crop is always returned as the factual evidence, and the
  super-resolved crop is optional and environment-controlled;
- the final assistant content is one compact JSON object with `action` equal to
  `answer` or `stop`, and the answer field contains one `<reasoning>` block
  followed by one `<answer>` block;
- evaluation reads only the `<answer>` content.

Pass a copy of this directory via `--protocol` to select another system prompt. For the supplied English text, change `system_prompt_file` in the copy to `system_prompt_en.txt`.

## Versioning

The protocol is versioned as a directory. Do not edit a released directory in
place. Create a new version and record its SHA256 in the manifest of the data or
evaluation bundle that uses it.
