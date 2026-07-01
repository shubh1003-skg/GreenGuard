"""
utils/seed_admin.py
----------------------
One-time script to create the first admin account, using the credentials
from .env (ADMIN_EMAIL / ADMIN_PASSWORD / ADMIN_SETUP_KEY).

Usage (from project root, with venv activated):
    python -m utils.seed_admin

This is intentionally a standalone script (not a public route) so random
visitors can never create admin accounts through the website itself.
"""

import os
import sys

# Allow running as `python -m utils.seed_admin` from the project root.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402
from models.user import create_admin_if_not_exists  # noqa: E402


def main():
    app = create_app()

    with app.app_context():
        email = app.config.get("ADMIN_EMAIL")
        password = app.config.get("ADMIN_PASSWORD")
        setup_key = app.config.get("ADMIN_SETUP_KEY")

        if not all([email, password, setup_key]):
            print("❌ ADMIN_EMAIL, ADMIN_PASSWORD, and ADMIN_SETUP_KEY must all be set in .env")
            sys.exit(1)

        entered_key = input("Enter ADMIN_SETUP_KEY to confirm: ").strip()
        if entered_key != setup_key:
            print("❌ Setup key does not match. Aborting.")
            sys.exit(1)

        username = email.split("@")[0]
        admin_doc, error = create_admin_if_not_exists(username, email, password)

        if error:
            print(f"⚠️  {error}")
            sys.exit(1)

        print(f"✅ Admin account created successfully for {email}")


if __name__ == "__main__":
    main()
