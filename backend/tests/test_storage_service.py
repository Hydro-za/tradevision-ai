"""
Tests for chart image storage.

The local-disk fallback is exercised for real (actual file I/O). The
Cloudinary path is mocked at the SDK boundary — this sandbox has no network
access to Cloudinary's API, so the real upload call is unverified. Verify
it for real once CLOUDINARY_* credentials are live in your environment.
"""
import shutil
from pathlib import Path
from unittest.mock import patch

from app.services.storage_service import (
    UPLOAD_DIR,
    _save_to_cloudinary,
    _save_to_local_disk,
    save_chart_image,
)


def teardown_module():
    # Clean up any files this test module wrote to the real uploads dir
    if UPLOAD_DIR.exists():
        for f in UPLOAD_DIR.glob("test-user-*"):
            f.unlink()


def test_save_to_local_disk_actually_writes_the_file():
    fake_bytes = b"fake-jpeg-content"
    url = _save_to_local_disk(fake_bytes, "test-user-local")

    assert url.startswith("/uploads/test-user-local_")
    filename = url.split("/uploads/")[1]
    written_path = UPLOAD_DIR / filename
    assert written_path.exists()
    assert written_path.read_bytes() == fake_bytes


def test_save_chart_image_uses_local_disk_when_cloudinary_not_configured():
    with patch("app.services.storage_service.settings.CLOUDINARY_CLOUD_NAME", ""):
        url = save_chart_image(b"fake-bytes", "test-user-fallback")
    assert url.startswith("/uploads/")


def test_save_chart_image_uses_cloudinary_when_configured():
    with patch("app.services.storage_service.settings.CLOUDINARY_CLOUD_NAME", "fake-cloud"):
        with patch("app.services.storage_service.settings.CLOUDINARY_API_KEY", "fake-key"):
            with patch("app.services.storage_service.settings.CLOUDINARY_API_SECRET", "fake-secret"):
                with patch("app.services.storage_service.cloudinary.uploader.upload") as mock_upload:
                    mock_upload.return_value = {"secure_url": "https://res.cloudinary.com/fake/image.jpg"}
                    url = save_chart_image(b"fake-bytes", "test-user-cloudinary")

    assert url == "https://res.cloudinary.com/fake/image.jpg"
    mock_upload.assert_called_once()
    call_kwargs = mock_upload.call_args.kwargs
    assert call_kwargs["folder"] == "tradevision"
    assert "test-user-cloudinary" in call_kwargs["public_id"]


def test_save_chart_image_falls_back_to_local_disk_if_cloudinary_upload_fails():
    with patch("app.services.storage_service.settings.CLOUDINARY_CLOUD_NAME", "fake-cloud"):
        with patch("app.services.storage_service.settings.CLOUDINARY_API_KEY", "fake-key"):
            with patch("app.services.storage_service.settings.CLOUDINARY_API_SECRET", "fake-secret"):
                with patch("app.services.storage_service.cloudinary.uploader.upload") as mock_upload:
                    mock_upload.side_effect = Exception("Cloudinary API error")
                    url = save_chart_image(b"fake-bytes", "test-user-cloudinary-fail")

    # Should not raise — falls back to local disk instead
    assert url.startswith("/uploads/test-user-cloudinary-fail_")
