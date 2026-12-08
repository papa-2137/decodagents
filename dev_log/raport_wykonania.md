# decodagents v2 - raport wykonania

> Postęp względem `dev_log/plan_kroki.md` (kroki) i `dev_log/plan.md` (wymagania i ustalenia). Uzupełniany przez inżyniera po każdym kroku. Raport v1: `dev_log/v1/`.
> Legenda: ✅ zrobione · 🟡 w toku / częściowo · ⬜ nie zaczęte

## Podsumowanie

| Faza | Status |
|---|---|
| A - Fundament (kroki 1-6) | ✅ |
| B - Model, szablony i prompty (7-11) | 🟡 (krok 7 ✅) |
| C - Formaty i wiedza (12-14) | ⬜ |
| D - Skan i graf (15-18) | ⬜ |
| E - Notatki (19-26) | ⬜ |
| F - Pliki przekrojowe i index (27-31) | ⬜ |
| G - Rozszerzalność i porządek (32-34) | ⬜ |
| H - Wdrożenie i zamknięcie (35-37) | ⬜ |

Kamienie milowe: M1 szkielet (krok 6) ✅ · M2 model, szablony, prompty (11) ⬜ · M3 formaty i wiedza (14) ⬜ · M4 skan w grafie (18) ⬜ · M5 notatki (26) ⬜ · M6 komplet wyników i porównanie z v1 (31) ⬜ · M7 rozszerzalność i rozmiar kodu (34) ⬜ · M8 wdrożenie, dokumentacja, zamknięcie (37) ⬜

Stan po ostatnim kroku (krok 7): `python -m pytest tests/unit` → 114 passed (ostrzeżenia `DeprecationWarning` z pluginu `langsmith` - zostawione) · linie pakietu `decodagents/` → 1968 (z tego `config.py` 548, `tools.py` 197, `progress.py` 406, `output.py` 240, `run.py` 205, `llm.py` 362) plus `main.py` 31 · linie testów `tests/` → 1796 (z tego `fakes.py` 108, `test_llm.py` 406) · ocena rozmiaru: moduły z regułami stylu są ok. 1,4-2,0 razy dłuższe od odpowiedników z v1 (`config.py` 548 vs 295, `progress.py` 406 vs 250, `output.py` 240 vs 148, `tools.py` 197 vs 123 w `files.py`, `llm.py` 362 vs 182), więc cel rozmiaru kodu (M7) liczymy względem v1 z tą poprawką

---

## Kroki

<!-- Wzór wpisu:
### Krok N. Tytuł - ✅
- Co zrobione (pliki, klasy, najważniejsze metody).
- Przeniesione z v1 (pliki źródłowe) / napisane od nowa.
- Warianty przyjęte bez zgody (tryb mieszany) - także w tabeli decyzji.
- Odstępstwa od planu i powód.
- Testy: pliki testów, wynik pytest.
- Test użytkownika: wynik.
- Propozycja commita: „Krok N: …”
-->

### Krok 1. Start v2: szkielet katalogów - ✅
- Co zrobione: sprawdzony stan repo (gałąź `v2`, brak kodu v1, `dev_log/v1/` i `..\decodagents-v1` na miejscu); `decodagents/__init__.py`, `decodagents/agents/__init__.py` (docstring modułu), `decodagents/technologies/__init__.py` (pusty), `tests/__init__.py` (docstring), `tests/unit/__init__.py` (pusty); `.gitignore` - dopisane `decodagents_notes/`; `tests/unit/test_smoke.py` - jeden test importu trzech pakietów (do usunięcia w kroku 2).
- Przeniesione z v1 / napisane od nowa: napisane od nowa.
- Warianty przyjęte bez zgody: docstring modułu w `__init__.py` pakietów (zasada docstringów 12 z `AGENTS.md`); `tests/unit/__init__.py` pusty; test dymny z aliasami z podłogą (zasada kodu 3) i docstringiem funkcji testowej.
- Odstępstwa od planu: brak. Uwaga środowiskowa: inżynier pracuje w powłoce Linux (Python 3.10, bez pytest i bez langgraph/langchain) - składnię sprawdza przez `py_compile`, a pytest uruchamia użytkownik w `venv`; katalogi `__pycache__` po kontroli składni są ignorowane przez `.gitignore`.
- Testy: `tests/unit/test_smoke.py` - 1 passed.
- Test użytkownika: `git status -u` - tylko zamierzone pliki; `python -m pytest tests/unit` w aktywnym `venv` → 1 passed (Python 3.14.10, pytest 9.2.0) - OK.
- Propozycja commita: „Krok 1: szkielet katalogów, .gitignore i test dymny”

