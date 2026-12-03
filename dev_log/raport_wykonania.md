# decodagents - raport wykonania

> Postęp względem `dev_log/plan_kroki.md` (kroki) i `dev_log/plan.md` (wymagania i ustalenia). Uzupełniany przez inżyniera po każdym kroku.
> Legenda: ✅ zrobione · 🟡 w toku / częściowo · ⬜ nie zaczęte

## Podsumowanie

| Faza | Status |
|---|---|
| A - Fundament (kroki 1-6) | ✅ |
| B - Dostęp do modelu (7-10) | ✅ |
| C - Formaty, wiedza i prompty (11-17) | ✅ |
| D - Mapa projektu bez modelu (18-29) | ✅ |
| E - Notatki (30-40) | 🟡 |
| F - Mapa i agregaty (41-45) | ⬜ |
| G - Przebiegi, synteza i pytania (46-51) | ⬜ |
| H - Rozszerzalność i dokumentacja (52-55) | ⬜ |
| I - Miasto (56-60) | ⬜ |

Kamienie milowe: M1 szkielet (krok 6) ✅ · M2 model (10) ✅ · M3 formaty, wiedza, prompty (17) ✅ · M4 mapa robotów 01-03 (29) ✅ · M5 notatki (40) ⬜ · M6 poziomy 0-1 (45) ⬜ · M7 komplet wyników i decyzja o poziomie 2 (51) ⬜ · M8 rozszerzalność i dokumentacja (55) ⬜ · M9 miasto i ocena zespołu (60) ⬜

Otwarte sprawy z `plan.md`, sekcja 11: O1 ⬜ · O2 ⬜ · O3 ⬜ · O4 ⬜ · O5 ✅ (`@dataclass`, decyzja przed krokiem 1) · O6 ✅ (`roboforge.md` zatwierdzony w kroku 15)

Stan testów po ostatnim kroku: `python -m pytest tests/unit` → 265 passed, 2 skipped (krok 32; ostrzeżenia `DeprecationWarning` z pluginu `langsmith` - zostawione)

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
Kroki 18-29 (faza D, zamknięta) wraz z ich decyzjami: `dev_log/raport_wykonania_fazy_D.md`.

### Krok 30. Graf: stan, kontekst, pierwszy węzeł - ✅
- Co zrobione: `langgraph` 1.2.25 zainstalowany przez użytkownika, dopisany do `requirements.txt`. `decodagents/state.py` - `RunState(TypedDict, total=False)`: `project`, `project_map`. `decodagents/context.py` - `RunContext` (`@dataclass`): config, knowledge, output_dir, run_log, usage, only_scan. `decodagents/graph.py` - `scan(project, ctx)` (czysta funkcja przeniesiona z `main.py`: mapa, `_robocze/mapa.md`, linia skanu w logu), `scan_node`, `build_graph()` (`START → scan → END`, `context_schema=RunContext`), `run_graph(project, ctx)`. `main.py` składa kontekst i woła `run_graph`. Wyjaśnione użytkownikowi: stan, węzeł, krawędź, `Runtime[RunContext]`.
- Warianty przyjęte bez zgody: kontekst bez modeli i promptów - katalogi w `config.paths`, klient modelu tworzony przy wywołaniu (`llm.model_for_agent`, krok 31); `output_dir` w kontekście, `project` w stanie; `RunContext` w `context.py` (nie w `model.py`), bo trzyma log.
- Odstępstwa od planu: `RunContext` bez pól modele/prompty/formaty (dostępne przez config).
- Testy: `tests/unit/test_graph.py` - 3 (węzeł i krawędzie, przebieg z mapą w stanie i na dysku, `scan` bez grafu); inżynier (langgraph z venv użytkownika, `ormsgpack`/`orjson`/`websockets` jako atrapy w kontenerze): 253 passed, 2 skipped.
- Test użytkownika: pytest 253 passed, 2 skipped; przebieg bez `--tylko-skan` na robocie 02 - OK.
- Propozycja commita: „Krok 30: graf LangGraph - stan, kontekst, węzeł scan”

### Krok 31. Wspólne wywołanie z kontrolą formy: `generate.py` - ✅
- Co zrobione: `decodagents/generate.py` - `generate(ctx, agent, messages, template, role, target, extra_check=None)` → `GenerateResult(text, problems, answers)`: `invoke_text` → `check_form` (+ dodatkowa kontrola) → przy problemach ponowienie z pierwotnymi wiadomościami, poprzednią odpowiedzią i prośbą o poprawkę z listą problemów, najwyżej `llm.form_fix_attempts` razy; wynik - wersja z najmniejszą liczbą problemów (remis - późniejsza); linie w logu pod nazwą agenta; zużycie w `ctx.usage[agent]`; `LlmError` przechodzi do wołającego. `prompts/poprawa_formy.md` + `prompts.build_fix_message`. `RunContext.make_model` (domyślnie `llm.model_for_agent`, w testach udawany model). `model.GenerateResult`.
- Warianty przyjęte bez zgody: prośba o poprawkę w pliku promptu (nie w kodzie); ponowienie z pierwotnymi wiadomościami i tylko ostatnią odpowiedzią (bez całej historii); fabryka modelu w kontekście zamiast parametru `generate`.
- Odstępstwa od planu: parametry `role` i `target` w `generate` (kontrola formy zależy od roli pliku; opis w logu).
- Testy: `tests/unit/test_generate.py` - 7 (od razu dobrze, dobrze po poprawce, źle po limicie, gorsza poprawka, limit 0, dodatkowa kontrola, ucięta odpowiedź); inżynier: 260 passed, 2 skipped.
- Test użytkownika: pytest 260 passed, 2 skipped - OK.
- Propozycja commita: „Krok 31: generate.py - wspólne wywołanie z kontrolą formy”

