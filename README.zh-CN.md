<h1 align="center"><img src="docs/assets/title.png" width="412" alt="ZoomLynx"></h1>

<p align="center"><a href="README.md">English</a> · <strong>简体中文</strong></p>

<h3 align="center">Learning to Zoom In on What Matters</h3>

<p align="center">
  <a href="#highlights"><img src="docs/assets/badges/active.svg" alt="Active Visual Reasoning"></a>
  <a href="#training"><img src="docs/assets/badges/zoom.svg" alt="Selective Zoom Training"></a>
  <a href="#deployment"><img src="docs/assets/badges/vllm.svg" alt="vLLM"></a>
</p>

<p align="center">
  <a href="https://arxiv.org/abs/2611.40816"><img src="docs/assets/badges/paper.svg" alt="Paper"></a>
  <a href="https://arxiv.org/pdf/2611.40816"><img src="docs/assets/badges/pdf.svg" alt="PDF"></a>
  <a href="https://huggingface.co/Skywalker0410/ZoomLynx"><img src="docs/assets/badges/hf.svg" alt="HF Model"></a>
  <a href="https://huggingface.co/spaces/hugging-apps/zoomlynx"><img src="docs/assets/badges/hf-demo.svg" alt="HF Demo"></a>
  <a href="https://www.modelscope.ai/models/Skywalker0410/ZoomLynx"><img src="docs/assets/badges/ms.svg" alt="ModelScope"></a>
  <a href="https://skywalker-yqz.github.io/ZoomLynx/"><img src="docs/assets/badges/home.svg" alt="Project Page"></a>
  <a href="https://github.com/Skywalker-yqz/ZoomLynx"><img src="docs/assets/badges/github.svg" alt="GitHub"></a>
  <a href="https://huggingface.co/datasets/Skywalker0410/Aperture-580"><img src="docs/assets/badges/bench-hf.svg" alt="Benchmark@HF"></a>
  <a href="https://www.modelscope.ai/models/Skywalker0410/Aperture-580"><img src="docs/assets/badges/bench-ms.svg" alt="Benchmark@MS"></a>
</p>

<p align="center"><a href="#aperture-580">Aperture-580</a> · <a href="#downloads">下载</a> · <a href="#deployment">部署</a> · <a href="#quick-start">快速开始</a> · <a href="#evaluation">评测</a> · <a href="#training">训练</a></p>

<p align="center"><img src="docs/assets/teaser.png" width="100%" alt="ZoomLynx 比较物体位置、辨认标志、计数，并在裁剪偏离目标后重新定位。"></p>

<a id="news"></a>

## 📰 新闻

