# decodagents v2 - plan

> Wymagania, ustalenia i docelowy kształt wersji 2. Kroki: `dev_log/plan_kroki.md`. Zasady: `AGENTS.md`. Postęp: `dev_log/raport_wykonania.md`. Źródło ustaleń: rozmowa z 2026-12-08, zapisana w `C:\Users\jankiwoj_box\Documents\projects\claude\architecture\03_decodagents\ustalenia_v2.md` (numery S, U, R, K, A, B, C w nawiasach odsyłają do niej). Plan nie zostawia spraw otwartych - wszystkie decyzje są poniżej; zmiana planu tylko po decyzji użytkownika. **Odchudzenie z 2026-12-09 (sekcja 13) ma pierwszeństwo przed wcześniejszymi zapisami.**

## 0. Skąd v2

- **Wersja 1.0 działa** (tag `v1.0`, katalog `..\decodagents-v1`). Sprawdzone elementy, których v2 nie może zepsuć: konfiguracja z profilami modeli, dostęp do modelu, równoległa analiza plików, długie pliki po kawałkach, bezpieczny katalog wyników, maskowanie sekretów.
- **Powody przebudowy:** struktura, złożoność (16 węzłów grafu, 6 834 linii pakietu, moduły po kilkaset linii z ręcznymi algorytmami), zależności (`formats.py` importowany przez 18 modułów, `model.py` z 27 klasami przez 29) i styl kodu (gołe funkcje zamiast klas).
- **Diagnoza:** v1 odeszła od tezy projektu - notatki są produktem, a agregację robi przyszły model w chwili pytania. W v1 większość kodu to deterministyczna agregacja i sklejanie, która wymusiła sztywną składnię notatek i mini-język szablonów. **v2 wraca do tezy: model pisze, kod układa pliki i sprawdza nagłówki.**
- **v2 piszemy od nowa** w tym samym repo, na gałęzi `v2`; logikę z v1 przenosimy tylko po przepisaniu na nowe zasady (A1). Cel: **logika pakietu ≤ ok. 2 150 linii** (linie, które coś robią - miara w sekcji 13; v1 tą samą miarą: 3 334), budżety modułów w sekcji 13, testy nie większe niż kod.

## 1. Wymagania

| # | Wymaganie |
|---|---|
| W1 | Jedyny argument programu to ścieżka do robota: `python main.py C:\ścieżka\robota` (U10, B14). |
| W2 | Wynik w `<robot>/decodagents_notes/`: na górze tylko `index.md`, `starting_prompt.md` i `notatki/` (S3). |
| W3 | Notatka Markdown dla każdego pliku robota z rolą kod, konfiguracja albo plik uruchamiający - jeden format dla wszystkich technologii (C1). |
| W4 | Każda notatka przechodzi jedną rundę recenzji (recenzja → poprawka, bez kolejnej recenzji); uwagi recenzenta trafiają do `uwagi_recenzji.md` (U8). |
| W5 | Funkcje i numery linii w notatkach są zgodne z kodem - sprawdza kod (U9). |
| W6 | Długie pliki (powyżej 1000 linii) są analizowane po kawałkach mechanizmem z v1, bez zmian zachowania (A3). |
| W7 | Przebiegi: dla robota z frameworkiem `przebieg_frameworku.md` i `przebieg_transakcji.md`, bez frameworka `przebieg.md` - pisze model (U4). |
| W8 | *Usunięte (odchudzenie O2): bez `przekroje.md` - przekroje liczy przyszły model w chwili pytania.* |
| W9 | `pytania_kontrolne.md` - pytania z kodu (nie z notatek) z miejscem odpowiedzi plik:linia, od egzaminatora (U6). |
| W10 | `index.md` - składa w całości kod; „O projekcie” to podsumowanie z planu (odchudzenie O5). |
| W11 | `braki_wiedzy.md` - czego agenci nie znaleźli w bazie wiedzy, z odsyłaczami (S2a). |
| W12 | `starting_prompt.md` - kopia szablonu `formaty/starting_prompt.md` (S4, U11). |
| W13 | Baza wiedzy w jednym katalogu `wiedza/` o dowolnej strukturze plików; ścieżka w configu; `wiedza/index.md` dostaje każdy agent (S1, S2, S6, S7). |
| W14 | Nowa technologia = klucz w configu + pliki w `wiedza/` + jedna klasa w `technologies/<nazwa>.py` (R1-R4). |
| W15 | Każde uruchomienie zostawia log, sumę tokenów i czas; awaria jednego pliku nie przerywa przebiegu. |
| W16 | Działa z różnymi modelami i adresami modeli; zmiana to zmiana wartości w configu. |

