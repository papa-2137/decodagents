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
