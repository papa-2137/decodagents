# AGENTS.md - zasady pracy w repozytorium decodagents (v2)

Instrukcje dla modeli i asystentów AI, które piszą kod w tym repozytorium. Przeczytaj przed pierwszą zmianą.

## Projekt w skrócie

**decodagents** to zespół agentów (LangGraph), który na podstawie kodu robota RPA (najpierw Python, później UiPath i NICE) tworzy **zestaw notatek w Markdown**. Przyszły model (np. w kilocode) odpowiada na pytania o robota **na podstawie samych notatek, bez kodu**. Wynik: `index.md`, `starting_prompt.md` i katalog `notatki/` (notatka na każdy plik robota, przebiegi, pytania kontrolne, braki wiedzy, uwagi recenzji).

**To jest wersja 2, pisana od nowa** na gałęzi `v2`. Wersja 1.0 działa i leży obok, w `..\decodagents-v1` (git worktree tagu `v1.0`) - **tylko do odczytu, nigdy jej nie zmieniaj**. Logikę z v1 wolno przenieść **wyłącznie po przepisaniu** na zasady z tego pliku; tabela „co skąd” jest w `dev_log/plan.md`, sekcja 9. Dziennik v1 jest w `dev_log/v1/`.

Zakres, wymagania i ustalenia: `dev_log/plan.md`. Kroki: `dev_log/plan_kroki.md`. Postęp: `dev_log/raport_wykonania.md`.

### Konwencje struktury

Kod (klasy, metody, atrybuty, moduły) po angielsku. Dane, szablony, prompty, wyniki i komunikaty dla użytkownika po polsku.

| Miejsce | Zawartość |
|---|---|
| `main.py` | jeden argument (ścieżka projektu) → `DecodagentsRun(path).run()` |
| `config.yaml` | jedyny plik konfiguracyjny |
| `general_coding_standards.md` | ogólne standardy kodowania zespołu (obowiązują w całości) |
| `decodagents/` | rdzeń: klasy-feature, `model.py` (klasy wymiany), `tools.py` (funkcje bezstanowe) |
| `decodagents/agents/` | feature'y wołające model, każdy w osobnym pliku |
| `decodagents/technologies/` | `base.py` (kontrakt), `python.py`, `uipath.py` i `nice.py` (puste klasy z krokami i szkieletem metod w docstringach), `README.md` (przepis dla autora technologii) |
| `formaty/` | szablony Markdown wszystkich plików pisanych przez model i kod + `starting_prompt.md` |
| `prompts/<agent>/` | `system.md` + `user.md`; `prompts/zasady_formy.md`, `prompts/poprawa_formy.md` |
| `wiedza/` | baza wiedzy zespołu w dowolnej formie: `index.md`, `frameworki/`, `systemy/`, `technologie/` (ścieżka w configu) |
| `tests/` | `fakes.py`, `helpers.py` (wspólne pomocniki testów), `probe_llm.py`, `logic_lines.py`, `unit/test_<moduł>.py`, `przyklady/` |
| `dev_log/` | `plan.md`, `plan_kroki.md`, `raport_wykonania.md`, `raport_wykonania_decyzje.md` (tabela decyzji), `raport_wykonania_fazy_<litera>.md` i `raport_wykonania_decyzje_fazy_<litera>.md` (archiwa zamkniętych faz), `wiadomosc_startowa.md`, `v1/` (archiwum) |
| `<robot>/decodagents_notes/` | wyniki uruchomienia |

## Sposób pracy

