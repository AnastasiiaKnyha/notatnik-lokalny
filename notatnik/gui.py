import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from notatnik.errors import NoteError
from notatnik.models import Note
from notatnik.repository import NoteRepository

DB_ERROR = (
    "Nie udało się wykonać operacji na bazie danych. "
    "Sprawdź, czy plik bazy nie jest otwarty w innym programie, i spróbuj jeszcze raz."
)


class NotebookApp:
    # the window only calls methods of the repository, there is no sql here

    def __init__(self, root: tk.Tk, repository: NoteRepository) -> None:
        self.root = root
        self.repository = repository
        # number of the open note, None means a new note that is not saved yet
        self.current_id: int | None = None
        # text that is saved in the database, used to find unsaved changes
        self.saved_title = ""
        self.saved_content = ""

        self.root.title("Notatnik lokalny")
        self.root.geometry("940x580")
        self.root.minsize(760, 460)
        # closing the window also checks for unsaved changes
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.build_search()
        self.build_list()
        self.build_form()
        self.status = ttk.Label(self.root, text="", anchor="w", padding=(10, 0, 10, 8))
        self.status.grid(row=2, column=0, columnspan=2, sticky="ew")

        self.root.columnconfigure(0, weight=1, minsize=390)
        self.root.columnconfigure(1, weight=2)
        self.root.rowconfigure(1, weight=1)

        self.clear_form()
        self.refresh_list()

    # building the window

    def build_search(self) -> None:
        frame = ttk.Frame(self.root, padding=(10, 10, 10, 0))
        frame.grid(row=0, column=0, columnspan=2, sticky="ew")
        ttk.Label(frame, text="Szukaj w tytule i treści").pack(side="left")
        self.search_entry = ttk.Entry(frame, width=40)
        self.search_entry.pack(side="left", padx=8)
        # enter in the search field works like the button
        self.search_entry.bind("<Return>", lambda event: self.search())
        ttk.Button(frame, text="Szukaj", command=self.search).pack(side="left")
        ttk.Button(frame, text="Pokaż wszystkie", command=self.show_all).pack(side="left", padx=(8, 0))

    def build_list(self) -> None:
        frame = ttk.Frame(self.root, padding=10)
        frame.grid(row=1, column=0, sticky="nsew")
        self.tree = ttk.Treeview(frame, columns=("title", "updated"), show="headings", selectmode="browse")
        self.tree.heading("title", text="Tytuł")
        self.tree.heading("updated", text="Zmieniono")
        self.tree.column("title", width=170, minwidth=100)
        self.tree.column("updated", width=160, minwidth=160, stretch=False)
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        ttk.Button(frame, text="Nowa notatka", command=self.new_note).grid(row=1, column=0, sticky="w", pady=(8, 0))
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

    def build_form(self) -> None:
        frame = ttk.LabelFrame(self.root, text="Notatka", padding=10)
        frame.grid(row=1, column=1, sticky="nsew", padx=(0, 10), pady=10)
        ttk.Label(frame, text="Tytuł").grid(row=0, column=0, sticky="w")
        self.title_entry = ttk.Entry(frame)
        self.title_entry.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        ttk.Label(frame, text="Treść").grid(row=2, column=0, sticky="w")
        self.content_text = tk.Text(frame, wrap="word", height=12, undo=True)
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.content_text.yview)
        self.content_text.configure(yscrollcommand=scrollbar.set)
        self.content_text.grid(row=3, column=0, sticky="nsew")
        scrollbar.grid(row=3, column=1, sticky="ns")
        self.dates_label = ttk.Label(frame, text="")
        self.dates_label.grid(row=4, column=0, columnspan=2, sticky="w", pady=(6, 0))
        buttons = ttk.Frame(frame)
        buttons.grid(row=5, column=0, columnspan=2, sticky="e", pady=(8, 0))
        ttk.Button(buttons, text="Zapisz", command=self.save).pack(side="left")
        ttk.Button(buttons, text="Anuluj", command=self.cancel).pack(side="left", padx=8)
        self.delete_button = ttk.Button(buttons, text="Usuń", command=self.delete)
        self.delete_button.pack(side="left")
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(3, weight=1)

    # form

    def form_values(self) -> tuple[str, str]:
        # end-1c skips the new line that the Text widget always adds at the end
        return self.title_entry.get(), self.content_text.get("1.0", "end-1c")

    def fill_form(self, title: str, content: str) -> None:
        self.title_entry.delete(0, "end")
        self.title_entry.insert(0, title)
        self.content_text.delete("1.0", "end")
        self.content_text.insert("1.0", content)
        self.content_text.edit_reset()

    def show_note(self, note: Note) -> None:
        self.current_id = note.id
        self.saved_title = note.title
        self.saved_content = note.content
        self.fill_form(note.title, note.content)
        self.dates_label.config(text=f"Utworzono {note.created_at}     Zmieniono {note.updated_at}")
        self.delete_button.state(["!disabled"])

    def clear_form(self) -> None:
        self.current_id = None
        self.saved_title = ""
        self.saved_content = ""
        self.fill_form("", "")
        self.dates_label.config(text="Nowa notatka, jeszcze nie zapisana")
        self.delete_button.state(["disabled"])
        self.tree.selection_remove(self.tree.selection())

    def has_changes(self) -> bool:
        title, content = self.form_values()
        if self.current_id is None:
            return bool(title.strip() or content.strip())
        return title != self.saved_title or content != self.saved_content

    def confirm_discard(self) -> bool:
        # true means that we can leave the form, nothing important is lost
        if not self.has_changes():
            return True
        return messagebox.askyesno(
            "Niezapisane zmiany",
            "Masz niezapisane zmiany w notatce. Czy chcesz je odrzucić?",
            icon="warning",
            default="no",
        )

    def focus_empty_field(self) -> None:
        title, content = self.form_values()
        if not title.strip():
            self.title_entry.focus_set()
        elif not content.strip():
            self.content_text.focus_set()

    # list

    def refresh_list(self) -> None:
        # the list is read again from the database after every change
        phrase = self.search_entry.get()
        try:
            notes = self.repository.search(phrase)
        except sqlite3.Error:
            messagebox.showerror("Błąd bazy danych", DB_ERROR)
            return
        self.tree.delete(*self.tree.get_children())
        for note in notes:
            self.tree.insert("", "end", iid=str(note.id), values=(note.title, note.updated_at))
        self.select_current()
        self.show_count(len(notes), phrase)

    def select_current(self) -> None:
        if self.current_id is not None and self.tree.exists(str(self.current_id)):
            self.tree.selection_set(str(self.current_id))
            self.tree.see(str(self.current_id))
        else:
            self.tree.selection_remove(self.tree.selection())

    def show_count(self, count: int, phrase: str) -> None:
        if phrase.strip():
            self.status.config(text=f"Wyszukiwanie \"{phrase.strip()}\", znalezione notatki {count}")
        elif count == 0:
            self.status.config(text="Brak notatek. Kliknij Nowa notatka, żeby dodać pierwszą.")
        else:
            self.status.config(text=f"Notatki w bazie {count}")

    def on_select(self, event: object = None) -> None:
        selected = self.tree.selection()
        if not selected:
            return
        note_id = int(selected[0])
        if note_id == self.current_id:
            return
        if not self.confirm_discard():
            # go back to the note that is still open in the form
            self.select_current()
            return
        self.open_note(note_id)

    def open_note(self, note_id: int) -> None:
        try:
            note = self.repository.get(note_id)
        except NoteError as error:
            messagebox.showerror("Brak notatki", str(error))
            self.refresh_list()
            return
        except sqlite3.Error:
            messagebox.showerror("Błąd bazy danych", DB_ERROR)
            return
        self.show_note(note)
        self.status.config(text=f"Otwarto notatkę \"{note.title}\"")

    # buttons

    def new_note(self) -> None:
        if not self.confirm_discard():
            return
        self.clear_form()
        self.title_entry.focus_set()
        self.status.config(text="Wpisz tytuł i treść, a potem kliknij Zapisz")

    def save(self) -> None:
        if self.current_id is not None and not self.has_changes():
            # nothing changed, so the date of change also stays the same
            self.status.config(text="Brak zmian do zapisania")
            return
        title, content = self.form_values()
        try:
            if self.current_id is None:
                note = self.repository.get(self.repository.add(title, content))
            else:
                note = self.repository.update(self.current_id, title, content)
        except NoteError as error:
            messagebox.showwarning("Nie zapisano notatki", str(error))
            self.focus_empty_field()
            return
        except sqlite3.Error:
            messagebox.showerror("Błąd bazy danych", DB_ERROR)
            return
        self.show_note(note)
        self.refresh_list()
        self.status.config(text=f"Zapisano notatkę \"{note.title}\"")

    def cancel(self) -> None:
        # cancel never changes the database, it only brings back the saved text
        if not self.has_changes():
            self.status.config(text="Brak zmian do anulowania")
            return
        if not self.confirm_discard():
            return
        if self.current_id is None:
            self.clear_form()
        else:
            self.fill_form(self.saved_title, self.saved_content)
        self.status.config(text="Zmiany zostały odrzucone")

    def delete(self) -> None:
        if self.current_id is None:
            messagebox.showinfo("Usuwanie notatki", "Najpierw wybierz notatkę z listy.")
            return
        title = self.saved_title
        question = f"Czy na pewno usunąć notatkę \"{title}\"?\nTej operacji nie można cofnąć."
        if not messagebox.askyesno("Usuwanie notatki", question, icon="warning", default="no"):
            self.status.config(text="Usuwanie anulowane, notatka została w bazie")
            return
        try:
            deleted = self.repository.delete(self.current_id)
        except sqlite3.Error:
            messagebox.showerror("Błąd bazy danych", DB_ERROR)
            return
        self.clear_form()
        self.refresh_list()
        if deleted:
            self.status.config(text=f"Usunięto notatkę \"{title}\"")
        else:
            self.status.config(text="Ta notatka była już usunięta")

    def search(self) -> None:
        # search only changes the list, the open note stays in the form
        self.refresh_list()

    def show_all(self) -> None:
        self.search_entry.delete(0, "end")
        self.refresh_list()

    def close(self) -> None:
        if self.confirm_discard():
            self.root.destroy()