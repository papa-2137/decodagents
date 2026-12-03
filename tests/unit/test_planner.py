"""Testy plannera (`decodagents/agents/planner.py`) na udawanym modelu i projekcie przykładowym."""

import os

import decodagents.agents.planner as _planner
import decodagents.config as _config
import decodagents.context as _context
import decodagents.formats as _formats
import decodagents.knowledge as _knowledge
import decodagents.model as _model
import decodagents.progress as _progress
import decodagents.scanner as _scanner
import tests.fakes as _fakes


_REPO_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_EXAMPLE = os.path.join(_REPO_DIR, "tests", "przyklady", "python")

GOOD_PLAN = """## Podsumowanie projektu
Mini robot na frameworku roboforge liczy zamówienia z pliku CSV i zapisuje raport.

## Wskazówki dla plików
- `main.py` - worker z pięcioma punktami frameworka; opisz, co robi każdy etap.
- `src/pomocnik.py` - logika jednej transakcji.
- `src/raport.py` - raport na końcu przebiegu.

## Dodatkowa wiedza
- `roboforge.md` - dla: `src/pomocnik.py` - transakcja wywoływana przez framework
"""


# --- Dane testowe ---

def _setup(
    tmp_path,
    responses: list,
) -> tuple:
    """Zwraca mapę mini robota, kontekst z udawanym modelem i sam model."""
    config = _config.load_config(os.path.join(_REPO_DIR, "config.yaml"))
    knowledge = _knowledge.load_knowledge(
        os.path.join(_REPO_DIR, "wiedza"), os.path.join(_REPO_DIR, "zespol", "wiedza"), os.path.join(_REPO_DIR, "formaty"),
    )
    project_map = _scanner.build_project_map(config, _EXAMPLE, knowledge, str(tmp_path))
    model = _fakes.FakeChatModel(responses=responses)
    run_log = _progress.RunLog(os.path.join(str(tmp_path), "_robocze", "run_log.txt"), show_on_screen=False)
    ctx = _context.RunContext(
        config=config, knowledge=knowledge, output_dir=str(tmp_path), run_log=run_log,
        make_model=lambda config, agent: model,
    )
    result = (project_map, ctx, model)
    return result


def _plan_template() -> _model.Template:
    """Wczytuje szablon planu z `formaty/`."""
    template = _formats.load_template(os.path.join(_REPO_DIR, "formaty"), "plan")
    return template


# --- Prompt ---

def test_prompt_has_map_and_knowledge_without_code(
    tmp_path,
) -> None:
    """Prompt: mapa (pliki do notatek z zasięgiem, punkty frameworka), spis wiedzy, szablon - bez kodu robota."""
    project_map, ctx, model = _setup(tmp_path, [GOOD_PLAN])

    _planner.plan(project_map, ctx)

    system, user = model.last_messages[0].content, model.last_messages[1].content
    assert "planistą" in system
    assert "dokładnie jedną linię: `Brak.`" in system
    assert "Nie traktuj dostępu do GIT-a" in system
    assert "<mapa_projektu>" in user and "<baza_wiedzy>" in user
    assert "- `src/pomocnik.py` - rola: source - zasięg: transakcja - jednostki: policz" in user
    assert "- `automation_process` - zakres: transakcja - `main.py` `MiniWorker.automation_process` - używa: `src/pomocnik.py`" in user
    assert "- `roboforge.md` (framework) - " in user
    assert "## Wskazówki dla plików" in user
    assert "def policz" not in user
    assert "Wygenerowano" not in user


# --- Plan ---

def test_plan_is_read_and_written(
    tmp_path,
) -> None:
    """Plan: podsumowanie, wskazówki, dodatkowa wiedza; `_robocze/plan.md` z nagłówkiem od kodu; linia w logu."""
    project_map, ctx, model = _setup(tmp_path, [GOOD_PLAN])

    project_plan = _planner.plan(project_map, ctx)

    assert project_plan.summary.startswith("Mini robot na frameworku roboforge")
    assert sorted(project_plan.hints) == ["main.py", "src/pomocnik.py", "src/raport.py"]
    assert project_plan.extra_knowledge == {"roboforge.md": ["src/pomocnik.py"]}
    with open(os.path.join(str(tmp_path), "_robocze", "plan.md"), encoding="utf-8") as file:
        text = file.read()
    assert text.startswith("# Plan: python\n\nWygenerowano: ")
    assert "## Podsumowanie projektu\nMini robot" in text
    with open(ctx.run_log.path, encoding="utf-8") as file:
        log = file.read()
    assert "planner: wskazówki: 3/6, dodatkowa wiedza: 1, problemy formy: 0, bez wskazówki: config.yml, run.bat, src/wspolne.py" in log


def test_unknown_paths_and_knowledge_are_sent_back(
    tmp_path,
) -> None:
    """Ścieżka spoza mapy i plik wiedzy spoza bazy wracają do modelu jako problemy do poprawki."""
    bad = GOOD_PLAN.replace("`src/raport.py` - raport", "`raport.py` - raport").replace("`roboforge.md`", "`sap.md`")
    project_map, ctx, model = _setup(tmp_path, [bad, GOOD_PLAN])

    project_plan = _planner.plan(project_map, ctx)

    fix_request = model.last_messages[-1].content
    assert model.calls == 2
    assert "plik `raport.py` nie jest na liście plików do notatek" in fix_request
    assert "plik wiedzy `sap.md` nie istnieje w spisie bazy wiedzy" in fix_request
    assert "src/raport.py" in project_plan.hints


def test_read_plan_joins_hints_and_ignores_empty_knowledge() -> None:
    """Dwie wskazówki dla jednego pliku są łączone; `Brak.` w dodatkowej wiedzy daje pusty słownik."""
    text = (
        "## Podsumowanie projektu\nRobot.\n\n## Wskazówki dla plików\n- `a.py` - pierwsza.\n- `a.py` - druga.\n\n"
        "## Dodatkowa wiedza\nBrak.\n"
    )

    project_plan = _planner.read_plan(text, _plan_template())

    assert project_plan.hints == {"a.py": "pierwsza. druga."}
    assert project_plan.extra_knowledge == {}
    assert project_plan.summary == "Robot."


def test_empty_files_get_no_note(
    tmp_path,
) -> None:
    """Pusty plik (`src/__init__.py`, 0 B) nie jest plikiem do notatek - zostaje w drzewie."""
    project_map, ctx, model = _setup(tmp_path, [GOOD_PLAN])

    paths = [entry.path for entry in _planner.note_files(project_map)]

    assert "src/__init__.py" not in paths
    assert "src/__init__.py" in [entry.path for entry in project_map.files]
