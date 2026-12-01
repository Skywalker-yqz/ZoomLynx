#!/usr/bin/env python3
"""Run one image through the ZoomLynx agent loop and print the trace.

The script uses the same executor, prompt and terminal parser as training and
benchmark evaluation, so a demo case is directly comparable to the benchmark
runs.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "inference"))
sys.path.insert(0, str(ROOT / "eval"))

from run_agent_eval import (  # noqa: E402
    DEFAULT_PROTOCOL, chat, extract_answer, image_part, load_protocol, parse_terminal,
)
from zoom_sr_executor import ZoomSRExecutor  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", required=True)
    parser.add_argument("--question", required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    parser.add_argument("--model", default="zoomlynx")
    parser.add_argument("--sr-url", default=None, help="Override executor.sr_endpoint in the selected protocol")
    parser.add_argument("--output-dir", default="outputs/demo")
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument("--max-turns", type=int, default=8)
    parser.add_argument("--max-new-tokens", type=int, default=1024)
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    system_prompt, tools, _ = load_protocol(Path(args.protocol))
    executor = ZoomSRExecutor(args.image, output_dir,
                              protocol_path=Path(args.protocol) / "protocol.json",
                              sr_url=args.sr_url)
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": [
            {"type": "text", "text": args.question},
            image_part(args.image),
        ]},
    ]
    for turn in range(1, args.max_turns + 1):
        message = chat(args.base_url, args.model, messages, tools, args.max_new_tokens)
        tool_calls = message.get("tool_calls") or []
        if tool_calls:
            messages.append({"role": "assistant", "content": message.get("content") or "",
                             "tool_calls": tool_calls})
            for call in tool_calls:
                arguments = json.loads(call["function"]["arguments"])
                result = executor.execute(arguments)
                print(f"[turn {turn}] call {call['function']['name']} {arguments}")
                print(f"[turn {turn}] observation {result.content[:300]}")
                content = [{"type": "text", "text": result.content}]
                content.extend(image_part(path) for path in result.image_paths)
                messages.append({"role": "user", "content": content})
            continue
        terminal = parse_terminal(message.get("content") or "")
        if terminal:
            print(f"[turn {turn}] action={terminal['action']}")
            print(f"answer: {extract_answer(terminal)}")
            (output_dir / "trace.json").write_text(
                json.dumps({"messages": messages, "terminal": terminal}, ensure_ascii=False, indent=1),
                encoding="utf-8")
            return 0
        print(f"[turn {turn}] invalid terminal: {message.get('content')}")
        return 1
    print("max turns reached without a terminal response")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
