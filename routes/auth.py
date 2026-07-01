"""
routes/auth.py
-----------------
Authentication routes: user register/login/logout, admin login/logout.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from flask_login import login_user, logout_user, login_required, current_user

from models.user import (
    create_user,
    find_user_by_email,
    verify_user_password,
    find_admin_by_email,
    User,
)
from werkzeug.security import check_password_hash

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        agree_terms = request.form.get("agree_terms")

        if not agree_terms:
            flash("You must agree to the Terms & Conditions to register.", "error")
            return render_template("auth/register.html", form_data=request.form)

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("auth/register.html", form_data=request.form)

        user_doc, error = create_user(username, email, password)
        if error:
            flash(error, "error")
            return render_template("auth/register.html", form_data=request.form)

        login_user(User(user_doc, role="user"))
        flash(f"Welcome to GreenGuard, {username}! Your account has been created.", "success")
        return redirect(url_for("dashboard.index"))

    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        remember = bool(request.form.get("remember_me"))

        user_doc = find_user_by_email(email)
        if not user_doc or not verify_user_password(user_doc, password):
            flash("Invalid email or password.", "error")
            return render_template("auth/login.html", form_data=request.form)

        login_user(User(user_doc, role="user"), remember=remember)
        flash(f"Welcome back, {user_doc['username']}!", "success")
        next_page = request.args.get("next")
        return redirect(next_page or url_for("dashboard.index"))

    return render_template("auth/login.html")


@auth_bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if current_user.is_authenticated and getattr(current_user, "is_admin", False):
        return redirect(url_for("admin.index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        admin_doc = find_admin_by_email(email)
        if not admin_doc or not check_password_hash(admin_doc["password_hash"], password):
            flash("Invalid admin credentials.", "error")
            return render_template("auth/admin_login.html")

        login_user(User(admin_doc, role="admin"))
        flash(f"Welcome back, {admin_doc['username']}.", "success")
        return redirect(url_for("admin.index"))

    return render_template("auth/admin_login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    is_admin = getattr(current_user, "is_admin", False)
    logout_user()
    session.clear()
    flash("You have been logged out successfully.", "success")
    return redirect(url_for("auth.admin_login") if is_admin else url_for("main.landing"))


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        user_doc = find_user_by_email(email)
        # Always show the same message whether or not the email exists,
        # to avoid leaking which emails are registered.
        flash(
            "If an account with that email exists, password reset instructions "
            "have been noted. (Email delivery is not wired up in this build — "
            "connect an email provider like SendGrid to enable this.)",
            "info",
        )
        return redirect(url_for("auth.login"))

    return render_template("auth/forgot_password.html")
