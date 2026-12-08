"""Testy `decodagents/technologies/python.py`: wykrycie Pythona, źródła, jednostki z liniami i punkty wejścia."""

import os
import warnings

import pytest

import decodagents.technologies.python as _python


# --- Pomocniki ---

def write_project_file(
    project_root: str,
    relative_path: str,
    file_text: str,
) -> None:
    """Zapisuje plik robota pod ścieżką względną z `/` (UTF-8, końce linii bez zmian), tworząc brakujące podkatalogi."""
    # Pełna ścieżka pliku i brakujące podkatalogi.
    file_path = os.path.join(project_root, *relative_path.split("/"))
    os.makedirs(os.path.dirname(file_path), exist_ok=True)

    # Zapis tekstu bez zamiany końców linii.
    with open(file_path, "w", encoding="utf-8", newline="") as written_file:
        written_file.write(file_text)


def make_example_python() -> _python.Python:
    """Tworzy technologię dla projektu przykładowego `tests/przyklady/python/` z jego listą plików."""
    # Katalog projektu przykładowego i jego pliki (ścieżki względne z `/`).
    repo_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    example_root = os.path.join(repo_dir, "tests", "przyklady", "python")
    example_files_lst = ["main.py", "run.bat", "src/__init__.py", "src/pomocnik.py", "src/raport.py", "src/wspolne.py", "config.yml"]

    # Technologia dla projektu przykładowego.
    technology = _python.Python(example_root, example_files_lst)

    return technology


# --- Wykrycie i źródła ---

def test_detect_is_true_only_with_python_file() -> None:
    """Projekt z plikiem `.py` jest Pythonem, a projekt tylko ze skryptem i konfiguracją nie."""
    # Dwie technologie: dla projektu z kodem Pythona i bez niego.
    files_with_python_lst = ["run.bat", "src/a.py"]
    files_without_python_lst = ["run.bat", "config.yml"]
    with_python = _python.Python("/robot", files_with_python_lst)
    without_python = _python.Python("/robot", files_without_python_lst)

    # Wykrycie Pythona tylko w pierwszym projekcie.
    assert with_python.detect()
    assert not without_python.detect()


def test_is_source_accepts_py_extension_in_any_case() -> None:
    """Źródłem są pliki `.py` (także `.PY`), a konfiguracja i skrypty nie."""
    # Technologia bez znaczenia listy plików dla `is_source`.
    no_files_lst = []
    technology = _python.Python("/robot", no_files_lst)

    # Sprawdzenie plików różnych rodzajów.
    assert technology.is_source("src/Modul.PY")
    assert not technology.is_source("config.yml")
    assert not technology.is_source("run.bat")


# --- Jednostki ---

def test_find_units_of_example_worker() -> None:
    """Klasa workera i jej metody (`Klasa.metoda`) mają zakresy linii zgodne z plikiem."""
    # Jednostki pliku `main.py` projektu przykładowego.
    units_lst = make_example_python().find_units("main.py")

    # Nazwy w kolejności występowania w pliku i zakres jednej metody.
    unit_names_lst = [unit.unit_name for unit in units_lst]
    expected_names_lst = [
        "MiniWorker",
        "MiniWorker.initialization",
        "MiniWorker.get_data",
        "MiniWorker.automation_process",
        "MiniWorker.on_error",
        "MiniWorker.end_process",
    ]
    assert unit_names_lst == expected_names_lst
    assert (units_lst[3].start_line, units_lst[3].end_line) == (19, 22)


