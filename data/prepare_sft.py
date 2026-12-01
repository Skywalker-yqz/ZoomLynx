#!/usr/bin/env python3
"""Validate and normalise a ZoomLynx SFT file.

A training row follows the ms-swift multimodal schema:

    {
      "messages": [
        {"role": "system", "content": "..."},
        {"role": "user", "content": "<image>\\n<question>"},
        {"role": "assistant", "content": "{\\"name\\":\\"zoom_and_super_resolve\\",\\"arguments\\":{...}}",
         "loss": true},
        {"role": "tool_call", "content": "{\\"name\\":\\"zoom_and_super_resolve\\",\\"arguments\\":{...}}",
         "loss": true},
        {"role": "tool_response", "content": "{...}", "loss": false},
        {"role": "assistant", "content": "{\\"action\\":\\"answer\\",\\"answer\\":\\"<reasoning>...</reasoning><answer>...</answer>\\"}"}
      ],
      "images": ["/abs/original.jpg", "/abs/crop.png"],
      "loss": ...
    }

The script reports invalid rows instead of silently dropping them, optionally
resizes images above ``--max-pixels`` and writes a JSON report next to the
output file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from PIL import Image

TOOL_NAME = "zoom_and_super_resolve"
TERMINAL = re.compile(r"^<reasoning>[\s\S]*</reasoning><answer>[\s\S]+</answer>$")


def normalize_question(text: str) -> str:
    text = text.replace("<image>", " ")
    return re.sub(r"\s+", " ", text).strip()


def check_row(row: dict) -> list[str]:
    errors: list[str] = []
    messages = row.get("messages") or []
    if not messages or messages[0].get("role") != "system":
        errors.append("missing_system")
    images = row.get("images") or []
    placeholders = sum(str(message.get("content", "")).count("<image>") for message in messages)
    if placeholders != len(images):
        errors.append(f"placeholder_mismatch:{placeholders}!={len(images)}")
    for path in images:
        if not Path(path).is_file():
            errors.append(f"image_missing:{path}")
    for message in messages:
        role, content = message.get("role"), str(message.get("content", ""))
        if role in {"tool_call"} or (role == "assistant" and content.startswith("{")):
            try:
                value = json.loads(content)
            except json.JSONDecodeError:
                errors.append("toolcall_not_json")
                continue
            arguments = value.get("arguments")
            if arguments is not None:
                if value.get("name") != TOOL_NAME:
                    errors.append("unknown_tool")
                if set(arguments) != {"image_idx", "bbox_2d"}:
                    errors.append("bad_argument_keys")
                box = arguments.get("bbox_2d")
                if not (isinstance(box, list) and len(box) == 4 and
                        all(isinstance(v, int) and 0 <= v <= 1000 for v in box) and
                        box[0] < box[2] and box[1] < box[3]):
                    errors.append("bad_bbox")
    last = messages[-1] if messages else {}
    if last.get("role") != "assistant":
        errors.append("last_role_not_assistant")
    else:
        try:
            terminal = json.loads(str(last.get("content", "")))
            if terminal.get("action") not in {"answer", "stop"}:
                errors.append("bad_terminal_action")
            if not TERMINAL.match(str(terminal.get("answer", ""))):
                errors.append("bad_answer_tags")
        except json.JSONDecodeError:
            errors.append("terminal_not_json")
    return errors


def resize_if_needed(path: str, output_root: Path, max_pixels: int) -> str:
    with Image.open(path) as opened:
        image = opened.convert("RGB")
        width, height = image.size
        if width * height <= max_pixels:
            return path
        scale = (max_pixels / float(width * height)) ** 0.5
        image = image.resize((max(1, int(width * scale)), max(1, int(height * scale))), Image.LANCZOS)
        output_root.mkdir(parents=True, exist_ok=True)
        key = hashlib.sha1(path.encode()).hexdigest()[:20]
        target = output_root / f"{key}.jpg"
        if not target.is_file():
            image.save(target, format="JPEG", quality=88)
        return str(target)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--report", default="")
    parser.add_argument("--image-root", type=Path, help="resolve relative image paths under this directory")
    parser.add_argument("--max-pixels", type=int, default=0,
                        help="resize images above this pixel count (0 disables)")
    parser.add_argument("--keep-bad", action="store_true")
    args = parser.parse_args()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    resized_root = output_path.parent / "images_resized"
    if args.image_root is not None:
        resized_root = resized_root.absolute()
    report = Counter()
    kept, bad = 0, 0
    keys: set[tuple[str, str]] = set()
    with open(args.input, encoding="utf-8") as source, open(output_path, "w", encoding="utf-8") as sink:
        for line in source:
            if not line.strip():
                continue
            row = json.loads(line)
            if args.image_root is not None and row.get("images"):
                row["images"] = [
                    path if Path(path).is_absolute() else str((args.image_root / path).absolute())
                    for path in row["images"]
                ]
            errors = check_row(row)
            if args.max_pixels:
                row["images"] = [resize_if_needed(path, resized_root, args.max_pixels)
                                 for path in row.get("images") or []]
            question = next((normalize_question(m["content"]) for m in row.get("messages", [])
                             if m.get("role") == "user"), "")
            image = (row.get("images") or [""])[0]
            key = (image, question)
            if key in keys:
                errors.append("duplicate_row")
            keys.add(key)
            if errors and not args.keep_bad:
                bad += 1
                for error in errors:
                    report[error.split(":")[0]] += 1
                continue
            sink.write(json.dumps(row, ensure_ascii=False) + "\n")
            kept += 1
    summary = {"input": args.input, "output": str(output_path), "kept": kept, "rejected": bad,
               "errors": dict(report)}
    report_path = Path(args.report) if args.report else output_path.with_suffix(".report.json")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0 if kept else 1


if __name__ == "__main__":
    raise SystemExit(main())
