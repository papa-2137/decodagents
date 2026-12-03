# AGENTS.md - zasady pracy w repozytorium decodagents

Instrukcje dla modeli i asystentów AI, które piszą kod w tym repozytorium. Przeczytaj przed pierwszą zmianą.

## Projekt w skrócie

**decodagents** to zespół agentów (LangGraph), który na podstawie kodu robota RPA (najpierw Python, później UiPath i NICE) tworzy **zestaw notatek w Markdown** z mapą (`index.md`), agregatami, opisem przebiegu frameworka i transakcji oraz promptem zespołu dla przyszłego modelu. Przyszły model (np. w kilocode) odpowiada na pytania o robota **na podstawie samych notatek, bez kodu**. Dokument końcowy (np. do audytu) nie jest częścią tego projektu - powstaje osobno z notatek.

Zakres, wymagania i ustalenia: `dev_log/plan.md`. Kroki: `dev_log/plan_kroki.md`. Tu są zasady obowiązujące od pierwszej linii kodu. Projekt jest pisany **od zera**. Poprzednicy (`development/doc-agents`, `development/dev-agents`) służą wyłącznie do podglądu: wolno sprawdzić, jak coś zostało rozwiązane, ale nie kopiujemy kodu.

Gryps: **„towar”** = ten projekt (decodagents), **„Kwadrat”** = miejsce, w którym towar powstaje, **„miasto”** = praca (środowisko firmowe, w którym towar będzie używany). Towar powstaje na Kwadracie i jest wypychany na miasto.

### Konwencje struktury

Kod (moduły, funkcje, zmienne) po angielsku. Dane, szablony, prompty, wyniki i komunikaty dla użytkownika po polsku.

| Miejsce | Zawartość |
|---|---|
| `main.py` | argumenty → config → graf → uruchomienie |
| `config.yaml` | jedyny plik konfiguracyjny (sekcje) |
| `decodagents/` | rdzeń: config, model, formaty, wiedza, prompty, skaner, graf, zapis wyników |
| `decodagents/agents/` | agenci, każdy w osobnym pliku |
| `decodagents/technologies/` | technologie analizowanych projektów: `base.py` (kontrakt), `python.py`, puste `uipath.py` i `nice.py`, słownik technologii w `__init__.py`, przepis dodania technologii w `README.md` |
| `formaty/` | **jedno miejsce opisu formatów**: szablon każdego pliku Markdown, który pisze model albo kod (notatka, plan, recenzja, index, agregaty, przebiegi, pytania, pliki wiedzy) |
| `prompts/<agent>/` | `system.md` + `user.md` - prompty bazowe, ogólne, bez wiedzy o systemach zespołu |
| `wiedza/` | baza wiedzy rdzenia: wiedza o technologiach (np. `python.md`) |
| `zespol/` | **warstwa zespołu** (przykładowa; na mieście ścieżka z configu): `wiedza/systemy/`, `wiedza/frameworki/`, `uwagi/`, `prompt_kilocode.md`, `README.md` |
| `tests/` | `probe_llm.py` (diagnostyka modelu), `fakes.py` (udawany model), `unit/test_<moduł>.py` (pytest), `przyklady/` (małe projekty i notatki wzorcowe do testów) |
| `dev_log/` | `plan.md`, `plan_kroki.md`, `raport_wykonania.md`, `wiadomosc_startowa.md` |
| `<projekt analizowany>/decodagents_notes/` | wyniki uruchomienia (szczegóły w regule 14) |

## Sposób pracy

