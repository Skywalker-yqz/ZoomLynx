# 可选 M4 强化学习

[English](README.md) · **简体中文**

论文中的 M4 从与 DPO 相同的 M2（SFT）开始。下面显式设置 MODEL，以覆盖模板中 M3 的默认路径。使用行为奖励脚本为带标签的 rollout 评分，并使用 GSPO 启动器调用 VERL。

## 计算行为奖励

离线评分器的每一行需要 `answer_correct`（0 或 1）、`requires_call`（布尔值）、`n_calls`（整数）、`should_stop` 和 `stopped`（布尔值）。对于[评测记录](../../docs/EVAL.zh-CN.md)，从 `score` 或所选裁判获取 `answer_correct`，从 `n_tool_calls` 获取 `n_calls`，用 `status == "stop"` 判断 `stopped`。通过 `sample_id` 关联每个条目的 `requires_call` 和 `should_stop` 标签。

```bash
python training/rl/zoom_reward.py --input /path/to/labelled_rollouts.jsonl \
  --output outputs/scored.jsonl
```

输出保留原有字段并添加 `reward`。可通过 `--w-answer`、`--w-call`、`--w-efficiency` 和 `--w-stop` 调整权重。

## 启动 VERL

随附配置从训练和验证记录的 `question` 字段读取问题，从 `image` 字段读取图片。

```bash
MODEL=/path/to/m2_merged TRAIN_FILES=/path/to/train.jsonl VAL_FILES=/path/to/val.jsonl \
  OUTPUT=/path/to/checkpoints PYTHON_BIN=/path/to/verl-env/bin/python \
  NNODES=1 NPROC=8 bash training/rl/run_gspo.sh
```

| 参数 | 传递位置 |
| --- | --- |
| `MODEL`、`TRAIN_FILES`、`VAL_FILES` | 模型目录、训练文件及验证文件路径。随附 YAML 将这些环境变量读入 `actor_rollout_ref.model.path`、`data.train_files`、`data.val_files`。 |
| `OUTPUT` | 设置后传给 `trainer.default_local_dir`；分布式训练请用共享绝对路径。 |
| `PYTHON_BIN` | 导入 `verl.trainer.main_ppo` 的解释器，默认从 PATH 查找 `python3`。 |
| `CONFIG` | 自定义 VERL YAML。启动器从调用命令时的目录解析相对配置路径。自定义配置自行管理模型和数据字段。 |
| `NNODES`、`NPROC`、`CUDA_VISIBLE_DEVICES` | 节点数、每节点 GPU 数及可见设备。 |

可追加 Hydra 覆盖参数，例如 `bash training/rl/run_gspo.sh 'trainer.save_freq=25'`。随附配置选用 GSPO，每组 8 个 rollout、KL 系数 0.01、最大响应长度 4,096 个 token。完整参数见[配置文件](gspo_config.yaml)。
