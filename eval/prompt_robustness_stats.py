#!/usr/bin/env python3
"""Paired statistics for the prompt-robustness experiment.

Expects one rollout file per (model, prompt):
    <root>/<model>/<prompt>/rollout.jsonl

Reported quantities follow the paper:
  effect(P) = acc(model, P) - acc(base, P), paired by sample_id
  primary   = mean over the held-out prompts
  95% CI    = paired bootstrap over (sample, prompt) pairs
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path


def load(path: Path) -> dict[str, float]:
    rows = [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]
    return {str(row["sample_id"]): float(row.get("score", 0)) for row in rows}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--model", default="model")
    parser.add_argument("--base", default="base")
    parser.add_argument("--held-out", default="P1,P2,P3,P4")
    parser.add_argument("--seed", type=int, default=20260921)
    parser.add_argument("--boot", type=int, default=10000)
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    root = Path(args.root)
    prompts = [p.strip() for p in args.held_out.split(",")]
    per_prompt: dict[str, dict] = {}
    pairs: list[tuple[float, float]] = []
    for prompt in prompts:
        model = load(root / args.model / prompt / "rollout.jsonl")
        base = load(root / args.base / prompt / "rollout.jsonl")
        ids = sorted(set(model) & set(base))
        diffs = [model[i] - base[i] for i in ids]
        pairs.extend((model[i], base[i]) for i in ids)
        effect = sum(diffs) / len(diffs)
        win = sum(1 for d in diffs if d > 0)
        loss = sum(1 for d in diffs if d < 0)
        per_prompt[prompt] = {"n": len(ids), "effect": round(effect, 4),
                              "win": win, "loss": loss, "tie": len(ids) - win - loss}

    rng = random.Random(args.seed)
    means = []
    for _ in range(args.boot):
        sample = [pairs[rng.randrange(len(pairs))] for _ in range(len(pairs))]
        means.append(sum(m - b for m, b in sample) / len(sample))
    means.sort()
    low, high = means[int(0.025 * len(means))], means[int(0.975 * len(means)) - 1]
    pooled = sum(m - b for m, b in pairs) / len(pairs)
    summary = {"per_prompt": per_prompt, "pooled_effect": round(pooled, 4),
               "ci95": [round(low, 4), round(high, 4)], "pairs": len(pairs),
               "bootstrap": args.boot, "seed": args.seed}
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    if args.out:
        Path(args.out).write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
