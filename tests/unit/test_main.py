"""Testy punktu wejścia (`main.py`) - uruchomienie przez `main(argv)` bez nowego procesu."""

import os

import dataclasses

import yaml

import main as _main
import decodagents.context as _context
import decodagents.output as _output
import tests.fakes as _fakes
import tests.unit.test_graph as _test_graph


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


_FAKE_MODEL = _fakes.FakeChatModel(respond=_test_graph.flows_and_overview)


@dataclasses.dataclass
class _ContextWithFakeModel(_context.RunContext):
    """Kontekst przebiegu z udawanym modelem autorów przebiegu i przeglądu oraz egzaminatora - test `main` bez sieci."""

    make_model: object = lambda config, agent: _FAKE_MODEL


# --- Udany przebieg ---

def test_run_creates_output_with_marker_and_log(
    tmp_path,
) -> None:
    """Przebieg tworzy `decodagents_notes` w projekcie ze znacznikiem i logiem."""
    project = _make_project(tmp_path)
    output_dir = os.path.join(project, "decodagents_notes")

    exit_code = _main.main(["--project", project, "--tylko-skan"])

    assert exit_code == 0
    assert os.path.isfile(os.path.join(output_dir, _output.MARKER_FILE))
    log = _read_log(output_dir)
    assert "main: start" in log
    assert f"projekt: {project}" in log
    assert "gotowe" in log
    assert "zużycie: 0 wywołań modelu" in log
    assert os.path.isfile(os.path.join(output_dir, "_robocze", "zuzycie.md"))
    assert "wiedza: 4 plików: crm.md (system, zespół), omni.md (system, zespół), python.md (technologia, rdzeń), roboforge.md (framework, zespół)" in log


def test_wyniki_option_writes_outside_project(
    tmp_path,
) -> None:
    """`--wyniki` kieruje wyniki do podanego katalogu, a projekt zostaje nietknięty."""
    project = _make_project(tmp_path)
    output_dir = os.path.join(str(tmp_path), "wyniki", "01")

    exit_code = _main.main(["--project", project, "--wyniki", output_dir, "--tylko-skan"])

    assert exit_code == 0
    assert os.path.isfile(os.path.join(output_dir, "_robocze", "run_log.txt"))
    assert os.listdir(project) == ["main.py"]


def test_only_scan_writes_project_map(
    tmp_path,
) -> None:
    """`--tylko-skan` zapisuje `_robocze/mapa.md` i linię skanu w logu, bez plików poza katalogiem wyników."""
    project = _make_project(tmp_path)
    output_dir = os.path.join(str(tmp_path), "wyniki")

    exit_code = _main.main(["--project", project, "--wyniki", output_dir, "--tylko-skan"])

    assert exit_code == 0
    with open(os.path.join(output_dir, "_robocze", "mapa.md"), encoding="utf-8") as file:
        map_text = file.read()
    assert map_text.startswith("# robot - mapa projektu\n")
    assert "main.py  [source, " in map_text
    assert "zasięg: brak]" in map_text
    log = _read_log(output_dir)
    assert "scan: 1 plików, technologia: python, framework: brak" in log
    assert "tryb --tylko-skan" in log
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


def test_bad_knowledge_file_gives_error_code_before_output(
    tmp_path,
) -> None:
    """Plik wiedzy bez wymaganej linii nagłówka daje kod 1, zanim powstanie katalog wyników."""
    project = _make_project(tmp_path)
    repo_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    with open(os.path.join(repo_dir, "config.yaml"), encoding="utf-8") as file:
        data = yaml.safe_load(file)
    data["paths"] = {
        "prompts": os.path.join(repo_dir, "prompts"),
        "formats": os.path.join(repo_dir, "formaty"),
        "knowledge": os.path.join(str(tmp_path), "wiedza"),
    }
    data["team"] = {"dir": os.path.join(str(tmp_path), "zespol")}
    os.makedirs(os.path.join(str(tmp_path), "wiedza"))
    with open(os.path.join(str(tmp_path), "wiedza", "zly.md"), "w", encoding="utf-8") as file:
        file.write("# Zły\n\nRodzaj: system\n")
    config_path = os.path.join(str(tmp_path), "config.yaml")
    with open(config_path, "w", encoding="utf-8") as file:
        yaml.safe_dump(data, file, allow_unicode=True)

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


def test_from_notes_without_notes_gives_error_code(
    tmp_path,
) -> None:
    """`--od-notatek` bez notatek z poprzedniego przebiegu daje kod 1 i niczego nie tworzy."""
    project = _make_project(tmp_path)

    exit_code = _main.main(["--project", project, "--od-notatek"])

    assert exit_code == 1
    assert os.listdir(project) == ["main.py"]


def test_two_modes_give_error_code(
    tmp_path,
) -> None:
    """`--tylko-skan` razem z `--od-notatek` daje kod 1 i niczego nie tworzy."""
    project = _make_project(tmp_path)

    exit_code = _main.main(["--project", project, "--tylko-skan", "--od-notatek"])

    assert exit_code == 1
    assert os.listdir(project) == ["main.py"]


def test_from_notes_keeps_notes_and_plan_and_clears_the_rest(
    tmp_path,
    monkeypatch,
) -> None:
    """`--od-notatek`: notatki i plan zostają, reszta katalogu wyników jest czyszczona; wywołania modelu tylko autorów przebiegu i przeglądu oraz egzaminatora (udawany model)."""
    monkeypatch.setattr(_context, "RunContext", _ContextWithFakeModel)
    project = _make_project(tmp_path)
    output_dir = os.path.join(str(tmp_path), "wyniki")
    assert _main.main(["--project", project, "--wyniki", output_dir, "--tylko-skan"]) == 0
    for name, text in [("notatki/main.py.md", "# Notatka: main.py\n"), ("_robocze/plan.md", "# Plan\n"), ("stary.md", "stary\n")]:
        path = os.path.join(output_dir, *name.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as file:
            file.write(text)

    exit_code = _main.main(["--project", project, "--wyniki", output_dir, "--od-notatek"])

    assert exit_code == 0
    assert os.path.isfile(os.path.join(output_dir, "notatki", "main.py.md"))
    assert os.path.isfile(os.path.join(output_dir, "_robocze", "plan.md"))
    assert not os.path.exists(os.path.join(output_dir, "stary.md"))
    assert os.path.isfile(os.path.join(output_dir, "index.md"))
    log = _read_log(output_dir)
    assert "load_notes: notatki: wczytane 1/1" in log
    assert "main: notatki: 1/1, z problemami formy: main.py" in log
    assert "recenzje:" not in log
    assert "tryb --od-notatek" in log
    assert "flow_writer: przebieg.md: zapisany, problemy formy: 0" in log
    assert "overview_writer: przeglad.md: zapisany, problemy formy: 0" in log
    assert "questions: pytania_kontrolne.md: pytań z mapy 0, od egzaminatora 1 (plików 1/1)" in log
    assert "3 wywołań modelu" in log
