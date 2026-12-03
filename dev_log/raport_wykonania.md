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
| E - Notatki (30-40) | ✅ |
| F - Mapa i agregaty (41-45) | 🟡 |
| G - Przebiegi, synteza i pytania (46-51) | ⬜ |
| H - Rozszerzalność i dokumentacja (52-55) | ⬜ |
| I - Miasto (56-60) | ⬜ |

Kamienie milowe: M1 szkielet (krok 6) ✅ · M2 model (10) ✅ · M3 formaty, wiedza, prompty (17) ✅ · M4 mapa robotów 01-03 (29) ✅ · M5 notatki (40) ✅ · M6 poziomy 0-1 (45) ⬜ · M7 komplet wyników i decyzja o poziomie 2 (51) ⬜ · M8 rozszerzalność i dokumentacja (55) ⬜ · M9 miasto i ocena zespołu (60) ⬜

Otwarte sprawy z `plan.md`, sekcja 11: O1 ⬜ · O2 ✅ (`AGENTS.md`, krok 44) · O3 ✅ (bez diagramów, dane przejść, krok 45) · O4 ⬜ · O5 ✅ (`@dataclass`, decyzja przed krokiem 1) · O6 ✅ (`roboforge.md` zatwierdzony w kroku 15)

Stan testów po ostatnim kroku: `python -m pytest tests/unit` → 355 passed, 2 skipped (krok 45; ostrzeżenia `DeprecationWarning` z pluginu `langsmith` - zostawione)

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
Kroki 30-40 z krokami dodatkowymi 34a, 35a, 35b, 37a, 40a (faza E, zamknięta) wraz z ich decyzjami: `dev_log/raport_wykonania_fazy_E.md`.

