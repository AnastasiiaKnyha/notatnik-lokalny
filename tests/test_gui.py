import tkinter as tk

import pytest

from notatnik import gui as gui_module
from notatnik.gui import NotebookApp
from notatnik.repository import NoteRepository


@pytest.fixture
def root():
    try:
        window = tk.Tk()
    except tk.TclError:
        pytest.skip("tkinter has no display here")
    window.withdraw()
    yield window
    # the window may be already closed by the test
    try:
        window.destroy()
    except tk.TclError:
        pass


@pytest.fixture
def repo(tmp_path):
    repository = NoteRepository(tmp_path / "notatki.db")
    repository.initialize()
    return repository


@pytest.fixture
def dialogs(monkeypatch):
    # windows with questions are replaced, the test chooses the answer and keeps the messages
    shown = {"answer": True, "messages": []}

    def ask(title, message, **options):
        shown["messages"].append(message)
        return shown["answer"]

    def show(title, message, **options):
        shown["messages"].append(message)

    monkeypatch.setattr(gui_module.messagebox, "askyesno", ask)
    monkeypatch.setattr(gui_module.messagebox, "showwarning", show)
    monkeypatch.setattr(gui_module.messagebox, "showerror", show)
    monkeypatch.setattr(gui_module.messagebox, "showinfo", show)
    return shown


def type_note(app, title, content):
    app.title_entry.delete(0, "end")
    app.title_entry.insert(0, title)
    app.content_text.delete("1.0", "end")
    app.content_text.insert("1.0", content)


def list_titles(app):
    return [app.tree.item(item, "values")[0] for item in app.tree.get_children()]


def click_on_list(app, note_id):
    app.tree.selection_set(str(note_id))
    app.on_select()


def test_add_note_from_form(root, repo, dialogs):
    app = NotebookApp(root, repo)
    type_note(app, "Książka O'Reilly", "Zażółć gęślą jaźń")
    app.save()
    notes = repo.list_all()
    assert [note.title for note in notes] == ["Książka O'Reilly"]
    assert notes[0].content == "Zażółć gęślą jaźń"
    assert list_titles(app) == ["Książka O'Reilly"]
    assert app.current_id == notes[0].id
    assert app.tree.selection() == (str(notes[0].id),)


def test_empty_title_is_blocked(root, repo, dialogs):
    app = NotebookApp(root, repo)
    type_note(app, "   ", "Treść")
    app.save()
    assert repo.list_all() == []
    assert "Tytuł nie może być pusty" in dialogs["messages"][0]


def test_empty_content_is_blocked(root, repo, dialogs):
    app = NotebookApp(root, repo)
    type_note(app, "Tytuł", "")
    app.save()
    assert repo.list_all() == []
    assert "Treść nie może być pusta" in dialogs["messages"][0]


def test_open_note_from_list(root, repo, dialogs):
    first = repo.add("Pierwsza", "Treść pierwszej")
    repo.add("Druga", "Treść drugiej")
    app = NotebookApp(root, repo)
    click_on_list(app, first)
    assert app.current_id == first
    assert app.form_values() == ("Pierwsza", "Treść pierwszej")


def test_edit_refreshes_list(root, repo, dialogs):
    note_id = repo.add("Stary tytuł", "Treść")
    app = NotebookApp(root, repo)
    click_on_list(app, note_id)
    type_note(app, "Nowy tytuł", "Nowa treść")
    app.save()
    assert repo.get(note_id).title == "Nowy tytuł"
    assert list_titles(app) == ["Nowy tytuł"]


def test_save_without_changes_keeps_date(root, repo, dialogs):
    note_id = repo.add("Tytuł", "Treść")
    before = repo.get(note_id).updated_at
    app = NotebookApp(root, repo)
    click_on_list(app, note_id)
    app.save()
    assert repo.get(note_id).updated_at == before
    assert app.status.cget("text") == "Brak zmian do zapisania"


def test_cancel_brings_back_saved_text(root, repo, dialogs):
    note_id = repo.add("Tytuł", "Zapisana treść")
    app = NotebookApp(root, repo)
    click_on_list(app, note_id)
    type_note(app, "Zmieniony", "Niezapisana treść")
    dialogs["answer"] = True
    app.cancel()
    assert app.form_values() == ("Tytuł", "Zapisana treść")
    assert repo.get(note_id).content == "Zapisana treść"


def test_unsaved_changes_stop_opening_other_note(root, repo, dialogs):
    first = repo.add("Pierwsza", "a")
    second = repo.add("Druga", "b")
    app = NotebookApp(root, repo)
    click_on_list(app, first)
    type_note(app, "Pierwsza", "a i ważna zmiana")
    dialogs["answer"] = False
    click_on_list(app, second)
    assert app.current_id == first
    assert app.form_values() == ("Pierwsza", "a i ważna zmiana")
    assert app.tree.selection() == (str(first),)


def test_delete_cancelled_keeps_note(root, repo, dialogs):
    note_id = repo.add("Tytuł", "Treść")
    app = NotebookApp(root, repo)
    click_on_list(app, note_id)
    dialogs["answer"] = False
    app.delete()
    assert repo.get(note_id).title == "Tytuł"
    assert list_titles(app) == ["Tytuł"]


def test_delete_confirmed_removes_note(root, repo, dialogs):
    note_id = repo.add("Tytuł", "Treść")
    app = NotebookApp(root, repo)
    click_on_list(app, note_id)
    dialogs["answer"] = True
    app.delete()
    assert repo.list_all() == []
    assert list_titles(app) == []
    assert app.current_id is None
    assert app.form_values() == ("", "")
    assert "Tytuł" in dialogs["messages"][0]


def test_search_with_polish_letters_and_apostrophe(root, repo, dialogs):
    repo.add("Spotkanie w Łodzi", "Dworzec Łódź Kaliska")
    repo.add("Książka O'Reilly", "SQLite")
    repo.add("Zakupy", "Mleko")
    app = NotebookApp(root, repo)
    app.search_entry.insert(0, "łódź")
    app.search()
    assert list_titles(app) == ["Spotkanie w Łodzi"]
    app.search_entry.delete(0, "end")
    app.search_entry.insert(0, "O'Reilly")
    app.search()
    assert list_titles(app) == ["Książka O'Reilly"]
    app.show_all()
    assert len(list_titles(app)) == 3


def test_restart_keeps_notes(root, repo, dialogs):
    app = NotebookApp(root, repo)
    type_note(app, "Po restarcie", "Ta notatka musi zostać")
    app.save()
    # a new window and a new repository object read the same database file
    second_root = tk.Tk()
    second_root.withdraw()
    second_app = NotebookApp(second_root, NoteRepository(repo.db_path))
    assert list_titles(second_app) == ["Po restarcie"]
    second_root.destroy()


def test_close_with_unsaved_changes_asks(root, repo, dialogs):
    app = NotebookApp(root, repo)
    type_note(app, "Nowa", "Nie zapisana")
    dialogs["answer"] = False
    app.close()
    assert root.winfo_exists()
    dialogs["answer"] = True
    app.close()
    with pytest.raises(tk.TclError):
        root.winfo_exists()