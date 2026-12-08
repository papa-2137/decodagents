# decodagents - plan

> Wymagania, ustalenia i docelowy kształt narzędzia. Kroki: `dev_log/plan_kroki.md`. Zasady pracy i kodu: `AGENTS.md`. Postęp: `dev_log/raport_wykonania.md`. Plan zmieniamy tylko po decyzji użytkownika.

## 0. Skąd ten projekt

Po doc-agents (dokument `final.md`) i dev-agents (przewodnik HTML) zrobiliśmy z zespołem test: do IDE z wtyczką kilocode, podłączoną do naszych modeli, załadowaliśmy **same notatki analityków i `final.md`, bez kodu robota**, a do tego ręcznie napisany `index.md` z opisem notatek. Model bezbłędnie odpowiadał na pytania o robota.

Wnioski:

1. Pisarz, redaktor i recenzent w doc-agents i dev-agents **nie czytali kodu robota**. Dostawali notatki, mapę skanera, podsumowanie plannera i bazę wiedzy. Dokument nie zawierał więc żadnej informacji, której nie było w notatkach i mapie - pisarz wykonywał pracę (zbieranie, porządkowanie, streszczanie), a nie dostarczał wiedzy.
2. Tę pracę przyszły model może wykonać w chwili pytania. **Produktem są notatki**, a dokument jest jednym z możliwych widoków na nie - powstaje na żądanie albo w osobnym projekcie (np. do audytu), poza zakresem decodagents.
3. Prawdziwa luka bez dokumentu to **agregacja w chwili pytania**: pytania przekrojowe (skąd pochodzą dane, co się dzieje po kolei, gdzie robot się wywraca) wymagają zebrania wielu notatek. Lukę zapełniamy tanio: agregatami liczonymi kodem i jedną krótką syntezą (sekcja 3, poziomy 0-2).
4. Najbardziej kruchy kod poprzedników (renderer HTML, układ diagramu, placeholdery przewodnika, pętla recenzji dokumentu) znika z zakresu.
5. Testy ręczne w dev-agents zajmowały 43% linii pakietu (6 416 z 14 765). Przechodzimy na pytest z testami w osobnym katalogu.

## 1. Wymagania produktu

| # | Wymaganie |
|---|---|
| W1 | Na podstawie kodu robota narzędzie tworzy notatkę Markdown dla każdego pliku procesu (kod, konfiguracja, skrypty uruchamiające) w jednym, stałym formacie dla wszystkich technologii. |
| W2 | Powstaje `index.md` - mapa dla przyszłego modelu: o projekcie, drzewo plików z rolami, punkty wejścia, framework, kolejność czytania, spis notatek z celem każdej, spis plików wyniku, pokrycie (czego brakuje), data wygenerowania. |
| W3 | Powstają agregaty liczone kodem z notatek: `dane.md`, `bledy.md`, `ustawienia.md`, `slowniczek.md`. |
| W4 | Dla robota z frameworkiem powstają osobno `przebieg_frameworku.md` (życie jednego uruchomienia) i `przebieg_transakcji.md` (droga jednej transakcji), każdy z danymi do diagramu: sekcja `Przejścia` - graf jako lista krawędzi `- <z> -> <do> - <rodzaj> - <warunek>` (węzły: numery etapów albo kroków oraz `start` i `koniec`; rodzaj: zwykłe, warunek, wyjątek, ponowienie, pętla; rozgałęzienia i złączenia jako kilka krawędzi z jednego albo do jednego węzła). Samych diagramów (np. Mermaid) nie generujemy - z listy krawędzi kod albo inne narzędzie zrobi później dowolny diagram (decyzja użytkownika w kroku 45). Dla robota bez frameworka powstaje jeden `przebieg.md`, bez wyznaczania transakcji. |
| W5 | Powstaje `przeglad.md` - krótka synteza (co robot robi, przepływ od początku do końca, najważniejsze ryzyka) z odsyłaczami do notatek. Czy zostaje na stałe, rozstrzyga test zestawów w kroku 51. |
| W6 | Powstaje `pytania_kontrolne.md` - pytania do zadania przyszłemu modelowi, wygenerowane **z kodu, nie z notatek**, każde z podpowiedzią dla człowieka, gdzie w kodzie jest odpowiedź (plik:linia). Człowiek sprawdza odpowiedzi kilocode i ocenia, czy wiedza w notatkach wystarcza. |
| W7 | Prompt zespołu dla przyszłego modelu jest utrzymywany przez zespół w warstwie zespołu i kopiowany do wyników. Mówi modelowi, że opisuje robota i odpowiada na pytania wyłącznie na podstawie notatek i mapy, cytuje plik i linię z notatek, a czego w nich nie ma - tego nie wie. |
| W8 | Notatki są kompletne i mają założoną formę: formę sprawdza kod (szablon z `formaty/`), kompletność merytoryczną sprawdza agent-recenzent z poprawką analityka. |
| W9 | Nowa technologia (UiPath, NICE) to nowy moduł technologii według kontraktu, bez zmian w grafie, agentach, formatach i agregatach. Test kontraktu sprawdza nowy moduł automatycznie. |
| W10 | Zespół rozszerza bazę wiedzy własnymi plikami Markdown o systemach (OMNI, CRM: logowanie, dostępy) i frameworkach. Wiedza trafia do analizy plików, które jej dotyczą, a do notatek trafiają tylko aspekty, których robot dotyka, z oznaczeniem źródła. |
| W11 | Zespół zmienia zachowanie agentów wyłącznie przez pliki uwag (np. „Nie traktuj dostępu do GIT-a jako wymaganego dostępu”), bez zmian w kodzie i w promptach bazowych. |
| W12 | Pliki frameworka nie są analizowane w każdym robocie - framework jest opisany raz w bazie wiedzy, a notatki procesu wskazują, w który punkt frameworka się wpinają. |
| W13 | Każde uruchomienie zostawia ślad: log przebiegu, zużycie tokenów i czas per agent; awaria jednego pliku nie przerywa przebiegu. |
| W14 | Działa na Kwadracie i na mieście; przejście to przełączenie linii w `config.yaml`. |

