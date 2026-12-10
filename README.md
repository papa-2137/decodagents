# decodagents

Zespół agentów (LangGraph), który na podstawie kodu robota RPA tworzy zestaw notatek w Markdown. Przyszły model
(np. w kilocode) odpowiada na pytania o robota **na podstawie samych notatek, bez dostępu do kodu**. Dziś
program czyta roboty w Pythonie (także na frameworku roboforge); UiPath i NICE dopisuje się jedną klasą według
przepisu w `decodagents/technologies/README.md`.

Program niczego nie zmienia w robocie: wszystko zapisuje w katalogu `decodagents_notes/` obok kodu robota.
Wartości haseł i kluczy są maskowane przed wysłaniem do modelu, a pliki z certyfikatami i kluczami (`*.pfx`,
`*.pem`, `.env*` itd.) model widzi tylko jako nazwę i rozmiar.

## Instalacja

Wymagany Python 3.14 (sprawdzony) i PowerShell. W katalogu głównym repozytorium:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Dostęp do modelu

Klucz i adres serwera modeli program czyta ze zmiennych środowiskowych (w `config.yaml` są tylko ich nazwy,
nigdy wartości). Domyślne nazwy to `LLM_API_KEY` i `LLM_BASE_URL`; serwer musi mówić protokołem zgodnym z OpenAI.
Dla bieżącego okna PowerShell:

```powershell
$env:LLM_API_KEY = "..."
$env:LLM_BASE_URL = "https://adres-serwera/v1"
```

W `config.yaml` pod liniami `model`, `api_key_env` i `base_url_env` profili są zakomentowane wartości drugiego serwera modeli: zmiana serwera polega na zakomentowaniu jednej linii i odkomentowaniu drugiej. Instalację na nowym komputerze krok po kroku opisuje `dev_log/wdrozenie_v2.md`.

Najpierw sprawdź, czy model odpowiada i trzyma formę Markdown (to pierwsza rzecz po instalacji na nowym komputerze):

```powershell
python -m tests.probe_llm --profile small
python -m tests.probe_llm --profile medium
```

Na końcu każdego sprawdzenia jest wynik OK albo BŁĄD z podpowiedzią.

## Uruchomienie

```powershell
python main.py C:\sciezka\do\robota
```

Jedyny argument to katalog robota (ścieżkę ze spacjami ujmij w cudzysłów). Wszystkie ustawienia są w `config.yaml`.
Na ekranie widać etapy (`scan`, `planner`, `flows`, `index`) i linie postępu notatek plików, a na końcu krótkie podsumowanie:
technologia i liczba plików, framework, zużycie modeli (wywołania, tokeny, czas) i miejsce wyników.
Pełny log jest w `notatki/_robocze/run_log.txt`. Awaria jednego pliku nie przerywa przebiegu: powód trafia do logu
i do sekcji `Pokrycie` w `index.md`.

Każde uruchomienie czyści i tworzy `decodagents_notes/` od nowa, ale tylko wtedy, gdy ma on znacznik programu
(`notatki/.decodagents_output`); obcy katalog o tej nazwie program zostawia i zgłasza błąd.

Orientacyjny koszt: robot z kilkoma modułami (robot 03, profil `medium`) to ok. 30 wywołań modelu, ok. 3 minuty,
ok. 290 tys. tokenów wejścia i 85 tys. wyjścia.

## Co powstaje

```
<robot>/decodagents_notes/
├─ index.md              start: o projekcie, kolejność czytania, spis notatek, drzewo plików, pokrycie
├─ starting_prompt.md    instrukcja dla modelu, który będzie odpowiadał z notatek
└─ notatki/
   ├─ pliki/             notatka każdego pliku robota (ścieżka robota + .md)
   ├─ przebieg*.md       przebieg uruchomienia (przebieg_frameworku.md i przebieg_transakcji.md albo przebieg.md)
   ├─ pytania_kontrolne.md   pytania z kodu z miejscem odpowiedzi: do sprawdzenia, czy notatki wystarczają
   ├─ braki_wiedzy.md    czego agenci nie znaleźli w bazie wiedzy
   ├─ uwagi_recenzji.md  co recenzent wytknął notatkom
   └─ _robocze/          plan.md i run_log.txt (diagnostyka)
```

