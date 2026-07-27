"""Unit tests for chart image validation and compression."""
import io

import pytest
from PIL import Image

from app.services.image_service import (
    ImageValidationError,
    check_quality,
    compress_and_resize,
    validate_upload,
)


def _make_image_bytes(width: int, height: int, fmt: str = "PNG") -> bytes:
    img = Image.new("RGB", (width, height), color="red")
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


def test_validate_upload_accepts_supported_type():
    validate_upload("image/png", 1024)  # should not raise


def test_validate_upload_rejects_unsupported_type():
    with pytest.raises(ImageValidationError, match="Unsupported file type"):
        validate_upload("application/pdf", 1024)


def test_validate_upload_rejects_oversized_file():
    from app.config import settings

    too_big = (settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024) + 1
    with pytest.raises(ImageValidationError, match="too large"):
        validate_upload("image/png", too_big)


def test_compress_and_resize_shrinks_oversized_image():
    raw = _make_image_bytes(3000, 2000)
    compressed = compress_and_resize(raw)

    result_img = Image.open(io.BytesIO(compressed))
    assert max(result_img.size) <= 2048
    assert result_img.format == "JPEG"


def test_compress_and_resize_preserves_small_image_dimensions():
    raw = _make_image_bytes(400, 300)
    compressed = compress_and_resize(raw)

    result_img = Image.open(io.BytesIO(compressed))
    assert result_img.size == (400, 300)


def _make_chart_like_image(blur_radius: float = 0) -> bytes:
    """A synthetic candlestick-chart-like image, optionally blurred."""
    import random

    from PIL import ImageDraw, ImageFilter

    img = Image.new("RGB", (800, 500), color=(10, 10, 12))
    draw = ImageDraw.Draw(img)
    random.seed(42)
    x = 20
    for _ in range(60):
        o = random.randint(150, 350)
        c = o + random.randint(-40, 40)
        high = min(o, c) - random.randint(5, 30)
        low = max(o, c) + random.randint(5, 30)
        color = (22, 199, 132) if c < o else (234, 57, 67)
        draw.line([(x, high), (x, low)], fill=color, width=1)
        draw.rectangle([x - 3, min(o, c), x + 3, max(o, c)], fill=color)
        x += 12

    if blur_radius:
        img = img.filter(ImageFilter.GaussianBlur(radius=blur_radius))

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_check_quality_accepts_sharp_chart():
    check_quality(_make_chart_like_image(blur_radius=0))  # should not raise


def test_check_quality_rejects_heavily_blurred_chart():
    with pytest.raises(ImageValidationError, match="blurry"):
        check_quality(_make_chart_like_image(blur_radius=8))


def test_check_quality_rejects_tiny_image():
    with pytest.raises(ImageValidationError, match="too small"):
        check_quality(_make_image_bytes(50, 50))


def test_check_quality_accepts_simple_but_sharp_chart():
    """A visually simple chart (little texture) should not be flagged as
    blurry just because it has less detail than a candlestick chart."""
    from PIL import ImageDraw
    import random

    img = Image.new("RGB", (800, 500), color=(10, 10, 12))
    draw = ImageDraw.Draw(img)
    random.seed(1)
    points = []
    y = 250
    for x in range(0, 800, 4):
        y += random.randint(-6, 6)
        y = max(50, min(450, y))
        points.append((x, y))
    draw.line(points, fill=(212, 175, 55), width=1)
    buf = io.BytesIO()
    img.save(buf, format="PNG")

    check_quality(buf.getvalue())  # should not raise
