"""Testy zgodności notatki z kodem (`decodagents/note_check.py`) na notatce wzorcowej i jej zepsutych kopiach."""

import os

import pytest

import decodagents.formats as _formats
import decodagents.note_check as _note_check
import decodagents.technologies.base as _base


REPO_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Jednostki i długość `raport.py` robota 02 (notatka wzorcowa z `tests/przyklady/notatki`)
EXAMPLE_UNITS_LST = [_base.Unit("main", 13, 71)]
EXAMPLE_TOTAL_LINES = 75


# --- Pomocniki ---

def make_check(
    units_lst: list,
    total_lines: int,
) -> _note_check.LineReferenceCheck:
    """Tworzy kontrolę z szablonem notatki z repozytorium, jednostkami `units_lst` i liczbą linii pliku `total_lines`."""
    # Szablon notatki z katalogu formatów repozytorium
    template = _formats.Template(os.path.join(REPO_DIR, "formaty", "notatka.md"))
    template.load()
    line_check = _note_check.LineReferenceCheck(template, units_lst, total_lines)

    return line_check


def read_example_note() -> str:
    """Zwraca notatkę wzorcową `raport.py`."""
    # Treść pliku notatki z przykładów testowych
    with open(os.path.join(REPO_DIR, "tests", "przyklady", "notatki", "raport.py.md"), encoding="utf-8") as note_file:
        note_text = note_file.read()

    return note_text


# --- Notatka wzorcowa i jej zepsute kopie ---

def test_example_note_matches_code() -> None:
    """Notatka wzorcowa jest zgodna z kodem: funkcja istnieje, a zakres i odsyłacze w czynnościach i błędach się zgadzają."""
    # Kontrola notatki wzorcowej względem jednostek i długości pliku
    problems_lst = make_check(EXAMPLE_UNITS_LST, EXAMPLE_TOTAL_LINES).check(read_example_note())

    # Zgodność oznacza brak problemów
    assert problems_lst == []


@pytest.mark.parametrize(
    "old_text, new_text, expected_text",
    [
        ("- `main` (13-71)", "- `glowna` (13-71)", "funkcji `glowna` nie ma w pliku. Funkcje, metody i klasy pliku: `main`."),
        ("- `main` (13-71)", "- `main` (20-71)", "w kodzie ma linie 13-71, a w notatce 20-71."),
        ("- `main` (13-71) - czyta", "- main (13-71) - czyta", "nie ma składni `- `nazwa` (start-koniec) - opis`."),
        ("(`main`:64-71)", "(`main`:64-72)", "`main`:64-72: linie nie należą do `main` (13-71)."),
        ("(`main`:64-71)", "(`main`:64-90)", "`main`:64-90: linia 90 jest poza plikiem - plik ma 75 linii."),
        ("- `main`:16-18 -", "- `main`:5-6 -", "`main`:5-6: linie nie należą do `main` (13-71)."),
    ],
    ids=["zmyślona funkcja", "zły zakres funkcji", "zła składnia pozycji", "krok poza funkcją", "krok poza plikiem", "błąd poza funkcją"],
)
def test_broken_copies_are_reported(
    old_text: str,
    new_text: str,
    expected_text: str,
) -> None:
    """Zepsuta kopia notatki wzorcowej daje jeden problem z sekcją, pozycją i opisem rozbieżności."""
    # Kopia notatki z jedną zmianą
    note_text = read_example_note()
    assert old_text in note_text
    broken_text = note_text.replace(old_text, new_text, 1)

    # Kontrola daje dokładnie jeden problem, zaczynający się od nazwy sekcji
    problems_lst = make_check(EXAMPLE_UNITS_LST, EXAMPLE_TOTAL_LINES).check(broken_text)
    assert len(problems_lst) == 1
    assert problems_lst[0].endswith(expected_text)
    assert problems_lst[0].startswith("[")


# --- Reguły szczególne ---

