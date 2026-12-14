import time
from pathlib import Path

from notatnik.demo_data import DEMO_NOTES
from notatnik.errors import NoteError
from notatnik.repository import NoteRepository

DB_PATH = Path("dane/demo_lab10.db")


def show(title: str, notes: list) -> None:
    print(title)
    for note in notes:
        print(f"  [{note.id}] {note.title} | zmieniono {note.updated_at}")
    print()


def main() -> None:
    # start from an empty database, so the result is the same every time
    if DB_PATH.exists():
        DB_PATH.unlink()

    repository = NoteRepository(DB_PATH)
    repository.initialize()
    print(f"Utworzono bazę {DB_PATH}, wersja schematu {repository.schema_version()}")
    print()

    # create
    ids = []
    for title, content in DEMO_NOTES:
        ids.append(repository.add(title, content))
    show("Lista po dodaniu notatek", repository.list_all())

    # read
    note = repository.get(ids[1])
    print(f"Szczegóły notatki {note.id}")
    print(f"  tytuł {note.title}")
    print(f"  treść {note.content}")
    print(f"  utworzono {note.created_at}, zmieniono {note.updated_at}")
    print()

    # update, the pause shows that only the date of change moves
    time.sleep(1)
    updated = repository.update(note.id, note.title, note.content + " Zabrać laptop.")
    print(f"Po edycji notatki {updated.id}")
    print(f"  treść {updated.content}")
    print(f"  utworzono {updated.created_at}, zmieniono {updated.updated_at}")
    print()

    # search, small letters also find Łódź, the apostrophe is normal text
    show("Wyszukiwanie \"łódź\"", repository.search("łódź"))
    show("Wyszukiwanie \"O'Reilly\"", repository.search("O'Reilly"))

    # a result from the model is kept in its own table, here written by hand
    repository.save_ai_result(ids[0], "tags", "zakupy, dom, kot", "reczny-test")
    print(f"Wyniki AI dla notatki {ids[0]}: {len(repository.list_ai_results(ids[0]))}")

    # delete, the result from the model is removed together with the note
    repository.delete(ids[0])
    print(f"Po usunięciu notatki {ids[0]} wyniki AI: {len(repository.list_ai_results(ids[0]))}")
    show("Lista po usunięciu", repository.list_all())

    # the text with sql inside is saved as normal text and the table still exists
    attack = repository.get(ids[3])
    print(f"Notatka z próbą ataku SQL zapisana jako tekst: {attack.content}")
    print()

    # wrong data is refused with a clear message
    try:
        repository.add("   ", "treść")
    except NoteError as error:
        print(f"Błąd: {error}")


if __name__ == "__main__":
    main()