# decodagents v2 - kroki planu

Wymagania, wynik, przebieg, struktura, formaty, wiedza, kontrakt technologii, **tabela przenoszenia z v1** i config: **`dev_log/plan.md`** - przeczytaj przed krokiem 1. Zasady: `AGENTS.md`. Postęp: `dev_log/raport_wykonania.md`.

Każdy krok: **Funkcja** (co i po co), **Robimy**, **Sprawdzamy**. Krok **`[zgoda]`**: najpierw propozycja (warianty, pliki), potem czekasz na decyzję użytkownika. Pozostałe: wariant rekomendowany, opis po fakcie w raporcie.

**Każdy krok kończy się zielonym `python -m pytest tests/unit`.** Krok z logiką dodaje albo zmienia testy w tym samym kroku: jeden plik testów na moduł, kilka funkcji testowych, testujemy zachowanie `run()` (i metod publicznych klas usługowych). „Przenieś” = zachowanie z v1 (`..\decodagents-v1`), kod i testy przepisane na zasady v2 (`plan.md`, sekcja 9).

**Odchudzenie (2026-12-09):** po kroku 20 wykonujemy krok 20a (`plan.md`, sekcja 13). Kroki 21-37 poniżej są już dostosowane; krok 28 jest usunięty. Każdy krok podaje w raporcie logikę pakietu (`python -m tests.logic_lines`) i mieści się w budżetach z sekcji 13.