### Krok 2. `tools.py` - ✅
- Co zrobione: `decodagents/tools.py` - funkcje bezstanowe `read_text_safe` (BOM UTF-8/UTF-16 LE/BE, ścisły UTF-8, cp1250, zamiana złych bajtów, końce linii `\n`; `OSError` przepuszczany), `number_lines` (numery bezwzględne dla kawałków, `start`), `mask_secrets` (maskowana tylko grupa `wartosc`, numeracja linii zachowana), `safe_join` (błąd `ValueError` przy wyjściu poza `root`, także dla samego katalogu i ścieżki bezwzględnej); helpery z podłogą `_decode`, `_mask_value`, `_mask_match`. `tests/unit/test_tools.py` - testy przeniesione z v1 `test_files.py` (kodowania, numerowanie, maskowanie) plus testy `safe_join`. `tests/unit/test_smoke.py` usunięty (przez użytkownika - powłoka inżyniera nie ma prawa kasowania).
- Przeniesione z v1 / napisane od nowa: `read_text_safe`, `number_lines`, `mask_secrets` - z `files.py` (kod przepisany: nazwy pomocników z czasownikiem, stałe BOM wewnątrz funkcji); `safe_join` - na bazie `_is_inside` i `write_text` z `output.py` (nowy kształt); testy - z `test_files.py` i `test_output.py` (przypadki ścieżek).
- Warianty przyjęte bez zgody: `safe_join` zgłasza `ValueError` (w kroku 5 `OutputDir` opakuje go w swój czytelny błąd); `safe_join` odrzuca także sam katalog (jak v1); wzorce `secret_values` wpisane w teście na stałe (identyczne z `config.yaml` v1, sprawdzone) - test na wzorcach z `config.yaml` repo w kroku 3.
- Odstępstwa od planu: brak.
- Testy: `tests/unit/test_tools.py` - 28 testów (6 kodowań, bajty niedekodowalne, brak pliku, 2× numerowanie, 7 rodzajów sekretów, tekst bez sekretów, numery linii po maskowaniu, 3 ścieżki wewnątrz, 5 poza katalogiem, ścieżka bezwzględna). Inżynier uruchomił pytest na pakietach skopiowanych z `venv` użytkownika (z atrapami `exceptiongroup` i `tomli` poza repo): 29 passed.
- Test użytkownika: `python -m pytest tests/unit` → 28 passed (Python 3.14.10) - OK.
- Commit: `8e30c12` („Krok 2: tools.py - odczyt obcych plików, numerowanie, maskowanie sekretów, safe_join”) zawiera tylko `tools.py` i `test_tools.py`; pliki kroku 1 (`__init__.py`, `.gitignore`) poszły w osobnym commicie później - blok gitowy kroku 1 wymagał `test_smoke.py`, który był już usunięty. Treść bez zmian.
- Propozycja commita: „Krok 2: tools.py - odczyt obcych plików, numerowanie, maskowanie sekretów, safe_join”

### Krok 3. `config.yaml` i `config.py` - ✅
- Co zrobione: `config.yaml` (67 linii; sekcje `llm`, `paths`, `technologies`, `scan`, `analysis`; nazwy zmiennych środowiskowych zamiast wartości kluczy); `decodagents/config.py` - klasy `ConfigError` i `Config`: `Config(config_path)` w `__init__` tylko ustawia atrybuty, całą pracę robi `run()` (`_read_yaml`, `_read_llm`, `_read_paths`, `_read_technologies`, `_read_scan`, `_read_analysis`, `_check_agents_profiles`, `_resolve_paths`), a wspólne sprawdzenia (`_check_mapping`, `_check_keys`, `_check_text`, `_check_text_list`, `_check_int`) stoją na końcu klasy; `tests/unit/test_config.py` - 32 testy; reguły stylowania zapisane jako punkty 13-19 w `AGENTS.md` oraz w `architecture/standardy-programowania.md` (w projekcie na claude.ai też); z plików repozytorium usunięte odniesienia do konkretnych środowisk uruchomieniowych (zmiana środowiska to zmiana wartości w jednym `config.yaml`, użytkownik robi ją sam).
- Przeniesione z v1 / napisane od nowa: sprawdzenia kluczy, typów i wzorców sekretów - z `config.py` v1 (logika i komunikaty błędów), ale klasa przepisana od nowa (płaskie atrybuty zamiast zagnieżdżonych dataclass); wzorce `secret_values` skopiowane z v1; testy - z `test_config.py` v1 (przypadki błędów) plus nowe testy konfiguracji z repozytorium i maskowania wzorcami z `config.yaml` (obiecane w kroku 2).
- Warianty przyjęte bez zgody (tryb mieszany) - także w tabeli decyzji: patrz tabela niżej (wiersze „3”).
- Odstępstwa od planu: brak sekcji `pricing` - użytkownik zdecydował, że nie liczymy kosztów, tylko zużycie tokenów (to robi `RunLog`, krok 4).
- Testy: `tests/unit/test_config.py` - 32 testy (poprawny plik, ścieżki względne i bezwzględne, kolejność ról, błędy: brak pliku, zły YAML, brakujące i nieznane klucze, złe typy, liczby poniżej minimum, `true` jako liczba, zły wzorzec sekretu, agent bez profilu, config z repozytorium, maskowanie wzorcami z `config.yaml`). Razem z krokiem 2: 60 testów.
- Test użytkownika: `python -m pytest tests/unit` → 60 passed - OK.
- Propozycja commita: „Krok 3: config.yaml i Config - ustawienia sprawdzone na starcie, reguły stylowania”

