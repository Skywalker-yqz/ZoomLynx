"""Smoke test for the SR server: crop a supplied image and upscale it over HTTP."""

from __future__ import annotations

import argparse
import base64
import io
import sys
import time
from pathlib import Path

import requests
from PIL import Image

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:9049")
    parser.add_argument("--image", required=True, help="Path to an input image")
    parser.add_argument("--crop", default=None, help="x1,y1,x2,y2; default = center 160x120")
    parser.add_argument("--scale", type=int, default=4)
    parser.add_argument("--out-dir", default=str(Path(__file__).parent / "smoke_out"))
    args = parser.parse_args()

    base_url = args.url.rstrip("/")
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    img = Image.open(args.image).convert("RGB")
    if args.crop:
        box = tuple(int(v) for v in args.crop.split(","))
    else:
        cx, cy = img.width // 2, img.height // 2
        box = (cx - 80, cy - 60, cx + 80, cy + 60)
    crop = img.crop(box)
    crop_path = out_dir / f"crop_{crop.width}x{crop.height}.png"
    crop.save(crop_path)
    print(f"crop: {crop.size} -> {crop_path}")

    buf = io.BytesIO()
    crop.save(buf, format="PNG")
    payload = base64.b64encode(buf.getvalue()).decode()

    health = requests.get(f"{base_url}/health", timeout=10)
    print("health:", health.json())

    t0 = time.perf_counter()
    resp = requests.post(
        f"{base_url}/v1/sr/upscale",
        json={"image": f"data:image/png;base64,{payload}", "scale": args.scale},
        timeout=300,
    )
    dt = (time.perf_counter() - t0) * 1000
    body = resp.json()
    print(f"status={resp.status_code} elapsed={dt:.0f}ms")
    if not body.get("ok"):
        print("FAILED:", body.get("error"))
        return 1
    print("timing:", body.get("timing"))
    result = body["result"]
    print(f"output: {result['width']}x{result['height']} scale={result['scale']}")
    _, b64 = result["image"].split(",", 1)
    sr_img = Image.open(io.BytesIO(base64.b64decode(b64)))
    sr_path = out_dir / f"sr_x{args.scale}_{sr_img.width}x{sr_img.height}.png"
    sr_img.save(sr_path)
    print(f"saved: {sr_path}")
    assert sr_img.width == crop.width * args.scale and sr_img.height == crop.height * args.scale
    print("SMOKE OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