## 2. Ustalenia (rozmowa z 2026-12-03)

| # | Ustalenie |
|---|---|
| U1 | Produkt = notatki + mapa + agregaty + przebiegi + pytania + prompt zespołu. Dokument końcowy poza zakresem. |
| U2 | **Wszystko w Markdown.** Model pisze Markdown według szablonu z `formaty/`, kod sprawdza formę i przy błędzie prosi o poprawkę (wariant B). Brak structured output, schematów JSON odpowiedzi i plików JSON w przepływie i w wynikach. |
| U3 | **Jedno miejsce opisu formatów:** katalog `formaty/` z szablonem każdego pliku. Ten sam szablon czytają prompty (model wie, co pisać), kontrola formy (wymagane sekcje) i agregaty (składnia linii). |
| U4 | Format notatki jest jeden dla wszystkich technologii. |
| U5 | Forma notatek - kod. Kompletność merytoryczna - agent-recenzent, poprawka przez analityka, limit rund w configu. Zgodność funkcji i numerów linii z kodem - kod. |
| U6 | Nieaktualność notatek nie jest problemem - po zmianie robota uruchamiamy program ponownie. Nagłówek indeksu ma datę wygenerowania. |
| U7 | Pytania kontrolne z kodu (część liczona kodem ze skanera i część od agenta czytającego kod), z podpowiedzią plik:linia. |
| U8 | **Warstwa zespołu** w osobnym katalogu, ścieżka w `config.yaml` (może być osobnym repo zespołu): wiedza o systemach i frameworkach, uwagi do agentów, prompt dla kilocode. Rdzeń podmieniamy przy aktualizacji, warstwa zespołu zostaje. |
| U9 | Reguły (np. o GIT-cie) → `zespol/uwagi/`. Wiedza (np. jak loguje się OMNI) → `zespol/wiedza/`. |
| U10 | Framework opisujemy raz w bazie wiedzy (stały format: cykl życia, punkty rozszerzenia z zakresem, transakcja, wyjątki). Plików frameworka nie analizujemy. |
| U11 | Fakty z bazy wiedzy trafiają tylko do notatek i tylko te aspekty, których robot dotyka. Plików wiedzy nie kopiujemy do wyników. |
| U12 | Rozdział przebiegu frameworka i transakcji: technologia znajduje punkty rozszerzenia w kodzie robota (nazwy z pliku wiedzy frameworka), zasięg „przebieg / transakcja / oba” liczy kod z grafu zależności. Nazwy plików: `przebieg_frameworku.md`, `przebieg_transakcji.md`, `przebieg.md` (bez frameworka). |
| U13 | Robot bez frameworka: jeden `przebieg.md`, bez prób wyznaczania transakcji. |
| U14 | Poziomy zapełniania luki: 0 - przeniesienie do wyników tego, co już powstaje (mapa, podsumowanie plannera); 1 - agregaty liczone kodem; 2 - jedno tanie wywołanie modelu (`przeglad.md`). Test trzech zestawów rozstrzyga, czy poziom 2 zostaje. |
| U15 | Testy: pytest w prostej formie, testy w `tests/unit/`, diagnostyka w `tests/probe_llm.py`. |
| U16 | Kod piszemy **od zera**; doc-agents i dev-agents tylko do podglądu. |
| U17 | Tryb pracy mieszany od kroku 1 (zgoda tylko w krokach `[zgoda]`). |
| U18 | Docstringi lżejsze: pełny format (CO, `Po co:`, `Uwaga:`) tylko w publicznych funkcjach; funkcje z podłogą - jedno zdanie. |
| U19 | Struktury danych w pamięci jako `@dataclass` (biblioteka standardowa) - bez Pydantic, bo bez structured output nie jest potrzebny. *(propozycja architekta, do potwierdzenia w kroku 21)* |

