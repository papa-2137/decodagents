# decodagents v2 - raport wykonania

> Postęp względem `dev_log/plan_kroki.md` (kroki) i `dev_log/plan.md` (wymagania i ustalenia). Uzupełniany przez inżyniera po każdym kroku. Raport v1: `dev_log/v1/`.
> Legenda: ✅ zrobione · 🟡 w toku / częściowo · ⬜ nie zaczęte

## Podsumowanie

| Faza | Status |
|---|---|
| A - Fundament (kroki 1-6) | 🟡 |
| B - Model, szablony i prompty (7-11) | ⬜ |
| C - Formaty i wiedza (12-14) | ⬜ |
| D - Skan i graf (15-18) | ⬜ |
| E - Notatki (19-26) | ⬜ |
| F - Pliki przekrojowe i index (27-31) | ⬜ |
| G - Rozszerzalność i porządek (32-34) | ⬜ |
| H - Wdrożenie i zamknięcie (35-37) | ⬜ |

Kamienie milowe: M1 szkielet (krok 6) ⬜ · M2 model, szablony, prompty (11) ⬜ · M3 formaty i wiedza (14) ⬜ · M4 skan w grafie (18) ⬜ · M5 notatki (26) ⬜ · M6 komplet wyników i porównanie z v1 (31) ⬜ · M7 rozszerzalność i rozmiar kodu (34) ⬜ · M8 wdrożenie, dokumentacja, zamknięcie (37) ⬜

Stan po ostatnim kroku (krok 2): `python -m pytest tests/unit` → 28 passed (17 ostrzeżeń `DeprecationWarning` z pluginu `langsmith` - zostawione) · linie pakietu `decodagents/` → 159 · linie testów `tests/` → 180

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
