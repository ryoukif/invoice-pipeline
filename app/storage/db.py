"""SQLite connection and schema initialization helpers."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from app.config import DATA_DIR

DEFAULT_DB_PATH = DATA_DIR / "invoice_pipeline.sqlite3"
SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def connect(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open a SQLite connection configured for repository usage."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database(db_path: Path = DEFAULT_DB_PATH) -> None:
    """Create the database file and apply the current schema."""
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    with connect(db_path) as connection:
        connection.executescript(schema)
        _ensure_invoice_columns(connection)


def _ensure_invoice_columns(connection: sqlite3.Connection) -> None:
    existing_columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(invoices)").fetchall()
    }
    columns = {
        "tex_path": "TEXT",
        "snapshot_path": "TEXT",
        "archive_path": "TEXT",
        "manifest_path": "TEXT",
        "compile_log_path": "TEXT",
    }
    for name, column_type in columns.items():
        if name not in existing_columns:
            connection.execute(f"ALTER TABLE invoices ADD COLUMN {name} {column_type}")
