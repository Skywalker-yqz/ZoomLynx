#!/usr/bin/env python3
"""Behavioural metrics for Aperture-600 and similar behaviour-labelled benchmarks.

Reads a rollout file and the matching benchmark file, and computes quantities
that depend on what the agent did rather than on what it answered:

  over_call_rate      share of direct items where the model still calls
  necessary_recall    share of necessary items with at least one call
  first_crop_hit      share of necessary items whose first crop reaches IoU >= threshold
  call_precision      share of calls on necessary items whose box reaches IoU >= threshold
  multi_hit           share of multi items with at least two calls and a correct answer
  stop_quality        share of stop items that end with action=stop
  recovery_rate       share of called necessary items where a later crop recovers a first miss

The benchmark needs ``bucket`` (or ``primary_type``) and ``oracle_region_0_1000``
columns. Traces are read from ``trace_path`` and must contain the tool calls.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path


def iou(a, b) -> float:
    if not a or not b:
        return 0.0
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    iw = max(0.0, min(ax2, bx2) - max(ax1, bx1))
    ih = max(0.0, min(ay2, by2) - max(ay1, by1))
    inter = iw * ih
    union = (ax2 - ax1) * (ay2 - ay1) + (bx2 - bx1) * (by2 - by1) - inter
    return inter / union if union > 0 else 0.0


def boxes(trace_path: str | Path) -> list[list[int]]:
    try:
        trace = json.load(open(trace_path, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    result = []
    for message in trace.get("messages", []):
        for call in message.get("tool_calls") or []:
            try:
                value = json.loads(call["function"]["arguments"])
            except (KeyError, json.JSONDecodeError):
                continue
            box = value.get("bbox_2d")
            if isinstance(box, list) and len(box) == 4:
                result.append(box)
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rollout", required=True)
    parser.add_argument("--benchmark", required=True)
    parser.add_argument("--trace-root", type=Path, help="Relocated directory containing <sample_id>/trace.json")
    parser.add_argument("--iou", type=float, default=0.3)
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    with open(args.benchmark, encoding="utf-8") as handle:
        items = (json.loads(line) for line in handle if line.strip())
        bench = {str(item["sample_id"]): item for item in items}
    rows = [json.loads(line) for line in open(args.rollout, encoding="utf-8") if line.strip()]
    stats = defaultdict(lambda: defaultdict(float))
    for row in rows:
        item = bench.get(str(row["sample_id"]))
        if not item:
            continue
        bucket = item.get("bucket") or item.get("primary_type") or "all"
        trace_path = row.get("trace_path")
        if args.trace_root is not None:
            trace_path = args.trace_root / str(row["sample_id"]) / "trace.json"
        calls = boxes(trace_path) if trace_path else []
        region = item.get("oracle_region_0_1000")
        first_hit = bool(calls and region and iou(calls[0], region) >= args.iou)
        any_hit = bool(region and any(iou(box, region) >= args.iou for box in calls))
        correct = float(row.get("score", 0))
        s = stats[bucket]
        s["n"] += 1
        s["correct"] += correct
        s["calls"] += len(calls)
        if bucket == "direct":
            s["over_call"] += 1.0 if calls else 0.0
        if bucket == "necessary":
            s["called"] += 1.0 if calls else 0.0
            s["first_hit"] += 1.0 if first_hit else 0.0
        if bucket == "multi":
            s["multi_hit"] += 1.0 if (len(calls) >= 2 and correct) else 0.0
        if bucket == "stop":
            s["stopped"] += 1.0 if row.get("status") == "stop" else 0.0
        if bucket == "necessary" and calls:
            s["call_precision_num"] += sum(1 for box in calls if region and iou(box, region) >= args.iou)
            s["call_precision_den"] += len(calls)
        if bucket == "necessary" and calls and not first_hit and any_hit:
            s["recovered"] += 1.0

    def ratio(s, key, denominator):
        return round(s[key] / s[denominator], 4) if s[denominator] else None

    summary = {}
    for bucket, s in sorted(stats.items()):
        summary[bucket] = {
            "n": int(s["n"]),
            "accuracy": ratio(s, "correct", "n"),
            "mean_calls": round(s["calls"] / s["n"], 3) if s["n"] else None,
        }
    if "direct" in stats:
        summary["direct"]["over_call_rate"] = ratio(stats["direct"], "over_call", "n")
    if "necessary" in stats:
        s = stats["necessary"]
        summary["necessary"].update({
            "recall": ratio(s, "called", "n"),
            "first_crop_hit": ratio(s, "first_hit", "n"),
            "call_precision": ratio(s, "call_precision_num", "call_precision_den"),
            "recovery_rate": ratio(s, "recovered", "called"),
        })
    if "multi" in stats:
        summary["multi"]["multi_hit"] = ratio(stats["multi"], "multi_hit", "n")
    if "stop" in stats:
        summary["stop"]["stop_quality"] = ratio(stats["stop"], "stopped", "n")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    if args.out:
        Path(args.out).write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