## 3. Wynik działania

Katalog `decodagents_notes/` w katalogu głównym robota (albo katalog z `--wyniki`). Zestaw ma być samowystarczalny: zespół otwiera w IDE sam ten katalog, bez kodu robota.

```
decodagents_notes/
  .decodagents_output          znacznik: katalog jest nasz (reguła 14)
  AGENTS.md                    prompt zespołu (kopia zespol/prompt_kilocode.md; nazwa z configu)
  index.md                     mapa - od niej przyszły model zaczyna        [poziom 0, kod]
  przeglad.md                  krótka synteza                               [poziom 2, model]
  przebieg_frameworku.md       życie jednego uruchomienia                   [szkielet: kod, opis: model]
  przebieg_transakcji.md       droga jednej transakcji                      [szkielet: kod, opis: model]
  przebieg.md                  zamiast dwóch powyższych, gdy brak frameworka
  dane.md                      zasób → kto zapisuje, kto czyta (plik:linia) [poziom 1, kod]
  bledy.md                     miejsca awarii i reakcje                     [poziom 1, kod]
  ustawienia.md                ustawienia i moduły, które z nich korzystają [poziom 1, kod]
  slowniczek.md                terminy scalone z notatek                    [poziom 1, kod]
  pytania_kontrolne.md         pytania do sprawdzenia wiedzy (z kodu)
  notatki/                     jedna notatka na plik, ścieżka jak w projekcie
    przetwarzanie.py.md
    common/omni_page.py.md
  _robocze/                    do podglądu i diagnozy; index mówi, że przyszły model go pomija
    mapa.md  plan.md  recenzje/  run_log.txt  zuzycie.md
```

## 4. Przebieg programu

```
scan ─► planner ─► analyst (Send: jeden na plik; długie pliki po kawałkach)
                      │  forma: kod (szablon) + zgodność z kodem: kod (funkcje, linie)
                      ▼
                   reviewer (kompletność, Send: jeden na notatkę) ─► analyst_fix (gdy są uwagi; limit rund)
                      ▼
                   aggregate (kod: dane, bledy, ustawienia, slowniczek, zasięgi)
                      ▼
                   flow_writer (przebieg_frameworku + przebieg_transakcji albo przebieg)
                      ▼
                   overview_writer (przeglad.md)
                      ▼
                   examiner (pytania kontrolne: część z kodu + agent czytający kod)
                      ▼
                   finalize (kod: index.md, prompt zespołu, zuzycie.md) ─► END
```

- `scan` - bez modelu: pliki, role, technologia, frameworki i systemy rozpoznane z nagłówków bazy wiedzy, pliki frameworka do pominięcia, jednostki z zakresami linii, odwołania, punkty wejścia, punkty frameworka, graf zależności i zasięgi.
- `planner` - jedno wywołanie: podsumowanie projektu, wskazówka dla każdego pliku, pliki wiedzy wybrane uzupełniająco do tych, które dopasował kod.
- Tryb `--od-notatek` zaczyna od istniejących notatek (pomija analizę i recenzję) - do taniego dopracowywania etapów po notatkach.
- Tryb `--tylko-skan` kończy po skanerze i zapisuje `_robocze/mapa.md`.

## 5. Struktura repozytorium (docelowa)

