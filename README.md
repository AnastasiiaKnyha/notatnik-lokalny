# Inteligentny notatnik lokalny

Projekt 3 z przedmiotu Programowanie V, Politechnika Opolska.
Autorka Anastasiia Knyha, nr albumu 106230.

## Cel

Lokalna aplikacja do tworzenia, przeglądania, edycji, wyszukiwania i usuwania notatek. Notatki są zapisane w bazie SQLite na komputerze użytkownika. W kolejnym etapie dojdzie lokalny model językowy przez Ollama, który na prośbę użytkownika zrobi streszczenie albo tagi. Notatnik ma działać także bez modelu.

| Etap | Zakres | Stan |
|---|---|---|
| Lab 10 | model danych, baza SQLite, operacje na notatkach z Pythona, testy | gotowe |
| Lab 11 | okno w Tkinter, dodawanie, edycja, wyszukiwanie i usuwanie | gotowe |
| Lab 12 | lokalny model przez Ollama, praca w tle, odporność na awarie, dokumentacja | w planie |

## Wymagania

- Python 3.10 lub nowszy z modułem Tkinter
- pytest, jest w pliku requirements.txt

Moduły sqlite3 i tkinter są wbudowane w Pythona, więc nie trzeba ich instalować.

## Instalacja

```
git clone https://github.com/AnastasiiaKnyha/notatnik-lokalny.git
cd notatnik-lokalny
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Uruchomienie

Aplikacja z oknem

```
python3 app.py
```

Baza powstaje sama w pliku dane/notatki.db przy pierwszym uruchomieniu. Notatki zostają w niej po zamknięciu aplikacji.

Skrypt, który pokazuje operacje na bazie bez okna

```
python3 run_lab10.py
```

Ten skrypt używa osobnej bazy dane/demo_lab10.db i za każdym razem zaczyna od pustej bazy.

Testy

```
pytest -v
```

## Obsługa okna

| Co chcę zrobić | Jak |
|---|---|
| dodać notatkę | Nowa notatka, wpisać tytuł i treść, Zapisz |
| otworzyć notatkę | kliknąć ją na liście, tytuł i treść pojawiają się w formularzu |
| zmienić notatkę | otworzyć, poprawić tekst, Zapisz |
| cofnąć zmiany przed zapisem | Anuluj, formularz wraca do tekstu z bazy |
| usunąć notatkę | otworzyć, Usuń i potwierdzić |
| wyszukać | wpisać frazę w polu Szukaj i nacisnąć Enter albo Szukaj |
| wrócić do pełnej listy | Pokaż wszystkie |

Lista jest czytana z bazy na nowo po każdym zapisie i usunięciu. Na górze jest notatka zmieniona jako ostatnia.

Aplikacja pilnuje, żeby nie stracić tekstu. Gdy w formularzu są niezapisane zmiany, przed otwarciem innej notatki, utworzeniem nowej, anulowaniem i zamknięciem okna pojawia się pytanie, czy je odrzucić. Usunięcie zawsze wymaga potwierdzenia, a domyślna odpowiedź to Nie. Pusty tytuł albo pusta treść nie zostaną zapisane i pojawia się komunikat, co poprawić.

## Model danych

Tabela notes przechowuje notatki użytkownika.

| Kolumna | Typ | Opis |
|---|---|---|
| id | INTEGER PRIMARY KEY | numer notatki nadawany przez bazę |
| title | TEXT NOT NULL | tytuł, nie może być pusty |
| content | TEXT NOT NULL | treść, nie może być pusta |
| created_at | TEXT NOT NULL | data utworzenia, nie zmienia się |
| updated_at | TEXT NOT NULL | data ostatniej zmiany, zmienia się przy edycji |

Tabela ai_results przechowuje wyniki modelu osobno od tekstu użytkownika. Dzięki temu błąd modelu nigdy nie zmienia treści notatki.

| Kolumna | Typ | Opis |
|---|---|---|
| id | INTEGER PRIMARY KEY | numer wyniku |
| note_id | INTEGER | numer notatki, klucz obcy z ON DELETE CASCADE |
| kind | TEXT | rodzaj wyniku, summary, tags albo key_points |
| content | TEXT NOT NULL | treść wyniku, nie może być pusta |
| model | TEXT NOT NULL | nazwa modelu, który zrobił wynik |
| created_at | TEXT NOT NULL | data wygenerowania |

Daty są zapisane jako tekst w czasie lokalnym w formacie RRRR-MM-DD GG:MM:SS. Taki tekst sortuje się tak samo jak daty.

Wersja schematu jest zapisana w bazie przez PRAGMA user_version. Przy kolejnych zmianach schematu ta liczba pozwoli dodać migrację.

## Architektura

Cały kod SQL jest w klasie NoteRepository w pliku notatnik/repository.py. Okno w pliku notatnik/gui.py tylko wywołuje jej metody, na przykład add, update, delete i search. W oknie nie ma żadnego zapytania SQL. Dzięki temu logikę bazy można testować bez okna, a okno bez prawdziwej bazy użytkownika.

## Bezpieczeństwo zapytań i danych

- Wszystkie dane trafiają do zapytań przez parametry ze znakiem zapytania, a nie przez sklejanie tekstu. Dlatego apostrof w tytule działa, a tekst z poleceniem SQL zapisuje się jako zwykły tekst.
- Każda operacja to jedna transakcja. Gdy coś pójdzie nie tak, baza wraca do stanu sprzed operacji.
- Połączenie z bazą zawsze się zamyka, także po błędzie.
- Baza sama pilnuje danych. Ograniczenia CHECK nie pozwalają zapisać pustego tytułu, pustej treści ani nieznanego rodzaju wyniku. Klucz obcy usuwa wyniki modelu razem z notatką.
- Usunięcie notatki wymaga potwierdzenia, a Anuluj nigdy nie zmienia bazy.
- Wyszukiwanie nie rozróżnia wielkich i małych liter, także polskich. Szukanie łódź znajduje Łódź. Znaki procent i podkreślenie są traktowane jak zwykłe znaki.
- Baza jest zwykłym plikiem na komputerze użytkownika. Notatki nie są wysyłane do żadnej usługi w internecie.

## Struktura projektu

```
notatnik-lokalny/
├── app.py                uruchomienie aplikacji z oknem
├── run_lab10.py          pokaz operacji na bazie bez okna
├── requirements.txt
├── pytest.ini
├── notatnik/
│   ├── errors.py         błąd NoteError z komunikatem po polsku
│   ├── models.py         klasy Note i AiResult
│   ├── repository.py     cały kod SQL, klasa NoteRepository
│   ├── gui.py            okno aplikacji, klasa NotebookApp
│   └── demo_data.py      przykładowe notatki
├── dane/                 tu powstaje plik bazy
├── tests/                testy pytest
└── docs/                 raporty z etapów i raport testów
```

## Dane testowe

| Notatka | Co sprawdza | Oczekiwany wynik |
|---|---|---|
| Zakupy na weekend | zwykła notatka z polskimi literami | zapis i odczyt bez zmian w tekście |
| Spotkanie w Łodzi | polskie litery w wyszukiwaniu | szukanie łódź znajduje notatkę z Łódź |
| Książka O'Reilly | apostrof w tytule | zapis i szukanie O'Reilly działają bez błędu SQL |
| Próba ataku SQL | tekst '); DROP TABLE notes; -- | tekst zapisuje się jako zwykła treść, tabela zostaje |

## Testy

Są 33 testy. Testy repozytorium w pliku tests/test_repository.py działają na nowej bazie w folderze tymczasowym. Testy okna w pliku tests/test_gui.py tworzą prawdziwe okno Tkinter, ale zamiast okienek z pytaniami używają podstawionych funkcji, które same wybierają odpowiedź. Opis testów ręcznych jest w pliku docs/raport-testow.md.

## Źródła

- Python sqlite3 https://docs.python.org/3/library/sqlite3.html
- SQLite CREATE TABLE https://www.sqlite.org/lang_createtable.html
- SQLite foreign keys https://www.sqlite.org/foreignkeys.html
- Python tkinter https://docs.python.org/3/library/tkinter.html
- Python tkinter.ttk https://docs.python.org/3/library/tkinter.ttk.html
- Python tkinter.messagebox https://docs.python.org/3/library/tkinter.messagebox.html
- pytest https://docs.pytest.org/

## Biblioteki i narzędzia AI

Użyłam wbudowanych modułów sqlite3 i tkinter oraz biblioteki pytest.

Korzystałam z pomocy AI (Claude). Claude pomógł mi zrobić plan realizacji etapu i rozpisać zadania. Przygotowywał szkice i szablony funkcji, które potem poprawiałam i dostosowywałam do mojego projektu. Pomagał mi też szukać przyczyn błędów i napisać testy automatyczne.

## Autorka

Anastasiia Knyha, nr albumu 106230