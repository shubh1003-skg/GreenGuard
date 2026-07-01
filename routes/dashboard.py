"""
routes/dashboard.py
-----------------------
Authenticated user routes: dashboard home, report issue (with AI analysis),
complaint history & detail, maps view, profile, settings.
"""

from flask import (
    Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
)
from flask_login import login_required, current_user

from models.complaint import (
    create_complaint,
    get_complaints_for_user,
    find_complaint_by_id,
    get_dashboard_counts,
    validate_complaint_input,
)
from models.user import update_user_profile, increment_user_stat, find_user_by_id
from utils.decorators import user_required
from utils.file_validation import validate_image_file
from utils.cloud_storage import upload_complaint_image, upload_profile_image
from utils.ai_analysis import analyze_complaint_image

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
@user_required
def index():
    counts = get_dashboard_counts(user_id=current_user.id)
    recent_complaints = get_complaints_for_user(current_user.id, limit=5)
    return render_template(
        "dashboard/index.html",
        counts=counts,
        recent_complaints=recent_complaints,
    )


@dashboard_bp.route("/dashboard/report", methods=["GET", "POST"])
@login_required
@user_required
def report_issue():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        lat = request.form.get("lat")
        lng = request.form.get("lng")
        address = request.form.get("address", "").strip() or None
        priority = request.form.get("priority", "Medium")

        error = validate_complaint_input(title, category, description, lat, lng)
        if error:
            flash(error, "error")
            return render_template(
                "dashboard/report_issue.html",
                categories=current_app.config["COMPLAINT_CATEGORIES"],
                form_data=request.form,
            )

        image_url, image_public_id = None, None
        image_file = request.files.get("image")
        if image_file and image_file.filename:
            is_valid, file_error, _ = validate_image_file(image_file)
            if not is_valid:
                flash(file_error, "error")
                return render_template(
                    "dashboard/report_issue.html",
                    categories=current_app.config["COMPLAINT_CATEGORIES"],
                    form_data=request.form,
                )
            image_url, image_public_id = upload_complaint_image(image_file, current_user.id)

        # Pull along any AI analysis the client already ran (see /analyze-image below)
        ai_analysis = None
        if request.form.get("ai_detected_category"):
            ai_analysis = {
                "detected_category": request.form.get("ai_detected_category"),
                "generated_description": request.form.get("ai_generated_description"),
                "suggested_priority": request.form.get("ai_suggested_priority"),
                "confidence_note": request.form.get("ai_confidence_note"),
            }

        complaint = create_complaint(
            user_id=current_user.id,
            title=title,
            category=category,
            description=description,
            lat=lat,
            lng=lng,
            address=address,
            image_url=image_url,
            image_public_id=image_public_id,
            ai_analysis=ai_analysis,
            priority=priority,
        )

        increment_user_stat(current_user.id, "total_complaints", 1)

        flash("Your complaint has been submitted successfully!", "success")
        return redirect(url_for("dashboard.complaint_detail", complaint_id=complaint["_id"]))

    return render_template(
        "dashboard/report_issue.html",
        categories=current_app.config["COMPLAINT_CATEGORIES"],
    )


@dashboard_bp.route("/dashboard/analyze-image", methods=["POST"])
@login_required
@user_required
def analyze_image():
    """AJAX endpoint called from the report-issue page after an image is
    selected, before the form is submitted. Returns AI suggestions as JSON.
    """
    image_file = request.files.get("image")
    if not image_file or not image_file.filename:
        return jsonify({"error": "No image provided."}), 400

    is_valid, error, _ = validate_image_file(image_file)
    if not is_valid:
        return jsonify({"error": error}), 400

    user_context = request.form.get("description", "")
    image_file.stream.seek(0)
    image_bytes = image_file.stream.read()
    mime_type = image_file.mimetype or "image/jpeg"

    result = analyze_complaint_image(image_bytes, mime_type, user_context)
    return jsonify(result)


@dashboard_bp.route("/dashboard/complaints")
@login_required
@user_required
def my_complaints():
    complaints = get_complaints_for_user(current_user.id)
    return render_template("dashboard/my_complaints.html", complaints=complaints)


@dashboard_bp.route("/dashboard/complaints/<complaint_id>")
@login_required
@user_required
def complaint_detail(complaint_id):
    complaint = find_complaint_by_id(complaint_id)
    if not complaint or str(complaint["user_id"]) != current_user.id:
        flash("Complaint not found.", "error")
        return redirect(url_for("dashboard.my_complaints"))
    return render_template("dashboard/complaint_detail.html", complaint=complaint)


@dashboard_bp.route("/dashboard/maps")
@login_required
@user_required
def maps_view():
    complaints = get_complaints_for_user(current_user.id)
    return render_template("dashboard/maps.html", complaints=complaints)


@dashboard_bp.route("/dashboard/analytics")
@login_required
@user_required
def analytics():
    counts = get_dashboard_counts(user_id=current_user.id)
    complaints = get_complaints_for_user(current_user.id)
    return render_template("dashboard/analytics.html", counts=counts, complaints=complaints)


@dashboard_bp.route("/dashboard/profile", methods=["GET", "POST"])
@login_required
@user_required
def profile():
    if request.method == "POST":
        updates = {}
        username = request.form.get("username", "").strip()
        phone = request.form.get("phone", "").strip()
        if username:
            updates["username"] = username
        if phone:
            updates["phone"] = phone

        image_file = request.files.get("profile_image")
        if image_file and image_file.filename:
            is_valid, error, _ = validate_image_file(image_file)
            if not is_valid:
                flash(error, "error")
                return redirect(url_for("dashboard.profile"))
            image_url, _ = upload_profile_image(image_file, current_user.id)
            if image_url:
                updates["profile_image_url"] = image_url

        if updates:
            update_user_profile(current_user.id, updates)
            flash("Profile updated successfully.", "success")

        return redirect(url_for("dashboard.profile"))

    user_doc = find_user_by_id(current_user.id)
    return render_template("dashboard/profile.html", user_doc=user_doc)


@dashboard_bp.route("/dashboard/settings")
@login_required
@user_required
def settings():
    return render_template("dashboard/settings.html")
