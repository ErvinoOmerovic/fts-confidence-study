"""SQLite initialization for benchmark databases."""

import sqlite3
from collections.abc import Callable
from pathlib import Path

from src.database_migrations import migrate_benchmark_database


def benchmark_database_path(path: str | Path) -> Path:
    """Resolve a benchmark directory or stem to its SQLite database path."""
    path = Path(path)
    if path.exists() and path.is_dir():
        return path / "benchmarks.db"
    if path.suffix == "":
        return path / "benchmarks.db"
    return path


def connect_to_benchmark_database(
    path: str | Path,
    row_factory: Callable | None = None,
    noexist_ok: bool = True,
) -> tuple[sqlite3.Connection, sqlite3.Cursor]:
    """Open a benchmark database, creating and migrating its schema as needed."""
    path = benchmark_database_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not noexist_ok and not path.exists():
        raise FileNotFoundError(f"Database path '{path}' does not point to a file.")

    connection = sqlite3.connect(path)
    if row_factory is not None:
        connection.row_factory = row_factory
    cursor = connection.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS benchmarks (
            id INTEGER PRIMARY KEY NOT NULL,
            name TEXT NOT NULL,
            system_prompt TEXT NOT NULL,
            modulation TEXT NOT NULL,
            comparison_type TEXT NOT NULL,
            seed INTEGER NOT NULL DEFAULT 0,
            answer_extraction TEXT NOT NULL DEFAULT 'none',
            llm_judge TEXT,
            creation_date TEXT
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS benchmark_entries (
            bm_id INTEGER REFERENCES benchmarks(id),
            id INTEGER NOT NULL,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            options TEXT,
            options_header TEXT,
            PRIMARY KEY (bm_id, id)
        )
        """
    )
    migrate_benchmark_database(cursor)
    connection.commit()
    return connection, cursor
