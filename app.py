"""
app.py
--------
GreenGuard application entry point.

Uses the application factory pattern so the app can be configured
differently for testing, development, and production (e.g. via Gunicorn
on Render, which imports `app` from this module).
"""

import logging
from flask import Flask
from flask_login import LoginManager

from config import get_config
from models.db import init_db
from models.user import load_user_for_login

login_manager = LoginManager()


def create_app():
    app = Flask(__name__)
    app.config.from_object(get_config())

    logging.basicConfig(level=logging.INFO)

    # ---- Database ----
    init_db(app)

    # ---- Login manager ----
    login_manager.init_app(app)
    login_manager.login_view = str("auth.login")
    login_manager.login_message = "Please log in to access this page."
    login_manager.login_message_category = "warning"

    @login_manager.user_loader
    def user_loader(composite_id):
        return load_user_for_login(composite_id)

    # ---- Blueprints ----
    from routes.main import main_bp
    from routes.auth import auth_bp
    from routes.dashboard import dashboard_bp
    from routes.admin import admin_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(admin_bp)

    # ---- Template context: make COMPLAINT_CATEGORIES etc. available everywhere ----
    @app.context_processor
    def inject_globals():
        return {
            "complaint_categories": app.config["COMPLAINT_CATEGORIES"],
            "complaint_statuses": app.config["COMPLAINT_STATUSES"],
            "priority_levels": app.config["PRIORITY_LEVELS"],
        }

    # ---- Error handlers ----
    @app.errorhandler(403)
    def forbidden(e):
        return _render_error(403, "Access denied. You don't have permission to view this page.")

    @app.errorhandler(404)
    def not_found(e):
        return _render_error(404, "The page you're looking for doesn't exist.")

    @app.errorhandler(500)
    def server_error(e):
        app.logger.error("Server error: %s", e)
        return _render_error(500, "Something went wrong on our end. Please try again later.")

    def _render_error(code, message):
        from flask import render_template
        try:
            return render_template("error.html", code=code, message=message), code
        except Exception:
            return message, code

    return app


# For `flask run` and for Gunicorn (`gunicorn app:app`) on Render.
app = create_app()

import os
if __name__ == "__main__":
       port = int(os.environ.get("PORT", 5000))
    app.run(
        host="0.0.0.0",
        port=port,
        debug=app.config.get("DEBUG", False)
    )