### Krok 4. `progress.py` - `RunLog` - ✅
- Co zrobione: `decodagents/progress.py` - klasa usługowa `RunLog(output_dir, show_on_screen=True)`: `write(stage_name, message)` (linia `[gg:mm:ss] etap: tekst` do `notatki/_robocze/run_log.txt` i na ekran, plik zamykany po każdej linii), `write_error(stage_name, raised_error)` (linia `BŁĄD: Typ: treść` na ekranie i w pliku, traceback tylko w pliku), `measure_stage(stage_name)` (menedżer kontekstu: `start`, `koniec (X s)` albo `przerwany po X s` i przepuszczenie wyjątku), `record_usage(...)` (zgłoszenie jednego wywołania modelu: agent, model, długość promptu, tokeny wej./wyj., czas), `write_usage()` (tabela `notatki/_robocze/zuzycie.md` i linia `usage: ...` w logu); jedna blokada `RLock` chroni zapis linii, błędu z tracebackiem i dopisywanie zużycia; metody prywatne w kolejności wywołań, wspólne (`_prepare_working_dir`, `_append_to_file`, `_collect_field`) na końcu. `tests/unit/test_progress.py` - 13 testów.
- Przeniesione z v1 / napisane od nowa: logika z `progress.py` v1 (format linii, dopisywanie linia po linii, traceback, pomiar etapu, tabela zużycia) bez cennika i kosztów; klasa napisana od nowa (nazwy z czasownikiem, zużycie jako lista słowników, blokada, leniwe tworzenie katalogu); testy - z `test_progress.py` v1 (linie, etapy, błąd) plus nowe (ekran, zapisy z wielu wątków, tabela bez kosztu, agent z dwoma modelami, brak wywołań).
- Warianty przyjęte bez zgody (tryb mieszany) - także w tabeli decyzji: patrz tabela niżej (wiersze „4”).
- Odstępstwa od planu: brak. Linia podsumowania zużycia jest dopisywana do logu przez `write_usage` (w v1 składała ją osobna funkcja `usage_total_line`).
- Testy: `tests/unit/test_progress.py` - 13 testów (plik powstaje dopiero przy pierwszej linii, kolejność linii i zapis od razu, ekran włączony i wyłączony, etap, etap przerwany, błąd z tracebackiem, na ekranie tylko linia błędu, 8 wątków × 25 linii bez pomieszania, tabela zużycia, linia sumy w logu, agent z dwoma modelami, brak wywołań). Inżynier uruchomił pytest u siebie (z atrapami `exceptiongroup` i `tomli` poza repo): 73 passed.
- Test użytkownika: `python -m pytest tests/unit` → 73 passed (Python 3.14.10, pytest 9.2.0, 17 ostrzeżeń `langsmith`) - OK; polecenie `python -c` z `RunLog` - linie z godziną i polskimi znakami czytelne w PowerShellu, tabela `zuzycie.md` poprawna (kolumny w surowym tekście niewyrównane - tak ma być, Markdown wyrówna je przy wyświetlaniu).
- Propozycja commita: „Krok 4: progress.py - RunLog: linie postępu, czasy etapów, błędy, zużycie modeli”

