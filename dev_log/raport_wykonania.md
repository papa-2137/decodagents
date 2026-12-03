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

Stan testów po ostatnim kroku: `python -m pytest tests/unit` → 174 passed (krok 21; ostrzeżenia `DeprecationWarning` z pluginu `langsmith` - zostawione)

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

### Krok 1. `.gitignore`, README, szkielet katalogów - ✅
- Co zrobione: `.gitignore` (szablon Pythona, `venv/`, wzorce sekretów `*.pfx`, `*.p12`, `*.pem`, `*.key`, `*.crt`, `.env*`, `.pytest_cache/`, `Thumbs.db`, `desktop.ini`, `~$*`); `README.md` (jedno zdanie); pusty `requirements.txt`; `decodagents/__init__.py`, `tests/__init__.py` (docstring modułu), pusty `tests/unit/__init__.py`. `AGENTS.md` i `dev_log/` na miejscu.
- Warianty przyjęte bez zgody: w `.gitignore` także `.idea/` i `.vscode/` (zgodnie z `scan.ignore` w planie); docstring w `__init__.py` pakietów (reguła stylu 6), `tests/unit/__init__.py` pusty jak w planie.
- Odstępstwa od planu: brak.
- Testy: brak (krok bez logiki); kontrola składni `py_compile` - OK. Uboczny efekt: katalogi `__pycache__` z kontroli składni, ignorowane przez `.gitignore`.
- Test użytkownika: `git status -u` pokazuje tylko zamierzone pliki, `venv/` ignorowany - OK.
- Propozycja commita: „Krok 1: .gitignore, README, szkielet katalogów”

### Krok 2. venv, pierwsze biblioteki i pierwszy test - ✅
- Co zrobione: `requirements.txt` - `pyyaml`, `pytest` (bez wersji); `tests/unit/test_smoke.py` - jeden test importu pakietu `decodagents` (do usunięcia w kroku 3). Użytkownikowi wyjaśnione: wykrywanie testów (`test_*.py`, `test_*`), `assert` z pokazaniem obu stron porównania, czytanie raportu (`.`, `F`, `E`, podsumowanie), rola `python -m`.
- Warianty przyjęte bez zgody: funkcje testowe mają jednozdaniowy docstring (jak funkcje z podłogą - reguła stylu 7).
- Odstępstwa od planu: instalację w venv wykonuje użytkownik (inżynier pracuje w powłoce Linux bez dostępu do venv Windows; sprawdza składnię przez `py_compile`).
- Testy: `tests/unit/test_smoke.py` - 1 passed.
- Test użytkownika: `python --version` → 3.14.x, instalacja OK, `python -m pytest tests/unit` → 1 passed - OK.
- Propozycja commita: „Krok 2: requirements.txt (pyyaml, pytest) i test dymny”

### Krok 3. `config.yaml` + `config.py` - ✅ (zgoda)
- Co zrobione: `config.yaml` - cała sekcja `llm` (profile `small`, `medium` z liniami miejskimi, `agents`, `max_concurrency`, `form_fix_attempts`) i `paths`, nagłówek z instrukcją przełączania Kwadrat → miasto; `decodagents/model.py` - `LlmProfile`, `LlmConfig`, `PathsConfig`, `Config` (`@dataclass`); `decodagents/config.py` - `load_config(path)` → `Config`, `ConfigError`. Zachowanie według decyzji: zatrzymanie na pierwszym błędzie; nieznany klucz → błąd z listą dozwolonych; agent z nieistniejącym profilem → błąd z nazwą agenta i listą profili; `provider` niesprawdzany; ścieżki względne od katalogu configu (`os.path.join` + `normpath`), bezwzględne bez zmian, istnienie katalogów niesprawdzane; config trzyma tylko nazwy zmiennych środowiskowych. Komunikat zawsze wskazuje miejsce w YAML (np. `llm.profiles.small`). `test_smoke.py` usunięty (już nieobecny w repo).
- Warianty przyjęte bez zgody: brak pliku i błąd składni YAML też jako `ConfigError`; sekcja, która nie jest słownikiem → czytelny błąd zamiast `AttributeError`; reguła 8 (parametr w osobnej linii, `-> None`) stosowana także w testach; pomocnicy testów z podłogą.
- Odstępstwa od planu: test wczytujący `config.yaml` z repo (poza `tmp_path`) - na prośbę użytkownika.
- Testy: `tests/unit/test_config.py` - 12 funkcji, 21 testów (poprawny config, brak `params`, config bez zmiennych środowiskowych - `monkeypatch`, ścieżki względne i bezwzględne, brak pliku, zły YAML, agent bez profilu, brak kluczy profilu i `llm` - `parametrize`, nieznane klucze w 4 miejscach, config z repo). Przed przekazaniem uruchomione przez inżyniera (Python 3.13, pytest 9) - 21 passed.
- Test użytkownika: `python -m pytest tests/unit -v` → 21 passed; styl testów zaakceptowany - OK.
- Propozycja commita: „Krok 3: config.yaml, config.py i model.py (@dataclass) z testami”

