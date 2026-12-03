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

Stan testów po ostatnim kroku: `python -m pytest tests/unit` → 327 passed, 2 skipped (krok 39; ostrzeżenia `DeprecationWarning` z pluginu `langsmith` - zostawione)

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

### Krok 33. Analityk jednego pliku - ✅ (zgoda)
- Co zrobione: `decodagents/agents/analyst.py` - `analyze_file(project_map, entry, plan, ctx)` przez `generate` (forma zależna od roli pliku), kod pliku: `read_text_safe` → `mask_secrets` → `prepare_code` technologii (numery linii); kontekst: rola, zasięg, jednostki z zakresami, podsumowanie i wskazówka plannera, punkty frameworka w pliku, sąsiedzi z mapy (odwołania z jednostkami, „używany przez” z punktami), pakiety, punkty wejścia z powodem; `knowledge_for_file` (technologia zawsze dla pliku kodu, framework tylko przy punktach albo dopasowanym wzorcu, systemy dopasowane w pliku i dodatkowe od plannera); `note_head` - nagłówek z kodu. `prompts/analyst/system.md` + `user.md` (znaczniki `<kontekst_projektu>`, `<wiedza>`, `<kod>`; zasada „czego nie ma - nie pisz, wpisz do Niepewne”; zasady dla Czyta/Zapisuje, systemów i rodzaju błędu - dopisane po ocenie). `formaty/notatka.md` - linia nagłówka `Zasięg: <zasieg>` (przebieg, transakcja, oba, brak) zamiast `Zakres`; notatka wzorcowa i testy formatów poprawione. `generate.py` - log z treścią każdego problemu formy i oznaczeniem `(poprawka N/M)`. `tests/probe_analyst.py` - próbnik jednego pliku (skan, planner opcjonalnie, analityk).
- Decyzje zatwierdzone przez użytkownika: (1) kontekst A - kod pliku + mapa i plan bez kodu sąsiadów; (2) wiedza: pełne pliki - technologia, framework przy punktach/wzorcu, systemy pliku i od plannera; (3) `Zasięg` w nagłówku notatki zamiast `Zakres`; (4) pliki danych z rolą config zostają (wrócić po kroku 34).
- Warianty przyjęte bez zgody: kolejność wiedzy w prompcie: technologia, framework, reszta; próbnik zapisuje notatkę w `notatki/<plik>.md` katalogu wyników.
- Odstępstwa od planu: zmiana linii nagłówka szablonu notatki (za zgodą).
- Testy: `tests/unit/test_analyst.py` - 5 (prompt: kod z numerami, kontekst, tylko wiedza pliku, punkty wejścia z powodem; wybór wiedzy; maskowanie sekretów; nagłówek z kodu; forma zależna od roli); `test_generate.py` - linie logu; `test_formats.py` - wartości `zasieg`; inżynier: 270 passed, 2 skipped.
- Test użytkownika: pytest - OK; próbnik na `raport.py` robota 02. Ocena inżyniera (z kodem): numery linii wszystkie trafione, brak zmyśleń, treść bogatsza od wzorca (klucze JSON, pułapka północy, nieobsłużone wyjątki); usterki: pola JSON i obiekty w pamięci w Czyta/Zapisuje, „lokalny system plików” jako system, brak pliku wejściowego jako błąd biznesowy, punkty wejścia bez powodu - poprawione promptem i danymi.
- Propozycja commita: „Krok 33: analityk jednego pliku”