### Krok 5. `output.py` - `OutputDir` - ✅
- Co zrobione: `decodagents/output.py` - klasa wyjątku `OutputError` i klasa usługowa `OutputDir(project_root)` z atrybutami `project_root`, `output_dir` (`<robot>/decodagents_notes`), `notes_dir` (`.../notatki`), `marker_file_path` (`.../notatki/.decodagents_output`); `prepare()` jako spis treści (`_check_project_root`, `_check_output_dir_is_ours`, `_create_notes_dir`, `_write_marker`, `_clear_notes_dir`, pomocniczo `_remove_entry`), `write_text(relative_path, text_to_write)` (przez `tools.safe_join`, podkatalogi, UTF-8, końce linii `\n`, zwraca pełną ścieżkę), `copy_starting_prompt(template_path)` (kopia szablonu na górę katalogu wyników jako `starting_prompt.md`). `tests/unit/test_output.py` - 15 testów.
- Przeniesione z v1 / napisane od nowa: logika z `output.py` v1 (znacznik, odmowa dla obcego katalogu, zapis znacznika przed czyszczeniem, komunikaty błędów, ochrona przed `..`) i kopiowanie pliku z `team_prompt.py` (bez podstawiania znaczników); klasa napisana od nowa, ze znacznikiem w `notatki/` zamiast na górze katalogu wyników; testy - z `test_output.py` v1 (nowy, pusty, ze znacznikiem, obcy, plik w miejscu katalogu, ścieżki poza katalogiem) plus nowe (wyniki starszej wersji ze znacznikiem na górze, brak katalogu robota, błąd czyszczenia, kopia szablonu).
- Warianty przyjęte bez zgody (tryb mieszany) - także w tabeli decyzji: patrz tabela niżej (wiersze „5”).
- Odstępstwa od planu: brak. Zamiast parametru `keep` z v1 (tryb `--od-notatek`) czyszczony jest cały katalog `notatki/` - tryb jest poza zakresem v2.
- Testy: `tests/unit/test_output.py` - 15 testów (nowy katalog ze znacznikiem, przejęcie pustego, ponowne przygotowanie czyści notatki i zostawia znacznik oraz pliki na górze, odmowa dla obcego katalogu bez kasowania, odmowa dla wyników starszej wersji, plik w miejscu katalogu, brak katalogu robota bez tworzenia czegokolwiek, błąd czyszczenia, zapis z podkatalogami i końcami `\n`, 3 ścieżki poza katalogiem, ścieżka bezwzględna, kopia szablonu bez zmian, brak szablonu). Inżynier uruchomił pytest u siebie (z atrapami `exceptiongroup` i `tomli` poza repo): 88 passed.
- Test użytkownika: `python -m pytest tests/unit` → 88 passed (Python 3.14.10, pytest 9.2.0, 17 ostrzeżeń `langsmith`) - OK; `prepare()` → zapis → `prepare()` zostawia na górze tylko `notatki`, a w niej sam znacznik - OK; cudzy katalog → `OutputError` z komunikatem o braku `notatki\.decodagents_output` i ścieżką, niczego nie usunięto - OK.
- Propozycja commita: „Krok 5: output.py - OutputDir: znacznik w notatkach, czyszczenie tylko własnego katalogu, bezpieczny zapis”

### Krok 6. `main.py` i `DecodagentsRun` - ✅ (M1)
- Co zrobione: `main.py` (skrypt bez funkcji: jeden argument pozycyjny - katalog robota; zła liczba argumentów → instrukcja użycia na ekranie błędów i kod 2; potem `DecodagentsRun(project_path).run()` i `sys.exit(kod)`); `decodagents/run.py` - `RunError` i `DecodagentsRun(project_path, config_path=None)`: `run()` zwraca kod wyjścia (0 sukces, 1 błąd, 130 Ctrl+C) i wywołuje po kolei `_check_project`, `_load_config` (config obok `main.py`), `_prepare_output` (`OutputDir.prepare()`), `_open_log` (`RunLog`), `_execute` (etap `main` z `_write_parameters`; Ctrl+C i nieoczekiwany błąd zamieniane na wpis w logu i kod wyjścia) i `_write_summary` (`write_usage()` oraz linia „gotowe” po sukcesie); błędy użytkownika na starcie (`RunError`, `ConfigError`, `OutputError`) to jedna linia `BŁĄD: ...` na ekranie błędów, bez tracebacku, zanim powstanie log. `tests/unit/test_run.py` - 7 testów, `tests/unit/test_main.py` - 4 testy.
- Przeniesione z v1 / napisane od nowa: z `main.py` v1 przeniesiona kolejność kroków, kody wyjścia 0/1/130, błędy startu jedną linią, traceback nieoczekiwanego błędu w logu i zapis zużycia na końcu (także po błędzie); bez `argparse` i opcji (`--project`, `--config`, `--wyniki`, `--tylko-skan`, `--od-notatek`); kod napisany od nowa jako klasa.
- Warianty przyjęte bez zgody (tryb mieszany) - także w tabeli decyzji: patrz tabela niżej (wiersze „6”).
- Odstępstwa od planu: kopia `starting_prompt.md` nie jest jeszcze wpięta w `_prepare_output` - szablon `formaty/starting_prompt.md` powstaje w kroku 13 (wtedy dopisujemy wywołanie `OutputDir.copy_starting_prompt`); graf (krok 18) wejdzie do etapu `main` w `_execute`.
- Testy: `tests/unit/test_run.py` - 7 testów (poprawny przebieg z configiem repo: kod 0, znacznik, log, `zuzycie.md`; ponowny przebieg nad wynikami poprzedniego; brak katalogu robota - jedna linia i nic nie powstaje; błędny config - jedna linia, katalog wyników nie powstaje; obcy katalog wyników - odmowa bez kasowania; nieoczekiwany błąd - traceback w logu, na ekranie jedna linia; Ctrl+C - kod 130). `tests/unit/test_main.py` - 4 testy jako osobny proces (brak argumentu i dwa argumenty → instrukcja i kod 2; zły katalog → jedna linia i kod 1; mały robot → kod 0, linia „gotowe”, znacznik i log). Inżynier uruchomił pytest u siebie (z atrapami `exceptiongroup` i `tomli` poza repo): 99 passed.
- Test użytkownika: `python -m pytest tests/unit` → 99 passed; `python main.py` → instrukcja i kod 2; zły katalog → `BŁĄD: Nie znaleziono katalogu robota: ...` i kod 1; robot 02 → dziewięć linii (start, robot, config, wyniki, agenci, technologie, koniec, zużycie: brak wywołań, gotowe), kod 0, w `decodagents_notes` pięć wpisów (`notatki`, znacznik, `_robocze`, `run_log.txt`, `zuzycie.md`); drugi przebieg na tym samym robocie - ten sam wynik - OK. **M1 osiągnięty.**
- Commity: krok 5 (`output.py`, `test_output.py`) poszedł dopiero razem z krokiem 6 - po commicie raportu kroku 5 pliki kodu zostały nieśledzone; osobny commit „Krok 5: ...” przed „Krok 6: ...”.
- Propozycja commita: „Krok 6: main.py i DecodagentsRun - przebieg programu, błędy bez tracebacku, log”

