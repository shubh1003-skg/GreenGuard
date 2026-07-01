"""
routes/admin.py
-------------------
Admin-only routes: dashboard overview, complaint management (search/filter/
update/delete), user management, analytics with charts, complaint heatmap.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required

from models.complaint import (
    get_all_complaints,
    find_complaint_by_id,
    update_complaint_status,
    delete_complaint,
    get_dashboard_counts,
    get_category_breakdown,
    get_status_breakdown,
    get_complaint_trends,
    get_resolution_rate,
    get_complaint_locations,
)
from models.db import get_db
from utils.decorators import admin_required
from utils.cloud_storage import delete_image

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@login_required
@admin_required
def index():
    counts = get_dashboard_counts()
    resolution_rate = get_resolution_rate()
    recent_complaints, _ = get_all_complaints(limit=8)
    db = get_db()
    total_users = db.users.count_documents({})

    return render_template(
        "admin/index.html",
        counts=counts,
        resolution_rate=resolution_rate,
        recent_complaints=recent_complaints,
        total_users=total_users,
    )


@admin_bp.route("/complaints")
@login_required
@admin_required
def complaints():
    status = request.args.get("status", "")
    category = request.args.get("category", "")
    priority = request.args.get("priority", "")
    search = request.args.get("search", "")
    page = max(int(request.args.get("page", 1)), 1)
    per_page = 15

    filters = {"status": status, "category": category, "priority": priority}
    results, total = get_all_complaints(
        filters=filters, search=search, limit=per_page, skip=(page - 1) * per_page
    )

    total_pages = max((total + per_page - 1) // per_page, 1)

    return render_template(
        "admin/complaints.html",
        complaints=results,
        total=total,
        page=page,
        total_pages=total_pages,
        filters={"status": status, "category": category, "priority": priority, "search": search},
    )


@admin_bp.route("/complaints/<complaint_id>")
@login_required
@admin_required
def complaint_detail(complaint_id):
    complaint = find_complaint_by_id(complaint_id)
    if not complaint:
        flash("Complaint not found.", "error")
        return redirect(url_for("admin.complaints"))

    db = get_db()
    reporter = db.users.find_one({"_id": complaint["user_id"]})

    return render_template("admin/complaint_detail.html", complaint=complaint, reporter=reporter)


@admin_bp.route("/complaints/<complaint_id>/update-status", methods=["POST"])
@login_required
@admin_required
def update_status(complaint_id):
    new_status = request.form.get("status")
    note = request.form.get("note", "").strip() or None

    success = update_complaint_status(complaint_id, new_status, note=note, changed_by="admin")
    if success:
        flash(f"Complaint status updated to '{new_status}'.", "success")
    else:
        flash("Could not update complaint status.", "error")

    return redirect(url_for("admin.complaint_detail", complaint_id=complaint_id))


@admin_bp.route("/complaints/<complaint_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_complaint_route(complaint_id):
    complaint = find_complaint_by_id(complaint_id)
    if complaint and complaint.get("image_public_id"):
        delete_image(complaint["image_public_id"])

    if delete_complaint(complaint_id):
        flash("Complaint deleted successfully.", "success")
    else:
        flash("Could not delete complaint.", "error")

    return redirect(url_for("admin.complaints"))


@admin_bp.route("/users")
@login_required
@admin_required
def users():
    db = get_db()
    search = request.args.get("search", "")
    query = {}
    if search:
        query["$or"] = [
            {"username": {"$regex": search, "$options": "i"}},
            {"email": {"$regex": search, "$options": "i"}},
        ]
    all_users = list(db.users.find(query).sort("created_at", -1))
    return render_template("admin/users.html", users=all_users, search=search)


@admin_bp.route("/users/<user_id>/toggle-active", methods=["POST"])
@login_required
@admin_required
def toggle_user_active(user_id):
    from bson import ObjectId

    db = get_db()
    user_doc = db.users.find_one({"_id": ObjectId(user_id)})
    if not user_doc:
        flash("User not found.", "error")
        return redirect(url_for("admin.users"))

    new_status = not user_doc.get("is_active", True)
    db.users.update_one({"_id": ObjectId(user_id)}, {"$set": {"is_active": new_status}})
    flash(f"User {'activated' if new_status else 'deactivated'} successfully.", "success")
    return redirect(url_for("admin.users"))


@admin_bp.route("/analytics")
@login_required
@admin_required
def analytics():
    category_data = get_category_breakdown()
    status_data = get_status_breakdown()
    trend_data = get_complaint_trends(days=30)
    resolution_rate = get_resolution_rate()

    return render_template(
        "admin/analytics.html",
        category_data=category_data,
        status_data=status_data,
        trend_data=trend_data,
        resolution_rate=resolution_rate,
    )


@admin_bp.route("/heatmap")
@login_required
@admin_required
def heatmap():
    locations = get_complaint_locations()
    return render_template("admin/heatmap.html", locations=locations)


@admin_bp.route("/api/heatmap-data")
@login_required
@admin_required
def heatmap_data():
    """JSON endpoint consumed by the Leaflet heatmap layer."""
    locations = get_complaint_locations()
    points = [
        {
            "lat": loc["location"]["lat"],
            "lng": loc["location"]["lng"],
            "title": loc["title"],
            "category": loc["category"],
            "status": loc["status"],
            "priority": loc.get("priority", "Medium"),
        }
        for loc in locations
        if loc.get("location")
    ]
    return jsonify(points)
