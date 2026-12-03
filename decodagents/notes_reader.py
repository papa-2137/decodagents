"""Wczytanie wyników poprzedniego przebiegu: planu i notatek (tryb `--od-notatek`).

Istnieje, żeby etapy po notatkach (agregaty, przebiegi, synteza) dało się uruchamiać
i poprawiać tanio - bez plannera, analityków i recenzentów, czyli bez wywołań modelu
na etapie notatek. Notatki są sprawdzane tą samą kontrolą formy co odpowiedzi modelu;
problemy trafiają do logu, przebieg idzie dalej.
Warstwa: graf (węzeł `load_notes`), używa rdzenia (formaty, pliki).
"""

import os

from langgraph.runtime import Runtime

import decodagents.agents.planner as _planner
import decodagents.context as _context
import decodagents.files as _files
import decodagents.formats as _formats
import decodagents.model as _model
import decodagents.state as _state


NOTES_DIR = "notatki"
PLAN_FILE = "_robocze/plan.md"
_STAGE = "load_notes"


# --- Plan ---

def load_plan(
    ctx: _context.RunContext,
) -> _model.Plan:
    """Czyta plan poprzedniego przebiegu z `_robocze/plan.md`; brak pliku daje pusty plan i linię w logu.

    Po co: podsumowanie projektu (poziom 0) bez ponownego wywołania plannera.
    """
    path = os.path.join(ctx.output_dir, *PLAN_FILE.split("/"))
    if not os.path.isfile(path):
        ctx.run_log.write(_STAGE, f"brak {PLAN_FILE} - podsumowanie projektu puste")
        result = _model.Plan(summary="")
        return result
    template = _formats.load_template(ctx.config.paths.formats, "plan")
    result = _planner.read_plan(_files.read_text_safe(path), template)
    ctx.run_log.write(_STAGE, f"plan: wczytany ({len(result.hints)} wskazówek)")
    return result


# --- Notatki ---

def _note_files_on_disk(
    output_dir: str,
) -> list[str]:
    """Zwraca ścieżki plików robota, dla których są notatki w `notatki/` (bez `.md`, z `/`)."""
    root = os.path.join(output_dir, NOTES_DIR)
    paths = []
    for directory, _dirs, names in os.walk(root):
        for name in names:
            if name.endswith(".md"):
                relative = os.path.relpath(os.path.join(directory, name), root).replace(os.sep, "/")
                paths.append(relative[: -len(".md")])
    result = sorted(paths)
    return result


def load_notes(
    project_map: _model.ProjectMap,
    ctx: _context.RunContext,
) -> dict[str, _model.NoteOutcome]:
    """Wczytuje notatki plików z mapy, sprawdza ich formę i zwraca wyniki (plik → `NoteOutcome`).

    Po co: dalsze etapy dostają notatki w tej samej postaci co po analizie.

    Uwaga: plik z mapy bez notatki daje wynik z błędem (jak `BRAK NOTATKI` po analizie);
    notatka pliku, którego nie ma już w mapie, jest tylko wymieniona w logu. Wczytane
    notatki są oznaczone jako zrecenzowane - ten tryb nie recenzuje.
    """
    template = _formats.load_template(ctx.config.paths.formats, "notatka")
    outcomes = {}
    for entry in _planner.note_files(project_map):
        note = f"{NOTES_DIR}/{entry.path}.md"
        path = os.path.join(ctx.output_dir, *note.split("/"))
        if not os.path.isfile(path):
            outcomes[entry.path] = _model.NoteOutcome(path=entry.path, error="brak notatki z poprzedniego przebiegu")
            ctx.run_log.write(_STAGE, f"{entry.path}: BRAK NOTATKI")
            continue
        problems = _formats.check_form(_files.read_text_safe(path), template, entry.role)
        outcomes[entry.path] = _model.NoteOutcome(path=entry.path, note=note, problems=problems, reviewed=True)
        for problem in problems:
            ctx.run_log.write(_STAGE, f"{entry.path}: forma - {problem}")
    extra = [path for path in _note_files_on_disk(ctx.output_dir) if path not in outcomes]
    loaded = [outcome for outcome in outcomes.values() if outcome.note]
    ctx.run_log.write(
        _STAGE,
        f"notatki: wczytane {len(loaded)}/{len(outcomes)}, notatki plików spoza mapy: {', '.join(extra) or 'brak'}",
    )
    return outcomes


def load_notes_node(
    state: _state.RunState,
    runtime: Runtime[_context.RunContext],
) -> dict:
    """Węzeł `load_notes`: plan i notatki poprzedniego przebiegu do stanu (jeden etap w logu)."""
    with runtime.context.run_log.stage(_STAGE):
        update = {
            "plan": load_plan(runtime.context),
            "notes": load_notes(state["project_map"], runtime.context),
        }
    return update
