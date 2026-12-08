"""Testy `main.py`: instrukcja użycia przy złej liczbie argumentów oraz uruchomienie programu jako osobnego procesu."""

import os
import subprocess
import sys

import pytest


MAIN_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "main.py")


def run_main(
    command_line_arguments_lst: list,
) -> subprocess.CompletedProcess:
    """Uruchamia `main.py` jako osobny proces z podanymi argumentami i zwraca jego wynik (kod wyjścia, wyjście, błędy)."""
    # Środowisko procesu potomnego z wyjściem w UTF-8, żeby polskie znaki dało się odczytać także na Windows.
    child_environment = dict(os.environ, PYTHONIOENCODING="utf-8")

    # Polecenie: ten sam interpreter, skrypt `main.py` i podane argumenty.
    command_lst = [sys.executable, MAIN_PATH] + command_line_arguments_lst

    # Uruchomienie procesu z ograniczeniem czasu, żeby zawieszony proces nie blokował testów.
    completed_process = subprocess.run(
        command_lst,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=child_environment,
        timeout=60,
    )
    return completed_process


@pytest.mark.parametrize("command_line_arguments_lst", [[], ["pierwszy", "drugi"]])
def test_main_shows_usage_for_wrong_number_of_arguments(command_line_arguments_lst):
    # Uruchomienie programu bez argumentu albo z dwoma argumentami.
    completed_process = run_main(command_line_arguments_lst)

    # Sprawdzenie, czy program pokazał instrukcję użycia na ekranie błędów i skończył się kodem 2.
    assert completed_process.returncode == 2
    assert "Użycie: python main.py <katalog robota>" in completed_process.stderr
    assert completed_process.stdout == ""


def test_main_reports_missing_project_in_one_line(tmp_path):
    # Uruchomienie programu na katalogu robota, którego nie ma.
    missing_project_path = os.path.join(str(tmp_path), "nie_ma_takiego_robota")
    completed_process = run_main([missing_project_path])

    # Sprawdzenie, czy program skończył się kodem 1 i jedną linią błędu bez tracebacku.
    assert completed_process.returncode == 1
    assert f"BŁĄD: Nie znaleziono katalogu robota: {missing_project_path}" in completed_process.stderr
    assert "Traceback" not in completed_process.stderr


def test_main_runs_on_small_project(tmp_path):
    # Pusty katalog robota (na tym etapie program nie czyta jeszcze kodu robota).
    project_path = os.path.join(str(tmp_path), "robot")
    os.makedirs(project_path)

    # Uruchomienie programu na tym robocie.
    completed_process = run_main([project_path])

    # Sprawdzenie, czy program skończył się sukcesem, pokazał linię końcową i utworzył znacznik oraz log.
    notes_dir = os.path.join(project_path, "decodagents_notes", "notatki")
    assert completed_process.returncode == 0
    assert "main: gotowe - wyniki:" in completed_process.stdout
    assert os.path.isfile(os.path.join(notes_dir, ".decodagents_output"))
    assert os.path.isfile(os.path.join(notes_dir, "_robocze", "run_log.txt"))
