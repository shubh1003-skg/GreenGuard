"""
config.py
---------
Central configuration for the GreenGuard Flask application.

All secrets and environment-specific values are pulled from environment
variables (loaded from a .env file in development via python-dotenv).
Never hardcode credentials here — this file is safe to commit because
it contains no secrets, only the *names* of the variables it needs.
"""

import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Base configuration shared by all environments."""

    # ---- Flask core ----
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)

    # ---- MongoDB ----
    MONGO_URI = os.environ.get("MONGO_URI")
    MONGO_DB_NAME = os.environ.get("MONGO_DB_NAME", "greenguard")

    # ---- Cloudinary ----
    CLOUDINARY_CLOUD_NAME = os.environ.get("CLOUDINARY_CLOUD_NAME")
    CLOUDINARY_API_KEY = os.environ.get("CLOUDINARY_API_KEY")
    CLOUDINARY_API_SECRET = os.environ.get("CLOUDINARY_API_SECRET")

    # ---- Gemini AI ----
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
    GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-1.5-flash")

    # ---- Admin bootstrap ----
    ADMIN_SETUP_KEY = os.environ.get("ADMIN_SETUP_KEY")
    ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")

    # ---- Uploads ----
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH_MB", 8)) * 1024 * 1024
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "static", "uploads")

    # ---- Complaint domain constants ----
    COMPLAINT_CATEGORIES = [
        "Illegal Tree Cutting",
        "Garbage Dumping",
        "Pollution",
        "Water Leakage",
        "Road Damage",
        "Injured Animal",
        "Wildlife Threat",
        "Other",
    ]

    COMPLAINT_STATUSES = [
        "Pending",
        "Under Review",
        "In Progress",
        "Resolved",
        "Rejected",
    ]

    PRIORITY_LEVELS = ["Low", "Medium", "High"]


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
}


def get_config():
    env = os.environ.get("FLASK_ENV", "development")
    return config_by_name.get(env, DevelopmentConfig)