### Krok 7. `llm.py` - `ModelClient` i udawany model - ✅
- Co zrobione: `decodagents/llm.py` - `LlmError` i klasa usługowa `ModelClient(config, run_log)` (atrybuty `config`, `run_log`, `models_dic`, `models_lock`). `for_agent(agent_name)` zwraca klienta z profilu przypisanego agentowi w `llm.agents` (agent spoza configu → `LlmError` z listą agentów). `for_profile(profile_name)` tworzy klienta `ChatOpenAI` z modelem z profilu, kluczem i adresem ze zmiennych środowiskowych oraz tylko podanymi `params`; jeden klient na profil, tworzony przy pierwszym użyciu pod blokadą; profil spoza configu albo brak zmiennej środowiskowej → `LlmError` z nazwą profilu i zmiennej. `invoke(agent_name, messages, target)` zwraca tekst: pusta odpowiedź jest ponawiana raz, druga pusta kończy się błędem; `finish_reason` równy `length` lub `max_tokens` kończy się od razu błędem z końcówką odpowiedzi i podpowiedzią o `max_tokens`; wyjątek biblioteki zamienia się w `LlmError` z nazwą typu i treścią; każda próba to jedna linia logu pod etapem równym nazwie agenta, a każda odpowiedź (także pusta i ucięta) trafia do `RunLog.record_usage` z nazwą modelu z profilu. `tests/fakes.py` - `FakeChatModel` (prawdziwy `BaseChatModel` zwracający przygotowane odpowiedzi albo wynik funkcji, z licznikiem wywołań, ostatnimi wiadomościami i umownymi tokenami: znaki / 4). `tests/unit/test_llm.py` - 15 testów.
- Przeniesione z v1 / napisane od nowa: z `llm.py` v1 przeniesiona logika wywołania (jedno ponowienie pustej odpowiedzi, błąd uciętej odpowiedzi z końcówką, zamiana wyjątków biblioteki na `LlmError`, linia logu z promptem, tokenami, `finish_reason` i czasem, komunikaty o brakującej zmiennej) oraz `tests/fakes.py` i `tests/unit/test_llm.py`; kod napisany od nowa jako klasa (v1: funkcje `make_model`, `model_for_agent`, `invoke_text`). Zamiast `UsageStats` z v1 zużycie zapisuje `RunLog.record_usage` (krok 4).
- Warianty przyjęte bez zgody (tryb mieszany) - także w tabeli decyzji: patrz tabela niżej (wiersze „7”).
- Odstępstwa od planu: dodana metoda publiczna `for_profile` (plan wymieniał `for_agent` i `invoke`) - potrzebna `LlmProbe` w kroku 8, który wybiera model po nazwie profilu; `for_agent` jest jej cienkim opakowaniem.
- Testy: `tests/unit/test_llm.py` - 15 testów (klient z nazwą modelu, adresem ze zmiennej i `max_tokens` z profilu; parametr nieobecny w profilu nie jest ustawiany; ten sam obiekt dla tego samego profilu; brak zmiennej klucza i adresu - dwa przypadki; nieznany profil; `for_agent` bierze profil agenta; nieznany agent; poprawna odpowiedź z wiadomościami bez zmian i linią logu; ponowienie pustej odpowiedzi; dwie puste odpowiedzi; ucięcie dla `length` i `max_tokens`; błąd biblioteki; zużycie każdej odpowiedzi pod nazwą agenta i modelu). Sandbox inżyniera nie ma `langchain` (windowsowy venv z plikami natywnymi), więc logikę sprawdzono na zastępczych stubach `langchain` poza repo (114 passed); nazwy pól `ChatOpenAI` (`model_name`, `openai_api_base`, `max_tokens`) sprawdzone w kodzie biblioteki z venv użytkownika. Z prawdziwą biblioteką testy uruchomił użytkownik.
- Test użytkownika: `python -m pytest tests/unit/test_llm.py -q` i `python -m pytest tests/unit` (oczekiwane 15 i 114 passed) - potwierdzone słownie: „Przeszło”.
- Rozmiary: `llm.py` 362 linie (v1: 182), `tests/fakes.py` 108 (v1: 93), `tests/unit/test_llm.py` 406 (v1: 228); testy nieco większe od kodu (cel: nie większe) - każdy test ma bloki z komentarzami, a udawany model wymaga pomocniczych funkcji.
- Propozycja commita: „Krok 7: ModelClient i udawany model”