1. **Jeden krok = jedna rzecz = jeden test = jeden commit.** Nie przechodź dalej, dopóki test bieżącego kroku nie działa.
2. **Tryb mieszany (od kroku 1).** Krok oznaczony w planie **`[zgoda]`**: najpierw napisz, co zrobimy, jaką funkcję realizuje krok, po co i które pliki się zmienią; gdy da się to zrobić na kilka sposobów, przedstaw warianty z zaletami i wadami (z punktu widzenia czytelności i utrzymania) i wskaż rekomendowany - **czekaj na decyzję**. Pozostałe kroki: wybierasz wariant rekomendowany, wykonujesz krok i opisujesz po fakcie, co zrobiłeś i jakie warianty przyjąłeś (tabela decyzji w raporcie); użytkownik testuje, robi commit i może cofnąć każdą decyzję. **Zmiana planu, nowa biblioteka albo odstępstwo od zasad zawsze wymagają zgody.**
3. Po zakończeniu kroku podaj dokładne polecenia PowerShell do testu (pytest i, gdy dotyczy, uruchomienie programu) i oczekiwany wynik. Potem zatrzymaj się i poczekaj na potwierdzenie.
4. Nie dodawaj plików, abstrakcji ani zależności spoza bieżącego kroku. Jeśli coś wydaje się potrzebne - zaproponuj i zapytaj.
5. Jeśli plan wymaga zmiany, zaproponuj ją z uzasadnieniem i poczekaj na decyzję. Nie zmieniaj kierunku po cichu.
6. Git (commit, push) obsługuje użytkownik. Nie wykonuj żadnych operacji git (także `git add`). Na końcu kroku możesz zaproponować treść commita.
7. **Dziennik prac:** po każdym kroku uzupełnij `dev_log/raport_wykonania.md` - co zrobione, wynik testu, odstępstwa od planu z uzasadnieniem (tabela decyzji na końcu raportu). Gdy raport się rozrośnie, zamknięte fazy przenieś do `dev_log/raport_wykonania_fazy_*.md`. Plan (`plan.md`, `plan_kroki.md`) zmieniaj tylko po decyzji użytkownika.
8. Komunikacja z użytkownikiem po polsku. Przy pierwszym użyciu mechanizmu LangGraph (stan, reducery, `Send`, krawędzie warunkowe) i pytest (`assert`, `tmp_path`, `parametrize`) wyjaśnij krótko, jak działa.

## Środowisko

- **Python 3.14.** Zakaz składni spoza 3.14.
- Środowisko wirtualne w katalogu **`venv`** (bez kropki): `py -V:3.14 -m venv venv`.
- Windows, PowerShell. Wszystko uruchamiamy z katalogu głównego repo: moduły przez `python -m ...`, testy przez `python -m pytest tests/unit`.
- Zależności dopisujemy ręcznie do `requirements.txt`: tylko bezpośrednie, bez wersji, bez `pip freeze`, każda dochodzi w kroku, który jej potrzebuje.
- Pliki tekstowe w repo zapisujemy w UTF-8. W kodzie i plikach repo zwykły myślnik `-`, bez półpauz i pauz.

## Konfiguracja

Jeden `config.yaml` w katalogu głównym, podzielony na sekcje. **Każda wartość, która na mieście jest inna, ma pod spodem zakomentowaną linię z wartością na miasto** - przejście Kwadrat → miasto to zakomentowanie jednej linii i odkomentowanie drugiej:

```yaml
llm:
  profiles:
    small:
      provider: openai_compatible
      model: claude-haiku-5-5
      # model: azure/genai4all/gpt-5-no-filter
      api_key_env: LLM_API_KEY
      # api_key_env: BAZOOKA_KEY
      base_url_env: LLM_BASE_URL
      # base_url_env: BAZOOKA_URL
      params: { max_tokens: 16000 }
```

- Alternatywa zawsze w osobnej linii, nigdy w komentarzu za wartością.
- Config trzyma wyłącznie *nazwy* zmiennych środowiskowych i nazwy modeli, nigdy wartości kluczy.
- Parametry modelu (`params`) są opcjonalne - kod przekazuje tylko te, które są podane w profilu.
- Ustawienia, które zespół może chcieć zmieniać (wzorce ról plików, wzorce sekretów, limity, ścieżka warstwy zespołu), trzymamy w configu, a nie w kodzie.
- Na mieście pierwszą rzeczą po przerzuceniu kodu jest `python -m tests.probe_llm` na profilu miejskim.

## Reguły kodu

**Zasada nadrzędna: prostota zamiast formalizmów.** Wybieraj konstrukcje czytelne dla każdego programisty Pythona: zwykłe funkcje, pętle, `if`, jawne przypisania. Struktury danych w pamięci to `@dataclass` z typami pól (biblioteka standardowa) - bez walidatorów, metaklas i sztuczek; sprawdzenia piszemy zwykłym kodem. Formalizm jest uzasadniony tylko wtedy, gdy bez niego realnie grozi wyciek sekretu, utrata danych albo kosztowny, trudny do wykrycia błąd - wtedy zaproponuj go i krótko uzasadnij.