## Jak użyć wyników w kilocode

1. Otwórz w kilocode **tylko** katalog `decodagents_notes` robota (nie sam kod robota).
2. Jako pierwszą wiadomość wklej treść `starting_prompt.md`.
3. Zadawaj pytania o robota. Model ma odpowiadać z notatek, podawać źródło (`plik`:linia) i mówić wprost,
   czego w notatkach nie ma. Dobry sprawdzian to pytania z `notatki/pytania_kontrolne.md`: odpowiedź powinna
   wskazywać miejsce podane przy pytaniu.

## Baza wiedzy zespołu

Katalog `wiedza/` to opis frameworków, systemów i technologii, które modele znają tylko z tego, co tu zapiszecie.
Forma plików jest dowolna (zwykły tekst lub Markdown), program ich nie parsuje.

- `wiedza/index.md` dostaje **każdy** agent: spis plików (po jednym zdaniu, czego dotyczy plik) i zasady ogólne
  zespołu (np. „Nie traktuj dostępu do GIT-a jako wymaganego dostępu”). Nowy plik wiedzy wpisz do spisu.
- Reszta plików (`frameworki/`, `systemy/`, `technologie/`) trafia tylko do notatek robotów, których dotyczy;
  wskazuje je planner na podstawie spisu.
- Pusty plik oznacza „jeszcze nie spisane”. Gdy notatka potrzebowała takiej wiedzy, trafia do `braki_wiedzy.md`
  i wiadomo, co uzupełnić. Po uzupełnieniu wystarczy uruchomić program ponownie.
- Katalog wiedzy można trzymać poza repozytorium: ścieżkę ustawia `paths.wiedza` w `config.yaml`.

## Ustawienia (`config.yaml`)

| Klucz | Co ustawia |
|---|---|
| `llm.profiles` | profile modeli (`small`, `medium`): model, nazwy zmiennych z kluczem i adresem, limit wyjścia |
| `llm.agents` | który agent używa którego profilu (planner, analyst, editor, reviewer, flow_writer, examiner) |
| `llm.max_concurrency` | ile wywołań modelu naraz |
| `llm.form_fix_attempts` | ile razy model może poprawiać błędy formy odpowiedzi |
| `paths.wiedza` | katalog bazy wiedzy |
| `technologies` | włączone technologie; kolejność to kolejność rozpoznawania robota |
| `scan` | pomijane pliki, role plików, pliki-sekrety i wzorce wartości sekretów |
| `analysis` | `chunk_lines` (dłuższe pliki są opisywane po kawałkach), `max_file_size_kb` (większych plików nie wysyłamy) |

Profil `small` ma limit wyjścia 16 000 tokenów: duże pliki mogą się na nim uciąć (błąd trafia do `Pokrycie`
w `index.md`). Do analizy plików używaj `medium`; `small` wystarcza egzaminatorowi i przy oszczędzaniu tokenów
na próbach.

## Testy

```powershell
python -m pytest tests/unit
```

Testy nie łączą się z siecią (model jest udawany) i trwają kilkanaście sekund. Rozmiar kodu mierzy
`python -m tests.logic_lines`.

## Rozwój i dokumentacja

- `general_coding_standards.md` - ogólne standardy kodowania zespołu (zasady logiczne, kod obiektowy, styl, docstringi, testy); wspólne dla wszystkich projektów.
- `AGENTS.md` - zasady pracy w tym repozytorium (struktura, sposób pracy, architektura, budżety rozmiaru).
- `formaty/README.md` - szablony wyników: co wolno zmienić w szablonie bez zmiany kodu.
- `decodagents/technologies/README.md` - jak dopisać technologię (UiPath, NICE); kroki i szkielety metod są też w docstringach `uipath.py` i `nice.py`.
- `dev_log/` - plan, kroki i raporty wykonania (`plan.md`, `plan_kroki.md`, `raport_wykonania.md`).
