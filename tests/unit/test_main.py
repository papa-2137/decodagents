"""Testy punktu wejścia (`main.py`) - uruchomienie przez `main(argv)` bez nowego procesu."""

import os

import main as _main
import decodagents.output as _output


# --- Dane testowe ---

def _make_project(
    tmp_path,
) -> str:
    """Tworzy mały katalog projektu z jednym plikiem i zwraca jego ścieżkę."""
    project = os.path.join(str(tmp_path), "robot")
    os.makedirs(project)
    with open(os.path.join(project, "main.py"), "w", encoding="utf-8") as file:
        file.write("print('robot')\n")
    return project


def _read_log(
    output_dir: str,
) -> str:
    """Zwraca treść `_robocze/run_log.txt` z katalogu wyników."""
    with open(os.path.join(output_dir, "_robocze", "run_log.txt"), encoding="utf-8") as file:
        text = file.read()
    return text


# --- Udany przebieg ---

def test_run_creates_output_with_marker_and_log(
    tmp_path,
) -> None:
    """Przebieg tworzy `decodagents_notes` w projekcie ze znacznikiem i logiem."""
    project = _make_project(tmp_path)
    output_dir = os.path.join(project, "decodagents_notes")

    exit_code = _main.main(["--project", project])

    assert exit_code == 0
    assert os.path.isfile(os.path.join(output_dir, _output.MARKER_FILE))
    log = _read_log(output_dir)
    assert "main: start" in log
    assert f"projekt: {project}" in log
    assert "gotowe" in log
    assert "zużycie: 0 wywołań modelu" in log
    assert os.path.isfile(os.path.join(output_dir, "_robocze", "zuzycie.md"))


def test_wyniki_option_writes_outside_project(
    tmp_path,
) -> None:
    """`--wyniki` kieruje wyniki do podanego katalogu, a projekt zostaje nietknięty."""
    project = _make_project(tmp_path)
    output_dir = os.path.join(str(tmp_path), "wyniki", "01")

    exit_code = _main.main(["--project", project, "--wyniki", output_dir])

    assert exit_code == 0
    assert os.path.isfile(os.path.join(output_dir, "_robocze", "run_log.txt"))
    assert os.listdir(project) == ["main.py"]


# --- Błędy startu ---

def test_missing_project_gives_error_code(
    tmp_path,
) -> None:
    """Nieistniejący katalog projektu daje kod 1 i niczego nie tworzy."""
    project = os.path.join(str(tmp_path), "nie_ma")

    exit_code = _main.main(["--project", project])

    assert exit_code == 1
    assert not os.path.exists(project)


def test_bad_config_gives_error_code_before_output(
    tmp_path,
) -> None:
    """Zły config daje kod 1, zanim powstanie katalog wyników."""
    project = _make_project(tmp_path)
    config_path = os.path.join(str(tmp_path), "config.yaml")
    with open(config_path, "w", encoding="utf-8") as file:
        file.write("llm: {}\n")

    exit_code = _main.main(["--project", project, "--config", config_path])

    assert exit_code == 1
    assert not os.path.exists(os.path.join(project, "decodagents_notes"))


def test_foreign_output_dir_gives_error_code_and_is_kept(
    tmp_path,
) -> None:
    """Obcy katalog wyników daje kod 1, a jego zawartość zostaje."""
    project = _make_project(tmp_path)
    output_dir = os.path.join(project, "decodagents_notes")
    os.makedirs(output_dir)
    with open(os.path.join(output_dir, "cudze.txt"), "w", encoding="utf-8") as file:
        file.write("x")

    exit_code = _main.main(["--project", project])

    assert exit_code == 1
    assert os.listdir(output_dir) == ["cudze.txt"]


def test_unavailable_mode_gives_error_code(
    tmp_path,
) -> None:
    """Tryb, który jeszcze nie istnieje, daje kod 1 i niczego nie tworzy."""
    project = _make_project(tmp_path)

    exit_code = _main.main(["--project", project, "--od-notatek"])

    assert exit_code == 1
    assert os.listdir(project) == ["main.py"]
