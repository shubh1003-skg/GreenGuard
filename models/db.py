"""
models/db.py
------------
Single shared MongoDB connection for the whole app, using PyMongo directly
(no ORM) so we have full control over schema validation and indexes.

Usage:
    from models.db import get_db
    db = get_db()
    db.users.find_one({...})
"""

from pymongo import MongoClient, ASCENDING
from pymongo.errors import ConnectionFailure

_client = None
_db = None


def init_db(app):
    """Initialize the MongoDB connection using the app's config.
    Call this once from app.py during app creation.
    """
    global _client, _db

    mongo_uri = app.config.get("MONGO_URI")
    db_name = app.config.get("MONGO_DB_NAME", "greenguard")

    if not mongo_uri:
        raise RuntimeError(
            "MONGO_URI is not set. Add it to your .env file. "
            "See .env.example for the expected format."
        )

    try:
        _client = MongoClient(mongo_uri, serverSelectionTimeoutMS=8000)
        # Trigger a quick check that the connection actually works.
        _client.admin.command("ping")
        _db = _client[db_name]
        _ensure_indexes(_db)
        app.logger.info("✅ Connected to MongoDB Atlas (db: %s)", db_name)
    except ConnectionFailure as exc:
        app.logger.error("❌ Could not connect to MongoDB: %s", exc)
        raise

    return _db


def _ensure_indexes(db):
    """Create indexes used throughout the app. Safe to run on every boot —
    MongoDB no-ops if an identical index already exists.
    """
    db.users.create_index("email", unique=True)
    db.users.create_index("username", unique=True)
    db.complaints.create_index([("user_id", ASCENDING)])
    db.complaints.create_index([("status", ASCENDING)])
    db.complaints.create_index([("category", ASCENDING)])
    db.complaints.create_index([("created_at", ASCENDING)])
    db.admins.create_index("email", unique=True)


def get_db():
    """Return the active database handle. Raises if init_db() was never called."""
    if _db is None:
        raise RuntimeError("Database not initialized. Call init_db(app) first.")
    return _db