### Krok 34. Analitycy równolegle w grafie - ✅
- Co zrobione: graf `scan → planner → analyst ×N (Send) → END` (`_to_analysts`: jedno zadanie na plik z `note_files`; bez plików - koniec); `RunState.notes` z reducerem `operator.add`, `state.AnalystTask` (wejście analityka: mapa, plan, plik), `model.NoteOutcome(path, note, problems, error)`; `analyst.write_note` (zapis `notatki/<plik>.md`, wyjątek → wynik z błędem, traceback w logu, linia `BRAK NOTATKI`; Ctrl+C nie jest łapany), `analyst_node`; limit równoległości `llm.max_concurrency` (`invoke(config={"max_concurrency": ...})`); `generate` liczy zużycie lokalnie i dolicza pod `RunContext.lock`; `main.py` - linia `notatki: X/Y, z problemami formy, bez notatki`. Wyjaśnione użytkownikowi: `Send` i reducer.
- Warianty przyjęte bez zgody: łapany każdy wyjątek pliku poza Ctrl+C; w stanie tylko wynik bez treści notatki; zużycie scalane pod blokadą zamiast blokady w `invoke_text`.
- Odstępstwa od planu: brak.
- Testy: `test_graph.py` - krawędzie z `Send`, notatka na dysku, 7 plików z jednym błędem (6 notatek, błąd w stanie i logu, zużycie), limit równoległości (szczyt 2 przy limicie 2); inżynier: 272 passed, 2 skipped.
- Test użytkownika: pytest - OK; pełny przebieg robota 02 - notatki 5/5, bez problemów formy na końcu, 126.8 s, 14 wywołań (118905/53034 tokenów). Analiza logu: 8 z 14 wywołań to poprawki formy (pusta sekcja z wyjaśnieniem zamiast `Brak.`, potem sekcja pusta; zakresy linii zamiast liczby; zdania wstępu w sekcjach ze wzorem; elementy list bez odwrotnych apostrofów) → krok 34a.
- Propozycja commita: „Krok 34: analitycy równolegle w grafie (Send)”

### Krok 34a. Mniej poprawek formy - ✅ (zgoda, poza planem)
- Co zrobione: `prompts/zasady_formy.md` - wspólne zasady formy (pusta sekcja = sama linia `Brak.`, linie bez wcięcia według wzoru bez wstępów, numer linii jedną liczbą, elementy list w odwrotnych apostrofach, liczba części ` - ` zgodna ze wzorem); `prompts.build_messages` dokleja go do promptu systemowego każdego agenta przed uwagami zespołu. `formats.fill_empty_sections(text, template, role)` - `Brak.` w pustych sekcjach opcjonalnych (dla roli; także z samym komentarzem), pusta sekcja wymagana zostaje problemem; `generate` stosuje to przed kontrolą formy.
- Decyzje zatwierdzone przez użytkownika: wariant A (zasady w prompcie + uzupełnianie `Brak.` kodem); notatka `wyniki_*.json` zostaje (bez `scan.data`).
- Warianty przyjęte bez zgody: jeden wspólny plik zasad zamiast kopii w każdym `system.md`.
- Odstępstwa od planu: krok dodatkowy - powód: w przebiegu robota 02 z kroku 34 8 z 14 wywołań było poprawkami formy.
- Testy: `test_prompts.py` +1, `test_formats.py` +6 (uzupełnianie sekcji, sekcja wymagana, rola), `test_generate.py` +1 (pusta sekcja bez poprawki), `test_planner.py`/`test_analyst.py` - zasady formy w promptach; inżynier: 280 passed, 2 skipped.
- Test użytkownika: pytest - OK; przebieg robota 02 - notatki 5/5, **8 wywołań zamiast 14**, tokeny 77241/39642 zamiast 118905/53034 (-35% wejścia). Zostały 2 poprawki: notatka JSON (5 problemów, m.in. kilka terminów w jednej linii) i `przetwarzanie.py` (lista zagnieżdżona pod krokiem zamiast opisu).
- Propozycja commita: „Krok 34a: mniej poprawek formy - wspólne zasady formy i Brak. w pustych sekcjach”

