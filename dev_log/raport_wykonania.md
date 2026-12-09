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
| F - Przebiegi, pytania i index (27-31) | 🟡 (krok 30) |
| G - Rozszerzalność i porządek (32-34) | ⬜ |
| H - Wdrożenie i zamknięcie (35-37) | ⬜ |

Kamienie milowe: M1 szkielet (krok 6) ✅ · M2 model, szablony, prompty (11) ✅ · M3 formaty i wiedza (14) ✅ · M4 skan w grafie (18) ✅ · M5 notatki (26) ✅ · M6 komplet wyników i porównanie z v1 (31) ⬜ · M7 rozszerzalność i rozmiar kodu (34) ⬜ · M8 wdrożenie, dokumentacja, zamknięcie (37) ⬜

Archiwum zamkniętych faz: `dev_log/raport_wykonania_fazy_A-C.md` (kroki 1-14 z 13a, z wpisami kroków i stanem po kroku 13), `dev_log/raport_wykonania_fazy_D.md` (kroki 15-18, ze stanem po kroku 18), `dev_log/raport_wykonania_fazy_E.md` (kroki 19-26, ze stanem po kroku 26).

Stan po ostatnim kroku (krok 30): `python -m pytest tests/unit` → 444 passed, 2 skipped (test kontraktu czeka na projekty `uipath` i `nice`) · **logika pakietu (`python -m tests.logic_lines`) → 2148**; największe moduły: `agents/file_note.py` 253, `formats.py` 146, `scanner.py` 144, `agents/planner.py` 135, `technologies/python.py` 115, `llm.py` 109, `config.py` 101, `graph.py` 101, `tools.py` 92, `agents/index_writer.py` 88, `agents/flow_writer.py` 86, `run.py` 85, `output.py` 81, `technologies/base.py` 74, `prompts.py` 69, `progress.py` 68, `agents/examiner.py` 65, `note_check.py` 60, `generate.py` 59, `knowledge.py` 50, `reports.py` 45, `chunks.py` 37, `context.py` 36, `model.py` 35, `state.py` 10 · cel całości ≤ ok. 2150 (zapas 2 linie; w fazie G logika ma maleć, nie rosnąć); przekroczone budżety: `tools.py` 92/90, `run.py` 85/80 (krok 20a), `reports.py` 45/40 (krok 25) - za zgodą użytkownika; `flow_writer.py` 86/80 (+7,5%), `examiner.py` 65/60 (+8%), `graph.py` 101/95 (+6,3%), `technologies/base.py` 74/70 (+5,7%) - reguła 10%. Do ostatniego testu (krok 31) wszyscy agenci w `config.yaml` mają profil `small` (oszczędność tokenów); przed porównaniem z v1 przywrócić `medium` (poza `examiner`).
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

### Krok 27. Przebiegi: `FlowWriter` - ✅
- **Co zrobione:** `agents/flow_writer.py`: `FlowWriter(context, project_map, plan, notes_lst)` z `run()` (wczesne wyjście z wpisem w logu, gdy żadna notatka nie ma tekstu) → `_load_note_template` → `_write_flows` (po kolei, każdy w `try/except Exception`: `_choose_flows` → `_generate_flow` → `_save_flow`; `_collect_fragments`, `_read_knowledge`). Robot z frameworkiem z planu: `przebieg_frameworku.md` i `przebieg_transakcji.md`, bez frameworka: `przebieg.md`; nagłówek (tytuł z nazwą robota, `Wygenerowano:`) pisze kod, sekcje model.
- **Źródła z notatek (1A):** nowa metoda `Template.read_sources()` czyta linię `źródła z notatek: <sekcja>, <sekcja>` z szablonu przebiegu (poza promptem); we wszystkich trzech szablonach domyślnie Cel, Czynności, Błędy i wyjątki, Systemy i dostępy. Nowa sekcja przebiegu i jej źródła = zmiana tylko w szablonie. Komentarze `dev:` szablonów przebiegów mówią, że listę źródeł zmienia się w szablonie; notki `STAŁA NAZWA` w `notatka.md` i tabela w `formaty/README.md` nie wiążą już tych sekcji z kodem `FlowWriter` (lista stałych nazw notatki bez `Systemy i dostępy`).
- **Prompt:** `prompts/flow_writer/system.md` i `user.md` (jeden agent `flow_writer`, rodzaj przebiegu `frameworku`/`transakcji`/`bez_frameworka` wybiera zadanie w `user.md`); wejście: wycinki sekcji w kolejności czytania ze skanera (sekcje puste i `Brak.` oraz notatki bez wycinków pominięte), punkty wejścia, podsumowanie planu, plik wiedzy frameworka z planu i `wiedza/index.md` (od `PromptBuilder`).
- **Węzeł `flows`:** `file_note → flows → reports → END` (graf liniowy); węzeł zwraca usterki do `problems_lst` (`[flow_writer] <przebieg>: ...`).
- **Odstępstwo od planu:** konstruktor z `project_map` (nazwa robota, kolejność czytania, punkty wejścia, technologia); plan podawał `(context, plan, notes)`.
- **Rozmiar:** logika pakietu 1973; `flow_writer.py` 86 (budżet 80, +7,5%, reguła 10%: czytanie źródeł, składanie wycinków i izolacja błędu jednego przebiegu), `graph.py` 75 → 84 (budżet 95), `formats.py` 133 → 141 (budżet 180). Oszczędności zgodnie z zapowiedzią: tabela przebiegów jako dane, `cut_section` i `Generation` zamiast własnego kodu, jedna pętla z `try/except`, bez osobnych węzłów.
- **Testy:** `test_flow_writer.py` (6: dwa przebiegi z nagłówkiem i wiedzą, jeden bez frameworka, wycinki w kolejności czytania i bez sekcji spoza źródeł, brak notatek, awaria pierwszego przebiegu, usterki formy zapisane z przebiegiem; 5 mutacji zabitych), `test_formats.py` (+`read_sources` i źródła szablonów z repozytorium istnieją w notatce), `test_graph.py` (+2: kolejność `file_note` → `flows` → `reports`, awaria przebiegu nie psuje reszty; pomocnik `make_flow_text`), `test_run.py` (4 wywołania modelu, `przebieg.md`). Wynik: 412 passed, 2 skipped.
- **Test użytkownika:** przebiegi robotów 01k, 03 (dwa pliki) i 02 (`przebieg.md`); ocena i porównanie z wzorcami v1 - wynik do oceny przez użytkownika.
- Propozycja commita: „Krok 27: przebiegi (FlowWriter)”.