### Krok 32. Planner - ✅ (zgoda)
- Co zrobione: `prompts/planner/system.md` + `user.md` (mapa bez kodu w `<mapa_projektu>`: punkty wejścia, punkty frameworka z „używa”, pliki do notatek z rolą, zasięgiem, jednostkami, odwołaniami, pakietami i wiedzą, pozostałe pliki; spis wiedzy w `<baza_wiedzy>`; szablon `plan.md`). `decodagents/agents/planner.py` - `note_files`, `plan(project_map, ctx)` przez `generate` z kontrolą treści, `read_plan` (po kluczach `podsumowanie`, `wskazowki`, `wiedza`), `planner_node`; `_robocze/plan.md` z nagłówkiem od kodu; linia w logu (wskazówki, dodatkowa wiedza, problemy formy, pliki bez wskazówki). `formats.render_head`, `formats.section_text`. Graf: `START → scan → (planner | END)` - krawędź warunkowa `_after_scan` dla `--tylko-skan`, `planner → END`; `RunState.plan`. Wyjaśniona użytkownikowi krawędź warunkowa.
- Decyzje zatwierdzone przez użytkownika: (1) do promptu trafia mapa bez kodu i spis bazy wiedzy (wariant A); (2) planner nie może pominąć pliku - analizowany każdy plik z notatką; (3) kontrola treści planu kodem przez `extra_check` (ścieżki z mapy, pliki wiedzy z bazy, pliki „dla:” z mapy).
- Warianty przyjęte bez zgody: plik bez wskazówki - tylko informacja w logu; dwie wskazówki dla pliku łączone; etykiety mapy w `user.md` (nie w kodzie).
- Odstępstwa od planu: brak.
- Testy: `tests/unit/test_planner.py` - 4 (prompt z mapą i wiedzą bez kodu, odczyt i zapis planu, zła ścieżka i nieznana wiedza wracają do modelu, łączenie wskazówek i `Brak.`); `test_graph.py` - krawędzie warunkowe, plan w stanie, `--tylko-skan` bez modelu; `test_main.py` - dwa testy przebiegu z `--tylko-skan`; inżynier: 265 passed, 2 skipped.
- Test użytkownika: pytest 265 passed, 2 skipped; przebieg na robocie 02 - 2 wywołania (1 poprawka formy), 6306/2341 tokenów, 14.5 s; plan: wskazówki 5/5, podsumowanie ostrożne, bez zmyśleń (wprost: „z mapy nie wynika, z jakimi systemami…”), wskazówki trafne. Uwagi do dalszych kroków: plik danych `dane/wyjscie/wyniki_20261124.json` ma rolę config, więc dostaje notatkę (rola z kroku 26 po rozszerzeniu); log nie pokazuje treści problemów formy, a druga odpowiedź ma w logu też „próba 1”.
- Propozycja commita: „Krok 32: planner - podsumowanie projektu i wskazówki dla analityków”

---

## Decyzje

| Krok | Decyzja | Warianty odrzucone | Kto (zgoda / tryb mieszany) |
|---|---|---|---|
| przed 1 | Zachowanie sekcji (scalanie, linie czytane przez kod, sekcja funkcji) opisane w szablonie jako dane; kod nie zna nazw sekcji | nazwy sekcji w logice kroków 13, 36, 41-42 | zgoda |
| przed 1 | `model.py` zakładany przy pierwszej potrzebie; O5 zamknięta: `@dataclass` | struktury w modułach, przeniesienie w kroku 21; Pydantic | zgoda |
| przed 1 | Notatki dla ról `source`, `config`, `launch`; `doc`, `dependency`, `other` tylko w drzewie `index.md` | notatka dla każdego pliku | zgoda (wybór inżyniera na prośbę użytkownika) |
| przed 1 | Raport kopiowany do plików projektu claude.ai po każdym wpisie | tylko kopia na dysku | zgoda |
| 30 | `RunContext` bez modeli i promptów (dostęp przez `config.paths` i `llm.model_for_agent`); `project` w stanie, `output_dir` w kontekście | modele tworzone z góry w kontekście | tryb mieszany |
| 31 | Prośba o poprawkę w `prompts/poprawa_formy.md`; ponowienie z ostatnią odpowiedzią; fabryka modelu `RunContext.make_model` | tekst prośby w kodzie; cała historia; model jako parametr `generate` | tryb mieszany |
| 32 | Planner: mapa bez kodu i spis wiedzy; bez pomijania plików; kontrola treści planu kodem | mapa z początkiem plików albo z całym kodem; pomijanie plików z powodem; plan bez kontroli treści | zgoda |
| 32 | Plik bez wskazówki tylko w logu; etykiety mapy w `user.md` | błąd formy za brak wskazówki; etykiety w kodzie | tryb mieszany |
