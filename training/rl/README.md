# Optional M4 reinforcement learning

**English** · [简体中文](README.zh-CN.md)

The paper’s M4 starts from the same M2 (SFT) checkpoint as DPO. Set `MODEL` explicitly below to override the template’s M3 default. Use the behaviour reward script to score labelled rollouts and the GSPO launcher to start a run with VERL.

## Score behaviour

Each input row for the offline scorer supplies `answer_correct` (0 or 1), `requires_call` (boolean), `n_calls` (integer), `should_stop` and `stopped` (booleans). For [evaluation records](../../docs/EVAL.md), take `answer_correct` from `score` or the chosen judge, `n_calls` from `n_tool_calls`, and `stopped` from `status == "stop"`. Join the item labels `requires_call` and `should_stop` by `sample_id`.

```bash
python training/rl/zoom_reward.py --input /path/to/labelled_rollouts.jsonl \
  --output outputs/scored.jsonl
```

The output preserves the row fields and adds `reward`. The coefficients are configurable with `--w-answer`, `--w-call`, `--w-efficiency` and `--w-stop`.

## Launch with VERL

The bundled config reads the prompt from the `question` field and the image from the `image` field of your training and validation records.

```bash
MODEL=/path/to/m2_merged TRAIN_FILES=/path/to/train.jsonl VAL_FILES=/path/to/val.jsonl \
  OUTPUT=/path/to/checkpoints PYTHON_BIN=/path/to/verl-env/bin/python \
  NNODES=1 NPROC=8 bash training/rl/run_gspo.sh
```

| Setting | Destination |
| --- | --- |
| `MODEL`, `TRAIN_FILES`, `VAL_FILES` | Model directory and training/validation file paths. The bundled YAML reads these environment variables into `actor_rollout_ref.model.path`, `data.train_files` and `data.val_files`. |
| `OUTPUT` | Sets `trainer.default_local_dir` when supplied. Choose a shared absolute path for distributed training. |
| `PYTHON_BIN` | Interpreter that imports `verl.trainer.main_ppo`. Defaults to `python3` on PATH. |
| `CONFIG` | Custom VERL YAML. The launcher resolves relative paths from your shell directory. A custom config controls its own model and data fields. |
| `NNODES`, `NPROC`, `CUDA_VISIBLE_DEVICES` | Node count, GPUs per node and visible devices. |

Additional Hydra overrides are forwarded as individual arguments, for example `bash training/rl/run_gspo.sh 'trainer.save_freq=25'`. The bundled configuration selects GSPO, a rollout group of eight, KL coefficient 0.01 and a maximum response length of 4,096 tokens. See the [configuration](gspo_config.yaml) for all trainer settings.