Roboty testowe (`C:\Users\jankiwoj_box\Documents\projects\claude\tests\`): **01k** = `01_rpa_challange_roboforge_kopia`, **02** = `02_robot_bez_frameworku`, **03** = `03_robot_transakcje`. Wzorce v1: `tests\wzorce_v1\01k`, `\02`, `\03`. Oryginał robota 01 i `..\decodagents-v1` - tylko do odczytu.

---

Kamienie milowe: **M1** szkielet programu (krok 6) · **M2** model, szablony i prompty (11) · **M3** formaty i wiedza (14) · **M4** skan robotów w grafie (18) · **M5** notatki zaakceptowane (26) · **M6** komplet wyników i porównanie z v1 (31) · **M7** rozszerzalność i rozmiar kodu (34) · **M8** wdrożenie, dokumentacja, zamknięcie (37).

Fazy: A Fundament (1-6) · B Model, szablony i prompty (7-11) · C Formaty i wiedza (12-14) · D Skan i graf (15-18) · E Notatki (19-26) · F Przebiegi, pytania i index (27-31) · G Rozszerzalność i porządek (32-34) · H Wdrożenie i zamknięcie (35-37).

---

### Faza A - Fundament

**Krok 1. Start v2: szkielet katalogów**
- **Funkcja:** gałąź `v2` gotowa do pisania kodu; potwierdzenie, że pytest widzi pakiet.
- **Robimy:** sprawdzenie stanu repo (gałąź `v2`, brak kodu v1, `dev_log/v1/` na miejscu, `..\decodagents-v1` istnieje); `decodagents/__init__.py`, `decodagents/agents/__init__.py`, `decodagents/technologies/__init__.py` (pusty - technologie ładuje config), `tests/__init__.py`, `tests/unit/__init__.py`; `.gitignore` - dopisanie `decodagents_notes/`; `tests/unit/test_smoke.py` importujący `decodagents` (usuwany w kroku 2).
- **Sprawdzamy:** `git status` (użytkownik) - tylko nowe pliki; `python -m pytest tests/unit` → 1 passed.

**Krok 2. `tools.py`**
- **Funkcja:** jedyne miejsce na funkcje bezstanowe; odporny odczyt obcych plików i ochrona sekretów od pierwszego kroku.
- **Robimy:** przenieś z v1: `read_text_safe(path)` (BOM UTF-8/UTF-16, ścisły UTF-8, cp1250, zamiana złych bajtów, `\n`), `number_lines(text, start)` (numery bezwzględne dla kawałków), `mask_secrets(text, patterns)` (maskowana tylko grupa `wartosc`, numeracja linii zachowana), `safe_join(root, relative)` (błąd przy wyjściu poza `root`); testy przeniesione z v1 (`parametrize` po kodowaniach i wzorcach). Usunięcie `test_smoke.py`.
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 3. `config.yaml` i `Config`** `[zgoda]`
- **Funkcja:** jedno miejsce ustawień z profilami modeli; **ten krok ustala wzorzec klasy-feature dla całego projektu** (atrybuty w `__init__`, `run()`, metody z czasownikiem, docstringi, sekcje pliku).
- **Robimy:** `config.yaml` według `plan.md`, sekcja 11 (wzorce `secret_values` przepisane z v1); `decodagents/config.py` - klasa `Config(path)`: w `__init__` ścieżka i wszystkie atrybuty sekcji (`None`), `run()`: `_read_yaml` → `_read_llm` → `_read_paths` → `_read_technologies` → `_read_scan` → `_read_analysis` → `_check_agents_profiles` → `_resolve_paths`; czytelne błędy z listą dozwolonych wartości (nieznany profil agenta, brak klucza, zły typ, nieznany klucz sekcji); `tests/unit/test_config.py`. Propozycja do decyzji: jak `Config` udostępnia wynik po `run()` (atrybuty obiektu jako jedyny wyjątek od zasady „wynik zwraca `run()`”, bo config czytają wszyscy - rekomendacja) oraz pełny szkic pierwszej klasy.
- **Sprawdzamy:** `python -m pytest tests/unit`; użytkownik czyta `config.py` i `test_config.py` i potwierdza, że wzorzec mu odpowiada.

**Krok 4. `RunLog`**
- **Funkcja:** każde uruchomienie zostawia ślad od pierwszej minuty.
- **Robimy:** przenieś z v1 `progress.py` bez cennika: klasa `RunLog(output_dir)` - linia `[godzina] etap: tekst` na ekranie i w `notatki/_robocze/run_log.txt` (opróżnienie bufora po każdej linii), czas etapu, traceback błędu, zużycie tokenów i czasu per agent (`record_usage`), `write_usage()` → `_robocze/zuzycie.md`, blokada przy równoległych wpisach; testy.
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 5. `OutputDir`**
- **Funkcja:** bezpieczny zapis w katalogu robota (zasada architektury 8).
- **Robimy:** przenieś z v1 `output.py`: klasa `OutputDir(project_root)` - `prepare()` (katalog `decodagents_notes/`, znacznik `notatki/.decodagents_output`, czyszczenie tylko katalogu ze znacznikiem, katalog bez znacznika → błąd z wyjaśnieniem, sprawdzenie prawa zapisu), `write_text(relative, text)` (przez `tools.safe_join`, podkatalogi), `copy_starting_prompt(template_path)`; testy na `tmp_path` (nowy, ponowny, obcy katalog - także katalog wyników v1 ze znacznikiem na górze, ścieżka z `..`).
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 6. `main.py` i `DecodagentsRun`**
- **Funkcja:** punkt wejścia z jednym argumentem (W1).
- **Robimy:** `main.py` - odczyt jednego argumentu pozycyjnego (bez `argparse`-owych opcji; brak argumentu → instrukcja użycia), `DecodagentsRun(project_path).run()`; `decodagents/run.py` - `DecodagentsRun`: `_check_project` → `_load_config` (config obok `main.py`) → `_prepare_output` → `_open_log` → (graf od kroku 18) → `_print_summary`; czytelne błędy bez tracebacku na ekranie (traceback w logu); `tests/unit/test_run.py`.
- **Sprawdzamy:** `python main.py <robot 02>` → `decodagents_notes\notatki\.decodagents_output` i `_robocze\run_log.txt`; brak argumentu i nieistniejąca ścieżka → czytelny komunikat. ✅ **M1**

### Faza B - Model, szablony i prompty

**Krok 7. `ModelClient` i udawany model**
- **Funkcja:** jedyne miejsce tworzenia modeli i wywołań: tekst albo czytelny błąd.
- **Robimy:** przenieś z v1 `llm.py`: klasa `ModelClient(config, log)` - `for_agent(name)` (model z profilu, klucz i adres ze zmiennych środowiskowych, brak → błąd z nazwą zmiennej, tylko podane `params`), `invoke(agent, messages, target)` → tekst (pusta odpowiedź → jedno ponowienie; ucięcie → błąd z końcówką odpowiedzi; zapis tokenów i czasu do `RunLog`); przenieś `tests/fakes.py`; `tests/unit/test_llm.py` z `monkeypatch`.
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 8. `tests/probe_llm.py`**
- **Funkcja:** diagnostyka endpointu - pierwsza rzecz po uruchomieniu kodu na nowym komputerze.
- **Robimy:** przenieś z v1 na klasę `LlmProbe` (`run()`: proste wywołanie, system + user, długa odpowiedź Markdown według krótkiego szablonu, tokeny, czas, podsumowanie OK/BŁĄD); `python -m tests.probe_llm --profile <nazwa>` (jedyny skrypt z opcją - narzędzie diagnostyczne, nie program).
- **Sprawdzamy:** `python -m tests.probe_llm --profile small` i `--profile medium`.

**Krok 9. `Template`**
- **Funkcja:** szablony w jednym miejscu - kod zna sekcje tylko z szablonu (zasada architektury 3).
- **Robimy:** `decodagents/formats.py` - klasa `Template(path)`: odczyt nagłówków `##` w kolejności, wymagalności z komentarzy (`wymagane`, `opcjonalne`, `wymagane dla: <rola>`) i instrukcji; metody: `required_sections(role)`, `check_headings(text, role)` → lista problemów (brak wymaganej, sekcja spoza szablonu, zła kolejność), `cut_section(text, name)`, `fill_empty_sections(text)` („Brak.”), `for_prompt()`; ok. 100 linii; testy na szablonie w `tmp_path`.
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 10. `PromptBuilder`**
- **Funkcja:** prompty bazowe z danymi w znacznikach, wspólne zasady formy i ogólna wiedza zespołu dla każdego agenta (S7).
- **Robimy:** przenieś z v1 `prompts.py` bez uwag zespołu: klasa `PromptBuilder(prompts_dir, knowledge_index_text)` - `build(agent, data)` → wiadomości: `system.md` + `prompts/zasady_formy.md`; `user.md` przez Jinja2 (`StrictUndefined`) z dodanym blokiem `<wiedza_ogolna>` (treść `wiedza/index.md`, pominięty, gdy pusty); brak promptu albo zmiennej → czytelny błąd; przenieś `prompts/zasady_formy.md` i `prompts/poprawa_formy.md` (dostosowane: bez składni linii v1); testy.
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 11. `Generation`**
- **Funkcja:** jedno wywołanie z kontrolą formy dla wszystkich agentów (zasada architektury 4).
- **Robimy:** przenieś z v1 `generate.py`: klasa `Generation(client, prompts, attempts)` - `generate(agent, data, template, role, extra_checks, target)` → tekst i problemy, które zostały: wywołanie → `Template.check_headings` + kontrole dodatkowe (lista obiektów z metodą `check(text)`) → przy problemach ponowienie z ostatnią odpowiedzią i listą problemów (`poprawa_formy.md`) → lepsza z wersji; testy na udawanym modelu (od razu dobrze, dobrze po poprawce, źle po limicie, kontrola dodatkowa). ✅ **M2**
- **Sprawdzamy:** `python -m pytest tests/unit`.

### Faza C - Formaty i wiedza

**Krok 12. Szablon notatki i notatka wzorcowa** `[zgoda]`
- **Funkcja:** kontrakt produktu - z tego formatu korzystają analityk, redaktor, recenzent, kontrola linii, autorzy plików przekrojowych i przyszły model.
- **Robimy:** `formaty/notatka.md` według `plan.md`, sekcja 6.1 (sekcje, wymagalność C1, instrukcje w komentarzach, składnia „Funkcji” i odwołań B2, oznaczanie faktów z wiedzy, sekcja „Braki wiedzy”); `formaty/README.md` - spis szablonów, kto pisze każdy plik, gdzie są klasy wymiany; `tests/przyklady/notatki/raport.py.md` - notatka wzorcowa robota 02 przepisana z v1 na nowy format (wolny tekst zamiast składni linii); test: wzorcowa notatka przechodzi `Template.check_headings`.
- **Sprawdzamy:** użytkownik zatwierdza szablon i notatkę wzorcową.

**Krok 13. Pozostałe szablony i `starting_prompt.md`** `[zgoda]`
- **Funkcja:** komplet kontraktów przed agentami.
- **Robimy:** szablony w `formaty/` według `plan.md`, sekcje 6.2-6.3: `plan.md`, `recenzja.md`, `przebieg_frameworku.md`, `przebieg_transakcji.md`, `przebieg.md`, `przekroje.md`, `pytania_kontrolne.md`, `index.md`; `formaty/starting_prompt.md` - z `zespol/prompt_kilocode.md` v1, dostosowany do nowej struktury wyników (zacznij od `index.md`, notatki w `notatki/pliki/`, odpowiadaj tylko z notatek, cytuj plik:linia, czego nie ma - tego nie wiesz, braki wiedzy w `notatki/braki_wiedzy.md`); aktualizacja `formaty/README.md`; test: każdy szablon wczytuje się przez `Template`.
- **Sprawdzamy:** użytkownik zatwierdza szablony i `starting_prompt.md`.

**Krok 14. `wiedza/` i `KnowledgeBase`**
- **Funkcja:** baza wiedzy w jednym miejscu, w dowolnej formie (S1, S2, S6-S8, B10).
- **Robimy:** katalog `wiedza/` według `plan.md`, sekcja 7: `frameworki/roboforge.md` i `technologie/python.md` przeniesione z v1 jako wolny tekst; `pythomation_v1.md`, `rpy.md`, `reframework.md`, `systemy/omni.md`, `crm_fix.md`, `crm_mobile.md` puste; `index.md` - spis plików z jednym zdaniem „czego dotyczy” i sekcja „Zasady ogólne” z „Nie traktuj dostępu do GIT-a jako wymaganego dostępu.”; `decodagents/knowledge.py` - klasa `KnowledgeBase(wiedza_dir)`: `index_text()`, `file_paths()` (ścieżki względne z `/`, bez `index.md`), `read(path)` (tylko z katalogu wiedzy, pusty plik = pusty tekst), brak katalogu → czytelny błąd; testy na `tmp_path`.
- **Sprawdzamy:** `python -m pytest tests/unit`. ✅ **M3**

### Faza D - Skan i graf

**Krok 15. Kontrakt technologii**
- **Funkcja:** rdzeń nie zna żadnego języka; autor UiPath i NICE pisze jedną klasę (R1-R4).
- **Robimy:** `technologies/base.py` - `Technology` z kontraktem z `plan.md`, sekcja 8 (wymagane metody rzucają `NotImplementedError` z nazwą metody; domyślne `find_units` i `prepare_code`; helper `read_file`), `EntryPoint`, `Unit`; ładowanie technologii z listy w configu (klasa `TechnologyLoader(config, root, files)` w `base.py`: import `decodagents.technologies.<nazwa>`, jedna klasa dziedzicząca po `Technology`, pierwsza z `detect() == True`; nieznana nazwa albo żadna technologia → czytelny błąd); `uipath.py`, `nice.py` - puste klasy z opisem potrzeb kontraktu (UiPath: punkty wejścia z `project.json`, `prepare_code` kompresujący XAML; NICE: do opisania przez autora); przenieś `tests/przyklady/python/`; `tests/unit/test_technology_contract.py` - sparametryzowany po technologiach z projektem przykładowym; na tym etapie Python jeszcze nie zaimplementowany (test w kroku 16).
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 16. Technologia Python**
- **Funkcja:** pewne fakty o kodzie Pythona: źródła, jednostki z liniami (kawałki, kontrola linii), punkty wejścia.
- **Robimy:** przenieś z v1 `technologies/python.py`: klasa `Python(Technology)` - `detect`, `is_source`, `find_units` (`ast`: funkcje, metody `Klasa.metoda`, klasy jako jednostki; wyciszony `SyntaxWarning`; błąd składni → `[]`), `find_entrypoints` (`if __name__ == "__main__"`, pliki wołane z `.bat`); `tests/unit/test_python.py` + test kontraktu dla Pythona.
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 17. `ProjectScanner` i klasy wymiany**
- **Funkcja:** mapa projektu bez modelu.
- **Robimy:** `decodagents/model.py` - `SourceFile` (ścieżka, rola, rozmiar, liczba linii, jednostki), `ProjectMap` (nazwa, katalog, technologia, pliki, punkty wejścia, pominięte: sekrety i puste pliki), `Plan` i `NoteResult` (pola według `plan.md`, sekcje 4 i 6.2; uzupełniane w krokach 19-20); przenieś z v1 `scanner.py`: klasa `ProjectScanner(config, root)` - `run()`: `_list_files` (`scan.ignore`, katalogi z `pyvenv.cfg`, `decodagents_notes/`) → `_detect_technology` → `_assign_roles` (sekret, kod, uruchamiający, konfiguracja, zależności, dokumentacja, inne) → `_read_units` → `_find_entrypoints` → `_build_map`; testy na `tests/przyklady/python/` i `tmp_path`.
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 18. Graf: stan, kontekst, węzeł `scan`**
- **Funkcja:** szkielet LangGraph, do którego dochodzą kolejne feature'y.
- **Robimy:** `state.py` (`RunState`: `project_map`, `plan`, `notes` z reducerem dopisującym, `questions` z reducerem, `problems`); `context.py` (`RunContext`: config, log, wiedza, katalog wyników, `ModelClient`, `PromptBuilder`, `Generation`); `graph.py` - `RunGraph(context)`: `run(project_root)` buduje graf `START → scan → END` i uruchamia go; węzeł `scan` = `ProjectScanner(...).run()`; `DecodagentsRun` uruchamia graf i wypisuje w podsumowaniu: technologię, liczbę plików według ról, punkty wejścia, pominięte sekrety; testy grafu.
- **Sprawdzamy:** `python -m pytest tests/unit`; `python main.py` na robotach 01k, 02, 03 - podsumowanie zgodne z oczekiwaniem (01k: `certs/client.pfx` tylko jako sekret, `test-venv` pominięty; 02: `run.bat` i dwa skrypty; 03: kilka modułów `src/`). ✅ **M4**

### Faza E - Notatki

**Krok 19. Planner** `[zgoda]`
- **Funkcja:** jedno wywołanie daje podsumowanie, framework, kolejność czytania i wiedzę dla każdego pliku (B9).
- **Robimy:** `prompts/planner/` (mapa bez kodu, `wiedza/index.md` w bloku ogólnym, lista ścieżek plików wiedzy, szablon `formaty/plan.md`); `agents/planner.py` - `Planner(context, project_map)`: `run()`: `_build_prompt_data` → `_generate_plan` (`Generation` z kontrolą dodatkową: podsekcja dla każdego pliku z notatką, ścieżki wiedzy istnieją, ścieżki plików istnieją, linia Framework) → `_read_plan` (linie `Framework`, `Wskazówka`, `Wiedza`, lista kolejności) → `_save_plan` (`_robocze/plan.md`) → `Plan`; węzeł `planner`; testy na udawanym modelu. Warianty do decyzji: ile mapy trafia do promptu przy dużym robocie.
- **Sprawdzamy:** `python -m pytest tests/unit`; przebieg na robocie 03 - użytkownik ocenia `_robocze/plan.md` (framework roboforge z `frameworki/roboforge.md`; OMNI i CRM przypisane plikom, które ich używają).

**Krok 20. `FileNote`: analiza jednego pliku** `[zgoda]`
- **Funkcja:** podstawowy produkt - notatka pliku w formacie z kroku 12.
- **Robimy:** `prompts/analyst/` (szablon notatki, kod z numerami linii po maskowaniu, jednostki z zakresami, rola pliku, podsumowanie i wskazówka z planu, framework z planu, wiedza przypisana plikowi, zasady: tylko fakty z kodu i wiedzy, źródło faktów z wiedzy, braki wiedzy w sekcji „Braki wiedzy”); `agents/file_note.py` - `FileNote` z metodami `_read_code`, `_select_knowledge`, `_write_note` (na razie bez kawałków), `_save_note` (nagłówek od kodu, „Brak.” w pustych sekcjach opcjonalnych, zapis `notatki/pliki/<ścieżka>.md`) i `NoteResult`; recenzja i kontrola linii jako puste miejsca w `run()` do kroków 23-24 (bez kodu na zapas - tylko kolejność w `run()` opisana w raporcie); testy na udawanym modelu (prompt zawiera tylko wiedzę przypisaną plikowi, nagłówek od kodu, „Brak.”).
- **Sprawdzamy:** `python -m pytest tests/unit`; wywołanie dla `raport.py` robota 02 (polecenie w raporcie) - porównanie z notatką wzorcową i z wzorcem v1 (`wzorce_v1\02\notatki\raport.py.md`).

**Krok 20a. Odchudzenie** `[zgoda]`
- **Funkcja:** logika v2 wyraźnie mniejsza niż w v1, zanim powstaną kolejne moduły - decyzje O1-O7 z `plan.md`, sekcja 13. Działanie programu poza usuniętymi funkcjonalnościami się nie zmienia.
- **Robimy:**
  1. `tests/logic_lines.py` - klasa `LogicCounter` z `run()` (miara z sekcji 13: logika na moduł i suma); wynik przed zmianami do raportu.
  2. **O1 - plan na robota:** `formaty/plan.md` (Podsumowanie, Framework, Wiedza; notatki `dev:` i stałe nazwy), `prompts/planner/`, `Planner` i `PlanCheck` (tylko linie `Framework` i `Wiedza`, ścieżki istnieją w `wiedza/`; tolerancja i zatrzymanie przy braku planu bez zmian), `Plan` (podsumowanie, framework, plik wiedzy frameworka, pliki wiedzy robota, tekst planu); `ProjectScanner` liczy kolejność czytania (punkty wejścia, potem pozostałe pliki z notatką według ścieżki) do `ProjectMap`; `FileNote._select_knowledge` - `wiedza/index.md` + pliki wiedzy robota; `prompts/analyst/` - bez wskazówki na plik, z zasadą „opisuj tylko to, czego dotyka ten plik”.
  3. **O2 - bez przekrojów:** usunięcie `formaty/przekroje.md`, `analysis.cross_input_chars` (config, `Config`, testy), wpisów w `formaty/README.md`; agenci `cross_writer`, `cross_merger` znikają z `llm.agents`.
  4. **O3 - bez `zuzycie.md`:** `RunLog` bez tabeli zużycia; linia na wywołanie w `run_log.txt` i suma tokenów i czasu do podsumowania; `ModelClient` dostosowany.
  5. **O4 - prosta walidacja configu:** zostają sprawdzenia z `plan.md`, sekcja 13 (O4); bez sprawdzania typów każdego klucza i nieznanych kluczy.
  6. **O5 - indeks bez modelu:** usunięcie `formaty/przeglad_indeksu.md`; `formaty/index.md` z sekcją „O projekcie” (podsumowanie planu, wstawia kod) zamiast „Przeglądu”; agent `index_writer` znika z `llm.agents`.
  7. **O6:** `Template.check_headings` bez kontroli kolejności i sekcji spoza szablonu.
  8. **O7:** krótkie podsumowanie przebiegu w `run.py`.
  9. **Budżety:** zrobione moduły w budżetach z sekcji 13 (szczególnie `planner.py` ≤ 150, `config.py` ≤ 150, `progress.py` ≤ 110, `llm.py` ≤ 110, `base.py` ≤ 70 - z zachowaniem `TechnologyLoader.create(name)` z kroku 20, `tools.py` ≤ 90, `formats.py` ≤ 180, `run.py` ≤ 80, `file_note.py` - obecny zakres w budżecie z zapasem na kroki 22-24).
  10. Testy dostosowane do zmian (łącznie z testem stałych nazw sekcji); `formaty/README.md` - tabela „co wymaga zmiany kodu” bez usuniętych sekcji.
  Propozycja do zgody: lista konkretnych cięć w każdym module (co znika, ile linii logiki) - przed kodem.
- **Sprawdzamy:** `python -m pytest tests/unit`; `python -m tests.logic_lines` - przed i po, każdy zmieniony moduł w budżecie; `python main.py` na robocie 03 - `_robocze\plan.md` w nowym formacie (framework roboforge, wiedza robota), podsumowanie krótkie, brak `zuzycie.md`; jednorazowe polecenie z kroku 20 dla `raport.py` robota 02 nadal działa.

**Krok 21. Notatki wszystkich plików równolegle**
- **Funkcja:** wszystkie pliki w jednym przebiegu; awaria jednego pliku nie przerywa całości (W15).
- **Robimy:** węzeł `file_note` przez `Send` (jeden obiekt `FileNote` na plik z rolą kod, konfiguracja, uruchamiający; bez sekretów i pustych plików), limit `llm.max_concurrency`; wyjątek pliku → `NoteResult` z błędem i wpis w logu; reducer `notes`; wyjaśnienie `Send` i reducera użytkownikowi; testy grafu (3 pliki, jeden rzuca wyjątek).
- **Sprawdzamy:** `python -m pytest tests/unit`; pełny przebieg robota 02 → komplet notatek w `notatki/pliki/`.

**Krok 22. Długie pliki po kawałkach**
- **Funkcja:** plik powyżej 1000 linii analizowany po kawałkach - **mechanizm z v1 bez zmian zachowania** (A3).
- **Robimy:** przenieś z v1 (`plan.md`, sekcja 9, wiersz `chunks.py`): `decodagents/chunks.py` - `CodeChunks(units, total_lines, chunk_lines)`: cięcie po granicach jednostek, bez granicy w zasięgu - w środku z zakładką 5 linii; w `FileNote._write_note`: kawałki z numerami bezwzględnymi, każdy kawałek dostaje cel, czynności i błędy poprzednich kawałków; `prompts/editor/` - redaktor scala notatki kawałków i wie o zakładce; bezpiecznik `max_file_size_kb` bez wywołania modelu; testy z v1 przepisane (podział `parametrize`, scalanie na udawanym modelu).
- **Sprawdzamy:** `python -m pytest tests/unit`; robot 02 z tymczasowo `chunk_lines: 150` (`przetwarzanie.py`, funkcja `run` ok. 370 linii) - użytkownik sprawdza, że scalona notatka nie gubi gałęzi; przywrócenie `chunk_lines: 1000`.

**Krok 23. Kontrola linii**
- **Funkcja:** funkcje i numery linii w notatkach są prawdziwe - przyszły model cytuje je jako dowód (U9).
- **Robimy:** przenieś z v1 `note_check.py`: klasa `LineReferenceCheck(units, total_lines)` z metodą `check(text)` (pozycje „Funkcji” istnieją w jednostkach z tolerancją 2 linii zakresu, odwołania `funkcja:linia` w zakresie funkcji, linie w granicach pliku, klasy jako jednostki); użycie w `FileNote` jako kontrola dodatkowa `Generation`; problemy, które zostały → `NoteResult`; testy z v1 przepisane.
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 24. Recenzja jednej rundy** `[zgoda]`
- **Funkcja:** notatka nie pomija istotnych czynności, wyjątków i ustawień (W4).
- **Robimy:** `prompts/reviewer/` (cały kod, notatka, kontekst projektu, ta sama wiedza; uwagi tylko o brakach i błędach merytorycznych, format `formaty/recenzja.md`); w `FileNote`: `_review_note` → `_apply_remarks` (plik bez kawałków - analityk pisze notatkę od nowa z uwagami; plik po kawałkach - redaktor nanosi uwagi bez kodu) → bez kolejnej recenzji; uwagi zapisane w `NoteResult` (z informacją „poprawka naniesiona”); testy na udawanym modelu (brak uwag - bez poprawki; uwagi - poprawka; plik po kawałkach - poprawka redaktorem).
- **Sprawdzamy:** `python -m pytest tests/unit`; przebieg robota 03 - użytkownik przegląda uwagi i poprawione notatki.

**Krok 25. `braki_wiedzy.md` i `uwagi_recenzji.md`**
- **Funkcja:** zespół widzi w jednym miejscu, czego brakuje w `wiedza/` i co recenzent poprawił (S2a, U8).
- **Robimy:** `decodagents/reports.py` - `NoteReports(context, notes)`: `run()`: `_collect_knowledge_gaps` (sekcja „Braki wiedzy” z każdej notatki przez `Template.cut_section`, pomija „Brak.”) → `_collect_review_remarks` (z `NoteResult`; pozycja z `remarks_applied = False` ma dopisek „poprawka nie naniesiona”, bo notatka została w wersji sprzed poprawki - decyzja użytkownika z kroku 24) → `_write_reports` (`notatki/braki_wiedzy.md`, `notatki/uwagi_recenzji.md`, z odsyłaczami do notatek); wołany tymczasowo na końcu grafu (w kroku 30 przez `IndexWriter`); testy.
- **Sprawdzamy:** `python -m pytest tests/unit`; przebieg robota 03 - `braki_wiedzy.md` wymienia OMNI i CRM (puste pliki wiedzy).

**Krok 26. Ocena notatek** `[zgoda]`
- **Funkcja:** punkt kontrolny przed plikami przekrojowymi.
- **Robimy:** pełne przebiegi robotów 01k, 02, 03; porównanie z `wzorce_v1` (kompletność czynności, błędów, ustawień, trafność; różnice formy są zamierzone); zestawienie w raporcie: czas, tokeny, problemy formy i linii, które zostały, uwagi recenzenta, braki wiedzy; propozycje zmian szablonu notatki, jeśli potrzebne (zmiana formatu = zgoda).
- **Sprawdzamy:** użytkownik ocenia notatki i decyduje, czy idziemy dalej. ✅ **M5**

### Faza F - Pliki przekrojowe i index

**Krok 27. Przebiegi: `FlowWriter`** `[zgoda]`
- **Funkcja:** opis przebiegu frameworka i transakcji albo całego uruchomienia robota bez frameworka (W7).
- **Robimy:** `prompts/flow_writer/` - jeden prompt z rodzajem przebiegu (`frameworku`, `transakcji`, `bez_frameworka`) i odpowiednim szablonem; wejście: fragmenty notatek według linii `źródła z notatek` w szablonie przebiegu (domyślnie Cel, Czynności, Błędy i wyjątki, Systemy i dostępy), w kolejności czytania ze skanera, plik wiedzy frameworka z planu, `wiedza/index.md`; `agents/flow_writer.py` - `FlowWriter(context, project_map, plan, notes_lst)`: `run()`: `_collect_fragments` → `_choose_flows` (framework z planu → dwa przebiegi; „brak” → `przebieg.md`) → `_write_flows` (`Generation`, kontrola nagłówków) → `_save_flows`; błąd jednego przebiegu nie blokuje drugiego (wpis w logu); węzeł `flows`; testy na udawanym modelu.
- **Sprawdzamy:** `python -m pytest tests/unit`; przebiegi robotów 01k, 03 (dwa pliki) i 02 (`przebieg.md`) - użytkownik ocenia, porównuje z wzorcami v1.

**Krok 28. *(usunięty - odchudzenie O2: bez `przekroje.md`)***

**Krok 29. Pytania kontrolne: `Examiner`**
- **Funkcja:** pytania z kodu z miejscem odpowiedzi - człowiek sprawdza w kilocode, czy wiedza w notatkach wystarcza (W9).
- **Robimy:** przenieś z v1 `agents/examiner.py` i prompt: `Examiner(context, project_map, source_file)` - 3 pytania z kodu pliku (bez notatki), kontrola miejsc (`Gdzie w kodzie: plik:linia` w badanym pliku i jego liniach) jako kontrola dodatkowa `Generation`; węzeł `examiner` przez `Send` (pliki z notatką), reducer `questions`; profil `small`; testy (kontrola miejsc `parametrize`, poprawka po złej linii, błąd modelu → brak części i wpis w logu).
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 30. `index.md`: `IndexWriter`**
- **Funkcja:** punkt wyjścia zestawu - mapa wszystkich wyników, bez wywołania modelu (W10, O5).
- **Robimy:** `agents/index_writer.py` - `IndexWriter(context, project_map, plan, notes_lst, questions_lst)`: `run()`: `_write_questions` (części egzaminatorów w kolejności czytania ze skanera → `notatki/pytania_kontrolne.md`) → `_write_reports` (`NoteReports`) → `_build_index` (nagłówek, O projekcie - podsumowanie planu, Jak czytać i Pliki wyników - stały tekst z szablonu, Kolejność czytania, Spis notatek z pierwszym zdaniem „Celu”, Drzewo plików z rolami, Pokrycie) → `_save`; węzeł `index` (zastępuje tymczasowe wołanie `NoteReports` z kroku 25); budżet logiki 120; testy.
- **Sprawdzamy:** `python -m pytest tests/unit`; przebieg robota 03 - na górze `decodagents_notes` tylko `index.md`, `starting_prompt.md`, `notatki/`; użytkownik czyta `index.md`.

**Krok 31. Pełny przebieg i porównanie z v1** `[zgoda]`
- **Funkcja:** komplet wyników v2 oceniony względem działającej wersji v1.
- **Robimy:** pełne przebiegi robotów 01k, 02, 03; zestawienie w raporcie (dla każdego robota): czas, tokeny i liczba wywołań v1 (z `wzorce_v1\...\_robocze\zuzycie.md`) i v2 (z podsumowania przebiegu i `run_log.txt`); porównanie treści (notatki, przebiegi, pytania, index; agregaty v1 nie mają odpowiednika - przekroje liczy przyszły model); lista różnic z oceną (zamierzone / do poprawy); instrukcja testu w kilocode: otworzyć sam `decodagents_notes` robota 03, wkleić `starting_prompt.md`, zadać pytania z `pytania_kontrolne.md` i kilka przekrojowych; poprawki - jako kroki 31a, 31b… po decyzji użytkownika. **Wykonane inaczej (zgoda użytkownika):** robot 03 na `medium`, 01k i 02 na `small`; bez testu w kilocode (instrukcja w raporcie kroku, do wykonania później); zestawienie w `dev_log/porownanie_v1_v2.md`.
- **Sprawdzamy:** użytkownik wykonuje test w kilocode i akceptuje wyniki. ✅ **M6**

### Faza G - Rozszerzalność i porządek

**Krok 32. Przepis dla autora technologii**
- **Funkcja:** kolega od UiPath i NICE dopisuje technologię sam, dotykając tylko configu, `wiedza/` i jednej klasy (R1).
- **Robimy:** `decodagents/technologies/README.md`: co dokładnie napisać (szkielet klasy), kontrakt (wymagane i opcjonalne metody, co zwracają, zachowanie domyślne), wymagania (R3), jak włączyć (lista w configu), jakie pliki dodać do `wiedza/` (technologia, framework), jak sprawdzić (przebieg na robocie, opcjonalnie projekt przykładowy i test kontraktu); **sucha próba w teście**: klasa-zabawka (np. pliki `.txt` jako kod) podstawiona przez `monkeypatch` przy ładowaniu technologii przechodzi skan i notatki na udawanym modelu - dowód, że reszta kodu się nie zmienia.
- **Sprawdzamy:** `python -m pytest tests/unit`; użytkownik czyta przepis.

**Krok 33. README projektu**
- **Funkcja:** nowa osoba uruchamia narzędzie i rozwija bazę wiedzy bez czytania kodu.
- **Robimy:** `README.md`: po co, instalacja (`venv`, `requirements.txt`), zmienne środowiskowe, uruchomienie (`python main.py <robot>`), co jest w wynikach i jak użyć ich w kilocode (`starting_prompt.md`), baza wiedzy (`wiedza/index.md`, dowolna forma plików, zasady ogólne, jak czytać `braki_wiedzy.md`), `probe_llm`, testy, odsyłacze do `formaty/README.md` i `technologies/README.md`.
- **Sprawdzamy:** użytkownik przechodzi README od zera w nowym oknie PowerShell.

**Krok 34. Przebieg kontrolny i rozmiar kodu**
- **Funkcja:** znany koszt, czas i rozmiar przed użyciem na docelowym komputerze.
- **Robimy:** pełne przebiegi robotów 01k, 02, 03; dobór `max_concurrency` i profili; zestawienie w raporcie: logika pakietu (`python -m tests.logic_lines`; cel ≤ ok. 2 150, budżety z `plan.md` sekcja 13), linie testów (cel: nie więcej niż kod), liczba węzłów grafu, klas wymiany, szablonów; porównanie z v1 (logika 3 334 tą samą miarą, 6 834 / 6 244 linii, 16 węzłów, 27 klas danych, 17 szablonów); propozycje uproszczeń, jeśli cel przekroczony (zmiany = zgoda). **Z kroku 31 (zgoda użytkownika):** po odchudzeniu rozważyć dołożenie `Punktów wejścia` i `Punktów frameworka` do `index.md` (ok. 6 linii) oraz linii podsumowania z liczbą notatek i plików bez notatki (ok. 3 linie w `run.py`); wymaga zmieszczenia się w celu ok. 2 150.
- **Sprawdzamy:** wszystkie przebiegi bez błędów; użytkownik akceptuje. ✅ **M7**

### Faza H - Wdrożenie i zamknięcie

**Krok 35. Wdrożenie**
- **Funkcja:** v2 działa na docelowym komputerze tak jak v1.
- **Robimy:** lista kroków w raporcie: ZIP gałęzi `v2` z GitHuba, `venv`, `requirements.txt`, zmienne środowiskowe z kluczem i adresem modelu, wartości profili modeli w configu, ścieżka `paths.wiedza` (jeśli wiedza poza repo), prawdziwe pliki wiedzy zespołu; `python -m tests.probe_llm` na profilach modeli; `python -m pytest tests/unit`; pełny przebieg na robocie docelowym i porównanie z `wzorce_v1` (robi użytkownik, inżynier przygotowuje listę punktów porównania); poprawki tylko konfiguracyjne (zmiany kodu = kroki 35a…).
- **Sprawdzamy:** komplet wyników na robocie docelowym; użytkownik akceptuje porównanie.

**Krok 36. Dokumentacja HTML**
- **Funkcja:** dokumentacja v2 w tym samym układzie co dokumentacja v1 (S9).
- **Robimy:** `docs/decodagents-dokumentacja.html` - na wzór `..\decodagents-v1\docs\decodagents-dokumentacja.html`: przegląd i uruchomienie, struktura projektu, przepływ z grafem, konfiguracja (każdy klucz), formaty, prompty, baza wiedzy, przepis technologii, przewodnik dewelopera (zasady obiektowe).
- **Sprawdzamy:** użytkownik otwiera plik w przeglądarce i akceptuje.

**Krok 37. Zamknięcie v2**
- **Funkcja:** v2 staje się wersją główną.
- **Robimy:** raport końcowy w `raport_wykonania.md` (wszystkie kamienie, liczby z kroku 34, decyzje); polecenia dla użytkownika: scalenie `v2` do `main`, tag `v2.0`, wypchnięcie, usunięcie `..\decodagents-v1` (`git worktree remove`), aktualizacja ZIP na docelowym komputerze.
- **Sprawdzamy:** użytkownik wykonuje polecenia; na GitHubie `main` = v2, tag `v2.0`. ✅ **M8**
