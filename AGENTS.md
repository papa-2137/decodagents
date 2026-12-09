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
| `decodagents/` | rdzeń: klasy-feature, `model.py` (klasy wymiany), `tools.py` (funkcje bezstanowe) |
| `decodagents/agents/` | feature'y wołające model, każdy w osobnym pliku |
| `decodagents/technologies/` | `base.py` (kontrakt), `python.py`, puste `uipath.py` i `nice.py`, `README.md` (przepis dla autora technologii) |
| `formaty/` | szablony Markdown wszystkich plików pisanych przez model i kod + `starting_prompt.md` |
| `prompts/<agent>/` | `system.md` + `user.md`; `prompts/zasady_formy.md`, `prompts/poprawa_formy.md` |
| `wiedza/` | baza wiedzy zespołu w dowolnej formie: `index.md`, `frameworki/`, `systemy/`, `technologie/` (ścieżka w configu) |
| `tests/` | `fakes.py`, `probe_llm.py`, `unit/test_<moduł>.py`, `przyklady/` |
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

> Ogólne standardy programowania użytkownika, obowiązujące w każdym projekcie, są w `..\..\architecture\standardy-programowania.md` (kopia w projekcie claude.ai: `architecture/standardy-programowania.md`). Punkty 13-19 poniżej to ich wyciąg dla tego repozytorium; przy rozbieżności obowiązuje ten plik, a zmiany stylu wprowadzamy w obu miejscach.

### Kod w pełni obiektowy - zasada nadrzędna

1. **Każdy przebieg jest klasą-feature**, która go reprezentuje. Nie piszemy gołych funkcji z logiką. Dotyczy skanera, agentów, autorów plików wyników, całego przebiegu programu (`DecodagentsRun` zamiast `main()`), technologii, configu, katalogu wyników, logu.
2. **Wszystkie atrybuty są zdefiniowane w `__init__`.** Wartości z zewnątrz przypisujemy od razu; wartości powstające w trakcie przebiegu mają w `__init__` przypisane `None` (albo pustą listę lub słownik). Czytając `__init__`, widać cały stan obiektu.
3. **Metody odwołują się do stanu przez `self`.** Nie przekazujemy między metodami tej samej klasy wartości, które są atrybutami.
4. **`run()` jest spisem treści.** Wywołuje kolejne metody po kolei i nie zawiera szczegółów.
5. **Jedna metoda robi jedną rzecz.** Nazwa zaczyna się od czasownika i mówi, co metoda robi (`_read_code`, `_select_knowledge`, `_write_note`, `_check_line_references`, `_save_note`).
6. **Jedyną metodą publiczną feature'a jest `run()`.** Wyjątki: metody kontraktu technologii (`technologies/base.py`) i metody usługowe klas używanych przez wiele feature'ów (`ModelClient`, `Generation`, `PromptBuilder`, `Template`, `KnowledgeBase`, `OutputDir`, `RunLog`) - te mają kilka metod publicznych, każda robi jedną rzecz. Pozostałe metody mają nazwę z podłogą.
7. **Docstring metody mówi, który atrybut wypełnia i z których korzysta.** Atrybutów feature'a nie czytamy z zewnątrz przed zakończeniem `run()`; wynik to wartość zwrócona przez `run()` (zwykle klasa wymiany).
8. **Węzeł LangGraph jest cienkim opakowaniem:** tworzy obiekt feature'a, woła `run()` i zwraca zmianę stanu. Logika nie siedzi w węźle.
9. **Równoległość:** przy `Send` każdy element (np. plik robota) dostaje własny obiekt. Obiekty feature'ów nie są współdzielone między gałęziami.
10. **Klasy wymiany danych:** między feature'ami i przez stan grafu przepływa kilka małych klas `@dataclass` z samymi danymi - w `model.py` (`SourceFile`, `ProjectMap`, `Plan`, `NoteResult`) i w `technologies/base.py` (`EntryPoint`, `Unit`). To jedyne, co jeden feature wie o drugim. Nie przekazujemy całych obiektów feature'ów. Poza klasami wymiany nie tworzymy klas z samymi danymi. Nowa klasa wymiany wymaga zgody.
11. **`tools.py`:** jedyne miejsce na funkcje. Są tam tylko funkcje bezstanowe, bez wiedzy o projekcie, agentach i formatach, każda do kilkunastu linii. Coś, co ma stan, kroki albo zna pojęcia decodagents, jest klasą-feature w swoim module.

