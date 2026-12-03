"""Testy zgodności notatki z kodem (`decodagents/note_check.py`) na notatce wzorcowej i jej zepsutych kopiach."""

import os

import pytest

import decodagents.formats as _formats
import decodagents.model as _model
import decodagents.note_check as _note_check


_REPO_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Jednostki i długość `raport.py` robota 02 (notatka wzorcowa z kroku 11).
_UNITS = [_model.Unit(name="main", start=13, end=71)]
_TOTAL = 75


# --- Dane testowe ---

def _template() -> _model.Template:
    """Wczytuje szablon notatki."""
    template = _formats.load_template(os.path.join(_REPO_DIR, "formaty"), "notatka")
    return template


def _example_note() -> str:
    """Zwraca notatkę wzorcową `raport.py`."""
    with open(os.path.join(_REPO_DIR, "tests", "przyklady", "notatki", "raport.py.md"), encoding="utf-8") as file:
        text = file.read()
    return text


# --- Testy ---

def test_example_note_matches_code() -> None:
    """Notatka wzorcowa jest zgodna z kodem: funkcja istnieje, zakres i linie kroków się zgadzają."""
    problems = _note_check.check_note_against_code(_example_note(), _template(), _UNITS, _TOTAL)

    assert problems == []


@pytest.mark.parametrize(
    "old, new, expected",
    [
        ("- `main` (13-71)", "- `glowna` (13-71)", "funkcji `glowna` nie ma w pliku. Funkcje, metody i klasy pliku: `main`."),
        ("- `main` (13-71)", "- `main` (20-71)", "`main` ma w kodzie linie 13-71, a w notatce 20-71."),
        ("(`main`:64)", "(`main`:72)", "linia 72 nie należy do `main` (13-71)."),
        ("(`main`:64)", "(`main`:90)", "linia 90 jest poza plikiem - plik ma 75 linii."),
        ("- `main`:67 -", "- `main`:5 -", "linia 5 nie należy do `main` (13-71)."),
        ("(stała w kodzie, linia 10)", "(stała w kodzie, linia 80)", "linia 80 jest poza plikiem - plik ma 75 linii."),
    ],
    ids=["zmyślona funkcja", "zły zakres funkcji", "krok poza funkcją", "krok poza plikiem", "błąd poza funkcją", "ustawienie poza plikiem"],
)
def test_broken_copies_are_reported(
    old: str,
    new: str,
    expected: str,
) -> None:
    """Zepsuta kopia notatki wzorcowej daje problem z miejscem w notatce i opisem rozbieżności."""
    text = _example_note()
    assert old in text

    problems = _note_check.check_note_against_code(text.replace(old, new, 1), _template(), _UNITS, _TOTAL)

    assert len(problems) == 1
    assert problems[0].endswith(expected)
    assert problems[0].startswith("[")


def test_tolerance_class_short_method_and_non_units() -> None:
    """Zakres z tolerancją 2 linii, klasa i krótka nazwa metody są dobre; odwołanie do nie-jednostki - tylko granice pliku."""
    units = [_model.Unit("Worker.get_data", 10, 20), _model.Unit("Worker.end_process", 22, 30)]
    text = _example_note().replace("- `main` (13-71) - wczytuje wyniki", "- `Worker` (8-30) - klasa robota\\n- `get_data` (9-21) - wczytuje wyniki")
    text = text.replace("(`main`:14)", "(`Worker.get_data`:15)").replace("(`main`:23)", "(`__main__`:31)")
    text = text.replace("(`main`:59)", "(`get_data`:12)").replace("(`main`:64)", "(`end_process`:25)")
    text = text.replace("- `main`:16 -", "- `get_data`:16 -").replace("- `main`:67 -", "- `run.bat`:3 -")

    problems = _note_check.check_note_against_code(text, _template(), units, 40)

    assert problems == []


def test_file_without_units_checks_only_bounds() -> None:
    """Plik bez jednostek (config, skrypt): sprawdzane tylko granice pliku, nazwy funkcji nie."""
    problems = _note_check.check_note_against_code(_example_note(), _template(), [], 60)

    assert problems == [problem for problem in problems if "poza plikiem" in problem]
    assert any("linia 64 jest poza plikiem" in problem for problem in problems)
    assert not any("nie ma w pliku" in problem for problem in problems)


def test_class_without_methods_is_a_unit() -> None:
    """Klasa bez metod (np. wyjątek `class X(Exception): pass`) jest jednostką - jej pozycja w liście funkcji jest dobra."""
    units = _UNITS + [_model.Unit(name="BrakWynikow", start=5, end=6)]
    text = _example_note().replace("- `main` (13-71)", "- `BrakWynikow` (5-6) - wyjątek\n- `main` (13-71)")

    problems = _note_check.check_note_against_code(text, _template(), units, _TOTAL)

    assert problems == []