### Krok 35. Długie pliki po kawałkach: `chunks.py` - ✅
- Co zrobione: sekcja `analysis` w configu (`chunk_lines: 500`, `max_file_size_kb: 500`; liczby całkowite ≥ 20), `model.AnalysisConfig`, `Config.analysis`. `decodagents/chunks.py` - `split_ranges(total_lines, units, chunk_lines)`: cięcie przed najdalszą granicą jednostki (początek albo linia za końcem) nie wcześniej niż w połowie kawałka, bez granicy - na końcu zasięgu z zakładką `OVERLAP_LINES = 5`. Analityk: plik dłuższy niż `chunk_lines` - kawałki po kolei, kod z numerami bezwzględnymi, tylko jednostki zachodzące na kawałek, cele poprzednich kawałków w prompcie; plik ponad bezpiecznik - `AnalysisError` bez wywołania modelu (→ `BRAK NOTATKI`). Blok kawałka w `prompts/analyst/user.md`; zasada „bez list zagnieżdżonych” w `zasady_formy.md`; `probe_analyst --kawalek N`.
- Warianty przyjęte bez zgody: `chunk_lines` 500 zamiast 300 (plik 416 linii dobrze mieści się w jednym wywołaniu); zakładka stała w kodzie; podział zakłada jedną linię kodu dla modelu na linię pliku.
- Odstępstwa od planu: scalanie przez `merge_notes` zastąpione redaktorem w kroku 35a.
- Testy: `tests/unit/test_chunks.py` - 11 (8 przypadków podziału, 3 pokrycia całego pliku), `test_analyst.py` - plik długi i bezpiecznik, `test_config.py` - złe `chunk_lines`; inżynier: 299 passed, 2 skipped.
- Test użytkownika: pytest - OK; `przetwarzanie.py` robota 02 z `--kawalek 150` (3 kawałki: 1-150, 146-295, 291-416): gałęzie kompletne, ale scalenie kodem zaśmiecone - „Ten kawałek…” w Celu, `run` 3× w Funkcjach, stałe 2-3×, duplikaty na zakładkach, sprzeczności („nieużywany w tym kawałku”), ~10 fałszywych pozycji w Niepewne → krok 35a.
- Propozycja commita: „Krok 35: długie pliki po kawałkach (chunks.py)”

### Krok 35a. Redaktor scala notatki kawałków - ✅ (zgoda, poza planem)
- Co zrobione: `decodagents/agents/editor.py` - `edit_chunks(entry, total_lines, chunk_notes, ctx, template)`: jedno wywołanie modelu przez `generate` składa notatkę pliku z notatek kawałków (bez kodu); `prompts/editor/system.md` + `user.md` (niczego nie gubić i nie dopisywać, jedna pozycja zamiast powtórzeń, pisać o pliku nie o kawałkach, Cel jednym akapitem, funkcja raz z pełnym zakresem, konkret wygrywa ze „poza kawałkiem”, z Niepewne usunąć wątpliwości wyjaśnione w innym kawałku); analityk woła redaktora zamiast `merge_notes`; `llm.agents.editor: medium`. `formats.merge_notes` i atrybut `scalanie` zostają, ale nieużywane.
- Decyzja zatwierdzona przez użytkownika: scalanie przez model zamiast heurystyk w kodzie („nie chcę wątłych algorytmów, które będzie ciężko zrozumieć i utrzymać”; koszt tokenów akceptowalny).
- Odstępstwa od planu: plan zakładał scalanie kodem (`merge_notes`) - zmienione decyzją użytkownika; nowy agent `editor`.
- Testy: `test_analyst.py` - test długiego pliku przepisany (3 kawałki + 1 redaktor, prompt redaktora z notatkami kawałków i jednostkami, wynik redaktora z nagłówkiem z kodu, osobne zużycie `editor`); inżynier: 299 passed, 2 skipped.
- Test użytkownika: `przetwarzanie.py` z `--kawalek 150` - 3 kawałki (3 poprawki formy) + redaktor bez poprawek: 8 wywołań, 92808/55593 tokenów. Ocena inżyniera (z kodem): notatka spójna, bez powtórzeń, wszystkie gałęzie i numery linii trafione, reguły rabatów zgodne z kodem. Zostały 2 artefakty cięcia: fałszywa uwaga „nagłówek sprawdzany po wczytaniu wszystkich wierszy” (w kodzie `break` w linii 126) i „nie widać inicjalizacji `wiersze_ok`/`wiersze_zle`” (linie 113-114). Osobny problem: maskowanie sekretów zamaskowało `ENV_PASSWORD = "ROBOT02_PASS"` (nazwa zmiennej, nie hasło) - stąd mylna pozycja w Niepewne.
- Propozycja commita: „Krok 35a: redaktor scala notatki kawałków długiego pliku”

