"""Shared image encode/decode helpers for the zoom tool servers.

Request images may be a filesystem path, a data URL
(``data:image/png;base64,...``) or raw base64-encoded bytes.  Responses
always carry the output image as a data URL.
"""

from __future__ import annotations

import base64
import binascii
import io
from pathlib import Path

from PIL import Image

Image.MAX_IMAGE_PIXELS = None  # inputs are small crops; rely on server-side size guards

_DATA_URL_PREFIX = "data:"


class BadImageError(ValueError):
    """Raised when the request image cannot be decoded."""


def decode_image(image: str, max_side: int = 4096) -> Image.Image:
    """Decode an image from path / data URL / base64 into an RGB PIL image."""
    if not image:
        raise BadImageError("empty image field")
    img: Image.Image
    if image.startswith(_DATA_URL_PREFIX):
        try:
            _, payload = image.split(",", 1)
        except ValueError as exc:
            raise BadImageError("malformed data URL") from exc
        img = _from_base64(payload)
    else:
        path = Path(image).expanduser()
        if path.is_file():
            try:
                img = Image.open(path)
                img.load()
            except Exception as exc:  # noqa: BLE001
                raise BadImageError(f"cannot read image file {path}: {exc}") from exc
        elif _looks_like_base64(image):
            img = _from_base64(image)
        else:
            raise BadImageError(f"image is neither a readable file path nor base64 data (len={len(image)})")
    img = img.convert("RGB")
    if max(img.size) > max_side:
        raise BadImageError(f"image too large: {img.size}, max_side={max_side}")
    return img


def encode_image_data_url(img: Image.Image, fmt: str = "PNG", quality: int = 95) -> str:
    """Encode a PIL image as a data URL."""
    buf = io.BytesIO()
    save_kwargs: dict = {}
    if fmt.upper() in {"JPEG", "JPG"}:
        save_kwargs["quality"] = quality
        img = img.convert("RGB")
    img.save(buf, format=fmt.upper(), **save_kwargs)
    payload = base64.b64encode(buf.getvalue()).decode("ascii")
    mime = "image/png" if fmt.upper() == "PNG" else "image/jpeg"
    return f"data:{mime};base64,{payload}"


def _from_base64(payload: str) -> Image.Image:
    try:
        raw = base64.b64decode(payload, validate=False)
        img = Image.open(io.BytesIO(raw))
        img.load()
        return img
    except (binascii.Error, Exception) as exc:  # noqa: BLE001
        raise BadImageError(f"cannot decode base64 image: {exc}") from exc


def _looks_like_base64(text: str) -> bool:
    if len(text) < 256:  # real base64 images are long; short strings are likely bad paths
        return False
    sample = text[:256]
    return all(c.isalnum() or c in "+/=_-" for c in sample)
