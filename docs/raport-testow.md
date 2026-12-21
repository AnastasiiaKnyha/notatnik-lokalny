# Raport testów

## Testy automatyczne

| Plik | Liczba testów | Co sprawdza |
|---|---|---|
| tests/test_repository.py | 20 | baza, operacje na notatkach, daty, ograniczenia, transakcje, wyszukiwanie, wyniki modelu |
| tests/test_gui.py | 13 | dodawanie, edycja, usuwanie i wyszukiwanie z okna, puste pola, niezapisane zmiany, restart |

Uruchomienie

```
pytest -v
```

## Minimalna macierz testów

| Przypadek | Oczekiwany rezultat | Dowód | Stan |
|---|---|---|---|
| restart aplikacji | notatki zostają w bazie | test_restart_keeps_notes, test_data_stays_after_new_repository_object, test ręczny 9 | zrobione |
| apostrof i polskie znaki | zapis i wyszukiwanie działają bez błędu SQL | test_add_note_from_form, test_search_with_polish_letters_and_apostrophe, test ręczny 2 i 6 | zrobione |
| pusta notatka | zapis jest zablokowany z czytelnym komunikatem | test_empty_title_is_blocked, test_empty_content_is_blocked, test ręczny 3 | zrobione |
| brak serwera Ollama | notatnik działa, funkcja AI kończy się komunikatem | Lab 12 | w planie |
| brak wskazanego modelu | komunikat podaje nazwę modelu | Lab 12 | w planie |
| długa odpowiedź albo timeout | okno nie zamarza | Lab 12 | w planie |
| niepoprawny wynik tagów | wynik można poprawić przed zapisem | Lab 12 | w planie |

## Testy ręczne okna

| Nr | Co robię | Oczekiwany wynik |
|---|---|---|
| 1 | uruchamiam python3 app.py pierwszy raz | powstaje plik dane/notatki.db, lista jest pusta, na dole jest podpowiedź |
| 2 | dodaję notatkę Książka O'Reilly z treścią Zażółć gęślą jaźń | notatka jest na liście i jest zaznaczona, w formularzu są daty |
| 3 | klikam Zapisz z pustym tytułem | okienko z komunikatem, że tytuł nie może być pusty, nic się nie zapisuje |
| 4 | zmieniam treść notatki i klikam Zapisz | lista się odświeża, notatka jest na górze, zmienia się tylko data zmiany |
| 5 | zmieniam treść i klikam inną notatkę, potem Nie | zostaje otwarta ta sama notatka z moim tekstem |
| 6 | szukam łódź, potem O'Reilly, potem Pokaż wszystkie | lista pokazuje tylko pasujące notatki, potem wszystkie |
| 7 | klikam Usuń i wybieram Nie | notatka zostaje |
| 8 | klikam Usuń i wybieram Tak | notatka znika z listy, formularz jest pusty |
| 9 | zamykam okno i uruchamiam aplikację jeszcze raz | wszystkie zapisane notatki są na liście |
| 10 | wpisuję tekst i zamykam okno, potem Nie | okno zostaje otwarte, tekst nie znika |