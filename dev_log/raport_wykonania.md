# decodagents v2 - raport wykonania

> Postęp względem `dev_log/plan_kroki.md` (kroki) i `dev_log/plan.md` (wymagania i ustalenia). Uzupełniany przez inżyniera po każdym kroku; zamknięta faza przechodzi do archiwum `dev_log/raport_wykonania_fazy_<litera>.md`. Raport v1: `dev_log/v1/`.
> Legenda: ✅ zrobione · 🟡 w toku / częściowo · ⬜ nie zaczęte

## Podsumowanie

| Faza | Status |
|---|---|
| A - Fundament (kroki 1-6) | ✅ (archiwum) |
| B - Model, szablony i prompty (7-11) | ✅ (archiwum) |
| C - Formaty i wiedza (12-14, z 13a) | ✅ (archiwum) |
| D - Skan i graf (15-18) | ✅ (archiwum) |
| E - Notatki (19-26) | ✅ (archiwum) |
| F - Przebiegi, pytania i index (27-31) | ✅ (archiwum) |
| G - Rozszerzalność i porządek (32-34) | 🟡 (kroki 32-34a ✅, zamknięcie fazy po potwierdzeniu) |
| H - Wdrożenie i zamknięcie (35-37) | ⬜ |

Kamienie milowe: M1 szkielet (krok 6) ✅ · M2 model, szablony, prompty (11) ✅ · M3 formaty i wiedza (14) ✅ · M4 skan w grafie (18) ✅ · M5 notatki (26) ✅ · M6 komplet wyników i porównanie z v1 (31) ✅ · M7 rozszerzalność i rozmiar kodu (34) ⬜ · M8 wdrożenie, dokumentacja, zamknięcie (37) ⬜

Archiwum zamkniętych faz: `dev_log/raport_wykonania_fazy_A-C.md` (kroki 1-14 z 13a, z wpisami kroków i stanem po kroku 13), `dev_log/raport_wykonania_fazy_D.md` (kroki 15-18, ze stanem po kroku 18), `dev_log/raport_wykonania_fazy_E.md` (kroki 19-26, ze stanem po kroku 26), `dev_log/raport_wykonania_fazy_F.md` (kroki 27-31, ze stanem po kroku 31; zestawienie z v1: `dev_log/porownanie_v1_v2.md`).

Stan po ostatnim kroku (krok 34): `python -m pytest tests/unit` → 448 passed, 2 skipped (test kontraktu czeka na projekty `uipath` i `nice`) · **logika pakietu (`python -m tests.logic_lines`) → 2149**; największe moduły: `agents/file_note.py` 253, `formats.py` 146, `scanner.py` 144, `agents/planner.py` 135, `technologies/python.py` 115, `llm.py` 109, `config.py` 101, `graph.py` 101, `tools.py` 92, `agents/index_writer.py` 92, `agents/flow_writer.py` 86, `run.py` 82, `output.py` 81, `technologies/base.py` 74, `prompts.py` 69, `progress.py` 68, `agents/examiner.py` 65, `note_check.py` 60, `generate.py` 59, `knowledge.py` 50, `reports.py` 45, `chunks.py` 37, `context.py` 36, `model.py` 35, `state.py` 10 · cel całości ≤ ok. 2150 (zapas 1 linia; w fazie G logika ma maleć, nie rosnąć); przekroczone budżety: `tools.py` 92/90, `run.py` 82/80 (krok 20a, po kroku 34), `reports.py` 45/40 (krok 25) - za zgodą użytkownika; `flow_writer.py` 86/80 (+7,5%), `examiner.py` 65/60 (+8%), `graph.py` 101/95 (+6,3%), `technologies/base.py` 74/70 (+5,7%) - reguła 10%. Profile w `config.yaml` przywrócone: `medium` dla planner, analyst, editor, reviewer, flow_writer, `small` dla examiner.
---

## Kroki

<!-- Wzór wpisu (15-25 linii; szczegóły są w kodzie i w historii git):
### Krok N. Tytuł - ✅
- Co zrobione (pliki, klasy, najważniejsze metody).
- Przeniesione z v1 (pliki źródłowe) / napisane od nowa.
- Decyzje i odstępstwa od planu (szczegóły w `dev_log/raport_wykonania_decyzje.md`).
- Testy: pliki testowe, wynik pytest.
- Test użytkownika: wynik.
- Propozycja commita: „Krok N: …”
Zamknięta faza przechodzi do `dev_log/raport_wykonania_fazy_<litera>.md`; kopia w projekcie claude.ai tylko przy zamknięciu fazy.
-->

