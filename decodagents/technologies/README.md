# Przepis: jak dopisać technologię (UiPath, NICE i następne)

Rdzeń programu nie zna żadnego języka ani narzędzia RPA. Wszystko, co wie o kodzie robota w danej technologii,
siedzi w jednej klasie. Dopisanie technologii to **trzy rzeczy**: klasa, wpis w `config.yaml` i pliki wiedzy.
Graf, agenci, formaty notatek i prompty zostają bez zmian (to sprawdza test z przykładem poniżej).

## 1. Kontrakt (`base.py`)

Klasa dziedziczy po `Technology`. Konstruktor dostaje katalog robota (`project_root`) i listę jego plików
(`files_lst`: ścieżki względne, zawsze z `/`). Metody:

| Metoda | Wymagana | Co zwraca |
|---|---|---|
| `detect()` | tak | `True`, gdy projekt jest w tej technologii |
| `is_source(relative_path)` | tak | `True`, gdy plik jest kodem źródłowym (dostanie notatkę z funkcjami i czynnościami) |
| `find_entrypoints()` | tak | lista `EntryPoint(relative_path, reason)`: od czego robot startuje i dlaczego |
| `find_units(relative_path)` | nie | lista `Unit(unit_name, start_line, end_line)`: klasy, funkcje, workflow z zakresem linii |
| `prepare_code(relative_path, code_text)` | nie | kod dla modelu; domyślnie numerowane linie |
| `read_file(relative_path)` | pomocnik | tekst pliku robota (kodowanie rozpoznane, końce linii `\n`) |

Bez metod opcjonalnych program działa, ale wie mniej: długi plik jest dzielony po liczbie linii (nie po
jednostkach), a kontrola linii w notatkach sprawdza tylko, czy numer mieści się w pliku. Dlatego `find_units`
warto napisać, gdy technologia ma czytelne jednostki.

## 2. Wymagania wobec kodu klasy

- Bez wywołań modelu i bez zapisu plików. Z rdzenia importujesz tylko `decodagents.technologies.base`.
- Pliki robota czytasz przez `read_file` (nie przez `open`).
- Ścieżki względne, zawsze z `/`. Linie numerujesz od 1, `end_line` to ostatnia linia jednostki (włącznie).
- Zły albo nieczytelny plik daje pusty wynik, a nie wyjątek (`read_file` rzuca `OSError` i `ValueError` - złap je).
- `prepare_code` może skrócić kod (np. XAML), ale **numery linii oryginału muszą zostać**: notatki cytują linie pliku.
- Sekretów nie maskujesz: rdzeń robi to przed `prepare_code`.
- Każda metoda krótka i prosta; konstruktor niczego nie czyta z dysku.

## 3. Krok po kroku

1. **Klasa.** Plik `decodagents/technologies/<nazwa>.py` (nazwa małymi literami), jedna klasa dziedzicząca po
   `Technology` (przy dwóch program bierze pierwszą). Dla UiPath i NICE pliki już są: `uipath.py` i `nice.py` mają
   w opisie modułu kroki do wykonania, a w opisie klasy gotowy szkielet metod z docstringami „Jak zaimplementować”
   do skopiowania do ciała klasy. Opis każdej metody kontraktu jest też w `base.py`.
2. **Config.** W `config.yaml` dopisz nazwę do `technologies`. Program pyta technologie po kolei i bierze
   pierwszą, której `detect()` zwróci `True`, więc węższą technologię (np. UiPath: `project.json`) wpisz **przed** szerszą
   (Python rozpoznaje każdy projekt z plikiem `.py`).
3. **Wiedza.** Dodaj `wiedza/technologie/<nazwa>.md` (jak czytać kod tej technologii) i w razie potrzeby
   `wiedza/frameworki/<framework>.md`; w `wiedza/index.md` dopisz po jednym zdaniu „czego dotyczy”. Forma
   plików jest dowolna. Pusty plik oznacza brak wiedzy i trafi do `braki_wiedzy.md`.
4. **Projekt przykładowy (zalecany).** Mały robot w `tests/przyklady/<nazwa>/`. Test
   `test_technology_contract_on_example_project` (`tests/unit/test_technology_contract.py`) sprawdzi na nim kontrakt
   (źródła, punkty wejścia, zakresy jednostek). `uipath` i `nice` są już na liście tego testu; nową technologię
   o innej nazwie dopisz do jego `parametrize`.
5. **Sprawdzenie.** `python -m pytest tests/unit`, potem `python main.py <ścieżka robota>`. W podsumowaniu ma być
   `technologia: <nazwa>`, w `decodagents_notes/index.md` kolejność czytania zaczynająca się od punktów wejścia,
   a notatki powstają w `notatki/pliki/`.

## 4. Przykład: kompletna działająca technologia

Technologia „Toy”: pliki `.toy`, jednostki to bloki `sub nazwa` ... `end`, punkt wejścia to plik z blokiem `main`.
Ten kod jest uruchamiany w teście (`test_technology_from_readme_runs_through_whole_graph`): jeśli kontrakt się zmieni,
test zgłosi, że przykład przestał działać. Jest tu dokładnie jeden blok kodu Pythona.

```python
import decodagents.technologies.base as _base


class Toy(_base.Technology):
    """Technologia Toy: roboty w plikach `.toy` z blokami `sub nazwa` ... `end`."""

    def detect(self) -> bool:
        # Projekt jest w tej technologii, gdy ma choć jeden plik `.toy`.
        return any(self.is_source(file_path) for file_path in self.files_lst)

    def is_source(self, relative_path: str) -> bool:
        return relative_path.lower().endswith(".toy")

    def find_entrypoints(self) -> list[_base.EntryPoint]:
        # Punkt wejścia: plik, który ma podprogram `main`.
        entrypoints_lst = []
        for file_path in self.files_lst:
            if self.is_source(file_path) and any(unit.unit_name == "main" for unit in self.find_units(file_path)):
                entrypoints_lst.append(_base.EntryPoint(file_path, "podprogram main"))

        return entrypoints_lst

    def find_units(self, relative_path: str) -> list[_base.Unit]:
        # Nieczytelny plik to „brak danych”, a nie błąd przebiegu.
        try:
            lines_lst = self.read_file(relative_path).split("\n")
        except (OSError, ValueError):
            lines_lst = []

        # `sub nazwa` otwiera jednostkę, `end` ją zamyka; linie liczone od 1.
        units_lst = []
        open_name = ""
        open_line = 0
        for line_number, line_text in enumerate(lines_lst, start=1):
            if line_text.startswith("sub "):
                open_name = line_text[4:].strip()
                open_line = line_number
            elif line_text.strip() == "end" and open_name:
                units_lst.append(_base.Unit(open_name, open_line, line_number))
                open_name = ""

        return units_lst
```

`prepare_code` nie jest nadpisane, więc model dostaje kod z numerami linii. Aby przykład działał w programie,
wystarczy zapisać go jako `decodagents/technologies/toy.py` i wpisać `toy` w `technologies` w `config.yaml`.