## 2. Ustalenia w skrócie

- Kod w pełni obiektowy: klasy-feature, atrybuty w `__init__`, `run()` jako spis treści, jedna metoda = jedna rzecz; kilka klas wymiany; funkcje tylko w `tools.py` (K1-K5, `AGENTS.md`).
- Model pisze, kod układa i sprawdza nagłówki; wszystko w Markdown; bez JSON (U1-U3).
- Graf 6 węzłów, bez gałęzi warunkowych i pętli (sekcja 4).
- Recenzja: jedna runda na plik (U8). Kontrola linii zostaje (U9).
- Bez agregatów, zasięgów, punktów frameworka, grafu zależności, pytań z mapy, osobnego przeglądu, trybów programu, cennika (U2-U11).
- Framework i pliki wiedzy robota wskazuje planner (z mapy, plików zależności, `wiedza/index.md` i listy plików wiedzy) - jeden plan na robota, nie na plik (odchudzenie O1, sekcja 6.2). Kolejność czytania liczy skaner.
- Uwagi zespołu są w plikach `wiedza/`, ogólne w `wiedza/index.md` (S5, S7).

## 3. Wynik działania

```
<robot>/decodagents_notes/
├─ index.md                         w całości kod (O projekcie = podsumowanie planu) - IndexWriter
├─ starting_prompt.md               kopia formaty/starting_prompt.md             - OutputDir
└─ notatki/
   ├─ .decodagents_output           znacznik: katalog jest nasz                  - OutputDir
   ├─ pliki/                        notatka na plik robota, struktura jak w robocie (np. pliki/src/omni_page.py.md) - FileNote
   ├─ przebieg_frameworku.md        robot z frameworkiem                         - FlowWriter
   ├─ przebieg_transakcji.md        robot z frameworkiem                         - FlowWriter
   ├─ przebieg.md                   robot bez frameworka (zamiast dwóch powyżej) - FlowWriter
   ├─ pytania_kontrolne.md                                                       - Examiner (części) + IndexWriter (składa, sekcja 4.2)
   ├─ braki_wiedzy.md                                                            - NoteReports
   ├─ uwagi_recenzji.md                                                          - NoteReports
   └─ _robocze/   plan.md  run_log.txt                                           - Planner, RunLog
```

## 4. Przebieg programu

```
START → scan → planner → file_note×N → flows → examiner×N → index → END
```

| Węzeł | Feature | Co robi |
|---|---|---|
| `scan` | `ProjectScanner` | bez modelu: pliki (pomija `scan.ignore`, katalogi z `pyvenv.cfg`, `decodagents_notes/`), role, sekrety jako metadane, technologia (nazwa z configu), jednostki z zakresami linii, punkty wejścia, kolejność czytania (punkty wejścia, potem pozostałe pliki z notatką według ścieżki) → `ProjectMap` |
| `planner` | `Planner` | jedno wywołanie: podsumowanie, framework (nazwa i plik wiedzy albo „brak”), pliki wiedzy dla całego robota → `Plan`, `_robocze/plan.md` |
| `file_note` | `FileNote` (×N, `Send`) | analiza (dla pliku > `chunk_lines`: kawałki → redaktor) → recenzja (1×) → poprawka → kontrola linii → zapis `notatki/pliki/<ścieżka>.md` → `NoteResult` |
| `flows` | `FlowWriter` | z frameworkiem: dwa wywołania (przebieg frameworka, przebieg transakcji); bez frameworka: jedno (`przebieg.md`) |
| `examiner` | `Examiner` (×N, `Send`) | 3 pytania z kodu pliku z miejscem plik:linia (kontrola miejsc kodem) |
| `index` | `IndexWriter` (+ `NoteReports`) | bez modelu: `pytania_kontrolne.md` (złożone z części egzaminatorów), `braki_wiedzy.md`, `uwagi_recenzji.md`, `index.md` |

`DecodagentsRun` (wołany z `main.py`): wczytuje config, przygotowuje katalog wyników (`OutputDir`, kopia `starting_prompt.md`), tworzy log, buduje i uruchamia graf (`RunGraph`), wypisuje krótkie podsumowanie (pliki, notatki, problemy, suma tokenów, czas).

### 4.1 Szczegóły `FileNote`