Wpisy faz otwartych dopisujemy poniżej.

(Faza E zamknięta: wpisy kroków 19-26 w `dev_log/raport_wykonania_fazy_E.md`.)

(Faza F zamknięta: wpisy kroków 27-31 w `dev_log/raport_wykonania_fazy_F.md`.)

### Krok 32. Przepis dla autora technologii - ✅
- **Co zrobione:** `decodagents/technologies/README.md` - przepis dla kolegi od UiPath i NICE: tabela kontraktu, wymagania wobec kodu klasy, pięć kroków (klasa, wpis w `config.yaml`, pliki w `wiedza/`, projekt przykładowy, sprawdzenie), uwaga o kolejności technologii w configu (węższa przed szerszą, bo Python rozpoznaje każdy projekt z `.py`) i kompletny działający przykład „Toy” (pliki `.toy`, jednostki `sub nazwa ... end`, punkt wejścia z podprogramem `main`).
- **Sucha próba:** `test_technology_from_readme_runs_through_whole_graph` (`test_technology_contract.py`): jedyny blok kodu Pythona z README jest zapisywany jako plik technologii `fake_toy.py`, a robot z plikami `.toy` i `.yml` przechodzi cały graf (skan, plan, notatki, przebieg, pytania, index) na udawanym modelu. Sprawdzone: technologia z configu, punkt wejścia z technologii, jednostki z zakresem linii, kolejność czytania od punktu wejścia, notatki bez błędów, kod dla modelu z numerami linii, `index.md` z nazwą technologii. Dowód, że nowa technologia nie wymaga zmian w grafie, agentach, formatach i promptach; przykład w dokumencie nie może się rozjechać z kontraktem (zmiana przykładu albo kontraktu wywala test; mutacja sprawdzona).
- **Zmiana pomocnika testów:** `make_graph_context(..., technologies_lst=None)` w `test_graph.py` podmienia listę technologii z configu repozytorium.
- **UiPath i NICE:** bez zmian (puste klasy z opisem w docstringach plików); implementuje je później kolega, udawany UiPath nie był potrzebny, bo kontrakt sprawdza technologia Toy.
- **Rozmiar:** logika pakietu bez zmian (2149; README i testy nie liczą się do logiki).
- **Testy:** `python -m pytest tests/unit` → 446 passed, 2 skipped (test kontraktu na projektach przykładowych czeka na `uipath` i `nice`).
- **Test użytkownika:** przeczytanie `technologies/README.md` - zaakceptowane.
- Propozycja commita: „Krok 32: przepis dla autora technologii i sucha próba z technologią Toy”.

### Krok 33. README projektu - ✅
- **Co zrobione:** `README.md` (127 linii, zastępuje trzy linie opisu): po co program i co robi z robotem (tylko `decodagents_notes/`, maskowanie sekretów), instalacja (`venv`, `requirements.txt`, Python 3.14), zmienne `LLM_API_KEY` i `LLM_BASE_URL` (w PowerShellu) i `python -m tests.probe_llm --profile ...` jako pierwsze sprawdzenie, uruchomienie `python main.py <robot>` (etapy na ekranie, podsumowanie, `run_log.txt`, czyszczenie katalogu wyników tylko ze znacznikiem, orientacyjny koszt z robota 03 na `medium`), struktura wyników, użycie w kilocode (otworzyć samo `decodagents_notes`, wkleić `starting_prompt.md`, sprawdzić pytaniami kontrolnymi), baza wiedzy (`wiedza/index.md` dla każdego agenta, dowolna forma plików, pusty plik = brak wiedzy → `braki_wiedzy.md`, `paths.wiedza`), tabela kluczy `config.yaml` z ostrzeżeniem o limicie profilu `small`, testy i `logic_lines`, odsyłacze do `AGENTS.md`, `formaty/README.md`, `technologies/README.md`, `dev_log/`.
- **Sprawdzone z kodem:** nazwy zmiennych i profili z `config.yaml`, nazwy etapów logu (`scan`, `planner`, `flows`, `index`), zachowanie `OutputDir` (znacznik), liczby kosztu z `dev_log/porownanie_v1_v2.md` (robot 03: 29 wywołań, 199,5 s, 289 518 tokenów wejścia, 83 769 wyjścia).
- **Rozmiar i testy:** bez zmian kodu (logika 2149; 446 passed, 2 skipped).
- **Test użytkownika:** README przeszedł od zera w nowym oknie PowerShell - zaakceptowane.
- Propozycja commita: „Krok 33: README projektu”.