### Krok 4. Katalog wyników: `output.py` - ✅
- Co zrobione: `decodagents/output.py` - `prepare_output_dir(path)` (nowy lub pusty katalog dostaje znacznik `.decodagents_output`; katalog ze znacznikiem czyszczony, znacznik zostaje; katalog z zawartością bez znacznika albo plik w tym miejscu → `OutputError`, nic nie kasujemy; prawo zapisu sprawdzane zapisem znacznika przed czyszczeniem), `write_text(output_dir, relative_path, text)` (UTF-8, końce linii `\n`, tworzenie podkatalogów, odmowa dla `..`, ścieżki bezwzględnej i samego katalogu), `OutputError`, `MARKER_FILE`.
- Warianty przyjęte bez zgody: `write_text` z parametrem `output_dir` zamiast klasy; pusty istniejący katalog przejmowany; końce linii zawsze `\n`; błąd czyszczenia (plik otwarty w innym programie) → `OutputError` z podpowiedzią.
- Odstępstwa od planu: brak. Brak prawa zapisu nie jest testowany wprost (na Windows `chmod` nie blokuje zapisu w katalogu) - test katalogu, którego nie da się utworzyć, pokrywa zamianę `OSError` → `OutputError`.
- Testy: `tests/unit/test_output.py` - 9 funkcji, 11 testów; inżynier: 32 passed.
- Test użytkownika: `python -m pytest tests/unit -v` → 32 passed - OK.
- Propozycja commita: „Krok 4: output.py - katalog wyników ze znacznikiem i bezpieczny zapis”. Od kroku 4 inżynier podaje gotowy blok `git add -A` / `git commit` do skopiowania (prośba użytkownika).

### Krok 5. Postęp i log przebiegu: `progress.py` - ✅
- Co zrobione: `decodagents/progress.py` - klasa `RunLog(path, show_on_screen=True)`: `write(stage, text)` (linia `[gg:mm:ss] etap: tekst` do pliku i na ekran), `stage(name)` jako `with` (start, `koniec (X s)` albo `przerwany po X s` i przepuszczenie wyjątku), `error(stage, error)` (jedna linia na ekranie i w pliku, traceback tylko w pliku). Zwykły zapis do pliku, bez `logging`.
- Warianty przyjęte bez zgody: plik otwierany w trybie dopisywania i zamykany przy każdej linii (zamiast otwartego pliku z `flush`); etap przez `contextlib.contextmanager`; `stage` nie zapisuje tracebacku (robi to `error`, bez powtórzeń przy zagnieżdżeniu); klasa zamiast funkcji (ścieżka i przełącznik ekranu podane raz); testy z `show_on_screen=False` (bez `capsys`, którego `AGENTS.md` nie dopuszcza); reguła 8 także dla `self`.
- Odstępstwa od planu: brak. Użytkownik zapytał o moduł `logging` - sprawdzone, że doc-agents i dev-agents go nie używały (dev-agents: ten sam wzorzec zapisu linia po linii); decyzja: `logging` i przechwytywanie logów bibliotek (`openai`, `httpx`, `langchain`) rozważamy na końcu projektu. Blokada dla zapisu z wielu wątków - w kroku 34 (analitycy równolegle).
- Testy: `tests/unit/test_progress.py` - 5 testów; inżynier: 37 passed.
- Test użytkownika: `python -m pytest tests/unit -v` → 37 passed - OK.
- Propozycja commita: „Krok 5: progress.py - linie postępu, czasy etapów i run_log.txt”

### Krok 6. `main.py` - ✅ (M1)
- Co zrobione: `main.py` - spis treści: argumenty (`--project` wymagany, `--config` domyślnie obok `main.py`, `--wyniki` domyślnie `<project>/decodagents_notes`, `--tylko-skan`, `--od-notatek`), config, katalog wyników, `RunLog` w `_robocze/run_log.txt`, przebieg (na razie zapis parametrów: projekt, config, wyniki, przypisanie agentów), podsumowanie. Kody wyjścia 0 / 1 / 130 (Ctrl+C).
- Warianty przyjęte bez zgody: błędy startu (projekt, config, katalog wyników) jedną linią `BŁĄD: ...` bez tracebacku (logu jeszcze nie ma); nieoczekiwany błąd w przebiegu - jedna linia na ekranie, traceback w logu, wskazówka „szczegóły w logu”; `--tylko-skan` również „jeszcze niedostępne (krok 29)” zamiast udawania trybu; test przez `main(argv)` bez nowego procesu. Komunikaty `argparse` (usage, brak argumentu) pozostają po angielsku - biblioteka standardowa.
- Odstępstwa od planu: brak.
- Testy: `tests/unit/test_main.py` - 6 testów; inżynier: 43 passed.
- Test użytkownika: pytest 43 passed; przebieg na robocie 02 → `decodagents_notes` ze znacznikiem i `_robocze/run_log.txt`; uruchomienie spoza repo działa; nieistniejący projekt → czytelny błąd, kod 1 - OK.
- Propozycja commita: „Krok 6: main.py - punkt wejścia (M1)”

### Krok 7. Biblioteki modelu - ✅
- Co zrobione: `requirements.txt` - `langchain-core`, `langchain-openai` (bez wersji); instalacja w venv przez użytkownika.
- Warianty przyjęte bez zgody: brak.
- Odstępstwa od planu: brak. Uwaga: `langchain-core` instaluje `langsmith`, który rejestruje się w pytest jako plugin (obok `anyio`) - pytest ładuje go automatycznie; na Pythonie 3.14 daje 17 ostrzeżeń `DeprecationWarning` (`asyncio.iscoroutinefunction`) w kodzie biblioteki. Nieszkodliwe; decyzja o wyłączeniu pluginów - u użytkownika.
- Testy: bez zmian - 43 passed.
- Test użytkownika: import `langchain_openai`, `langchain_core` OK; `python -m pytest tests/unit` → 43 passed, 17 warnings (Python 3.14.10, pytest 9.2.0) - OK.
- Propozycja commita: „Krok 7: biblioteki modelu - langchain-core, langchain-openai”

