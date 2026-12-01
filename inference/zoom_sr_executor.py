#!/usr/bin/env python3
"""Frozen Zoom-SR v1 executor.

The model controls only ``image_idx`` and a normalized ``bbox_2d``.  This
runtime performs a real PIL crop, applies the environment-owned SR policy,
calls the configured HTTP SR service when required, and emits the exact
observation contract frozen in ``protocols/zoom_sr_v1_2_2_natural_causal_tool_turn/protocol.json``.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests
from PIL import Image, ImageOps


ZOOM_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROTOCOL_PATH = ZOOM_ROOT / "protocols/zoom_sr_v1_2_2_natural_causal_tool_turn/protocol.json"


def compact_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def image_data_url(image: Image.Image) -> str:
    buffer = io.BytesIO()
    image.convert("RGB").save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def decode_image(value: str) -> Image.Image:
    if not isinstance(value, str) or not value.startswith("data:image/"):
        raise ValueError("SR response image must be a data:image URL")
    try:
        _, encoded = value.split(",", 1)
        return Image.open(io.BytesIO(base64.b64decode(encoded, validate=True))).convert("RGB")
    except Exception as exc:  # noqa: BLE001
        raise ValueError("SR response contains an invalid image payload") from exc


def load_protocol(path: Path = DEFAULT_PROTOCOL_PATH) -> dict[str, Any]:
    protocol = json.loads(path.read_text(encoding="utf-8"))
    if protocol.get("protocol_id") not in {
        "zoom_sr_v1",
        "zoom_sr_v1_2_reasoning_direct_answer",
        "zoom_sr_v1_2_2_natural_causal_tool_turn",
    }:
        raise ValueError(f"unexpected protocol_id in {path}")
    if protocol.get("review_status") not in {
        "pending_human_confirmation",
        "confirmed",
        "candidate_review50_passed_full_rewrite_pending_audit",
        "contract_split_pending_new_validator_and_full_audit",
    }:
        raise ValueError(f"invalid review_status in {path}")
    return protocol


@dataclass(frozen=True)
class ImageRecord:
    path: Path
    parent_image_idx: int | None
    kind: str
    bbox_in_original_pixel: tuple[float, float, float, float]


@dataclass
class ToolExecutionResult:
    content: str
    image_paths: list[str]
    raw_response: Any = None

    @property
    def payload(self) -> dict[str, Any]:
        return json.loads(self.content)


class ContractError(ValueError):
    def __init__(self, code: str, message: str, *, recoverable: bool = True):
        super().__init__(message)
        self.code = code
        self.recoverable = recoverable


class SRServiceError(RuntimeError):
    pass


class ZoomSRExecutor:
    """Stateful executor with image registry and a per-episode call budget."""

    def __init__(
        self,
        initial_image: str | Path,
        output_dir: str | Path,
        *,
        protocol_path: str | Path = DEFAULT_PROTOCOL_PATH,
        sr_url: str | None = None,
        session: requests.Session | None = None,
    ) -> None:
        self.protocol_path = Path(protocol_path).resolve()
        self.protocol = load_protocol(self.protocol_path)
        self.version = str(self.protocol["protocol_version"])
        executor = self.protocol["executor"]
        self.max_calls = int(executor["max_zoom_calls"])
        self.remaining_calls = self.max_calls
        self.minimum_crop_side = int(executor["minimum_crop_side_pixels"])
        self.maximum_sr_output_side = int(executor["maximum_sr_output_side_pixels"])
        self.sr_method = str(executor["sr_method"])
        self.sr_out_format = str(executor["sr_out_format"])
        self.timeout = float(executor["request_timeout_seconds"])
        self.sr_url = sr_url or str(executor["sr_endpoint"])
        self.session = session or requests.Session()

        initial_path = Path(initial_image).expanduser().resolve()
        if not initial_path.is_file():
            raise FileNotFoundError(f"initial image does not exist: {initial_path}")
        with Image.open(initial_path) as opened:
            original = ImageOps.exif_transpose(opened).convert("RGB")
            self.original_size = original.size
        width, height = self.original_size
        self.images: list[ImageRecord] = [
            ImageRecord(initial_path, None, "original", (0.0, 0.0, float(width), float(height)))
        ]
        self.output_dir = Path(output_dir).expanduser().resolve()
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.sequence = 0

    @property
    def visible_image_paths(self) -> list[str]:
        return [str(record.path) for record in self.images]

    def _open_record(self, image_idx: int) -> Image.Image:
        try:
            record = self.images[image_idx]
        except IndexError as exc:
            raise ContractError(
                "IMAGE_INDEX_OUT_OF_RANGE",
                f"image_idx {image_idx} is out of range; visible image count is {len(self.images)}",
            ) from exc
        with Image.open(record.path) as opened:
            return ImageOps.exif_transpose(opened).convert("RGB")

    def _parse_arguments(self, arguments: Any) -> tuple[int, list[int]]:
        if not isinstance(arguments, dict):
            raise ContractError("INVALID_ARGUMENTS", "tool arguments must be a JSON object")
        if set(arguments) != {"image_idx", "bbox_2d"}:
            raise ContractError(
                "INVALID_ARGUMENTS",
                "tool arguments must contain exactly image_idx and bbox_2d",
            )
        raw_idx = arguments["image_idx"]
        if isinstance(raw_idx, bool) or not isinstance(raw_idx, (int, float)) or not float(raw_idx).is_integer():
            raise ContractError("INVALID_ARGUMENTS", "image_idx must be a non-negative integer")
        image_idx = int(raw_idx)
        if not 0 <= image_idx < len(self.images):
            raise ContractError(
                "IMAGE_INDEX_OUT_OF_RANGE",
                f"image_idx {image_idx} is out of range; visible image count is {len(self.images)}",
            )

        raw_bbox = arguments["bbox_2d"]
        if not isinstance(raw_bbox, list) or len(raw_bbox) != 4:
            raise ContractError("INVALID_BBOX", "bbox_2d must contain exactly four integers")
        bbox: list[int] = []
        for value in raw_bbox:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not float(value).is_integer():
                raise ContractError("INVALID_BBOX", "bbox_2d coordinates must be integers")
            integer = int(value)
            if not 0 <= integer <= 1000:
                raise ContractError("INVALID_BBOX", "bbox_2d coordinates must be within 0..1000")
            bbox.append(integer)
        if bbox[0] >= bbox[2] or bbox[1] >= bbox[3]:
            raise ContractError("INVALID_BBOX", "bbox_2d must satisfy x1 < x2 and y1 < y2")
        return image_idx, bbox

    @staticmethod
    def _pixel_box(bbox: list[int], width: int, height: int) -> tuple[int, int, int, int]:
        x1 = max(0, min(width, math.floor(bbox[0] * width / 1000)))
        y1 = max(0, min(height, math.floor(bbox[1] * height / 1000)))
        x2 = max(0, min(width, math.ceil(bbox[2] * width / 1000)))
        y2 = max(0, min(height, math.ceil(bbox[3] * height / 1000)))
        return x1, y1, x2, y2

    def _map_to_original(
        self,
        parent_idx: int,
        parent_size: tuple[int, int],
        pixel_box: tuple[int, int, int, int],
    ) -> tuple[float, float, float, float]:
        record = self.images[parent_idx]
        root_x1, root_y1, root_x2, root_y2 = record.bbox_in_original_pixel
        parent_w, parent_h = parent_size
        px1, py1, px2, py2 = pixel_box
        root_w = root_x2 - root_x1
        root_h = root_y2 - root_y1
        return (
            root_x1 + root_w * px1 / parent_w,
            root_y1 + root_h * py1 / parent_h,
            root_x1 + root_w * px2 / parent_w,
            root_y1 + root_h * py2 / parent_h,
        )

    def _original_norm(self, box: tuple[float, float, float, float]) -> list[int]:
        width, height = self.original_size
        return [
            round(box[0] / width * 1000),
            round(box[1] / height * 1000),
            round(box[2] / width * 1000),
            round(box[3] / height * 1000),
        ]

    def _choose_scale(self, size: tuple[int, int]) -> int:
        width, height = size
        short = min(width, height)
        long = max(width, height)
        if short < 112 and long * 4 <= self.maximum_sr_output_side:
            return 4
        if short < 224 and long * 2 <= self.maximum_sr_output_side:
            return 2
        return 1

    def _next_path(self, parent_idx: int, suffix: str) -> Path:
        self.sequence += 1
        return self.output_dir / f"zoom_{self.sequence:03d}_parent{parent_idx}_{suffix}.png"

    def _register(
        self,
        path: Path,
        parent_idx: int,
        kind: str,
        bbox_in_original: tuple[float, float, float, float],
    ) -> int:
        self.images.append(ImageRecord(path.resolve(), parent_idx, kind, bbox_in_original))
        return len(self.images) - 1

    def _request_sr(self, raw_crop: Image.Image, scale: int) -> tuple[Image.Image, Any]:
        payload = {
            "image": image_data_url(raw_crop),
            "scale": scale,
            "method": self.sr_method,
            "out_format": self.sr_out_format,
        }
        try:
            response = self.session.post(self.sr_url, json=payload, timeout=self.timeout)
            response.raise_for_status()
            body = response.json()
            if body.get("ok") is False:
                raise SRServiceError(str(body.get("error") or body.get("message") or compact_json(body)))
            result = body.get("result") or {}
            encoded = result.get("image") or result.get("image_data_url")
            if not encoded:
                raise SRServiceError("SR response has no result.image or result.image_data_url")
            return decode_image(encoded), body
        except SRServiceError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise SRServiceError(f"SR service request failed: {exc}") from exc

    def _error(self, code: str, message: str, *, recoverable: bool) -> ToolExecutionResult:
        return ToolExecutionResult(
            compact_json(
                {
                    "status": "error",
                    "protocol_version": self.version,
                    "error_code": code,
                    "message": message,
                    "recoverable": recoverable,
                    "remaining_zoom_calls": self.remaining_calls,
                }
            ),
            [],
        )

    def execute(self, arguments: Any) -> ToolExecutionResult:
        if self.remaining_calls <= 0:
            return self._error(
                "BUDGET_EXHAUSTED",
                "zoom call budget is exhausted; return a final answer or structured stop",
                recoverable=False,
            )

        self.remaining_calls -= 1
        try:
            parent_idx, bbox = self._parse_arguments(arguments)
            parent = self._open_record(parent_idx)
            pixel_box = self._pixel_box(bbox, *parent.size)
            crop_width = pixel_box[2] - pixel_box[0]
            crop_height = pixel_box[3] - pixel_box[1]
            if min(crop_width, crop_height) < self.minimum_crop_side:
                raise ContractError(
                    "CROP_TOO_SMALL",
                    f"crop is {crop_width}x{crop_height}; minimum side is {self.minimum_crop_side} pixels",
                )

            bbox_in_original = self._map_to_original(parent_idx, parent.size, pixel_box)
            raw_crop = parent.crop(pixel_box)
            raw_path = self._next_path(parent_idx, "raw")
            raw_crop.save(raw_path, format="PNG")
            raw_idx = self._register(raw_path, parent_idx, "raw_crop", bbox_in_original)
            raw_entry = {
                "image_idx": raw_idx,
                "size": list(raw_crop.size),
                "image": "<image>",
            }

            base_payload: dict[str, Any] = {
                "status": "success",
                "protocol_version": self.version,
                "parent_image_idx": parent_idx,
                "bbox_2d": bbox,
                "bbox_pixel": list(pixel_box),
                "bbox_in_original_pixel": [round(value, 4) for value in bbox_in_original],
                "bbox_in_original_2d": self._original_norm(bbox_in_original),
                "raw_crop": raw_entry,
                "super_resolved_crop": None,
            }
            scale = self._choose_scale(raw_crop.size)
            if scale == 1:
                base_payload["sr"] = {
                    "applied": False,
                    "method": None,
                    "scale": 1,
                    "reason": "raw_crop_already_large_or_output_guard",
                }
                base_payload["remaining_zoom_calls"] = self.remaining_calls
                return ToolExecutionResult(compact_json(base_payload), [str(raw_path.resolve())])

            try:
                sr_image, raw_response = self._request_sr(raw_crop, scale)
            except SRServiceError as exc:
                base_payload.update(
                    {
                        "status": "partial_success",
                        "sr": {
                            "applied": False,
                            "method": self.sr_method,
                            "scale": scale,
                            "reason": "sr_service_error",
                        },
                        "error_code": "SR_SERVICE_ERROR",
                        "message": "SR service request failed",
                        "recoverable": self.remaining_calls > 0,
                        "remaining_zoom_calls": self.remaining_calls,
                    }
                )
                return ToolExecutionResult(
                    compact_json(base_payload),
                    [str(raw_path.resolve())],
                    raw_response={"error": str(exc)},
                )

            sr_path = self._next_path(parent_idx, f"sr_x{scale}")
            sr_image.save(sr_path, format="PNG")
            sr_idx = self._register(sr_path, parent_idx, "sr_crop", bbox_in_original)
            base_payload["super_resolved_crop"] = {
                "image_idx": sr_idx,
                "size": list(sr_image.size),
                "image": "<image>",
            }
            base_payload["sr"] = {
                "applied": True,
                "method": self.sr_method,
                "scale": scale,
                "reason": "automatic_scale_policy",
            }
            base_payload["remaining_zoom_calls"] = self.remaining_calls
            return ToolExecutionResult(
                compact_json(base_payload),
                [str(raw_path.resolve()), str(sr_path.resolve())],
                raw_response=raw_response,
            )
        except ContractError as exc:
            return self._error(exc.code, str(exc), recoverable=exc.recoverable and self.remaining_calls > 0)
        except Exception as exc:  # noqa: BLE001
            return self._error(
                "INTERNAL_ERROR",
                f"unexpected executor error: {exc}",
                recoverable=self.remaining_calls > 0,
            )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--arguments", required=True, help="JSON object with image_idx and bbox_2d")
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL_PATH))
    parser.add_argument("--sr-url", default=None)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    executor = ZoomSRExecutor(
        args.image,
        args.output_dir,
        protocol_path=args.protocol,
        sr_url=args.sr_url,
    )
    result = executor.execute(json.loads(args.arguments))
    print(
        json.dumps(
            {
                "observation": result.payload,
                "image_paths": result.image_paths,
                "visible_image_paths": executor.visible_image_paths,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if result.payload["status"] in {"success", "partial_success"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
