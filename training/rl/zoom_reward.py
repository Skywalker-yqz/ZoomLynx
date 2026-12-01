#!/usr/bin/env python3
"""Behaviour reward used by the M4 reinforcement-learning stage.

The reward combines answer correctness with two behavioural terms: whether the
model called the tool when the item requires observation, and whether it avoided
calls when the item can be answered directly. The weights are the defaults used
for the paper's M4 run and can be overridden from the command line.

Each sample provides:
  answer_correct  : float in {0, 1}, from the rule grader or the GPT judge
  requires_call   : bool, from the item's behaviour label
  n_calls         : int, number of executed tool calls
  stopped         : bool, whether the episode ended with action=stop
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def reward(sample: dict, w_answer: float, w_call: float, w_efficiency: float,
           w_stop: float) -> float:
    value = w_answer * float(sample.get("answer_correct", 0.0))
    requires = bool(sample.get("requires_call"))
    calls = int(sample.get("n_calls", 0))
    if requires:
        value += w_call * (1.0 if calls >= 1 else 0.0)
        value -= w_efficiency * max(0, calls - 3) * 0.1
    else:
        value -= w_efficiency * min(calls, 3) * 0.2
    if sample.get("should_stop"):
        value += w_stop * (1.0 if sample.get("stopped") else 0.0)
    return round(value, 4)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--w-answer", type=float, default=1.0)
    parser.add_argument("--w-call", type=float, default=0.3)
    parser.add_argument("--w-efficiency", type=float, default=0.2)
    parser.add_argument("--w-stop", type=float, default=0.2)
    args = parser.parse_args()

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with open(args.input, encoding="utf-8") as source, open(output, "w", encoding="utf-8") as sink:
        for line in source:
            if not line.strip():
                continue
            sample = json.loads(line)
            sample["reward"] = reward(sample, args.w_answer, args.w_call,
                                      args.w_efficiency, args.w_stop)
            sink.write(json.dumps(sample, ensure_ascii=False) + "\n")
            count += 1
    print(json.dumps({"input": args.input, "output": str(output), "rows": count}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
