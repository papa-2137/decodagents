"""Testy mapy projektu w Markdown (`decodagents/map_report.py`)."""

import os
import re

import decodagents.config as _config
import decodagents.formats as _formats
import decodagents.knowledge as _knowledge
import decodagents.map_report as _map_report
import decodagents.model as _model
import decodagents.scanner as _scanner


_REPO_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# --- Dane testowe ---

def _map_text(
    root: str,
) -> tuple[str, _model.Template]:
    """Skanuje projekt z configiem i wiedzą repo; zwraca tekst mapy i szablon `mapa`."""
    config = _config.load_config(os.path.join(_REPO_DIR, "config.yaml"))
    knowledge = _knowledge.load_knowledge(
        os.path.join(_REPO_DIR, "wiedza"), os.path.join(_REPO_DIR, "zespol", "wiedza"), os.path.join(_REPO_DIR, "formaty"),
    )
    project_map = _scanner.build_project_map(config, root, knowledge, os.path.join(root, "..", "poza"))
    template = _formats.load_template(os.path.join(_REPO_DIR, "formaty"), "mapa")
    text = _map_report.map_markdown(project_map, knowledge, template, "2026-12-03 15:00")
    result = (text, template)
    return result


def _write(
    root: str,
    path: str,
    text: str,
) -> None:
    """Zapisuje plik projektu (ścieżka względna z `/`), tworząc katalogi."""
    full_path = os.path.join(root, *path.split("/"))
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8", newline="") as file:
        file.write(text)


# --- Mapa ---

def test_example_map_has_correct_form_and_content() -> None:
    """Mapa mini robota: forma według szablonu, nagłówek, punkty, zasięgi, kolejność, wiedza z liniami."""
    text, template = _map_text(os.path.join(_REPO_DIR, "tests", "przyklady", "python"))

    assert _formats.check_form(text, template, "") == []
    assert text.startswith("# python - mapa projektu\n\nWygenerowano: 2026-12-03 15:00\n")
    assert "Framework: roboforge.md" in text
    assert "- `main.py`:31 - if __name__ == \"__main__\"" in text
    assert "- `automation_process` - zakres: transakcja - `main.py`:19 - `MiniWorker.automation_process` - używa: `src/pomocnik.py`" in text
    assert "- `src/raport.py` - przebieg" in text
    assert "- `src/wspolne.py` - oba" in text
    assert "1. `main.py`" in text
    assert "- `main.py` - `roboforge.md` (framework) - linie: 3, 4, 5" in text
    assert re.search(r"\nsrc/\n  __init__\.py  \[source, 0 B, zasięg: brak\]\n  pomocnik\.py  \[source, \d+ B, zasięg: transakcja\]\n", text)
    assert "## Pominięte i sekrety\nBrak.\n" in text


def test_map_of_robot_without_framework_and_with_secret(
    tmp_path,
) -> None:
    """Robot bez frameworka: bez zasięgów i punktów frameworka; sekret tylko z nazwą i rozmiarem."""
    root = str(tmp_path / "robot")
    _write(root, "skrypt.py", "import os\n\n\nif __name__ == \"__main__\":\n    print(os.getcwd())\n")
    _write(root, "certs/klucz.pfx", "TAJNE")

    text, template = _map_text(root)

    assert _formats.check_form(text, template, "") == []
    assert "Framework: brak" in text
    assert "## Punkty frameworka\nBrak.\n" in text
    assert "## Zasięgi\nBrak.\n" in text
    assert "- `certs/klucz.pfx` - sekret: tylko nazwa i rozmiar (5 B)" in text
    assert "TAJNE" not in text
