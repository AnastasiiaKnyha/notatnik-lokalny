import sqlite3

import pytest

from notatnik import repository as repository_module
from notatnik.errors import NoteError
from notatnik.repository import SCHEMA_VERSION, NoteRepository


@pytest.fixture
def repo(tmp_path):
    # every test gets its own new database in a temporary folder
    repository = NoteRepository(tmp_path / "dane" / "test.db")
    repository.initialize()
    return repository


def test_database_is_created_automatically(tmp_path):
    path = tmp_path / "nowy_folder" / "notatki.db"
    NoteRepository(path).initialize()
    assert path.exists()


def test_initialize_twice_keeps_data(repo):
    note_id = repo.add("Tytuł", "Treść")
    repo.initialize()
    assert repo.get(note_id).title == "Tytuł"
    assert repo.schema_version() == SCHEMA_VERSION


def test_add_and_get(repo):
    note_id = repo.add("  Zakupy  ", "Mleko i chleb")
    note = repo.get(note_id)
    assert note.title == "Zakupy"
    assert note.content == "Mleko i chleb"
    assert note.created_at == note.updated_at


def test_polish_letters_and_apostrophe(repo):
    note_id = repo.add("Książka O'Reilly", "Zażółć gęślą jaźń, Łódź")
    note = repo.get(note_id)
    assert note.title == "Książka O'Reilly"
    assert note.content == "Zażółć gęślą jaźń, Łódź"


def test_sql_in_text_is_saved_as_text(repo):
    note_id = repo.add("Próba", "'); DROP TABLE notes; --")
    assert repo.get(note_id).content == "'); DROP TABLE notes; --"
    assert len(repo.list_all()) == 1


def test_empty_title_or_content_is_refused(repo):
    with pytest.raises(NoteError, match="Tytuł nie może być pusty"):
        repo.add("   ", "Treść")
    with pytest.raises(NoteError, match="Treść nie może być pusta"):
        repo.add("Tytuł", "")
    assert repo.list_all() == []


def test_database_check_blocks_empty_title(repo):
    # second protection, even sql written by hand can not save an empty title
    with pytest.raises(sqlite3.IntegrityError):
        with repo.connect() as connection:
            connection.execute(
                "INSERT INTO notes (title, content, created_at, updated_at) VALUES (?, ?, ?, ?)",
                ("  ", "Treść", "2026-01-01 10:00:00", "2026-01-01 10:00:00"),
            )


def test_update_changes_only_updated_at(repo, monkeypatch):
    monkeypatch.setattr(repository_module, "now_text", lambda: "2026-12-01 10:00:00")
    note_id = repo.add("Tytuł", "Stara treść")
    monkeypatch.setattr(repository_module, "now_text", lambda: "2026-12-02 12:30:00")
    note = repo.update(note_id, "Nowy tytuł", "Nowa treść")
    assert note.title == "Nowy tytuł"
    assert note.created_at == "2026-12-01 10:00:00"
    assert note.updated_at == "2026-12-02 12:30:00"


def test_update_missing_note(repo):
    with pytest.raises(NoteError, match="Nie znaleziono notatki"):
        repo.update(999, "Tytuł", "Treść")


def test_get_missing_note(repo):
    with pytest.raises(NoteError, match="Nie znaleziono notatki"):
        repo.get(999)


def test_delete(repo):
    note_id = repo.add("Tytuł", "Treść")
    assert repo.delete(note_id) is True
    assert repo.delete(note_id) is False
    assert repo.list_all() == []


def test_list_newest_change_first(repo, monkeypatch):
    monkeypatch.setattr(repository_module, "now_text", lambda: "2026-12-01 10:00:00")
    first = repo.add("Pierwsza", "a")
    second = repo.add("Druga", "b")
    monkeypatch.setattr(repository_module, "now_text", lambda: "2026-12-05 10:00:00")
    repo.update(first, "Pierwsza", "zmieniona")
    assert [note.id for note in repo.list_all()] == [first, second]


def test_search_in_title_and_content(repo):
    repo.add("Spotkanie", "Dworzec Łódź Kaliska")
    repo.add("Zakupy", "Mleko")
    assert [note.title for note in repo.search("łódź")] == ["Spotkanie"]
    assert [note.title for note in repo.search("ZAKUPY")] == ["Zakupy"]
    assert repo.search("nie ma takiego") == []


def test_search_with_special_signs(repo):
    repo.add("Rabat", "Zniżka 50% na książki")
    repo.add("Inna", "Zniżka 50 zł")
    repo.add("Cytat", "O'Reilly")
    assert [note.title for note in repo.search("50%")] == ["Rabat"]
    assert [note.title for note in repo.search("O'Reilly")] == ["Cytat"]


def test_transaction_rollback(repo):
    # an error inside one transaction undoes everything done in it
    with pytest.raises(RuntimeError):
        with repo.connect() as connection:
            connection.execute(
                "INSERT INTO notes (title, content, created_at, updated_at) VALUES (?, ?, ?, ?)",
                ("Tytuł", "Treść", "2026-01-01 10:00:00", "2026-01-01 10:00:00"),
            )
            raise RuntimeError("problem in the middle")
    assert repo.list_all() == []


def test_ai_result_is_saved_with_model_and_date(repo):
    note_id = repo.add("Tytuł", "Treść")
    repo.save_ai_result(note_id, "summary", "  Krótkie streszczenie  ", "llama3.2")
    results = repo.list_ai_results(note_id)
    assert len(results) == 1
    assert results[0].content == "Krótkie streszczenie"
    assert results[0].model == "llama3.2"
    assert results[0].created_at != ""


def test_ai_result_wrong_kind_or_empty(repo):
    note_id = repo.add("Tytuł", "Treść")
    with pytest.raises(NoteError, match="Nieznany rodzaj"):
        repo.save_ai_result(note_id, "wiersz", "tekst", "llama3.2")
    with pytest.raises(NoteError, match="pusty"):
        repo.save_ai_result(note_id, "tags", "   ", "llama3.2")


def test_ai_result_for_missing_note(repo):
    with pytest.raises(NoteError, match="Nie znaleziono notatki"):
        repo.save_ai_result(999, "tags", "a, b", "llama3.2")


def test_delete_note_removes_ai_results(repo):
    note_id = repo.add("Tytuł", "Treść")
    repo.save_ai_result(note_id, "tags", "a, b", "llama3.2")
    repo.delete(note_id)
    with repo.connect() as connection:
        count = connection.execute("SELECT COUNT(*) FROM ai_results").fetchone()[0]
    assert count == 0


def test_data_stays_after_new_repository_object(tmp_path):
    # like a restart of the app, a new object reads the same file
    path = tmp_path / "notatki.db"
    first = NoteRepository(path)
    first.initialize()
    note_id = first.add("Tytuł", "Treść")
    second = NoteRepository(path)
    second.initialize()
    assert second.get(note_id).content == "Treść"