### Krok 34. Przebieg kontrolny i rozmiar kodu - ✅
- **Kod (odłożone z kroku 31, zgoda użytkownika):** sekcja `Punkty wejścia` w `index.md` (`IndexWriter._build_entrypoints`: odsyłacz do notatki i powód ze skanu, bez plików bez notatki, `Brak.` bez punktów; nowa sekcja o stałej nazwie w `formaty/index.md`, `formaty/README.md`, `plan.md` 6.3) i linia podsumowania `notatki: X z Y plików, bez notatki: Z (powody: index.md, sekcja Pokrycie)` w `run.py`. „Punkty frameworka” skreślone (wypadły z planu wcześniej). Miejsce: usunięte zdublowane sprawdzenie katalogu robota w `run.py` (`RunError`, `_check_project`; to samo sprawdza `OutputDir` z tym samym komunikatem i kodem 1) i parametry przebiegu w jednej linii logu.
- **Dokumentacja dla autorów technologii (prośba użytkownika):** `technologies/uipath.py` i `nice.py` - w opisie modułu osiem kroków dla dewelopera, który nie zna projektu (co zrobić w którym pliku, kolejność technologii w configu, wiedza, sprawdzenie), w opisie klasy gotowy szkielet pięciu metod z docstringami `Jak zaimplementować:` do skopiowania (sprawdzone: po wklejeniu kod się kompiluje i zachowuje jak dziś); `technologies/base.py` - opis, kiedy rdzeń woła którą metodę, i akapity `Jak zaimplementować:` w metodach kontraktu; `technologies/README.md` dostosowany. Klasy zostały puste, bo prawdziwe metody-zaślepki kosztowałyby ok. 20 linii logiki ponad cel 2150.
- **Standardy:** nowy `general_coding_standards.md` (ogólne standardy zespołu: zasady nadrzędne - prostota, liniowość, jedna odpowiedzialność, niezależność modułów, oddzielenie stanu od pomocników, tekst przed kodem; kod obiektowy, moduły i kontrakty, styl, komentarze, docstringi, błędy, testy, rozmiar, dokumentacja, praca z modelem AI z zasadą dopisywania nowych reguł za zgodą dewelopera); kopia w `architecture/general_coding_standards.md` (dysk i projekt claude.ai). `AGENTS.md` zawiera już tylko zasady tego projektu i odsyła do standardów; odwołania do numerów reguł w docstringach `llm.py` i `scanner.py` zamienione na nazwy.
- **Przebieg kontrolny (docelowe profile: `medium`, egzaminator `small`, `max_concurrency: 4`), v2 wobec v1 (wywołania, tokeny wejścia/wyjścia, czas):**

| Robot | v1 | v2 |
|---|---|---|
| 01k | 39, 398 385 / 120 895, 287,8 s | 29, 257 733 / 67 397, 193,2 s |
| 02 | 25, 273 241 / 87 250, 279,7 s | 20, 193 282 / 59 184, 190,7 s |
| 03 | 32, 330 397 / 119 782, 330,4 s | 32, 331 255 / 95 227, 230,6 s |

  Wszystkie notatki powstały (8/8, 5/5, 8/8; bez ucięć z kroku 31 na `small`), `Pokrycie` zawiera tylko sekrety i puste pliki, żadna uwaga recenzji nie została bez poprawki, pytania kontrolne: 24, 15, 24, braki wiedzy wskazują ParaBank i RPA Challenge (01k), API hurtowni (02), OMNI i CRM (03). Obserwacje bez zmian w kodzie: plik z punktem wejścia z dwóch powodów (blok `__main__` i `run.bat`) występuje w `Punktach wejścia` dwa razy (zamierzone, każdy powód osobno); w robocie 02 plik danych wynikowych `dane/wyjscie/wyniki_20261124.json` dostaje notatkę jako konfiguracja (wzorzec `*.json` w `scan.roles.config`) - do rozważenia przez zespół jako wpis w `scan.ignore` robota albo zmiana wzorca. `max_concurrency` bez zmian (przebiegi po ok. 3-4 minuty).
