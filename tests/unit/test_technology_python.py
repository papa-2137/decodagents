"""Testy technologii Python (`decodagents/technologies/python.py`): wykrycie, źródła, jednostki, punkty wejścia."""

import os

import decodagents.technologies.python as _python


# --- Dane testowe ---

def _example_root() -> str:
    """Zwraca katalog projektu przykładowego Pythona."""
    repo_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    root = os.path.join(repo_dir, "tests", "przyklady", "python")
    return root


def _write(
    root: str,
    path: str,
    text: str,
) -> None:
    """Zapisuje plik projektu (ścieżka względna z `/`)."""
    full_path = os.path.join(root, *path.split("/"))
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8", newline="") as file:
        file.write(text)


# --- Wykrycie i źródła ---

def test_detect_and_is_source() -> None:
    """Projekt z plikiem `.py` jest Pythonem; źródłem są tylko pliki `.py`."""
    technology = _python.PythonTechnology()
    assert technology.detect("r", ["run.bat", "src/a.py"])
    assert not technology.detect("r", ["run.bat", "config.yml"])
    assert technology.is_source("src/Modul.PY")
    assert not technology.is_source("config.yml")


# --- Jednostki ---

def test_units_of_example_worker() -> None:
    """Metody workera mają nazwy `Klasa.metoda` i zakresy linii z pliku."""
    units = _python.PythonTechnology().units(_example_root(), "main.py")
    names = [unit.name for unit in units]
    assert names == [
        "MiniWorker.initialization", "MiniWorker.get_data", "MiniWorker.automation_process",
        "MiniWorker.on_error", "MiniWorker.end_process",
    ]
    assert (units[2].start, units[2].end) == (19, 22)


def test_units_nested_class_async_and_inner_function(
    tmp_path,
) -> None:
    """Klasa zagnieżdżona daje dłuższy przedrostek, `async def` jest jednostką, funkcja wewnętrzna nie."""
    root = str(tmp_path)
    _write(root, "a.py", "class A:\n    class B:\n        def m(self):\n            pass\n\nasync def f():\n    def inner():\n        pass\n    return 1\n")
    units = _python.PythonTechnology().units(root, "a.py")
    assert [(unit.name, unit.start, unit.end) for unit in units] == [("A.B.m", 3, 4), ("f", 6, 9)]


def test_units_with_windows_path_in_plain_string(
    tmp_path,
) -> None:
    """Ścieżka Windows w zwykłym napisie (ostrzeżenie składni) nie przeszkadza w jednostkach."""
    root = str(tmp_path)
    _write(root, "a.py", 'KATALOG = "C:\\dane\\wyjscie"\n\ndef zapisz():\n    return KATALOG\n')
    assert [unit.name for unit in _python.PythonTechnology().units(root, "a.py")] == ["zapisz"]


def test_units_of_file_with_syntax_error_give_no_data(
    tmp_path,
) -> None:
    """Plik z błędem składni (np. `\\U` w zwykłym napisie) daje pustą listę jednostek."""
    root = str(tmp_path)
    _write(root, "a.py", 'KATALOG = "C:\\Users\\robot"\n\ndef zapisz():\n    pass\n')
    assert _python.PythonTechnology().units(root, "a.py") == []


# --- Punkty wejścia ---

def test_entrypoints_of_example() -> None:
    """W projekcie przykładowym punktem wejścia jest `main.py`: z warunku `__main__` i z `run.bat`."""
    root = _example_root()
    files = ["main.py", "run.bat", "src/__init__.py", "src/pomocnik.py", "src/raport.py", "src/wspolne.py", "config.yml"]
    points = _python.PythonTechnology().find_entrypoints(root, files)
    assert [(point.path, point.line, point.reason) for point in points] == [
        ("main.py", 31, 'if __name__ == "__main__"'),
        ("main.py", 1, "uruchamiany z run.bat:3"),
    ]


def test_entrypoints_from_launch_scripts(
    tmp_path,
) -> None:
    """Skrypty uruchamiające: ścieżka z ukośnikami wstecznymi, opcje przed plikiem, `-m pakiet.modul`, plik spoza projektu pominięty."""
    root = str(tmp_path)
    _write(root, "skrypty/start.bat", "@echo off\r\npython -u ..\\src\\narzedzie.py --dzien 1\r\npy -3.12 -m src.zadanie\r\npython C:\\inny\\obcy.py\r\n")
    _write(root, "src/narzedzie.py", "print(1)\n")
    _write(root, "src/zadanie.py", "print(2)\n")
    files = ["skrypty/start.bat", "src/narzedzie.py", "src/zadanie.py"]
    points = _python.PythonTechnology().find_entrypoints(root, files)
    assert [(point.path, point.reason) for point in points] == [
        ("src/narzedzie.py", "uruchamiany z skrypty/start.bat:2"),
        ("src/zadanie.py", "uruchamiany z skrypty/start.bat:3"),
    ]


# --- Odwołania ---

def test_references_of_example() -> None:
    """Mini robot: importy z pakietu `src`, import względny i pakiet zewnętrzny `roboforge`; biblioteka standardowa pominięta."""
    technology = _python.PythonTechnology()
    root = _example_root()
    main = technology.references(root, "main.py")
    assert main.files == ["src/pomocnik.py", "src/raport.py"]
    assert main.packages == ["roboforge"]
    assert technology.references(root, "src/pomocnik.py").files == ["src/wspolne.py"]
    assert technology.references(root, "src/pomocnik.py").packages == []
    assert technology.references(root, "src/raport.py").files == ["src/wspolne.py"]


def test_references_relative_sibling_and_packages(
    tmp_path,
) -> None:
    """Import sąsiada z katalogu pliku, `from . import`, `from ..` o dwa poziomy, import w funkcji, pakiety zewnętrzne raz."""
    root = str(tmp_path)
    _write(root, "app/__init__.py", "")
    _write(root, "app/core/__init__.py", "")
    _write(root, "app/core/a.py", "import b\nfrom . import c, stala\nfrom ..narzedzia import pomoc\nimport os, requests\n\ndef f():\n    import yaml\n    import requests.adapters\n")
    _write(root, "app/core/b.py", "")
    _write(root, "app/core/c.py", "")
    _write(root, "app/narzedzia.py", "")
    references = _python.PythonTechnology().references(root, "app/core/a.py")
    assert references.files == ["app/core/b.py", "app/core/c.py", "app/core/__init__.py", "app/narzedzia.py"]
    assert references.packages == ["requests", "yaml"]


def test_references_of_file_with_syntax_error_give_no_data(
    tmp_path,
) -> None:
    """Plik z błędem składni daje puste odwołania."""
    root = str(tmp_path)
    _write(root, "a.py", "import os\ndef (:\n")
    references = _python.PythonTechnology().references(root, "a.py")
    assert references.files == [] and references.packages == []
