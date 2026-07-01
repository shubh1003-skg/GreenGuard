"""
models/user.py
--------------
User model + data-access functions for the "users" and "admins" collections.

Schema (users collection):
{
    "_id": ObjectId,
    "username": str,            # unique
    "email": str,                # unique, lowercase
    "password_hash": str,
    "role": "user",              # always "user" for this collection
    "profile_image_url": str | None,
    "phone": str | None,
    "created_at": datetime,
    "updated_at": datetime,
    "is_active": bool,
    "stats": {
        "total_complaints": int,
        "resolved_complaints": int,
        "impact_score": int       # gamified environmental impact score
    }
}

Schema (admins collection):
{
    "_id": ObjectId,
    "username": str,
    "email": str,                # unique, lowercase
    "password_hash": str,
    "role": "admin",
    "created_at": datetime
}

Validation rules:
- username: 3-30 chars, alphanumeric + underscore
- email: must pass email-validator's syntax check
- password: minimum 8 chars, at least one letter and one number
"""

import re
from datetime import datetime, timezone
from bson import ObjectId
from bson.errors import InvalidId
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from email_validator import validate_email, EmailNotValidError

from models.db import get_db

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,30}$")
PASSWORD_MIN_LEN = 8


class User(UserMixin):
    """Wraps a MongoDB user/admin document to satisfy Flask-Login's interface.

    Flask-Login needs: get_id(), is_authenticated, is_active, is_anonymous.
    UserMixin provides sane defaults for all but get_id(), which we override
    to return a composite id so we can distinguish users from admins.
    """

    def __init__(self, doc, role="user"):
        self.doc = doc
        self.role = role  # "user" or "admin"

    def get_id(self):
        # Prefix lets the user_loader know which collection to query.
        return f"{self.role}:{self.doc['_id']}"

    @property
    def id(self):
        return str(self.doc["_id"])

    @property
    def username(self):
        return self.doc.get("username")

    @property
    def email(self):
        return self.doc.get("email")

    @property
    def profile_image_url(self):
        return self.doc.get("profile_image_url")

    @property
    def is_admin(self):
        return self.role == "admin"

    @property
    def stats(self):
        return self.doc.get("stats", {"total_complaints": 0, "resolved_complaints": 0, "impact_score": 0})


# ----------------------------------------------------------------------
# Validation helpers
# ----------------------------------------------------------------------

def validate_username(username: str):
    if not username or not USERNAME_RE.match(username):
        return "Username must be 3-30 characters: letters, numbers, underscores only."
    return None


def validate_password_strength(password: str):
    if not password or len(password) < PASSWORD_MIN_LEN:
        return f"Password must be at least {PASSWORD_MIN_LEN} characters long."
    if not re.search(r"[A-Za-z]", password):
        return "Password must contain at least one letter."
    if not re.search(r"[0-9]", password):
        return "Password must contain at least one number."
    return None


def validate_email_address(email: str):
    try:
        valid = validate_email(email, check_deliverability=False)
        return None, valid.normalized.lower()
    except EmailNotValidError as exc:
        return str(exc), None


# ----------------------------------------------------------------------
# Data access — Users
# ----------------------------------------------------------------------

def create_user(username: str, email: str, password: str):
    """Create a new user document. Returns (user_doc, error_message)."""
    db = get_db()

    err = validate_username(username)
    if err:
        return None, err

    err = validate_password_strength(password)
    if err:
        return None, err

    err, normalized_email = validate_email_address(email)
    if err:
        return None, "Please enter a valid email address."

    if db.users.find_one({"email": normalized_email}):
        return None, "An account with this email already exists."

    if db.users.find_one({"username": username}):
        return None, "This username is already taken."

    now = datetime.now(timezone.utc)
    user_doc = {
        "username": username,
        "email": normalized_email,
        "password_hash": generate_password_hash(password),
        "role": "user",
        "profile_image_url": None,
        "phone": None,
        "created_at": now,
        "updated_at": now,
        "is_active": True,
        "stats": {
            "total_complaints": 0,
            "resolved_complaints": 0,
            "impact_score": 0,
        },
    }

    result = db.users.insert_one(user_doc)
    user_doc["_id"] = result.inserted_id
    return user_doc, None


def find_user_by_email(email: str):
    db = get_db()
    return db.users.find_one({"email": email.lower().strip()})


def find_user_by_id(user_id: str):
    db = get_db()
    try:
        return db.users.find_one({"_id": ObjectId(user_id)})
    except InvalidId:
        return None


def verify_user_password(user_doc, password: str) -> bool:
    if not user_doc:
        return False
    return check_password_hash(user_doc["password_hash"], password)


def update_user_profile(user_id: str, updates: dict):
    """Whitelist-based profile update to prevent mass-assignment issues."""
    db = get_db()
    allowed_fields = {"username", "phone", "profile_image_url"}
    safe_updates = {k: v for k, v in updates.items() if k in allowed_fields}
    if not safe_updates:
        return False
    safe_updates["updated_at"] = datetime.now(timezone.utc)
    result = db.users.update_one({"_id": ObjectId(user_id)}, {"$set": safe_updates})
    return result.modified_count > 0


def increment_user_stat(user_id: str, field: str, amount: int = 1):
    db = get_db()
    db.users.update_one(
        {"_id": ObjectId(user_id)},
        {"$inc": {f"stats.{field}": amount}},
    )


# ----------------------------------------------------------------------
# Data access — Admins
# ----------------------------------------------------------------------

def find_admin_by_email(email: str):
    db = get_db()
    return db.admins.find_one({"email": email.lower().strip()})


def find_admin_by_id(admin_id: str):
    db = get_db()
    try:
        return db.admins.find_one({"_id": ObjectId(admin_id)})
    except InvalidId:
        return None


def create_admin_if_not_exists(username: str, email: str, password: str):
    """Used only by utils/seed_admin.py during initial setup."""
    db = get_db()
    email = email.lower().strip()
    if db.admins.find_one({"email": email}):
        return None, "An admin with this email already exists."

    admin_doc = {
        "username": username,
        "email": email,
        "password_hash": generate_password_hash(password),
        "role": "admin",
        "created_at": datetime.now(timezone.utc),
    }
    result = db.admins.insert_one(admin_doc)
    admin_doc["_id"] = result.inserted_id
    return admin_doc, None


# ----------------------------------------------------------------------
# Flask-Login loader (registered in app.py)
# ----------------------------------------------------------------------

def load_user_for_login(composite_id: str):
    """composite_id looks like 'user:<ObjectId>' or 'admin:<ObjectId>'."""
    try:
        role, raw_id = composite_id.split(":", 1)
    except ValueError:
        return None

    if role == "admin":
        doc = find_admin_by_id(raw_id)
        return User(doc, role="admin") if doc else None

    doc = find_user_by_id(raw_id)
    return User(doc, role="user") if doc else None
