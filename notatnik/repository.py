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

def lower_text(text: str | None) -> str | None:
    # sqlite lower() changes only english letters, python also changes Ł into ł
    if text is None:
        return None
    return text.lower()


def like_pattern(phrase: str) -> str:
    # % and _ have a special meaning in LIKE, so they are escaped with a backslash
    escaped = phrase.lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"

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

    def add(self, title: str, content: str) -> int:
        check_text(title, content)
        now = now_text()
        with self.connect() as connection:
            cursor = connection.execute(
                "INSERT INTO notes (title, content, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (title.strip(), content, now, now),
            )
            return int(cursor.lastrowid)

    def get(self, note_id: int) -> Note:
        with self.connect() as connection:
            row = connection.execute(
                f"SELECT {NOTE_COLUMNS} FROM notes WHERE id = ?",
                (note_id,),
            ).fetchone()
        if row is None:
            raise NoteError(f"Nie znaleziono notatki o numerze {note_id}. Mogła zostać usunięta.")
        return Note(**dict(row))

    def list_all(self) -> list[Note]:
        with self.connect() as connection:
            rows = connection.execute(
                f"SELECT {NOTE_COLUMNS} FROM notes ORDER BY updated_at DESC, id DESC"
            ).fetchall()
        return [Note(**dict(row)) for row in rows]

    def search(self, phrase: str) -> list[Note]:
        # empty phrase means no filter
        if not phrase.strip():
            return self.list_all()
        pattern = like_pattern(phrase.strip())
        with self.connect() as connection:
            rows = connection.execute(
                f"""SELECT {NOTE_COLUMNS} FROM notes
                WHERE lower_pl(title) LIKE ? ESCAPE '\\' OR lower_pl(content) LIKE ? ESCAPE '\\'
                ORDER BY updated_at DESC, id DESC""",
                (pattern, pattern),
            ).fetchall()
        return [Note(**dict(row)) for row in rows]

    def update(self, note_id: int, title: str, content: str) -> Note:
        check_text(title, content)
        with self.connect() as connection:
            cursor = connection.execute(
                "UPDATE notes SET title = ?, content = ?, updated_at = ? WHERE id = ?",
                (title.strip(), content, now_text(), note_id),
            )
            changed = cursor.rowcount
        if changed == 0:
            raise NoteError(f"Nie znaleziono notatki o numerze {note_id}. Mogła zostać usunięta.")
        return self.get(note_id)

    def delete(self, note_id: int) -> bool:
        # results from the model are removed together with the note, see ON DELETE CASCADE
        with self.connect() as connection:
            cursor = connection.execute("DELETE FROM notes WHERE id = ?", (note_id,))
            return cursor.rowcount > 0

    def save_ai_result(self, note_id: int, kind: str, content: str, model: str) -> int:
        if kind not in AI_KINDS:
            raise NoteError(f"Nieznany rodzaj wyniku \"{kind}\". Dozwolone są: {', '.join(AI_KINDS)}.")
        if not content.strip():
            raise NoteError("Wynik modelu jest pusty, więc nie został zapisany.")
        with self.connect() as connection:
            try:
                cursor = connection.execute(
                    "INSERT INTO ai_results (note_id, kind, content, model, created_at) VALUES (?, ?, ?, ?, ?)",
                    (note_id, kind, content.strip(), model, now_text()),
                )
            except sqlite3.IntegrityError:
                # foreign key: there is no note with this number
                raise NoteError(f"Nie znaleziono notatki o numerze {note_id}, więc wyniku nie zapisano.")
            return int(cursor.lastrowid)

    def list_ai_results(self, note_id: int) -> list[AiResult]:
        with self.connect() as connection:
            rows = connection.execute(
                f"SELECT {AI_COLUMNS} FROM ai_results WHERE note_id = ? ORDER BY created_at DESC, id DESC",
                (note_id,),
            ).fetchall()
        return [AiResult(**dict(row)) for row in rows]