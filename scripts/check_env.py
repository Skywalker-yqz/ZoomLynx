#!/usr/bin/env python3
"""Check that the H800 environment has everything ZoomLynx needs."""
from __future__ import annotations

import importlib
import json
import shutil
import sys


def version(module: str) -> str:
    try:
        imported = importlib.import_module(module)
    except ImportError:
        return "missing"
    return getattr(imported, "__version__", "unknown")


def main() -> int:
    report = {
        "python": sys.version.split()[0],
        "torch": version("torch"),
        "transformers": version("transformers"),
        "vllm": version("vllm"),
        "peft": version("peft"),
        "deepspeed": version("deepspeed"),
        "flash_attn": version("flash_attn"),
        "swift": version("swift"),
        "PIL": version("PIL"),
        "requests": version("requests"),
    }
    try:
        import torch

        report["cuda_available"] = torch.cuda.is_available()
        report["cuda_version"] = torch.version.cuda
        report["gpus"] = [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]
    except ImportError:
        report["cuda_available"] = False
    report["nvidia_smi"] = shutil.which("nvidia-smi") is not None
    print(json.dumps(report, indent=1))

    problems = []
    if report["torch"] == "missing":
        problems.append("torch is missing")
    if not report.get("cuda_available"):
        problems.append("CUDA is not available")
    if report["vllm"] == "missing":
        problems.append("vllm is missing")
    if report["swift"] == "missing":
        problems.append("ms-swift is missing")
    if problems:
        print("PROBLEMS: " + ", ".join(problems), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
