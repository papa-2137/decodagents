"""Zgodność notatki z kodem: nazwy funkcji i numery linii sprawdzone względem jednostek ze skanera.

Istnieje, bo przyszły model cytuje funkcje i linie z notatek jako dowód - zmyślona funkcja albo linia spoza
funkcji to fałszywy dowód. Kod porównuje pozycje notatki (czytane według sztywnej składni opisanej w komentarzach
`formaty/notatka.md`) z jednostkami pliku; rozbieżności wracają do autora jako problemy do poprawki, tak jak
problemy formy (kontrola dodatkowa `Generation`).
Warstwa: rdzeń; używany przez `FileNote` (notatka pliku, notatka kawałka i notatka redaktora).
"""

import re

import decodagents.formats as _formats
import decodagents.technologies.base as _base


# --- LineReferenceCheck ---

class LineReferenceCheck:
    """Sprawdza, czy funkcje i numery linii w notatce zgadzają się z jednostkami kodu pliku.

    Po co: numery linii i nazwy funkcji w notatce są dowodem dla przyszłego modelu (W8).

    Uwaga: to klasa usługowa z jedną metodą publiczną `check(text)`, więc nie ma `run()`; pasuje do listy kontroli
    dodatkowych `Generation`. Reguły: pozycja w `Funkcje` (``- `nazwa` (start-koniec) - opis``) to jednostka pliku
    (funkcja, metoda albo klasa - technologia podaje też klasy), a jej zakres zgadza się ze skanerem z tolerancją `LINE_TOLERANCE` linii; odsyłacz
    ``funkcja`:linia`` albo ``funkcja`:start-koniec`` w `Czynnościach` i `Błędach i wyjątkach` mieści się w pliku,
    a gdy funkcja jest jednostką pliku - także w jej zakresie. Odsyłacz do czegoś, co nie jest jednostką
    (`__main__`, nazwa pliku `.bat`), jest sprawdzany tylko co do granic pliku; plik bez jednostek (konfiguracja,
    skrypt) - tylko granice. Funkcje zagnieżdżone nie są jednostkami skanera. Pozycja listy `Funkcje`
    w innej składni jest problemem. Sekcji `Ustawienia` nie sprawdzamy: szablon nie narzuca tam składni linii.
    """

    # Nazwy sekcji notatki, które kod czyta (muszą być takie same jak w `formaty/notatka.md`)
    FUNCTIONS_SECTION = "Funkcje"
    STEPS_SECTION = "Czynności"
    ERRORS_SECTION = "Błędy i wyjątki"

    # Dopuszczalna różnica numerów linii funkcji między notatką a skanerem
    LINE_TOLERANCE = 2

    # Składnia pozycji funkcji i odsyłacza do linii
    FUNCTION_PATTERN = re.compile(r"^\s*[-*]\s+`([^`]+)`\s+\((\d+)-(\d+)\)")
    REFERENCE_PATTERN = re.compile(r"`([^`\n]+)`:(\d+)(?:-(\d+))?")

    def __init__(
        self,
        template: _formats.Template,
        units_lst: list[_base.Unit],
        total_lines: int,
    ) -> None:
        # Szablon notatki (do wycinania sekcji), jednostki kodu pliku i liczba linii pliku
        self.template = template
        self.units_lst = units_lst
        self.total_lines = total_lines

    # ------------------------------------------------------------------
    # Punkt wejścia: jedyna metoda publiczna
    # ------------------------------------------------------------------

    def check(
        self,
        text: str,
    ) -> list[str]:
        """Zwraca problemy zgodności notatki `text` (całej albo samych sekcji) z kodem pliku; pusta lista oznacza zgodność."""
        # Funkcje z zakresami, potem odsyłacze w czynnościach i błędach
        problems_lst = self._check_functions(self.template.cut_section(text, self.FUNCTIONS_SECTION))
        for section_name in (self.STEPS_SECTION, self.ERRORS_SECTION):
            problems_lst += self._check_references(section_name, self.template.cut_section(text, section_name))

        return problems_lst

    # ------------------------------------------------------------------
    # Koniec punktu wejścia. Niżej metody pomocnicze
    # ------------------------------------------------------------------

    def _check_functions(
        self,
        section_text: str,
    ) -> list[str]:
        """Sprawdza pozycje sekcji `Funkcje`: składnia, linie w pliku, istnienie funkcji i zakres zgodny ze skanerem (z tolerancją)."""
        problems_lst = []
        for item_line in section_text.split("\n"):
            # Pozycje listy; zwykły tekst (np. `Brak.`) pomijamy
            if not item_line.lstrip().startswith(("-", "*")):
                continue
            match = self.FUNCTION_PATTERN.match(item_line)
            if match is None:
                problems_lst.append(f"[{self.FUNCTIONS_SECTION}] pozycja `{item_line.strip()}` nie ma składni `- `nazwa` (start-koniec) - opis`.")
                continue

            # Nazwa i zakres z notatki oraz jednostka o tej nazwie
            name, first_line, last_line = match.group(1), int(match.group(2)), int(match.group(3))
            where = f"[{self.FUNCTIONS_SECTION}] `{name}`"
            problems_lst += self._line_problems(where, [first_line, last_line])
            unit = self._find_unit(name)
            if unit is not None:
                if abs(first_line - unit.start_line) > self.LINE_TOLERANCE or abs(last_line - unit.end_line) > self.LINE_TOLERANCE:
                    problems_lst.append(f"{where}: w kodzie ma linie {unit.start_line}-{unit.end_line}, a w notatce {first_line}-{last_line}.")
            elif self.units_lst:
                known_names = ", ".join(f"`{known_unit.unit_name}`" for known_unit in self.units_lst)
                problems_lst.append(f"{where}: funkcji `{name}` nie ma w pliku. Funkcje, metody i klasy pliku: {known_names}.")

        return problems_lst

    def _check_references(
        self,
        section_name: str,
        section_text: str,
    ) -> list[str]:
        """Sprawdza odsyłacze ``funkcja`:linia` sekcji: linie w pliku, a dla funkcji z pliku - w jej zakresie."""
        problems_lst = []
        for match in self.REFERENCE_PATTERN.finditer(section_text):
            # Numery linii odsyłacza (jedna linia albo zakres) i jednostka o wskazanej nazwie
            lines_lst = [int(match.group(2)), int(match.group(3) or match.group(2))]
            where = f"[{section_name}] {match.group(0)}"
            line_problems_lst = self._line_problems(where, lines_lst)
            problems_lst += line_problems_lst
            unit = self._find_unit(match.group(1))
            if not line_problems_lst and unit is not None and not all(unit.start_line <= line <= unit.end_line for line in lines_lst):
                problems_lst.append(f"{where}: linie nie należą do `{unit.unit_name}` ({unit.start_line}-{unit.end_line}).")

        return problems_lst

    def _line_problems(
        self,
        where: str,
        lines_lst: list[int],
    ) -> list[str]:
        """Zwraca po jednym problemie dla każdego numeru linii spoza pliku (linie od 1 do `total_lines`)."""
        outside_lst = [line for line in lines_lst if not 1 <= line <= self.total_lines]
        problems_lst = [f"{where}: linia {line} jest poza plikiem - plik ma {self.total_lines} linii." for line in dict.fromkeys(outside_lst)]

        return problems_lst

    def _find_unit(
        self,
        name: str,
    ) -> _base.Unit | None:
        """Zwraca jednostkę o nazwie pełnej (`Klasa.metoda`) albo krótkiej (`metoda`), gdy jest jedyna; inaczej `None`."""
        exact_lst = [unit for unit in self.units_lst if unit.unit_name == name]
        short_lst = [unit for unit in self.units_lst if unit.unit_name.endswith("." + name)]
        candidates_lst = exact_lst or short_lst
        found_unit = candidates_lst[0] if len(candidates_lst) == 1 else None

        return found_unit
