"""SQLite engine and session factory for the Local backend."""

from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker


def run_migrations(database_path: str | Path = "data/local.sqlite3") -> None:
    """Apply numbered SQLite migrations once, preserving a checksum per version."""
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    migrations_dir = Path(__file__).with_name("migrations")
    with sqlite3.connect(path) as connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations (version TEXT PRIMARY KEY, checksum TEXT NOT NULL, applied_at TEXT NOT NULL)"
        )
        applied = {
            row[0]: row[1]
            for row in connection.execute("SELECT version, checksum FROM schema_migrations")
        }
        for migration in sorted(migrations_dir.glob("*.sql")):
            version = migration.stem
            checksum = hashlib.sha256(migration.read_bytes()).hexdigest()
            if version in applied:
                if applied[version] != checksum:
                    raise RuntimeError(f"migration checksum changed: {version}")
                continue
            connection.executescript(migration.read_text(encoding="utf-8"))
            connection.execute(
                "INSERT INTO schema_migrations(version, checksum, applied_at) VALUES (?, ?, datetime('now'))",
                (version, checksum),
            )
        connection.commit()


def create_sqlite_engine(database_path: str | Path = "data/local.sqlite3") -> Engine:
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        f"sqlite:///{path.as_posix()}",
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(engine, "connect")
    def configure_sqlite(dbapi_connection: object, connection_record: object) -> None:
        cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.execute("PRAGMA journal_mode = WAL")
        cursor.execute("PRAGMA synchronous = NORMAL")
        cursor.close()

    return engine


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
