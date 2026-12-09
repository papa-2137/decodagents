"""Testy `decodagents/graph.py`: graf przebiegu z węzłami `scan` i `planner` uruchomiony na kopii projektu przykładowego, na udawanym modelu."""

import os
import shutil

import pytest

import decodagents.agents.planner as _planner
import decodagents.config as _config
import decodagents.context as _context
import decodagents.graph as _graph
import decodagents.output as _output
import decodagents.progress as _progress
import decodagents.technologies.base as _base
import tests.fakes as _fakes
from tests.unit.test_planner import make_file_entry, make_plan_text


REPO_CONFIG = os.path.join(os.path.dirname(__file__), "..", "..", "config.yaml")

# Pliki projektu przykładowego, które dostają notatkę
EXAMPLE_NOTE_PATHS_LST = ["config.yml", "main.py", "run.bat", "src/pomocnik.py", "src/raport.py", "src/wspolne.py"]


# --- Pomocniki ---

def make_graph_context(
    project_root: str,
    fake_chat_model: _fakes.FakeChatModel,
) -> _context.RunContext:
    """Tworzy prawdziwy kontekst przebiegu robota `project_root` (config repozytorium, log bez ekranu), w którym agent `planner` używa udawanego modelu."""
    # Config repozytorium, katalog wyników i log, który nie pisze na ekran.
    config = _config.Config(REPO_CONFIG)
    config.run()
    output = _output.OutputDir(project_root)
    run_log = _progress.RunLog(output.output_dir, show_on_screen=False)

    # Kontekst z wiedzą, promptami i `Generation`; agent `planner` ma w configu profil `medium`.
    graph_context = _context.RunContext(config, run_log, output)
    graph_context.run()
    graph_context.model_client.models_dic["medium"] = fake_chat_model

    return graph_context


def read_log_text(
    graph_context: _context.RunContext,
) -> str:
    """Zwraca treść pliku logu przebiegu z kontekstu."""
    with open(graph_context.run_log.log_file_path, encoding="utf-8") as log_file:
        log_text = log_file.read()

    return log_text


def copy_example_project(
    tmp_path,
) -> str:
    """Kopiuje projekt przykładowy do `tmp_path` (log powstaje w katalogu robota, więc nie w repozytorium) i zwraca jego ścieżkę."""
    repo_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    example_root = os.path.join(repo_dir, "tests", "przyklady", "python")
    project_root = os.path.join(str(tmp_path), "robot")
    shutil.copytree(example_root, project_root)

    return project_root


# --- Węzły scan i planner ---

def test_run_scans_example_project_and_plans_it_into_state(
    tmp_path,
) -> None:
    """Graf zapisuje w stanie końcowym katalog robota, mapę projektu i plan, a w logu etapy `scan` i `planner` z początkiem i końcem."""
    # Graf uruchomiony na kopii projektu przykładowego z modelem zwracającym poprawny plan.
    project_root = copy_example_project(tmp_path)
    fake_chat_model = _fakes.FakeChatModel(responses_lst=[make_plan_text(EXAMPLE_NOTE_PATHS_LST)])
    graph_context = make_graph_context(project_root, fake_chat_model)
    graph_state = _graph.RunGraph(graph_context).run(project_root)

    # Stan końcowy: katalog robota, mapa z technologią Python i sześcioma plikami do notatek oraz plan tych plików.
    project_map = graph_state["project_map"]
    project_plan = graph_state["plan"]
    assert graph_state["project_root"] == project_root
    assert project_map.technology_name == "Python"
    assert len(project_map.note_files_lst) == 6
    assert sorted(project_plan.hints_dic) == EXAMPLE_NOTE_PATHS_LST
    assert project_plan.reading_order_lst == EXAMPLE_NOTE_PATHS_LST
    assert graph_state.get("problems_lst", []) == []
    assert fake_chat_model.calls_count == 1

    # Log: oba etapy zaczynają się i kończą z czasem, a plan jest zapisany w katalogu wyników.
    log_text = read_log_text(graph_context)
    assert "scan: start" in log_text
    assert "scan: koniec (" in log_text
    assert "planner: start" in log_text
    assert "planner: koniec (" in log_text
    assert os.path.isfile(os.path.join(graph_context.output.output_dir, "notatki", "_robocze", "plan.md"))


def test_run_passes_scan_error_through_unchanged(
    tmp_path,
) -> None:
    """Robot bez rozpoznanej technologii kończy graf tym samym `TechnologyError`, log zapisuje przerwanie etapu `scan`, a model nie jest wołany."""
    # Robot z samą dokumentacją.
    project_root = os.path.join(str(tmp_path), "robot")
    os.makedirs(project_root)
    with open(os.path.join(project_root, "uwagi.md"), "w", encoding="utf-8") as notes_file:
        notes_file.write("# Uwagi\n")

    # Uruchomienie grafu musi zgłosić błąd technologii bez opakowywania.
    fake_chat_model = _fakes.FakeChatModel(responses_lst=["nie powinno być użyte"])
    graph_context = make_graph_context(project_root, fake_chat_model)
    with pytest.raises(_base.TechnologyError):
        _graph.RunGraph(graph_context).run(project_root)

    # Log: etap `scan` został przerwany, a planista nie ruszył.
    log_text = read_log_text(graph_context)
    assert "scan: przerwany po" in log_text
    assert "planner: start" not in log_text
    assert fake_chat_model.calls_count == 0


def test_run_stops_at_planner_error_when_model_fails(
    tmp_path,
) -> None:
    """Błąd modelu w planiście kończy graf `PlannerError`, a log zapisuje przerwanie etapu `planner` (po udanym skanie)."""
    # Model, którego każde wywołanie kończy się błędem połączenia.
    def fail_with_connection_error(messages: list) -> str:
        raise RuntimeError("awaria sieci")

    # Uruchomienie grafu na kopii projektu przykładowego.
    project_root = copy_example_project(tmp_path)
    fake_chat_model = _fakes.FakeChatModel(respond_function=fail_with_connection_error)
    graph_context = make_graph_context(project_root, fake_chat_model)
    with pytest.raises(_planner.PlannerError):
        _graph.RunGraph(graph_context).run(project_root)

    # Log: skan skończony, etap `planner` przerwany.
    log_text = read_log_text(graph_context)
    assert "scan: koniec (" in log_text
    assert "planner: przerwany po" in log_text


def test_run_adds_planner_problems_to_state_with_prefix(
    tmp_path,
) -> None:
    """Usterka planu, która została po poprawkach, trafia do `problems_lst` stanu z prefiksem `[planner]`, a przebieg idzie dalej."""
    # Model zawsze zwraca plan bez podsekcji pliku `src/wspolne.py`.
    partial_paths_lst = [note_path for note_path in EXAMPLE_NOTE_PATHS_LST if note_path != "src/wspolne.py"]
    entries_lst = [make_file_entry(note_path) for note_path in partial_paths_lst]
    bad_plan_text = make_plan_text(EXAMPLE_NOTE_PATHS_LST, files_text="\n".join(entries_lst))
    fake_chat_model = _fakes.FakeChatModel(responses_lst=[bad_plan_text])

    # Uruchomienie grafu: plan jest, a usterka jest w stanie.
    project_root = copy_example_project(tmp_path)
    graph_context = make_graph_context(project_root, fake_chat_model)
    graph_state = _graph.RunGraph(graph_context).run(project_root)
    assert graph_state["plan"].hints_dic["src/wspolne.py"] == ""
    assert graph_state["problems_lst"] == ["[planner] Pliki: brak podsekcji `### src/wspolne.py`."]
