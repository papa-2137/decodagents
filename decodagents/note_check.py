"""Zgodność notatki z kodem: nazwy funkcji i numery linii sprawdzone względem skanera.

Istnieje, bo przyszły model cytuje funkcje i linie z notatek jako dowód - zmyślona funkcja
albo linia spoza funkcji to fałszywy dowód. Kod porównuje pola wpisów notatki (odczytane
według wzorów szablonu) z jednostkami pliku z mapy; rozbieżności wracają do analityka
jako problemy do poprawki, tak jak problemy formy (dodatkowa kontrola w `generate`).
Kod zna tylko nazwy pól wzorów (`nazwa`, `od`, `do`, `funkcja`, `linia`) i klucz sekcji
funkcji (`linie: funkcje`), nie nazwy sekcji.
Warstwa: rdzeń, używany przez analityka i redaktora.
"""

import decodagents.formats as _formats
import decodagents.model as _model


_FUNCTIONS_KEY = "funkcje"
_LINE_TOLERANCE = 2


# --- Jednostki ---

def _find_unit(
    name: str,
    units: list[_model.Unit],
) -> _model.Unit | None:
    """Zwraca jednostkę o nazwie pełnej (`Klasa.metoda`) albo krótkiej (`metoda`), gdy jest jedyna; inaczej `None`."""
    exact = [unit for unit in units if unit.name == name]
    short = [unit for unit in units if unit.name.endswith("." + name)]
    candidates = exact or short
    unit = candidates[0] if len(candidates) == 1 else None
    return unit


def _is_class(
    name: str,
    units: list[_model.Unit],
) -> bool:
    """Mówi, czy nazwa jest klasą z pliku - przedrostkiem nazwy którejś metody (`Klasa.`)."""
    found = any(unit.name.startswith(name + ".") for unit in units)
    return found


# --- Kontrole ---

def _line_problem(
    where: str,
    line: int,
    total_lines: int,
) -> list[str]:
    """Zwraca problem, gdy numer linii wychodzi poza plik."""
    problems = []
    if not 1 <= line <= total_lines:
        problems.append(f"{where}: linia {line} jest poza plikiem - plik ma {total_lines} linii.")
    return problems


def _function_problems(
    where: str,
    fields: dict[str, str],
    units: list[_model.Unit],
    total_lines: int,
) -> list[str]:
    """Sprawdza pozycję z listy funkcji: funkcja istnieje, zakres linii zgodny ze skanerem (z tolerancją), w pliku."""
    name, first, last = fields["nazwa"], int(fields["od"]), int(fields["do"])
    problems = _line_problem(where, first, total_lines) + _line_problem(where, last, total_lines)
    unit = _find_unit(name, units)
    if unit is not None:
        if abs(first - unit.start) > _LINE_TOLERANCE or abs(last - unit.end) > _LINE_TOLERANCE:
            problems.append(f"{where}: `{name}` ma w kodzie linie {unit.start}-{unit.end}, a w notatce {first}-{last}.")
    elif not _is_class(name, units):
        known = ", ".join(f"`{unit.name}`" for unit in units)
        problems.append(f"{where}: funkcji `{name}` nie ma w pliku. Funkcje, metody i klasy pliku: {known}.")
    return problems


def _reference_problems(
    where: str,
    fields: dict[str, str],
    units: list[_model.Unit],
    total_lines: int,
) -> list[str]:
    """Sprawdza odwołanie `funkcja:linia`: linia w pliku, a gdy funkcja jest jednostką pliku - linia w jej zakresie."""
    line = int(fields["linia"])
    problems = _line_problem(where, line, total_lines)
    unit = _find_unit(fields.get("funkcja", ""), units)
    if not problems and unit is not None and not unit.start <= line <= unit.end:
        problems.append(f"{where}: linia {line} nie należy do `{unit.name}` ({unit.start}-{unit.end}).")
    return problems


def check_note_against_code(
    text: str,
    template: _model.Template,
    units: list[_model.Unit],
    total_lines: int,
) -> list[str]:
    """Zwraca problemy zgodności notatki (albo notatki kawałka) z kodem pliku.

    Reguły: każda pozycja listy funkcji (`linie: funkcje`) to funkcja albo klasa pliku,
    a jej zakres linii zgadza się ze skanerem z tolerancją 2 linii; każde pole `linia`
    mieści się w pliku; odwołanie `funkcja:linia` do jednostki pliku ma linię w zakresie
    tej jednostki.

    Po co: numery linii i nazwy funkcji w notatce są dowodem dla przyszłego modelu (W8).

    Uwaga: odwołanie do czegoś, co nie jest jednostką (np. `__main__`, nazwa pliku `.bat`,
    etykieta), jest sprawdzane tylko co do zakresu pliku. Bez jednostek (config, skrypt)
    sprawdzane są tylko granice pliku. Funkcje zagnieżdżone nie są jednostkami skanera.
    """
    problems = []
    for entry in _formats.extract_entries(text, template):
        where = f"[{entry.section}] linia {entry.note_line}"
        if entry.kind == _FUNCTIONS_KEY and {"nazwa", "od", "do"} <= set(entry.fields):
            if units:
                problems += _function_problems(where, entry.fields, units, total_lines)
            else:
                problems += _line_problem(where, int(entry.fields["od"]), total_lines) + _line_problem(where, int(entry.fields["do"]), total_lines)
        elif "linia" in entry.fields:
            problems += _reference_problems(where, entry.fields, units, total_lines)
    return problems
