
from sqlalchemy import inspect

from backend.app.database.base import Base
from backend.app.database.session import engine
from backend.app.database.models import Decision


def initialize_database():
    """Create missing SupplyPrescript database tables."""

    Base.metadata.create_all(bind=engine)

    inspector = inspect(engine)
    tables = inspector.get_table_names()

    if "decisions" not in tables:
        raise RuntimeError(
            "Decision table was not created successfully."
        )

    print("Database initialization successful.")
    print("Available tables:", tables)


if __name__ == "__main__":
    initialize_database()
