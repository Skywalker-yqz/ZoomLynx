from __future__ import annotations

from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


Scale = Literal[2, 4, 8]


class SRRequest(BaseModel):
    image: str = Field(..., description="Image path, data URL, or base64 image bytes.")
    scale: Scale = Field(4, description="Upscale factor; 2/4/8 models are served.")
    method: Literal["lanczos", "realesrgan"] = Field(
        "lanczos", description="lanczos: plain high-quality resampling (best for text/OCR fidelity); "
                               "realesrgan: learned GAN SR (x2/x4/x8 weights).")
    out_format: Literal["PNG", "JPEG"] = Field("PNG")
    request_id: str = Field(default_factory=lambda: uuid4().hex)
    metadata: dict[str, Any] = Field(default_factory=dict)
    queue_timeout_s: float | None = Field(1800.0, ge=0.001)


class ErrorInfo(BaseModel):
    type: str
    message: str


class RequestInfo(BaseModel):
    id: str
    scale: int
    method: str = "lanczos"
    input_size: list[int] | None = None   # [w, h]
    output_size: list[int] | None = None  # [w, h]
    metadata: dict[str, Any] = Field(default_factory=dict)


class SRResult(BaseModel):
    image: str  # data URL of the upscaled image
    width: int
    height: int
    scale: int


class TimingInfo(BaseModel):
    latency_ms: float | None = None
    queue_ms: float | None = None
    model_ms: float | None = None


class SRResponse(BaseModel):
    ok: bool
    request: RequestInfo
    result: SRResult | None = None
    timing: TimingInfo | None = None
    error: ErrorInfo | None = None


class HealthResponse(BaseModel):
    ok: bool
    pid: int
    model_dir: str
    device: str
    dtype: str
    loaded: bool
    scales: list[int]