1. **Moduły uruchamiamy przez `-m`** z katalogu głównego. Importy modułów projektu działają wtedy bez instalowania pakietu.
2. **Agent = czysta funkcja + cienki węzeł.** Logikę da się wywołać bez grafu; węzeł grafu tylko ją opakowuje:
   ```python
   def plan(                                  # logika
       project_map: _model.ProjectMap,
       ctx: _context.RunContext,
   ) -> _model.Plan: ...

   def plan_node(                             # węzeł
       state: _state.RunState,
       runtime: Runtime[_context.RunContext],
   ) -> dict:
       return {"plan": plan(state["project_map"], runtime.context)}
   ```
3. **Pliki czytamy zawsze z `encoding="utf-8"`**; obce pliki (analizowane projekty) wyłącznie przez wspólną funkcję z `decodagents/files.py` (BOM, UTF-8, cp1250, zamiana złych bajtów).
4. **Ścieżki tylko przez `os.path`**, trzymane jako `str`. **Nie używamy `pathlib`.**
5. **Zmienne środowiskowe tylko przez `os`** (`os.environ[...]` / `os.getenv(...)`). Na Kwadracie: `LLM_API_KEY`, `LLM_BASE_URL`; na mieście: `BAZOOKA_KEY`, `BAZOOKA_URL`.
6. **Modele wyłącznie przez bibliotekę OpenAI:** `langchain_openai.ChatOpenAI` z `base_url`. **Tylko `decodagents/llm.py` importuje `langchain_openai`.** Wszyscy agenci wołają model przez jedną wspólną funkcję, która zwraca tekst albo czytelny błąd (`finish_reason`, tokeny, końcówka uciętej odpowiedzi).
7. **Model pisze Markdown według szablonu z `formaty/`; kod sprawdza formę.** Nie używamy structured output ani schematów JSON odpowiedzi. Każda odpowiedź modelu przechodzi przez jedną wspólną funkcję: wywołanie → kontrola formy według szablonu → przy problemach ponowienie z listą problemów (limit z configu) → wynik z listą problemów, które zostały. Pliki zbiorcze (index, agregaty, szkielety przebiegów z przejściami między etapami) składa kod, nie model. Diagramów (np. Mermaid) nie generujemy - wyniki mają tylko dane do nich: sekcje `Przejścia` w przebiegach, graf jako lista krawędzi `- <z> -> <do> - <rodzaj> - <warunek>` z węzłami `start` i `koniec`.
8. **Formaty w jednym miejscu.** Nagłówki sekcji, wymagalność sekcji i składnia linii (np. `- Czyta:`) są zdefiniowane wyłącznie w szablonach w `formaty/`. Kod czyta je z szablonów przez `decodagents/formats.py` - nie wpisuje nazw sekcji w logikę. Zmiana formatu to edycja szablonu, a kod, prompty i kontrola formy idą za nim.
9. **Brak JSON w przepływie i w wynikach.** Artefakty pośrednie zapisujemy jako Markdown (do podglądu dla człowieka). Stan między etapami żyje w stanie grafu.
10. **Rdzeń nie zna żadnego języka, frameworka ani systemu.**
    - Wiedza o technologii jest wyłącznie w module tej technologii - np. **tylko `technologies/python.py` importuje `ast`**. Każda metoda technologii mieści się w ok. 40 liniach prostego kodu; jeśli się nie da, ta wiedza należy do agenta.
    - Wiedza o frameworkach (cykl życia, punkty rozszerzenia, pliki frameworka, rozpoznanie) i o systemach (OMNI, CRM itp.) jest wyłącznie w plikach bazy wiedzy. Kod rozpoznaje je po nagłówkach tych plików.
    - Technologie są zarejestrowane w zwykłym słowniku nazwa → klasa w `technologies/__init__.py`. Bez dekoratorów rejestrujących i automatycznego wykrywania. Dodanie technologii = nowy plik, jedna linia w słowniku, plik wiedzy i projekt przykładowy dla testu kontraktu.