### Krok 35b. Kawałki znają poprzednie notatki, redaktor wie o zakładce - ✅ (zgoda, poza planem)
- Co zrobione: analityk kawałka dostaje cel, czynności i błędy z notatek poprzednich kawałków (`<notatka_kawalka linie="...">` w `prompts/analyst/user.md`; fragmenty wyciąga `formats.section_text` po kluczach `cel`, `czynnosci`, `bledy`); `prompts/editor/system.md` - kawałki cięte na zakładkę, rzecz z zakładki zostaje raz, zależności lepiej opisuje późniejszy kawałek; `prompts/analyst/system.md` - wyjaśnienie ostrożnego maskowania stałych z `PASSWORD`/`TOKEN`/`SECRET` używanych jako nazwa zmiennej środowiskowej (maskowanie bez zmian).
- Decyzje zatwierdzone przez użytkownika: rekomendacja A+B (redaktor wie o zakładce; kawałek zna czynności i błędy poprzednich); większa zakładka odrzucona - błędy wynikały z odległości w kodzie (~70-100 linii), nie z miejsca cięcia.
- Warianty przyjęte bez zgody: sprawa `ENV_PASSWORD` rozwiązana promptem, bez zmiany wzorców maskowania (odsłonięcie hasła gorsze niż mylna wątpliwość).
- Odstępstwa od planu: krok dodatkowy (jakość notatek długich plików).
- Testy: `test_analyst.py` - kawałek 2 dostaje notatkę kawałka 1 (cel, czynności, błędy), kawałek 3 - obu poprzednich, redaktor ma informację o zakładce; inżynier: 299 passed, 2 skipped.
- Test użytkownika: pytest 299 passed, 2 skipped; `przetwarzanie.py` z `--kawalek 150` - 6 wywołań (1 poprawka formy) zamiast 8, 74799/40225 tokenów zamiast 92808/55593. Wszystkie 3 błędy z kroku 35a usunięte: nagłówek opisany poprawnie („przerwanie czytania pliku, potem przeniesienie do odrzuconych (linia 197)”), brak fałszywej wątpliwości o `wiersze_ok`/`wiersze_zle`, `ENV_PASSWORD` - „nazwa zmiennej środowiskowej z hasłem do API, a nie samo hasło”.
- Propozycja commita: „Krok 35b: kawałki znają poprzednie notatki, redaktor wie o zakładce”

### Krok 36. Zgodność notatki z kodem - ✅
- Co zrobione: `decodagents/note_check.py` - `check_note_against_code(text, template, units, total_lines)`: pozycja listy funkcji (`linie: funkcje`) to funkcja/metoda (nazwa pełna albo jednoznaczna krótka) albo klasa pliku, zakres zgodny ze skanerem z tolerancją 2 linii; każde pole `linia` w granicach pliku; odwołanie `funkcja:linia` do jednostki - linia w jej zakresie; nie-jednostki (`__main__`, plik `.bat`, etykieta) i pliki bez jednostek - tylko granice. Kontrola jako `extra_check` w `generate` dla analityka (cały plik i kawałki) i redaktora. `planner.note_files` pomija puste pliki (np. `src/__init__.py`, 0 B).
- Warianty przyjęte bez zgody: tolerancja 2 linii dla zakresu funkcji (dekoratory, końcowe puste linie); w odwołaniach sprawdzana tylko linia, gdy funkcja jest jednostką skanera; pusty plik bez notatki (inaczej wymagane „Funkcje” dawały problem formy i zbędne poprawki).
- Odstępstwa od planu: brak. Otwarte: plik kodu bez żadnej funkcji (skrypt modułowy) ma wymagane „Funkcje” - rozwiązanie (opcjonalne „Funkcje” + kontrola braków w `note_check`) przy pierwszym takim pliku.
- Testy: `tests/unit/test_note_check.py` - 9 (notatka wzorcowa, 6 zepsutych kopii, tolerancja/klasa/krótka nazwa/nie-jednostki, plik bez jednostek); `test_analyst.py` - notatka z funkcją spoza pliku wraca do analityka, udawany analityk `note_for_prompt` pisze notatkę pasującą do pliku; `test_planner.py` - pusty plik bez notatki; inżynier: 310 passed, 2 skipped.
- Test użytkownika: pytest - OK.
- Propozycja commita: „Krok 36: zgodność notatki z kodem”