1. **Jeden krok = jedna rzecz = jeden test = jeden commit.** Nie przechodź dalej, dopóki test bieżącego kroku nie działa.
2. **Tryb mieszany.** Krok oznaczony **`[zgoda]`**: najpierw napisz, co zrobimy, jaką funkcję realizuje krok, po co i które pliki się zmienią; gdy da się to zrobić na kilka sposobów, przedstaw warianty z zaletami i wadami (czytelność, utrzymanie) i wskaż rekomendowany - **czekaj na decyzję**. Pozostałe kroki: wybierasz wariant rekomendowany, wykonujesz krok i opisujesz po fakcie decyzje (tabela w raporcie); użytkownik może cofnąć każdą. **Zmiana planu, nowa biblioteka albo odstępstwo od zasad zawsze wymagają zgody.**
3. Po zakończeniu kroku podaj dokładne polecenia PowerShell do testu (pytest i, gdy dotyczy, uruchomienie programu) i oczekiwany wynik. Zatrzymaj się i poczekaj na potwierdzenie.
4. Nie dodawaj plików, abstrakcji ani zależności spoza bieżącego kroku.
5. Jeśli plan wymaga zmiany, zaproponuj ją z uzasadnieniem i poczekaj. Nie zmieniaj kierunku po cichu.
6. **Git obsługuje użytkownik.** Nie wykonuj żadnych operacji git. Na końcu kroku zaproponuj treść commita („Krok N: …”).
7. **Dziennik:** po każdym kroku uzupełnij `dev_log/raport_wykonania.md` (wzór w pliku): wpis kroku na 15-25 linii (co zrobione, przeniesione z v1, decyzje, testy, wynik testu użytkownika, propozycja commita) i wiersze tabeli decyzji w `dev_log/raport_wykonania_decyzje.md`; szczegóły są w kodzie i w historii git. Zamknięta faza przechodzi do archiwum `dev_log/raport_wykonania_fazy_<litera>.md` (wpisy kroków bez zmian treści); w `raport_wykonania.md` zostają podsumowanie z odsyłaczem do archiwum i wpisy faz otwartych, a wiersze decyzji zamkniętej fazy przechodzą do `raport_wykonania_decyzje_fazy_<litera>.md` (tabela w `raport_wykonania_decyzje.md` zawiera tylko fazy otwarte). Kopię raportów w projekcie claude.ai (`development/decodagents/dev_log/`) robimy tylko przy zamknięciu fazy: archiwum fazy i bieżący raport. Plan zmieniaj tylko po decyzji użytkownika.
8. Komunikacja po polsku. Przy pierwszym użyciu mechanizmu LangGraph (`Send`, reducery) wyjaśnij krótko, jak działa.
9. **Nie zmieniaj niczego w `..\decodagents-v1`** ani w oryginale robota 01 (`tests\01_rpa_challange_roboforge`).

## Środowisko

- **Python 3.14**, venv w katalogu **`venv`** (bez kropki), Windows, PowerShell.
- Wszystko uruchamiamy z katalogu głównego repo: program `python main.py <ścieżka robota>`, testy `python -m pytest tests/unit`, diagnostyka `python -m tests.probe_llm --profile <nazwa>`.
- Zależności w `requirements.txt`: tylko bezpośrednie, bez wersji. Na start są: `pyyaml`, `pytest`, `langchain-core`, `langchain-openai`, `jinja2`, `langgraph`. Nowa biblioteka wymaga zgody.
- Pliki repo w UTF-8. W kodzie i plikach repo zwykły myślnik `-`, bez półpauz i pauz.

## Konfiguracja

Jeden `config.yaml`. Config trzyma wyłącznie *nazwy* zmiennych środowiskowych (`LLM_API_KEY`, `LLM_BASE_URL`) i nazwy modeli, nigdy wartości kluczy. Parametry modelu (`params`) przekazujemy tylko te, które są w profilu. Szkic: `dev_log/plan.md`, sekcja 11.

## Zasady programistyczne

**Obowiązują w całości ogólne standardy zespołu: [`general_coding_standards.md`](general_coding_standards.md)** (zasady nadrzędne, kod obiektowy, moduły, układ pliku, definicje, nazwy, słowniki i literały, bloki i komentarze, docstringi, błędy, testy, rozmiar, dokumentacja, praca z modelem AI). Przeczytaj go przed pierwszą zmianą. Kopia dokumentu dla innych projektów: `..\..\architecture\general_coding_standards.md` (i w projekcie claude.ai pod tą samą ścieżką); zmiany wprowadzamy w obu miejscach. Ten plik zawiera tylko to, co dotyczy wyłącznie decodagents.

### Uszczegółowienia dla decodagents