### Krok 41. Agregat `dane.md` - ✅
- Co zrobione: `decodagents/aggregates.py` - `read_notes` (notatki z dysku według wyników plików, bez plików bez notatki), `data_markdown` (z list Czyta/Zapisuje czynności wszystkich notatek: zasób, rodzaj, kto zapisuje, kto czyta, odsyłacze `[plik:linia](notatki/plik.md)`; proste ujednolicenie nazw - wielkość liter, `\` → `/`, bez odwrotnych apostrofów i `<>`; zasoby po nazwie, bez powtórzonych odsyłaczy; łańcuch = zasób zapisywany przez jeden plik i czytany przez inny), `write_aggregates`, `aggregates_node`. Graf: węzeł `aggregates` po etapie notatek (zamiast końca po analitykach, recenzji i poprawkach) i po `load_notes`. `formats.fill_line(..., sub=True)` - linie podrzędne ze wzoru, z wcięciem. Prompt analityka: plik i katalog w Czyta/Zapisuje jako ścieżka względem katalogu robota z `/`, część zmienna w `<>`, ten sam zasób - ta sama nazwa w każdej notatce.
- Warianty przyjęte bez zgody: jednolite nazwy zasobów przez zasadę w prompcie zamiast heurystyki w kodzie (w notatkach z kroku 40 ten sam plik miał nazwy `dane/wyjscie/wyniki_RRRRMMDD.json` i „wyniki_RRRRMMDD.json w dane/wyjscie”); rodzaj i nazwa zasobu z pierwszego wystąpienia; odsyłacz do linii czynności.
- Odstępstwa od planu: zmiana promptu analityka (potrzebna do łańcuchów).
- Testy: `tests/unit/test_aggregates.py` - 5 (łańcuch zapis → odczyt w jednym wierszu przy różnej pisowni, sortowanie i brak powtórzeń, łańcuch przy dwóch plikach piszących i czytających, pusty `dane.md`, pominięcie pliku bez notatki); `test_graph.py` - krawędzie z `aggregates`, `dane.md` po przebiegu; `test_analyst.py` - zasada ścieżek w prompcie; inżynier: 332 passed, 2 skipped.
- Test użytkownika: pytest 331 passed, 2 skipped; pełny przebieg robota 02 - notatki 5/5, 20 wywołań, 237878/74788 tokenów; `dane.md`: 17 zasobów, łańcuch `przetwarzanie.py:314` → `dane/wyjscie/wyniki_<RRRRMMDD>.json` → `raport.py:16, 19` w jednym wierszu; nazwy ścieżek jednolite. Po teście poprawione liczenie łańcuchów (`dane/wejscie` zapisuje `przygotuj_dane.bat`, czyta `przetwarzanie.py` - nie był liczony, bo obaj także czytali/zapisywali). Recenzje: 5 uwag, sprawdzone - trafne (rabat 6% `KRAJE_UE`; czcionka A1 i pogrubienie w „Podsumowaniu”; kod wyjścia w `run.bat`; luka numeracji w JSON). Uwagi na później: `logi/robot_<RRRRMMDD>.log` ma 12 odsyłaczy (log w każdym kroku); dwa opisy pliku wejściowego (`<nazwa pliku>` i `<nazwa pliku>.csv`).
- Propozycja commita: „Krok 41: agregat dane.md”

### Krok 42. Agregaty `bledy.md`, `ustawienia.md`, `slowniczek.md` - ✅
- Co zrobione: `aggregates.py` - `errors_markdown` (błędy wszystkich notatek, kolejność: rodzaj według wartości `rodzaj` w szablonie `bledy`, potem plik i linia; zasięg pliku z mapy projektu), `settings_markdown` (ustawienia łączone po dokładnej nazwie, rodzaj i opis z pierwszej notatki, linia „Używa:” z odsyłaczami do wszystkich plików), `glossary_markdown` (terminy alfabetycznie, porównywane bez odwrotnych apostrofów i wielkości liter, różne definicje obok siebie z odsyłaczami); `write_aggregates` zapisuje cztery agregaty z linią w logu dla każdego (dostaje mapę projektu dla zasięgów).
- Warianty przyjęte bez zgody: łączenie ustawień po dokładnej nazwie; w słowniczku jedna linia na parę (termin, notatka), także przy identycznych definicjach.
- Odstępstwa od planu: brak.
- Testy: `test_aggregates.py` +3 (kolejność i zasięg błędów, ustawienie z dwóch plików, definicje obok siebie); `test_graph.py` - cztery agregaty po przebiegu; inżynier: 335 passed, 2 skipped. Przed wysłaniem agregaty uruchomione na kopii notatek robota 03 - forma wszystkich czterech zgodna z szablonami.
- Test użytkownika: pytest 335 passed, 2 skipped; `--od-notatek` na robocie 03 - 0 wywołań modelu, 0.2 s; `bledy.md` 40 błędów (biznesowe, potem techniczne, z zasięgiem), `ustawienia.md` 38, `slowniczek.md` 24 terminy, 3 z kilkoma definicjami (`BusinessRuleException`, `id_crm`, `wyniki`). `dane.md` robota 03 bez łańcuchów - notatki sprzed zasady nazw ścieżek z kroku 41.
- Propozycja commita: „Krok 42: agregaty bledy.md, ustawienia.md, slowniczek.md”

### Krok 43. `index.md` - ✅
- Co zrobione: `decodagents/index.py` - `index_markdown` według `formaty/index.md`: nagłówek (robot, data, technologia, framework, uwaga o `_robocze/`), o projekcie (podsumowanie planu; bez planu - zdanie zastępcze, bo sekcja wymagana), punkty wejścia z powodem, punkty frameworka z zakresem, kolejność czytania (z mapy, tylko pliki z notatką), spis notatek z pierwszym zdaniem „Celu” (`first_sentence`), pliki wyniku z „kiedy czytać” z ich szablonów (`_output_files`; plik bez szablonu - „plik wyniku”), drzewo plików (`map_report.tree_lines`, teraz publiczne), pokrycie (`_coverage`: brak notatki z powodem, problemy formy/zgodności, uwagi po ostatniej recenzji, pliki frameworka, sekrety, puste pliki); `write_index`, `index_node`. Graf: `aggregates → index → END`.
- Warianty przyjęte bez zgody: indeks jako osobny węzeł po agregatach (spis plików wyniku z katalogu); zdanie zastępcze zamiast `Brak.` w wymaganej sekcji „O projekcie”.
- Odstępstwa od planu: brak.
- Testy: `tests/unit/test_index.py` - 5 (forma, nagłówek i fakty z mapy; kolejność czytania, spis notatek i pokrycie; brak planu; pierwsze zdanie; pliki wyniku); `test_graph.py` - krawędź `index`, `index.md` po przebiegu; `test_main.py` - plik do wyczyszczenia `stary.md` zamiast `index.md`; inżynier: 340 passed, 2 skipped.
- Test użytkownika: pytest 340 passed, 2 skipped; `--od-notatek` na robocie 03 - `index.md`: podsumowanie z planu, 2 punkty wejścia, 5 punktów frameworka, kolejność czytania od `main.py` (8 notatek), cztery agregaty z opisem, drzewo z rolami i zasięgami, w pokryciu `src/__init__.py` (pusty). Uwaga na później: pierwsze zdania „Celu” często zaczynają się od „Plik jest/zawiera…” - spis czytelny, ale mało treściwy przy `main.py`.
- Propozycja commita: „Krok 43: index.md”

### Krok 44. Prompt zespołu w wynikach - ✅
- Co zrobione: O2 zamknięta - kilocode wczytuje sam `AGENTS.md` (z katalogu głównego projektu i katalogów nadrzędnych od razu; z podkatalogu - gdy agent czyta pliki z tego katalogu; `.kilocode/rules/` tylko wstecznie). Config: `team.prompt_output_name` (opcjonalny, domyślnie `AGENTS.md`, sama nazwa `.md`), `model.TeamConfig.prompt_output_name`. `decodagents/team_prompt.py` - `fill_placeholders` (`{nazwa_robota}`, `{data}`; nieznany znacznik zostaje bez zmian), `write_team_prompt` (kopia `zespol/prompt_kilocode.md` do wyników; brak pliku i nieznany znacznik - ostrzeżenie w logu, przebieg idzie dalej), `team_prompt_node`. Graf: `aggregates → team_prompt → index`. `index.md`: `AGENTS.md` w spisie plików wyniku ze stałym opisem.
- Warianty przyjęte bez zgody: nazwa `AGENTS.md`; prompt zapisywany przed indeksem (żeby był w spisie); do testu w kilocode otwierać sam katalog wyników.
- Odstępstwa od planu: brak.
- Testy: `tests/unit/test_team_prompt.py` - 4 (znaczniki, zapis z ostrzeżeniem, brak promptu, prompt z repo tylko ze znanymi znacznikami); `test_config.py` +1 parametryzowany (3 złe nazwy) i wartość domyślna; `test_index.py` +1 (opis promptu w spisie); `test_graph.py` - węzeł `team_prompt`, `AGENTS.md` po przebiegu; inżynier: 348 passed, 2 skipped.
- Test użytkownika: pytest 348 passed, 2 skipped; `--od-notatek` na robocie 03 - `AGENTS.md` z nazwą robota i datą, bez ostrzeżeń; w `index.md` pozycja `[AGENTS.md](AGENTS.md)` z opisem; plików wyniku 5.
- Propozycja commita: „Krok 44: prompt zespołu w wynikach (AGENTS.md)”

### Krok 45. Szkielety przebiegów i przejścia frameworka: `flows.py` - ✅ (M6 po teście w kilocode)
- Co zrobione: `decodagents/flows.py` - `life_cycle` (etapy „Cyklu życia” z pliku wiedzy frameworka), `framework_transitions` (graf przebiegu frameworka jako lista krawędzi: `start` → pierwszy etap, kolejne etapy, pętla „następna transakcja”, wejście do etapu błędu i powrót, ostatni etap → `koniec`), `framework_flow_markdown` (szkielet `przebieg_frameworku.md`: etapy z kodem robota `[plik:linia](notatka)` i systemami z notatek plików używanych przez punkt - `Hook.uses`, sekcja `Przejścia`), `transaction_flow_markdown` (szkielet `przebieg_transakcji.md`: pliki w zasięgu transakcja/oba i ich błędy), `plain_flow_markdown` (szkielet `przebieg.md` robota bez frameworka: kolejność uruchamiania - skrypty `.bat`, punkty wejścia, kolejność czytania - z powodem i pierwszym zdaniem „Celu”, wszystkie błędy), `write_flow_skeletons`, `flows_node`. Szkielety w `_robocze/szkielety/` (sekcje modelu puste do kroków 46-47). `aggregates.collect_errors` - wspólne zbieranie błędów dla `bledy.md` i szkieletów. Graf: `aggregates → flows → team_prompt → index`.
- Decyzje zatwierdzone przez użytkownika: **bez diagramów** (Mermaid usunięty z kodu, szablonów i planu) - wyniki mają tylko dane do diagramów: sekcja `Przejścia` w `przebieg_frameworku.md` (kod) i `przebieg_transakcji.md` (model, krok 47), graf jako lista krawędzi `- <z> -> <do> - <rodzaj> - <warunek>`; węzły - numery etapów/kroków oraz `start` i `koniec`; rodzaj: zwykłe, warunek, wyjątek, ponowienie, pętla; rozgałęzienia i złączenia jako kilka krawędzi z jednego/do jednego węzła. Rozważone i odrzucone: DOT (parser do kontroli), JSON (reguła 7), BPMN XML (rozwlekły). O3 zamknięta. Zmiany zanotowane w `plan.md` (W4, opis `flows.py`, tabela plików wyniku, O3), `plan_kroki.md` (kroki 45-47), `AGENTS.md` (reguła 7, lista „nie robimy”), `formaty/README.md` (sekcja „Przejścia”).
- Warianty przyjęte bez zgody: szkielety w `_robocze/szkielety/` zamiast w katalogu głównym wyników (niepełny plik myliłby model w kilocode); systemy etapu z notatek plików używanych przez metodę punktu, nie z pliku punktu.
- Odstępstwa od planu: diagram frameworka zastąpiony danymi przejść (decyzja użytkownika).
- Testy: `tests/unit/test_flows.py` - 8 (etapy z wiedzy, kod i systemy etapów, przejścia z `start`/`koniec`/rodzajem, szkielet transakcji po zasięgu, kolejność uruchamiania bez frameworka, zapis przez węzeł, wzór przejść transakcji z rozgałęzieniami i kontrolą rodzaju); `test_graph.py` - węzeł `flows`, szkielety po przebiegu; `test_formats.py` - `Przejścia` (kod) poza promptem; inżynier: 355 passed, 2 skipped. Przed wysłaniem szkielety uruchomione na kopii kodu i notatek robota 03.
- Test użytkownika: pytest 354 passed, 2 skipped (przed rozszerzeniem przejść); `--od-notatek` na robotach 03 i 02 - szkielety `przebieg_frameworku.md` i `przebieg_transakcji.md` (robot 03: 5 etapów, systemy CRM/OMNI, 5 plików i 37 błędów w zasięgu transakcji) oraz `przebieg.md` (robot 02: `przygotuj_dane.bat` → `run.bat` → `przetwarzanie.py` → `raport.py`, 27 błędów). Test ręczny poziomów 0-1 w kilocode (M6) - w toku.
- Propozycja commita: „Krok 45: szkielety przebiegów i przejścia frameworka (flows.py)”

---

## Decyzje

| Krok | Decyzja | Warianty odrzucone | Kto (zgoda / tryb mieszany) |
|---|---|---|---|
| przed 1 | Zachowanie sekcji (scalanie, linie czytane przez kod, sekcja funkcji) opisane w szablonie jako dane; kod nie zna nazw sekcji | nazwy sekcji w logice kroków 13, 36, 41-42 | zgoda |
| przed 1 | `model.py` zakładany przy pierwszej potrzebie; O5 zamknięta: `@dataclass` | struktury w modułach, przeniesienie w kroku 21; Pydantic | zgoda |
| przed 1 | Notatki dla ról `source`, `config`, `launch`; `doc`, `dependency`, `other` tylko w drzewie `index.md` | notatka dla każdego pliku | zgoda (wybór inżyniera na prośbę użytkownika) |
| przed 1 | Raport kopiowany do plików projektu claude.ai po każdym wpisie | tylko kopia na dysku | zgoda |
| 41 | Jednolite nazwy zasobów przez zasadę w prompcie analityka (ścieżka względem robota, część zmienna w `<>`), w kodzie tylko proste ujednolicenie; węzeł `aggregates` po notatkach i po `load_notes` | heurystyka łącząca opisy („X w Y”) w kodzie; agent ujednolicający nazwy | tryb mieszany |
| 42 | Kolejność rodzajów błędów z szablonu; ustawienia łączone po dokładnej nazwie; terminy porównywane bez apostrofów, różne definicje obok siebie | kolejność rodzajów w kodzie; łączenie ustawień po nazwie bez prefiksu sekcji; scalanie definicji terminu | tryb mieszany |
| 43 | `index.md` jako osobny węzeł po agregatach; zdanie zastępcze przy braku planu; kolejność czytania tylko z plikami z notatką | indeks w węźle agregatów; `Brak.` w wymaganej sekcji | tryb mieszany |
| 44 | O2: prompt zespołu w wynikach jako `AGENTS.md` (wczytywany przez kilocode); `team.prompt_output_name` opcjonalny; brak promptu i nieznany znacznik - ostrzeżenia | `.kilocode/rules/` w wynikach; błąd przebiegu przy braku promptu | tryb mieszany |
| 45 | Bez diagramów: sekcja `Przejścia` - graf jako lista krawędzi `- <z> -> <do> - <rodzaj> - <warunek>` ze `start` i `koniec` (O3 zamknięta); szkielety przebiegów w `_robocze/szkielety/` | diagram Mermaid składany kodem / pisany przez model; DOT; JSON; BPMN XML; szkielety w katalogu głównym | zgoda (bez diagramów, format przejść); tryb mieszany (miejsce szkieletów) |