### Krok 8. `llm.py` i udawany model - ✅
- Co zrobione: `decodagents/llm.py` (jedyny import `langchain_openai`) - `make_model(profile)` (`ChatOpenAI` z `base_url`, klucz i adres ze zmiennych środowiskowych - brak → `LlmError` z nazwą zmiennej i profilu; tylko podane `params`), `model_for_agent(config, agent)`, `invoke_text(model, messages, log, target)` (pusta odpowiedź → jedno ponowienie; `finish_reason` `length`/`max_tokens` → `LlmError` z końcówką odpowiedzi i podpowiedzią o `max_tokens`; wyjątek biblioteki → `LlmError` z typem i treścią; linia logu na każdą próbę: cel, próba, znaki promptu, tokeny wej./wyj., `finish_reason`, czas), `LlmError`. `tests/fakes.py` - `FakeChatModel` (`BaseChatModel`: odpowiedzi z listy albo z funkcji `respond`, `calls`, `last_messages`), `FakeResponse(text, finish_reason)`.
- Warianty przyjęte bez zgody: wyjątek biblioteki zamieniany na `LlmError`; `max_tokens` też jako ucięcie; nazwę agenta w logu dokłada funkcja `log` (etap `RunLog`), nie parametr; własne `_message_text` (treść jako lista fragmentów, zmienne `.text` w langchain); bez własnych ponowień przy błędach sieci (robi to `ChatOpenAI`, `max_retries` w `params`).
- Odstępstwa od planu: brak. Środowisko inżyniera: czyste pakiety langchain/openai skopiowane z venv użytkownika (`venv/_vendor_tmp.tgz`, ignorowany przez git), natywne biblioteki zastąpione lokalnymi atrapami tylko w kontenerze inżyniera.
- Testy: `tests/unit/test_llm.py` - 13 testów; inżynier: 56 passed.
- Test użytkownika: `python -m pytest tests/unit -v` → 56 passed - OK.
- Propozycja commita: „Krok 8: llm.py - fabryka modeli i invoke_text, udawany model do testów”

