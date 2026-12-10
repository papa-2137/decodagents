# decodagents v2 - decyzje (tabela)

> Tabela decyzji faz otwartych; wiersze dopisujemy po każdym kroku. Zamknięta faza przechodzi do `dev_log/raport_wykonania_decyzje_fazy_<litera>.md`. Wpisy kroków i stan: `dev_log/raport_wykonania.md`.
> Archiwum: `raport_wykonania_decyzje_fazy_A-C.md` (kroki 1-14), `raport_wykonania_decyzje_fazy_D.md` (15-18), `raport_wykonania_decyzje_fazy_E.md` (19-26), `raport_wykonania_decyzje_fazy_F.md` (27-31).

| Krok | Decyzja | Warianty odrzucone | Kto (zgoda / tryb mieszany) |
|---|---|---|---|
| 32 | Przepis zawiera kompletną działającą technologię „Toy” jako jedyny blok Pythona; test wyciąga ten blok z README i uruchamia przez cały graf | osobna klasa-zabawka w teście, niezależna od dokumentu (mogłaby się z nim rozjechać) | tryb mieszany |
| 32 | Sucha próba w `test_technology_contract.py`: technologia jako plik w `fake_technologies_dir`, lista technologii podmieniana w `make_graph_context(technologies_lst=...)` | podmiana modułu w `sys.modules` (nie sprawdza importu z pliku); udawany UiPath w `tests/` (niepotrzebny, kontrakt pokrywa Toy) | tryb mieszany |
| 32 | Nazwę nowej technologii z projektem przykładowym dopisuje się ręcznie do `parametrize` testu kontraktu (opisane w README, krok 4) | automatyczne wykrywanie katalogów `tests/przyklady/*` (więcej kodu w teście) | tryb mieszany |
| 34 | Sekcja `Punkty wejścia` w `index.md` i linia podsumowania notatek; miejsce z usunięcia zdublowanego sprawdzenia katalogu robota (`run.py`) i jednej linii parametrów w logu; „Punkty frameworka” skreślone | podniesienie celu 2150; rezygnacja z obu elementów | zgoda (użytkownik) |
| 34 | Przebieg kontrolny 01k, 02, 03 na docelowych profilach (`medium`, egzaminator `small`), bez strojenia `max_concurrency` | 01k i 02 na `small` (bez kosztu docelowego) | zgoda (użytkownik) |
| 34 | Szkielety metod UiPath i NICE w docstringu klasy (do skopiowania), a nie jako prawdziwe metody-zaślepki: zero logiki, zachowanie bez zmian | metody-zaślepki w klasach (ok. +20 linii logiki ponad cel) | tryb mieszany, do potwierdzenia przez użytkownika |
| 34 | `general_coding_standards.md` w repozytorium i w `architecture/` jako ogólny standard zespołu; `AGENTS.md` tylko z zasadami projektu i odwołaniem do standardów; `architecture/standardy-programowania.md` zostaje bez zmian (treść wchłonięta przez nowy dokument) | zmiana albo usunięcie `standardy-programowania.md` bez decyzji użytkownika | zgoda (użytkownik) |
| 34 | Plik danych wynikowych robota 02 (`dane/wyjscie/*.json`) z notatką jako konfiguracja - bez zmiany kodu ani configu, opisane w raporcie | dopisanie wzorca do `scan.ignore` (ustawienie zależne od robota) | tryb mieszany |
| 34 | Testy ok. 1,4× pakietu: krok 34a (wspólny `tests/helpers.py`), cel „testy ≤ kod” orientacyjny | usuwanie testów | zgoda (użytkownik) |
| 34a | Jeden moduł `tests/helpers.py` (zwykłe funkcje, import z aliasem `_helpers`) zamiast kopii pomocników i importów krzyżowych między plikami testów | `conftest.py` z fixture'ami (zasada: bez rozbudowanego `conftest.py`); kilka modułów pomocniczych | tryb mieszany |
| 34a | Odczyt logu i wyników przyjmuje obiekt logu albo kontekst (`run_log`, `context`), a nie obiekt agenta | osobny pomocnik dla każdego agenta | tryb mieszany |
| 34a | Szkielety UiPath i NICE zostają w docstringach klas (bez metod-zaślepek, logika bez zmian) | metody-zaślepki z podniesieniem celu do ok. 2170 | użytkownik („jedziemy dalej” bez zmiany) |
