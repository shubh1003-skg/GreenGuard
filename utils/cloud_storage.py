"""
utils/cloud_storage.py
------------------------
Thin wrapper around Cloudinary for uploading and deleting complaint images
and profile pictures. Centralizing this means the rest of the app never
talks to the Cloudinary SDK directly.
"""

import cloudinary
import cloudinary.uploader
from flask import current_app

_configured = False


def configure_cloudinary():
    """Configure the Cloudinary SDK from app config. Idempotent."""
    global _configured
    if _configured:
        return

    cloudinary.config(
        cloud_name=current_app.config.get("CLOUDINARY_CLOUD_NAME"),
        api_key=current_app.config.get("CLOUDINARY_API_KEY"),
        api_secret=current_app.config.get("CLOUDINARY_API_SECRET"),
        secure=True,
    )
    _configured = True


def upload_complaint_image(file_storage, user_id):
    """Uploads a validated complaint image to Cloudinary.

    Returns (secure_url, public_id) on success, or (None, None) on failure.
    """
    configure_cloudinary()
    try:
        result = cloudinary.uploader.upload(
            file_storage,
            folder=f"greenguard/complaints/{user_id}",
            resource_type="image",
            transformation=[{"width": 1600, "height": 1600, "crop": "limit"}],
        )
        return result.get("secure_url"), result.get("public_id")
    except Exception as exc:
        current_app.logger.error("Cloudinary upload failed: %s", exc)
        return None, None


def upload_profile_image(file_storage, user_id):
    configure_cloudinary()
    try:
        result = cloudinary.uploader.upload(
            file_storage,
            folder=f"greenguard/profiles/{user_id}",
            resource_type="image",
            transformation=[{"width": 400, "height": 400, "crop": "fill", "gravity": "face"}],
        )
        return result.get("secure_url"), result.get("public_id")
    except Exception as exc:
        current_app.logger.error("Cloudinary profile upload failed: %s", exc)
        return None, None


def delete_image(public_id):
    if not public_id:
        return False
    configure_cloudinary()
    try:
        cloudinary.uploader.destroy(public_id)
        return True
    except Exception as exc:
        current_app.logger.error("Cloudinary delete failed: %s", exc)
        return False
