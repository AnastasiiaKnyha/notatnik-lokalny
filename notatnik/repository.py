import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from notatnik.errors import NoteError
from notatnik.models import AiResult, Note

SCHEMA_VERSION = 1
AI_KINDS = ("summary", "tags", "key_points")

SCHEMA = """
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    content TEXT NOT NULL CHECK (length(trim(content)) > 0),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ai_results (
    id INTEGER PRIMARY KEY,
    note_id INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
    kind TEXT NOT NULL CHECK (kind IN ('summary', 'tags', 'key_points')),
    content TEXT NOT NULL CHECK (length(trim(content)) > 0),
    model TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_ai_results_note ON ai_results(note_id);
"""

NOTE_COLUMNS = "id, title, content, created_at, updated_at"
AI_COLUMNS = "id, note_id, kind, content, model, created_at"


def now_text() -> str:
    # local time without microseconds, for example 2026-12-14 18:30:05
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def check_text(title: str, content: str) -> None:
    if not title.strip():
        raise NoteError("Tytuł nie może być pusty. Wpisz tytuł notatki.")
    if not content.strip():
        raise NoteError("Treść nie może być pusta. Wpisz treść notatki.")


class NoteRepository:
    # all sql of the project is in this class, the window will only call its methods

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        # sqlite checks foreign keys only when this is turned on
        connection.execute("PRAGMA foreign_keys = ON")
        connection.create_function("lower_pl", 1, lower_text, deterministic=True)
        try:
            # one transaction, commit when everything is ok, rollback after an error
            with connection:
                yield connection
        finally:
            # the connection is always closed, also after an error
            connection.close()

    def initialize(self) -> None:
        # the folder and the database file are created automatically
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as connection:
            connection.executescript(SCHEMA)
            # pragma can not take a parameter, the value is a constant from the code
            connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    def schema_version(self) -> int:
        with self.connect() as connection:
            return int(connection.execute("PRAGMA user_version").fetchone()[0])