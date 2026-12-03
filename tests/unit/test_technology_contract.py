"""Test kontraktu technologii (`decodagents/technologies/`): każda technologia z projektem przykładowym.

Test jest sparametryzowany po słowniku technologii i uruchamia technologię, która ma projekt
przykładowy w `tests/przyklady/<technologia>/`; pozostałe są pomijane (reguła 6 testów w `AGENTS.md`).
"""

import os

import pytest

import decodagents.files as _files
import decodagents.knowledge as _knowledge
import decodagents.model as _model
import decodagents.technologies as _technologies
import decodagents.technologies.base as _base


# Technologie z projektem przykładowym, których metody wymagane jeszcze nie powstały.
_NOT_YET = []


# --- Dane testowe ---

def _repo_dir() -> str:
    """Zwraca katalog główny repozytorium."""
    repo_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return repo_dir


def _example_root(
    name: str,
) -> str:
    """Zwraca katalog projektu przykładowego technologii."""
    root = os.path.join(_repo_dir(), "tests", "przyklady", name)
    return root


def _project_files(
    root: str,
) -> list[str]:
    """Zwraca pliki projektu jako ścieżki względne z `/`, bez `__pycache__`."""
    files = []
    for directory, dirs, names in os.walk(root):
        dirs[:] = sorted(name for name in dirs if name != "__pycache__")
        for name in sorted(names):
            files.append(os.path.relpath(os.path.join(directory, name), root).replace(os.sep, "/"))
    return files


def _framework_points() -> list[_model.ExtensionPoint]:
    """Zwraca punkty rozszerzenia wszystkich frameworków z przykładowej bazy wiedzy."""
    knowledge = _knowledge.load_knowledge(
        os.path.join(_repo_dir(), "wiedza"), os.path.join(_repo_dir(), "zespol", "wiedza"), os.path.join(_repo_dir(), "formaty"),
    )
    points = [point for item in knowledge for point in item.extension_points]
    return points


# --- Kontrakt ---

@pytest.mark.parametrize("name", sorted(_technologies.TECHNOLOGIES))
def test_technology_contract(
    name: str,
) -> None:
    """Technologia spełnia kontrakt na swoim projekcie przykładowym."""
    root = _example_root(name)
    if not os.path.isdir(root):
        pytest.skip(f"brak projektu przykładowego tests/przyklady/{name}/")
    technology = _technologies.TECHNOLOGIES[name]()
    files = _project_files(root)
    assert technology.name == name
    if name in _NOT_YET:
        with pytest.raises(NotImplementedError):
            technology.detect(root, files)
        return

    assert technology.detect(root, files)
    sources = [path for path in files if technology.is_source(path)]
    assert sources
    entrypoints = technology.find_entrypoints(root, files)
    assert entrypoints
    assert all(point.path in files and point.line >= 1 for point in entrypoints)
    for path in sources:
        text = _files.read_text_safe(os.path.join(root, *path.split("/")))
        line_count = len(text.split("\n"))
        assert all(1 <= unit.start <= unit.end <= line_count for unit in technology.units(root, path)), path
        assert set(technology.references(root, path).files) <= set(files), path
        prepared = technology.prepare_code(root, path, text)
        assert isinstance(prepared, str) and (prepared.strip() or not text.strip()), path
    for hook in technology.find_hooks(root, files, _framework_points()):
        assert hook.path in files and hook.line >= 1
        assert set(hook.uses) <= set(files)


# --- Klasa bazowa i wykrycie ---

def test_base_optional_methods_give_no_data() -> None:
    """Metody opcjonalne klasy bazowej odpowiadają „brak danych”, a kod dostaje numery linii."""
    technology = _base.Technology()
    assert technology.units("r", "a.py") == []
    assert technology.references("r", "a.py") == _model.References()
    assert technology.find_hooks("r", ["a.py"], []) == []
    assert technology.prepare_code("r", "a.py", "x = 1\ny = 2\n") == "1 | x = 1\n2 | y = 2"


def test_base_required_methods_raise() -> None:
    """Metody wymagane klasy bazowej rzucają `NotImplementedError`."""
    technology = _base.Technology()
    with pytest.raises(NotImplementedError):
        technology.detect("r", [])
    with pytest.raises(NotImplementedError):
        technology.is_source("a.py")
    with pytest.raises(NotImplementedError):
        technology.find_entrypoints("r", [])


def test_detect_technology_skips_unimplemented(
    monkeypatch,
) -> None:
    """Wykrycie zwraca pierwszą technologię, która rozpozna projekt; puste klasy są pomijane."""

    class _Unimplemented(_base.Technology):
        name = "pusta"

    class _No(_base.Technology):
        name = "nie"

        def detect(
            self,
            root: str,
            files: list[str],
        ) -> bool:
            """Nigdy nie rozpoznaje projektu."""
            return False

    class _Yes(_base.Technology):
        name = "tak"

        def detect(
            self,
            root: str,
            files: list[str],
        ) -> bool:
            """Zawsze rozpoznaje projekt."""
            return True

    monkeypatch.setattr(_technologies, "TECHNOLOGIES", {"pusta": _Unimplemented, "nie": _No, "tak": _Yes})
    assert _technologies.detect_technology("r", []).name == "tak"
    monkeypatch.setattr(_technologies, "TECHNOLOGIES", {"pusta": _Unimplemented, "nie": _No})
    assert _technologies.detect_technology("r", []) is None