### Krok 37. Recenzent kompletności - ✅ (zgoda)
- Co zrobione: osobny etap grafu: `analyst ×N → notes_done → reviewer ×N (Send) → reviews_done → fixer ×N (Send) → notes_done`; węzły-zbieracze `notes_done`/`reviews_done` czekają na koniec etapu; `_to_reviewers` - notatki niezrecenzowane (nowe i poprawione), `_to_fixes` - z uwagami i poniżej limitu; pętla kończy się sama. `RunState.notes` jako słownik plik → `NoteOutcome` (reducer `merge_notes`), `NoteOutcome` + `chunked`, `reviews`, `fixes`, `remarks`, `reviewed`; `state.ReviewTask`. `decodagents/agents/reviewer.py` (`review_note`, `read_remarks`, `review_and_save`, `reviewer_node`), `prompts/reviewer/` (tylko braki i błędy względem kodu, z sekcją i numerem linii, bez stylu i drobiazgów), recenzje w `_robocze/recenzje/<plik>.runda<N>.md`. `analyst.fix_note`/`rewrite_note`/`fixer_node` - cała notatka od nowa z poprzednią notatką i uwagami (blok poprawki w `prompts/analyst/user.md`; uwagę niezgodną z kodem pominąć), kontrola formy i zgodności z kodem. Config: `analysis.review_rounds` (najwięcej poprawek, domyślnie 1, 0 wyłącza; po ostatniej poprawce recenzja sprawdzająca). Log końcowy `recenzje: ..., poprawki: ..., z uwagami po ostatniej recenzji, bez recenzji (po kawałkach)`.
- Decyzje zatwierdzone przez użytkownika: (1) wariant B - osobny etap grafu, limit w configu, domyślnie jedna poprawka; (2) poprawka - cała notatka od nowa z uwagami; (3) pliki cięte na kawałki na razie bez recenzji - **do koniecznego zaadresowania** (roboty z plikami po ~1200 linii); (4) jeden klucz `review_rounds` z recenzją sprawdzającą po ostatniej poprawce.
- Warianty przyjęte bez zgody: recenzja w osobnym pliku na rundę; błąd recenzji/poprawki w logu bez przerwania przebiegu.
- Odstępstwa od planu: `analysis.review` (bool) zastąpione `review_rounds: 0` (decyzja użytkownika).
- Testy: `tests/unit/test_review.py` - 7 (bez uwag, uwagi → poprawka → recenzja sprawdzająca, limit 1 i 2, `review_rounds: 0`, prompt recenzenta, plik po kawałkach bez recenzji); `test_graph.py` - nowe węzły i krawędzie; `test_config.py` - `review_rounds`; inżynier: 320 passed, 2 skipped.
- Test użytkownika: przebieg robota 03 - 25 wywołań, 245965/88412 tokenów; 9 uwag recenzenta, z czego 8 fałszywych (recenzent bez kontekstu projektu uznał fakty z mapy za zmyślone: `run.bat:6`, „używany przez `main.py`”, `crm_api.py`), 1 trafna (`KeyError` w `reguly.py` - techniczny z ponowieniem wg `roboforge.md`); analityk przy poprawce słusznie pominął fałszywe uwagi. Dodatkowo fałszywy problem kontroli z kroku 36 (klasa wyjątku bez metod) → krok 37a.
- Propozycja commita: „Krok 37: recenzent kompletności i poprawki notatek”

### Krok 37a. Recenzent z kontekstem projektu, klasy jako jednostki - ✅ (zgoda, poza planem)
- Co zrobione: recenzent dostaje ten sam kontekst projektu co analityk (`analyst.prompt_data`, blok `<kontekst_projektu>` w `prompts/reviewer/user.md`) i zasadę, że fakty z kontekstu i z wiedzy nie są uwagą; skaner Pythona zapisuje klasy (także zagnieżdżone i bez metod) jako jednostki - kontrola zgodności rozpoznaje wyjątki, klasy są granicami cięcia; `zasady_formy.md` - przykład zasobu o nazwie z parametru albo konfiguracji.
- Decyzje zatwierdzone przez użytkownika: trzy poprawki z oceny przebiegu.
- Odstępstwa od planu: krok dodatkowy.
- Testy: `test_review.py` - kontekst projektu w prompcie recenzenta; `test_note_check.py` +1 (klasa bez metod); testy jednostek skanera i technologii z klasami; inżynier: 321 passed, 2 skipped.
- Test użytkownika: przebieg robota 03 - notatki 8/8, 23 wywołania, 235723/81343 tokenów; recenzje: 9, uwagi tylko do `src/omni_page.py` (2), obie trafne (nieobsłużony `ElementNotFoundException` z linii 25-27 w `zaloguj` i 44/47 w `znajdz_klienta` - sprawdzone z kodem); 1 poprawka, recenzja sprawdzająca bez uwag. Recenzja + poprawka ≈ 48% tokenów wejściowych przebiegu. Pozostałe poprawki formy (4 pliki): rodzaj ustawienia „argument funkcji X” spoza listy, terminy bez odwrotnych apostrofów, zdanie zamiast pozycji w „Błędach” - do przejrzenia w kroku 38.
- Propozycja commita: „Krok 37a: recenzent z kontekstem projektu, klasy jako jednostki”

