"""Testy `decodagents/graph.py`: graf przebiegu z węzłem `scan` uruchomiony na kopii projektu przykładowego."""

import os
import shutil
import types

import pytest

import decodagents.config as _config
import decodagents.graph as _graph
import decodagents.output as _output
import decodagents.progress as _progress
import decodagents.technologies.base as _base


REPO_CONFIG = os.path.join(os.path.dirname(__file__), "..", "..", "config.yaml")


# --- Pomocniki ---

def make_graph_context(
    project_root: str,
) -> types.SimpleNamespace:
    """Tworzy udawany kontekst przebiegu: config repozytorium, katalog wyników i log robota `project_root` (bez ekranu)."""
    # Config repozytorium, katalog wyników i log, który nie pisze na ekran.
    config = _config.Config(REPO_CONFIG)
    config.run()
    output = _output.OutputDir(project_root)
    run_log = _progress.RunLog(output.output_dir, show_on_screen=False)

    # Węzeł `scan` potrzebuje z kontekstu tylko tych trzech obiektów.
    graph_context = types.SimpleNamespace(config=config, output=output, run_log=run_log)

    return graph_context


def read_log_text(
    graph_context: types.SimpleNamespace,
) -> str:
    """Zwraca treść pliku logu przebiegu z udawanego kontekstu."""
    with open(graph_context.run_log.log_file_path, encoding="utf-8") as log_file:
        log_text = log_file.read()

    return log_text


# --- Węzeł scan ---

def test_run_scans_example_project_into_state(
    tmp_path,
) -> None:
    """Graf zapisuje w stanie końcowym katalog robota i mapę projektu, a w logu etap `scan` z początkiem i końcem."""
    # Kopia projektu przykładowego w katalogu tymczasowym (log powstaje w katalogu robota, więc nie w repozytorium).
    repo_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    example_root = os.path.join(repo_dir, "tests", "przyklady", "python")
    project_root = os.path.join(str(tmp_path), "robot")
    shutil.copytree(example_root, project_root)

    # Uruchomienie grafu na tej kopii.
    graph_context = make_graph_context(project_root)
    graph_state = _graph.RunGraph(graph_context).run(project_root)

    # Stan końcowy: katalog robota i mapa projektu z technologią Python i sześcioma plikami do notatek.
    project_map = graph_state["project_map"]
    assert graph_state["project_root"] == project_root
    assert project_map.technology_name == "Python"
    assert len(project_map.note_files_lst) == 6

    # Log: etap `scan` zaczyna się i kończy z czasem.
    log_text = read_log_text(graph_context)
    assert "scan: start" in log_text
    assert "scan: koniec (" in log_text


def test_run_passes_scan_error_through_unchanged(
    tmp_path,
) -> None:
    """Robot bez rozpoznanej technologii kończy graf tym samym `TechnologyError`, a log zapisuje przerwanie etapu `scan`."""
    # Robot z samą dokumentacją.
    project_root = os.path.join(str(tmp_path), "robot")
    os.makedirs(project_root)
    with open(os.path.join(project_root, "uwagi.md"), "w", encoding="utf-8") as notes_file:
        notes_file.write("# Uwagi\n")

    # Uruchomienie grafu musi zgłosić błąd technologii bez opakowywania.
    graph_context = make_graph_context(project_root)
    with pytest.raises(_base.TechnologyError):
        _graph.RunGraph(graph_context).run(project_root)

    # Log: etap `scan` został przerwany.
    assert "scan: przerwany po" in read_log_text(graph_context)
