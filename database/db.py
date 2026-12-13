from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base

DATABASE_URL = "sqlite:///./database/app.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def apply_sqlite_migrations() -> None:
    """Add columns introduced after an existing SQLite database was created.

    ``Base.metadata.create_all()`` creates missing tables but does not alter an
    existing table. These idempotent ALTER TABLE statements preserve all user
    records while bringing old Bloom databases up to the current model.
    """
    required_columns = {
        "fitness_goal": "VARCHAR DEFAULT 'General Fitness'",
        "distance_km": "FLOAT DEFAULT 0",
    }

    with engine.begin() as connection:
        table_exists = connection.exec_driver_sql(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='bloom_tracker'"
        ).scalar()
        if not table_exists:
            return

        existing_columns = {
            row[1]
            for row in connection.exec_driver_sql("PRAGMA table_info(bloom_tracker)")
        }
        for column_name, column_definition in required_columns.items():
            if column_name not in existing_columns:
                connection.exec_driver_sql(
                    f"ALTER TABLE bloom_tracker ADD COLUMN {column_name} {column_definition}"
                )