1. `_read_code` - odczyt przez `tools.read_text_safe`, maskowanie sekretów, kod dla modelu przez `Technology.prepare_code`; plik większy niż `analysis.max_file_size_kb` - bez wywołania modelu, `NoteResult` z problemem.
2. `_select_knowledge` - `wiedza/index.md` + pliki wiedzy robota z planu (jedna lista dla wszystkich plików; prompt: opisuj tylko to, czego dotyka ten plik).
3. `_write_note` - plik ≤ `chunk_lines`: jedno wywołanie analityka; dłuższy: kawałki według mechanizmu z v1 (sekcja 9, A3) i redaktor scalający.
4. `_review_note` - recenzent dostaje cały kod, notatkę, kontekst projektu (mapa, plan) i tę samą wiedzę; zwraca uwagi albo „Brak uwag.” (`formaty/recenzja.md`).
5. `_apply_remarks` - przy uwagach: plik bez kawałków - analityk pisze notatkę od nowa z uwagami; plik po kawałkach - redaktor nanosi uwagi bez kodu (jak v1, krok 40a). Bez kolejnej recenzji.
6. `_check_line_references` - `LineReferenceCheck`; problemy idą do poprawki przez `Generation` (limit `form_fix_attempts`); te, które zostały, trafiają do `NoteResult`.
7. `_save_note` - nagłówek notatki od kodu, puste sekcje opcjonalne uzupełnione „Brak.”, zapis.
8. Wyjątek w dowolnym etapie (poza przerwaniem Ctrl+C) - zapis w logu i `NoteResult` z błędem; przebieg idzie dalej.

### 4.2 Pytania kontrolne

Egzaminator na plik zwraca część w formacie `formaty/pytania_kontrolne.md` (sekcja pliku z trzema pytaniami); `IndexWriter` składa części w kolejności czytania (ze skanera) w jeden plik. Kontrola kodem: miejsce odpowiedzi w badanym pliku i w zakresie jego linii (jak v1).

## 5. Struktura repozytorium

```
decodagents/                              repo (gałąź v2)
├─ main.py  config.yaml  requirements.txt  README.md  AGENTS.md  .gitignore
├─ decodagents/
│  ├─ run.py                DecodagentsRun     przebieg programu
│  ├─ graph.py              RunGraph           graf 6 węzłów
│  ├─ state.py              RunState           stan grafu (TypedDict) + reducery list wyników
│  ├─ context.py            RunContext         config, log, wiedza, katalog wyników, klient modeli
│  ├─ config.py             Config             wczytanie i sprawdzenie config.yaml
│  ├─ model.py              SourceFile · ProjectMap · Plan · NoteResult   (klasy wymiany; ProjectMap ma nazwę technologii i kolejność czytania)
│  ├─ tools.py              read_text_safe · number_lines · mask_secrets · safe_join
│  ├─ llm.py                ModelClient        model z profilu, wywołanie → tekst, tokeny
│  ├─ generate.py           Generation         wywołanie → nagłówki (+ kontrole dodatkowe) → poprawka
│  ├─ formats.py            Template           nagłówki i wymagalność z szablonu, wycinanie sekcji
│  ├─ prompts.py            PromptBuilder      system + zasady formy + user (Jinja2)
│  ├─ knowledge.py          KnowledgeBase      wiedza/index.md, lista plików, treść
│  ├─ output.py             OutputDir          znacznik, czyszczenie, zapis, kopia starting_prompt
│  ├─ progress.py           RunLog             linie postępu, run_log.txt, suma tokenów i czasu
│  ├─ scanner.py            ProjectScanner
│  ├─ chunks.py             CodeChunks         podział długiego pliku (v1)
│  ├─ note_check.py         LineReferenceCheck
│  ├─ reports.py            NoteReports        braki_wiedzy.md + uwagi_recenzji.md
│  ├─ agents/
│  │  ├─ planner.py         Planner
│  │  ├─ file_note.py       FileNote           (prompty: analyst, editor, reviewer)
│  │  ├─ flow_writer.py     FlowWriter
│  │  ├─ examiner.py        Examiner
│  │  └─ index_writer.py    IndexWriter        (bez modelu)
│  └─ technologies/
│     ├─ README.md  base.py (Technology · EntryPoint · Unit)  python.py  uipath.py  nice.py
├─ formaty/
│  ├─ README.md  notatka.md  plan.md  recenzja.md
│  ├─ przebieg_frameworku.md  przebieg_transakcji.md  przebieg.md
│  ├─ pytania_kontrolne.md  index.md  starting_prompt.md
├─ prompts/
│  ├─ planner/  analyst/  editor/  reviewer/  flow_writer/
│  ├─ examiner/
│  └─ zasady_formy.md  poprawa_formy.md
├─ wiedza/
│  ├─ index.md
│  ├─ frameworki/   roboforge.md  pythomation_v1.md  rpy.md  reframework.md
│  ├─ systemy/      omni.md  crm_fix.md  crm_mobile.md
│  └─ technologie/  python.md
├─ tests/
│  ├─ __init__.py  fakes.py  probe_llm.py  logic_lines.py (pomiar logiki, sekcja 13)
│  ├─ unit/__init__.py  test_<moduł>.py
│  └─ przyklady/  python/  notatki/
├─ docs/                    dokumentacja HTML (krok 36)
└─ dev_log/  plan.md  plan_kroki.md  raport_wykonania.md  wiadomosc_startowa.md  v1/
```

