from __future__ import annotations

import argparse
import asyncio
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import FastAPI, Response, status

from .schemas import ErrorInfo, HealthResponse, RequestInfo, SRRequest, SRResponse, TimingInfo
from .wrapper import DEFAULT_MODEL_DIR, RuntimeConfig, SRRuntime


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Serve Real-ESRGAN (x2/x4/x8) as a super-resolution tool.")
    parser.add_argument("--model-dir", default=os.environ.get("SR_MODEL_DIR") or str(DEFAULT_MODEL_DIR))
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=9049)
    parser.add_argument("--device", default=os.environ.get("DEVICE", "cuda"))
    parser.add_argument("--dtype", default=os.environ.get("DTYPE", "fp16"), choices=["fp16", "fp32"])
    parser.add_argument("--max-concurrency", type=int, default=1)
    parser.add_argument("--max-queue-size", type=int, default=256)
    parser.add_argument("--max-input-side", type=int, default=1024)
    parser.add_argument("--log-jsonl", default="logs/sr_server.jsonl")
    parser.add_argument("--eager-load", action="store_true",
                        help="load Real-ESRGAN weights at startup (not needed for method=lanczos)")
    return parser.parse_args()


def create_app(args: argparse.Namespace) -> FastAPI:
    runtime = SRRuntime(
        RuntimeConfig(
            model_dir=Path(args.model_dir).expanduser().resolve(),
            device=args.device,
            half=args.dtype == "fp16",
            max_input_side=args.max_input_side,
        )
    )
    semaphore = asyncio.Semaphore(args.max_concurrency)
    executor = ThreadPoolExecutor(max_workers=args.max_concurrency)
    log_path = Path(args.log_jsonl)
    if not log_path.is_absolute():
        log_path = Path.cwd() / log_path
    log_path.parent.mkdir(parents=True, exist_ok=True)

    app = FastAPI(title="Zoom-VLM Real-ESRGAN Server")
    app.state.runtime = runtime
    app.state.args = args

    def log_row(row: dict[str, Any]) -> None:
        safe = dict(row)
        if safe.get("request"):
            safe["request"] = {k: v for k, v in safe["request"].items()}
        if safe.get("result"):
            # do not log the full base64 payload
            safe["result"] = {k: v for k, v in safe["result"].items() if k != "image"}
        with log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(safe, ensure_ascii=False) + "\n")

    async def run_sr(req: SRRequest) -> SRResponse:
        queued_start = time.perf_counter()
        try:
            if req.queue_timeout_s is None:
                await semaphore.acquire()
            else:
                await asyncio.wait_for(semaphore.acquire(), timeout=req.queue_timeout_s)
        except asyncio.TimeoutError:
            queue_ms = (time.perf_counter() - queued_start) * 1000.0
            response = SRResponse(
                ok=False,
                request=RequestInfo(id=req.request_id, scale=req.scale, method=req.method, metadata=req.metadata),
                error=ErrorInfo(type="queue_timeout", message=f"Waited {queue_ms:.1f} ms for worker slot."),
                timing=TimingInfo(queue_ms=queue_ms),
            )
            log_row(response.model_dump())
            return response

        queue_ms = (time.perf_counter() - queued_start) * 1000.0
        try:
            loop = asyncio.get_running_loop()
            response = await loop.run_in_executor(executor, runtime.upscale, req, queue_ms)
            log_row(response.model_dump())
            return response
        finally:
            semaphore.release()

    @app.on_event("startup")
    def startup() -> None:
        if args.eager_load:
            runtime.load()

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(
            ok=True,
            pid=os.getpid(),
            model_dir=str(runtime.config.model_dir),
            device=args.device,
            dtype=args.dtype,
            loaded=runtime.loaded,
            scales=sorted(runtime.models) if runtime.loaded else [],
        )

    @app.get("/config")
    def get_config() -> dict[str, Any]:
        return {
            "model_dir": str(runtime.config.model_dir),
            "device": args.device,
            "dtype": args.dtype,
            "max_concurrency": args.max_concurrency,
            "max_queue_size": args.max_queue_size,
            "log_jsonl": str(log_path),
            **runtime.config_summary(),
        }

    @app.post("/v1/sr/upscale", response_model=SRResponse, response_model_exclude_none=True)
    async def upscale(req: SRRequest, response: Response) -> SRResponse:
        out = await run_sr(req)
        if not out.ok:
            if out.error and out.error.type == "queue_timeout":
                response.status_code = status.HTTP_429_TOO_MANY_REQUESTS
            elif out.error and out.error.type == "bad_image":
                response.status_code = status.HTTP_400_BAD_REQUEST
            else:
                response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return out

    return app


def main() -> None:
    args = parse_args()
    uvicorn.run(create_app(args), host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()