def test_find_units_nested_class_async_function_and_inner_function(tmp_path) -> None:
    """Klasa (także zagnieżdżona) jest jednostką i przedrostkiem metod, `async def` jest jednostką, a funkcja wewnętrzna nie."""
    # Plik z klasą zagnieżdżoną, funkcją asynchroniczną i funkcją wewnątrz funkcji.
    project_root = str(tmp_path)
    code_text = "class A:\n    class B:\n        def m(self):\n            pass\n\nasync def f():\n    def inner():\n        pass\n    return 1\n"
    write_project_file(project_root, "a.py", code_text)

    # Jednostki pliku.
    files_lst = ["a.py"]
    units_lst = _python.Python(project_root, files_lst).find_units("a.py")

    # Cztery jednostki z zakresami linii, bez funkcji wewnętrznej.
    unit_ranges_lst = [(unit.unit_name, unit.start_line, unit.end_line) for unit in units_lst]
    assert unit_ranges_lst == [("A", 1, 4), ("A.B", 2, 4), ("A.B.m", 3, 4), ("f", 6, 9)]


def test_find_units_starts_at_def_line_not_at_decorator(tmp_path) -> None:
    """Zakres funkcji z dekoratorem zaczyna się w linii `def`, a nie w linii dekoratora."""
    # Funkcja z dekoratorem w linii 3.
    project_root = str(tmp_path)
    write_project_file(project_root, "a.py", "import functools\n\n@functools.cache\ndef f():\n    return 1\n")

    # Jednostki pliku.
    files_lst = ["a.py"]
    units_lst = _python.Python(project_root, files_lst).find_units("a.py")

    # Zakres od linii `def` do końca ciała.
    assert [(unit.unit_name, unit.start_line, unit.end_line) for unit in units_lst] == [("f", 4, 5)]


def test_find_units_silences_syntax_warning_of_windows_path(tmp_path) -> None:
    """Ścieżka Windows w zwykłym napisie (ostrzeżenie składni) nie przeszkadza w znalezieniu jednostek, także gdy ostrzeżenia są błędami."""
    # Plik z nieprawidłową sekwencją `\d` w zwykłym napisie.
    project_root = str(tmp_path)
    write_project_file(project_root, "a.py", 'KATALOG = "C:\\dane\\wyjscie"\n\ndef zapisz():\n    return KATALOG\n')

    # Jednostki pliku z ostrzeżeniami zamienionymi na błędy: bez wyciszenia w kodzie plik uznano by za błędny.
    files_lst = ["a.py"]
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        units_lst = _python.Python(project_root, files_lst).find_units("a.py")

    # Funkcja jest znaleziona.
    assert [unit.unit_name for unit in units_lst] == ["zapisz"]


@pytest.mark.parametrize(
    "relative_path, file_text",
    [
        ("a.py", 'KATALOG = "C:\\Users\\robot"\n\ndef zapisz():\n    pass\n'),
        ("b.py", "def (:\n"),
        ("c.py", "x = 1\x00\n"),
        ("brak.py", None),
    ],
    ids=["sekwencja \\U", "błąd składni", "znak null", "brak pliku"],
)
def test_find_units_of_broken_or_missing_file_gives_no_data(
    tmp_path,
    relative_path: str,
    file_text: str | None,
) -> None:
    """Plik z błędem składni, ze znakiem null albo nieistniejący daje pustą listę jednostek, a nie wyjątek."""
    # Plik robota (poza przypadkiem braku pliku) i technologia dla niego.
    project_root = str(tmp_path)
    if file_text is not None:
        write_project_file(project_root, relative_path, file_text)
    files_lst = [relative_path]
    technology = _python.Python(project_root, files_lst)

    # Brak danych zamiast wyjątku.
    assert technology.find_units(relative_path) == []


# --- Punkty wejścia ---

def test_find_entrypoints_of_example() -> None:
    """W projekcie przykładowym punktem wejścia jest `main.py`: z bloku `__main__` i z wywołania w `run.bat`."""
    # Punkty wejścia projektu przykładowego.
    entrypoints_lst = make_example_python().find_entrypoints()

    # Dwa punkty dla jednego pliku, z numerami linii w opisach powodów.
    entrypoints_pairs_lst = [(entrypoint.relative_path, entrypoint.reason) for entrypoint in entrypoints_lst]
    assert entrypoints_pairs_lst == [
        ("main.py", 'blok if __name__ == "__main__" (linia 31)'),
        ("main.py", "uruchamiany ze skryptu run.bat (linia 3)"),
    ]