1. **Klasy usługowe z kilkoma metodami publicznymi** (wyjątek od „jedyną metodą publiczną jest `run()`”): `ModelClient`, `Generation`, `PromptBuilder`, `Template`, `KnowledgeBase`, `OutputDir`, `RunLog`, `TechnologyLoader` oraz klasy kontraktu technologii (`technologies/base.py`). `Config` udostępnia wynik `run()` w atrybutach, bo czytają go wszyscy.
2. **Klasy wymiany** są tylko w `model.py` (`SourceFile`, `ProjectMap`, `Plan`, `NoteResult`) i w `technologies/base.py` (`EntryPoint`, `Unit`). Stan grafu (`state.py`, `RunState`) przenosi wyłącznie je i listy wyników.
3. **Węzeł LangGraph jest cienkim opakowaniem** (`graph.py`): tworzy obiekt feature'a, woła `run()` i zwraca zmianę stanu. Przy `Send` każdy plik dostaje własny obiekt; listy wyników łączą reducery `operator.add`.
4. **`tools.py`** jest jedynym miejscem na funkcje (bezstanowe, bez pojęć decodagents).
5. **Modele tylko przez `langchain_openai.ChatOpenAI`**, importowany wyłącznie w `llm.py`. Wszystkie wywołania modelu z kontrolą formy idą przez `Generation`.
6. **Obce pliki** (analizowane roboty) czytamy wyłącznie przez `tools.read_text_safe` (BOM, UTF-8, cp1250, zamiana złych bajtów); technologie - przez `Technology.read_file`.
7. **Nazwa sekcji szablonu używana przez kod** jest stałą w klasie, która jej używa, ma notatkę `<!-- dev: STAŁA NAZWA ... -->` w szablonie i pozycję w teście stałych nazw (`test_formats.py`) - wszystko w tym samym kroku (zasada architektury 3).
8. **Technologie (UiPath, NICE) pisze inny zespół:** w `technologies/uipath.py` i `nice.py` są kroki i szkielety metod w docstringach, przepis w `technologies/README.md`. Klas nie wypełniamy implementacją w tym repozytorium bez prośby; kontrakt sprawdza technologia testowa z przepisu.

## Zasady architektury

1. **Model pisze, kod układa pliki i sprawdza nagłówki.** Kod nie liczy agregatów, zasięgów ani grafów przejść i nie parsuje treści napisanej przez model poza: obecnością nagłówków, wycinaniem sekcji po nagłówku, listą „Funkcje” i odwołaniami `funkcja:linia` (kontrola linii) oraz sekcjami planu (sekcja 6 `plan.md`).
2. **Wszystko w Markdown.** Bez structured output, schematów JSON odpowiedzi i plików JSON w przepływie i w wynikach. Stan między etapami żyje w stanie grafu.
3. **Szablony w jednym miejscu (`formaty/`)** - zwykły Markdown z nagłówkami i komentarzami `<!-- wymagane | opcjonalne: instrukcja -->`. `Template` czyta z nich nagłówki i wymagalność; kod nie wpisuje nazw sekcji w logikę. Komentarze `<!-- dev: ... -->` są dla deweloperów: `Template` ich nie widzi, a każdy szablon zaczyna się blokiem `<!-- dev: ZAKRES EDYCJI ... -->` (konwencja i tabela „co wymaga zmiany kodu”: `formaty/README.md`). Nazwa sekcji używana przez kod jest stałą w klasie, która jej używa (jedno miejsce na nazwę). Kod, który zaczyna korzystać z nazwy sekcji, w tym samym kroku dodaje stałą, notatkę `dev:` w szablonie i pozycję w teście stałych nazw.
4. **Jedno wspólne wywołanie modelu (`Generation`):** wywołanie → kontrola nagłówków (i kontrole dodatkowe, np. linii) → przy problemach ponowienie z listą problemów (limit `llm.form_fix_attempts`) → wynik z problemami, które zostały.
5. **Baza wiedzy ma dowolną strukturę.** Kod niczego w plikach `wiedza/` nie parsuje ani nie wymusza; pusty plik = brak wiedzy, bez błędu. `wiedza/index.md` dostaje każdy agent; pozostałe pliki przypisuje planner. Czego agent nie znalazł w wiedzy, zapisuje w sekcji „Braki wiedzy”.
6. **Rdzeń nie zna żadnego języka, frameworka ani systemu.** Wiedza o technologii jest tylko w `technologies/<nazwa>.py` (np. tylko `python.py` importuje `ast`). Frameworki i systemy istnieją wyłącznie w `wiedza/`. Technologie włącza lista `technologies` w configu; nazwa z listy = plik `technologies/<nazwa>.py` z jedną klasą dziedziczącą po `Technology`.
7. **Prompty:** `system.md` (stałe instrukcje) + `user.md` (Jinja2, `StrictUndefined`). Dane wejściowe zawsze w `user`, w znacznikach - ochrona przed prompt injection z kodu robota.
8. **Katalog wyników `<robot>/decodagents_notes/`:** na górze tylko `index.md`, `starting_prompt.md` i `notatki/`. Znacznik `notatki/.decodagents_output`; czyszczenie tylko katalogu ze znacznikiem, katalog bez znacznika → czytelny błąd, niczego nie kasujemy; zapis tylko w katalogu wyników; brak prawa zapisu → błąd przed wywołaniami modelu; skaner zawsze pomija `decodagents_notes/`.
9. **Sekrety:** pliki z `scan.secret_files` trafiają do modelu tylko jako metadane; wartości z `scan.secret_values` są maskowane (`***`) przed wysłaniem do modelu.
10. **Czego nie da się ustalić z kodu ani z bazy wiedzy, tego nie piszemy.** Brak wiedzy zgłaszamy wprost. Zmyślona treść jest gorsza niż brak treści.

