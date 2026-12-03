# decodagents - raport wykonania

> Postęp względem `dev_log/plan_kroki.md` (kroki) i `dev_log/plan.md` (wymagania i ustalenia). Uzupełniany przez inżyniera po każdym kroku.
> Legenda: ✅ zrobione · 🟡 w toku / częściowo · ⬜ nie zaczęte

## Podsumowanie

| Faza | Status |
|---|---|
| A - Fundament (kroki 1-6) | ✅ |
| B - Dostęp do modelu (7-10) | ✅ |
| C - Formaty, wiedza i prompty (11-17) | ✅ |
| D - Mapa projektu bez modelu (18-29) | 🟡 |
| E - Notatki (30-40) | ⬜ |
| F - Mapa i agregaty (41-45) | ⬜ |
| G - Przebiegi, synteza i pytania (46-51) | ⬜ |
| H - Rozszerzalność i dokumentacja (52-55) | ⬜ |
| I - Miasto (56-60) | ⬜ |

Kamienie milowe: M1 szkielet (krok 6) ✅ · M2 model (10) ✅ · M3 formaty, wiedza, prompty (17) ✅ · M4 mapa robotów 01-03 (29) ⬜ · M5 notatki (40) ⬜ · M6 poziomy 0-1 (45) ⬜ · M7 komplet wyników i decyzja o poziomie 2 (51) ⬜ · M8 rozszerzalność i dokumentacja (55) ⬜ · M9 miasto i ocena zespołu (60) ⬜

Otwarte sprawy z `plan.md`, sekcja 11: O1 ⬜ · O2 ⬜ · O3 ⬜ · O4 ⬜ · O5 ✅ (`@dataclass`, decyzja przed krokiem 1) · O6 ✅ (`roboforge.md` zatwierdzony w kroku 15)

Stan testów po ostatnim kroku: `python -m pytest tests/unit` → 241 passed, 2 skipped (krok 28; ostrzeżenia `DeprecationWarning` z pluginu `langsmith` - zostawione)

---

## Ustalenia przed krokiem 1

Odpowiedzi użytkownika na pytania inżyniera po lekturze dokumentów (2026-12-03):

1. **Nazwy sekcji poza kodem.** Szablon w `formaty/` opisuje także zachowanie sekcji jako dane: sposób scalania kawałków, linie czytane przez kod, sekcja z listą funkcji. Kod pyta szablon przez `formats.py` i nie zna nazw sekcji - także w krokach 13 (scalanie, `Cel`), 36 (sekcja `Funkcje`) i 41-42 (linie `- Czyta:` itd.). Szczegóły w propozycji kroku 11.
2. **`model.py` od pierwszej potrzeby.** Struktury `@dataclass` trafiają do `decodagents/model.py` od pierwszego kroku, który ich potrzebuje (np. config w kroku 3); krok 21 dopisuje pozostałe klasy, bez przenoszenia. O5 zamknięta: `@dataclass`.
3. **Pliki z notatką.** Notatkę dostają pliki z rolą `source`, `config` i `launch`. Pliki `doc`, `dependency` i `other` są tylko w drzewie `index.md`; sekrety - tylko jako metadane. Wymagalność sekcji dla plików innych niż kod rozstrzyga szablon w kroku 11.
4. **Kopia raportu.** Po każdym wpisie `raport_wykonania.md` jest kopiowany do plików projektu claude.ai pod `development/decodagents/dev_log/raport_wykonania.md`.

---

## Kroki

<!-- Wzór wpisu:
### Krok N. Tytuł - ✅
- Co zrobione (pliki, najważniejsze funkcje).
- Warianty przyjęte bez zgody (tryb mieszany) - także w tabeli decyzji.
- Odstępstwa od planu i powód.
- Testy: nowe/zmienione pliki testów, wynik pytest.
- Test użytkownika: wynik.
- Propozycja commita: „Krok N: …”
-->

Kroki 1-17 (fazy A-C, zamknięte) wraz z ich decyzjami: `dev_log/raport_wykonania_fazy_A-C.md`.

