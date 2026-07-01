"""
models/complaint.py
--------------------
Complaint model + data-access functions for the "complaints" collection.

Schema:
{
    "_id": ObjectId,
    "user_id": ObjectId,            # ref -> users._id
    "title": str,
    "category": str,                # one of Config.COMPLAINT_CATEGORIES
    "description": str,
    "image_url": str | None,        # Cloudinary secure_url
    "image_public_id": str | None,  # Cloudinary public_id (for deletion)
    "location": {
        "lat": float,
        "lng": float,
        "address": str | None
    },
    "status": str,                  # one of Config.COMPLAINT_STATUSES
    "priority": str,                 # Low | Medium | High
    "ai_analysis": {
        "detected_category": str | None,
        "generated_description": str | None,
        "suggested_priority": str | None,
        "confidence_note": str | None
    } | None,
    "status_history": [
        {"status": str, "note": str | None, "changed_at": datetime, "changed_by": str}
    ],
    "created_at": datetime,
    "updated_at": datetime
}

Validation rules:
- title: required, 5-120 chars
- category: must be in Config.COMPLAINT_CATEGORIES
- description: required, 10-2000 chars
- location.lat / location.lng: required, valid float ranges
"""

from datetime import datetime, timezone
from bson import ObjectId
from bson.errors import InvalidId

from models.db import get_db

VALID_CATEGORIES = [
    "Illegal Tree Cutting",
    "Garbage Dumping",
    "Pollution",
    "Water Leakage",
    "Road Damage",
    "Injured Animal",
    "Wildlife Threat",
    "Other",
]

VALID_STATUSES = ["Pending", "Under Review", "In Progress", "Resolved", "Rejected"]
VALID_PRIORITIES = ["Low", "Medium", "High"]


def validate_complaint_input(title, category, description, lat, lng):
    if not title or not (5 <= len(title.strip()) <= 120):
        return "Title must be between 5 and 120 characters."
    if category not in VALID_CATEGORIES:
        return "Please select a valid category."
    if not description or not (10 <= len(description.strip()) <= 2000):
        return "Description must be between 10 and 2000 characters."
    try:
        lat_f, lng_f = float(lat), float(lng)
        if not (-90 <= lat_f <= 90) or not (-180 <= lng_f <= 180):
            return "Invalid map coordinates."
    except (TypeError, ValueError):
        return "Please pin a location on the map."
    return None


def create_complaint(
    user_id,
    title,
    category,
    description,
    lat,
    lng,
    address=None,
    image_url=None,
    image_public_id=None,
    ai_analysis=None,
    priority="Medium",
):
    db = get_db()
    now = datetime.now(timezone.utc)

    doc = {
        "user_id": ObjectId(user_id),
        "title": title.strip(),
        "category": category,
        "description": description.strip(),
        "image_url": image_url,
        "image_public_id": image_public_id,
        "location": {"lat": float(lat), "lng": float(lng), "address": address},
        "status": "Pending",
        "priority": priority if priority in VALID_PRIORITIES else "Medium",
        "ai_analysis": ai_analysis,
        "status_history": [
            {
                "status": "Pending",
                "note": "Complaint submitted by citizen.",
                "changed_at": now,
                "changed_by": "system",
            }
        ],
        "created_at": now,
        "updated_at": now,
    }

    result = db.complaints.insert_one(doc)
    doc["_id"] = result.inserted_id
    return doc


def find_complaint_by_id(complaint_id):
    db = get_db()
    try:
        return db.complaints.find_one({"_id": ObjectId(complaint_id)})
    except InvalidId:
        return None


def get_complaints_for_user(user_id, limit=None):
    db = get_db()
    cursor = db.complaints.find({"user_id": ObjectId(user_id)}).sort("created_at", -1)
    if limit:
        cursor = cursor.limit(limit)
    return list(cursor)


def get_all_complaints(filters=None, search=None, limit=100, skip=0):
    """Admin query with optional status/category filters and text search on title."""
    db = get_db()
    query = {}

    if filters:
        if filters.get("status"):
            query["status"] = filters["status"]
        if filters.get("category"):
            query["category"] = filters["category"]
        if filters.get("priority"):
            query["priority"] = filters["priority"]

    if search:
        query["title"] = {"$regex": search.strip(), "$options": "i"}

    cursor = (
        db.complaints.find(query)
        .sort("created_at", -1)
        .skip(skip)
        .limit(limit)
    )
    return list(cursor), db.complaints.count_documents(query)


def update_complaint_status(complaint_id, new_status, note=None, changed_by="admin"):
    if new_status not in VALID_STATUSES:
        return False
    db = get_db()
    now = datetime.now(timezone.utc)

    result = db.complaints.update_one(
        {"_id": ObjectId(complaint_id)},
        {
            "$set": {"status": new_status, "updated_at": now},
            "$push": {
                "status_history": {
                    "status": new_status,
                    "note": note,
                    "changed_at": now,
                    "changed_by": changed_by,
                }
            },
        },
    )

    if result.modified_count and new_status == "Resolved":
        complaint = find_complaint_by_id(complaint_id)
        if complaint:
            from models.user import increment_user_stat
            increment_user_stat(str(complaint["user_id"]), "resolved_complaints", 1)
            increment_user_stat(str(complaint["user_id"]), "impact_score", 10)

    return result.modified_count > 0


def delete_complaint(complaint_id):
    db = get_db()
    result = db.complaints.delete_one({"_id": ObjectId(complaint_id)})
    return result.deleted_count > 0


def get_complaint_locations(filters=None):
    """Lightweight projection for map markers / heatmap rendering."""
    db = get_db()
    query = filters or {}
    cursor = db.complaints.find(
        query, {"title": 1, "category": 1, "status": 1, "priority": 1, "location": 1}
    )
    return list(cursor)


# ----------------------------------------------------------------------
# Analytics aggregations (used by admin dashboard)
# ----------------------------------------------------------------------

def get_dashboard_counts(user_id=None):
    db = get_db()
    query = {"user_id": ObjectId(user_id)} if user_id else {}

    total = db.complaints.count_documents(query)
    pending = db.complaints.count_documents({**query, "status": "Pending"})
    in_progress = db.complaints.count_documents({**query, "status": "In Progress"})
    resolved = db.complaints.count_documents({**query, "status": "Resolved"})

    return {
        "total": total,
        "pending": pending,
        "in_progress": in_progress,
        "resolved": resolved,
    }


def get_category_breakdown():
    db = get_db()
    pipeline = [
        {"$group": {"_id": "$category", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
    ]
    return list(db.complaints.aggregate(pipeline))


def get_status_breakdown():
    db = get_db()
    pipeline = [
        {"$group": {"_id": "$status", "count": {"$sum": 1}}},
    ]
    return list(db.complaints.aggregate(pipeline))


def get_complaint_trends(days=30):
    """Returns daily complaint counts for the last N days for a line chart."""
    db = get_db()
    pipeline = [
        {
            "$group": {
                "_id": {
                    "$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}
                },
                "count": {"$sum": 1},
            }
        },
        {"$sort": {"_id": 1}},
        {"$limit": days},
    ]
    return list(db.complaints.aggregate(pipeline))


def get_resolution_rate():
    db = get_db()
    total = db.complaints.count_documents({})
    if total == 0:
        return 0.0
    resolved = db.complaints.count_documents({"status": "Resolved"})
    return round((resolved / total) * 100, 1)