```
decodagents/                     repo
  AGENTS.md  README.md  config.yaml  main.py  requirements.txt  .gitignore
  decodagents/
    config.py        wczytanie i sprawdzenie configu
    model.py         struktury danych w pamięci (@dataclass) - jedno miejsce
    formats.py       szablony z formaty/: sekcje, wymagalność, kontrola formy, wyciąganie wpisów, scalanie sekcji
    files.py         bezpieczny odczyt obcych plików, numerowanie linii, maskowanie sekretów
    knowledge.py     baza wiedzy rdzenia i zespołu: nagłówki, spis, dopasowania
    prompts.py       prompty Jinja2 + uwagi zespołu
    llm.py           fabryka modeli, invoke_text
    generate.py      wspólne wywołanie: model → kontrola formy → poprawka
    output.py        katalog wyników, znacznik, zapis plików
    progress.py      linie postępu, run_log.txt, zużycie tokenów
    scanner.py       mapa projektu (bez modelu)
    dependencies.py  graf zależności, kolejność czytania, zasięgi
    chunks.py        podział długich plików i scalanie notatek kawałków
    aggregates.py    dane, bledy, ustawienia, slowniczek
    flows.py         szkielety przebiegów i przejścia między etapami frameworka (kod)
    index.py         index.md
    state.py  context.py  graph.py
    agents/
      planner.py  analyst.py  reviewer.py  flow_writer.py  overview_writer.py  examiner.py
    technologies/
      __init__.py (słownik technologii)  base.py  python.py  uipath.py  nice.py  README.md
  formaty/
    README.md  notatka.md  plan.md  recenzja.md  index.md  dane.md  bledy.md  ustawienia.md
    slowniczek.md  przebieg_frameworku.md  przebieg_transakcji.md  przebieg.md  przeglad.md
    pytania_kontrolne.md  wiedza.md  wiedza_frameworku.md
  prompts/
    planner/  analyst/  reviewer/  flow_writer/  overview_writer/  examiner/   (system.md + user.md)
  wiedza/
    python.md
  zespol/                        przykładowa warstwa zespołu (na mieście: ścieżka z configu)
    README.md  prompt_kilocode.md
    uwagi/wszyscy.md
    wiedza/frameworki/roboforge.md
    wiedza/systemy/omni.md  crm.md   (fikcyjne przykłady na Kwadracie)
  tests/
    __init__.py  fakes.py  probe_llm.py
    unit/test_*.py
    przyklady/python/...  przyklady/notatki/...
  dev_log/
```

## 6. Formaty (szkic - szczegóły powstają w `formaty/` w krokach 11 i 14)

### 6.1 Notatka (`formaty/notatka.md`)

Nagłówek pisze kod, sekcje pisze model. Szablon zawiera pod każdą sekcją komentarz `<!-- ... -->` z instrukcją i znacznikiem `wymagane` albo `opcjonalne`.

```markdown
# Notatka: common/omni_page.py

Plik: `common/omni_page.py`
Zakres: transakcja
Punkty frameworka: brak
Wygenerowano: 2026-12-03

## Cel
## Rola w przepływie
## Funkcje
- `OmniPage.login` (12-48) - loguje się do OMNI kontem technicznym
## Czynności
1. **Zaloguj do OMNI** (`OmniPage.login`:15)
   Otwiera stronę logowania i wpisuje dane konta technicznego.
   - Czyta: `OMNI_USER` (zmienna środowiskowa)
   - Zapisuje: brak
   - System: OMNI
   - Pewność: z kodu
## Ustawienia
- `OMNI_URL` (stała w kodzie, linia 8) - adres OMNI
## Błędy i wyjątki
- `OmniPage.login`:40 - brak elementu formularza - ponowienie 3 razy, potem wyjątek - rodzaj: techniczny
## Systemy i dostępy
- OMNI - logowanie przez formularz WWW - wymagane: rola OMNI_RPA_READ (źródło: baza wiedzy, OMNI)
## Wymagania środowiska
## Terminy
## Uwagi utrzymaniowe
## Niepewne
```

Składnia linii czytanych przez kod (`- Czyta:`, `- Zapisuje:`, `- System:`, ustawienia, błędy, terminy) jest zdefiniowana w szablonie i zatwierdzana w kroku 11. Agregaty opierają się wyłącznie na tych liniach.

### 6.2 Pozostałe formaty