- **Rozmiar:** logika pakietu 2149 (cel ok. 2150; v1: 3334, −36%); linie pakietu 6068 (v1: 6834); węzły grafu 6 (v1: 16); klasy danych 6 (v1: 27); szablony 9 (v1: 17); linie testów 8427 (v1: 6244) - testy ok. 1,4× pakietu, porządek pomocników testów w kroku 34a. Zmienione moduły: `index_writer.py` 89 → 92 (budżet 120), `run.py` 85 → 82 (budżet 80, +2,5%, reguła 10%).
- **Testy:** 448 passed, 2 skipped; nowe: `Punkty wejścia` w indeksie, podsumowanie z jednym plikiem bez notatki (oba sprawdzone mutacją).
- **Test użytkownika:** przebiegi 01k, 02, 03 - wyniki poprawne (sprawdzone przez inżyniera na prośbę użytkownika).
- Propozycja commita: „Krok 34: punkty wejścia w indeksie, linia podsumowania notatek, przebieg kontrolny, standardy kodowania i instrukcje dla autorów technologii”.

### Krok 34a. Wspólne pomocniki testów - ✅
- **Co zrobione:** nowy `tests/helpers.py` (importowany jako `_helpers`): `REPO_DIR`, `REPO_CONFIG`, `write_file`, `write_project_file`, `make_project_with_files`, `read_output_text`, `read_log_text`, `read_log_lines`, `capture_printed_lines` (pary linia-strumień), `make_fake_chat_model`, `PLAIN_NOTE_TEXT`, `make_plan_text`, `make_questions_part`, `make_questions_text`, `make_flow_text`, `make_respond_function`, `make_graph_context`, robot testowy agentów (`MAIN_TEXT`, `HELPER_TEXT`, `AGENT_ROBOT_FILES_DIC`, `make_plan`, `find_source_file`, `make_file_note`). Usunięte kopie z 20 plików testów: 4× zapis pliku, 2× zapis pliku robota, 3× odczyt logu po liniach, 6× odczyt logu jako tekst, 5× odczyt pliku wyników, 2× udawany model z listy, 2× przechwycenie ekranu, 8× stała ścieżki configu i repozytorium (plus 9 ścieżek liczonych ręcznie w testach). `make_file_note` i `make_planner` budują kontekst przez `make_graph_context` (bez powtórzonego tworzenia configu, logu i kontekstu); atrapa modelu w `test_run.py` używa `make_respond_function` zamiast własnej kopii tej samej logiki.
- **Importy krzyżowe między plikami testów:** z 12 do 0 (wcześniej m.in. `test_graph` z `test_planner` i `test_file_note`, `test_index_writer` z `test_examiner` i `test_graph`).
- **Zostawione lokalnie (inny kształt, nie kopia):** przechwycenie ekranu w `test_probe_llm.py` (dwie listy: ekran i ekran błędów), odczyt logu z katalogu robota w `test_run.py`, `copy_example_project` w `test_graph.py`.
- **Rozmiar testów:** 8468 → 8268 linii (−200), logika testów 4468 → 4361 (−107); testy ok. 1,36× pakietu (6068). Mniej, niż szacowałem przed krokiem (−250 do −400): największe pliki testów (`test_formats.py`, `test_file_note.py`) to głównie przypadki i teksty szablonów, a nie powielone pomocniki. Cel „testy ≤ kod” zostaje orientacyjny (decyzja z kroku 34).
- **Logika pakietu:** bez zmian (2149).
- **Testy:** 448 passed, 2 skipped (te same testy, żadne sprawdzenie nie zostało usunięte); mutacja w `make_respond_function` (recenzent zwraca uwagi) wywala testy grafu i przebiegu, po przywróceniu przechodzą.
- **Test użytkownika:** `python -m pytest tests/unit` - do potwierdzenia.
- Propozycja commita: „Krok 34a: wspólne pomocniki testów (tests/helpers.py)”.

---

## Decyzje

Tabela decyzji faz otwartych (wiersze po każdym kroku) jest w `dev_log/raport_wykonania_decyzje.md`; decyzje zamkniętych faz w `dev_log/raport_wykonania_decyzje_fazy_<litera>.md` (A-C, D, E, F).