- **2026-12-01：** 发布 ZoomLynx 源代码，涵盖[推理](inference/README.zh-CN.md)、[训练](training/README.zh-CN.md)和[评测](eval/README.zh-CN.md)。
- **2026-11-30：** 在 Hugging Face 上发布 [ZoomLynx M2（4B SFT）模型权重](https://huggingface.co/Skywalker0410/ZoomLynx)。
- **2026-11-30：** 在 Hugging Face 上发布 [Aperture-580 评测集](https://huggingface.co/datasets/Skywalker0410/Aperture-580)，提供中英文题目和证据区域标注。
- **2026-11-30：** [ZoomLynx 论文](https://arxiv.org/abs/2611.40816)已在 arXiv 上公开。[PDF 全文](https://arxiv.org/pdf/2611.40816) · [Hugging Face Papers](https://huggingface.co/papers/2611.40816)
- **2026-11-27：** [ZoomLynx 项目主页](https://skywalker-yqz.github.io/ZoomLynx/)上线。

<a name="contents"></a>

## 🧭 目录

[新闻](#news) · [主要贡献](#highlights) · [Aperture-580](#aperture-580) · [环境安装](#installation) · [下载](#downloads) · [部署选项](#deployment) · [快速开始](#quick-start) · [工具协议](#protocol) · [训练与强化学习](#training) · [评测](#evaluation) · [多视角示例](#multi-view) · [文档](#documentation) · [许可](#license) · [引用](#citation)

<a name="highlights"></a>

## ✨ 论文贡献

- **保留并修正真实的失败轨迹。** 当第一次裁剪偏离目标时，我们保留模型的工具调用及其实际看到的图像，让教师模型从这里继续推理。对修正过的轨迹，仅用后续纠正的步骤计算训练损失。
- **训练有调用预算的观察策略。** ZoomLynx 只有一个放大工具，每题最多调用三次，学习何时观察、放大哪里、何时停止。我们先通过选择性放大训练得到 M2，再从同一个 M2 分别训练并比较 DPO（M3）和 GSPO（M4）两个分支。
- **构建诊断性评测基准。** [Aperture-580](#aperture-580) 标注了任务类别和证据区域，可同时评估模型的观察决策和最终答案。

<a name="aperture-580"></a>

## 🔎 Aperture-580

Aperture-580 的 580 道题分为四类。多余调用率是 Direct 题中模型仍调用放大工具的比例，必要观察召回率是 Necessary 题中模型至少放大一次的比例。证据区域标注用于判断首次裁剪是否完整覆盖证据。论文另设恢复实验，对每道入选题，都让各模型从同一次偏离目标的裁剪开始。

| 类别 | 题数 | 预期行为 |
| --- | ---: | --- |
| Direct | 162 | 直接从原图作答。 |
| Necessary | 243 | 放大局部区域，查看作答所需的细节。 |
| Multi-region | 101 | 综合多个区域的证据作答。 |
| Stop | 74 | 图像证据不足时弃答。 |

从 Hugging Face 下载双语标注后，运行数据集自带的取图脚本，即可从 Objects365 官方分包按需读取约 216.1 MB，备齐 580 张评测图像。[准备 Aperture-580 图像与评测输入](data/benchmarks/README.zh-CN.md#aperture-580)

[Benchmark@HF](https://huggingface.co/datasets/Skywalker0410/Aperture-580) · [Benchmark@MS](https://www.modelscope.ai/models/Skywalker0410/Aperture-580) · [评测输入格式](data/benchmarks/README.zh-CN.md)

<a name="installation"></a>

## 🛠️ 环境安装

vLLM 部署使用 Linux 与支持 CUDA 的 PyTorch 环境。以下示例均从仓库根目录运行。

```bash
git clone https://github.com/Skywalker-yqz/ZoomLynx.git
cd ZoomLynx
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/check_env.py
```

**H800 训练环境。** [训练依赖清单](requirements-h800.txt)记录了 CUDA 12.9、PyTorch 2.8.0 与 ms-swift 4.6.1。请在独立训练环境中安装这组固定版本。SFT 与 DPO 使用 FlashAttention-2 和 DeepSpeed ZeRO-2，GSPO 另用安装了 verl 的环境。[H800 环境说明](docs/H800_NOTES.zh-CN.md)

```bash
python -m venv .venv-h800
source .venv-h800/bin/activate
python -m pip install -r requirements-h800.txt
python -m pip install flash-attn --no-build-isolation
```

<a name="downloads"></a>

## 📥 模型与评测集下载

| 资源 | 内容 | Hugging Face | ModelScope |
| --- | --- | --- | --- |
| ZoomLynx | 基于 Qwen3-VL-4B-Instruct 的 4B M2（SFT）权重 | [HF Model](https://huggingface.co/Skywalker0410/ZoomLynx) | [MS Model](https://www.modelscope.ai/models/Skywalker0410/ZoomLynx) |
| Aperture-580 | 580 道问题、任务标签与证据区域 | [Benchmark@HF](https://huggingface.co/datasets/Skywalker0410/Aperture-580) | [Benchmark@MS](https://www.modelscope.ai/models/Skywalker0410/Aperture-580) |

从上表的 Hugging Face 或 ModelScope 入口下载模型权重和 Aperture-580 自制标注，将权重放入 `weights/ZoomLynx/`。[评测脚本](eval/run_agent_eval.py)按行读取 JSON 对象。下面是[仓库评测格式说明](data/benchmarks/README.zh-CN.md)中的示例。

```json
{"sample_id":"sample_001","image":"sample_001.jpg","question":"...","reference_answer":"...","question_type":"blank","bucket":"necessary","oracle_region_0_1000":[100,200,400,500]}
```

<a name="deployment"></a>

## 🧩 部署选项

| 已有资源 | 部署方式 |
| --- | --- |
| 完整 ZoomLynx 权重 | 将 `MODEL` 设为含 `config.json` 和权重分片的目录，由启动脚本提供 vLLM 对话接口。 |
| 本地训练的 LoRA 适配器 | 用 `training/merge_lora.sh` 合并选中的适配器，再用同一脚本部署合并后的目录。 |
| 已运行的模型和超分服务 | 通过 `--base-url`（含 `/v1`）、`--model` 和 `--sr-url`（含 `/v1/sr/upscale`）让示例或批量客户端连接服务。模型端点须支持图像输入与结构化工具调用。单图和批量客户端向指定的模型服务发送无需鉴权的 Chat Completions 请求。 |

### ⚡ 用 vLLM 部署模型

在服务端与客户端的每个终端激活推理环境（上例为 `source .venv/bin/activate`），然后在独立终端启动模型服务。启动器使用 BF16 和 Hermes 解析器，支持自动工具选择。`SERVED_NAME` 指定推理与评测客户端在请求中使用的模型名。

```bash
MODEL=weights/ZoomLynx SERVED_NAME=zoomlynx PORT=8000 \
  CUDA_VISIBLE_DEVICES=0 TP=1 bash inference/serve_vllm.sh
```

在双卡机器上可设置 `CUDA_VISIBLE_DEVICES=0,1 TP=2` 开启张量并行。`MAX_LEN`（49,152）、`MAX_NUM_SEQS`（64）和 `GPU_MEM`（0.90）分别控制上下文窗口、并发序列数和显存使用比例。如使用训练得到的适配器，可先导出完整权重。

```bash
bash training/merge_lora.sh /path/to/adapter outputs/merged
MODEL=outputs/merged bash inference/serve_vllm.sh
```

### 🔬 启动超分辨率服务

在另一终端下载 Real-ESRGAN 的 x2、x4、x8 权重并启动服务。工具执行器将需要增强的小裁剪送至该服务。如果单卡机器剩余显存有限，超分服务也支持 `--device cpu --dtype fp32`。

```bash
bash scripts/download_sr_weights.sh
bash tool_servers/sr/start.sh --device cuda --dtype fp16 --port 9049
```

在客户端终端检查模型服务注册的模型名与超分服务状态。

```bash
curl -fsS http://127.0.0.1:8000/v1/models
curl -fsS http://127.0.0.1:9049/health
```

[vLLM 参数](inference/README.zh-CN.md) · [超分服务配置与测试](tool_servers/sr/README.zh-CN.md)

<a name="quick-start"></a>

## 🚀 快速开始

### 🎯 单图提问

两个服务就绪后，客户端发送原图和问题，执行模型请求的放大操作，并把新视图返回给模型，直到模型作答或停止。

```bash
python inference/run_demo.py --image /path/to/image.jpg \
  --question "What is written on the sign?" \
  --base-url http://127.0.0.1:8000/v1 --model zoomlynx \
  --sr-url http://127.0.0.1:9049/v1/sr/upscale --output-dir outputs/demo
```

终端打印提取出的答案。收到 `answer` 或 `stop` 时，`outputs/demo/trace.json` 保存对话与最终动作。每次裁剪成功后保存原始 PNG，如触发超分还会保存增强图。`--max-turns` 默认为 8 个模型回合，`--max-new-tokens` 默认为每回合 1,024 个 token。

### 🧰 单独调用裁剪工具

如需单独查看指定区域，可向执行器传入可见图像的索引，以及 0–1000 范围内的整数框 `[x1, y1, x2, y2]`。索引 0 表示原图。在模型交互中，每张返回的裁剪获得新索引，可供下一次放大使用。

```bash
python inference/zoom_sr_executor.py --image /path/to/image.jpg \
  --arguments '{"image_idx":0,"bbox_2d":[200,200,700,700]}' \
  --output-dir outputs/crop
```

<a name="protocol"></a>

## 🎯 工具调用与输出格式

每道题最多尝试三次放大。执行器保存原始裁剪及其映射回原图的坐标。放大后的长边不超过 2,048 像素时，短边小于 112 像素优先使用 4× 超分，其次对短边小于 224 像素的裁剪使用 2× 超分。其余裁剪保留原始分辨率。

最终动作可为 `answer` 或 `stop`。`stop` 还包含原因，如 `insufficient_visual_evidence`。评分器提取答案标签内的文本。完整格式见[交互协议](protocols/README.zh-CN.md)。

```json
{"action":"answer","answer":"<reasoning>The letter is visible.</reasoning><answer>A</answer>"}
```

<a name="training"></a>

## 🏋️ 训练

选择性放大训练（Selective Zoom Training）使用超过 23.7 万条监督样本。一条轨迹可以覆盖多种观察行为。**Direct** 直接依据原图作答。**Necessary-Zoom** 放大并查看一处局部细节。**Recovery** 在裁剪偏离目标后回到原图重新定位。**Multi-region** 综合不同区域的证据。**Stop/Abstain** 在证据不足以作答时停止，并说明原因。

<p align="center"><img src="docs/assets/pipeline.png" width="100%" alt="从模型实际交互中构建五类观察行为的训练轨迹。"></p>

### 🧩 M2 · 监督微调

在仓库根目录运行以下示例，CUDA 环境需包含 ms-swift、DeepSpeed 和 FlashAttention-2。准备自己的 UTF-8 JSONL 轨迹与图片。每条轨迹以系统消息开头，以助手的 `answer` 或 `stop` JSON 动作结束。将原图和裁剪图按 `<image>` 占位符出现的顺序列出。转换程序核查动作格式与图像路径，输出通过检查的记录和校验报告。[数据格式示例](data/README.zh-CN.md) · [H800 环境](docs/H800_NOTES.zh-CN.md)

```bash
export WORK="$PWD/outputs/zoomlynx"
export IMAGE_ROOT=/path/to/images
python data/prepare_sft.py --input /path/to/trajectories.jsonl \
  --image-root "$IMAGE_ROOT" --output "$WORK/sft.jsonl"

MODEL=Qwen/Qwen3-VL-4B-Instruct DATASET="$WORK/sft.jsonl" OUTPUT="$WORK/m2" \
  TUNER=lora NPROC=8 bash training/run_sft.sh
```

脚本默认使用 LoRA 训练 1 轮，秩为 16，学习率为 `1e-4`。两种调优模式均冻结视觉编码器和对齐模块。在 8 张 GPU 上全参数微调语言模型时，可设置 `TUNER=full EPOCHS=3 LR=5e-6 BATCH=1 GRAD_ACC=4`。论文使用两台节点、共 16 张 H800，全局批大小为 32，上下文长度为 16,384 个 token。

使用 LoRA 时，先选择已保存的适配器检查点，合并后再训练下述任一分支。语言模型全参数微调完成后，可直接把 `M2` 指向保存的完整检查点。

```bash
export M2="$WORK/m2_merged"
bash training/merge_lora.sh /path/to/m2/adapter-checkpoint "$M2"
```

<p align="center"><img src="docs/assets/method.png" width="100%" alt="DPO 与 GSPO 分别从同一 SFT 策略出发。首次裁剪未命中时，模型通过第二次观察重新定位。"></p>

### 🔀 M3 · 直接偏好优化

论文使用两类偏好对。答案级偏好对优先选择教师给出的正确答案，另一侧是 M2 的错误答案。决策级偏好对在需要观察时优先选择放大，在原图足以回答时优先选择直接作答。每条记录提供共用的对话前缀、`images` 和两个不同的字符串 `chosen`、`rejected`。转换程序将优选回答追加为助手消息，另一条回答写入 `rejected_response`。

```bash
python data/prepare_dpo.py --input /path/to/preference-pairs.jsonl \
  --image-root "$IMAGE_ROOT" --output "$WORK/dpo.jsonl"
MODEL="$M2" DATASET="$WORK/dpo.jsonl" OUTPUT="$WORK/m3" REF_MODEL= \
  NPROC=8 bash training/run_dpo.sh
bash training/merge_lora.sh /path/to/m3/adapter-checkpoint "$WORK/m3_merged"
```

DPO 使用 LoRA 训练 1 轮，秩为 16，alpha 为 32，dropout 为 0.05，上下文长度为 8,192 个 token。使用 ms-swift 4.6.1 时，保持 `REF_MODEL` 为空，由适配器的基座模型充当参考模型。最后一条命令将 M3 导出为可独立评测的检查点。[SFT 与 DPO 参数](training/README.zh-CN.md)

### 🎛️ M4 · 组序列策略优化

论文中的 M4 与 DPO 从同一 M2 检查点开始。仓库提供 [verl 启动脚本](training/rl/run_gspo.sh)、[GSPO 配置模板](training/rl/gspo_config.yaml)和离线奖励评分脚本。启动脚本在 `PYTHON_BIN` 指定的环境中调用 `verl.trainer.main_ppo`。将 `MODEL` 显式设为合并后的 M2，以覆盖模板的 M3 默认值。配置从训练与验证记录读取 `question` 和 `image`。

```bash
MODEL="$M2" TRAIN_FILES=/path/to/train.jsonl VAL_FILES=/path/to/val.jsonl \
  OUTPUT="$WORK/m4" PYTHON_BIN=/path/to/verl-env/bin/python \
  NNODES=1 NPROC=8 bash training/rl/run_gspo.sh
```

对已有标签的 rollout 离线打分时，提供 `answer_correct`、`requires_call`、`n_calls`、`should_stop` 和 `stopped`。打分程序为每条记录添加 `reward` 字段。

```bash
python training/rl/zoom_reward.py --input /path/to/labelled-rollouts.jsonl \
  --output "$WORK/scored.jsonl"
```

<a name="evaluation"></a>

## 📈 评测

### 🗂️ 批量运行

按[部署选项](#deployment)启动模型和超分服务。将 `BENCH` 指向符合上文格式的本地 Aperture-580 JSONL 文件。每行提供唯一的 `sample_id`、图像路径 `image`、题目 `question`、参考答案 `reference_answer` 和题型 `question_type`（`mcq` 或 `blank`）。图像路径为相对路径时，可用 `--image-root /path/to/images` 指定图像根目录。[评测输入格式](data/benchmarks/README.zh-CN.md)

```bash
BENCH=/path/to/Aperture-580/aperture580_zh.eval.jsonl
RUN=outputs/aperture-m2

python eval/run_agent_eval.py --benchmark "$BENCH" \
  --base-url http://127.0.0.1:8000/v1 --model zoomlynx \
  --output-dir "$RUN" --workers 8 --max-new-tokens 2048 --resume
python eval/summarize.py --rollout "$RUN/rollout.jsonl" \
  --benchmark "$BENCH" --out "$RUN/summary.json"
```

`rollout.jsonl` 逐题记录答案、终止状态、工具调用次数和轨迹路径。`--resume` 会跳过输出目录中 `rollout.jsonl` 已记录的所有样本 ID。汇总结果包括规则匹配准确率、调用过工具的题目占比，以及每题平均调用次数。规则评分器对答案做归一化，预测与参考答案相同或包含参考答案即判对。

### 🎯 Aperture-580 判分与行为分析

论文使用 GPT-5.5 将中文开放题答案判为等价、部分正确或不同，仅等价答案得分。仓库提供的判分脚本直接判断两者是否等价，单独统计请求失败数。将下例中的地址和 `JUDGE_MODEL` 换成已启动的判分服务地址和模型名。使用远程服务时，需导出 `OPENAI_API_KEY`。

```bash
OPENAI_API_BASE=http://127.0.0.1:8001/v1 JUDGE_MODEL=my-judge \
  python eval/judge_gpt.py --bench "$BENCH" --run "$RUN/rollout.jsonl" \
  --out "$RUN/judge.json"
python eval/behavior_metrics.py --benchmark "$BENCH" --rollout "$RUN/rollout.jsonl" \
  --trace-root "$RUN" --iou 0.3 --out "$RUN/behavior.json"
```

行为分析脚本读取 `bucket` 和轨迹中的裁剪框。`direct` 统计不必要的调用比例。`necessary` 统计必要观察召回率，并按指定 IoU 阈值，将调用参数中的框直接与 `oracle_region_0_1000` 比较。嵌套放大时，调用框以父视图为坐标系。`multi` 统计调用至少两次且答案通过规则匹配的比例。`stop` 统计以 `stop` 动作结束的比例。

### 📊 论文结果

已发布的 M2（SFT）在 Aperture-580 上的准确率为 **71.55%**。在 ZoomBench 和 V\*Bench 上，M3（DPO）分别为 **62.60%** 和 **94.76%**，M4（GSPO）分别为 **61.18%** 和 **94.24%**。在这两项评测中，M4 的得分高于直接作答设置下的 GPT-5.5 和 Gemini-3.1-pro。[七项基准的完整结果](docs/MODELS.zh-CN.md#参考结果)

<p align="center"><img src="docs/assets/results.png" width="565" alt="ZoomLynx M2、M4 与各项评测中排名前三的基线的准确率。"></p>

[ZoomBench](https://huggingface.co/datasets/inclusionAI/ZoomBench) · [HR-Bench-4K](https://huggingface.co/datasets/DreamMr/HR-Bench/blob/main/hr_bench_4k.tsv) · [HR-Bench-8K](https://huggingface.co/datasets/DreamMr/HR-Bench/blob/main/hr_bench_8k.tsv) · [V\*Bench](https://huggingface.co/datasets/craigwu/vstar_bench) · [ActiView](https://github.com/THUNLP-MT/ActiView) · [MME-RealWorld-Lite](https://huggingface.co/datasets/yifanzhang114/MME-RealWorld-Lite) · [Aperture-580](https://huggingface.co/datasets/Skywalker0410/Aperture-580)

<a name="multi-view"></a>

## 🔍 论文中的多视角示例

论文用四个零样本示例展示了单图训练的策略如何跨视图取证。在 MMSI-Bench 的例子中，第二次裁剪只看到了门框。模型切换视图找到桌子，正确判断桌子比钢琴长。仓库中的演示和批量评测每题读取一张原图，后续调用可以选择本轮交互已返回的裁剪图。

<p align="center"><img src="docs/assets/multi-view.png" width="100%" alt="跨图像和视角选择证据的零样本示例。"></p>

<a name="documentation"></a>

## 📚 代码与文档

| 入口 | 指南 |
| --- | --- |
| `inference/` | [模型部署、LoRA 与单图推理](inference/README.zh-CN.md) |
| `tool_servers/sr/` | [超分权重、接口与设备配置](tool_servers/sr/README.zh-CN.md) |
| `training/` | [SFT、DPO 与适配器导出](training/README.zh-CN.md) |
| `training/rl/` | [verl 配置与离线奖励评分](training/rl/README.zh-CN.md) |
| `eval/` | [批量生成、轨迹与评分](eval/README.zh-CN.md) |
| `eval/prompt_robustness/` | [提示词变体与鲁棒性评测](eval/prompt_robustness/README.zh-CN.md) |
| `protocols/` | [放大预算、图像索引与最终动作](protocols/README.zh-CN.md) |

<a name="license"></a>

## 📜 许可

ZoomLynx 代码采用 [Apache 2.0](LICENSE) 许可，作者对自制的 Aperture-580 标注采用 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 公共领域贡献声明。上游代码、权重和图像的适用条款见[第三方声明](THIRD_PARTY.zh-CN.md)。

<a name="citation"></a>

## 📖 引用

```bibtex
@article{wei2026zoomlynx,
  title={{ZoomLynx}: Learning to Zoom In on What Matters},
  author={Wei, Wei and Shi, Dongzi and Yu, Qize and Ding, Xini and Chen, Hongming and Song, Wenxuan and He, Minghua and Zhou, Bohan and Liang, Jiaqi and Wang, Yuran and others},
  journal={arXiv preprint arXiv:2611.40816},
  year={2026}
}
```
