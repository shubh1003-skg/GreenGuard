"""
routes/main.py
-----------------
Public-facing pages: landing page, About Project, About Developer, Contact.
"""

from flask import Blueprint, render_template, request, flash, redirect, url_for

from models.complaint import get_dashboard_counts, get_resolution_rate
from models.db import get_db

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def landing():
    db = get_db()
    stats = {
        "complaints_reported": db.complaints.count_documents({}),
        "trees_saved": db.complaints.count_documents(
            {"category": "Illegal Tree Cutting", "status": "Resolved"}
        ),
        "issues_resolved": db.complaints.count_documents({"status": "Resolved"}),
        "active_users": db.users.count_documents({"is_active": True}),
    }
    return render_template("landing.html", stats=stats)


@main_bp.route("/about-project")
def about_project():
    return render_template("about_project.html")


@main_bp.route("/about-developer")
def about_developer():
    return render_template("about_developer.html")


@main_bp.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        # No email backend wired up yet — acknowledge receipt gracefully.
        flash("Thanks for reaching out! We'll get back to you soon.", "success")
        return redirect(url_for("main.contact"))
    return render_template("contact.html")
