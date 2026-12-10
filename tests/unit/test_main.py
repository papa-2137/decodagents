"""Testy `main.py`: instrukcja użycia przy złej liczbie argumentów oraz uruchomienie programu jako osobnego procesu."""

import os
import subprocess
import sys

import pytest

import tests.helpers as _helpers


MAIN_PATH = os.path.join(_helpers.REPO_DIR, "main.py")


def run_main(
    command_line_arguments_lst: list,
    without_model_variables: bool = False,
) -> subprocess.CompletedProcess:
    """Uruchamia `main.py` jako osobny proces z podanymi argumentami i zwraca jego wynik (kod wyjścia, wyjście, błędy).

    Z `without_model_variables` proces potomny nie dostaje zmiennych z kluczem i adresem modelu, więc nie może
    zawołać prawdziwego modelu nawet na komputerze, na którym te zmienne są ustawione.
    """
    # Środowisko procesu potomnego z wyjściem w UTF-8, żeby polskie znaki dało się odczytać także na Windows.
    child_environment = dict(os.environ, PYTHONIOENCODING="utf-8")

    # Bez zmiennych z kluczem i adresem modelu (nazwy jak w profilach `config.yaml`).
    if without_model_variables:
        child_environment.pop("LLM_API_KEY", None)
        child_environment.pop("LLM_BASE_URL", None)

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
    command_line_arguments_lst = [missing_project_path]
    completed_process = run_main(command_line_arguments_lst)

    # Sprawdzenie, czy program skończył się kodem 1 i jedną linią błędu bez tracebacku.
    assert completed_process.returncode == 1
    assert f"BŁĄD: Nie znaleziono katalogu robota: {missing_project_path}" in completed_process.stderr
    assert "Traceback" not in completed_process.stderr


def test_main_stops_at_planner_when_model_is_not_configured(tmp_path):
    # Mały robot z jednym plikiem Pythona (skan rozpoznaje technologię po plikach robota).
    project_path = os.path.join(str(tmp_path), "robot")
    os.makedirs(project_path)
    with open(os.path.join(project_path, "main.py"), "w", encoding="utf-8") as robot_file:
        robot_file.write("print('robot')\n")

    # Uruchomienie programu na tym robocie w środowisku bez kluczy do modelu (testy nie wołają prawdziwego modelu).
    command_line_arguments_lst = [project_path]
    completed_process = run_main(command_line_arguments_lst, without_model_variables=True)

    # Sprawdzenie, czy skan się odbył, planista zatrzymał program z jasnym komunikatem i kodem 1, a log i znacznik powstały.
    notes_dir = os.path.join(project_path, "decodagents_notes", "notatki")
    screen_text = completed_process.stdout + completed_process.stderr
    assert completed_process.returncode == 1
    assert "scan: koniec (" in completed_process.stdout
    assert "planner: przerwany po" in completed_process.stdout
    assert "BŁĄD: PlannerError: Plan robota nie powstał" in screen_text
    assert "LLM_API_KEY" in screen_text
    assert "gotowe" not in completed_process.stdout
    assert os.path.isfile(os.path.join(notes_dir, ".decodagents_output"))
    assert os.path.isfile(os.path.join(notes_dir, "_robocze", "run_log.txt"))