```python
class FileNote:
    """Notatka jednego pliku robota: analiza, recenzja, poprawka i kontrola linii.

    Po co: notatka pliku to podstawowy produkt narzędzia - z notatek przyszły model odpowiada na pytania o robota.
    """

    def __init__(
        self,
        ctx: _context.RunContext,
        file: _model.SourceFile,
        plan: _model.Plan,
    ) -> None:
        self.ctx = ctx
        self.file = file
        self.plan = plan
        self.code = None
        self.knowledge = None
        self.note = None
        self.remarks = None
        self.problems = []

    def run(self) -> _model.NoteResult:
        """Tworzy notatkę pliku i zwraca jej wynik."""
        self._read_code()
        self._select_knowledge()
        self._write_note()
        self._review_note()
        self._apply_remarks()
        self._check_line_references()
        self._save_note()
        note_result = self._build_result()
        return note_result
```

### Pozostałe zasady kodu

1. **Prostota zamiast formalizmów.** Konstrukcje czytelne dla każdego programisty Pythona; sprawdzenia zwykłym kodem, bez walidatorów i bibliotek do walidacji. Formalizm tylko wtedy, gdy bez niego grozi wyciek sekretu, utrata danych albo kosztowny, trudny do wykrycia błąd - wtedy zaproponuj go i uzasadnij.
2. **Podłoga = „nie jest częścią interfejsu”.** Metody, klasy i stałe używane tylko wewnątrz modułu mają nazwę z `_`.
3. **Moduły własnego projektu importujemy w całości, z aliasem z podłogą**, i wołamy przez nazwę modułu (`import decodagents.tools as _tools`; `_tools.read_text_safe(path)`). Nie importujemy pojedynczych nazw z modułów projektu. Adnotacje typów też przez alias. Biblioteki zewnętrzne i standardową importujemy normalnie.
4. **Moduły uruchamiamy przez `-m`** z katalogu głównego; pakietu nie instalujemy.
5. **Ścieżki tylko przez `os.path`**, jako `str`; bez `pathlib`. Zmienne środowiskowe tylko przez `os`.
6. **Obce pliki** (analizowane projekty) czytamy wyłącznie przez `tools.read_text_safe` (BOM, UTF-8, cp1250, zamiana złych bajtów).
7. **Modele tylko przez `langchain_openai.ChatOpenAI`**, importowany wyłącznie w `llm.py`. Wszystkie wywołania modelu idą przez `Generation`.
8. **Każdy parametr definicji w osobnej linii** (także `self` i pojedynczy parametr), przecinek po każdym (także ostatnim), nawias z typem wyniku w osobnej linii. Metoda bez parametrów poza `self` - też w osobnych liniach (`self,`). Dotyczy tylko definicji.
9. **Wynik przed `return` przypisany do zmiennej o opisowej nazwie.**
10. **Bez stałych na poziomie modułu, jeśli używa ich tylko jedna metoda.**
11. **Plik podzielony na sekcje** komentarzami-nagłówkami (np. `# --- Odczyt ---`, `# --- Wywołanie modelu ---`, `# --- Zapis ---`) w kolejności od podstaw do `run()`.
12. **Docstringi:**
    - moduł: co robi, **dlaczego istnieje** (jaki problem rozwiązuje), rola na poziomie warstwy (np. „używany przez agentów”), bez listy wywołujących,
    - klasa i metody publiczne: pierwszy akapit - CO robi; akapit **`Po co:`**; opcjonalnie **`Uwaga:`** (niuans, który może zmylić utrzymaniowca),
    - metody z podłogą: jedno zdanie CO plus atrybuty, które wypełnia i z których korzysta (zasada obiektowa 7),
    - nie piszemy, gdzie coś jest wołane.
