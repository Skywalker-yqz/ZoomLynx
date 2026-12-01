#!/usr/bin/env python3
"""Summarise a rollout file: accuracy, tool behaviour and per-bucket breakdown."""
from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rollout", required=True)
    parser.add_argument("--benchmark", default="")
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    rows = load(Path(args.rollout))
    buckets: dict[str, str] = {}
    if args.benchmark:
        for row in load(Path(args.benchmark)):
            buckets[str(row["sample_id"])] = str(row.get("bucket") or row.get("primary_type") or "all")

    total = len(rows)
    correct = sum(row.get("score", 0) for row in rows)
    tool_rows = sum(1 for row in rows if row.get("n_tool_calls", 0) > 0)
    calls = sum(row.get("n_tool_calls", 0) for row in rows)
    by_bucket: dict[str, list[float]] = collections.defaultdict(list)
    for row in rows:
        by_bucket[buckets.get(str(row["sample_id"]), "all")].append(row.get("score", 0))

    summary = {
        "items": total,
        "accuracy": round(correct / total, 4) if total else 0.0,
        "tool_rate": round(tool_rows / total, 4) if total else 0.0,
        "mean_calls": round(calls / total, 3) if total else 0.0,
        "buckets": {name: {"n": len(values), "accuracy": round(sum(values) / len(values), 4)}
                    for name, values in sorted(by_bucket.items())},
    }
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    if args.out:
        Path(args.out).write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
