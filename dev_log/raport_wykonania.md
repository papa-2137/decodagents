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
| F - Przebiegi, pytania i index (27-31) | 🟡 (krok 27) |
| G - Rozszerzalność i porządek (32-34) | ⬜ |
| H - Wdrożenie i zamknięcie (35-37) | ⬜ |

Kamienie milowe: M1 szkielet (krok 6) ✅ · M2 model, szablony, prompty (11) ✅ · M3 formaty i wiedza (14) ✅ · M4 skan w grafie (18) ✅ · M5 notatki (26) ✅ · M6 komplet wyników i porównanie z v1 (31) ⬜ · M7 rozszerzalność i rozmiar kodu (34) ⬜ · M8 wdrożenie, dokumentacja, zamknięcie (37) ⬜

Archiwum zamkniętych faz: `dev_log/raport_wykonania_fazy_A-C.md` (kroki 1-14 z 13a, z wpisami kroków i stanem po kroku 13), `dev_log/raport_wykonania_fazy_D.md` (kroki 15-18, ze stanem po kroku 18), `dev_log/raport_wykonania_fazy_E.md` (kroki 19-26, ze stanem po kroku 26).

Stan po ostatnim kroku (krok 27): `python -m pytest tests/unit` → 412 passed, 2 skipped (test kontraktu czeka na projekty `uipath` i `nice`) · **logika pakietu (`python -m tests.logic_lines`) → 1973**; największe moduły: `agents/file_note.py` 259, `scanner.py` 144, `formats.py` 141, `agents/planner.py` 135, `technologies/python.py` 115, `llm.py` 109, `config.py` 101, `agents/flow_writer.py` 86, `tools.py` 92, `run.py` 85, `graph.py` 84, `output.py` 81, `prompts.py` 69, `progress.py` 68, `technologies/base.py` 68, `note_check.py` 60, `generate.py` 59, `knowledge.py` 50, `reports.py` 45, `chunks.py` 37, `context.py` 36, `model.py` 35, `state.py` 10 · cel całości ≤ ok. 2150 (do wydania zostaje ok. 177 na `Examiner` 60, `IndexWriter` 120 i węzły grafu); przekroczone budżety: `tools.py` 92/90, `run.py` 85/80 (krok 20a), `reports.py` 45/40 (krok 25) - za zgodą użytkownika; `flow_writer.py` 86/80 (+7,5%, reguła 10%); budżet `graph.py` 95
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

---

## Decyzje

Tabela decyzji faz otwartych (wiersze po każdym kroku) jest w `dev_log/raport_wykonania_decyzje.md`; decyzje zamkniętych faz w `dev_log/raport_wykonania_decyzje_fazy_<litera>.md` (A-C, D, E).
