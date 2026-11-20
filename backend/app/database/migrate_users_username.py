
from sqlalchemy import inspect, text

from backend.app.database.session import engine


def migrate_users_table():
    """Safely migrate users.email to users.username."""

    with engine.begin() as connection:
        inspector = inspect(connection)

        if "users" not in inspector.get_table_names():
            raise RuntimeError("Users table does not exist.")

        columns = {
            column["name"]
            for column in inspector.get_columns("users")
        }

        if "email" in columns and "username" not in columns:
            connection.execute(
                text(
                    "ALTER TABLE users "
                    "RENAME COLUMN email TO username"
                )
            )
            print("Renamed email column to username.")

        elif "username" in columns:
            print("Username column already exists.")

        else:
            raise RuntimeError(
                "Cannot safely identify the users login column."
            )

        inspector = inspect(connection)

        constraints = inspector.get_unique_constraints("users")

        constraint_names = {
            constraint["name"]
            for constraint in constraints
        }

        if "uq_users_email" in constraint_names:
            connection.execute(
                text(
                    "ALTER TABLE users "
                    "RENAME CONSTRAINT uq_users_email "
                    "TO uq_users_username"
                )
            )
            print("Renamed unique constraint.")

        elif "uq_users_username" in constraint_names:
            print("Username unique constraint already exists.")

        else:
            raise RuntimeError(
                "Expected users unique constraint was not found."
            )

        inspector = inspect(connection)

        final_columns = [
            column["name"]
            for column in inspector.get_columns("users")
        ]

        print("Migration successful.")
        print("Users table columns:", final_columns)


if __name__ == "__main__":
    migrate_users_table()