@pytest.mark.parametrize(
    "range_text, problems_count",
    [("(15-73)", 0), ("(11-69)", 0), ("(16-71)", 1), ("(13-74)", 1)],
    ids=["o dwie linie w górę", "o dwie linie w dół", "początek o trzy linie", "koniec o trzy linie"],
)
def test_function_range_tolerance_is_two_lines(
    range_text: str,
    problems_count: int,
) -> None:
    """Zakres funkcji w notatce może różnić się od zakresu ze skanera o najwyżej dwie linie na każdym końcu."""
    # Notatka wzorcowa z zakresem funkcji `main` zmienionym o `range_text`
    note_text = read_example_note().replace("- `main` (13-71)", f"- `main` {range_text}")

    # Kontrola daje tyle problemów, ile wynika z tolerancji
    problems_lst = make_check(EXAMPLE_UNITS_LST, EXAMPLE_TOTAL_LINES).check(note_text)
    assert len(problems_lst) == problems_count


def test_tolerance_class_short_method_and_non_units() -> None:
    """Zakres z tolerancją 2 linii, klasa i krótka nazwa metody są dobre; odsyłacz do nie-jednostki sprawdza tylko granice pliku."""
    # Klasa z dwiema metodami; pozycje i odsyłacze w różnych formach nazw
    units_lst = [_base.Unit("Worker", 8, 30), _base.Unit("Worker.get_data", 10, 20), _base.Unit("Worker.end_process", 22, 30)]
    note_text = (
        "## Funkcje\n- `Worker` (8-30) - klasa\n- `get_data` (9-21) - dane\n\n"
        "## Czynności\n1. **A** (`Worker.get_data`:15) x\n2. **B** (`__main__`:31) y\n3. **C** (`end_process`:25) z\n4. **D** (`run.bat`:3) w\n"
    )

    # Kontrola długości pliku 40 linii
    problems_lst = make_check(units_lst, 40).check(note_text)

    # Wszystko zgodne
    assert problems_lst == []


def test_file_without_units_checks_only_bounds() -> None:
    """Plik bez jednostek (konfiguracja, skrypt): sprawdzane tylko granice pliku, nazwy funkcji nie."""
    # Notatka wzorcowa względem pliku krótszego niż jej odsyłacze
    problems_lst = make_check([], 60).check(read_example_note())

    # Same problemy granic, bez zarzutu o nieistniejącą funkcję
    assert problems_lst != []
    assert all("poza plikiem" in problem_text for problem_text in problems_lst)
    assert any("`main`:64-71: linia 71 jest poza plikiem" in problem_text for problem_text in problems_lst)
    assert not any("nie ma w pliku" in problem_text for problem_text in problems_lst)


def test_class_without_methods_is_a_unit() -> None:
    """Klasa bez metod (np. wyjątek `class X(Exception): pass`) jest jednostką - jej pozycja w liście funkcji jest dobra."""
    # Notatka wzorcowa z dopisaną klasą i jednostki z tą klasą
    units_lst = EXAMPLE_UNITS_LST + [_base.Unit("BrakWynikow", 5, 6)]
    note_text = read_example_note().replace("- `main` (13-71)", "- `BrakWynikow` (5-6) - wyjątek\n- `main` (13-71)")

    # Kontrola nie zgłasza nic
    problems_lst = make_check(units_lst, EXAMPLE_TOTAL_LINES).check(note_text)
    assert problems_lst == []


def test_note_without_checked_sections_has_no_problems() -> None:
    """Tekst bez sekcji `Funkcje`, `Czynności` i `Błędy i wyjątki` (np. brak sekcji, `Brak.`) nie daje problemów kontroli."""
    # Notatka z samym celem i pustą listą funkcji
    problems_lst = make_check(EXAMPLE_UNITS_LST, EXAMPLE_TOTAL_LINES).check("## Cel\nOpis.\n\n## Funkcje\nBrak.\n")

    # Brak problemów
    assert problems_lst == []
