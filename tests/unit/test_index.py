"""Testy `index.md` (`index.py`) na mini robocie z `tests/przyklady/python`."""

import os

import decodagents.formats as _formats
import decodagents.graph as _graph
import decodagents.index as _index
import decodagents.model as _model
import tests.unit.test_analyst as _test_analyst
import tests.unit.test_graph as _test_graph


_REPO_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# --- Dane testowe ---

def _template(
    name: str,
) -> _model.Template:
    """Wczytuje szablon z `formaty/` repozytorium."""
    template = _formats.load_template(os.path.join(_REPO_DIR, "formaty"), name)
    return template


def _index_text(
    tmp_path,
    project_plan: _model.Plan | None,
) -> str:
    """Składa `index.md` mini robota: notatki dla `main.py` i `src/pomocnik.py`, `src/raport.py` bez notatki, `run.bat` z problemem formy."""
    project_map = _graph.scan(_test_graph._EXAMPLE, _test_graph._context_for(str(tmp_path)))
    outcomes = {
        "main.py": _model.NoteOutcome(path="main.py", note="notatki/main.py.md"),
        "src/pomocnik.py": _model.NoteOutcome(path="src/pomocnik.py", note="notatki/src/pomocnik.py.md", remarks=["[Cel] brak"]),
        "src/raport.py": _model.NoteOutcome(path="src/raport.py", error="LlmError: serwer nie odpowiada"),
        "run.bat": _model.NoteOutcome(path="run.bat", note="notatki/run.bat.md", problems=["[Cel] pusta"]),
    }
    note_texts = {path: _test_analyst.GOOD_NOTE for path, outcome in outcomes.items() if outcome.note}
    output_files = [{"plik": "dane.md", "sciezka": "dane.md", "kiedy": "Skąd robot bierze dane."}]
    text = _index.index_markdown(
        project_map,
        project_plan,
        outcomes,
        note_texts,
        output_files,
        _template("notatka"),
        _template("index"),
        "2026-12-03 21:10",
    )
    return text


# --- Dokument ---

def test_index_has_form_head_and_project_facts(
    tmp_path,
) -> None:
    """Indeks ma formę z szablonu, nagłówek z technologią i frameworkiem, podsumowanie planu, punkty wejścia i frameworka."""
    text = _index_text(tmp_path, _model.Plan(summary="Mini robot liczy zamówienia."))

    assert _formats.check_form(text, _template("index"), "") == []
    assert text.startswith("# python - mapa notatek\n\nWygenerowano: 2026-12-03 21:10\nTechnologia: python\nFramework: roboforge.md\n")
    assert "Katalog `_robocze/` zawiera pliki diagnostyczne" in text
    assert "## O projekcie\nMini robot liczy zamówienia.\n" in text
    assert '- `main.py`:31 - if __name__ == "__main__"' in text
    assert "- `automation_process` - zakres: transakcja - `main.py`:19" in text
    assert "- [dane.md](dane.md) - Skąd robot bierze dane." in text


def test_index_reading_order_notes_and_coverage(
    tmp_path,
) -> None:
    """Kolejność czytania tylko z plikami z notatką (wg mapy); spis notatek z pierwszym zdaniem celu; pokrycie z brakami i pustym plikiem."""
    text = _index_text(tmp_path, _model.Plan(summary="Mini robot."))

    assert "## Kolejność czytania\n1. [main.py](notatki/main.py.md)\n2. [src/pomocnik.py](notatki/src/pomocnik.py.md)\n3. [run.bat](notatki/run.bat.md)\n" in text
    assert "- [main.py](notatki/main.py.md) - Liczy kwotę jednego zamówienia w transakcji." in text
    assert "- `src/raport.py` - brak notatki: LlmError: serwer nie odpowiada" in text
    assert "- `run.bat` - notatka z problemami formy lub zgodności z kodem: 1" in text
    assert "- `src/pomocnik.py` - uwagi recenzenta po ostatniej recenzji: 1" in text
    assert "- `src/__init__.py` - pusty plik - bez notatki" in text
    assert "src/\n  __init__.py  [source, 0 B" in text


def test_index_without_plan_has_placeholder_summary(
    tmp_path,
) -> None:
    """Bez planu sekcja „O projekcie” dostaje zdanie zastępcze, a forma zostaje dobra."""
    text = _index_text(tmp_path, None)

    assert _formats.check_form(text, _template("index"), "") == []
    assert "Podsumowanie projektu niedostępne" in text


# --- Części ---

def test_first_sentence() -> None:
    """Pierwsze zdanie do kropki ze spacją; kropka w nazwie pliku nie kończy zdania; tekst bez kropki - cały."""
    assert _index.first_sentence("Liczy kwotę.\nDrugie zdanie.") == "Liczy kwotę."
    assert _index.first_sentence("Czyta `config.yml` i loguje. Potem koniec.") == "Czyta `config.yml` i loguje."
    assert _index.first_sentence("Bez kropki") == "Bez kropki"


def test_output_files_with_when_to_read(
    tmp_path,
) -> None:
    """Pliki wyniku: z katalogu głównego, bez `index.md` i katalogów, opis z „kiedy czytać” szablonu; plik bez szablonu - opis ogólny."""
    for name in ("index.md", "dane.md", "AGENTS.md"):
        (tmp_path / name).write_text("x", encoding="utf-8")
    os.makedirs(tmp_path / "notatki")

    files = _index._output_files(str(tmp_path), os.path.join(_REPO_DIR, "formaty"))

    assert [item["plik"] for item in files] == ["AGENTS.md", "dane.md"]
    assert files[1]["kiedy"].startswith("Skąd robot bierze dane")
    assert files[0]["kiedy"] == "plik wyniku"


def test_team_prompt_in_output_files_has_its_own_description(
    tmp_path,
) -> None:
    """Prompt zespołu w spisie plików wyniku ma stały opis, a nie opis ogólny."""
    (tmp_path / "AGENTS.md").write_text("x", encoding="utf-8")

    files = _index._output_files(str(tmp_path), os.path.join(_REPO_DIR, "formaty"), "AGENTS.md")

    assert files[0]["kiedy"].startswith("Zasady pracy na tych notatkach")
