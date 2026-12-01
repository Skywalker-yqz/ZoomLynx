#!/usr/bin/env python3
"""Build a DPO file from preference triples.

Input JSONL rows contain a prompt conversation, a chosen completion and a
rejected completion:

    {"messages": [{"role": "system", ...}, {"role": "user", "content": "<image>\\n..."}],
     "images": ["/abs/original.jpg"],
     "chosen": "{\\"action\\":\\"answer\\",...}",
     "rejected": "{\\"action\\":\\"answer\\",...}"}

The output follows the ms-swift DPO convention: the chosen completion is the
last assistant message of ``messages`` and the rejected completion is stored in
``rejected_response``. Rows whose chosen and rejected strings are identical are
rejected because the DPO loss is undefined for them.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--report", default="")
    parser.add_argument("--image-root", type=Path, help="resolve relative image paths under this directory")
    args = parser.parse_args()

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    stats = Counter()
    with open(args.input, encoding="utf-8") as source, open(output, "w", encoding="utf-8") as sink:
        for line in source:
            if not line.strip():
                continue
            row = json.loads(line)
            chosen = row.pop("chosen", None)
            rejected = row.pop("rejected", None)
            if not chosen or not rejected:
                stats["missing_side"] += 1
                continue
            if chosen.strip() == rejected.strip():
                stats["identical_pair"] += 1
                continue
            if not (row.get("images") or []):
                stats["missing_image"] += 1
                continue
            if args.image_root is not None and row.get("images"):
                row["images"] = [
                    path if Path(path).is_absolute() else str((args.image_root / path).absolute())
                    for path in row["images"]
                ]
            messages = row.get("messages") or []
            messages.append({"role": "assistant", "content": chosen})
            row["messages"] = messages
            row["rejected_response"] = rejected
            sink.write(json.dumps(row, ensure_ascii=False) + "\n")
            stats["kept"] += 1
    summary = {"input": args.input, "output": str(output), **stats}
    report_path = Path(args.report) if args.report else output.with_suffix(".report.json")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0 if stats["kept"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