11. **Warstwa zespołu jest poza rdzeniem.** Kod i prompty bazowe nie zawierają wiedzy o systemach zespołu ani uwag zespołu. Uwagi z `zespol/uwagi/wszyscy.md` i `zespol/uwagi/<agent>.md` kod dokleja do promptu systemowego w znaczniku `<uwagi_zespolu>`. Prompt dla przyszłego modelu (`zespol/prompt_kilocode.md`) kod tylko kopiuje do wyników (z podstawieniem prostych znaczników) - nie generuje go.
12. **Prompty:** `prompts/<agent>/system.md` (stałe instrukcje) + `user.md` (szablon Jinja2, `StrictUndefined`). Dane wejściowe zawsze w `user`, opakowane w znaczniki - ochrona przed prompt injection z analizowanego kodu.
13. **Stan grafu:** `TypedDict`, chudy (ścieżki, metadane, krótkie teksty). Zależności (config, modele, prompty, wiedza, formaty, zapis wyników, log) są w `RunContext`, wstrzykiwanym przez `Runtime[RunContext]`.
14. **Wyniki w `decodagents_notes/`** w katalogu głównym analizowanego projektu albo w katalogu z opcji `--wyniki`. Ponieważ piszemy w cudzym miejscu:
    - skaner zawsze pomija `decodagents_notes/`,
    - czyszczenie przy starcie tylko wtedy, gdy katalog zawiera plik-znacznik `.decodagents_output`; katalog bez znacznika → czytelny błąd, niczego nie kasujemy,
    - narzędzie nie zmienia niczego poza katalogiem wyników (także `.gitignore` projektu),
    - brak prawa zapisu → czytelny błąd na samym początku, przed wywołaniami modeli.
15. **Sekrety:** pliki pasujące do `scan.secret_files` trafiają do modelu wyłącznie jako metadane, nigdy jako treść. Wartości pasujące do `scan.secret_values` (hasła, tokeny w kodzie i plikach konfiguracyjnych) są maskowane (`***`) przed wysłaniem do modelu.
16. **Czego nie da się ustalić z kodu albo z bazy wiedzy, tego nie piszemy.** Dotyczy promptów, szablonów i recenzenta. Fakt z bazy wiedzy w notatce ma oznaczone źródło, np. `(źródło: baza wiedzy, OMNI)`. Zmyślona treść jest gorsza niż brak treści.

### Podłoga = „nie jest częścią interfejsu tego modułu”

17. **Funkcje, klasy i stałe używane tylko wewnątrz modułu** mają nazwę zaczynającą się od `_`. Bez podłogi zostaje tylko to, co wołają inne moduły (i testy). Gdy funkcja z podłogą okazuje się potrzebna w innym module, przemianuj ją - to świadoma zmiana interfejsu.
18. **Moduły własnego projektu importujemy w całości, z aliasem z podłogą**, i wołamy przez nazwę modułu:
    ```python
    import decodagents.files as _files

    tekst = _files.read_text_safe(path)
    ```
    - Nie importujemy pojedynczych nazw z modułów projektu.
    - Adnotacje typów też przez alias: `def f(project_map: _model.ProjectMap)`.
    - Biblioteka standardowa i biblioteki zewnętrzne importujemy normalnie.

## Styl kodu

1. **Oddzielaj logikę od wyświetlania.** Funkcje liczące zwracają wartości i niczego nie wypisują. `print` jest wyłącznie w funkcjach wyświetlających i w `main.py`.
2. **`main()` jako spis treści.** Wywołuje kolejne kroki po kolei i nie zawiera szczegółów. `main()` mają tylko moduły uruchamiane jako program (`main.py`, `tests/probe_llm.py`).
3. **Plik podzielony na sekcje** z komentarzami-nagłówkami, np. `# --- Odczyt ---`, `# --- Logika ---`, `# --- Wyświetlanie ---`, w kolejności od elementów podstawowych do najwyższego poziomu.
4. **Wynik przed `return` przypisuj do zmiennej o opisowej nazwie**, zamiast zwracać długie wyrażenie lub f-string wprost.
5. **Bez stałych na poziomie modułu, jeśli używa ich tylko jedna funkcja** - taka wartość jest zmienną lokalną tej funkcji.
6. **Docstring modułu** na początku pliku: co moduł robi, **dlaczego istnieje** (jaki problem rozwiązuje) i jaką ma rolę na poziomie warstwy (np. „używany przez agentów”) - bez listy wywołujących i bez opisu testów.
7. **Docstringi funkcji:**
   - **funkcje, klasy i metody publiczne (bez podłogi):** pierwszy akapit - CO robi (jedno-dwa zdania, bez powtarzania nazwy); akapit **`Po co:`** - jaką rolę pełni i jaki problem rozwiązuje; opcjonalnie **`Uwaga:`** - niuans, który może wprowadzić w błąd przyszłego utrzymaniowca,
   - **funkcje z podłogą:** jedno zdanie CO robi; `Uwaga:` tylko gdy naprawdę potrzebna,
   - nie piszemy, gdzie funkcja jest wołana.
