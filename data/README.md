# Preparing training records

**English** · [简体中文](README.zh-CN.md)

Bring your own images and annotations. The two preparers read and write UTF-8 JSONL with one example per line. Preserve the order of the images and messages when constructing a conversation.

## Supervised fine-tuning

The following synthetic example has one image and a terminal answer. Multi-turn examples can also contain tool calls and observations.

```json
{"messages":[{"role":"system","content":"<system prompt>"},{"role":"user","content":"<image>\nWhat letter is visible?"},{"role":"assistant","content":"{\"action\":\"answer\",\"answer\":\"<reasoning>The letter is visible.</reasoning><answer>A</answer>\"}","loss":true}],"images":["example.jpg"]}
```

A row begins with a system message and ends with an assistant JSON answer or stop action. Each `<image>` placeholder corresponds to one image. Calls to `zoom_and_super_resolve` use `image_idx` and `bbox_2d`, an integer xyxy box on a 0–1000 grid. Use `loss: false` for tool responses or an unsupervised prefix. The training guide describes support for these masks. [Training](../training/README.md)

```bash
python data/prepare_sft.py --input raw/sft.jsonl --image-root /path/to/images \
  --output prepared/sft.jsonl --report reports/sft.json
```

The validator checks file existence, placeholder counts, tool arguments, the terminal answer format and repeated image/question pairs. The report counts accepted rows and rejection reasons. To retain invalid rows, use `--keep-bad`. To resize large images, set a positive `--max-pixels`. Resized JPEGs go into `images_resized/` beside the output file.

## Preference pairs

Supply the conversation prefix, images and the two candidate strings. The builder appends `chosen` as the last assistant message and stores `rejected` in `rejected_response`.

```json
{"messages":[{"role":"user","content":"<image>\nWhat letter is visible?"}],"images":["example.jpg"],"chosen":"A","rejected":"B"}
```

```bash
python data/prepare_dpo.py --input raw/pairs.jsonl --image-root /path/to/images \
  --output prepared/dpo.jsonl --report reports/dpo.json
```

Rows with an empty side, identical strings after trimming, or no image entry are counted and skipped.

For both commands, `--image-root` resolves relative image names under that directory and writes the resulting absolute paths. Absolute image names are accepted as supplied. Without this option the original image strings are kept, so relative paths require the same working directory for preparation and training. The default report is `<output-stem>.report.json`. [Benchmark record format](benchmarks/README.md)
