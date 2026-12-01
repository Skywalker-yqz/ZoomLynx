# Evaluation

**English** · [简体中文](EVAL.zh-CN.md)

Run these examples from the repository root with a running model endpoint and SR service. [Serving and inference](../inference/README.md)

## Inputs and generation

Provide one JSON object per line. Use a unique sample ID suitable for a directory name. The rule scorer reads `reference_answer` and `question_type`. Behaviour reports can also read `bucket` (or `primary_type`) and an oracle box in 0–1000 coordinates. [Benchmark format](../data/benchmarks/README.md)

```json
{"sample_id":"example_01","image":"scene.png","question":"What is on the sign?","reference_answer":"OPEN","question_type":"blank","bucket":"necessary","oracle_region_0_1000":[100,200,400,500]}
```

| Evaluation set | Items | Answer type |
| --- | ---: | --- |
| ZoomBench | 845 | 621 multiple-choice, 224 fill-in |
| Aperture-580 | 580 | Fill-in, behaviour labels |
| HR-Bench 4K / 8K | 800 each | Multiple-choice |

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

- `--image-root` anchors relative image paths. Without it, relative paths use the working directory. Absolute image paths are used directly.
- `--protocol` selects a directory with `protocol.json` and its named system prompt. The default v1.2.2 protocol grants three tool calls per episode. A model turn can contain several calls. `--max-turns` limits model turns.
- `--base-url` ends in `/v1`, and `--model` is the name served by that endpoint. `--sr-url` overrides the full `executor.sr_endpoint` URL in the chosen protocol.
- `--limit N` evaluates the first N input rows. `--output-dir` receives `rollout.jsonl` plus a directory per sample containing crops and `trace.json`. Output appends to the rollout. Use a fresh directory for a new experiment or pass `--resume` to skip IDs already recorded there.

The paper evaluates two settings. In **Direct**, the model answers once from the original image. In **Agent**, it can zoom up to three times before answering or stopping. Both use greedy decoding. For the paper’s Agent settings, start vLLM with `GPU_MEM=0.85` and pass `--max-new-tokens 2048` to the runner. [Evaluation conditions](https://arxiv.org/pdf/2611.40816#page=14) · [Serving parameters, Table 14](https://arxiv.org/pdf/2611.40816#page=19)

## Scores and traces

The rule scorer normalizes answers and checks equality or containment. Multiple-choice references use the uppercased text. For a semantic judgement, supply an OpenAI-compatible judge endpoint and model. The endpoint and model default to `OPENAI_API_BASE` and `JUDGE_MODEL` when these are set. A remote endpoint requires `OPENAI_API_KEY` or `--api-key`. The bundled judge returns a binary decision on whether the prediction is equivalent to the reference. For open-ended Chinese answers on Aperture-580, the paper used GPT-5.5 to assign one of three labels (equivalent, partial, or different). Only equivalent answers received credit. Each request includes the question, reference answer and prediction.

```bash
python eval/summarize.py --rollout "$RUN/rollout.jsonl" --benchmark "$BENCH" --out "$RUN/summary.json"
python eval/behavior_metrics.py --rollout "$RUN/rollout.jsonl" --benchmark "$BENCH" \
  --iou 0.3 --out "$RUN/behavior.json"
# Set JUDGE_MODEL and OPENAI_API_BASE to the served judge name and its API base.
python eval/judge_gpt.py --bench "$BENCH" --run "$RUN/rollout.jsonl" --out "$RUN/judge.json" \
  --api-base "$OPENAI_API_BASE" --model "$JUDGE_MODEL" --workers 8
```

Summary reports accuracy, tool-use rate and mean calls. The behaviour script reads the recorded trace paths. If the run tree has moved, add `--trace-root "$RUN"` to select its current `<sample_id>/trace.json` files. Judge failures are recorded as null and reported separately. Compare results obtained with the same grader.

| Bucket | Behaviour reported by the script |
| --- | --- |
| direct | Fraction of items where a call was made |
| necessary | Call recall, first-box IoU hit per item, precision over calls, and first miss followed by a hit per called item |
| multi | Fraction with at least two calls and a correct rule-scored answer |
| stop | Fraction with terminal action `stop` |

In the paper, a separate audit checks whether abstention is justified on the 74 Stop questions. A controlled recovery test uses 150 Necessary questions from Aperture-580 and 150 questions from ZoomBench. Each model receives the same faulty first crop for a given question. Absolute recovery requires a later crop that covers at least half the annotated evidence region and a correct final answer. [Appendix B.1](https://arxiv.org/pdf/2611.40816#page=14)

## Prompt robustness

Build the five protocol directories, then evaluate both served models with identical items and settings. Set `BASE_MODEL` and `EVAL_MODEL` to names available on `$VLM`. Use the appropriate `--base-url` for each if they run separately. [Prompt files and roles](../eval/prompt_robustness/README.md)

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

The statistics script intersects the sample IDs for each prompt. It pools the paired score differences across the selected prompts and bootstraps the sample–prompt pairs for its 95% interval. With complete common samples the pooled effect equals the mean of the prompt-level effects.