### Krok 18. Robot testowy 03: `03_robot_transakcje` - ✅
- Co zrobione: `C:\Users\jankiwoj_box\Documents\projects\claude\tests\03_robot_transakcje\` (poza repo, reguły stylu go nie dotyczą) - 440 linii Pythona: `main.py` (worker `ObslugaZgloszen(_Worker)` z 5 punktami frameworka: `initialization` - logowanie OMNI i sprawdzenie CRM, `get_data` - CSV albo XLSX z limitem z configu, `automation_process` - walidacja, wyszukanie w OMNI, zmiana w CRM, BRE dla złych danych i brakującego klienta, `on_error` - błąd biznesowy a techniczny z ponownym logowaniem przed ponowieniem, `end_process` - zamknięcie OMNI, raport, archiwizacja wejścia), `src/omni_page.py` (`OmniPage(_Webpage)`, `OMNI_URL`, `OMNI_USER`/`OMNI_PASSWORD`, sesja 30 min), `src/crm_api.py` (`CrmClient`, `CRM_API_URL`, `CRM_TOKEN`, 429 z ponowieniami, 404 → `KlientNieIstniejeWCrm`, 401/5xx), `src/reguly.py` (tylko transakcja: walidacja i 4 typy zmian), `src/raport.py` (tylko `end_process`: raport Excel, archiwum), `src/wspolne.py` (oba zasięgi: statusy, odczyt CSV/XLSX, normalizacja); `config.yml`, `run.bat`, `requirements.txt` (roboforge z git), `dane/wejscie/zgloszenia.csv` (5 zgłoszeń, 2 celowo błędne).
- Warianty przyjęte bez zgody: CSV jako wejście (XLSX jako druga ścieżka); robot ma `on_error` i `end_process` (osobliwość frameworka); `KlientNieIstniejeWCrm` zamieniany na BRE; sekrety tylko jako zmienne środowiskowe (pliki sekretów ma robot 01).
- Odstępstwa od planu: brak.
- Testy: `py_compile` każdego pliku - OK (inżynier i użytkownik); repo decodagents bez zmian - 147 passed.
- Test użytkownika: kontrola składni i przegląd struktury - OK.
- Propozycja commita: poza repo decodagents (opcjonalnie w repo `tests`).

### Krok 19. Odczyt obcych plików: `files.py` - ✅
- Co zrobione: `decodagents/files.py` - `read_text_safe(path)` (BOM UTF-8 / UTF-16 LE / UTF-16 BE, bez BOM ścisły UTF-8, potem cp1250, na końcu UTF-8 z zamianą złych bajtów; końce linii `\n`; brak pliku → `OSError` dla wołającego), `number_lines(text, start=1)` (`  12 | kod`, numery wyrównane, `start` dla kawałków - numery z całego pliku).
- Warianty przyjęte bez zgody: zwracany sam tekst (bez nazwy kodowania); `OSError` przepuszczany; separator ` | ` po numerze; końcowy znak nowej linii nie daje pustej numerowanej linii; przykład testowy własny (polski komentarz i ścieżka w 6 kodowaniach) - przykładu z rozmowy z 2026-12-03 brak w materiałach.
- Odstępstwa od planu: brak.
- Testy: `tests/unit/test_files.py` - 10 (6 kodowań, bajty niedekodowalne, brak pliku, numerowanie od 1, numerowanie kawałka); inżynier: 157 passed.
- Test użytkownika: pytest 157 passed - OK.
- Propozycja commita: „Krok 19: files.py - odczyt obcych plików i numerowanie linii”

### Krok 20. Maskowanie sekretów - ✅
- Co zrobione: `config.yaml` - sekcja `scan`: `secret_files` (`*.pfx`, `*.p12`, `*.pem`, `*.key`, `*.crt`, `.env*`) i `secret_values` (klucze password/passwd/pwd/haslo/token/secret/api_key, także z przedrostkiem jak `DB_PASSWORD`; hasło w adresie URL). `config.py` - `_build_scan` (lista napisów; każdy wzorzec kompiluje się i ma grupę `(?P<wartosc>...)`, inaczej `ConfigError` z miejscem, np. `scan.secret_values[1]`); `model.py` - `ScanConfig`. `files.mask_secrets(text, patterns)` - zamiana grupy `wartosc` na `***` linia po linii (numery linii bez zmian), cudzysłowy zostają. Wzorzec sprawdzony na 29 plikach robotów 01-03: poprawione fałszywe trafienia (porównanie `haslo == ""`, adnotacja `password: str`); `ENV_PASSWORD = "ROBOT02_PASS"` (nazwa zmiennej środowiskowej) świadomie maskowane.
- Warianty przyjęte bez zgody: maskowana tylko grupa `wartosc` (nazwa klucza zostaje); cudzysłowy zostają; odczyty zmiennych środowiskowych nie są maskowane; wyjątek dla adnotacji typów; `scan` na razie z dwoma kluczami (`ignore`, `roles` w kroku 26); `mask_secrets` zwraca sam tekst.
- Odstępstwa od planu: wzorzec z planu (`...[=:]\s*\S+`) zamieniony na wzorce z grupą `wartosc` - plan maskowałby też nazwę klucza.
- Testy: `test_files.py` +9 (7 rodzajów sekretów, tekst bez sekretów z env/porównaniem/adnotacją, numery linii; wzorce z `config.yaml` repo), `test_config.py` +4 (zła składnia, brak grupy, nie lista, nieznany klucz w `scan`); inżynier: 170 passed.
- Test użytkownika: pytest 170 passed; polecenie ręczne - przy `python -c` z zagnieżdżonymi cudzysłowami PowerShell 5 rozcina napis, od teraz polecenia z cudzysłowami jako here-string `@' ... '@ | python -`.
- Propozycja commita: „Krok 20: maskowanie sekretów”

### Krok 21. Struktury danych: `model.py` - ✅ (zgoda)
- Co zrobione: `model.py`, sekcja „Mapa projektu”: `Unit(name, start, end)`, `References(files, packages)`, `FileEntry(path, role, size, technology, is_framework, units, references, knowledge, scope)`, `EntryPoint(path, line, reason)`, `Hook(point, scope, path, unit, line)`, `ProjectMap(name, root, technology, framework, files, entrypoints, hooks, reading_order)`, `Plan(summary, hints, extra_knowledge, text)`; `KnowledgeMatch` z kroku 16 bez zmian (plik projektu wynika z `FileEntry`). `formaty/README.md` - wpis o strukturach i zasadzie ścieżek z `/`.
- Decyzje zatwierdzone przez użytkownika: D1 jeden `FileEntry` na plik ze wszystkimi danymi skanera; D2 ścieżki względne od katalogu robota, zawsze z `/`; D3 role, zakresy i zasięgi jako napisy (bez `Enum`); D4 zestaw klas z `EntryPoint` (linia i powód dla `index.md`); D5 klasy bez metod.
- Warianty przyjęte bez zgody: domyślne `References` w `FileEntry` przez `default_factory`.
- Odstępstwa od planu: `EntryPoint` jako klasa (plan wymienia same punkty wejścia); O5 zamknięta wcześniej (przed krokiem 1).
- Testy: `tests/unit/test_model.py` - 4 (wartości domyślne `FileEntry`, niezależne listy, mapa projektu, plan); inżynier: 174 passed.
- Test użytkownika: pytest 174 passed - OK.
- Propozycja commita: „Krok 21: struktury mapy projektu i planu w model.py”

### Krok 22. Kontrakt technologii - ✅
- Co zrobione: `decodagents/technologies/base.py` - `Technology` z kontraktem w docstringu modułu (tabela z `plan.md` 8): wymagane `detect`, `is_source`, `find_entrypoints` (`NotImplementedError`), opcjonalne `units`, `references`, `find_hooks` („brak danych”), `prepare_code` (domyślnie numerowane linie); zasada 40 linii, odczyt przez `files.read_text_safe`. `technologies/__init__.py` - `TECHNOLOGIES` (`python`, `uipath`, `nice`), `detect_technology(root, files)` → technologia albo `None`. `python.py` (nazwa), `uipath.py`, `nice.py` (puste klasy z opisem kontraktu w tych technologiach). `tests/przyklady/python/` - mini robot roboforge (8 plików: `main.py` z 5 punktami rozszerzenia, `src/pomocnik.py` - transakcja, `src/raport.py` - przebieg z importem względnym, `src/wspolne.py` - oba, `src/__init__.py`, `config.yml`, `run.bat`).
- Warianty przyjęte bez zgody: `find_hooks(root, files, points)` z listą `ExtensionPoint` (zakres od razu w `Hook`); `detect_technology` zwraca obiekt i pomija technologie bez `detect`; Python oczekuje `NotImplementedError` przez listę `_NOT_YET` (do kroku 23); mini robot ma 8 plików (plik w obu zasięgach, import względny); udawane klasy technologii w teście wykrycia; `technologies/README.md` w kroku 52.
- Odstępstwa od planu: parametr `points` zamiast `hook_names`; 8 plików projektu przykładowego zamiast 5-6.
- Testy: `tests/unit/test_technology_contract.py` - kontrakt sparametryzowany po słowniku (python: `NotImplementedError`; uipath, nice: pominięte - brak projektu przykładowego), klasa bazowa (opcjonalne, wymagane), wykrycie technologii; inżynier: 178 passed, 2 skipped.
- Test użytkownika: pytest 178 passed, 2 skipped - OK.
- Propozycja commita: „Krok 22: kontrakt technologii”

### Krok 23. `python.py`: wykrycie, źródła, jednostki, punkty wejścia - ✅
- Co zrobione: `technologies/python.py` - `detect` (jest plik `.py`), `is_source` (`.py`), `units` przez `ast` (funkcje i metody `Klasa.metoda`, klasy zagnieżdżone `A.B.m`, `async def`; ostrzeżenia składni wyciszone; błąd składni → pusta lista), `find_entrypoints` (`if __name__ == "__main__"` z linią warunku; pliki uruchamiane z `.bat`/`.cmd`/`.ps1`: `python plik.py`, opcje przed plikiem, ścieżki z `\`, `py -m pakiet.modul`, ścieżka względem katalogu skryptu i katalogu głównego, pliki spoza projektu pominięte; linia 1 i powód `uruchamiany z run.bat:N`). Test kontraktu dla Pythona aktywny. Sprawdzone na robotach: 01 - `main.py:151`; 02 - `przetwarzanie.py:414`, `raport.py:74` i oba z `run.bat` (`przetwarzanie.py` ma 2 funkcje na 414 linii - przypadek dla kawałków w kroku 35); 03 - `main.py:117` i z `run.bat:6`.
- Warianty przyjęte bez zgody: klasy nie są jednostkami (przedrostek nazw metod; kontrola w kroku 36 dopuści klasy w notatce); funkcje zagnieżdżone należą do zewnętrznej; początek jednostki = linia `def`; plik uruchamiany ze skryptu z linią 1; rozwiązywanie ścieżek od katalogu skryptu, potem od głównego; w teście kontraktu niepusty `prepare_code` tylko dla niepustych plików.
- Odstępstwa od planu: brak.
- Testy: `tests/unit/test_technology_python.py` - 7 (wykrycie i źródła, jednostki workera, klasa zagnieżdżona/async/funkcja wewnętrzna, ścieżka Windows z ostrzeżeniem, błąd składni, punkty wejścia mini robota, skrypty uruchamiające); inżynier: 185 passed, 2 skipped.
- Test użytkownika: pierwszy przebieg - 1 błąd w teście skryptów (pomocnik testu zapisywał w trybie tekstowym, na Windows `\r\n` w napisie → `\r\r\n` w pliku, `read_text_safe` liczy to jako dwie linie, tak jak VS Code); poprawka `newline=""` w pomocniku; potem 185 passed, 2 skipped - OK.
- Propozycja commita: „Krok 23: python.py - wykrycie, źródła, jednostki, punkty wejścia”

### Krok 24. `python.py`: odwołania - ✅
- Co zrobione: `PythonTechnology.references(root, path)` → `References`: importy (`import`, `from ... import`, względne `from .`/`from ..`, pakiety z `__init__.py`, importy w funkcjach) rozwiązane do plików projektu - bezwzględne od katalogu pliku, potem od głównego; `from m import a` wskazuje `m/a.py`, gdy `a` jest modułem, inaczej plik `m`; pakiety zewnętrzne = nierozwiązane importy bezwzględne spoza `sys.stdlib_module_names` (nazwa najwyższego poziomu); błąd składni → puste odwołania. Sprawdzone na robotach 01-03 (np. robot 03: `main.py` → 5 modułów `src/`, `reguly.py` i `raport.py` → `wspolne.py`; robot 02: brak odwołań między plikami - łączy je tylko `wyniki_*.json` i `run.bat`).
- Warianty przyjęte bez zgody: import bezwzględny od katalogu pliku, potem od głównego; `from m import a, b` - moduły, jeśli istnieją, inaczej plik `m`; biblioteka standardowa pomijana; istnienie pliku sprawdzane na dysku (sygnatura kontraktu bez listy plików, filtr w skanerze - krok 27).
- Odstępstwa od planu: brak. Uwaga na krok 28: graf na poziomie plików da w robocie 03 zasięg `oba` także dla `reguly.py` i `raport.py` (`main.py` importuje wszystko i ma punkty obu zakresów) - propozycja rozwiązania razem z krokiem 25.
- Testy: `test_technology_python.py` +3 (odwołania mini robota, sąsiad / `from .` / `from ..` / import w funkcji / pakiety, błąd składni); inżynier: 188 passed, 2 skipped.
- Test użytkownika: pytest 188 passed, 2 skipped - OK.
- Propozycja commita: „Krok 24: python.py - odwołania”

### Krok 25. `python.py`: punkty frameworka i kod dla modelu - ✅ (zmiana kontraktu za zgodą)
- Co zrobione: `model.Hook` + pole `uses` (pliki projektu używane przez samą metodę punktu); kontrakt w `base.py` opisuje `uses` (opcjonalne, może być puste). `PythonTechnology.find_hooks(root, files, points)` - metody klas robota o nazwach punktów z pliku wiedzy frameworka → `Hook` (plik, `Klasa.metoda`, linia `def`, zakres z wiedzy, `uses` z: nazw zaimportowanych w pliku z aliasami i `from . import`, atrybutów `self.x = Klasa(...)`, metod `self.m()` rekurencyjnie). `prepare_code` - domyślne z bazy (numerowane linie). Mini robot: `wczytaj_zamowienia` przeniesione do `wspolne.py` (`pomocnik.py` czysto transakcyjny; numery linii `main.py` bez zmian). Sprawdzone: robot 03 - `reguly` tylko w `automation_process`, `raport` tylko w `end_process`, `wspolne`/`omni_page`/`crm_api` w obu zakresach (zgodnie z oczekiwaniem M4); robot 01 - `report` tylko transakcja/błąd, `excel_tools`/`parabank_page`/`account_states` tylko przebieg, `challange_page`/`robot_logger` oba.
- Decyzje zatwierdzone przez użytkownika: wariant A - zasięg w kroku 28 liczony od `Hook.uses`, nie od pliku z punktami (graf plików dawałby `oba` dla wszystkich modułów robota 03); zakres `błąd` w kroku 28 liczony jak `transakcja`.
- Warianty przyjęte bez zgody: punktami są tylko metody w klasach (funkcja modułu o nazwie punktu pomijana); zmiana mini robota bez przesunięcia linii.
- Odstępstwa od planu: pole `Hook.uses` i zasięgi od metod punktów (plan: graf zależności plików) - za zgodą.
- Testy: `test_technology_python.py` +3 (punkty mini robota z nazwami z `roboforge.md`, `uses` przez atrybut / łańcuch metod / alias / `from . import` / funkcja modułu pominięta, `prepare_code`), test kontraktu - `uses` ⊂ pliki projektu; inżynier: 191 passed, 2 skipped.
- Test użytkownika: pytest 191 passed, 2 skipped - OK.
- Propozycja commita: „Krok 25: python.py - punkty frameworka (Hook.uses) i kod dla modelu”

### Krok 26. Skaner, część 1: pliki i role - ✅
- Co zrobione: `config.yaml` - `scan.ignore` (nazwy katalogów i plików do pominięcia: venv, .git, `__pycache__`, `decodagents_notes`, `dev_agents_doc`, `*.pyc` itd.) i `scan.roles` (dependency, launch, config, doc → listy wzorców); config sprawdza klucze i listy, pola w `ScanConfig` (z domyślnymi pustymi). `decodagents/scanner.py`: `list_files(root, scan, output_dir)` - ścieżki względne z `/`, posortowane; pomija nazwy z `ignore` (fnmatch bez wielkości liter), każdy katalog z `pyvenv.cfg`, każdy katalog ze znacznikiem `.decodagents_output` i katalog wyników (także bez znacznika); `file_entries(root, files, scan, technology)` - role w kolejności secret → source → dependency → launch → config → doc → other, wzorzec z `/` porównywany ze ścieżką, bez otwierania plików (rozmiar z systemu plików), `technology=None` → brak roli source. Sprawdzone na robotach: 01 - 15 plików (`test-venv` i `dev_agents_doc` pominięte, `certs/client.pfx` jako secret), 02 - 20, 03 - 11.
- Warianty przyjęte bez zgody: `ignore` dotyczy nazw katalogów i plików; secret przed source; role plików niebędących kodem po samym rozszerzeniu (pliki danych `.txt`/`.json` dostają doc/config - do korekty wzorcami w configu, jeśli będzie przeszkadzać).
- Odstępstwa od planu: brak.
- Testy: `tests/unit/test_scanner.py` - 26 (lista, pominięcia, `pyvenv.cfg`, katalogi wyników, 16 ról, technologia i rozmiar, secret przed innymi, wzorzec ze ścieżką, brak technologii, sekret nieotwierany), `test_config.py` +4 (złe `ignore`/`roles`), nieznany klucz w `scan.roles`; inżynier: 221 passed, 2 skipped.
- Test użytkownika: pytest 221 passed, 2 skipped - OK.
- Propozycja commita: „Krok 26: skaner, część 1 - lista plików i role”

### Krok 27. Skaner, część 2: technologia, wiedza, framework - ✅
- Co zrobione: `scanner.build_project_map(config, root, knowledge, output_dir)` → `ProjectMap`: lista plików i role (krok 26), technologia (`detect_technology`), dopasowania bazy wiedzy z numerami linii (`match_patterns`) dla plików z notatką (source, config, launch; błąd odczytu → brak dopasowań), framework = plik wiedzy `Rodzaj: framework` dopasowany w pliku robota, pliki pasujące do `Pliki frameworka:` oznaczone `is_framework` (bez wiedzy, jednostek, odwołań, punktów; usunięte z odwołań i `uses`), jednostki i odwołania plików kodu, punkty wejścia, punkty frameworka (`find_hooks` z punktami z pliku wiedzy frameworka). Kolejność czytania i zasięgi - krok 28. Sprawdzone na robotach: 01 - roboforge, 5 punktów w `main.py`, wejście `main.py:151`; 02 - bez frameworka, 4 punkty wejścia; 03 - roboforge, OMNI w `main.py`/`omni_page.py`, CRM w `main.py`/`crm_api.py`, `uses`: `reguly.py` tylko w `automation_process`, `raport.py` tylko w `end_process`, `wspolne.py` w obu.
- Warianty przyjęte bez zgody: wiedza dopasowywana tylko dla ról z notatką; przy kilku frameworkach wygrywa dopasowany w największej liczbie plików robota, potem nazwa; framework rozpoznawany z dopasowań w plikach spoza `Pliki frameworka:`.
- Odstępstwa od planu: czwarty parametr `output_dir` w `build_project_map` (skaner musi znać katalog wyników do pominięcia, reguła 14).
- Testy: `test_scanner.py` +6 (mapa mini robota, jednostki/odwołania/wiedza, kopia frameworka w projekcie, robot bez frameworka, nieznana technologia, systemy tylko w plikach robota); inżynier: 227 passed, 2 skipped.
- Test użytkownika: pytest 227 passed, 2 skipped - OK.
- Propozycja commita: „Krok 27: skaner, część 2 - technologia, wiedza, framework (build_project_map)”

### Krok 28. Graf zależności i zasięgi: `dependencies.py` - ✅
- Co zrobione: `decodagents/dependencies.py` - `edges(files)` (plik kodu robota → pliki robota z odwołań; bez plików frameworka, configu, odwołań do siebie i spoza listy), `reading_order(graph, entrypoints)` (od punktów wejścia w głąb, bez powtórzeń; nieosiągalne alfabetycznie na końcu), `scopes(graph, hooks)` (zasięg z zakresów punktów używających pliku przez `Hook.uses` bezpośrednio lub przez odwołania; plik z metodami punktów - zasięg tych punktów; `błąd` jak `transakcja`; nieznany zakres pomijany; bez punktów - `brak`), `apply_to_map(project_map)` wołane na końcu `build_project_map`. Sprawdzone na robotach: 03 - `reguly.py` transakcja, `raport.py` przebieg, `wspolne.py`/`omni_page.py`/`crm_api.py`/`main.py` oba (zgodnie z M4); 01 - `report.py` transakcja, `excel_tools`/`parabank_page`/`account_states` przebieg, `challange_page`/`robot_logger` oba; 02 - wszystko `brak`, kolejność `przetwarzanie.py`, `raport.py`.
- Warianty przyjęte bez zgody: kolejność czytania obejmuje tylko pliki kodu robota (config i skrypty - w drzewie); nieosiągalne pliki na końcu alfabetycznie; pliki spoza grafu mają `brak`.
- Odstępstwa od planu: zasięgi od `Hook.uses` zamiast od osiągalności z plików z punktami - zgodnie z decyzją z kroku 25.
- Testy: `tests/unit/test_dependencies.py` - 14 (krawędzie, 6 przypadków kolejności, 6 przypadków zasięgów, mapa mini robota); inżynier: 241 passed, 2 skipped.
- Test użytkownika: pytest 241 passed, 2 skipped - OK.
- Propozycja commita: „Krok 28: dependencies.py - kolejność czytania i zasięgi”

---

## Decyzje

| Krok | Decyzja | Warianty odrzucone | Kto (zgoda / tryb mieszany) |
|---|---|---|---|
| przed 1 | Zachowanie sekcji (scalanie, linie czytane przez kod, sekcja funkcji) opisane w szablonie jako dane; kod nie zna nazw sekcji | nazwy sekcji w logice kroków 13, 36, 41-42 | zgoda |
| przed 1 | `model.py` zakładany przy pierwszej potrzebie; O5 zamknięta: `@dataclass` | struktury w modułach, przeniesienie w kroku 21; Pydantic | zgoda |
| przed 1 | Notatki dla ról `source`, `config`, `launch`; `doc`, `dependency`, `other` tylko w drzewie `index.md` | notatka dla każdego pliku | zgoda (wybór inżyniera na prośbę użytkownika) |
| przed 1 | Raport kopiowany do plików projektu claude.ai po każdym wpisie | tylko kopia na dysku | zgoda |
| 18 | Wejście robota 03 z CSV, XLSX jako druga ścieżka | sam Excel | tryb mieszany |
| 18 | Robot 03 ma `on_error` i `end_process` | sam `on_error` | tryb mieszany |
| 18 | `KlientNieIstniejeWCrm` → `BusinessRuleException` | osobny błąd techniczny | tryb mieszany |
| 19 | `read_text_safe` zwraca sam tekst; `OSError` przepuszczany do wołającego | tekst z kodowaniem; pusty tekst przy błędzie | tryb mieszany |
| 19 | Numerowanie: numer, separator ` ¦ ` (pionowa kreska), kod; wyrównane, bez pustej linii na końcu | sam numer ze spacją | tryb mieszany |
| 20 | Wzorce `secret_values` z grupą `(?P<wartosc>...)`, maskowana tylko ona; cudzysłowy zostają | maskowanie całego dopasowania (wzorzec z planu) | tryb mieszany |
| 20 | Odczyty zmiennych środowiskowych i adnotacje typów nie są maskowane; nazwa zmiennej w napisie (`ENV_PASSWORD = "..."`) maskowana | maskowanie każdej wartości po kluczu | tryb mieszany |
| 20 | Polecenia Pythona z cudzysłowami dla użytkownika jako here-string PowerShell | `python -c` | tryb mieszany |
| 21 | Jeden `FileEntry` na plik (rola, rozmiar, technologia, framework, jednostki, odwołania, wiedza, zasięg) | osobne słowniki w `ProjectMap` | zgoda |
| 21 | Ścieżki względne od katalogu robota, zawsze z `/` | `os.path.relpath` z `\` | zgoda |
| 21 | Role, zakresy, zasięgi jako napisy; klasy bez metod; `EntryPoint(path, line, reason)` | `Enum`; metody w `ProjectMap`; same ścieżki punktów wejścia | zgoda |
| 22 | `find_hooks(root, files, points)` z listą `ExtensionPoint` | `hook_names` z planu | tryb mieszany |
| 22 | `detect_technology` zwraca obiekt technologii albo `None`, pomija technologie bez `detect` | zwracanie nazwy; przepuszczenie `NotImplementedError` | tryb mieszany |
| 22 | Python w teście kontraktu oczekuje `NotImplementedError` (`_NOT_YET`) do kroku 23 | pominięcie testu | tryb mieszany |
| 22 | Raport: zamknięte fazy A-C przeniesione do `raport_wykonania_fazy_A-C.md` (reguła 7 `AGENTS.md`) | jeden rosnący plik | tryb mieszany |
| 23 | Klasy nie są jednostkami (przedrostek `Klasa.metoda`); funkcje zagnieżdżone należą do zewnętrznej; początek = linia `def` | klasa jako jednostka; dekorator jako początek | tryb mieszany |
| 23 | Pliki uruchamiane ze skryptu: linia 1, powód `uruchamiany z <skrypt>:<linia>`; ścieżka od katalogu skryptu, potem od głównego | linia `__main__`; tylko katalog skryptu | tryb mieszany |
| 23 | Pomocnicy testów zapisujący `\r\n` piszą z `newline=""` | zapis w trybie tekstowym | tryb mieszany |
| 24 | Import bezwzględny szukany od katalogu pliku, potem od głównego; `from m import a` → `m/a.py`, gdy `a` jest modułem | tylko od głównego; zawsze plik `m` | tryb mieszany |
| 24 | Pakiety zewnętrzne bez biblioteki standardowej, nazwa najwyższego poziomu | wszystkie importy | tryb mieszany |
| 25 | `Hook.uses` - pliki używane przez metodę punktu (importy, `self.x = Klasa()`, `self.m()`); zasięg w kroku 28 od `uses` | graf zależności plików (plan); zasięg od modelu | zgoda |
| 25 | Zakres `błąd` w zasięgach liczony jak `transakcja` (krok 28) | osobny zasięg błędu | zgoda |
| 25 | Punktami frameworka są tylko metody w klasach robota | także funkcje modułu | tryb mieszany |
| 26 | `scan.ignore` dotyczy nazw katalogów i plików; katalog z `pyvenv.cfg` i katalog ze znacznikiem wyników pomijane zawsze | tylko katalogi; lista venv w configu | tryb mieszany |
| 26 | Kolejność ról: secret, source, dependency, launch, config, doc, other; role po wzorcach nazw z configu | rozpoznanie treści pliku | tryb mieszany |
| 27 | Dopasowania wiedzy tylko dla plików source, config, launch; przy kilku frameworkach wygrywa najczęściej dopasowany | wszystkie pliki tekstowe; pierwszy po nazwie | tryb mieszany |
| 27 | `build_project_map` z parametrem `output_dir` | sygnatura z planu (bez katalogu wyników) | tryb mieszany |
| 28 | Kolejność czytania tylko dla plików kodu robota; nieosiągalne alfabetycznie na końcu | wszystkie pliki z notatką; pominięcie nieosiągalnych | tryb mieszany |