def test_find_entrypoints_from_launch_scripts(tmp_path) -> None:
    """Skrypt uruchamiający: ścieżka z ukośnikami wstecznymi, opcje przed plikiem, `-m pakiet.modul`; plik spoza projektu pominięty."""
    # Skrypt w podkatalogu z trzema wywołaniami Pythona (końce linii Windows) i dwa pliki Pythona projektu.
    project_root = str(tmp_path)
    launcher_text = "@echo off\r\npython -u ..\\src\\narzedzie.py --dzien 1\r\npy -3.12 -m src.zadanie\r\npython C:\\inny\\obcy.py\r\n"
    write_project_file(project_root, "skrypty/start.bat", launcher_text)
    write_project_file(project_root, "src/narzedzie.py", "print(1)\n")
    write_project_file(project_root, "src/zadanie.py", "print(2)\n")
    files_lst = ["skrypty/start.bat", "src/narzedzie.py", "src/zadanie.py"]

    # Punkty wejścia projektu.
    entrypoints_lst = _python.Python(project_root, files_lst).find_entrypoints()

    # Dwa pliki z projektu, z numerami linii skryptu; wywołanie pliku spoza projektu pominięte.
    entrypoints_pairs_lst = [(entrypoint.relative_path, entrypoint.reason) for entrypoint in entrypoints_lst]
    assert entrypoints_pairs_lst == [
        ("src/narzedzie.py", "uruchamiany ze skryptu skrypty/start.bat (linia 2)"),
        ("src/zadanie.py", "uruchamiany ze skryptu skrypty/start.bat (linia 3)"),
    ]


@pytest.mark.parametrize(
    "code_text, expected_lines_lst",
    [
        ('if __name__ == "__main__":\n    run()\n', [1]),
        ("x = 1\n\nif __name__ == '__main__':\n    run()\n", [3]),
        ('def f():\n    if __name__ == "__main__":\n        run()\n', []),
        ('if __name__ != "__main__":\n    run()\n', []),
        ('if __name__ == "inna":\n    run()\n', []),
        ('if nazwa == "__main__":\n    run()\n', []),
        ('if __name__ == "__main__" and flaga:\n    run()\n', []),
    ],
    ids=["podwójny cudzysłów", "pojedynczy cudzysłów", "wewnątrz funkcji", "różne od", "inna wartość", "inna zmienna", "dodatkowy warunek"],
)
def test_find_entrypoints_recognizes_only_module_level_main_check(
    tmp_path,
    code_text: str,
    expected_lines_lst: list[int],
) -> None:
    """Punktem wejścia jest tylko blok `if __name__ == "__main__":` na poziomie modułu, z numerem jego linii."""
    # Plik robota z kodem z przypadku testowego.
    project_root = str(tmp_path)
    write_project_file(project_root, "a.py", code_text)

    # Punkty wejścia projektu.
    files_lst = ["a.py"]
    entrypoints_lst = _python.Python(project_root, files_lst).find_entrypoints()

    # Numery linii z opisów powodów to numery linii bloków `__main__`.
    expected_reasons_lst = [f'blok if __name__ == "__main__" (linia {line_number})' for line_number in expected_lines_lst]
    assert [entrypoint.reason for entrypoint in entrypoints_lst] == expected_reasons_lst


def test_find_entrypoints_skips_broken_missing_and_unreadable_files(tmp_path) -> None:
    """Plik z błędem składni, brakujący plik Pythona i brakujący skrypt nie dają punktów wejścia ani wyjątku."""
    # Plik z błędem składni; brakujące są drugi plik Pythona i skrypt z listy plików.
    project_root = str(tmp_path)
    write_project_file(project_root, "zly.py", 'if __name__ == "__main__":\n    def (:\n')
    files_lst = ["zly.py", "brak.py", "brak.bat"]

    # Punkty wejścia projektu.
    entrypoints_lst = _python.Python(project_root, files_lst).find_entrypoints()

    # Brak danych zamiast wyjątku.
    assert entrypoints_lst == []