## 6. Formaty

Szablony to zwykły Markdown: nagłówki `##` sekcji, pod każdym komentarz `<!-- wymagane: instrukcja -->` albo `<!-- opcjonalne: instrukcja -->` (dla notatki: `<!-- wymagane dla: kod -->` przy sekcjach wymaganych tylko dla kodu). `Template` czyta nagłówki, kolejność i wymagalność; ten sam szablon trafia do promptu.

### 6.1 Notatka (`formaty/notatka.md`)

Nagłówek pisze kod:

```markdown
# Notatka: src/omni_page.py

Plik: `src/omni_page.py`
Rola: kod
Wygenerowano: 2026-12-08
```

Sekcje (model): **Cel** (wymagane) · **Rola w przepływie** (wymagane) · **Funkcje** (wymagane dla kodu) · **Czynności** (wymagane dla kodu) · Dane · Ustawienia · Błędy i wyjątki · Systemy i dostępy · Wymagania środowiska · Terminy · **Braki wiedzy** (wymagane; „Brak.” gdy niczego nie brakowało) · Uwagi utrzymaniowe · Niepewne. Pustą sekcję opcjonalną uzupełnia kod słowem „Brak.” (C1).

Jedyna sztywna składnia (B2), na potrzeby kontroli linii:
- w „Funkcjach” każda pozycja: `` - `nazwa` (start-koniec) - opis `` (metody jako `Klasa.metoda`),
- odwołania w tekście: `` `funkcja`:linia `` albo `` `funkcja`:start-koniec ``.

Reszta to wolny tekst. Fakt z bazy wiedzy ma oznaczone źródło, np. `(wiedza: systemy/omni.md)`.

### 6.2 Plan (`formaty/plan.md`)

Plan na robota, nie na plik (odchudzenie O1). Sekcje: **Podsumowanie** (kilka zdań o robocie; trafia też do `index.md` jako „O projekcie”) · **Framework** (jedna linia: `nazwa - wiedza: frameworki/<plik>.md` albo `brak`) · **Wiedza** (jedna linia: ścieżki plików wiedzy potrzebnych robotowi po przecinku albo `brak`). Kod czyta tylko dwie linie (`Framework`, `Wiedza`) i sprawdza, że wskazane ścieżki istnieją w `wiedza/` - problemy idą do poprawki przez `Generation`; po poprawkach plan z brakami przechodzi (nieznane ścieżki pominięte, problemy w logu), a brak planu (błąd modelu) zatrzymuje przebieg. Bez wskazówek na plik i bez kolejności czytania od modelu.

### 6.3 Pozostałe szablony

| Szablon | Sekcje |
|---|---|
| `recenzja.md` | Uwagi (lista `- [sekcja notatki] opis` albo `Brak uwag.`) |
| `przebieg_frameworku.md` | Framework (nazwa, źródło wiedzy) · Etapy (każdy etap: co robi robot, kod robota z odsyłaczem do notatki, systemy) · Ponowienia i błędy |
| `przebieg_transakcji.md` | Czym jest transakcja · Kroki (numerowane, z odsyłaczami do notatek) · Decyzje i rozgałęzienia · Błędy biznesowe i techniczne · Stany końcowe |
| `przebieg.md` | Uruchomienie (skąd startuje robot) · Kroki (numerowane, z odsyłaczami) · Pętle i rozgałęzienia · Drogi zakończenia |
| `pytania_kontrolne.md` | sekcja na plik: `## <ścieżka>`, pytania numerowane, przy każdym `Gdzie w kodzie: <plik>:<linia>` |
| `index.md` | w całości kod: nagłówek (robot, data, technologia, framework) · O projekcie (podsumowanie planu) · Jak czytać ten zestaw (stały tekst) · Punkty wejścia (ze skanu, z powodem) · Kolejność czytania (ze skanera) · Spis notatek (ścieżka + pierwsze zdanie „Celu”) · Pliki wyników (stały tekst) · Drzewo plików (z rolami) · Pokrycie (pliki bez notatki z powodem, problemy kontroli linii, pliki pominięte jako sekrety). Bez `przeglad_indeksu.md` i bez wywołania modelu (O5) |
| `starting_prompt.md` | prompt dla przyszłego modelu: struktura katalogu, zacznij od `index.md`, odpowiadaj tylko z notatek, cytuj plik:linia z notatek, czego nie ma w notatkach - tego nie wiesz; na start treść `zespol/prompt_kilocode.md` z v1, dostosowana (B6) |

