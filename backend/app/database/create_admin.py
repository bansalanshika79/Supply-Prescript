
import getpass
import re
import sys

from sqlalchemy import select

from backend.app.database.models.user import User
from backend.app.database.session import SessionLocal
from backend.app.services.auth_service import hash_password


def create_first_admin():
    db = SessionLocal()

    try:
        existing_admin = db.scalar(
            select(User.id).where(User.role == "ADMIN").limit(1)
        )

        if existing_admin is not None:
            print("An Admin account already exists.")
            return

        username = input("Enter Admin username: ").strip()

        if not re.fullmatch(r"[A-Za-z0-9_.-]{3,50}", username):
            print(
                "Username must contain 3-50 characters: "
                "letters, numbers, dots, underscores or hyphens."
            )
            return

        existing_user = db.scalar(
            select(User.id).where(User.username == username)
        )

        if existing_user is not None:
            print("This username is already registered.")
            return

        password = getpass.getpass("Enter Admin password: ")
        confirm_password = getpass.getpass("Confirm Admin password: ")

        if password != confirm_password:
            print("Passwords do not match.")
            return

        if len(password) < 12:
            print("Password must contain at least 12 characters.")
            return

        if len(password.encode("utf-8")) > 72:
            print("Password exceeds the maximum supported length.")
            return

        admin = User(
            username=username,
            password_hash=hash_password(password),
            role="ADMIN",
            is_active=True,
        )

        db.add(admin)
        db.commit()

        print("First Admin account created successfully.")
        print("Username:", username)
        print("Role: ADMIN")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    try:
        create_first_admin()
    except Exception as exc:
        print("Admin setup failed:", str(exc))
        sys.exit(1)

