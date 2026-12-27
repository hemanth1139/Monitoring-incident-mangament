from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    """Base class for SQLAlchemy ORM models."""


engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """Yield a database session for FastAPI route dependencies."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create database tables and apply lightweight column migrations."""
    import app.models.monitoring  # noqa: F401

    Base.metadata.create_all(bind=engine)

    if engine.dialect.name == "postgresql":
        migrations = [
            "ALTER TABLE monitored_services ADD COLUMN IF NOT EXISTS last_checked_at TIMESTAMPTZ",
            "ALTER TABLE monitored_services ADD COLUMN IF NOT EXISTS last_response_time_ms DOUBLE PRECISION",
            "ALTER TABLE monitored_services ADD COLUMN IF NOT EXISTS last_status_code INTEGER",
            "ALTER TABLE incidents ADD COLUMN IF NOT EXISTS details VARCHAR(500)",
        ]
        with engine.begin() as conn:
            for stmt in migrations:
                conn.execute(text(stmt))


def check_db_connection() -> bool:
    """Verify that the database is reachable."""
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return True