| Szablon | Kto pisze | Uwagi |
|---|---|---|
| `plan.md` | planner | podsumowanie projektu, wskazówka per plik, dodatkowe pliki wiedzy |
| `recenzja.md` | reviewer | lista uwag `- [sekcja] opis` albo `Brak uwag.` |
| `index.md` | kod | sekcje z W2 |
| `dane.md`, `bledy.md`, `ustawienia.md`, `slowniczek.md` | kod | tabele z odsyłaczami do notatek |
| `przebieg_frameworku.md` | kod (szkielet, przejścia) + flow_writer (opisy etapów) | etapy z cyklu życia, kod podpięty w każdym etapie, systemy, zasady ponawiania |
| `przebieg_transakcji.md` | kod (szkielet) + flow_writer (kroki, przejścia) | struktura transakcji, kroki, decyzje, błąd biznesowy a techniczny, stany końcowe |
| `przebieg.md` | kod (szkielet) + flow_writer | robot bez frameworka |
| `przeglad.md` | overview_writer | z odsyłaczami do notatek; przy sprzeczności wygrywa notatka |
| `pytania_kontrolne.md` | kod + examiner | grupy: przebieg, transakcja, dane, błędy, ustawienia, systemy, pliki; przy każdym pytaniu „Gdzie w kodzie: plik:linia” |
| `wiedza.md` | zespół | nagłówek: `Rodzaj:` (technologia / framework / system), `Kiedy użyć:`, `Rozpoznanie:` (wzorce szukane w kodzie), dla frameworka `Pliki frameworka:` (wzorce ścieżek do pominięcia) |
| `wiedza_frameworku.md` | zespół | sekcje: `Cykl życia`, `Punkty rozszerzenia` (tabela: metoda lub workflow, zakres: przebieg / transakcja / błąd, rola), `Transakcja`, `Wyjątki` |

## 7. Warstwa zespołu

```
zespol/
  README.md               jak dopisać wiedzę i uwagi (dla zespołu)
  prompt_kilocode.md      prompt dla przyszłego modelu; znaczniki: {nazwa_robota}, {data}
  uwagi/
    wszyscy.md            uwagi dla wszystkich agentów, np. „Nie traktuj dostępu do GIT-a jako wymaganego dostępu.”
    analyst.md            uwagi tylko dla analityka (opcjonalne; nazwa = nazwa agenta)
  wiedza/
    frameworki/roboforge.md
    systemy/omni.md  crm.md
```

- Ścieżka w `config.yaml` (`team.dir`), z linią miejską pod spodem.
- Baza wiedzy = `wiedza/` z rdzenia + `zespol/wiedza/`. Plik zespołu o tej samej nazwie co plik rdzenia zastępuje go.
- Wybór wiedzy: (1) kod - wzorce z `Rozpoznanie:` znalezione w pliku dołączają plik wiedzy do analizy **tylko tego pliku**; (2) planner - uzupełniająco, według `Kiedy użyć:`.
- Pliki wiedzy frameworka służą też skanerowi (punkty rozszerzenia, pliki do pominięcia) i flow_writerowi (cykl życia).

## 8. Technologie - kontrakt (`technologies/base.py`)

| Metoda | Wymagana | Co zwraca |
|---|---|---|
| `name` | tak | nazwa technologii (= klucz w słowniku i nazwa pliku wiedzy) |
| `detect(root, files)` | tak | czy projekt jest w tej technologii |
| `is_source(path)` | tak | czy plik jest kodem źródłowym |
| `find_entrypoints(root, files)` | tak | punkty wejścia |
| `units(root, path)` | nie | jednostki (funkcje, metody, workflow) z zakresami linii |
| `references(root, path)` | nie | pliki projektu i pakiety, do których plik się odwołuje |
| `find_hooks(root, files, hook_names)` | nie | gdzie w kodzie robota są zaimplementowane punkty rozszerzenia frameworka (nazwy z pliku wiedzy) |
| `prepare_code(root, path, text)` | nie | kod w postaci dla modelu; domyślnie numerowane linie, UiPath np. skompresowany XAML |

Każda metoda do ok. 40 linii prostego kodu. Przepis dodania technologii: `decodagents/technologies/README.md` (krok 52).

## 9. Testowanie

- `python -m pytest tests/unit` - cały zestaw, bez sieci, w kilka sekund, po każdym kroku.
- `python -m tests.probe_llm --profile small` - diagnostyka modelu (Kwadrat i miasto).
- Ręczne przebiegi `python main.py --project <robot>` na robotach testowych w kamieniach milowych.
- Ocena wiedzy: pytania kontrolne zadawane kilocode przez człowieka (krok 51 i faza I).

