# Inteligentny notatnik lokalny

Projekt 3 z przedmiotu Programowanie V, Politechnika Opolska.
Autorka Anastasiia Knyha, nr albumu 106230.

## Cel

Lokalna aplikacja do tworzenia, przeglądania, edycji, wyszukiwania i usuwania notatek. Notatki są zapisane w bazie SQLite na komputerze użytkownika. W kolejnych etapach dojdzie okno w Tkinter i lokalny model językowy przez Ollama, który na prośbę użytkownika zrobi streszczenie albo tagi. Notatnik ma działać także bez modelu.

| Etap | Zakres | Stan |
|---|---|---|
| Lab 10 | model danych, baza SQLite, operacje na notatkach z Pythona, testy | gotowe |
| Lab 11 | okno w Tkinter, dodawanie, edycja, wyszukiwanie i usuwanie | w planie |
| Lab 12 | lokalny model przez Ollama, praca w tle, odporność na awarie, dokumentacja | w planie |

## Wymagania

- Python 3.10 lub nowszy
- pytest, jest w pliku requirements.txt

Moduł sqlite3 jest wbudowany w Pythona, więc nie trzeba go instalować.

## Instalacja

```
git clone https://github.com/AnastasiiaKnyha/notatnik-lokalny.git
cd notatnik-lokalny
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Uruchomienie

Skrypt, który tworzy bazę i pokazuje wszystkie operacje na notatkach

```
python3 run_lab10.py
```

Baza powstaje sama w pliku dane/demo_lab10.db. Skrypt za każdym razem zaczyna od pustej bazy, więc wynik jest powtarzalny.

Testy

```
pytest -v
```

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

## Bezpieczeństwo zapytań i danych

- Wszystkie dane trafiają do zapytań przez parametry ze znakiem zapytania, a nie przez sklejanie tekstu. Dlatego apostrof w tytule działa, a tekst z poleceniem SQL zapisuje się jako zwykły tekst.
- Każda operacja to jedna transakcja. Gdy coś pójdzie nie tak, baza wraca do stanu sprzed operacji.
- Połączenie z bazą zawsze się zamyka, także po błędzie.
- Baza sama pilnuje danych. Ograniczenia CHECK nie pozwalają zapisać pustego tytułu, pustej treści ani nieznanego rodzaju wyniku. Klucz obcy usuwa wyniki modelu razem z notatką.
- Wyszukiwanie nie rozróżnia wielkich i małych liter, także polskich. Szukanie łódź znajduje Łódź. Znaki procent i podkreślenie są traktowane jak zwykłe znaki.
- Baza jest zwykłym plikiem na komputerze użytkownika. Notatki nie są wysyłane do żadnej usługi w internecie.

## Struktura projektu

```
notatnik-lokalny/
├── run_lab10.py          pokaz operacji na bazie
├── requirements.txt
├── pytest.ini
├── notatnik/
│   ├── errors.py         błąd NoteError z komunikatem po polsku
│   ├── models.py         klasy Note i AiResult
│   ├── repository.py     cały kod SQL, klasa NoteRepository
│   └── demo_data.py      przykładowe notatki
├── dane/                 tu powstaje plik bazy
├── tests/                testy pytest
└── docs/                 raporty z etapów
```

## Dane testowe

| Notatka | Co sprawdza | Oczekiwany wynik |
|---|---|---|
| Zakupy na weekend | zwykła notatka z polskimi literami | zapis i odczyt bez zmian w tekście |
| Spotkanie w Łodzi | polskie litery w wyszukiwaniu | szukanie łódź znajduje notatkę z Łódź |
| Książka O'Reilly | apostrof w tytule | zapis i szukanie O'Reilly działają bez błędu SQL |
| Próba ataku SQL | tekst '); DROP TABLE notes; -- | tekst zapisuje się jako zwykła treść, tabela zostaje |

## Testy

Jest 20 testów. Każdy test dostaje własną, nową bazę w folderze tymczasowym. Testy sprawdzają automatyczne tworzenie bazy, dodawanie, odczyt, edycję i usuwanie, daty utworzenia i zmiany, polskie litery i apostrof, tekst z poleceniem SQL, puste pola, ograniczenia w bazie, wycofanie transakcji, wyszukiwanie, zapis wyników modelu i ich usuwanie razem z notatką oraz to, że dane zostają po ponownym otwarciu bazy.

## Źródła

- Python sqlite3 https://docs.python.org/3/library/sqlite3.html
- SQLite CREATE TABLE https://www.sqlite.org/lang_createtable.html
- SQLite foreign keys https://www.sqlite.org/foreignkeys.html
- pytest https://docs.pytest.org/

## Biblioteki i narzędzia AI

Użyłam wbudowanego modułu sqlite3 i biblioteki pytest.

Korzystałam z pomocy AI (Claude). Claude pomógł mi zrobić plan realizacji etapu i rozpisać zadania. Przygotowywał szkice i szablony funkcji, które potem poprawiałam i dostosowywałam do mojego projektu. Pomagał mi też szukać przyczyn błędów i napisać testy automatyczne.

## Autorka

Anastasiia Knyha, nr albumu 106230