"""
utils/decorators.py
---------------------
Route-protection decorators layered on top of Flask-Login's @login_required.
"""

from functools import wraps
from flask import abort, redirect, url_for, flash
from flask_login import current_user


def admin_required(view_func):
    """Restrict a route to authenticated admins only."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            flash("Please log in to access the admin panel.", "warning")
            return redirect(url_for("auth.admin_login"))
        if not getattr(current_user, "is_admin", False):
            abort(403)
        return view_func(*args, **kwargs)

    return wrapped


def user_required(view_func):
    """Restrict a route to authenticated regular users (not admins)."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login"))
        if getattr(current_user, "is_admin", False):
            abort(403)
        return view_func(*args, **kwargs)

    return wrapped