Roboty testowe (poza repo, `C:\Users\jankiwoj_box\Documents\projects\claude\tests\`):

| Robot | Co sprawdza | Wyniki |
|---|---|---|
| **01** `01_rpa_challange_roboforge` | roboforge, transakcje, sekret `certs/client.pfx` | tylko do odczytu → `--wyniki ...\tests\wyniki\01` |
| **02** `02_robot_bez_frameworku` | brak frameworka, `run.bat`, funkcja na ~370 linii | w katalogu robota |
| **03** `03_robot_transakcje` (krok 18) | roboforge, OMNI i CRM (atrapy), błędy biznesowe i techniczne, wiele modułów | w katalogu robota |

## 10. Szkic `config.yaml`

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
    medium:
      provider: openai_compatible
      model: claude-sonnet-5-5
      # model: azure/genai4all/gpt-5-no-filter
      api_key_env: LLM_API_KEY
      # api_key_env: BAZOOKA_KEY
      base_url_env: LLM_BASE_URL
      # base_url_env: BAZOOKA_URL
      params: { max_tokens: 16000 }
  agents:
    planner: medium
    analyst: medium
    reviewer: medium
    flow_writer: medium
    overview_writer: small
    examiner: small
  max_concurrency: 4
  form_fix_attempts: 2

paths:
  prompts: prompts
  formats: formaty
  knowledge: wiedza

team:
  dir: zespol
  # dir: \\serwer\rpa\decodagents_zespol
  prompt_file: prompt_kilocode.md
  prompt_output_name: AGENTS.md

scan:
  ignore: [venv, .venv, .git, __pycache__, node_modules, .idea, .vscode, dev_agents_doc]   # katalogi z pyvenv.cfg i katalog wyników pomijane zawsze
  roles:
    config: ["*.yaml", "*.yml", "*.ini", "*.json", "*.toml", "*.cfg"]
    launch: ["*.bat", "*.cmd", "*.ps1"]
    dependency: ["requirements*.txt", "pyproject.toml"]
    doc: ["*.md", "*.txt"]
  secret_files: ["*.pfx", "*.p12", "*.pem", "*.key", "*.crt", ".env*"]
  secret_values: ['(?i)(password|passwd|haslo|token|secret|api_key)\s*[=:]\s*\S+']

analysis:
  chunk_lines: 400
  max_file_size_kb: 2048
  review: true
  review_rounds: 1

questions:
  examiner: true
  per_file: 3

pricing:                      # opcjonalne; koszt w zuzycie.md
  claude-haiku-5-5: { input_per_mtok: 0.0, output_per_mtok: 0.0 }
  claude-sonnet-5-5: { input_per_mtok: 0.0, output_per_mtok: 0.0 }
```

Sekcje dochodzą w krokach, które ich potrzebują. Ceny w `pricing` to zera do uzupełnienia przez użytkownika (cennik dostawcy).

## 11. Otwarte sprawy

| # | Sprawa | Kiedy |
|---|---|---|
| O1 | Wynik testu zespołu z kilocode na samych notatkach z indeksem (bez `final.md`) - może zmienić priorytet poziomu 2. | przed krokiem 49 |
| O2 | Nazwa pliku z promptem w wynikach (`AGENTS.md` czy inna) - sprawdzić, co kilocode wczytuje automatycznie w otwartym katalogu. | krok 44 |
| O3 | ~~Diagram transakcji: model pisze Mermaid~~ - zamknięta w kroku 45 decyzją użytkownika: bez diagramów, model pisze graf transakcji jako listę krawędzi (`- <z> -> <do> - <rodzaj> - <warunek>`, z `start` i `koniec`); kod sprawdza: numery istnieją w Krokach, dokładnie jedno wyjście ze `start`, każdy krok ma wyjście. Rozważone i odrzucone: DOT (potrzebny parser), JSON (reguła 7), BPMN XML (rozwlekły). | krok 47 `[zgoda]` |
| O4 | Agent egzaminator czyta kod ponownie (koszt: jedno wywołanie na plik) - domyślnie włączony, do oceny po kroku 50. | krok 50 |
| O5 | `@dataclass` zamiast Pydantic (U19). | krok 21 |
| O6 | Treść `zespol/wiedza/frameworki/roboforge.md` - inżynier pisze szkic z kodu roboforge, użytkownik zatwierdza. | krok 15 |

## 12. Poza zakresem

- Dokument końcowy (Markdown, HTML, Word) z notatek - osobny projekt.
- Implementacje UiPath i NICE (zostają puste klasy z kontraktem).
- Generowanie przyrostowe tylko dla zmienionych plików.
- Tryb tworzenia szkicu pliku wiedzy frameworka z kodu frameworka (zanotowane jako możliwość).