Dane dla autora przebiegów (bez kodu, wycinane z notatek po nagłówkach według linii `źródła z notatek:` w szablonie przebiegu, czytanej przez `Template.read_sources`): domyślnie Cel, Czynności, Błędy i wyjątki, Systemy i dostępy + plik wiedzy frameworka z planu + `wiedza/index.md` (C3). Notatki w kolejności czytania ze skanera.

## 7. Baza wiedzy

```
wiedza/
├─ index.md          spis plików i zasady ogólne zespołu - dostaje go każdy agent
├─ frameworki/       roboforge.md (z v1)  pythomation_v1.md  rpy.md  reframework.md
├─ systemy/          omni.md  crm_fix.md  crm_mobile.md
└─ technologie/      python.md (z v1)
```

- Dowolna struktura plików; kod ich nie parsuje (S2). Pusty plik = brak wiedzy.
- Początkowo treść mają tylko `roboforge.md` i `python.md` (przeniesione z v1 jako wolny tekst) oraz `index.md` (spis + zasada ogólna „Nie traktuj dostępu do GIT-a jako wymaganego dostępu.”). Pozostałe pliki puste (B10) - robot 03 korzysta z OMNI i CRM, więc przy okazji sprawdza `braki_wiedzy.md`.
- `KnowledgeBase` daje: treść `index.md`, listę ścieżek plików (dla plannera), treść wskazanego pliku (tylko z katalogu wiedzy). Pliki wiedzy wybiera planner raz dla całego robota.

## 8. Kontrakt technologii (`technologies/base.py`)

```python
class Technology:
    def __init__(self, root: str, files: list[str]) -> None: ...   # katalog robota, ścieżki względne z "/"
    def detect(self) -> bool: ...                                  # wymagana
    def is_source(self, path: str) -> bool: ...                    # wymagana
    def find_entrypoints(self) -> list[EntryPoint]: ...            # wymagana
    def find_units(self, path: str) -> list[Unit]: ...             # opcjonalna; domyślnie []
    def prepare_code(self, path: str, text: str) -> str: ...       # opcjonalna; domyślnie numerowane linie
    def read_file(self, path: str) -> str: ...                     # helper: tools.read_text_safe względem root
```

- `EntryPoint(path, reason)`, `Unit(name, start, end)` - `@dataclass` w `base.py`.
- Bez `find_units`: długie pliki dzielone po liczbie linii, kontrola linii tylko w granicach pliku.
- Ładowanie: lista `technologies` w configu, nazwa = plik `technologies/<nazwa>.py` z jedną klasą dziedziczącą po `Technology`; pierwsza technologia z listy, której `detect()` zwraca `True`, obsługuje projekt; żadna → czytelny błąd z listą sprawdzonych.
- Wymagania dla autora (w `technologies/README.md`): bez modelu, bez zapisu plików, z rdzenia importuje tylko `base`, pliki czyta przez `read_file`, ścieżki względne z `/`, zły plik = pusty wynik, nie wyjątek, każda metoda krótka i prosta. Projekt przykładowy w `tests/przyklady/<nazwa>/` - zalecany (test kontraktu), nie wymagany.

## 9. Tabela przenoszenia z v1

Źródła w `..\decodagents-v1`. „Przenieś” = zachowanie z v1, kod przepisany na zasady v2 (klasy, atrybuty, `run()`), testy przeniesione i przepisane.