8. **Każdy parametr definicji funkcji w osobnej linii** - także gdy parametr jest jeden; po każdym parametrze przecinek (także po ostatnim), nawias zamykający z typem wyniku w osobnej linii. Funkcja bez parametrów zostaje w jednej linii. Dotyczy tylko definicji, nie wywołań.
   ```python
   def invoke_text(
       model: BaseChatModel,
       messages: list[BaseMessage],
       log: Callable[[str], None],
   ) -> str:
   ```

## Testy

1. **pytest, w prostej formie.** Tylko zwykłe funkcje `test_*`, `assert`, `tmp_path`, `@pytest.mark.parametrize` i `monkeypatch` (np. do zmiennych środowiskowych). Bez klas testowych, bez rozbudowanego `conftest.py`, bez bibliotek do mockowania i bez pluginów pytest.
2. **Testy są oddzielone od kodu.** Moduł `decodagents/x.py` ma test w `tests/unit/test_x.py` (agenci: `tests/unit/test_agent_<nazwa>.py`). W modułach nie ma bloków `if __name__ == "__main__":` z testami.
3. **Testy nie wołają prawdziwego modelu i nie potrzebują sieci ani kluczy.** Agentów testujemy na udawanym modelu z `tests/fakes.py`. Prawdziwy model: `tests/probe_llm.py` i ręczne przebiegi `main.py` na robotach testowych.
4. **Testy są krótkie i sprawdzają zachowanie**, nie implementację. Dane testowe tworzymy w `tmp_path` albo bierzemy z `tests/przyklady/`. Roboty testowe spoza repo (`C:\Users\jankiwoj_box\Documents\projects\claude\tests\`) nie są używane w testach jednostkowych - tylko w ręcznych przebiegach.
5. **Każdy krok, który dodaje lub zmienia logikę, dodaje lub zmienia testy** w tym samym kroku. Cały zestaw `python -m pytest tests/unit` przechodzi po każdym kroku.
6. **Test kontraktu technologii** (`tests/unit/test_technology_contract.py`) jest sparametryzowany po słowniku technologii i uruchamia każdą technologię, która ma projekt przykładowy w `tests/przyklady/<technologia>/`.

## Nie proponuj bez wyraźnej prośby

- Rezygnacji z LangGraph na rzecz własnego pipeline'u.
- Structured output, schematów JSON odpowiedzi, plików JSON w przepływie albo w wynikach.
- Pydantic i bibliotek do walidacji danych.
- `pathlib`.
- Wielu plików konfiguracyjnych, plików `.env`, `python-dotenv`.
- Natywnych SDK dostawców modeli (`anthropic`, `langchain-anthropic` itp.).
- `.venv` z kropką, `src/` layoutu, `pyproject.toml`, instalowania pakietu (`pip install -e .`).
- Podgrafów, pętli ReAct i tool callingu agentów.
- Wektorowej bazy danych ani embeddingów dla bazy wiedzy.
- Analizowania plików frameworka w każdym robocie - framework jest opisany raz w bazie wiedzy.
- Generowania przez model plików, które składa kod (index, agregaty, szkielety przebiegów z przejściami), ani promptu zespołu dla przyszłego modelu.
- Wyznaczania transakcji w robocie bez frameworka.
- Implementacji UiPath i NICE - zostają pustymi klasami z opisem kontraktu; implementacje dopiszą osoby z tych zespołów według `technologies/README.md`.
- Instalowania bibliotek „na zapas”.
