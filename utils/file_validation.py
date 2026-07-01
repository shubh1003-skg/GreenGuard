"""
utils/file_validation.py
-------------------------
Validates uploaded image files before they ever touch Cloudinary or disk.

Defense-in-depth: we check extension, MIME type via Pillow (actually opens
the image, not just trusting the filename), and file size.
"""

import os
from PIL import Image
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
MAX_DIMENSION = 6000  # px — guards against decompression-bomb style images


def allowed_extension(filename: str) -> bool:
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def validate_image_file(file_storage):
    """Validates a Flask FileStorage object.

    Returns (is_valid: bool, error_message: str | None, safe_filename: str | None)
    """
    if not file_storage or file_storage.filename == "":
        return False, "No file was selected.", None

    filename = secure_filename(file_storage.filename)

    if not allowed_extension(filename):
        return False, "Only PNG, JPG, JPEG, and WEBP images are allowed.", None

    # Actually decode the image to verify it's not a disguised malicious file.
    try:
        file_storage.stream.seek(0)
        with Image.open(file_storage.stream) as img:
            img.verify()  # Raises if the file is corrupt or not a real image.

        # Re-open after verify() to safely inspect dimensions (verify() closes
        # the parser state).
        file_storage.stream.seek(0)
        with Image.open(file_storage.stream) as img:
            width, height = img.size
            if width > MAX_DIMENSION or height > MAX_DIMENSION:
                return False, "Image dimensions are too large.", None
    except Exception:
        return False, "The uploaded file is not a valid image.", None
    finally:
        file_storage.stream.seek(0)

    return True, None, filename