| Moduł v2 | Skąd | Uwagi |
|---|---|---|
| `tools.py` | `files.py` (`read_text_safe`, `number_lines`, `mask_secrets`), `output.py` (ochrona przed `..`) | przenieś; funkcje bezstanowe |
| `config.py` (`Config`) | `config.py`, klasy configu z `model.py` | przenieś część: bez `team`, `questions`, `pricing`, `review_rounds`; nowe `paths.wiedza`, `technologies`; walidacja tylko tego, co psuje przebieg (O4) |
| `progress.py` (`RunLog`) | `progress.py` | przenieś bez cennika i bez `zuzycie.md` - linia na wywołanie w `run_log.txt` i suma tokenów i czasu (O3) |
| `output.py` (`OutputDir`) | `output.py`, `team_prompt.py` | przenieś; znacznik w `notatki/`; kopia `starting_prompt.md` bez znaczników |
| `llm.py` (`ModelClient`) | `llm.py` | przenieś |
| `tests/fakes.py` | `tests/fakes.py` | przenieś |
| `tests/probe_llm.py` | `tests/probe_llm.py` | przenieś |
| `formats.py` (`Template`) | `formats.py` (tylko `split_sections`, odczyt wymagalności) | nowy, ok. 100 linii; bez wzorców, atrybutów, klasyfikacji linii, wypełniania, wyciągania wpisów, składania sekcji |
| `prompts.py` (`PromptBuilder`) | `prompts.py`; `prompts/zasady_formy.md`, `prompts/poprawa_formy.md` | przenieś bez uwag zespołu; dodaj `wiedza/index.md` dla każdego agenta |
| `generate.py` (`Generation`) | `generate.py` | przenieś; kontrola tylko nagłówków + kontrole dodatkowe |
| `knowledge.py` (`KnowledgeBase`) | - | nowy |
| `technologies/base.py` | `technologies/base.py` | przenieś okrojony do kontraktu z sekcji 8; ładowanie z configu zamiast słownika |
| `technologies/python.py` | `technologies/python.py` | przenieś `detect`, `is_source`, jednostki przez `ast` (z klasami jako jednostkami, krok 37a v1), punkty wejścia (`__main__`, wywołania z `.bat`); bez `references` i `find_hooks` |
| `technologies/uipath.py`, `nice.py` | jak w v1 | puste klasy z opisem, czego kontrakt potrzebuje w tej technologii |
| `model.py` | `model.py` | nowy, 4 klasy wymiany |
| `scanner.py` (`ProjectScanner`) | `scanner.py` | przenieś: pliki, `ignore`, `pyvenv.cfg`, katalogi wyników, role, sekrety, technologia, jednostki, punkty wejścia; bez wiedzy, frameworka, punktów rozszerzenia |
| `chunks.py` (`CodeChunks`) | `chunks.py` + część kawałkowa `agents/analyst.py` i `agents/editor.py`, prompty `analyst` (kawałek), `editor` | **przenieś bez zmian zachowania** (A3): cięcie po granicach jednostek, zakładka 5 linii, kawałek dostaje cel, czynności i błędy poprzednich, redaktor wie o zakładce, recenzja z całym kodem, poprawka redaktorem, bezpiecznik rozmiaru |
| `note_check.py` (`LineReferenceCheck`) | `note_check.py` | przenieś (tolerancja 2 linii dla zakresu funkcji; klasy jako jednostki; nie-jednostki tylko w granicach pliku) |
| `agents/planner.py` | `agents/planner.py`, prompt `planner` | przepisz: plan na robota (podsumowanie, framework, wiedza robota) - O1 |
| `agents/file_note.py` | `agents/analyst.py`, `agents/editor.py`, `agents/reviewer.py`, pętla recenzji z `graph.py`; prompty `analyst`, `editor`, `reviewer` | przepisz w jedną klasę-feature; recenzja jedna runda w gałęzi pliku |
| `agents/flow_writer.py` | prompty `flow_writer`, `flow_writer_transakcja`, `flow_writer_bez_frameworku` | nowy kod; jeden prompt z rodzajem przebiegu; bez szkieletów i kontroli grafu |
| `agents/examiner.py` | `agents/examiner.py`, prompt `examiner` | przenieś (kontrola miejsc) |
| `agents/index_writer.py` | `index.py` (drzewo, pokrycie, spis) | przepisz: indeks w całości kodem, składanie pytań; bez przeglądu od modelu (O5) |
| `reports.py` (`NoteReports`) | - | nowy |
| `state.py`, `context.py`, `graph.py`, `run.py`, `main.py` | jak w v1 | nowe |
| `formaty/*` | `formaty/*` | tylko podgląd; szablony piszemy od nowa |
| `wiedza/frameworki/roboforge.md` | `zespol/wiedza/frameworki/roboforge.md` | przenieś treść jako wolny tekst |
| `wiedza/technologie/python.md` | `wiedza/python.md` | przenieś |
| `formaty/starting_prompt.md` | `zespol/prompt_kilocode.md` | przenieś i dostosuj do nowej struktury wyników |
| `tests/przyklady/python/` | `tests/przyklady/python/` | przenieś |
| `tests/przyklady/notatki/raport.py.md` | `tests/przyklady/notatki/raport.py.md` | przepisz na nowy format |

**Nie przenosimy:** `aggregates.py`, `flows.py`, `dependencies.py`, `questions.py`, `map_report.py`, `notes_reader.py`, `team_prompt.py` (poza kopiowaniem pliku), `agents/overview_writer.py` (także jako część indeksu), agregatów w żadnej postaci (także `przekroje.md`), `zuzycie.md`, mini-języka z `formats.py`, katalogu `zespol/`, trybów `--tylko-skan`, `--od-notatek`, `--wyniki`.

## 10. Testowanie