### Krok 38. Wiedza i uwagi zespołu w praktyce - ✅
- Co zrobione: sprawdzenie W10 i W11 na notatkach robota 03 (przebieg po 37a): fakty z `omni.md` i `crm.md` tylko w `main.py`, `src/omni_page.py`, `src/crm_api.py`, każdy z oznaczeniem źródła (`crm_api.py` rozdziela „kod” i „baza wiedzy”); `reguly.py`, `raport.py`, `wspolne.py`, `config.yml`, `run.bat` - bez faktów z wiedzy; GIT nie występuje w żadnej notatce, choć oba pliki systemów wymieniają go w „Dostępach”. `prompts/zasady_formy.md` - trzy zasady z poprawek formy kroku 37a: jedna wartość z listy bez dopisków, pole w odwrotnych apostrofach także dla zwykłych słów i bez wtrąceń przed nawiasem, uwaga ogólna poza sekcją ze wzorem. Użytkownik dopisał uwagę do `zespol/uwagi/wszyscy.md` (zachowanie robota przy niedostępnym systemie zewnętrznym).
- Warianty przyjęte bez zgody: korekta tylko wspólnych zasad formy (bez zmian promptu analityka - W10/W11 spełnione bez korekt).
- Odstępstwa od planu: brak.
- Testy: `test_analyst.py` +1 (prompt systemowy analityka: zasady formy, a po nich uwagi z `wszyscy.md` w `<uwagi_zespolu>`; wiedza tylko dopasowana - test z kroku 33); inżynier: 322 passed, 2 skipped.
- Test użytkownika: pytest 322 passed, 2 skipped; przebieg robota 03 - notatki 8/8, 23 wywołania, 235767/89713 tokenów, 204 s; poprawki formy 2 zamiast 4 (`config.yml` - „Czynności” z samym `Brak.`; `reguly.py` - termin bez odwrotnych apostrofów); recenzje 10, uwagi 3, wszystkie trafne (powód archiwizacji spoza kodu w `raport.py`; przypisanie metod do punktów frameworka bez oparcia i brak `ElementNotFoundException` z linii 44/47 w `omni_page.py`), 2 poprawki, recenzje sprawdzające bez uwag. Uwaga zespołu zadziałała: „Uwagi utrzymaniowe” w `main.py`, `omni_page.py`, `crm_api.py` opisują skutki niedostępności OMNI i CRM (na starcie, w trakcie, przy wylogowaniu; 401, 429, 5xx) - zgodnie z kodem i z oznaczeniem faktów z wiedzy.
- Propozycja commita: „Krok 38: wiedza i uwagi zespołu w praktyce”