### Krok 9. `tests/probe_llm.py` - ✅
- Co zrobione: `tests/probe_llm.py` (`python -m tests.probe_llm --profile <nazwa>`, domyślnie `small`, `--config` opcjonalny) - trzy sprawdzenia przez `invoke_text`: proste wywołanie, system + user (oczekiwane „Warszawa”), długi Markdown według szablonu (4 nagłówki, 40 pozycji, brak ucięcia); linia z tokenami, `finish_reason` i czasem na każde wywołanie; wyniki `[OK]`/`[BŁĄD]`, podsumowanie, podpowiedź przy błędzie; kod wyjścia 0/1. `run_checks(model, log)` - publiczna lista sprawdzeń.
- Warianty przyjęte bez zgody: wypisywane tylko nazwy zmiennych środowiskowych (adres traktowany jak sekret); odpowiedź w bloku ``` jako uwaga, nie błąd (wskazówka dla kroku 31); błąd jednego sprawdzenia nie przerywa pozostałych; test jednostkowy listy sprawdzeń na udawanym modelu.
- Odstępstwa od planu: dodany test `tests/unit/test_probe_llm.py` (plan nie przewidywał testów diagnostyki - zawiera logikę kontroli formy).
- Testy: `tests/unit/test_probe_llm.py` - 3 testy; inżynier: 59 passed; ścieżki błędów (nieznany profil, brak zmiennej, brak połączenia) sprawdzone ręcznie.
- Test użytkownika: pytest 59 passed; probe na Kwadracie - OK (szczegóły czasów i tokenów nieprzesłane).
- Propozycja commita: „Krok 9: tests/probe_llm.py - diagnostyka modelu”

### Krok 10. Zużycie tokenów i koszt - ✅
- Co zrobione: `model.py` - `UsageStats` (model, wywołania, tokeny wej./wyj., czas, największy prompt) i `Pricing` (cena za milion tokenów wej./wyj.); `Config.pricing` (domyślnie puste). `config.py`/`config.yaml` - opcjonalna sekcja `pricing` (klucz = nazwa modelu z profilu; zera dla modeli Kwadratu, zakomentowana linia dla modelu miejskiego). `llm.py` - `invoke_text(..., usage=None)` dolicza każdą odpowiedź (także pustą i uciętą). `progress.py` - `record_call`, `usage_markdown` (tabela z wierszem „razem”), `usage_total_line`. `main.py` - na końcu każdego przebiegu (także nieudanego) zapis `_robocze/zuzycie.md` i linia `zużycie: ...` w logu; słownik zużycia wypełnią agenci od kroku 30. `probe_llm` pokazuje zużycie.
- Warianty przyjęte bez zgody: zużycie w `progress.py` (nie osobny `usage.py`); koszt `-` gdy model bez ceny (suma też `-`); 4 miejsca po przecinku, bez waluty; `zuzycie.md` zapisywany także po błędzie; `zuzycie.md` składany kodem, bez szablonu w `formaty/` (plik roboczy).
- Odstępstwa od planu: brak.
- Testy: `test_progress.py` +4, `test_config.py` +3, `test_llm.py` +1; `test_main.py` i `test_probe_llm.py` rozszerzone; inżynier i użytkownik: 67 passed.
- Test użytkownika: pytest 67 passed; `main.py` na robocie 02 → `zuzycie.md` („Brak wywołań modelu”), linia zużycia w logu; probe `small` (claude-haiku-5-5): 3/3 OK, tokeny wej./wyj. 302/3231, czas modeli 14.3 s (długi Markdown: 220/3209 tokenów, 13.3 s, 4290 znaków, forma zgodna z szablonem). Punkt odniesienia: ok. 240 tokenów/s generowania. Uwaga: `Get-Content` w PowerShellu 5 pokazuje polskie znaki z `zuzycie.md` jako mojibake (odczyt UTF-8 bez BOM jako ANSI) - plik jest poprawny, to tylko wyświetlanie.
- Propozycja commita: „Krok 10: zużycie tokenów i koszt (M2)”

### Krok 11. Format notatki: `formaty/notatka.md` - ✅ (zgoda)
- Co zrobione: `formaty/notatka.md` - szablon z nagłówkiem (`Plik`, `Rola`, `Zakres`, `Punkty frameworka`, `Wygenerowano`) i 11 sekcjami (`Cel`, `Rola w przepływie`, `Funkcje`, `Czynności`, `Ustawienia`, `Błędy i wyjątki`, `Systemy i dostępy`, `Wymagania środowiska`, `Terminy`, `Uwagi utrzymaniowe`, `Niepewne`); pod każdą komentarz, którego pierwsza linia to atrybuty (wymagalność zależna od roli, `scalanie`: cel / dopisz / dopisz-numeruj / unikalne, `linie`: funkcje / czynnosci / ustawienia / bledy / systemy / terminy / brak), reszta to instrukcja dla modelu. `formaty/README.md` - spis szablonów, słownik atrybutów, tabela składni linii czytanych przez kod, wskazanie `decodagents/model.py`. `tests/przyklady/notatki/raport.py.md` - ręczna notatka wzorcowa dla `raport.py` robota 02.
- Decyzje zatwierdzone przez użytkownika: wszystkie sekcje zawsze obecne, pusta opcjonalna = `Brak.`; nowa linia nagłówka `Rola:` (source / config / launch); wymagane zawsze `Cel`, `Rola w przepływie`, `Czynności`, a `Funkcje` tylko dla `source`; atrybuty sekcji w pierwszej linii komentarza; listy z separatorem ` - ` zamiast tabel; `Pewność`: z kodu / z bazy wiedzy / domysł.
- Warianty przyjęte bez zgody: atrybuty rozdzielone `|` w jednej linii; sekrety opisane w szablonie jako nazwa i rodzaj; `Zakres` o wartościach przebieg / transakcja / błąd / brak (do doprecyzowania w krokach 25-26).
- Odstępstwa od planu: linia `Rola:` w nagłówku (plan 6.1 jej nie ma) - za zgodą.
- Testy: bez zmian - 67 passed (krok bez kodu).
- Test użytkownika: przegląd szablonu i notatki wzorcowej - zatwierdzone; commit i push wykonane.
- Propozycja commita: „Krok 11: format notatki (formaty/notatka.md, README, notatka wzorcowa)”

### Krok 12. `formats.py`, część 1: szablon i kontrola formy - ✅
- Co zrobione: `decodagents/formats.py` - `load_template(formats_dir, name)` (sekcje w kolejności z pliku: wymagalność, `scalanie`, `linie`, instrukcja, wzory linii, dozwolone wartości; błąd szablonu → `FormatError` z nazwą szablonu i sekcji), `split_sections(text)` (część przed sekcjami i sekcje `## ` z numerem linii; `## ` w bloku kodu pominięte), `check_form(text, template, role)` (brak / nadmiar / powtórzenie sekcji, kolejność, puste sekcje wg roli, `Brak.` w wymaganej, linie według wzorów z numerem linii, linie podrzędne raz na pozycję, wartości spoza listy, składnia list), `is_required(section, role)`, `template_for_prompt(template)`. `model.py` - `TemplateSection`, `Template`, `DocumentSection`, `SplitDocument`. Szablon notatki: składnia linii zapisana jako linie `wzór:`, `wzór podrzędny:`, `wzór elementu listy:`, `wartości <pole>:` w komentarzach sekcji (pola `<x>`, `<x:liczba>`, `<x:lista>`); opis w `formaty/README.md`.
- Warianty przyjęte bez zgody: wzory linii w szablonie zamiast wyrażeń regularnych w kodzie (reguła 8); `template_for_prompt` z wymagalnością, instrukcją, wzorami i wartościami, bez `scalanie`/`linie` i nagłówka; `check_form` nie sprawdza nagłówka i pomija komentarze; każda linia bez wcięcia w sekcji z wzorami musi pasować do wzoru; `Brak.` i `brak` jako ogólne słowa formatu w kodzie; rola pliku jako parametr `check_form`.
- Odstępstwa od planu: zmiana szablonu z kroku 11 (składnia z prozy na wzory czytane przez kod) - forma notatki bez zmian, notatka wzorcowa przechodzi kontrolę.
- Testy: `tests/unit/test_formats.py` - 27 testów (szablon, wymagalność wg roli, 9 zepsutych szablonów, podział na sekcje, notatka wzorcowa, `Funkcje: Brak.` dla config/source, brak sekcji i kolejność, 10 zepsutych kopii notatki, szablon do promptu); inżynier: 94 passed.
- Test użytkownika: pytest 94 passed; szablon do promptu wyświetlony - OK.
- Propozycja commita: „Krok 12: formats.py - szablon, podział na sekcje i kontrola formy”

