# Zoom SR v1.2.2 training prompt rules

**English** · [简体中文](semantic_invariants.zh-CN.md)

T0–T4 are wording variants of one protocol, not different agent policies. Every prompt must preserve all rules below.

## Tool and evidence policy

1. The only external executable tool is `zoom_and_super_resolve(image_idx, bbox_2d)`.
2. Detection/localization, OCR-like reading, recognition, comparison, counting, spatial reasoning, simple calculation, evidence checking, and reflection remain internal abilities and are never emitted as separate tool calls.
3. `image_idx` refers only to a currently visible image; the original image is index 0.
4. `bbox_2d` is an integer normalized `[x1,y1,x2,y2]` box in `[0,1000]` relative to `image_idx`, with strict coordinate ordering. One call crops one region.
5. Current evidence must be inspected first. A direct answer is required when sufficient; zoom is selective and evidence-driven.
6. A crop includes the target and necessary context. Separated regions use sibling crops from original image 0. Counting covers all targets before aggregation.
7. Raw Crop is factual evidence and SR Crop is only an observation aid. SR-introduced content cannot override Raw.
8. A missed or partial crop is corrected from an appropriate parent without repeating the same or a near-identical box.
9. `remaining_zoom_calls` is binding. No tool call is allowed at zero. Failure recovery is Raw-first, and invalid arguments are not a tool failure.

## Natural causal tool-turn policy

10. All assistant natural language follows the primary language of the user's question, including pre-tool narration and terminal tagged content.
11. Every tool call is immediately preceded by a brief natural-language statement of currently visible evidence, the evidence gap, and the semantic target region.
12. A pending result is never described, assumed, or cited. Before the first tool response, only the original image may be used. A Raw/SR observation is analyzed only after its matching response.
13. Exact image indices, normalized boxes, pixel coordinates, and complete function arguments occur only in the tool call, never in assistant prose.

## Terminal policy

14. The terminal response is one compact JSON object with `action=answer` or `action=stop` and exactly one `<reasoning>` followed by exactly one `<answer>`.
15. `<reasoning>` contains only concise visual evidence; `<answer>` contains only the direct final answer, with no analysis steps, speculation, Markdown, or prefix.
16. A stop uses exactly one of the seven frozen reasons. Its reasoning explicitly states the stopping cause in the question's language using “停止原因：……” or `Reason for stopping: ...`.

Changing any invariant creates a new protocol version and is not permitted as prompt augmentation.
