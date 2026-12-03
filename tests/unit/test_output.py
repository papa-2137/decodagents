"""Testy katalogu wyników (`decodagents/output.py`)."""

import os

import pytest

import decodagents.output as _output


# --- Dane testowe ---

def _write_file(
    path: str,
    text: str = "x",
) -> None:
    """Zapisuje mały plik, tworząc brakujące katalogi."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        file.write(text)


def _read_file(
    path: str,
) -> str:
    """Zwraca treść pliku jako tekst UTF-8 bez zamiany końców linii."""
    with open(path, encoding="utf-8", newline="") as file:
        text = file.read()
    return text


# --- Przygotowanie katalogu ---

def test_new_directory_gets_marker(
    tmp_path,
) -> None:
    """Nowy katalog wyników powstaje razem z plikiem-znacznikiem."""
    path = os.path.join(str(tmp_path), "robot", "decodagents_notes")

    directory = _output.prepare_output_dir(path)

    assert directory == path
    assert os.listdir(directory) == [_output.MARKER_FILE]


def test_empty_existing_directory_is_adopted(
    tmp_path,
) -> None:
    """Pusty istniejący katalog jest przejmowany - dostaje znacznik."""
    path = os.path.join(str(tmp_path), "wyniki")
    os.makedirs(path)

    _output.prepare_output_dir(path)

    assert os.listdir(path) == [_output.MARKER_FILE]


def test_directory_with_marker_is_cleared(
    tmp_path,
) -> None:
    """Katalog ze znacznikiem jest czyszczony z plików i podkatalogów, znacznik zostaje."""
    path = os.path.join(str(tmp_path), "wyniki")
    _output.prepare_output_dir(path)
    _write_file(os.path.join(path, "index.md"))
    _write_file(os.path.join(path, "notatki", "common", "a.py.md"))

    _output.prepare_output_dir(path)

    assert os.listdir(path) == [_output.MARKER_FILE]


def test_kept_paths_survive_clearing(
    tmp_path,
) -> None:
    """Ścieżki z `keep` zostają (także plik w podkatalogu), reszta katalogu jest czyszczona."""
    path = os.path.join(str(tmp_path), "wyniki")
    _output.prepare_output_dir(path)
    _write_file(os.path.join(path, "index.md"))
    _write_file(os.path.join(path, "notatki", "src", "a.py.md"))
    _write_file(os.path.join(path, "_robocze", "plan.md"))
    _write_file(os.path.join(path, "_robocze", "run_log.txt"))
    _write_file(os.path.join(path, "_robocze", "recenzje", "a.py.runda1.md"))

    _output.prepare_output_dir(path, ["notatki", "_robocze/plan.md"])

    assert sorted(os.listdir(path)) == sorted([_output.MARKER_FILE, "notatki", "_robocze"])
    assert os.listdir(os.path.join(path, "_robocze")) == ["plan.md"]
    assert os.path.isfile(os.path.join(path, "notatki", "src", "a.py.md"))


def test_foreign_directory_is_refused_and_kept(
    tmp_path,
) -> None:
    """Katalog z zawartością bez znacznika daje błąd, a jego pliki zostają nietknięte."""
    path = os.path.join(str(tmp_path), "obcy")
    foreign_file = os.path.join(path, "wazne.txt")
    _write_file(foreign_file, "nie kasować")

    with pytest.raises(_output.OutputError) as error:
        _output.prepare_output_dir(path)

    assert _output.MARKER_FILE in str(error.value)
    assert _read_file(foreign_file) == "nie kasować"
    assert not os.path.exists(os.path.join(path, _output.MARKER_FILE))


def test_file_in_place_of_directory_is_refused(
    tmp_path,
) -> None:
    """Plik w miejscu katalogu wyników daje błąd."""
    path = os.path.join(str(tmp_path), "wyniki")
    _write_file(path)

    with pytest.raises(_output.OutputError):
        _output.prepare_output_dir(path)


def test_directory_that_cannot_be_created_is_reported(
    tmp_path,
) -> None:
    """Katalog, którego nie da się utworzyć (rodzic jest plikiem), daje `OutputError`."""
    parent = os.path.join(str(tmp_path), "plik")
    _write_file(parent)

    with pytest.raises(_output.OutputError):
        _output.prepare_output_dir(os.path.join(parent, "wyniki"))


# --- Zapis plików ---

def test_write_text_creates_subdirectories(
    tmp_path,
) -> None:
    """Zapis tworzy podkatalogi i zapisuje tekst w UTF-8 z końcami linii `\\n`."""
    directory = _output.prepare_output_dir(os.path.join(str(tmp_path), "wyniki"))

    target = _output.write_text(directory, "notatki/common/omni_page.py.md", "# Notatka\nZażółć gęślą jaźń\n")

    assert target == os.path.join(directory, "notatki", "common", "omni_page.py.md")
    assert _read_file(target) == "# Notatka\nZażółć gęślą jaźń\n"


@pytest.mark.parametrize("relative_path", ["../poza.md", "notatki/../../poza.md", "."])
def test_write_text_refuses_path_outside_output(
    tmp_path,
    relative_path,
) -> None:
    """Ścieżka wychodząca poza katalog wyników (albo sam katalog) daje błąd i nic nie zapisuje."""
    directory = _output.prepare_output_dir(os.path.join(str(tmp_path), "wyniki"))

    with pytest.raises(_output.OutputError):
        _output.write_text(directory, relative_path, "x")

    assert not os.path.exists(os.path.join(str(tmp_path), "poza.md"))


def test_write_text_refuses_absolute_path(
    tmp_path,
) -> None:
    """Ścieżka bezwzględna spoza katalogu wyników daje błąd."""
    directory = _output.prepare_output_dir(os.path.join(str(tmp_path), "wyniki"))
    outside = os.path.join(str(tmp_path), "obcy.md")

    with pytest.raises(_output.OutputError):
        _output.write_text(directory, outside, "x")

    assert not os.path.exists(outside)
