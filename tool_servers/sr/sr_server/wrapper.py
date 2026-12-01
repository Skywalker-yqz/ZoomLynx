"""Real-ESRGAN runtime: loads x2/x4/x8 RRDBNet checkpoints and upscales images."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
from PIL import Image

from .rrdbnet import RRDBNet
from .schemas import ErrorInfo, RequestInfo, SRRequest, SRResponse, SRResult, TimingInfo

DEFAULT_MODEL_DIR = Path(
    os.environ.get("SR_MODEL_DIR")
    or os.environ.get("REALESRGAN_DIR")
    or Path(__file__).resolve().parents[3] / "weights/RealESRGAN"
)
WEIGHT_FILES = {2: "RealESRGAN_x2.pth", 4: "RealESRGAN_x4.pth", 8: "RealESRGAN_x8.pth"}


@dataclass
class RuntimeConfig:
    model_dir: Path = DEFAULT_MODEL_DIR
    device: str = "cuda"
    half: bool = True
    max_input_side: int = 1024  # zoom crops are <=448px short side; 1024 is generous headroom


class SRRuntime:
    def __init__(self, config: RuntimeConfig) -> None:
        self.config = config
        self.models: dict[int, RRDBNet] = {}
        self.loaded = False
        torch.set_num_threads(1)

    def load(self) -> None:
        if self.loaded:
            return
        if self.config.device.startswith("cuda") and not torch.cuda.is_available():
            raise RuntimeError("CUDA requested but not available")
        for scale, fname in WEIGHT_FILES.items():
            weight_path = self.config.model_dir / fname
            if not weight_path.is_file():
                raise FileNotFoundError(f"missing SR weights: {weight_path}")
            model = RRDBNet(scale=scale)
            state = torch.load(weight_path, map_location="cpu", weights_only=True)
            model.load_state_dict(state, strict=True)
            model.eval()
            model.to(self.config.device)
            if self.config.half:
                model.half()
            self.models[scale] = model
        self.loaded = True

    def upscale(self, req: SRRequest, queue_ms: float = 0.0) -> SRResponse:
        started = time.perf_counter()
        info = RequestInfo(id=req.request_id, scale=req.scale, method=req.method, metadata=req.metadata)

        def fail(err_type: str, message: str) -> SRResponse:
            return SRResponse(
                ok=False,
                request=info,
                error=ErrorInfo(type=err_type, message=message),
                timing=TimingInfo(latency_ms=(time.perf_counter() - started) * 1000.0, queue_ms=queue_ms),
            )

        if not self.loaded and req.method == "realesrgan":
            self.load()

        from common.image_utils import BadImageError, decode_image, encode_image_data_url

        try:
            img = decode_image(req.image, max_side=self.config.max_input_side)
        except BadImageError as exc:
            return fail("bad_image", str(exc))

        info.input_size = [img.width, img.height]

        model_start = time.perf_counter()
        if req.method == "lanczos":
            sr_img = img.resize((img.width * req.scale, img.height * req.scale), Image.LANCZOS)
        else:
            model = self.models[req.scale]
            try:
                with torch.inference_mode():
                    arr = np.asarray(img, dtype=np.float32) / 255.0
                    tensor = torch.from_numpy(arr.transpose(2, 0, 1)).unsqueeze(0).to(self.config.device)
                    if self.config.half:
                        tensor = tensor.half()
                    # x2 model pixel-unshuffles by 2: input dims must be even
                    if req.scale == 2 and (img.width % 2 or img.height % 2):
                        pad_w = (2 - img.width % 2) % 2
                        pad_h = (2 - img.height % 2) % 2
                        tensor = torch.nn.functional.pad(tensor, (0, pad_w, 0, pad_h), mode="replicate")
                    out = model(tensor)
                    out = out[:, :, : img.height * req.scale, : img.width * req.scale]
                    out = out.float().clamp_(0, 1)[0].cpu().numpy().transpose(1, 2, 0)
                sr_img = Image.fromarray((out * 255.0).round().astype(np.uint8), mode="RGB")
            except torch.cuda.OutOfMemoryError:
                if self.config.device.startswith("cuda"):
                    torch.cuda.empty_cache()
                return fail("oom", f"CUDA OOM upscaling {img.size} x{req.scale}")
            except Exception as exc:  # noqa: BLE001
                return fail("inference_error", f"{type(exc).__name__}: {exc}")
        model_ms = (time.perf_counter() - model_start) * 1000.0

        info.output_size = [sr_img.width, sr_img.height]
        return SRResponse(
            ok=True,
            request=info,
            result=SRResult(
                image=encode_image_data_url(sr_img, fmt=req.out_format),
                width=sr_img.width,
                height=sr_img.height,
                scale=req.scale,
            ),
            timing=TimingInfo(
                latency_ms=(time.perf_counter() - started) * 1000.0,
                queue_ms=queue_ms,
                model_ms=model_ms,
            ),
        )

    def config_summary(self) -> dict:
        return {
            "half": self.config.half,
            "max_input_side": self.config.max_input_side,
            "weight_files": {str(k): str(self.config.model_dir / v) for k, v in WEIGHT_FILES.items()},
        }