### Krok 13. `formats.py`, część 2: wpisy i scalanie - ✅
- Co zrobione: `formats.extract_entries(text, template)` → lista `NoteEntry(kind, section, note_line, fields, lists)` (jedna pozycja = jeden wpis, pola linii podrzędnych w tym samym wpisie; rodzaj z atrybutu `linie`, pola ze wzorów; pola-listy podzielone na elementy, `brak` → pusta lista, przecinek w nazwie nie dzieli elementu). `formats.merge_notes(notes, template)` - nagłówek z pierwszego kawałka, sekcje w kolejności szablonu, scalanie według `scalanie` (`cel` - akapity, `dopisz` - treści jedna pod drugą, `dopisz-numeruj` - ciągła numeracja w pierwszym polu liczbowym wzoru pozycji, `unikalne` - bez powtórzeń); treść identyczna z wcześniejszym kawałkiem pomijana; same `Brak.` → `Brak.`. `load_template` odrzuca nieznany tryb scalania. Wspólne rozpoznawanie linii `_classify_line` (kontrola formy i wpisy). `formaty/README.md` - opis scalania i wpisów.
- Warianty przyjęte bez zgody: jeden ogólny `NoteEntry` zamiast klasy na rodzaj wpisu; linia w pliku robota jako pole wpisu, linia w notatce jako `note_line`; numer czynności = pierwsze pole liczbowe wzoru; pomijanie powtórzonych treści kawałków; `dopisz`/`unikalne` łączą `\n`, `cel` - pustą linią; linie niepasujące do wzoru pomijane przy wyciąganiu wpisów.
- Odstępstwa od planu: brak.
- Testy: `test_formats.py` +5 (wpisy z notatki wzorcowej, przecinek w nazwie zasobu, scalenie dwóch kawałków, scalenie jednej notatki, zły tryb scalania w szablonie); inżynier: 99 passed.
- Test użytkownika: pytest 99 passed - OK.
- Propozycja commita: „Krok 13: formats.py - wpisy z notatek i scalanie kawałków”

### Krok 14. Pozostałe formaty - ✅ (zgoda)
- Co zrobione: w `formaty/` 13 nowych szablonów: `plan.md`, `recenzja.md`, `index.md`, `dane.md`, `bledy.md`, `ustawienia.md`, `slowniczek.md`, `przebieg_frameworku.md`, `przebieg_transakcji.md`, `przebieg.md`, `przeglad.md`, `pytania_kontrolne.md` (7 grup, scalanie `dopisz-numeruj`), `wiedza.md` (sam nagłówek), `wiedza_frameworku.md`. `notatka.md` - nagłówek z polami (`<plik>`, `<rola>`, `<zakres>`, `<punkty_frameworka>`, `<data>`), wartości `rola` i `zakres`, zdanie „kiedy czytać”; `Cel` z kluczem `linie: cel`. `formats.py` - atrybut `pisze` (kod / model, domyślnie model), `scalanie` opcjonalne (domyślnie dopisz), nagłówek szablonu jako wzór (`wartości`, `opcjonalne`, `wzór elementu listy`, `kiedy czytać` w komentarzu nagłówka), szablon bez sekcji z samym nagłówkiem, unikalny klucz `linie`, `template_for_prompt` bez sekcji `pisze: kod`. `model.py` - `TemplateSection.writer`, pola nagłówka w `Template`. `formaty/README.md` przepisany (spis wszystkich szablonów, nagłówek, atrybuty, wzory).
- Decyzje zatwierdzone przez użytkownika: D1 pliki zbiorcze kodu też według szablonów (kod wypełnia wzory, zna tylko klucz `linie` i nazwy pól); D2 listy zamiast tabel w agregatach i indeksie; D3 atrybut `pisze`, `scalanie` opcjonalne; D4 nagłówek szablonu jako wzór; szkic sekcji wszystkich szablonów; `Brak.` zamiast „Brak uwag.” w recenzji.
- Warianty przyjęte bez zgody: `linie` jako klucz treści także dla sekcji prozy czytanych lub pisanych przez kod; osobny klucz na grupę pytań; dodatkowa wiedza w planie z listą plików (`dla:`); `Punkty rozszerzenia` i `Cykl życia` jako listy, punkt etapu może być `brak`; `punkty_frameworka` w nagłówku notatki jako zwykły tekst; stałe zdania w nagłówkach `index.md` (`_robocze/` pomiń) i `przeglad.md` (rację ma notatka).
- Odstępstwa od planu: tabela punktów rozszerzenia z planu 6.2 zamieniona na listę (D2); zmiana nagłówka szablonu notatki z kroku 11 (pola zamiast opisów) - wygląd notatki bez zmian.
- Testy: `test_formats.py` +24 (każdy szablon się wczytuje - `parametrize` po katalogu, komplet szablonów, nagłówek notatki, szablon wiedzy, domyślne atrybuty i `pisze`, prompt bez sekcji kodu, 4 nowe błędy szablonu); inżynier: 123 passed.
- Test użytkownika: pytest 123 passed; szablony zatwierdzone.
- Propozycja commita: „Krok 14: pozostałe formaty w formaty/”

