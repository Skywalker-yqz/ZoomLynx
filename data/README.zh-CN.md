# 准备训练记录

[English](README.md) · **简体中文**

使用自行准备的图像及标注。两个准备脚本都读取和写入 UTF-8 编码的 JSONL，每行一个样本。构造对话时请保留图片与消息的对应顺序。

## 监督微调

下例为合成样本，包含一张图像及终止回答。多轮样本还可包含工具调用和工具观察。

```json
{"messages":[{"role":"system","content":"<system prompt>"},{"role":"user","content":"<image>\n图中是什么字母？"},{"role":"assistant","content":"{\"action\":\"answer\",\"answer\":\"<reasoning>可直接看到字母。</reasoning><answer>A</answer>\"}","loss":true}],"images":["example.jpg"]}
```

每条记录以 system 消息开头，以 assistant 的 JSON 回答或停止动作结束。每个 `<image>` 占位符对应一张图片。`zoom_and_super_resolve` 接受 `image_idx` 和 `bbox_2d`，后者是 0–1000 坐标范围内的整数 xyxy 框。工具响应及无需监督的前缀可设 `loss: false`。掩码支持见[训练指南](../training/README.zh-CN.md)。

```bash
python data/prepare_sft.py --input raw/sft.jsonl --image-root /path/to/images \
  --output prepared/sft.jsonl --report reports/sft.json
```

脚本检查图片是否存在、占位符数量、工具参数、最后一个回答的格式及重复的图像与问题组合。报告统计保留的行数及拒绝原因。使用 `--keep-bad` 可保留未通过检查的记录。将 `--max-pixels` 设为正整数可缩放超限图片，生成的 JPEG 写入输出文件旁的 `images_resized/`。

## 偏好样本

输入对话前缀、图片及两个候选字符串。脚本把 `chosen` 追加为最后一条 assistant 消息，将 `rejected` 保存到 `rejected_response`。

```json
{"messages":[{"role":"user","content":"<image>\n图中是什么字母？"}],"images":["example.jpg"],"chosen":"A","rejected":"B"}
```

```bash
python data/prepare_dpo.py --input raw/pairs.jsonl --image-root /path/to/images \
  --output prepared/dpo.jsonl --report reports/dpo.json
```

缺少任一候选回答、去除首尾空白后两个回答相同或没有图片条目的行，会被跳过并计数。

两个脚本均可使用 `--image-root` 指定图片根目录。相对图片名将转换为该根目录下的绝对路径；已经是绝对路径的图片名保持原样。省略此选项时保留输入的图片名，使用相对图片路径需在相同工作目录准备数据和训练。默认报告路径为 `<输出文件名去除扩展名>.report.json`。参见[评测记录格式](benchmarks/README.zh-CN.md)。
