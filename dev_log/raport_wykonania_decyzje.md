# decodagents v2 - decyzje (tabela)

> Tabela decyzji faz otwartych; wiersze dopisujemy po każdym kroku. Zamknięta faza przechodzi do `dev_log/raport_wykonania_decyzje_fazy_<litera>.md`. Wpisy kroków i stan: `dev_log/raport_wykonania.md`.
> Archiwum: `raport_wykonania_decyzje_fazy_A-C.md` (kroki 1-14), `raport_wykonania_decyzje_fazy_D.md` (15-18), `raport_wykonania_decyzje_fazy_E.md` (19-26).

| Krok | Decyzja | Warianty odrzucone | Kto (zgoda / tryb mieszany) |
|---|---|---|---|
| 27 | Linia `źródła z notatek: <sekcja>, <sekcja>` w szablonach przebiegów (przed pierwszą sekcją, poza promptem), czytana przez `Template.read_sources()`; brak linii albo pusta lista to `FormatError`; domyślnie Cel, Czynności, Błędy i wyjątki, Systemy i dostępy; komentarze `dev:` i notki `STAŁA NAZWA` w `notatka.md` oraz README dostosowane (FlowWriter nie ma stałych nazw sekcji notatki) | stała `SOURCE_SECTIONS_LST` w `FlowWriter` (1B); komentarz w szablonie sekcji | zgoda (użytkownik, 1A) |
| 27 | Brak limitu rozmiaru wejścia przebiegu; granice ocenimy po realnych przebiegach (kroki 29/31) | limit znaków i przycinanie wycinków | zgoda (użytkownik, 2A) |
| 27 | Błąd jednego przebiegu: wyjątek (model, szablon, wiedza, zapis) daje wpis w logu i w `problems_lst` i brak pliku, drugi przebieg idzie dalej; usterki formy, które zostały po poprawkach, zapisują się razem z przebiegiem (log i `problems_lst`); `IndexWriter` linkuje tylko istniejące pliki | plik zastępczy z informacją o błędzie | zgoda (użytkownik, 3A) |
| 27 | Tabela decyzji podzielona: `raport_wykonania_decyzje.md` (fazy otwarte) i `raport_wykonania_decyzje_fazy_<litera>.md` (archiwa A-C, D, E) - jeden plik (60 KB) nie mieścił się w limicie odczytu przy kopiowaniu do projektu claude.ai; zasada w `AGENTS.md`, punkt 7 | jeden plik z całą tabelą; kopia ręczna | zgoda (użytkownik, 4A) |
| 27 | Brak plików z notatkami obsługuje `FlowWriter.run()` (wczesne wyjście z wpisem w logu), bez gałęzi warunkowej w grafie; przy robocie bez plików do notatek graf kończy się wcześniej, na `planner` (pusta lista `Send`), więc węzeł `flows` nie rusza | gałąź warunkowa w grafie | zgoda (użytkownik, ustalenia bez pytania) |
| 27 | `FlowWriter(context, project_map, plan, notes_lst)` (plan: `(context, plan, notes)`): nazwa robota do nagłówka, kolejność czytania ze skanera i punkty wejścia są w mapie; kolejności `notes_lst` nie używamy | kolejność z `notes_lst`; osobne parametry | tryb mieszany |
| 27 | Jeden agent `flow_writer` i jedna para promptów; rodzaj przebiegu (`frameworku`, `transakcji`, `bez_frameworka`) jest zmienną promptu i wybiera zadanie w `user.md`; wiedza przebiegu to tylko plik frameworka z planu (robot bez frameworka: brak) i `wiedza/index.md` | trzy agenty (`flow_writer_transakcja`, `flow_writer_bez_frameworku` z listy w planie); cała wiedza robota | tryb mieszany |
| 27 | `flow_writer.py` 86 przy budżecie 80 (+7,5%, bez pytania wg reguły 10%; pakiet 1973 ≤ 2150) | skracanie kosztem czytelności | tryb mieszany |
