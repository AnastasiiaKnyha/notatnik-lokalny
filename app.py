import sqlite3
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from notatnik.gui import NotebookApp
from notatnik.repository import NoteRepository

# the database is next to this file, so the app works from any folder
DB_PATH = Path(__file__).parent / "dane" / "notatki.db"


def main() -> None:
    root = tk.Tk()
    repository = NoteRepository(DB_PATH)
    try:
        repository.initialize()
    except (sqlite3.Error, OSError):
        messagebox.showerror(
            "Błąd bazy danych",
            f"Nie udało się otworzyć bazy {DB_PATH}. Sprawdź, czy masz prawo zapisu w tym folderze.",
        )
        root.destroy()
        return
    NotebookApp(root, repository)
    root.mainloop()


if __name__ == "__main__":
    main()