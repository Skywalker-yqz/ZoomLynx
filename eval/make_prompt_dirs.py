#!/usr/bin/env python3
"""Create one runnable protocol directory per prompt-robustness prompt.

``eval/run_agent_eval.py --protocol`` expects a directory with ``protocol.json``
and the system prompt file named by that protocol. This script copies the base
protocol and writes each P* file as the system prompt, so the five prompts can be
run with identical tool schema and budget.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "protocols/zoom_sr_v1_2_2_natural_causal_tool_turn"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(ROOT / "outputs/prompt_dirs"))
    parser.add_argument("--base", default=str(BASE))
    parser.add_argument("--prompt-dir", type=Path, default=ROOT / "eval/prompt_robustness")
    args = parser.parse_args()

    base = Path(args.base)
    protocol = json.loads((base / "protocol.json").read_text(encoding="utf-8"))
    out_root = Path(args.out)
    prompt_name = Path(protocol.get("system_prompt_file", "system_prompt_zh.txt"))
    if prompt_name.is_absolute() or ".." in prompt_name.parts:
        parser.error("system_prompt_file must be a path within the protocol directory")
    prompt_files = sorted(args.prompt_dir.glob("P*.txt"))
    if not prompt_files:
        parser.error(f"No P*.txt prompts found in {args.prompt_dir}")
    for prompt_file in prompt_files:
        name = prompt_file.stem.split("_")[0]
        target = out_root / name
        target.mkdir(parents=True, exist_ok=True)
        shutil.copy2(base / "protocol.json", target / "protocol.json")
        (target / prompt_name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(prompt_file, target / prompt_name)
        print(f"{name}: {prompt_file.name} -> {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