---

## Decyzje

| Krok | Decyzja | Warianty odrzucone | Kto (zgoda / tryb mieszany) |
|---|---|---|---|
| 1 | Docstring modułu w `decodagents/__init__.py`, `decodagents/agents/__init__.py` i `tests/__init__.py`; `technologies/__init__.py` i `tests/unit/__init__.py` puste | puste wszystkie `__init__.py` | tryb mieszany |
| 1 | Pytest w kroku sprawdza użytkownik w `venv`; inżynier kontroluje składnię `py_compile` | uruchamianie pytest w powłoce inżyniera (brak pakietów) | tryb mieszany |
| 2 | Po każdym kroku inżynier podaje gotowy blok poleceń git (dodawanie plików po nazwach, commit, push) do skopiowania; raport commitowany osobno co kilka kroków | sama treść commita; `git add -A` | zgoda (prośba użytkownika) |
| 2 | `safe_join` z `ValueError`, odrzuca także sam katalog | własny wyjątek w `tools.py`; dopuszczenie samego katalogu | tryb mieszany |
| 2 | Stałe BOM wewnątrz `_decode` (używa ich tylko ta funkcja); pomocniki z podłogą i czasownikiem (`_mask_value`, `_mask_match`) | stałe na poziomie modułu | tryb mieszany |
| 2 | Wzorce `secret_values` w teście wpisane na stałe do czasu powstania `config.yaml` | odczyt `config.yaml` v1 w teście | tryb mieszany |
| 3 | Ustawienia jako płaskie atrybuty `Config` (`llm_profiles_dic`, `llm_agents_dic`, `max_concurrency`, `knowledge_dir`, ...) | zagnieżdżone dataclassy jak w v1 (nowe klasy danych wymagają zgody) | zgoda (wariant A) |
| 3 | `Config.__init__` tylko ustawia atrybuty, całą pracę robi `run()` (spis treści), sprawdzenia pomocnicze prywatne i na końcu klasy | wczytywanie w `__init__`; osobna funkcja wczytująca w `tools.py` | tryb mieszany |
| 3 | Brak sekcji `pricing`: mierzymy tylko liczbę zużytych tokenów (`RunLog`, krok 4) | cennik w configu i liczenie kosztu jak w v1 | zgoda (decyzja użytkownika) |
| 3 | Minima sprawdzane tylko dla liczb; dla dostawcy modeli dozwolony wyłącznie `openai_compatible` | sprawdzanie zakresów górnych; lista dostawców otwarta | tryb mieszany |
| 3 | Agenci sprawdzani tylko pod kątem istnienia przypisanego profilu | sprawdzanie kompletu agentów (lista agentów dojdzie z feature'ami) | tryb mieszany |
| 3 | Wzorce `secret_values` skopiowane z v1 (dwa wyrażenia z grupą `wartosc`); ocena po M5 | nowe wzorce od zera | zgoda („na razie ok”) |
| 3 | Reguły stylowania 13-19 (docstringi, bloki z komentarzem i pustymi liniami, banery `run()`, opisowe nazwy, zmienne zamiast literałów w wywołaniach, osobne zmienne na wartości ze słowników, sufiksy `_dic`/`_lst`) zapisane w `AGENTS.md` i `architecture/standardy-programowania.md` | zasady tylko w rozmowie | zgoda (prośba użytkownika) |
| 3 | Z plików repozytorium usunięte odniesienia do konkretnych środowisk; wartości środowiskowe użytkownik przełącza sam w `config.yaml` | zostawienie odniesień w dokumentach | zgoda (prośba użytkownika) |
| 4 | Nazwy publicznych metod z czasownikiem: `write`, `write_error`, `measure_stage`, `record_usage`, `write_usage` | `error` i `stage` jak w v1 (zasada 5) | tryb mieszany |
| 4 | Zużycie jako lista słowników (po jednym na wywołanie), sumy liczone przy zapisie tabeli | klasa danych `UsageStats` w `model.py` (nowa klasa danych wymaga zgody); słownik z sumami aktualizowany przy każdym wywołaniu | tryb mieszany |
| 4 | Tabela bez kolumny kosztu: wiersz na agenta w kolejności pierwszego wywołania (kilka modeli jednego agenta w jednej komórce), wiersz `**razem**`; bez wywołań krótka informacja zamiast tabeli; linia `usage: ...` dopisywana do logu przez `write_usage` | kolumna kosztu; wiersz na parę agent-model | tryb mieszany (brak kosztów: zgoda z kroku 3) |
| 4 | Konstruktor `RunLog` nie dotyka dysku; katalog `notatki/_robocze` powstaje przy pierwszym zapisie | tworzenie katalogu w konstruktorze (jak w v1) | tryb mieszany |
| 4 | Jedna blokada `RLock` chroni zapis linii, błąd z tracebackiem i dopisanie zużycia | `Lock` (wymagałby osobnych metod bez blokady); brak blokady jak w v1 | tryb mieszany |
| 4 | `RunLog(output_dir)` zna układ `notatki/_robocze` (zgodnie z planem), tę samą wiedzę ma `OutputDir` (krok 5) - ocena w kroku 6 | `RunLog(working_dir)` | tryb mieszany |
| 4 | Ekran w testach sprawdzany przez podmianę `print` (monkeypatch) | `capsys` (notatki z v1) | tryb mieszany |
| 5 | Katalog jest „nasz”, gdy jest pusty (zostaje przejęty) albo ma znacznik w `notatki/`; niepusty bez znacznika, także wyniki starszej wersji ze znacznikiem na górze, daje `OutputError` i niczego nie kasuje | automatyczne czyszczenie wyników starszej wersji; uznanie za nasz katalogu bez `notatki/` | tryb mieszany |
| 5 | Czyszczony jest tylko katalog `notatki/` (znacznik zostaje); `index.md` i `starting_prompt.md` na górze nie są kasowane, tylko nadpisywane przy zapisie | czyszczenie całego katalogu wyników; parametr `keep` z v1 | tryb mieszany |
| 5 | Katalog robota musi istnieć - `OutputDir` go nie tworzy (błędna ścieżka nie zostawia katalogu wyników w przypadkowym miejscu) | tworzenie brakujących katalogów po drodze; sprawdzenie tylko w `DecodagentsRun` | tryb mieszany |
| 5 | `write_text` zamienia `ValueError` z `tools.safe_join` na `OutputError`; nie sprawdza, czy `prepare()` było wywołane (kolejność opisana w docstringu, pilnuje jej `DecodagentsRun`); błędy zapisu samego pliku (np. pełny dysk) nie są opakowywane | własny stan „przygotowany” i odmowa zapisu przed `prepare()`; opakowanie każdego `OSError` | tryb mieszany |
| 5 | `copy_starting_prompt` robi zwykłą kopię bez podstawiania `{nazwa_robota}` i `{data}`; brak szablonu to `OutputError` | podstawianie znaczników jak w v1; ostrzeżenie w logu zamiast błędu | tryb mieszany (plan: „bez znaczników”) |
| 5 | Układ katalogów (`decodagents_notes`, `notatki`, znacznik) zapisany w atrybutach `OutputDir` i niezależnie w `RunLog` (krok 4) - ocena w kroku 6 | przekazywanie `RunLog` katalogu roboczego z `OutputDir` | tryb mieszany |
| 6 | `main.py` jako skrypt bez funkcji (`if __name__ == "__main__"`), jeden argument pozycyjny; zła liczba argumentów → instrukcja użycia na ekranie błędów i kod 2 | funkcja `main()` w `main.py` (zasada „`DecodagentsRun` zamiast `main()`”); `argparse` z opcjami jak w v1 | tryb mieszany |
| 6 | `DecodagentsRun(project_path, config_path=None)`: drugi parametr opcjonalny, używany tylko w testach; domyślnie `config.yaml` obok `main.py` | tylko `DecodagentsRun(project_path)` (testy bez własnego configu); opcja `--config` w wierszu poleceń | tryb mieszany (plan: jeden parametr) |
| 6 | Kody wyjścia: 0 sukces, 1 błąd, 130 Ctrl+C, 2 błędne wywołanie; błąd użytkownika na starcie = jedna linia `BŁĄD: ...` na ekranie błędów, bez logu; nieoczekiwany błąd w trakcie = traceback w logu, na ekranie linia błędu i wskazanie pliku logu | traceback na ekranie; log zakładany przed sprawdzeniami | tryb mieszany |
| 6 | Własny wyjątek `RunError` w `run.py` dla błędnego katalogu robota | użycie `OutputError` (nazwa myląca); osobne sprawdzenie tylko w `OutputDir` | tryb mieszany |
| 6 | Etap `main` zapisuje w logu parametry przebiegu (robot, config, wyniki, agenci, technologie); `write_usage()` zawsze na końcu (także po błędzie), linia „gotowe” tylko po sukcesie | zapis zużycia tylko po sukcesie; brak parametrów w logu | tryb mieszany |
| 6 | Kopia `starting_prompt.md` wpięta w kroku 13 (dziś nie ma szablonu); graf dołączony do `_execute` w kroku 18 | kopia w kroku 6 z pustym lub tymczasowym szablonem | tryb mieszany |
| 6 | Testy `main.py` jako osobny proces (`subprocess`, wyjście w UTF-8); testy `DecodagentsRun` z podmianą `print` (osobny pomocnik w `test_run.py` i w `test_progress.py` - różne sygnatury, wspólne miejsce dopiero gdy pojawi się trzecie użycie) | `capsys`; wspólny moduł pomocniczy testów od razu | tryb mieszany |
| 7 | Metoda publiczna `for_profile` obok `for_agent`; `for_agent` to wyszukanie profilu agenta i wywołanie `for_profile` | tylko `for_agent` (diagnostyka modelu musiałaby obchodzić klasę); funkcja `make_model(profile)` jak w v1 | tryb mieszany (plan: `for_agent`, `invoke`) |
| 7 | Jeden klient modelu na profil, tworzony przy pierwszym użyciu pod blokadą (`models_dic`, `models_lock`); `ModelClient` wspólny dla agentów i wątków, a stan jednego wywołania tylko w zmiennych lokalnych `invoke` | klient tworzony przy każdym wywołaniu albo agencie (jak w v1); klient tworzony w konstruktorze (wymagałby zmiennych środowiskowych już przy starcie) | tryb mieszany |
| 7 | Profil modelu czytany jako słownik z `llm_profiles_dic`, bez klasy `LlmProfile` z v1 | klasa danych `LlmProfile` | tryb mieszany (nowa klasa danych wymaga zgody) |
| 7 | Tekst odpowiedzi i promptu z właściwości `message.text` biblioteki (skleja fragmenty typu `text`, pomija pozostałe) | własna funkcja `_message_text` z v1 | tryb mieszany |
| 7 | Limit prób (2) i powody ucięcia (`length`, `max_tokens`) jako zmienne lokalne `invoke`; ucięcie kończy się błędem bez ponowienia i jest sprawdzane przed pustą odpowiedzią (jak w v1) | ponawianie uciętej odpowiedzi; limit prób w configu | tryb mieszany |
| 7 | Linia logu o każdej próbie pod etapem równym nazwie agenta; zużycie zapisywane po każdej odpowiedzi (także pustej i uciętej); brak liczby tokenów w odpowiedzi to `?` w logu i 0 w zużyciu | funkcja `log` przekazywana do `invoke` jak w v1; zapis zużycia tylko po udanej odpowiedzi | tryb mieszany |
| 7 | `FakeResponse` z v1 usunięty: odpowiedź udawanego modelu to napis albo para `(tekst, finish_reason)`; pola `FakeChatModel` przemianowane na zasady stylu (`responses_lst`, `respond_function`, `calls_count`, `last_messages_lst`) | klasa danych `FakeResponse` | tryb mieszany (nowa klasa danych wymaga zgody) |
| 7 | Testy: config zastąpiony `SimpleNamespace` z profilami i agentami; udawany model wstawiany do `models_dic`; pomocnicze funkcje w pliku testowym | pełny `Config` wczytany z pliku w `tmp_path`; podmiana `ChatOpenAI` przez `monkeypatch` | tryb mieszany |