### Krok 39. Tryb `--od-notatek` - ✅
- Co zrobione: `decodagents/notes_reader.py` - `load_plan` (plan z `_robocze/plan.md` przez `planner.read_plan`; brak pliku - pusty plan i linia w logu), `load_notes` (notatki plików z `note_files` z `notatki/`, kontrola formy `check_form` z problemami w logu, brak notatki - wynik z błędem, notatki plików spoza mapy - w logu, wczytane oznaczone jako zrecenzowane), `load_notes_node` (oba w jednym etapie logu). Graf: `scan → (planner | load_notes | END)`, `load_notes → END` (fazy F-G dopiszą dalsze węzły). `RunContext.from_notes`. `output.prepare_output_dir(path, keep)` - czyszczenie pomija `notatki` i `_robocze/plan.md` (podkatalog z zachowaną ścieżką czyszczony rekurencyjnie). `main.py`: brak `notatki/` przy `--od-notatek` i dwa tryby naraz - błąd startu bez kasowania; w trybie bez linii o recenzjach, z linią `tryb --od-notatek`.
- Warianty przyjęte bez zgody: notatki sprawdzane tylko formą (bez zgodności z kodem); brak planu nie zatrzymuje przebiegu; wczytane notatki oznaczone jako zrecenzowane.
- Odstępstwa od planu: brak.
- Testy: `test_output.py` +1 (zachowanie ścieżek `keep`), `test_graph.py` +2 (wczytanie bez wywołań modelu z brakiem, problemem formy i notatką spoza mapy; brak planu) i krawędzie z `load_notes`, `test_main.py` +3/-1 (brak notatek, dwa tryby, czyszczenie z zachowaniem notatek i planu; test „trybu niedostępnego” usunięty); inżynier: 327 passed, 2 skipped.
- Test użytkownika: pytest 327 passed, 2 skipped; `--od-notatek` na robocie 02 - plan wczytany (5 wskazówek), notatki 5/5 bez problemów formy, 0 wywołań modelu, 0.2 s; w katalogu wyników zostały `notatki/` i `_robocze/plan.md` oraz nowe `run_log.txt`, `mapa.md`, `zuzycie.md`. Po teście poprawiona kolejność linii w logu (linia planu wewnątrz etapu `load_notes`).
- Propozycja commita: „Krok 39: tryb --od-notatek”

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
| 33 | Analityk: kod pliku + mapa i plan bez kodu sąsiadów; wiedza pełnymi plikami (technologia, framework przy punktach, systemy pliku i od plannera); `Zasięg` w nagłówku notatki; pliki danych config zostają | kod sąsiadów; sam kod; sekcje wiedzy frameworka; `Zakres` z zakresem punktów; `scan.data` | zgoda |
| 33 | Zasady w prompcie analityka: Czyta/Zapisuje tylko zasoby spoza programu, system tylko zewnętrzny, kryteria rodzaju błędu; punkty wejścia z powodem | bez doprecyzowania | tryb mieszany (po ocenie notatki) |
| 34 | Wyjątek pliku łapany (poza Ctrl+C) i zapisany w `NoteOutcome`; zużycie scalane pod blokadą | przerwanie przebiegu; blokada w `invoke_text` | tryb mieszany |
| 34a | Wspólne zasady formy w `prompts/zasady_formy.md` doklejane do każdego agenta; `Brak.` w pustych sekcjach opcjonalnych wpisuje kod; notatka JSON zostaje | tylko prompt; zakresy linii we wzorach; `scan.data` | zgoda |
| 35 | `chunk_lines` 500; cięcie po granicach jednostek, bez granicy z zakładką 5 linii; bezpiecznik rozmiaru bez wywołania modelu | `chunk_lines` 300; zakładka w configu | tryb mieszany |
| 35a | Notatki kawałków scala redaktor (model), nie kod | scalanie kodem z kluczami (`unikalne` po pierwszym polu); nagłówek pliku i zasady w promptach kawałków | zgoda |
| 35b | Kawałek dostaje cel, czynności i błędy poprzednich kawałków; redaktor wie o zakładce; `ENV_PASSWORD` - wyjaśnienie w prompcie zamiast zmiany maskowania | większa zakładka; wzorzec maskowania z wyjątkiem dla nazw zmiennych | zgoda |
| 36 | Zgodność z kodem: tolerancja 2 linii dla zakresu funkcji, nie-jednostki tylko w granicach pliku; pusty plik bez notatki | ścisła zgodność zakresu; błąd za każdą nieznaną nazwę w odwołaniu; notatka pustego pliku | tryb mieszany |
| 37 | Recenzja jako osobny etap grafu; `review_rounds` (najwięcej poprawek, domyślnie 1, 0 wyłącza, recenzja sprawdzająca po ostatniej poprawce); poprawka - cała notatka od nowa; pliki po kawałkach bez recenzji (do zaadresowania) | recenzja w tym samym `Send`; `review: bool` + `review_rounds`; poprawka tylko sekcji | zgoda |
| 37a | Recenzent z kontekstem projektu analityka; klasy jako jednostki skanera | recenzent tylko z kodem; rozpoznawanie klas po metodach | zgoda |
| 38 | W10/W11 spełnione bez korekt promptu analityka; trzy wspólne zasady formy (jedna wartość z listy, apostrofy dla zwykłych słów, uwagi ogólne poza sekcją ze wzorem) | reguły formy w prompcie analityka; luźniejsza kontrola formy | tryb mieszany |
| 39 | `--od-notatek`: notatki tylko z kontrolą formy, brak planu nie zatrzymuje przebiegu, wczytane notatki jako zrecenzowane; czyszczenie z listą `keep` | kontrola zgodności z kodem przy wczytaniu; błąd startu bez planu; kopia notatek poza katalog wyników | tryb mieszany |
