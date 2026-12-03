"""Testy grafu zależności (`decodagents/dependencies.py`): krawędzie, kolejność czytania, zasięgi."""

import os

import pytest

import decodagents.config as _config
import decodagents.dependencies as _dependencies
import decodagents.knowledge as _knowledge
import decodagents.model as _model
import decodagents.scanner as _scanner


_REPO_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# --- Dane testowe ---

def _hook(
    scope: str,
    uses: list[str],
    path: str = "main.py",
) -> _model.Hook:
    """Zwraca punkt frameworka w pliku `path` o zakresie `scope`, używający plików `uses`."""
    hook = _model.Hook(point="p", scope=scope, path=path, unit="W.p", line=1, uses=uses)
    return hook


# --- Krawędzie ---

def test_edges_only_between_robot_source_files() -> None:
    """Krawędzie tylko między plikami kodu robota: bez configu, plików frameworka, odwołań do siebie i spoza listy."""
    files = [
        _model.FileEntry("main.py", "source", 1, references=_model.References(files=["a.py", "fw/x.py", "main.py", "brak.py"])),
        _model.FileEntry("a.py", "source", 1),
        _model.FileEntry("fw/x.py", "source", 1, is_framework=True, references=_model.References(files=["a.py"])),
        _model.FileEntry("config.yml", "config", 1),
    ]

    graph = _dependencies.edges(files)

    assert graph == {"main.py": ["a.py"], "a.py": []}


# --- Kolejność czytania ---

@pytest.mark.parametrize(
    "graph, starts, expected",
    [
        ({"m": ["a", "b"], "a": ["c"], "b": ["c"], "c": []}, ["m"], ["m", "a", "c", "b"]),
        ({"m": ["a"], "a": ["m"]}, ["m"], ["m", "a"]),
        ({"m": [], "n": ["a"], "a": []}, ["n", "m"], ["n", "a", "m"]),
        ({"m": [], "z": [], "b": []}, ["m"], ["m", "b", "z"]),
        ({"m": ["a"], "a": []}, [], ["a", "m"]),
        ({"m": []}, ["m", "m"], ["m"]),
    ],
    ids=["w głąb", "cykl", "kilka wejść", "nieosiągalne na końcu", "bez wejść", "powtórzone wejście"],
)
def test_reading_order(
    graph: dict[str, list[str]],
    starts: list[str],
    expected: list[str],
) -> None:
    """Od punktów wejścia w głąb, bez powtórzeń; reszta alfabetycznie na końcu."""
    entrypoints = [_model.EntryPoint(path=path, line=1, reason="test") for path in starts]

    order = _dependencies.reading_order(graph, entrypoints)

    assert order == expected


# --- Zasięgi ---

@pytest.mark.parametrize(
    "hooks, expected",
    [
        ([_hook("transakcja", ["a"])], {"main.py": "transakcja", "a": "transakcja", "b": "brak", "c": "transakcja"}),
        ([_hook("przebieg", ["b"]), _hook("transakcja", ["a"])], {"main.py": "oba", "a": "transakcja", "b": "przebieg", "c": "transakcja"}),
        ([_hook("przebieg", ["c"]), _hook("transakcja", ["a"])], {"main.py": "oba", "a": "transakcja", "b": "brak", "c": "oba"}),
        ([_hook("błąd", ["b"])], {"main.py": "transakcja", "a": "brak", "b": "transakcja", "c": "brak"}),
        ([_hook("inny", ["a"])], {"main.py": "brak", "a": "brak", "b": "brak", "c": "brak"}),
        ([], {"main.py": "brak", "a": "brak", "b": "brak", "c": "brak"}),
    ],
    ids=["transakcja w głąb", "przebieg i transakcja", "wspólny moduł", "błąd jak transakcja", "nieznany zakres", "bez frameworka"],
)
def test_scopes(
    hooks: list[_model.Hook],
    expected: dict[str, str],
) -> None:
    """Zasięg od plików używanych przez metody punktów i ich odwołań; plik z punktami ma zasięg swoich punktów."""
    graph = {"main.py": ["a", "b"], "a": ["c"], "b": [], "c": []}

    result = _dependencies.scopes(graph, hooks)

    assert result == expected


# --- Mapa projektu ---

def test_example_project_scopes_and_reading_order() -> None:
    """Mini robot: pomocnik → transakcja, raport → przebieg, wspolne → oba; czytanie od `main.py`."""
    config = _config.load_config(os.path.join(_REPO_DIR, "config.yaml"))
    knowledge = _knowledge.load_knowledge(
        os.path.join(_REPO_DIR, "wiedza"), os.path.join(_REPO_DIR, "zespol", "wiedza"), os.path.join(_REPO_DIR, "formaty"),
    )
    root = os.path.join(_REPO_DIR, "tests", "przyklady", "python")

    project_map = _scanner.build_project_map(config, root, knowledge, os.path.join(root, "..", "poza"))

    assert {entry.path: entry.scope for entry in project_map.files} == {
        "config.yml": "brak",
        "main.py": "oba",
        "run.bat": "brak",
        "src/__init__.py": "brak",
        "src/pomocnik.py": "transakcja",
        "src/raport.py": "przebieg",
        "src/wspolne.py": "oba",
    }
    assert project_map.reading_order[0] == "main.py"
    assert project_map.reading_order[-1] == "src/__init__.py"
    assert sorted(project_map.reading_order) == ["main.py", "src/__init__.py", "src/pomocnik.py", "src/raport.py", "src/wspolne.py"]
