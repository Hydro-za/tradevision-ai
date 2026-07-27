"""
Chart image handling: validation, compression, resizing, and quality scoring.

Blur detection uses a Laplacian-variance heuristic (computed with PIL +
numpy, no OpenCV dependency) — low variance in the edge-response image means
few sharp edges, which correlates strongly with a blurry or out-of-focus
screenshot. This is a heuristic, not a certainty: it will occasionally flag
a legitimately low-detail chart (e.g. a mostly-flat line) as blurry, or miss
a blur that happens to preserve some sharp UI chrome. It's a first pass, not
a substitute for the model's own judgment — the AI prompt also instructs it
to call NO_TRADE and explain why if the chart is unreadable.
"""
import io

import numpy as np
from PIL import Image, ImageFilter

from app.config import settings

MAX_DIMENSION = 2048
MIN_DIMENSION = 200  # below this, a chart is unreadable regardless of sharpness
BLUR_VARIANCE_THRESHOLD = 80.0  # tuned empirically; lower = more permissive


class ImageValidationError(Exception):
    """Raised when an uploaded image fails validation."""


def validate_upload(content_type: str, size_bytes: int) -> None:
    if content_type not in settings.ALLOWED_IMAGE_TYPES:
        raise ImageValidationError(
            f"Unsupported file type: {content_type}. Use PNG, JPG, or WEBP."
        )
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if size_bytes > max_bytes:
        raise ImageValidationError(
            f"File too large ({size_bytes / 1024 / 1024:.1f}MB). "
            f"Max is {settings.MAX_UPLOAD_SIZE_MB}MB."
        )


def _laplacian_variance(image: Image.Image) -> float:
    gray = image.convert("L")
    edges = gray.filter(ImageFilter.FIND_EDGES)
    arr = np.asarray(edges, dtype=np.float64)
    return float(arr.var())


def check_quality(raw_bytes: bytes) -> None:
    """
    Raises ImageValidationError if the chart is too small or too blurry to
    analyze reliably. Call this BEFORE compress_and_resize, since resizing
    changes the effective sharpness measurement.
    """
    image = Image.open(io.BytesIO(raw_bytes)).convert("RGB")

    if min(image.size) < MIN_DIMENSION:
        raise ImageValidationError(
            "This image is too small to read clearly. Please upload a "
            "higher-resolution chart screenshot."
        )

    variance = _laplacian_variance(image)
    if variance < BLUR_VARIANCE_THRESHOLD:
        raise ImageValidationError(
            "This chart looks blurry or out of focus. Please upload a "
            "clearer screenshot — avoid cropping too tightly or using a "
            "low-quality photo of a screen."
        )


def compress_and_resize(raw_bytes: bytes) -> bytes:
    """Resize to a max dimension and re-encode as compressed JPEG."""
    image = Image.open(io.BytesIO(raw_bytes))
    image = image.convert("RGB")

    if max(image.size) > MAX_DIMENSION:
        image.thumbnail((MAX_DIMENSION, MAX_DIMENSION), Image.LANCZOS)

    out = io.BytesIO()
    image.save(out, format="JPEG", quality=85, optimize=True)
    return out.getvalue()