### Krok 29. Pytania kontrolne: `Examiner` - ✅
- **Co zrobione:** `agents/examiner.py`: `Examiner(context, project_map, source_file)` z `run()` → `_load_template` (`formaty/pytania_kontrolne.md`) → `_read_code` (`TechnologyLoader.read_code`, kod z numerami linii i zamaskowanymi sekretami) → `_generate` (`Generation`, kontrola dodatkowa `QuestionCheck`). Zwraca sekcję `Pytania` w formie szablonu albo pusty tekst; własne błędy (model, odczyt) łapie sam: linia w logu i wpis `[examiner] <plik>: ...` w `problems_lst`.
- **`QuestionCheck`:** dokładnie trzy pytania (`QUESTIONS_COUNT = 3`), pod każdym jedna linia ``Gdzie w kodzie: `<plik>`:<linia>``; plik musi być badanym plikiem, linia w zakresie 1..liczba linii pliku. Zła linia wraca do modelu jako usterka formy (poprawka przez `Generation`); usterki, które zostały po poprawkach, idą do `problems_lst` razem z pytaniami.
- **Prompt:** `prompts/examiner/system.md`, `user.md` (z v1, zawężone do trzech pytań i jednej linii miejsca); wejście: plik, rola, robot, kod z numerami linii, szablon; bez notatek i wiedzy (pytania wynikają z kodu).
- **Węzeł `examiner`:** po `flows` jedno `Send` na plik z notatką (tekst niepusty), reducer `questions_lst` (pary ścieżka, pytania), potem `reports` (graf: `scan → planner → file_note×N → flows → examiner×N → reports`). Plik `notatki/pytania_kontrolne.md` składa `IndexWriter` (krok 30); w kroku 29 pytania są tylko w stanie grafu.
- **Wspólny odczyt kodu:** `TechnologyLoader.read_code(technology_name, relative_path)`; używa go też `FileNote` (`_load_code_text`).
- **Rozmiar:** logika pakietu 2053; `examiner.py` 65 (budżet 60, +8%, reguła 10%: kontrola miejsc i izolacja błędów w klasie, węzeł grafu cienki), `graph.py` 84 → 99 (budżet 95, +4%), `technologies/base.py` 68 → 74 (budżet 70, +5,7%).
- **Testy:** `test_examiner.py` (13: kontrola miejsc `parametrize` - poprawne, ostatnia linia, dwa i cztery pytania, inny plik, linia 0, linia za plikiem; brak miejsca; prompt z zamaskowanym kodem bez notatek; poprawka po złej linii; usterki zwracane z pytaniami; awaria modelu; nieczytelny plik; 3 mutacje zabite), `test_graph.py` (+2: pary w `questions_lst` bez pliku z błędem notatki, awaria egzaminatora nie psuje reszty), `test_formats.py` (+`QuestionCheck.QUESTIONS_SECTION` w szablonie), `test_technology_contract.py` (+`read_code`), `test_run.py` (5 wywołań modelu). Pomocniki testów `FileNote` i planisty podstawiają udawany model pod oba profile (`medium`, `small`), żeby testy nie zależały od przypisania agentów w configu. Wynik: 429 passed, 2 skipped.
- **Test użytkownika:** przebieg robota 03 na profilu `small` bez wpisów `[examiner]`; treść pytań do oceny po kroku 30 (`pytania_kontrolne.md`).
- Propozycja commita: „Krok 29: pytania kontrolne (Examiner)”.