13. **Docstringi mówią dokładnie, co jest sprawdzane lub robione.** Nie piszemy ogólnego „sprawdza”, „obsługuje”, „przetwarza”. Docstring jest pełnymi zdaniami i podaje konkret: np. „sprawdza, czy klucz `wiedza` jest zapisany w sekcji `paths`”, „sprawdza, czy plik konfiguracyjny istnieje na dysku”, „sprawdza, czy wartość `max_concurrency` jest liczbą całkowitą co najmniej 1”. Nie oszczędzamy miejsca w docstringach.
14. **Bloki z wcięciem (`if`, `for`, `while`, `with`, `try`) są oddzielone od reszty kodu i opisane:** przed blokiem jedna pusta linia i komentarz mówiący, co blok robi (pierwszy blok w metodzie może stać zaraz po docstringu); po bloku zawsze jedna pusta linia, także przed `return`. Dotyczy też bloków zagnieżdżonych i testów. W pustych liniach nie zostawiamy spacji.
15. **Układ klasy-feature:** `__init__`, potem `run()` otoczone z góry i z dołu liniami-komentarzami (`# ------`) z podpisem, żeby wyróżniało się w pliku, potem metody prywatne w kolejności ich wywołania w `run()` (metoda pomocnicza stoi zaraz po metodzie, która ją woła), na końcu sprawdzenia wartości używane przez wiele metod.
16. **Nazwy deskryptywne.** Atrybuty, parametry, zmienne (także w pętlach, wyrażeniach listowych i lambdach) i funkcje testowe mają nazwy mówiące, co zawierają lub robią, nawet jeśli są dłuższe: `config_content`, `profile_name`, `required_keys`, `config_location`, `file_bytes`. Nie używamy nazw ogólnych (`data`, `value`, `item`, `text`, `path`, `name`, `key`, `line`, `result`, `tmp`) ani jednoliterowych (`d`, `n`, `i`, `x`). Wyjątki: nazwy narzucone przez bibliotekę (`self`, `tmp_path`, `monkeypatch`).
17. **Listy (i inne zbiory wartości) nie wchodzą do wywołania jako literały.** Lista, krotka albo słownik przekazywane do funkcji lub metody są najpierw zapisane w zmiennej lokalnej o opisowej nazwie, w linii nad wywołaniem, a wywołanie dostaje tę zmienną. Dotyczy też pustej listy (nazwa mówi, czemu jest pusta, np. `no_optional_keys_lst`) i listy w nagłówku pętli `for`. Pojedynczy napis jako argument może zostać w wywołaniu. Przykład: `required_llm_keys_lst = [...]`, `no_optional_keys_lst = []`, w następnej linii `self._check_keys(llm_section_dic, required_llm_keys_lst, no_optional_keys_lst, "llm")`. Wyjątek: tabele przypadków w `@pytest.mark.parametrize`.
18. **Pobranie wartości ze słownika i sufiksy typów.** Każde pobranie wartości ze słownika po kluczu (`slownik["klucz"]`, `slownik.get("klucz", domyslna)`) jest osobnym przypisaniem do zmiennej o opisowej nazwie, np. `llm_section_agents = llm_section_dic["agents"]`; dopiero tej zmiennej używamy dalej (nie piszemy `funkcja(slownik["klucz"])` ani `slownik["a"]["b"]`). Zmienna, parametr lub atrybut, który jest słownikiem, ma na końcu nazwy `_dic`, a który jest listą - `_lst` (`config_content_dic`, `required_keys_lst`, `self.llm_profiles_dic`, `self.technologies_lst`). Wartość, której typ jest jeszcze nieznany (np. dopiero co wczytana z pliku i nieprzepuszczona przez sprawdzenie typu), nie dostaje sufiksu. Wyjątki: zapis do słownika (`slownik["klucz"] = ...`), pętla po `.items()` oraz lambdy w tabelach `@pytest.mark.parametrize`.
19. **Kod w metodzie dzielimy na bloki logiczne.** Blok to grupa instrukcji robiących jedną rzecz; zmienne przygotowane pod wywołanie (np. listy kluczy, pobrane wartości) i samo wywołanie, które z nich korzysta, należą do jednego bloku. Bloki oddziela jedna pusta linia, a nad każdym stoi komentarz mówiący rzeczowo, co blok robi, np. „Sprawdzenie, czy chunk_lines i max_file_size_kb są liczbami całkowitymi co najmniej 20”, a nie opis techniczny („wywołanie _check_int”). Komentarz nad blokiem opisuje cały blok, także gdy zaczyna się od przypisań zmiennych. Dotyczy to bloków z wcięciem (zasada 14), bloków zwykłych instrukcji, grup atrybutów w `__init__` i testów (przygotowanie, wykonanie, sprawdzenie to osobne bloki). `return` zostaje w bloku, który buduje zwracany wynik.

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

1. **pytest, w prostej formie:** funkcje `test_*`, `assert`, `tmp_path`, `@pytest.mark.parametrize`, `monkeypatch`. Bez klas testowych, rozbudowanego `conftest.py`, bibliotek do mockowania i pluginów.
2. **Jeden plik testów na jeden moduł:** `tests/unit/test_<moduł>.py` (agenci: `test_<nazwa_pliku_agenta>.py`), w środku kilka funkcji testowych, nie jedna długa.
3. **Testujemy zachowanie `run()` feature'a** (i metod publicznych klas usługowych), a nie każdą metodę prywatną. Testy przenoszonej logiki przenosimy razem z nią, przepisane na nowe klasy.
4. **Bez sieci i kluczy:** model udaje `tests/fakes.py`. Prawdziwy model tylko w `tests/probe_llm.py` i ręcznych przebiegach na robotach testowych.
5. **Dane testowe** w `tmp_path` albo w `tests/przyklady/`. Roboty testowe spoza repo tylko w ręcznych przebiegach.
6. **Każdy krok z logiką dodaje lub zmienia testy w tym samym kroku**; cały `python -m pytest tests/unit` przechodzi po każdym kroku.
7. **Cel orientacyjny: testy nie większe niż kod.** W raporcie po kamieniach milowych podajemy liczbę linii pakietu i testów.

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
