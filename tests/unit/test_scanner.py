"""Testy skanera (`decodagents/scanner.py`): lista plików bez śmieci i role plików."""

import os

import pytest

import decodagents.model as _model
import decodagents.output as _output
import decodagents.scanner as _scanner
import decodagents.technologies.python as _python


# --- Dane testowe ---

def _scan() -> _model.ScanConfig:
    """Zwraca ustawienia skanera jak w `config.yaml`, w skróconej postaci."""
    scan = _model.ScanConfig(
        secret_files=["*.pfx", ".env*"],
        secret_values=[],
        ignore=["venv", ".git", "__pycache__", "dev_agents_doc", "*.pyc"],
        roles={
            "dependency": ["requirements*.txt", "pyproject.toml"],
            "launch": ["*.bat", "*.ps1"],
            "config": ["*.yml", "*.json", "*.toml"],
            "doc": ["*.md", "*.txt"],
        },
    )
    return scan


def _write(
    root: str,
    path: str,
    text: str = "x",
) -> None:
    """Zapisuje plik projektu (ścieżka względna z `/`), tworząc katalogi."""
    full_path = os.path.join(root, *path.split("/"))
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8", newline="") as file:
        file.write(text)


def _list(
    root: str,
    output_dir: str = "",
) -> list[str]:
    """Woła `list_files` z ustawieniami testowymi; domyślny katalog wyników leży poza projektem."""
    files = _scanner.list_files(root, _scan(), output_dir or os.path.join(root, "..", "poza"))
    return files


# --- Lista plików ---

def test_files_are_relative_sorted_with_slash(
    tmp_path,
) -> None:
    """Ścieżki są względne od katalogu robota, z `/`, posortowane."""
    root = str(tmp_path)
    for path in ["main.py", "src/b.py", "src/a.py", "src/pod/c.py"]:
        _write(root, path)

    files = _list(root)

    assert files == ["main.py", "src/a.py", "src/b.py", "src/pod/c.py"]


def test_ignored_names_are_skipped(
    tmp_path,
) -> None:
    """Katalogi i pliki o nazwach z `ignore` (także wzorce i inna wielkość liter) są pomijane."""
    root = str(tmp_path)
    for path in ["main.py", "venv/lib/x.py", "VENV/y.py", ".git/config", "src/__pycache__/a.pyc", "src/b.pyc", "dev_agents_doc/notatka.md"]:
        _write(root, path)

    files = _list(root)

    assert files == ["main.py"]


def test_directory_with_pyvenv_cfg_is_skipped(
    tmp_path,
) -> None:
    """Katalog z `pyvenv.cfg` jest pomijany niezależnie od nazwy (robot 01 ma `test-venv`)."""
    root = str(tmp_path)
    _write(root, "main.py")
    _write(root, "test-venv/pyvenv.cfg", "home = C:\\Python")
    _write(root, "test-venv/Lib/site-packages/pakiet.py")

    files = _list(root)

    assert files == ["main.py"]


def test_output_directories_are_skipped(
    tmp_path,
) -> None:
    """Katalog wyników (z `output_dir`, także bez znacznika) i każdy katalog ze znacznikiem są pomijane."""
    root = str(tmp_path)
    _write(root, "main.py")
    _write(root, "decodagents_notes/index.md")
    _write(root, "stare_wyniki/" + _output.MARKER_FILE, "")
    _write(root, "stare_wyniki/index.md")

    files = _list(root, os.path.join(root, "decodagents_notes"))

    assert files == ["main.py"]


# --- Role plików ---

@pytest.mark.parametrize(
    "path, role",
    [
        ("main.py", "source"),
        ("src/reguly.py", "source"),
        ("requirements.txt", "dependency"),
        ("requirements-dev.txt", "dependency"),
        ("pyproject.toml", "dependency"),
        ("run.bat", "launch"),
        ("RUN.BAT", "launch"),
        ("config.yml", "config"),
        ("resources/mapa.json", "config"),
        ("README.md", "doc"),
        ("notatki.txt", "doc"),
        ("certs/client.pfx", "secret"),
        (".env", "secret"),
        (".env.local", "secret"),
        ("dane/wejscie/zgloszenia.csv", "other"),
        ("logs/robot.log", "other"),
    ],
)
def test_roles(
    tmp_path,
    path: str,
    role: str,
) -> None:
    """Rola pliku: secret, source, dependency, launch, config, doc, other - pierwsze trafienie."""
    root = str(tmp_path)
    _write(root, path)

    entries = _scanner.file_entries(root, [path], _scan(), _python.PythonTechnology())

    assert entries[0].role == role


def test_source_has_technology_and_size(
    tmp_path,
) -> None:
    """Plik kodu ma nazwę technologii i rozmiar; plik niebędący kodem ma pustą technologię."""
    root = str(tmp_path)
    _write(root, "main.py", "print(1)\n")
    _write(root, "config.yml", "a: 1\n")

    entries = _scanner.file_entries(root, ["main.py", "config.yml"], _scan(), _python.PythonTechnology())

    assert [(entry.path, entry.technology, entry.size) for entry in entries] == [("main.py", "python", 9), ("config.yml", "", 5)]


def test_secret_wins_over_other_roles(
    tmp_path,
) -> None:
    """Plik pasujący do `secret_files` ma rolę secret, nawet gdy pasuje też do innej roli."""
    root = str(tmp_path)
    _write(root, "config.yml")
    scan = _scan()
    scan.secret_files = ["config.yml"]

    entries = _scanner.file_entries(root, ["config.yml"], scan, _python.PythonTechnology())

    assert entries[0].role == "secret"


def test_pattern_with_slash_matches_path(
    tmp_path,
) -> None:
    """Wzorzec z `/` porównujemy z całą ścieżką względną, nie z samą nazwą."""
    root = str(tmp_path)
    _write(root, "resources/a.dat")
    _write(root, "inne/a.dat")
    scan = _scan()
    scan.roles["config"] = ["resources/*.dat"]

    entries = _scanner.file_entries(root, ["inne/a.dat", "resources/a.dat"], scan, _python.PythonTechnology())

    assert [entry.role for entry in entries] == ["other", "config"]


def test_without_technology_there_is_no_source(
    tmp_path,
) -> None:
    """Bez rozpoznanej technologii żaden plik nie ma roli source."""
    root = str(tmp_path)
    _write(root, "main.py")

    entries = _scanner.file_entries(root, ["main.py"], _scan(), None)

    assert (entries[0].role, entries[0].technology) == ("other", "")


def test_secret_file_is_not_opened(
    tmp_path,
    monkeypatch,
) -> None:
    """Skaner nie otwiera plików - także sekretów; bierze tylko rozmiar."""
    root = str(tmp_path)
    _write(root, "certs/client.pfx", "tajne")

    def _no_open(*args, **kwargs):
        raise AssertionError("skaner otworzył plik")

    monkeypatch.setattr("builtins.open", _no_open)
    entries = _scanner.file_entries(root, ["certs/client.pfx"], _scan(), _python.PythonTechnology())

    assert (entries[0].role, entries[0].size) == ("secret", 5)