### Krok 30. `index.md`: `IndexWriter` - ✅
- **Co zrobione:** `agents/index_writer.py`: `IndexWriter(context, project_map, plan, notes_lst, questions_lst)` bez modelu; `run()` → `_load_templates` (indeks, pytania, notatka) → `_write_questions` (`notatki/pytania_kontrolne.md`: nagłówek z szablonu, potem w kolejności czytania `## <ścieżka>` i pytania bez nagłówka sekcji; bez pytań plik z informacją o braku) → `NoteReports` (raporty zbiorcze) → `_write_index`.
- **`index.md`:** nagłówek z szablonu (`<robot>`, `<technologia>`, `<framework>` albo `brak`, `<data>`) i sekcje w kolejności szablonu. Pięć sekcji składa kod (`SECTION_BUILDERS_DIC`): O projekcie (podsumowanie planu), Kolejność czytania (lista numerowana odsyłaczy), Spis notatek (odsyłacz i pierwsze zdanie `Celu`), Drzewo plików (blok kodu z rolami), Pokrycie (pliki bez notatki z powodem, problemy notatek, sekrety, puste pliki; `Brak.` gdy wszystko pokryte). Każdą inną sekcję kod kopiuje z szablonu (`Jak czytać ten zestaw`, `Pliki wyników`), więc dopisanie sekcji ze stałym tekstem nie wymaga zmiany kodu.
- **`Template`:** nowe pola `head_text` (tekst przed pierwszą sekcją bez komentarzy) i `document_text` (szablon bez komentarzy `dev`). `formaty/index.md`: notki dwóch sekcji ze stałym tekstem to `STAŁY TEKST` (kod nie zna ich nazw), blok `ZAKRES EDYCJI` i `formaty/README.md` dostosowane.
- **Węzeł `index`:** zastępuje `reports` (graf: `scan → planner → file_note×N → flows → examiner×N → index`); mierzony jako etap `index`. Gdy żaden plik nie ma notatki z tekstem, krawędź po `flows` zwraca `["index"]`: indeks z `Pokrycie` powstaje mimo to (luka z kroku 29 zamknięta). Robot bez plików do notatek nadal kończy graf na `planner`.
- **Rozmiar:** logika pakietu 2148; `index_writer.py` 88 (budżet 120), `graph.py` 99 → 101 (budżet 95, +6,3%, reguła 10%: węzeł `index` z pomiarem etapu i krawędź zastępcza), `formats.py` 141 → 146 (budżet 180). Oszczędność: indeks składany pętlą po sekcjach szablonu, stałe teksty kopiuje szablon, jeden węzeł zamiast dwóch.
- **Testy:** `test_index_writer.py` (11: nagłówek i kolejność sekcji, brak frameworka i pusty plan, odsyłacze i pierwsze zdanie `Celu`, `Pokrycie` z powodami, `Pokrycie` bez pozycji, drzewo plików, sekcja dopisana do szablonu, pytania w kolejności czytania, brak pytań, raporty i log, robot bez żadnej notatki), `test_graph.py` (+2: indeks i pytania po wszystkich egzaminatorach, indeks przy awarii wszystkich notatek), `test_formats.py` (+`head_text`/`document_text`, +zgodność `SECTION_BUILDERS_DIC` z notkami szablonu), `test_run.py` (`index.md`, `pytania_kontrolne.md`). 7 mutacji zabitych. Wynik: 444 passed, 2 skipped.
- **Test użytkownika:** przebieg robota 03 na profilu `small`; na górze `decodagents_notes` tylko `index.md`, `starting_prompt.md`, `notatki/`; użytkownik czyta `index.md` i `pytania_kontrolne.md` - zaakceptowane.
- Propozycja commita: „Krok 30: index.md i pytania kontrolne (IndexWriter)”.

---

## Decyzje

Tabela decyzji faz otwartych (wiersze po każdym kroku) jest w `dev_log/raport_wykonania_decyzje.md`; decyzje zamkniętych faz w `dev_log/raport_wykonania_decyzje_fazy_<litera>.md` (A-C, D, E).
