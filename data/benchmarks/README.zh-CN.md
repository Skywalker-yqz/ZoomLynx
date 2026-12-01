# 评测集

[English](README.md) · **简体中文**

使用 `--benchmark` 提供评测 JSONL 文件路径，详见[评测指南](../../docs/EVAL.zh-CN.md)。

```json
{"sample_id":"sample_001","image":"sample_001.jpg","question":"...","reference_answer":"...","question_type":"blank","bucket":"necessary","oracle_region_0_1000":[100,200,400,500]}
```

- 每个条目使用唯一的 `sample_id`，以便在不同模型间配对比较。
- `question_type` 使用 `mcq` 或 `blank`。
- 可选字段 `bucket` 供汇总脚本进行分组。
- `image` 可使用绝对路径或相对于工作目录的路径。也可传入 `--image-root /path/to/images`，令相对图片名以指定目录为根。

| 示例文件 | 评测集 |
| --- | --- |
| `zoombench.jsonl` | ZoomBench |
| `hrbench_4k.jsonl`、`hrbench_8k.jsonl` | HR-Bench 的两个划分 |
| `aperture580_zh.eval.jsonl` | 按下方步骤生成的 Aperture-580 评测输入 |
| `zoombench_dev200.jsonl` | 小规模流程检查 |

## Aperture-580

阅读双语标注只需下载 Hugging Face 数据集。首次备齐 **580 张评测图只需从 Objects365-2020 测试集分包读取约 216.1 MB**。请按 Objects365 官方说明注册并遵守使用条款，然后在存放数据集的目录中执行以下命令。[中文取图指南](https://huggingface.co/datasets/Skywalker0410/Aperture-580#image-setup-zh) · [Objects365 使用条款](https://www.objects365.org/download.html) · [智源官方下载页](https://data.baai.ac.cn/datadetail/Objects365_2020)

```bash
hf download Skywalker0410/Aperture-580 --repo-type dataset --local-dir Aperture-580
cd Aperture-580
python tools/fetch_images.py --list
python tools/fetch_images.py
```

`--list` 可以离线列出各分包、已定位的图片数量及预计下载量。下一条命令直接从 Objects365 官方分包读取所需的字节，逐图校验 SHA-256 后存入 `images/`。中断后重新运行即可，已通过校验的图片会自动跳过。

如果已有原始 `.tar.gz` 分包或解压后的原图，可将文件或所在目录传给本地准备工具。手动下载时，单个 `test/images/v2/patch40.tar.gz` 已经由 SHA-256 确认包含 580 张评测图中的 551 张。手动下载所需的 21 个完整分包共 **16.44 GB**，编号如下。[分包与样本清单](https://huggingface.co/datasets/Skywalker0410/Aperture-580/blob/main/data/objects365_sources.json)

| 官方目录 | 分包编号（`patchN.tar.gz` 中的 `N`） | 命中张数 |
| --- | --- | ---: |
| `test/images/v1/` | 1, 3, 6, 8, 10, 12 | 11 |
| `test/images/v2/` | 17, 21, 23, 25, 26, 27, 29, 31, 35, 36, 40, 42, 44, 48, 49 | 569 |

```bash
python tools/prepare_images.py --source "/path/to/Objects365/test/images"
```

看到 `580/580 matched` 后，在同一目录生成评测输入。论文采用中文题目；英文版可将 `--lang` 改为 `en`，并更换输出文件名。

```bash
python tools/make_eval_jsonl.py --lang zh --out aperture580_zh.eval.jsonl
```

将生成的 JSONL 路径传给 ZoomLynx 评测脚本的 `--benchmark`。文件中的图像路径指向本机已准备好的图片。
