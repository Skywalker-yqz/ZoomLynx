# 评测

[English](EVAL.md) · **简体中文**

请从仓库根目录执行下列示例，并先启动模型和超分服务。[服务部署与推理](../inference/README.zh-CN.md)

## 输入与生成

每行写一个 JSON 对象。样本 ID 应唯一，且可用于目录名。规则评分使用 `reference_answer` 和 `question_type`。行为统计还可读取 `bucket`（或 `primary_type`）及采用 0–1000 坐标的参考框。[基准格式](../data/benchmarks/README.zh-CN.md)

```json
{"sample_id":"example_01","image":"scene.png","question":"招牌上写了什么？","reference_answer":"营业中","question_type":"blank","bucket":"necessary","oracle_region_0_1000":[100,200,400,500]}
```

| 评测集 | 条目数 | 答案类型 |
| --- | ---: | --- |
| ZoomBench | 845 | 621 道选择题、224 道填空题 |
| Aperture-580 | 580 | 填空题，带行为标签 |
| HR-Bench 4K / 8K | 各 800 | 选择题 |

```bash
BENCH=/path/to/benchmark.jsonl
IMAGES="/path/to/benchmark images"
RUN=outputs/my_eval
VLM=http://127.0.0.1:8000/v1
MODEL=zoomlynx
SR=http://127.0.0.1:9049/v1/sr/upscale
python eval/run_agent_eval.py --benchmark "$BENCH" --image-root "$IMAGES" \
  --output-dir "$RUN" --base-url "$VLM" --model "$MODEL" --sr-url "$SR" \
  --max-turns 8 --max-new-tokens 1024 --workers 8
```

- `--image-root` 指定相对图片路径的根目录。省略时相对于工作目录解析；绝对路径直接使用。
- `--protocol` 指向含 `protocol.json` 和所选系统提示词的目录。默认 v1.2.2 协议允许每条轨迹调用工具三次。一轮可同时包含多个调用。`--max-turns` 控制模型交互轮数。
- `--base-url` 通常以 `/v1` 结尾，`--model` 须对应服务端的模型名称。`--sr-url` 可覆盖所选协议的完整超分地址 `executor.sr_endpoint`。
- `--limit N` 取前 N 条记录。`--output-dir` 下会追加写入 `rollout.jsonl`，并在每个样本的子目录保存裁剪图和 `trace.json`。新实验使用新目录；续跑时传入 `--resume` 跳过已记录的 ID。

论文比较了两种设置。**Direct** 模型只看原图，直接作答一次。**Agent** 模型在作答或停止前最多可放大三次。两种设置均采用贪心解码。复现论文的 Agent 推理设置时，启动 vLLM 使用 `GPU_MEM=0.85`，评测脚本传入 `--max-new-tokens 2048`。[评测条件](https://arxiv.org/pdf/2611.40816#page=14) · [表 14 的推理参数](https://arxiv.org/pdf/2611.40816#page=19)

## 答案与行为评分

规则评分对文本做归一化后检查相等或包含关系，选择题比较转为大写后的文本。语义评分需提供兼容 OpenAI 接口的裁判模型及端点。设置环境变量 `OPENAI_API_BASE`、`JUDGE_MODEL` 可提供对应默认值。远程端点还需设置 `OPENAI_API_KEY` 或传入 `--api-key`。仓库提供的裁判脚本直接判断预测与参考答案是否等价。论文使用 GPT-5.5 将 Aperture-580 中文开放题的答案判为等价、部分正确或不同，仅等价答案得分。每个请求包含问题、参考答案和模型预测。

```bash
python eval/summarize.py --rollout "$RUN/rollout.jsonl" --benchmark "$BENCH" --out "$RUN/summary.json"
python eval/behavior_metrics.py --rollout "$RUN/rollout.jsonl" --benchmark "$BENCH" \
  --iou 0.3 --out "$RUN/behavior.json"
# 将 JUDGE_MODEL 和 OPENAI_API_BASE 设为裁判服务的模型名和 API 地址。
python eval/judge_gpt.py --bench "$BENCH" --run "$RUN/rollout.jsonl" --out "$RUN/judge.json" \
  --api-base "$OPENAI_API_BASE" --model "$JUDGE_MODEL" --workers 8
```

汇总报告包括准确率、工具使用率和平均调用次数。行为统计默认读取 rollout 中的轨迹路径；如果移动了结果目录，传入 `--trace-root "$RUN"` 读取当前目录下的 `<sample_id>/trace.json`。裁判请求失败记为 null，另行统计。横向对比时应采用相同的评分方式。

| 分组 | 脚本计算的行为指标 |
| --- | --- |
| direct | 发起调用的样本比例 |
| necessary | 调用召回率、首框 IoU 命中样本比例、全部调用的框精度，以及在已调用样本中先失误后命中的比例 |
| multi | 调用至少两次且规则答案正确的比例 |
| stop | 终止动作为 `stop` 的比例 |

论文对 74 道 Stop 题单独核查弃答理由是否成立。受控恢复实验从 Aperture-580 的 Necessary 类和 ZoomBench 各选 150 道题。对同一道题，所有模型先看到相同的、偏离目标的裁剪。只有后续裁剪覆盖至少一半标注证据区域、且最终回答正确，才计为一次绝对恢复。[附录 B.1](https://arxiv.org/pdf/2611.40816#page=14)

## 提示词稳健性

构建五个协议目录，再让两个模型分别在相同样本和设置上运行。将 `BASE_MODEL` 和 `EVAL_MODEL` 设为模型服务 `$VLM` 上注册的名称；若分别部署，请分别传入对应 `--base-url`。[提示词清单及用途](../eval/prompt_robustness/README.zh-CN.md)

```bash
python eval/make_prompt_dirs.py --out outputs/prompt_dirs
for group in base model; do
  if [ "$group" = base ]; then served="$BASE_MODEL"; else served="$EVAL_MODEL"; fi
  for p in P0 P1 P2 P3 P4; do
    python eval/run_agent_eval.py --benchmark "$BENCH" --image-root "$IMAGES" \
      --protocol "outputs/prompt_dirs/$p" --base-url "$VLM" --model "$served" --sr-url "$SR" \
      --output-dir "outputs/robust/$group/$p" --workers 8
  done
done
python eval/prompt_robustness_stats.py --root outputs/robust --base base --model model \
  --held-out P1,P2,P3,P4 --seed 20260921 --boot 10000 --out outputs/robust/stats.json
```

统计脚本在每种提示词下取两个模型样本 ID 的交集，汇总所有样本与提示词配对的得分差值，并对这些配对做 bootstrap 以计算 95% 区间。各提示词使用相同完整样本时，总体效应等于各提示词效应的平均值。
