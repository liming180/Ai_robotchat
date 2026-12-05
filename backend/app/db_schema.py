"""Small, explicit schema setup for the Python-owned database."""
from __future__ import annotations

from sqlalchemy import inspect, text

from app.database import Base, engine


def init_schema() -> None:
    """Create tables and idempotently migrate only an existing SQLite file.

    No dialect-specific ALTER is ever issued to MySQL/PostgreSQL. Historical
    SQLite rows deliberately retain ``companion_id = NULL``.
    """
    if engine is None:
        raise RuntimeError("数据库未配置或连接失败")

    # Register ORM models before metadata creation.
    from app.models.memory import UserMemory, UserMood  # noqa: F401

    Base.metadata.create_all(bind=engine)
    if engine.dialect.name != "sqlite":
        return

    with engine.begin() as connection:
        inspector = inspect(connection)
        if not inspector.has_table("user_memories"):
            return
        columns = {column["name"] for column in inspector.get_columns("user_memories")}
        if "companion_id" not in columns:
            connection.execute(text(
                "ALTER TABLE user_memories ADD COLUMN companion_id VARCHAR(36)"
            ))
        connection.execute(text(
            "CREATE INDEX IF NOT EXISTS idx_user_memory_companion "
            "ON user_memories (user_id, companion_id)"
        ))
