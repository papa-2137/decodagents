# decodagents - kroki planu

Wymagania (W1-W14), ustalenia (U1-U19), wynik, przebieg, struktura, formaty, warstwa zespołu, kontrakt technologii, szkic `config.yaml` i otwarte sprawy: **`dev_log/plan.md`** - przeczytaj przed krokiem 1. Zasady: `AGENTS.md`. Postęp: `dev_log/raport_wykonania.md`.

Każdy krok: **Funkcja** (co i po co), **Robimy**, **Sprawdzamy**. Krok oznaczony **`[zgoda]`**: najpierw propozycja (warianty, pliki), potem czekasz na decyzję użytkownika. Pozostałe kroki: wariant rekomendowany, opis po fakcie w raporcie (tryb mieszany, `AGENTS.md`, sposób pracy pkt 2).

**Każdy krok kończy się zielonym `python -m pytest tests/unit`.** Krok, który dodaje lub zmienia logikę, dodaje lub zmienia testy w tym samym kroku (`AGENTS.md`, sekcja „Testy”). Po każdym kroku program działa.

Roboty testowe (poza repo, `C:\Users\jankiwoj_box\Documents\projects\claude\tests\`): **01** = `01_rpa_challange_roboforge` (roboforge; **tylko do odczytu** - wyniki zawsze przez `--wyniki ...\tests\wyniki\01`), **02** = `02_robot_bez_frameworku`, **03** = `03_robot_transakcje` (powstaje w kroku 18).

Podgląd poprzedników (tylko do odczytu, nie kopiujemy kodu): `development\doc-agents`, `development\dev-agents`. Framework roboforge (tylko do odczytu): `C:\Users\jankiwoj_box\Documents\projects\roboforge`.

---

Kamienie milowe: **M1** szkielet programu (krok 6) · **M2** dostęp do modelu (10) · **M3** formaty, wiedza i prompty (17) · **M4** mapa robotów 01-03 bez modelu (29) · **M5** notatki zaakceptowane (40) · **M6** poziomy 0-1: index, agregaty, prompt, szkielety przebiegów (45) · **M7** komplet wyników i decyzja o poziomie 2 (51) · **M8** rozszerzalność i dokumentacja (55) · **M9** działa na mieście i jest oceniony przez zespół (60).

Fazy: A Fundament (1-6) · B Dostęp do modelu (7-10) · C Formaty, wiedza i prompty (11-17) · D Mapa projektu bez modelu (18-29) · E Notatki (30-40) · F Mapa i agregaty (41-45) · G Przebiegi, synteza i pytania (46-51) · H Rozszerzalność i dokumentacja (52-55) · I Miasto (56-60).

---

### Faza A - Fundament

**Krok 1. `.gitignore`, README, szkielet katalogów**
- **Funkcja:** repozytorium gotowe do pierwszego commita; bez `.gitignore` do repo trafiłby venv albo klucze.
- **Robimy:** `.gitignore` (szablon Pythona + `venv/`, `*.pfx`, `*.p12`, `*.pem`, `*.key`, `*.crt`, `.env*`, `Thumbs.db`, `desktop.ini`, `~$*`, `.pytest_cache/`); `README.md` - jedno zdanie o projekcie (rozbudowa w kroku 54); pusty `requirements.txt`; pakiet `decodagents/__init__.py`; `tests/__init__.py`, `tests/unit/` (pusty `__init__.py`); sprawdzenie, że `AGENTS.md` i `dev_log/` są na miejscu.
- **Sprawdzamy:** `git status` pokazuje tylko zamierzone pliki, `venv/` jest ignorowany.

**Krok 2. venv, pierwsze biblioteki i pierwszy test**
- **Funkcja:** środowisko Pythona 3.14 z biblioteką do configu (PyYAML) i do testów (pytest); potwierdzenie, że testy uruchamiają się z katalogu głównego i widzą pakiet `decodagents`.
- **Robimy:** `python -m pip install --upgrade pip`; `pip install pyyaml pytest`, dopisanie do `requirements.txt`; `tests/unit/test_smoke.py` z jednym testem importującym `decodagents` (usuwany w kroku 3). Krótkie wyjaśnienie pytest dla użytkownika: jak wykrywa testy, co robi `assert`, jak czytać raport.
- **Sprawdzamy:** `python --version` → 3.14.x; `python -m pytest tests/unit` → 1 passed.

**Krok 3. `config.yaml` + `config.py`** `[zgoda]`
- **Funkcja:** jedno miejsce ustawień z przełączaniem Kwadrat/miasto; ten krok ustala też wzorzec wszystkich kolejnych testów (pierwszy prawdziwy test pytest).
- **Robimy:** `config.yaml` z sekcjami `llm` (profile `small`, `medium` z liniami miejskimi, przypisanie agentów) i `paths` (szkic w `plan.md`, sekcja 10; pozostałe sekcje dochodzą w swoich krokach); `config.py`: `load_config(path)` → `@dataclass`-y albo słownik (warianty do decyzji), ścieżki względne od położenia configu, sprawdzenie: agent wskazuje istniejący profil, wymagane klucze profilu są obecne - czytelny błąd z listą dozwolonych wartości; `tests/unit/test_config.py` (poprawny config z `tmp_path`, zły profil agenta, brak klucza, ścieżki względne). Usunięcie `test_smoke.py`.
- **Sprawdzamy:** `python -m pytest tests/unit`; użytkownik czyta `test_config.py` i potwierdza, że taki styl testów mu odpowiada.

**Krok 4. Katalog wyników: `output.py`**
- **Funkcja:** bezpieczny zapis w cudzym katalogu (reguła 14): nigdy nie kasujemy czegoś, co nie jest nasze.
- **Robimy:** `prepare_output_dir(path)` - utworzenie z plikiem-znacznikiem `.decodagents_output`, czyszczenie tylko katalogu ze znacznikiem, katalog bez znacznika → błąd, sprawdzenie prawa zapisu na starcie; `write_text(relative_path, text)` - zapis w UTF-8 z tworzeniem podkatalogów (np. `notatki/common/x.py.md`), ochrona przed wyjściem poza katalog wyników (`..`); testy na `tmp_path` (nowy katalog, ponowne czyszczenie, katalog obcy, ścieżka z `..`).
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 5. Postęp i log przebiegu: `progress.py`**
- **Funkcja:** każde uruchomienie zostawia ślad od pierwszej minuty (lekcja z dev-agents, gdzie log doszedł późno): linie postępu na ekranie i w `_robocze/run_log.txt`.
- **Robimy:** linia `[godzina] etap: tekst`; zapis do pliku z opróżnieniem bufora po każdej linii (przerwany przebieg zostawia plik); pomiar czasu etapu (początek, koniec, czas); zapis tracebacku błędu; zwykły zapis do pliku, bez modułu `logging`; testy (format linii, plik po przerwaniu, traceback).
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 6. `main.py`**
- **Funkcja:** punkt wejścia uruchamiany z PowerShella - spis treści programu.
- **Robimy:** `argparse`: `--project` (wymagany), `--config` (domyślnie `config.yaml` obok `main.py`), `--wyniki` (domyślnie `<project>/decodagents_notes`), `--tylko-skan`, `--od-notatek` (na razie komunikat „jeszcze niedostępne”); wczytanie configu, przygotowanie katalogu wyników, log, podsumowanie na końcu; czytelne błędy (brak katalogu projektu, zły config) bez tracebacku na ekranie (traceback w logu).
- **Sprawdzamy:** `python main.py --project <robot 02>` → katalog `decodagents_notes` ze znacznikiem i `_robocze/run_log.txt`; uruchomienie spoza katalogu repo działa; `--project` nieistniejący → czytelny błąd. ✅ **M1**

### Faza B - Dostęp do modelu

**Krok 7. Biblioteki modelu**
- **Funkcja:** klient modeli w protokole OpenAI, używany na Kwadracie i na mieście.
- **Robimy:** `pip install langchain-core langchain-openai`, dopisanie do `requirements.txt`.
- **Sprawdzamy:** `python -c "import langchain_openai"`.

**Krok 8. `llm.py` i udawany model**
- **Funkcja:** jedyne miejsce tworzenia modeli i jedno wspólne wywołanie dla wszystkich agentów: tekst albo czytelny błąd.
- **Robimy:** `make_model(profile)` - `ChatOpenAI` z `base_url`, klucz i adres ze zmiennych środowiskowych (brak → błąd z nazwą zmiennej), tylko podane `params`; `model_for_agent(config, agent)`; `invoke_text(model, messages, log, target)` - zwraca tekst; pusta odpowiedź → jedno ponowienie; ucięcie na limicie (`finish_reason`) → błąd z końcówką odpowiedzi i podpowiedzią o `max_tokens`; każde wywołanie do logu (agent, cel, znaki promptu, tokeny wejścia i wyjścia, `finish_reason`, próba, czas); `tests/fakes.py` - `FakeChatModel` (gotowa odpowiedź albo funkcja od wiadomości, licznik wywołań, ostatnie wiadomości, symulacja ucięcia i pustej odpowiedzi); testy z `monkeypatch` dla zmiennych środowiskowych.
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 9. `tests/probe_llm.py`**
- **Funkcja:** diagnostyka endpointu na Kwadracie i na mieście - pierwsza rzecz po przerzuceniu kodu.
- **Robimy:** `python -m tests.probe_llm --profile <nazwa>`: proste wywołanie, system + user, długa odpowiedź Markdown według krótkiego szablonu (czy forma przetrwała, czy nie ucięło), tokeny i czas; podsumowanie OK/BŁĄD z podpowiedzią; bez testów structured output. Plik nie zaczyna się od `test_`, więc pytest go nie zbiera.
- **Sprawdzamy:** `python -m tests.probe_llm --profile small` i `--profile medium` na Kwadracie.

**Krok 10. Zużycie tokenów i koszt**
- **Funkcja:** wiadomo, ile kosztuje i ile trwa przebieg - podstawa decyzji o profilach i o egzaminatorze (O4).
- **Robimy:** zbieranie danych z `invoke_text` per agent (wywołania, tokeny, czas, największy prompt); sekcja `pricing` w configu (opcjonalna); `_robocze/zuzycie.md` (tabela) i podsumowanie w konsoli na końcu przebiegu; testy na udawanym modelu.
- **Sprawdzamy:** `python -m pytest tests/unit`; `probe_llm` dopisuje zużycie do swojego podsumowania. ✅ **M2**

### Faza C - Formaty, wiedza i prompty

**Krok 11. Format notatki: `formaty/notatka.md`** `[zgoda]`
- **Funkcja:** kontrakt całego projektu - z tego formatu korzystają analityk, recenzent, kontrola formy, agregaty, indeks i przyszły model. Zmiana później kosztuje dużo, więc zatwierdzamy go teraz.
- **Robimy:** szablon według `plan.md`, sekcja 6.1: nagłówek pisany przez kod (`Plik:`, `Zakres:`, `Punkty frameworka:`, `Wygenerowano:`), sekcje pisane przez model, pod każdą komentarz `<!-- wymagane | opcjonalne: instrukcja -->`; **składnia linii czytanych przez kod** (`- Czyta:`, `- Zapisuje:`, `- System:`, `- Pewność:`, ustawienia, błędy z rodzajem biznesowy/techniczny, terminy, odwołania do bazy wiedzy `(źródło: baza wiedzy, X)`); `formaty/README.md` - spis szablonów, kto pisze każdy plik, wskazanie `decodagents/model.py` jako miejsca struktur w pamięci; **notatka wzorcowa** napisana ręcznie dla `raport.py` robota 02 w `tests/przyklady/notatki/raport.py.md`. Warianty do decyzji: nazwy i kolejność sekcji, składnia linii (np. tabela czy lista).
- **Sprawdzamy:** użytkownik zatwierdza szablon i notatkę wzorcową.

**Krok 12. `formats.py`, część 1: szablon i kontrola formy**
- **Funkcja:** jedna implementacja reguły „formaty w jednym miejscu” - kod zna sekcje tylko z szablonu.
- **Robimy:** `load_template(name)` → sekcje w kolejności z wymagalnością i instrukcją; `split_sections(text)` → nagłówek i sekcje dokumentu; `check_form(text, template)` → lista problemów (brak wymaganej sekcji, sekcja spoza szablonu, zła kolejność, pusta wymagana sekcja, linia o złej składni w sekcjach czytanych przez kod); `template_for_prompt(name)` - szablon do wklejenia w prompt (bez komentarzy technicznych albo z nimi - do decyzji w raporcie); testy na notatce wzorcowej i jej zepsutych kopiach (`parametrize`).
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 13. `formats.py`, część 2: wpisy i scalanie**
- **Funkcja:** kod wyciąga z notatek dane do agregatów i scala notatki kawałków długich plików bez modelu.
- **Robimy:** `extract_entries(note_text)` → wpisy `@dataclass` (zasoby czytane i zapisywane z plik:linia, systemy, ustawienia, błędy z rodzajem, terminy, funkcje z zakresami); `merge_notes(notes)` - scalenie notatek tego samego pliku sekcja po sekcji (listy dopisywane, numeracja czynności ciągła, `Cel` złożony z celów kawałków); testy na notatce wzorcowej i dwóch kawałkach.
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 14. Pozostałe formaty** `[zgoda]`
- **Funkcja:** komplet kontraktów dla wszystkich plików, zanim powstaną agenci i kod, który je pisze.
- **Robimy:** szablony w `formaty/` według `plan.md`, sekcja 6.2: `plan.md`, `recenzja.md`, `index.md`, `dane.md`, `bledy.md`, `ustawienia.md`, `slowniczek.md`, `przebieg_frameworku.md`, `przebieg_transakcji.md`, `przebieg.md`, `przeglad.md`, `pytania_kontrolne.md`, `wiedza.md` (nagłówek: `Rodzaj:`, `Kiedy użyć:`, `Rozpoznanie:`, `Pliki frameworka:`), `wiedza_frameworku.md` (`Cykl życia`, `Punkty rozszerzenia` z zakresem przebieg/transakcja/błąd, `Transakcja`, `Wyjątki`); aktualizacja `formaty/README.md`; testy: każdy szablon wczytuje się przez `load_template`.
- **Sprawdzamy:** użytkownik zatwierdza szablony; `python -m pytest tests/unit`.

**Krok 15. Przykładowa warstwa zespołu** `[zgoda]`
- **Funkcja:** działający przykład warstwy zespołu na Kwadracie - materiał dla wiedzy (krok 16), promptów (17), robota 03 (18) i notatek (faza E).
- **Robimy:** `zespol/README.md` (szkic, pełna wersja w kroku 53); `zespol/uwagi/wszyscy.md` z uwagą „Nie traktuj dostępu do GIT-a jako wymaganego dostępu.”; `zespol/prompt_kilocode.md` - szkic promptu dla przyszłego modelu (W7) ze znacznikami `{nazwa_robota}`, `{data}`; `zespol/wiedza/frameworki/roboforge.md` - **szkic z kodu roboforge** (`roboforge/processing/flow.py`, `_worker.py`, `README.md`): cykl życia (`initialization` → `get_data` → `automation_process` dla każdej transakcji → `end_process`, `on_error` przy błędzie), punkty rozszerzenia z zakresem, transakcja (element listy słowników z `get_data`), wyjątki (`BusinessRuleException` a błąd techniczny, ponowienia), `Rozpoznanie:` (np. `import roboforge`, `from roboforge`); `zespol/wiedza/systemy/omni.md` i `crm.md` - fikcyjne opisy logowania i dostępów dopasowane do robota 03 (z `Rozpoznanie:`); `wiedza/python.md` (rdzeń); sekcja `team` w configu.
- **Sprawdzamy:** użytkownik zatwierdza `roboforge.md` (O6) i prompt dla kilocode.

**Krok 16. Baza wiedzy: `knowledge.py`**
- **Funkcja:** zespół rozszerza wiedzę samymi plikami Markdown (W10); kod wie z nagłówków, czego dotyczy każdy plik.
- **Robimy:** wczytanie `wiedza/` z rdzenia i `zespol/wiedza/` (plik zespołu o tej samej nazwie zastępuje plik rdzenia); nagłówki według `formaty/wiedza.md`; kontrola formatu (brak `Rodzaj:` albo `Kiedy użyć:`, framework bez sekcji z `formaty/wiedza_frameworku.md`) → czytelny błąd z nazwą pliku na starcie; spis dla plannera; dla frameworka - punkty rozszerzenia z zakresem i wzorce plików frameworka jako dane; `match_patterns(text)` - które pliki wiedzy pasują do tekstu (wzorce `Rozpoznanie:`) z numerami linii; testy na plikach w `tmp_path` i na przykładowej warstwie zespołu.
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 17. Prompty: `prompts.py`**
- **Funkcja:** prompty bazowe oddzielone od uwag zespołu (W11); zespół zmienia zachowanie agentów jednym plikiem.
- **Robimy:** `pip install jinja2` (+ `requirements.txt`); `build_messages(agent, data)` - `system.md` + doklejone uwagi `zespol/uwagi/wszyscy.md` i `zespol/uwagi/<agent>.md` w znaczniku `<uwagi_zespolu>` z informacją o pierwszeństwie (puste pliki → brak znacznika); `user.md` przez Jinja2 ze `StrictUndefined`; brakujący prompt → czytelny błąd; testy (uwagi doklejone, brak uwag, brak zmiennej w szablonie → błąd).
- **Sprawdzamy:** `python -m pytest tests/unit`. ✅ **M3**

### Faza D - Mapa projektu bez modelu

**Krok 18. Robot testowy 03: `03_robot_transakcje`**
- **Funkcja:** materiał, którego brakuje robotom 01 i 02: roboforge z prawdziwym podziałem na przebieg i transakcje, systemy z bazy wiedzy (OMNI, CRM), błędy biznesowe i techniczne, kilka modułów i plik konfiguracyjny. Reguły stylu z `AGENTS.md` go **nie dotyczą** - to materiał testowy.
- **Robimy:** `C:\Users\jankiwoj_box\Documents\projects\claude\tests\03_robot_transakcje\`: `main.py` z klasą dziedziczącą po workerze roboforge (`initialization` loguje do OMNI i CRM, `get_data` czyta zgłoszenia z pliku Excel albo CSV, `automation_process` obsługuje jedno zgłoszenie z kilkoma wariantami i `BusinessRuleException` dla złych danych, `end_process` zamyka systemy i zapisuje raport, `on_error` z ponowieniem); `src/omni_page.py`, `src/crm_api.py` (atrapy z adresami zgodnymi z `Rozpoznanie:` z kroku 15), `src/reguly.py` (logika biznesowa, wywoływana tylko z transakcji), `src/raport.py` (wywoływany tylko z `end_process`), `src/wspolne.py` (używany w obu zasięgach), `config.yml`, `run.bat`, `requirements.txt` z `roboforge`; razem ok. 400-700 linii. Robot nie musi być uruchamiany (roboforge nie jest instalowany), ale musi być poprawny składniowo i realistyczny.
- **Sprawdzamy:** `python -m py_compile` dla każdego pliku (polecenie w raporcie); użytkownik ogląda strukturę.

**Krok 19. Odczyt obcych plików: `files.py`**
- **Funkcja:** jedna funkcja do czytania plików analizowanego projektu - problemy kodowań nie wracają w każdym module.
- **Robimy:** `read_text_safe(path)`: BOM (UTF-8, UTF-16 LE/BE), bez BOM ścisły UTF-8, potem cp1250, na końcu UTF-8 z zamianą złych bajtów; końce linii `\n`; `number_lines(text, start=1)` - numerowanie linii dla modelu (numery bezwzględne także dla kawałków); testy z `parametrize` na plikach w `tmp_path` (przykład z rozmowy z 2026-12-03).
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 20. Maskowanie sekretów**
- **Funkcja:** hasła i tokeny wpisane w kod lub config robota nie trafiają do modelu (reguła 15).
- **Robimy:** sekcja `scan.secret_files` i `scan.secret_values` w configu; `mask_secrets(text, patterns)` w `files.py` - zamiana wartości na `***` z zachowaniem numeracji linii; testy (hasło w stałej, w YAML, w napisie połączenia; tekst bez sekretów bez zmian).
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 21. Struktury danych: `model.py`** `[zgoda]`
- **Funkcja:** jedno miejsce struktur w pamięci, przekazywanych między skanerem, agentami i kodem składającym wyniki.
- **Robimy:** decyzja O5 (`@dataclass` czy Pydantic - rekomendacja: `@dataclass`); klasy: `FileEntry` (ścieżka, rola, rozmiar, technologia, czy framework), `Unit` (nazwa, linie), `References` (pliki, pakiety), `KnowledgeMatch` (plik wiedzy, plik projektu, linie), `Hook` (punkt rozszerzenia, zakres, plik, jednostka), `ProjectMap` (nazwa, katalog, technologia, framework, pliki, jednostki, odwołania, punkty wejścia, punkty frameworka, dopasowania wiedzy, kolejność czytania, zasięgi), `Plan` (podsumowanie, wskazówki, pliki wiedzy); wpis w `formaty/README.md`; testy tworzenia i wartości domyślnych.
- **Sprawdzamy:** użytkownik zatwierdza; `python -m pytest tests/unit`.

**Krok 22. Kontrakt technologii**
- **Funkcja:** rdzeń nie zna żadnego języka (W9); kolega od UiPath dopisze technologię bez dotykania reszty.
- **Robimy:** `technologies/base.py` - klasa `Technology` z docstringiem-kontraktem (`plan.md`, sekcja 8): metody wymagane (`NotImplementedError`) i opcjonalne (odpowiedź „brak danych”), zasada 40 linii; `technologies/__init__.py` - słownik `TECHNOLOGIES = {"python": ..., "uipath": ..., "nice": ...}` i `detect_technology(root, files)`; `uipath.py`, `nice.py` - puste klasy z opisem, czego potrzebuje kontrakt w tej technologii (np. punkty rozszerzenia REFramework jako pliki workflow, kompresja XAML w `prepare_code`); `tests/przyklady/python/` - mini robot (5-6 plików: punkt wejścia, worker roboforge, moduł pomocniczy, config, `.bat`); `tests/unit/test_technology_contract.py` - sparametryzowany po słowniku, pomija technologie bez projektu przykładowego (na razie Python nie jest jeszcze zaimplementowany - test oczekuje `NotImplementedError` do kroku 23).
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 23. `python.py`: wykrycie, źródła, jednostki, punkty wejścia**
- **Funkcja:** pewne fakty o kodzie Pythona: które pliki są kodem, gdzie są funkcje (dla podziału długich plików i kontroli linii w notatkach), skąd robot startuje.
- **Robimy:** `detect`, `is_source`; `units` przez `ast` (funkcje i metody `Klasa.metoda` z zakresami linii; wyciszony `SyntaxWarning`; błąd składni → „brak danych”); `find_entrypoints` (`if __name__ == "__main__"`, pliki wywoływane z `.bat`); testy na `tests/przyklady/python/` i na plikach w `tmp_path` (błąd składni, ścieżka Windows w zwykłym napisie).
- **Sprawdzamy:** `python -m pytest tests/unit` (w tym test kontraktu dla Pythona).

**Krok 24. `python.py`: odwołania**
- **Funkcja:** graf zależności między plikami - podstawa kolejności czytania i zasięgów przebieg/transakcja.
- **Robimy:** `references` - importy rozwiązane do plików projektu (także względne i pakiety z `__init__.py`) oraz pakiety zewnętrzne; testy na projekcie przykładowym.
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 25. `python.py`: punkty frameworka i kod dla modelu**
- **Funkcja:** technologia wskazuje, gdzie robot implementuje punkty rozszerzenia frameworka (U12); kod trafia do modelu w ustalonej postaci.
- **Robimy:** `find_hooks(root, files, hook_names)` - metody o nazwach z pliku wiedzy frameworka w klasach robota (np. `MinimalWebWorker.automation_process` w robocie 01) → plik, jednostka, linie; `prepare_code` - numerowane linie (domyślna implementacja w `base.py`, Python jej nie nadpisuje, jeśli nie trzeba); testy na projekcie przykładowym z nazwami z `zespol/wiedza/frameworki/roboforge.md`.
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 26. Skaner, część 1: pliki i role**
- **Funkcja:** lista plików projektu z rolami - bez śmieci (venv, wyniki poprzedniego przebiegu) i bez treści sekretów.
- **Robimy:** sekcja `scan` w configu (`ignore`, `roles`); `scanner.py`: lista plików z pominięciem katalogów z `ignore`, **każdego katalogu z `pyvenv.cfg`** (robot 01 ma `test-venv`), katalogu wyników (nasz i `dev_agents_doc` poprzednika - na liście `ignore`); role: source (technologia), config, launch, dependency, doc, secret (tylko metadane), other; testy na `tmp_path`.
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 27. Skaner, część 2: technologia, wiedza, framework**
- **Funkcja:** mapa projektu kompletna bez modelu: co to za technologia, jaki framework, jakie systemy, które pliki pominąć, gdzie są punkty frameworka.
- **Robimy:** wykrycie technologii; dopasowania bazy wiedzy (`knowledge.match_patterns`) dla każdego pliku z numerami linii; framework = plik wiedzy `Rodzaj: framework` z dopasowaniem; pliki pasujące do `Pliki frameworka:` oznaczone jako framework i pomijane w analizie; jednostki, odwołania, punkty wejścia, punkty frameworka (`find_hooks` z nazwami z pliku wiedzy); `build_project_map(config, root, knowledge)` → `ProjectMap`; testy na projekcie przykładowym.
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 28. Graf zależności i zasięgi: `dependencies.py`**
- **Funkcja:** rozdział przebiegu frameworka i transakcji liczony kodem (U12): każdy plik procesu wie, czy działa raz na przebieg, w każdej transakcji, czy w obu.
- **Robimy:** krawędzie między plikami procesu; kolejność czytania (od punktów wejścia w głąb, bez powtórzeń); zasięg: osiągalne z punktów `transakcja` → transakcja, z punktów `przebieg` → przebieg, z obu → oba, nieosiągalne → brak; bez frameworka wszystko `brak`; testy na małych grafach (`parametrize`) i na projekcie przykładowym.
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 29. Mapa w wynikach i tryb `--tylko-skan`**
- **Funkcja:** człowiek widzi mapę projektu przed wydaniem pieniędzy na model; pierwszy przegląd skanera na prawdziwych robotach.
- **Robimy:** `_robocze/mapa.md` (drzewo z rolami, technologia, framework, punkty wejścia, punkty frameworka z zakresem, dopasowania wiedzy z plik:linia, kolejność czytania, zasięgi, pominięte pliki i sekrety jako metadane); `main.py --tylko-skan`.
- **Sprawdzamy:** `--tylko-skan` na robotach 01 (z `--wyniki`), 02 i 03; użytkownik ocenia mapy (robot 01: `certs/client.pfx` tylko jako metadane, `test-venv` pominięty; robot 02: brak frameworka; robot 03: zasięgi `reguly.py` → transakcja, `raport.py` → przebieg, `wspolne.py` → oba, OMNI i CRM dopasowane). ✅ **M4**

### Faza E - Notatki

**Krok 30. Graf: stan, kontekst, pierwszy węzeł**
- **Funkcja:** szkielet LangGraph, do którego dochodzą agenci; stan chudy, zależności w kontekście (reguła 13).
- **Robimy:** `pip install langgraph` (+ `requirements.txt`); `state.py` (`RunState` jako `TypedDict`); `context.py` (`RunContext`: config, modele, prompty, wiedza, formaty, zapis wyników, log); `graph.py`: `scan` → END; `main.py` uruchamia graf; wyjaśnienie użytkownikowi: stan, węzeł, krawędź, `Runtime[RunContext]`; test grafu z udawanym kontekstem.
- **Sprawdzamy:** `python -m pytest tests/unit`; `python main.py --project <robot 02>` daje ten sam wynik co `--tylko-skan`.

**Krok 31. Wspólne wywołanie z kontrolą formy: `generate.py`**
- **Funkcja:** jedna implementacja wariantu B (reguła 7): każdy agent dostaje tekst w założonej formie albo jasną listę problemów.
- **Robimy:** `generate(ctx, agent, messages, template, extra_check=None)` - `invoke_text` → `check_form` (+ opcjonalna dodatkowa kontrola, np. linie z kodu w kroku 36) → przy problemach ponowienie z poprzednią wersją i listą problemów (limit `llm.form_fix_attempts`) → wynik i problemy, które zostały (lepsza z wersji, jeśli ostatnia ma więcej problemów); testy na udawanym modelu (od razu dobrze, dobrze po poprawce, źle po limicie, gorsza poprawka).
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 32. Planner** `[zgoda]`
- **Funkcja:** jedno tanie wywołanie daje podsumowanie projektu (trafi do `index.md` - poziom 0) i wskazówki dla analityków.
- **Robimy:** `prompts/planner/system.md` + `user.md` (mapa w skrócie, spis bazy wiedzy, szablon `formaty/plan.md`); `agents/planner.py` (logika + węzeł) przez `generate`; odczyt planu z Markdown do `Plan`; `_robocze/plan.md`; graf `scan` → `planner`; testy na udawanym modelu. Warianty do decyzji: co z mapy trafia do promptu (rozmiar), czy planner może pominąć plik.
- **Sprawdzamy:** `python -m pytest tests/unit`; przebieg na robocie 02 - użytkownik ocenia `_robocze/plan.md`.

**Krok 33. Analityk jednego pliku** `[zgoda]`
- **Funkcja:** serce produktu - notatka jednego pliku w formacie z kroku 11.
- **Robimy:** `prompts/analyst/system.md` + `user.md`: szablon notatki, kod z numerami linii (po maskowaniu), jednostki z zakresami, kontekst (podsumowanie, wskazówka, rola pliku, zasięg, punkty frameworka w tym pliku), wiedza dopasowana do pliku (systemy - z instrukcją „tylko aspekty, których dotyka ten plik, ze źródłem”), punkty rozszerzenia frameworka z pliku wiedzy (gdy plik je implementuje), wiedza technologii; zasada „czego nie ma w kodzie ani w wiedzy - nie pisz”; `agents/analyst.py` - `analyze_file(...)` przez `generate`, nagłówek notatki składa kod; test na udawanym modelu (prompt zawiera tylko wiedzę dopasowaną do pliku, nagłówek z kodu). Warianty do decyzji: ile kontekstu projektu dostaje analityk.
- **Sprawdzamy:** `python -m pytest tests/unit`; ręczne wywołanie dla `raport.py` robota 02 (polecenie w raporcie) - porównanie z notatką wzorcową z kroku 11.

**Krok 34. Analitycy równolegle w grafie**
- **Funkcja:** notatki wszystkich plików procesu w jednym przebiegu; awaria jednego pliku nie przerywa całości (W13).
- **Robimy:** `Send` - jeden analityk na plik (bez plików frameworka i sekretów), limit `llm.max_concurrency`; zapis `notatki/<ścieżka>.md`; błąd pliku → wpis w logu i na liście braków w stanie (trafi do pokrycia w `index.md`), przebieg idzie dalej; wyjaśnienie `Send` i reducera; testy grafu na udawanym modelu (3 pliki, jeden rzuca wyjątek).
- **Sprawdzamy:** `python -m pytest tests/unit`; pełny przebieg robota 02 → komplet notatek.

**Krok 35. Długie pliki po kawałkach: `chunks.py`**
- **Funkcja:** plik na tysiące linii jest analizowany po kawałkach zamiast przekraczać limity modelu.
- **Robimy:** sekcja `analysis` w configu (`chunk_lines`, `max_file_size_kb` jako bezpiecznik); `split_ranges` - cięcie po granicach jednostek, a gdy brak granicy w zasięgu - w środku z zakładką kilku linii; analityk dostaje kawałek z numerami bezwzględnymi i krótkie podsumowanie poprzednich kawałków; scalanie przez `formats.merge_notes`; testy podziału (`parametrize`) i scalania na udawanym modelu.
- **Sprawdzamy:** `python -m pytest tests/unit`; robot 02 (`przetwarzanie.py`, funkcja `run` ~370 linii) z `chunk_lines: 150` - użytkownik sprawdza, czy scalona notatka nie gubi gałęzi.

**Krok 36. Zgodność notatki z kodem**
- **Funkcja:** numery linii i nazwy funkcji w notatkach są prawdziwe - przyszły model cytuje je jako dowód.
- **Robimy:** dodatkowa kontrola dla `generate`: każda funkcja z sekcji `Funkcje` istnieje w jednostkach pliku, każde odwołanie `funkcja:linia` mieści się w zakresie tej funkcji, linie nie wychodzą poza plik; problemy idą do poprawki jak problemy formy; testy na notatce wzorcowej i zepsutych kopiach.
- **Sprawdzamy:** `python -m pytest tests/unit`.

**Krok 37. Recenzent kompletności** `[zgoda]`
- **Funkcja:** notatka nie pomija istotnych czynności, wyjątków i ustawień (W8, U5).
- **Robimy:** `prompts/reviewer/` (kod + notatka + szablon `formaty/recenzja.md`; uwagi tylko o brakach i błędach merytorycznych, nie o stylu); `agents/reviewer.py`; poprawka analityka z listą uwag (`prompts/analyst/` z sekcją poprawki); pętla w grafie z limitem `analysis.review_rounds`, wyłączana `analysis.review: false`; `_robocze/recenzje/<ścieżka>.md`; testy pętli na udawanym modelu (brak uwag, uwagi i poprawka, limit). Warianty do decyzji: recenzja w tym samym `Send` co analityk czy osobny etap.
- **Sprawdzamy:** `python -m pytest tests/unit`; przebieg robota 03 - użytkownik przegląda recenzje i poprawione notatki.

**Krok 38. Wiedza i uwagi zespołu w praktyce**
- **Funkcja:** potwierdzenie W10 i W11 na prawdziwym przebiegu, zanim przejdziemy do agregatów.
- **Robimy:** przebieg robota 03; sprawdzenie w notatkach: fakty o OMNI i CRM tylko w plikach, które ich dotykają, z oznaczeniem źródła; brak GIT-a w wymaganych dostępach; korekty promptów, jeśli trzeba (opis w raporcie); test jednostkowy: prompt analityka zawiera uwagi zespołu i tylko dopasowaną wiedzę.
- **Sprawdzamy:** użytkownik potwierdza na notatkach robota 03; dopisuje własną uwagę do `zespol/uwagi/wszyscy.md` i widzi jej efekt w kolejnym przebiegu.

**Krok 39. Tryb `--od-notatek`**
- **Funkcja:** etapy po notatkach (fazy F-G) dopracowujemy tanio, bez ponownej analizy.
- **Robimy:** `main.py --od-notatek`: skan (bez modelu), wczytanie notatek z `notatki/` (kontrola formy, problemy do logu), pominięcie plannera (podsumowanie z `_robocze/plan.md`), analizy i recenzji; czyszczenie katalogu wyników z wyjątkiem `notatki/` i `_robocze/plan.md`; testy grafu w tym trybie.
- **Sprawdzamy:** `python -m pytest tests/unit`; `--od-notatek` na robocie 02 kończy się bez wywołań analityka (log).

**Krok 40. Ocena notatek** `[zgoda]`
- **Funkcja:** punkt kontrolny przed wszystkim, co z notatek wynika.
- **Robimy:** pełne przebiegi robotów 01 (z `--wyniki`), 02, 03; zestawienie w raporcie: czas, koszt, problemy formy i zgodności, które zostały, liczba uwag recenzenta; propozycje zmian formatu, jeśli potrzebne (zmiana formatu = zgoda).
- **Sprawdzamy:** użytkownik ocenia notatki i decyduje, czy idziemy dalej. ✅ **M5**

### Faza F - Mapa i agregaty (poziomy 0 i 1, bez modelu)

**Krok 41. Agregat `dane.md`**
- **Funkcja:** pochodzenie danych i łańcuchy między modułami w jednym miejscu - najczęstsze pytanie przekrojowe.
- **Robimy:** `aggregates.py`: z wpisów `Czyta:` i `Zapisuje:` wszystkich notatek tabela według `formaty/dane.md` (zasób, rodzaj, kto zapisuje, kto czyta, odsyłacze plik:linia i do notatki); ujednolicenie nazw zasobów (tylko proste: wielkość liter, ukośniki); testy na dwóch notatkach w `tmp_path` (łańcuch zapis → odczyt).
- **Sprawdzamy:** `python -m pytest tests/unit`; `--od-notatek` na robocie 02 - łańcuch `przetwarzanie.py` → `wyniki_*.json` → `raport.py` widoczny w jednym wierszu.

**Krok 42. Agregaty `bledy.md`, `ustawienia.md`, `slowniczek.md`**
- **Funkcja:** gdzie robot się wywraca, co steruje jego zachowaniem i jakim językiem mówi domena - bez czytania wszystkich notatek.
- **Robimy:** trzy funkcje w `aggregates.py` według szablonów (błędy pogrupowane: biznesowe, techniczne, z zasięgiem; ustawienia z modułami, które z nich korzystają; terminy scalone, duplikaty definicji zostawione obok siebie z odsyłaczami); testy.
- **Sprawdzamy:** `python -m pytest tests/unit`; `--od-notatek` na robocie 03.

**Krok 43. `index.md`**
- **Funkcja:** mapa, od której przyszły model zaczyna (W2, poziom 0).
- **Robimy:** `index.py` według `formaty/index.md`: o projekcie (podsumowanie plannera), data wygenerowania, technologia i framework, drzewo z rolami, punkty wejścia, punkty frameworka z zakresem, kolejność czytania, spis notatek z pierwszym zdaniem `Cel`, spis plików wyniku z jednym zdaniem „kiedy czytać”, pokrycie (pliki procesu bez notatki, notatki z problemami formy lub zgodności, pliki pominięte jako framework lub sekret), informacja, że `_robocze/` należy pominąć; testy.
- **Sprawdzamy:** `python -m pytest tests/unit`; użytkownik czyta `index.md` robota 03.

**Krok 44. Prompt zespołu w wynikach**
- **Funkcja:** przyszły model od pierwszej wiadomości wie, jak ma pracować (W7); treść należy do zespołu (U8).
- **Robimy:** sprawdzenie O2 (który plik kilocode wczytuje automatycznie) i ustawienie `team.prompt_output_name`; kopiowanie `zespol/prompt_kilocode.md` do wyników z podstawieniem `{nazwa_robota}`, `{data}` (nieznany znacznik → ostrzeżenie w logu, tekst bez zmian); brak pliku → ostrzeżenie, przebieg idzie dalej; testy.
- **Sprawdzamy:** `python -m pytest tests/unit`; plik w wynikach robota 03.

**Krok 45. Szkielety przebiegów i przejścia frameworka: `flows.py`**
- **Funkcja:** część przebiegów, którą zna kod (U12, W4): etapy, podpięty kod, zasięgi i przejścia między etapami frameworka (dane do diagramu) - zawsze poprawne i powtarzalne.
- **Robimy:** `przebieg_frameworku.md` - etapy z `Cykl życia`, przy każdym punkt rozszerzenia, plik i jednostka robota, systemy z notatek tych plików, przejścia między etapami jako lista krawędzi `- <z> -> <do> - <rodzaj> - <warunek>` ze `start` i `koniec` (bez rysowania diagramu - decyzja użytkownika); transakcja jako jeden etap z pętlą; szkielet `przebieg_transakcji.md` (struktura sekcji, pliki z zasięgiem transakcja/oba, błędy z `bledy.md` w zasięgu transakcji); szkielet `przebieg.md` dla robota bez frameworka (punkty wejścia, kolejność uruchamiania z `.bat` i odwołań); miejsca na opisy modelu oznaczone w szablonie; testy (robot z frameworkiem i bez).
- **Sprawdzamy:** `python -m pytest tests/unit`; `--od-notatek` na robotach 02 i 03; przejścia robota 03 zgodne z cyklem życia frameworka. Ręczny test poziomów 0-1: użytkownik otwiera wyniki robota 03 w kilocode i zadaje kilka pytań przekrojowych. ✅ **M6**

### Faza G - Przebiegi, synteza i pytania

**Krok 46. Opis przebiegu frameworka** `[zgoda]`
- **Funkcja:** życie jednego uruchomienia opisane słowami: co robot robi w każdym etapie, jakie systemy, jakie ponowienia.
- **Robimy:** `prompts/flow_writer/` (wejście: szkielet z kroku 45, notatki plików z zasięgiem przebieg/oba, plik wiedzy frameworka, `bledy.md` i `dane.md` przefiltrowane do zasięgu); `agents/flow_writer.py` uzupełnia opisy etapów w szkielecie przez `generate` (kod pilnuje, że szkielet i przejścia zostały nietknięte); testy na udawanym modelu.
- **Sprawdzamy:** `python -m pytest tests/unit`; `--od-notatek` na robotach 01 i 03 - użytkownik ocenia.

**Krok 47. Przebieg transakcji** `[zgoda]`
- **Funkcja:** droga jednej transakcji: czym jest, kroki, decyzje, systemy, błąd biznesowy a techniczny, stany końcowe.
- **Robimy:** flow_writer dla `przebieg_transakcji.md` z osobnym promptem `prompts/flow_writer_transakcja/` (ten sam profil modelu i zużycie `flow_writer`; wejście: szkielet, fragmenty notatek z zasięgiem transakcja/oba - cel, czynności, błędy, systemy - plik wiedzy frameworka, błędy z tego zasięgu); przejścia między krokami pisane przez model jako lista krawędzi `- <z> -> <do> - <rodzaj> - <warunek>` (O3 zamknięta w kroku 45: bez diagramów, tylko dane), sekcja `Przejścia` wymagana, z kontrolą kodem (kroki numerowane od 1 bez luk, węzły krawędzi to numery kroków albo `start`/`koniec`, dokładnie jedno wyjście ze `start`, do `start` nic nie wchodzi, z `koniec` nic nie wychodzi, każdy krok ma wyjście, do `koniec` prowadzi co najmniej jedna krawędź; problemy wracają do modelu); gotowy plik w katalogu wyników z węzła `flow_writer` (drugie wywołanie); testy kontroli (`parametrize`) i agenta na udawanym modelu.
- **Sprawdzamy:** `python -m pytest tests/unit`; `--od-notatek` na robotach 01 i 03.

**Krok 48. Przebieg robota bez frameworka**
- **Funkcja:** robot taki jak 02 też ma opis całego uruchomienia (U13), bez zgadywania transakcji.
- **Robimy:** flow_writer dla `przebieg.md` z osobnym promptem `prompts/flow_writer_bez_frameworku/` (wejście: szkielet - kolejność uruchamiania i wszystkie błędy - oraz fragmenty wszystkich notatek w kolejności uruchamiania: cel, czynności, błędy, systemy; bez pliku wiedzy); instrukcja w prompcie: nie wprowadzaj pojęcia transakcji; kontrola kodem: kroki od 1 bez luk, odsyłacz kroku do pliku robota z notatką i właściwej notatki (ta sama kontrola odsyłaczy w przebiegu transakcji); testy na udawanym modelu.
- **Sprawdzamy:** `python -m pytest tests/unit`; `--od-notatek` na robocie 02.

**Krok 49. Przegląd: `przeglad.md` (poziom 2)**
- **Funkcja:** szeroki obraz, od którego przyszły model zaczyna (rola `final.md` z testu zespołu), za cenę jednego wywołania.
- **Robimy:** `prompts/overview_writer/` (wejście: tekst `index.md`, przebiegi, `bledy.md` i `dane.md`, lista ścieżek notatek - bez kodu i bez notatek); `agents/overview_writer.py` - węzeł przed `index` (żeby `przeglad.md` był w spisie plików wyniku; tekst indeksu z `index.build_index`); odsyłacze do notatek obowiązkowe (kontrola: każdy odsyłacz wskazuje istniejącą notatkę albo plik wyniku, opis ma odsyłacz do notatki, każda pozycja przepływu i ryzyk też); testy na udawanym modelu. Uwzględnienie wyniku O1, jeśli jest.
- **Sprawdzamy:** `python -m pytest tests/unit`; `--od-notatek` na robotach 02 i 03.

**Krok 50. Pytania kontrolne** `[zgoda]`
- **Funkcja:** człowiek sprawdza, czy wiedza w notatkach wystarcza (W6) - pytania z kodu, więc luki w notatkach wychodzą na jaw.
- **Robimy:** część z kodu (bez modelu, `questions.py`): pytania z mapy - każdy punkt wejścia, każdy punkt frameworka (transakcja osobno), każde dopasowanie systemu z bazy wiedzy (plik:linia, najwyżej 3 linie), każdy plik konfiguracyjny; pliki zapisywane przez robota - pytania egzaminatora w grupie Dane (skaner nie wykrywa zapisów, a `dane.md` pochodzi z notatek - decyzja w kroku 50); `prompts/examiner/` + `agents/examiner.py` - na plik z notatką najwyżej `questions.per_file` pytań z kodu całego pliku z miejscem odpowiedzi (plik:linia), kontrola kodem: od 1 do limitu pytań, miejsca tylko w badanym pliku i w zakresie jego linii; egzaminatorzy równolegle (`Send`), węzeł `questions` scala obie części (w grupie najpierw pytania z mapy, numeracja od 1), przed `index`; wyłączany `questions.examiner: false` (O4); działa także w `--od-notatek`; `pytania_kontrolne.md` według szablonu, w grupach; testy (część z kodu na projekcie przykładowym, agent na udawanym modelu).
- **Sprawdzamy:** `python -m pytest tests/unit`; pełny przebieg robota 03 - użytkownik ocenia pytania.

**Krok 51. Test zestawów i decyzja o poziomie 2** `[zgoda]`
- **Funkcja:** rozstrzygnięcie U14 na danych: czy `przeglad.md` (i które agregaty) naprawdę poprawiają odpowiedzi.
- **Robimy:** dla robotów 02 i 03 trzy kopie wyników: (1) notatki + `index.md` + prompt, (2) + agregaty i przebiegi, (3) + `przeglad.md`; instrukcja dla użytkownika (te same pytania kontrolne w kilocode na każdej kopii, tabela ocen w raporcie); podsumowanie z rekomendacją.
- **Sprawdzamy:** użytkownik wykonuje test i decyduje; ewentualne zmiany jako kroki 51a, 51b… ✅ **M7**

### Faza H - Rozszerzalność i dokumentacja

**Krok 52. Przepis dodania technologii**
- **Funkcja:** kolega od UiPath albo NICE dopisuje technologię sam (W9).
- **Robimy:** `decodagents/technologies/README.md` - kontrakt w praktyce: co zwraca każda metoda, przykłady dla UiPath (punkty rozszerzenia REFramework jako pliki workflow, `Invoke Workflow File` jako odwołania, kompresja XAML w `prepare_code`), jedna linia w słowniku, plik wiedzy technologii, projekt przykładowy w `tests/przyklady/<technologia>/`, test kontraktu; **sucha próba** w teście: technologia-zabawka (np. pliki `.txt` jako kod) podstawiona przez `monkeypatch` do słownika przechodzi skaner i graf do notatek na udawanym modelu - dowód, że nie trzeba dotykać reszty.
- **Sprawdzamy:** `python -m pytest tests/unit`; użytkownik czyta przepis.

**Krok 53. Przepis warstwy zespołu**
- **Funkcja:** zespół dopisuje wiedzę i uwagi bez pytania autorów (W10, W11).
- **Robimy:** pełny `zespol/README.md`: wiedza a uwagi (U9), format nagłówka i sekcji frameworka (odsyłacz do `formaty/`), jak działa `Rozpoznanie:`, jak przetestować nowy plik wiedzy (`--tylko-skan` i dopasowania w `_robocze/mapa.md`), uwagi wspólne i per agent (nazwy agentów), prompt dla kilocode i znaczniki; czytelne błędy formatu plików wiedzy sprawdzone na zepsutych przykładach (test).
- **Sprawdzamy:** `python -m pytest tests/unit`; użytkownik dopisuje nowy plik wiedzy według przepisu, bez pomocy.

**Krok 54. README projektu**
- **Funkcja:** nowa osoba uruchamia narzędzie bez czytania kodu.
- **Robimy:** `README.md`: po co, instalacja, zmienne środowiskowe, uruchomienie i tryby (`--tylko-skan`, `--od-notatek`, `--wyniki`), co jest w wynikach i jak użyć ich w kilocode, przejście Kwadrat → miasto, testy, odsyłacze do `formaty/README.md`, `technologies/README.md`, `zespol/README.md`.
- **Sprawdzamy:** użytkownik przechodzi README od zera w nowym oknie PowerShell.

**Krok 55. Przebieg kontrolny**
- **Funkcja:** znany koszt, czas i stabilność przed wyjazdem na miasto.
- **Robimy:** pełne przebiegi robotów 01-03 z `zuzycie.md`; dobór `max_concurrency`, `chunk_lines`, profili agentów; zestawienie w raporcie.
- **Sprawdzamy:** wszystkie przebiegi bez błędów; użytkownik akceptuje koszty. ✅ **M8**

### Faza I - Miasto

**Krok 56. Przerzucenie i diagnostyka**
- **Funkcja:** towar działa na mieście.
- **Robimy:** lista kroków przerzucenia w raporcie (venv, `requirements.txt`, zmienne `BAZOOKA_*`, linie miejskie w configu, ścieżka warstwy zespołu); `python -m tests.probe_llm` na profilach miejskich; `python -m pytest tests/unit` na mieście.
- **Sprawdzamy:** probe OK; testy zielone.

**Krok 57. Warstwa zespołu na mieście**
- **Funkcja:** prawdziwa wiedza zespołu zamiast przykładów z Kwadratu.
- **Robimy:** z zespołem: prawdziwe pliki `omni.md`, `crm.md` i innych systemów, `roboforge.md` (wersja miejska), uwagi, prompt dla kilocode; `--tylko-skan` na prawdziwym robocie - kontrola dopasowań.
- **Sprawdzamy:** mapa prawdziwego robota z poprawnymi dopasowaniami.

**Krok 58. Pełny przebieg na prawdziwym robocie**
- **Funkcja:** pierwszy prawdziwy wynik.
- **Robimy:** pełny przebieg, analiza logu i zużycia; poprawki tylko konfiguracyjne (zmiany kodu = nowe kroki 58a…).
- **Sprawdzamy:** komplet wyników bez błędów.

**Krok 59. Ocena zespołu**
- **Funkcja:** zespół ocenia wiedzę w notatkach tak, jak będzie z nich korzystał.
- **Robimy:** zespół zadaje pytania kontrolne i własne w kilocode; uwagi zapisane w `dev_log/uwagi_zespolu_01.md`.
- **Sprawdzamy:** plik z uwagami.

**Krok 60. Plan poprawek** `[zgoda]`
- **Funkcja:** kolejna runda pracy wynika z uwag zespołu, a nie z domysłów.
- **Robimy:** propozycja decyzji dla każdej uwagi i kroków od 61 (nowa sekcja w `plan.md` i w tym pliku po decyzji użytkownika).
- **Sprawdzamy:** użytkownik zatwierdza plan poprawek. ✅ **M9**