- `python -m pytest tests/unit` - po każdym kroku, bez sieci, w kilka sekund.
- `python -m tests.probe_llm --profile small|medium` - diagnostyka modelu.
- Ręczne przebiegi `python main.py <robot>` w krokach z przebiegiem i w kamieniach milowych.

Roboty testowe i wzorce (poza repo, `C:\Users\jankiwoj_box\Documents\projects\claude\tests\`):

| Robot | Co sprawdza |
|---|---|
| **01k** `01_rpa_challange_roboforge_kopia` | roboforge, transakcje, sekret `certs/client.pfx`, `test-venv` do pominięcia (kopia z prawem zapisu; oryginał `01_rpa_challange_roboforge` nietknięty) |
| **02** `02_robot_bez_frameworku` | brak frameworka, `run.bat`, funkcja na ok. 370 linii |
| **03** `03_robot_transakcje` | roboforge, OMNI i CRM, błędy biznesowe i techniczne, wiele modułów; puste pliki wiedzy OMNI/CRM → `braki_wiedzy.md` |
| **wzorce** `wzorce_v1\01k`, `\02`, `\03` | wyniki v1.0 do porównania jakości w krokach 26, 31 i 35 |

Do testu kawałków (żaden robot testowy nie ma pliku > 1000 linii) przebieg na robocie 02 z tymczasowo obniżonym `chunk_lines` (np. 150) - polecenie i przywrócenie wartości w raporcie kroku 22.

## 11. `config.yaml`

```yaml
llm:
  profiles:
    small:
      provider: openai_compatible
      model: claude-haiku-5-5
      api_key_env: LLM_API_KEY
      base_url_env: LLM_BASE_URL
      params: { max_tokens: 16000 }
    medium:
      provider: openai_compatible
      model: claude-sonnet-5-5
      api_key_env: LLM_API_KEY
      base_url_env: LLM_BASE_URL
      params: { max_tokens: 64000 }
  agents:
    planner: medium
    analyst: medium
    editor: medium
    reviewer: medium
    flow_writer: medium
    examiner: small
  max_concurrency: 4
  form_fix_attempts: 2

paths:
  wiedza: wiedza

technologies: [python]

scan:
  ignore: [venv, .venv, .git, __pycache__, .pytest_cache, node_modules, .idea, .vscode, decodagents_notes, dev_agents_doc, "*.pyc"]
  roles:
    dependency: ["requirements*.txt", pyproject.toml, Pipfile, Pipfile.lock, poetry.lock, setup.cfg]
    launch: ["*.bat", "*.cmd", "*.ps1", "*.sh"]
    config: ["*.yml", "*.yaml", "*.json", "*.ini", "*.cfg", "*.toml", "*.conf", "*.config", "*.properties"]
    doc: ["*.md", "*.txt", "*.rst", "*.docx", "*.pdf"]
  secret_files: ["*.pfx", "*.p12", "*.pem", "*.key", "*.crt", ".env*"]
  secret_values: [ ...wzorce z v1, bez zmian... ]

analysis:
  chunk_lines: 1000
  max_file_size_kb: 500
```

Ścieżki `paths` względne liczone od katalogu `config.yaml`. Szablony i prompty są w stałych miejscach repo (`formaty/`, `prompts/`), bez kluczy w configu. Wzorce `secret_values` - przepisane dosłownie z `config.yaml` v1.

## 12. Poza zakresem

- Dokument końcowy z notatek (osobny projekt).
- Implementacje UiPath i NICE (puste klasy z kontraktem).
- Generowanie przyrostowe.
- Tryby programu i opcje poza ścieżką projektu.

## 13. Odchudzenie (2026-12-09)

Po kroku 19 pomiar pokazał, że logika v2 dla tego samego zakresu co v1 jest tylko o 9% mniejsza (2 134 wobec 2 356 linii), bo usunięte funkcjonalności zjadł przyrost w modułach przenoszonych (planner ×3, `base.py`, `tools.py`, `progress.py`, `llm.py`, `config.py`). Prognoza bez zmian: ok. 3 000-3 250 linii logiki na koniec (v1: ok. 4 120). Decyzje użytkownika:

| # | Decyzja | Skutek |
|---|---|---|
| O1 | **Plan na robota, nie na plik.** Planner pisze podsumowanie, framework i jedną listę plików wiedzy dla robota. Bez wskazówek na plik i bez kolejności czytania od modelu; kolejność czytania liczy skaner (punkty wejścia, potem pozostałe pliki z notatką według ścieżki) i trafia do `ProjectMap`. | znika większość `PlanCheck` i sztywna składnia podsekcji plików; `FileNote` dostaje wiedzę robota |
| O2 | **Bez `przekroje.md`** (i bez podziału na części ze scaleniem, C2). | znika `CrossSectionWriter`, prompty `cross_writer`/`cross_merger`, szablon, węzeł, klucz `analysis.cross_input_chars`, krok 28 |
| O3 | **Bez `zuzycie.md`.** W `run_log.txt` linia na każde wywołanie modelu, w podsumowaniu suma tokenów i czasu. | znika budowanie tabeli zużycia w `RunLog` |
| O4 | **Prosta walidacja configu:** tylko to, co psuje przebieg (profil agenta istnieje, wymagane klucze profilu, zmienne środowiskowe, ścieżka `wiedza` istnieje, `technologies` niepuste). Bez sprawdzania typu każdego klucza i nieznanych kluczy. | mniej kodu w module używanym przez wszystkich |
| O5 | **`index.md` w całości kodem**, „O projekcie” = podsumowanie planu. | znika model w `IndexWriter`, `formaty/przeglad_indeksu.md`, prompt `index_writer`, kontrola odsyłaczy |
| O6 | **`Template` bez kontroli kolejności sekcji i sekcji spoza szablonu.** Sprawdza tylko brak sekcji wymaganych (i puste wymagane). | mniej kodu, mniej poprawek formy |
| O7 | **Krótkie podsumowanie przebiegu** w `run.py` (kilka linii). | mniej kodu |

Zostają bez zmian: pytania kontrolne (egzaminator), recenzja jednej rundy, kontrola linii, kawałki z redaktorem, `braki_wiedzy.md`.

**Miara logiki:** linie pliku `.py`, które coś robią - bez pustych linii, komentarzy, docstringów i linii samej sygnatury (`self,`, pojedynczy parametr w linii, `)`, `):`, `) -> …:`). Liczy ją `python -m tests.logic_lines` (klasa `LogicCounter` z `run()`; wypisuje logikę na moduł i sumę). Po każdym kroku raport podaje: logikę pakietu razem i logikę zmienionych modułów.

**Budżety logiki** (reguła przekroczeń pod tabelą):

| Moduł | Budżet | | Moduł | Budżet |
|---|---|---|---|---|
| `agents/planner.py` | 150 | | `agents/file_note.py` (z kawałkami, recenzją, poprawką) | 300 |
| `config.py` | 150 | | `chunks.py` | 40 |
| `formats.py` | 180 | | `note_check.py` | 60 |
| `progress.py` | 110 | | `reports.py` | 40 |
| `llm.py` | 110 | | `agents/flow_writer.py` | 80 |
| `technologies/base.py` | 70 | | `agents/examiner.py` | 60 |
| `tools.py` | 90 | | `agents/index_writer.py` (bez modelu, ze składaniem pytań) | 120 |
| `scanner.py` (z kolejnością czytania) | 150 | | `technologies/python.py` | 125 |
| `run.py` | 80 | | `output.py`, `generate.py`, `prompts.py` | po 85 |
| `knowledge.py` | 55 | | `graph.py`, `context.py`, `model.py`, `state.py` | 95 · 40 · 40 · 15 |

**Reguła przekroczeń (od kroku 25, decyzja użytkownika):** moduł może przekroczyć swój budżet najwyżej o 10% bez pytania, jeśli logika pakietu mieści się w celu 2 150; raport podaje wtedy przekroczenie i jedno zdanie uzasadnienia. Większe przekroczenie albo przekroczenie celu całości wymaga zgody użytkownika. Zapasu na cel prawie nie ma (po kroku 25: 1 870, prognoza na koniec ok. 2 150), więc w krokach 27-30 przed pisaniem kodu inżynier wskazuje, gdzie oszczędza. Dotychczasowe przekroczenia za zgodą: `tools.py` 92/90, `run.py` 85/80 (krok 20a), `reports.py` 45/40 (krok 25).

**Cel całości: logika pakietu ≤ ok. 2 150 linii** (ok. 35% mniej niż v1, który tą samą miarą - `tests/logic_lines.py` - ma 3 334). Budżety modułów są górnymi granicami; wiąże cel całości. Wyjątek: `graph.py` - budżet 95 (węzły z `Send`: `file_note`, `reports`, a dalej `flows`, `examiner`, `index`; decyzja użytkownika z 2026-12-09, wcześniej 70). Odchudzenie zrobionych modułów i dostosowanie kroku 20: krok 20a (`plan_kroki.md`).

*Uwaga do liczb w tej sekcji: wartości „przed” (2 134, 2 356, ok. 4 120) policzono wcześniejszym skryptem architekta, który nie pomijał linii pojedynczego parametru; oficjalna miara to `tests/logic_lines.py` (według definicji powyżej).*