### Krok 15. Przykładowa warstwa zespołu - ✅ (zgoda, O6)
- Co zrobione: `zespol/README.md` (szkic), `zespol/uwagi/wszyscy.md` („Nie traktuj dostępu do GIT-a jako wymaganego dostępu.”), `zespol/prompt_kilocode.md` (W7, znaczniki `{nazwa_robota}`, `{data}`), `zespol/wiedza/frameworki/roboforge.md` - szkic z kodu roboforge (`launcher.py`, `processing/flow.py`, `_worker.py`, `exceptions.py`, README): cykl życia (initialization → get_data → automation_process dla każdej transakcji → on_error → end_process), punkty rozszerzenia z zakresem, transakcja, wyjątki (BRE bez ponowień, inne wyjątki: `max_retry` = 1, błędy etapów) i osobliwości (`on_error` tylko gdy jest `end_process` - flow.py:110; tylko metody z `__dict__` klasy; `batch_size_limit` nieużywany); `zespol/wiedza/systemy/omni.md`, `crm.md` - fikcyjne opisy pod robota 03 (logowanie, role, ograniczenia, linia o dostępie do GIT jako test uwagi zespołu); `wiedza/python.md` (rdzeń). Config: sekcja `team: { dir: zespol }` z linią miejską; `TeamConfig` w `model.py`, `_build_team` w `config.py`.
- Decyzje zatwierdzone przez użytkownika: treść `roboforge.md` z osobliwościami (O6); fikcyjne OMNI (formularz WWW, `OMNI_USER`/`OMNI_PASSWORD`, `OMNI_RPA_READ`) i CRM (REST, `CRM_TOKEN`, `CRM_RPA_WRITE`, limit 100/min) pod robota 03 (get_data z CSV, OMNI → CRM, brak klienta = BRE); prompt dla kilocode; `team.dir`.
- Warianty przyjęte bez zgody: sekcja `team` wymagana; pole `punkt` we wzorach etapów (`wiedza_frameworku.md`, `przebieg_frameworku.md`) w odwrotnych apostrofach, `` `brak` `` dla etapu bez kodu; opisy etapów jako wcięte linie; `Rozpoznanie` w `python.md` bez spacji na końcu wzorców; test zgodności `roboforge.md` z szablonem.
- Odstępstwa od planu: brak.
- Testy: `test_config.py` +3 (katalog zespołu, brak `team`, nieznany klucz w `team`), `test_formats.py` +1 (`roboforge.md` zgodny z szablonem), `test_llm.py` - `team` w budowanym configu; inżynier: 127 passed.
- Test użytkownika: pytest 127 passed; `roboforge.md` i prompt zatwierdzone.
- Propozycja commita: „Krok 15: przykładowa warstwa zespołu”

### Krok 16. Baza wiedzy: `knowledge.py` - ✅
- Co zrobione: `decodagents/knowledge.py` - `load_knowledge(core_dir, team_dir, formats_dir)` (pliki `.md` z `wiedza/` i `zespol/wiedza/` z podkatalogami; plik zespołu o tej samej nazwie zastępuje plik rdzenia; nagłówek według `formaty/wiedza.md`, plik frameworka także sekcje według `formaty/wiedza_frameworku.md`; zły plik → `KnowledgeError` z nazwą pliku i listą problemów; punkty rozszerzenia z zakresem i wzorce plików frameworka jako dane), `knowledge_summary(files)` (spis dla plannera), `match_patterns(text, files)` (pliki wiedzy, których wzorce `Rozpoznanie` są w tekście, z numerami linii). `formats.read_head(text, template)` - odczyt nagłówka według wzoru nagłówka szablonu (brak linii poza opcjonalnymi, wartości spoza listy). `model.py` - `KnowledgeFile`, `ExtensionPoint`, `KnowledgeMatch`. `main.py` - wiedza wczytywana na starcie, przed katalogiem wyników (błąd wiedzy lub szablonu = błąd startu, kod 1); linia `wiedza: N plików: ...` w logu.
- Warianty przyjęte bez zgody: zastępowanie po nazwie pliku niezależnie od podkatalogu; ta sama nazwa dwa razy w jednej warstwie → błąd; brak katalogu wiedzy → pusta warstwa; wzorce `Rozpoznanie` jako zwykły tekst (z rozróżnianiem wielkości liter); podkatalog `wiedza` warstwy zespołu stały w `main.py`; wczytanie wiedzy w `main()` przed katalogiem wyników; `read_head` zwraca `NoteEntry` o rodzaju `naglowek`.
- Odstępstwa od planu: brak.
- Testy: `tests/unit/test_knowledge.py` - 10 (przykładowa baza wiedzy, zastępowanie, brak katalogów, 4 złe pliki, powtórzona nazwa, spis, dopasowanie z liniami); `test_formats.py` +2 (`read_head`); `test_main.py` +1 (zły plik wiedzy → kod 1 bez katalogu wyników) i linia `wiedza:` w logu; inżynier: 140 passed.
- Test użytkownika: pytest 140 passed; linia `wiedza:` na robocie 02 - OK.
- Propozycja commita: „Krok 16: knowledge.py - baza wiedzy rdzenia i zespołu”

### Krok 17. Prompty: `prompts.py` - ✅ (M3)
- Co zrobione: `decodagents/prompts.py` - `build_messages(prompts_dir, team_dir, agent, data)` → `[SystemMessage, HumanMessage]`: `prompts/<agent>/system.md` z doklejonymi uwagami `zespol/uwagi/wszyscy.md` i `zespol/uwagi/<agent>.md` w znaczniku `<uwagi_zespolu>` (zdanie o pierwszeństwie uwag z zastrzeżeniem, że szablon odpowiedzi obowiązuje; puste lub brakujące uwagi - bez znacznika); `user.md` przez Jinja2 ze `StrictUndefined`; `PromptError` z nazwą agenta (brak pliku promptu, brak zmiennej, błąd składni z numerem linii). `requirements.txt` + `jinja2`.
- Warianty przyjęte bez zgody: katalogi promptów i zespołu jako parametry (później z `RunContext`); wiadomości `langchain_core`; zastrzeżenie o szablonie w zdaniu o pierwszeństwie; znaczniki danych w szablonie `user.md`, nie w kodzie; prompty agentów powstają w krokach agentów (od 32).
- Odstępstwa od planu: brak.
- Testy: `tests/unit/test_prompts.py` - 7 (bez uwag, uwagi w kolejności i bez uwag innego agenta, pusty plik uwag, brak zmiennej, brak `system.md`/`user.md`, błąd składni); inżynier: 147 passed.
- Test użytkownika: `pip install jinja2`, pytest 147 passed - OK.
- Propozycja commita: „Krok 17: prompts.py - prompt bazowy, uwagi zespołu i dane z Jinja2 (M3)”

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

---

## Decyzje

