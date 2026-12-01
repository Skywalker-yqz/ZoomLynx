#!/usr/bin/env python3
"""Run the ZoomLynx agent protocol on a JSONL benchmark.

Each benchmark row needs: ``sample_id``, ``image``, ``question``,
``reference_answer`` and ``question_type`` (``mcq`` or ``blank``). The script
talks to any OpenAI-compatible server that exposes the Qwen3-VL tool-calling
API, for example vLLM started with ``inference/serve_vllm.sh``.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import requests
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "inference"))
from zoom_sr_executor import ContractError, ZoomSRExecutor  # noqa: E402

DEFAULT_PROTOCOL = ROOT / "protocols/zoom_sr_v1_2_2_natural_causal_tool_turn"


def load_protocol(directory: Path) -> tuple[str, list[dict], dict]:
    protocol = json.loads((directory / "protocol.json").read_text(encoding="utf-8"))
    prompt_file = protocol.get("system_prompt_file", "system_prompt_zh.txt")
    system_prompt = (directory / prompt_file).read_text(encoding="utf-8")
    return system_prompt, [protocol["tool"]], protocol


def image_part(path: str | Path) -> dict[str, Any]:
    with Image.open(path) as opened:
        image = opened.convert("RGB")
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded}"}}


def chat(base_url: str, model: str, messages: list[dict], tools: list[dict],
         max_new_tokens: int, timeout: float = 600.0) -> dict:
    payload = {
        "model": model,
        "messages": messages,
        "tools": tools,
        "tool_choice": "auto",
        "temperature": 0.0,
        "max_tokens": max_new_tokens,
    }
    response = requests.post(f"{base_url.rstrip('/')}/chat/completions",
                             json=payload, timeout=timeout)
    response.raise_for_status()
    return response.json()["choices"][0]["message"]


def parse_terminal(content: str) -> dict | None:
    text = (content or "").strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        value = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) and value.get("action") in {"answer", "stop"} else None


def extract_answer(value: dict) -> str:
    match = re.search(r"<answer>([\s\S]*?)</answer>", str(value.get("answer", "")))
    return (match.group(1) if match else str(value.get("answer", ""))).strip()


def normalize(text: str) -> str:
    return re.sub(r"\s+", "", str(text)).lower().strip("。.,，;；:：")


def score_answer(question_type: str, reference: str, prediction: str) -> float:
    if question_type == "mcq":
        ref, pred = normalize(reference).upper(), normalize(prediction).upper()
        return 1.0 if pred == ref or (ref and ref in pred) else 0.0
    ref, pred = normalize(reference), normalize(prediction)
    return 1.0 if ref and (ref == pred or ref in pred) else 0.0


def run_one(row: dict, args: argparse.Namespace, system_prompt: str,
            tools: list[dict]) -> dict:
    sample_id = str(row["sample_id"])
    output_dir = Path(args.output_dir).resolve() / sample_id
    image_path = Path(row["image"])
    image_root = getattr(args, "image_root", None)
    if image_root is not None:
        image_path = Path(image_root) / image_path
    output_dir.mkdir(parents=True, exist_ok=True)
    executor = ZoomSRExecutor(
        image_path, output_dir,
        protocol_path=Path(args.protocol) / "protocol.json",
        sr_url=args.sr_url,
    )
    messages: list[dict] = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": [
            {"type": "text", "text": row["question"]},
            image_part(image_path),
        ]},
    ]
    calls, status, answer = 0, "max_turns", ""
    started = time.time()
    for _ in range(args.max_turns):
        message = chat(args.base_url, args.model, messages, tools, args.max_new_tokens)
        tool_calls = message.get("tool_calls") or []
        if tool_calls:
            messages.append({"role": "assistant", "content": message.get("content") or "",
                             "tool_calls": tool_calls})
            for call in tool_calls:
                calls += 1
                try:
                    arguments = json.loads(call["function"]["arguments"])
                except (KeyError, json.JSONDecodeError):
                    arguments = {}
                try:
                    result = executor.execute(arguments)
                    observation, images = result.content, result.image_paths
                except Exception as exc:  # noqa: BLE001 - the executor reports typed errors
                    observation = json.dumps({"status": "error", "message": str(exc)},
                                             ensure_ascii=False)
                    images = []
                content: list[dict] = [{"type": "text", "text": observation}]
                content.extend(image_part(path) for path in images)
                messages.append({"role": "user", "content": content})
            continue
        terminal = parse_terminal(message.get("content") or "")
        if terminal:
            status, answer = terminal["action"], extract_answer(terminal)
        else:
            status, answer = "invalid_terminal", message.get("content") or ""
        break
    score = score_answer(row.get("question_type", "blank"), row.get("reference_answer", ""), answer)
    trace = {"sample_id": sample_id, "messages": messages, "status": status, "answer": answer,
             "score": score, "n_tool_calls": calls, "elapsed_s": round(time.time() - started, 2)}
    (output_dir / "trace.json").write_text(json.dumps(trace, ensure_ascii=False, indent=1),
                                           encoding="utf-8")
    return {"sample_id": sample_id, "question_type": row.get("question_type"),
            "reference_answer": row.get("reference_answer"), "final_answer": answer,
            "score": score, "status": status, "n_tool_calls": calls,
            "elapsed_s": trace["elapsed_s"], "trace_path": str(output_dir / "trace.json")}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--benchmark", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--image-root", type=Path,
                        help="Base for relative benchmark image paths (default: working directory)")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    parser.add_argument("--model", default="zoomlynx")
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument("--sr-url", default=None, help="Override executor.sr_endpoint in the selected protocol")
    parser.add_argument("--max-turns", type=int, default=8)
    parser.add_argument("--max-new-tokens", type=int, default=1024)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()

    rows = [json.loads(line) for line in open(args.benchmark, encoding="utf-8") if line.strip()]
    if args.limit:
        rows = rows[: args.limit]
    system_prompt, tools, _ = load_protocol(Path(args.protocol))
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rollout_path = out_dir / "rollout.jsonl"
    done: set[str] = set()
    if args.resume and rollout_path.is_file():
        done = {json.loads(line)["sample_id"] for line in open(rollout_path, encoding="utf-8") if line.strip()}
    todo = [row for row in rows if str(row["sample_id"]) not in done]
    print(f"rows={len(rows)} todo={len(todo)}", flush=True)
    with ThreadPoolExecutor(max_workers=args.workers) as pool, \
            open(rollout_path, "a", encoding="utf-8") as handle:
        futures = [pool.submit(run_one, row, args, system_prompt, tools) for row in todo]
        for index, future in enumerate(futures, 1):
            handle.write(json.dumps(future.result(), ensure_ascii=False) + "\n")
            handle.flush()
            if index % 20 == 0:
                print(f"finished {index}/{len(todo)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
