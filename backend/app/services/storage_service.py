"""
Chart image storage.

Uses Cloudinary when configured (CLOUDINARY_CLOUD_NAME/API_KEY/API_SECRET
all set) — the correct choice for Railway, since its filesystem is
ephemeral across deploys. Falls back to local disk when Cloudinary isn't
configured, which is fine for local development.

NOTE ON TESTING: this sandbox has no network access to Cloudinary's API,
so the real upload call has not been exercised. What's verified (see
tests/test_storage_service.py): the local-disk fallback works for real,
and the Cloudinary upload call is invoked with the right arguments against
a mocked client. Verify the real upload once Cloudinary credentials are
live in your environment.
"""
import logging
import uuid
from pathlib import Path

import cloudinary
import cloudinary.uploader

from app.config import settings

logger = logging.getLogger("tradevision.storage")

UPLOAD_DIR = Path(__file__).resolve().parent.parent.parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

if settings.cloudinary_configured:
    cloudinary.config(
        cloud_name=settings.CLOUDINARY_CLOUD_NAME,
        api_key=settings.CLOUDINARY_API_KEY,
        api_secret=settings.CLOUDINARY_API_SECRET,
        secure=True,
    )


def _save_to_local_disk(image_bytes: bytes, user_id: str) -> str:
    filename = f"{user_id}_{uuid.uuid4().hex}.jpg"
    path = UPLOAD_DIR / filename
    path.write_bytes(image_bytes)
    return f"/uploads/{filename}"


def _save_to_cloudinary(image_bytes: bytes, user_id: str) -> str:
    public_id = f"tradevision/{user_id}_{uuid.uuid4().hex}"
    result = cloudinary.uploader.upload(
        image_bytes,
        public_id=public_id,
        folder="tradevision",
        resource_type="image",
        overwrite=False,
    )
    return result["secure_url"]


def save_chart_image(image_bytes: bytes, user_id: str) -> str:
    if settings.cloudinary_configured:
        try:
            return _save_to_cloudinary(image_bytes, user_id)
        except Exception:
            logger.exception(
                "Cloudinary upload failed for user %s — falling back to local disk", user_id
            )
            return _save_to_local_disk(image_bytes, user_id)

    logger.warning(
        "Cloudinary not configured — storing chart image on local disk. "
        "This will NOT persist across Railway deploys."
    )
    return _save_to_local_disk(image_bytes, user_id)