## Testy

Ogólne zasady testów: `general_coding_standards.md`, sekcja 12. Dla decodagents:

1. Model udaje `tests/fakes.py` (`FakeChatModel`); prawdziwy model tylko w `python -m tests.probe_llm` i ręcznych przebiegach na robotach testowych (`..\..\tests\`).
2. Wspólne pomocniki testów (ścieżki repozytorium, zapis plików, odczyt logu i wyników, przechwycenie ekranu, udawany model i jego odpowiedzi, kontekst przebiegu, robot testowy agentów) są w `tests/helpers.py`, importowanym jako `import tests.helpers as _helpers`. Pliki testów nie importują niczego z innych plików testów. Pliki testów agentów: `tests/unit/test_<nazwa_pliku_agenta>.py`. Projekty przykładowe w `tests/przyklady/<technologia>/` (test kontraktu technologii), notatka wzorcowa w `tests/przyklady/notatki/`.
3. Po kamieniach milowych raport podaje liczbę linii pakietu i testów (cel orientacyjny: testy nie większe niż kod).

## Rozmiar kodu

1. **Liczy się logika** - linie, które coś robią (bez pustych linii, komentarzy, docstringów i linii samej sygnatury). Miara: `python -m tests.logic_lines`.
2. **Każdy moduł ma budżet logiki** (`dev_log/plan.md`, sekcja 13). Moduł może przekroczyć budżet najwyżej o 10% bez pytania, jeśli logika pakietu mieści się w celu 2 150; raport podaje przekroczenie z jednym zdaniem uzasadnienia. Większe przekroczenie albo przekroczenie celu całości wymaga zgody użytkownika. W krokach 27-30 przed pisaniem kodu wskaż, gdzie oszczędzasz (zapasu na cel prawie nie ma).
3. **Po każdym kroku** raport podaje logikę pakietu razem i logikę zmienionych modułów. Cel całości: ok. 2 150 linii logiki (miara: `tests/logic_lines.py`).
4. Zanim dodasz kod, sprawdź, czy tej samej rzeczy nie da się osiągnąć instrukcją w szablonie albo prompcie - tańszy jest zawsze tekst dla modelu niż logika w kodzie.

## Nie proponuj bez wyraźnej prośby

- Rezygnacji z LangGraph; podgrafów, pętli ReAct, tool callingu.
- Gołych funkcji z logiką poza `tools.py`; klas z samymi danymi poza klasami wymiany.
- Structured output, schematów JSON, plików JSON w przepływie albo w wynikach; Pydantic i bibliotek do walidacji.
- Parsowania plików wiedzy albo wymuszania ich struktury.
- Agregatów, zasięgów, grafów przejść i szkieletów przebiegów liczonych kodem.
- Opcji wiersza poleceń poza ścieżką projektu; trybów pracy programu.
- `pathlib`; wielu plików konfiguracyjnych, `.env`, `python-dotenv`; natywnych SDK dostawców modeli.
- `.venv` z kropką, `src/` layoutu, `pyproject.toml`, instalowania pakietu.
- Wektorowej bazy danych i embeddingów.
- Analizowania plików frameworka; wyznaczania transakcji w robocie bez frameworka.
- Zmian w mechanizmie kawałków względem v1 (poza przepisaniem na klasy) - działał dobrze.
- Implementacji UiPath i NICE (puste klasy z kontraktem).
- Instalowania bibliotek „na zapas”.
- Funkcjonalności usuniętych przy odchudzeniu (`plan.md`, sekcja 13): przekrojów i agregatów w żadnej postaci, przeglądu w indeksie pisanego przez model, planu na plik (wskazówki, wiedza i kolejność od modelu), tabeli zużycia `zuzycie.md`, walidacji typów i nieznanych kluczy configu, kontroli kolejności sekcji.
