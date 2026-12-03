"""Testy struktur danych (`decodagents/model.py`): wartości domyślne i niezależność list."""

import decodagents.model as _model


# --- Mapa projektu ---

def test_file_entry_defaults() -> None:
    """Plik bez danych ze skanera ma puste listy, brak technologii i zasięg `brak`."""
    entry = _model.FileEntry(path="src/reguly.py", role="source", size=1200)
    assert entry.technology == ""
    assert entry.is_framework is False
    assert entry.units == []
    assert entry.references.files == []
    assert entry.references.packages == []
    assert entry.knowledge == []
    assert entry.scope == "brak"


def test_default_lists_are_not_shared() -> None:
    """Każdy obiekt ma własne listy domyślne."""
    first = _model.FileEntry(path="a.py", role="source", size=1)
    second = _model.FileEntry(path="b.py", role="source", size=1)
    first.units.append(_model.Unit(name="main", start=1, end=5))
    first.references.files.append("b.py")
    assert second.units == []
    assert second.references.files == []


def test_project_map_with_files_and_hooks() -> None:
    """Mapa projektu przechowuje pliki, punkty wejścia, punkty frameworka i kolejność czytania."""
    project = _model.ProjectMap(name="03_robot_transakcje", root="C:/roboty/03")
    project.files.append(_model.FileEntry(path="main.py", role="source", size=4000, technology="python"))
    project.entrypoints.append(_model.EntryPoint(path="main.py", line=114, reason='if __name__ == "__main__"'))
    project.hooks.append(
        _model.Hook(point="automation_process", scope="transakcja", path="main.py", unit="ObslugaZgloszen.automation_process", line=57)
    )
    project.reading_order.append("main.py")
    other = _model.ProjectMap(name="02", root="C:/roboty/02")
    assert project.technology == ""
    assert project.framework == ""
    assert project.hooks[0].scope == "transakcja"
    assert other.files == [] and other.hooks == [] and other.entrypoints == [] and other.reading_order == []


def test_plan_defaults() -> None:
    """Plan z samym podsumowaniem ma puste wskazówki, dodatkową wiedzę i tekst."""
    plan = _model.Plan(summary="Robot obsługuje zgłoszenia.")
    plan.extra_knowledge["omni.md"] = ["src/omni_page.py"]
    assert plan.hints == {}
    assert plan.text == ""
    assert _model.Plan(summary="x").extra_knowledge == {}