| Krok | Decyzja | Warianty odrzucone | Kto (zgoda / tryb mieszany) |
|---|---|---|---|
| przed 1 | Zachowanie sekcji (scalanie, linie czytane przez kod, sekcja funkcji) opisane w szablonie jako dane; kod nie zna nazw sekcji | nazwy sekcji w logice kroków 13, 36, 41-42 | zgoda |
| przed 1 | `model.py` zakładany przy pierwszej potrzebie; O5 zamknięta: `@dataclass` | struktury w modułach, przeniesienie w kroku 21; Pydantic | zgoda |
| przed 1 | Notatki dla ról `source`, `config`, `launch`; `doc`, `dependency`, `other` tylko w drzewie `index.md` | notatka dla każdego pliku | zgoda (wybór inżyniera na prośbę użytkownika) |
| przed 1 | Raport kopiowany do plików projektu claude.ai po każdym wpisie | tylko kopia na dysku | zgoda |
| 1 | `.idea/` i `.vscode/` w `.gitignore` | tylko lista z planu | tryb mieszany |
| 1 | Docstring modułu w `decodagents/__init__.py` i `tests/__init__.py` | puste pliki | tryb mieszany |
| 2 | Funkcje testowe z jednozdaniowym docstringiem | testy bez docstringów | tryb mieszany |
| 2 | Instalację w venv i pytest uruchamia użytkownik; inżynier sprawdza składnię `py_compile` | - (ograniczenie środowiska) | tryb mieszany |
| 3 | `load_config` zwraca `@dataclass`-y z `model.py` | słownik z YAML | zgoda |
| 3 | Zatrzymanie na pierwszym błędzie | zbieranie wszystkich błędów | zgoda |
| 3 | Nieznany klucz → błąd z listą dozwolonych; agent bez profilu → błąd z listą profili | ignorowanie nieznanych kluczy | zgoda |
| 3 | `provider` niesprawdzany; istnienie katalogów z `paths` niesprawdzane | lista dozwolonych dostawców; sprawdzanie katalogów w configu | zgoda |
| 3 | Cała sekcja `llm` od razu (z `max_concurrency`, `form_fix_attempts`) | klucze dopisywane w krokach 31 i 34 | zgoda |
| 3 | Testy w `tmp_path` + test `config.yaml` z repo | bez testu configu z repo | zgoda |
| 3 | Brak pliku i błąd YAML jako `ConfigError`; sekcja niebędąca słownikiem → `ConfigError` | wyjątki biblioteki / `AttributeError` | tryb mieszany |
| 3 | Reguła 8 także w funkcjach testowych | testy w jednej linii | tryb mieszany |
| 4 | `write_text(output_dir, ...)` - zwykłe funkcje | klasa `Output` z metodami | tryb mieszany |
| 4 | Pusty istniejący katalog wyników przejmowany (znacznik) | błąd dla każdego katalogu bez znacznika | tryb mieszany |
| 4 | Końce linii w wynikach zawsze `\n` | końce linii systemu | tryb mieszany |
| 4 | Gotowe polecenia commita do skopiowania po każdym kroku | sama treść commita | zgoda (prośba użytkownika) |
| 5 | `RunLog` - zapis linia po linii (otwarcie i zamknięcie pliku przy każdej linii) | otwarty plik z `flush`; moduł `logging` | tryb mieszany; `logging` - zgoda: odłożony na koniec projektu |
| 5 | Etap jako `with run_log.stage(...)`; traceback tylko przez `error()` | para `start`/`finish`; traceback w `stage` | tryb mieszany |
| 5 | Blokada wątków w `RunLog` dopiero w kroku 34 | blokada od razu | tryb mieszany |
| 6 | Błędy startu jedną linią na ekranie, bez tracebacku; nieoczekiwany błąd: traceback tylko w logu | traceback na ekranie | tryb mieszany |
| 6 | `--tylko-skan` i `--od-notatek` zwracają „jeszcze niedostępne” do kroków 29 i 39 | `--tylko-skan` działający jak zwykły przebieg | tryb mieszany |
| 6 | Test `main.py` przez `main(argv)` | uruchamianie procesu | tryb mieszany |
| 7 | Plugin `langsmith` w pytest zostaje (ostrzeżenia nieszkodliwe) | `-p no:langsmith` w poleceniu; `pytest.ini` | zgoda |
| 8 | Wyjątek biblioteki → `LlmError` z celem wywołania | przepuszczenie wyjątku | tryb mieszany |
| 8 | `finish_reason` `length` i `max_tokens` jako ucięcie | tylko `length` | tryb mieszany |
| 8 | Agent w logu przez funkcję `log`, nie parametr `invoke_text` | parametr `agent` | tryb mieszany |
| 8 | Bez własnych ponowień przy błędach sieci (`ChatOpenAI.max_retries`) | pętla ponowień w `invoke_text` | tryb mieszany |
| 9 | Diagnostyka wypisuje tylko nazwy zmiennych, nie adres | wypisywanie adresu endpointu | tryb mieszany |
| 9 | Blok ``` w odpowiedzi jako uwaga; błąd sprawdzenia nie przerywa pozostałych | błąd; zatrzymanie na pierwszym | tryb mieszany |
| 9 | Test jednostkowy `run_checks` na udawanym modelu | diagnostyka bez testów | tryb mieszany |
| 10 | Zużycie zbiera `progress.py` (`record_call`, `usage_markdown`, `usage_total_line`) | osobny moduł `usage.py` | tryb mieszany |
| 10 | Koszt `-` gdy modelu nie ma w `pricing`; suma też `-` | koszt 0 | tryb mieszany |
| 10 | Koszt z 4 miejscami po przecinku, bez symbolu waluty | stała waluta | tryb mieszany |
| 10 | `_robocze/zuzycie.md` zapisywany także po nieudanym przebiegu | zapis tylko po sukcesie | tryb mieszany |
| 10 | `zuzycie.md` składany kodem, bez szablonu w `formaty/` | szablon w `formaty/` | tryb mieszany |
| 11 | Wszystkie sekcje zawsze obecne; pusta opcjonalna = `Brak.` | pomijanie pustych sekcji | zgoda |
| 11 | Linia `Rola:` w nagłówku notatki; wymagalność sekcji zależna od roli (`Funkcje` wymagane tylko dla `source`) | wymagalność niezależna od roli; osobne szablony per rola | zgoda |
| 11 | Atrybuty sekcji w pierwszej linii komentarza (wymagalność, `scalanie`, `linie`) | osobna linia na atrybut; nazwy sekcji w kodzie | zgoda (atrybuty w jednej linii: tryb mieszany) |
| 11 | Linie czytane przez kod: listy z separatorem ` - `, czytane od obu końców | tabele | zgoda |
| 11 | `Zakres`: przebieg / transakcja / błąd / brak, wpisywany przez kod z planu | wartości z wiedzy frameworka | tryb mieszany |
| 12 | Składnia linii jako wzory w komentarzach szablonu (`wzór:`, `wzór podrzędny:`, `wzór elementu listy:`, `wartości`) | wyrażenia regularne w kodzie; proza w szablonie | tryb mieszany |
| 12 | `template_for_prompt`: wymagalność, instrukcja, wzory, wartości; bez `scalanie`, `linie`, nagłówka | cały szablon; same nazwy sekcji | tryb mieszany |
| 12 | `check_form` pomija nagłówek i komentarze; rola pliku jako parametr | odczyt `Rola:` z dokumentu | tryb mieszany |
| 12 | Każda linia bez wcięcia w sekcji z wzorami musi pasować do wzoru | tolerowanie zdań wstępu | tryb mieszany |
| 12 | `Brak.` i `brak` - ogólne słowa formatu w kodzie | definicja w każdym szablonie | tryb mieszany |
| 13 | Jeden ogólny `NoteEntry` (rodzaj z `linie`, pola ze wzorów) | osobne klasy wpisów per rodzaj | tryb mieszany |
| 13 | Linia w pliku robota jako pole wpisu; linia w notatce jako `note_line` | jedno pole lokalizacji | tryb mieszany |
| 13 | Numer czynności przy scalaniu = pierwsze pole liczbowe wzoru pozycji | nazwa pola `nr` w kodzie | tryb mieszany |
| 13 | Treść sekcji identyczna z wcześniejszym kawałkiem pomijana przy scalaniu | dopisywanie wszystkiego | tryb mieszany |
| 13 | `dopisz`/`unikalne` łączone `\n`, `cel` pustą linią | pusta linia wszędzie | tryb mieszany |
| 14 | Pliki zbiorcze kodu też według szablonów: kod wypełnia wzory, zna tylko klucz `linie` i nazwy pól | kod pisze pliki sam, szablon jako dokumentacja | zgoda |
| 14 | Listy z ` - ` w agregatach, indeksie i wiedzy frameworka | tabele | zgoda |
| 14 | Atrybut `pisze: kod / model` (domyślnie model); `scalanie` opcjonalne (domyślnie dopisz) | sekcje kodu bez oznaczenia; `scalanie` obowiązkowe | zgoda |
| 14 | Nagłówek szablonu jako wzór (pola, `wartości`, `opcjonalne`, `wzór elementu listy`, `kiedy czytać`) | nazwy linii nagłówka w kodzie | zgoda |
| 14 | `linie` jako klucz treści także dla sekcji prozy; klucz unikalny w szablonie | klucze tylko dla sekcji z wzorami | tryb mieszany |
| 14 | Osobny klucz na grupę pytań kontrolnych; dodatkowa wiedza w planie z listą plików `dla:` | jeden klucz; wiedza bez przypisania | tryb mieszany |
| 15 | `roboforge.md` z kodu frameworka, osobliwości zapisane wprost (O6) | opis tylko z README frameworka | zgoda |
| 15 | Fikcyjne OMNI i CRM dopasowane do robota 03 | systemy dopisane po kroku 18 | zgoda |
| 15 | Sekcja `team` wymagana w configu | opcjonalna z domyślnym `zespol` | tryb mieszany |
| 15 | Pole `punkt` we wzorach etapów w odwrotnych apostrofach, `` `brak` `` dla etapu bez kodu | apostrofy w wartości pola | tryb mieszany |
| 16 | Plik zespołu zastępuje plik rdzenia po nazwie pliku; ta sama nazwa dwa razy w warstwie → błąd | porównanie ścieżki względnej; ciche zastąpienie | tryb mieszany |
| 16 | Brak katalogu wiedzy → pusta warstwa | błąd | tryb mieszany |
| 16 | Wzorce `Rozpoznanie` jako zwykły tekst | wyrażenia regularne | tryb mieszany |
| 16 | Wiedza wczytywana w `main()` przed katalogiem wyników; błąd wiedzy = błąd startu | wczytanie w etapie przebiegu | tryb mieszany |
| 17 | Katalogi promptów i zespołu jako parametry `build_messages` | stałe ścieżki w module | tryb mieszany |
| 17 | Zdanie o pierwszeństwie uwag zespołu z zastrzeżeniem, że szablon odpowiedzi obowiązuje | samo pierwszeństwo uwag | tryb mieszany |
| 17 | Znaczniki danych obcych w szablonie `user.md` | znaczniki doklejane w kodzie | tryb mieszany |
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
