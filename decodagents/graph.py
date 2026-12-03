"""Graf przebiegu LangGraph: węzły i krawędzie od skanu do wyników.

Istnieje jako jedno miejsce, w którym widać kolejność etapów przebiegu. Każdy węzeł
jest cienką nakładką na czystą funkcję (reguła 2 w `AGENTS.md`): funkcję da się wywołać
i przetestować bez grafu. Na razie: `scan` → `planner` → `analyst` (jeden na plik, przez
`Send`, równolegle) → recenzja i poprawki w pętli (`reviewer`, `fixer`, z limitem
`analysis.review_rounds`) → agregaty z notatek (`aggregates`) → szkielety przebiegów (`flows`) → opisy przebiegów (`flow_writer`) → prompt zespołu (`team_prompt`) → przegląd (`overview_writer`) → egzaminatorzy (`examiner`, `Send` na plik z notatką; `questions.examiner`) → pytania kontrolne (`questions`) → `index.md` (`index`) → koniec; przy `--tylko-skan`
przebieg kończy się po `scan`, przy `--od-notatek` po `scan` idzie `load_notes` (plan
i notatki z poprzedniego przebiegu), a po nim agregaty.
Warstwa: graf, uruchamiany przez `main.py`.
"""

import datetime

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.types import Send

import decodagents.aggregates as _aggregates
import decodagents.agents.analyst as _analyst
import decodagents.agents.examiner as _examiner
import decodagents.agents.flow_writer as _flow_writer
import decodagents.agents.overview_writer as _overview_writer
import decodagents.agents.planner as _planner
import decodagents.agents.reviewer as _reviewer
import decodagents.context as _context
import decodagents.flows as _flows
import decodagents.formats as _formats
import decodagents.index as _index
import decodagents.map_report as _map_report
import decodagents.model as _model
import decodagents.notes_reader as _notes_reader
import decodagents.output as _output
import decodagents.questions as _questions
import decodagents.scanner as _scanner
import decodagents.state as _state
import decodagents.team_prompt as _team_prompt


# --- Skan ---

def scan(
    project: str,
    ctx: _context.RunContext,
) -> _model.ProjectMap:
    """Buduje mapę projektu, zapisuje `_robocze/mapa.md` i linię podsumowania skanu w logu.

    Po co: pierwszy etap każdego przebiegu - wszystko, co wiadomo o robocie bez modelu.
    """
    with ctx.run_log.stage("scan"):
        project_map = _scanner.build_project_map(ctx.config, project, ctx.knowledge, ctx.output_dir)
        template = _formats.load_template(ctx.config.paths.formats, "mapa")
        generated = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        text = _map_report.map_markdown(project_map, ctx.knowledge, template, generated)
        path = _output.write_text(ctx.output_dir, "_robocze/mapa.md", text)
        ctx.run_log.write(
            "scan",
            f"{len(project_map.files)} plików, technologia: {project_map.technology or 'brak'}, "
            f"framework: {project_map.framework or 'brak'}, punkty wejścia: {len(project_map.entrypoints)}, "
            f"punkty frameworka: {len(project_map.hooks)} - mapa: {path}",
        )
    return project_map


def scan_node(
    state: _state.RunState,
    runtime: Runtime[_context.RunContext],
) -> dict:
    """Węzeł `scan`: mapa projektu do stanu."""
    update = {"project_map": scan(state["project"], runtime.context)}
    return update


# --- Krawędzie ---

def _after_scan(
    state: _state.RunState,
    runtime: Runtime[_context.RunContext],
) -> str:
    """Wybiera krawędź po skanie: koniec przy `--tylko-skan`, wczytanie notatek przy `--od-notatek`, inaczej planner."""
    if runtime.context.only_scan:
        target = "koniec"
    elif runtime.context.from_notes:
        target = "load_notes"
    else:
        target = "planner"
    return target


def _to_analysts(
    state: _state.RunState,
) -> list[Send] | str:
    """Rozsyła pliki do notatek: jedno zadanie `analyst` na plik; bez plików do notatek - koniec."""
    tasks = [
        Send("analyst", {"project_map": state["project_map"], "plan": state["plan"], "entry": entry})
        for entry in _planner.note_files(state["project_map"])
    ]
    targets = tasks or "aggregates"
    return targets


def _to_examiners(
    state: _state.RunState,
    runtime: Runtime[_context.RunContext],
) -> list[Send] | str:
    """Rozsyła pliki z notatką do egzaminatorów (jedno zadanie na plik); `questions.examiner: false` albo brak notatek - od razu `questions`."""
    if not runtime.context.config.questions.examiner:
        return "questions"
    paths = {outcome.path for outcome in state.get("notes", {}).values() if outcome.note}
    tasks = [
        Send("examiner", {"project_map": state["project_map"], "entry": entry})
        for entry in state["project_map"].files if entry.path in paths
    ]
    targets = tasks or "questions"
    return targets


def _wait(
    state: _state.RunState,
) -> dict:
    """Węzeł-zbieracz: czeka, aż skończą wszystkie równoległe zadania etapu (analitycy, recenzenci, poprawki)."""
    update = {}
    return update


def _review_task(
    state: _state.RunState,
    target: str,
    outcome: _model.NoteOutcome,
) -> Send:
    """Zwraca zadanie `Send` recenzji albo poprawki jednego pliku."""
    entry = next(item for item in state["project_map"].files if item.path == outcome.path)
    task = Send(target, {"project_map": state["project_map"], "plan": state["plan"], "entry": entry, "outcome": outcome})
    return task


def _to_reviewers(
    state: _state.RunState,
    runtime: Runtime[_context.RunContext],
) -> list[Send] | str:
    """Rozsyła do recenzji notatki jeszcze niezrecenzowane (nowe albo poprawione); bez recenzji (`review_rounds: 0`) albo bez notatek do recenzji - agregaty.

    Uwaga: pliki opisane po kawałkach też są recenzowane (recenzent widzi cały kod), a ich
    poprawkę robi redaktor (krok 40a).
    """
    if runtime.context.config.analysis.review_rounds == 0:
        return "aggregates"
    outcomes = [
        outcome for outcome in state.get("notes", {}).values()
        if outcome.note and not outcome.reviewed
    ]
    targets = [_review_task(state, "reviewer", outcome) for outcome in outcomes] or "aggregates"
    return targets


def _to_fixes(
    state: _state.RunState,
    runtime: Runtime[_context.RunContext],
) -> list[Send] | str:
    """Rozsyła do poprawki notatki z uwagami, które nie wyczerpały limitu `analysis.review_rounds`; inaczej agregaty."""
    limit = runtime.context.config.analysis.review_rounds
    outcomes = [outcome for outcome in state.get("notes", {}).values() if outcome.remarks and outcome.fixes < limit]
    targets = [_review_task(state, "fixer", outcome) for outcome in outcomes] or "aggregates"
    return targets


# --- Graf ---

def build_graph() -> CompiledStateGraph:
    """Zwraca skompilowany graf przebiegu (`StateGraph` ze stanem `RunState` i kontekstem `RunContext`).

    Po co: kolejność etapów w jednym miejscu; kolejne kroki dopisują węzły i krawędzie.

    Uwaga: kontekst nie jest częścią stanu - podaje się go przy `invoke(..., context=ctx)`.
    Analitycy, recenzenci i poprawki dostają zadania przez `Send` (każdy swój plik), a ich
    wyniki zbiera reducer `notes` w stanie. Węzły `notes_done` i `reviews_done` czekają na
    koniec etapu; pętla `notes_done → reviewer → reviews_done → fixer → notes_done` kończy
    się, gdy nie ma notatek do recenzji albo do poprawki (limit `analysis.review_rounds`).
    """
    builder = StateGraph(_state.RunState, context_schema=_context.RunContext)
    builder.add_node("scan", scan_node)
    builder.add_node("planner", _planner.planner_node)
    builder.add_node("load_notes", _notes_reader.load_notes_node)
    builder.add_node("analyst", _analyst.analyst_node, input_schema=_state.AnalystTask)
    builder.add_node("notes_done", _wait)
    builder.add_node("reviewer", _reviewer.reviewer_node, input_schema=_state.ReviewTask)
    builder.add_node("reviews_done", _wait)
    builder.add_node("fixer", _analyst.fixer_node, input_schema=_state.ReviewTask)
    builder.add_node("aggregates", _aggregates.aggregates_node)
    builder.add_node("flows", _flows.flows_node)
    builder.add_node("flow_writer", _flow_writer.flow_writer_node)
    builder.add_node("team_prompt", _team_prompt.team_prompt_node)
    builder.add_node("overview_writer", _overview_writer.overview_writer_node)
    builder.add_node("examiner", _examiner.examiner_node, input_schema=_state.ExaminerTask)
    builder.add_node("questions", _questions.questions_node)
    builder.add_node("index", _index.index_node)
    builder.add_edge(START, "scan")
    builder.add_conditional_edges("scan", _after_scan, {"koniec": END, "planner": "planner", "load_notes": "load_notes"})
    builder.add_edge("load_notes", "aggregates")
    builder.add_conditional_edges("planner", _to_analysts, ["analyst", "aggregates"])
    builder.add_edge("analyst", "notes_done")
    builder.add_conditional_edges("notes_done", _to_reviewers, ["reviewer", "aggregates"])
    builder.add_edge("reviewer", "reviews_done")
    builder.add_conditional_edges("reviews_done", _to_fixes, ["fixer", "aggregates"])
    builder.add_edge("fixer", "notes_done")
    builder.add_edge("aggregates", "flows")
    builder.add_edge("flows", "flow_writer")
    builder.add_edge("flow_writer", "team_prompt")
    builder.add_edge("team_prompt", "overview_writer")
    builder.add_conditional_edges("overview_writer", _to_examiners, ["examiner", "questions"])
    builder.add_edge("examiner", "questions")
    builder.add_edge("questions", "index")
    builder.add_edge("index", END)
    graph = builder.compile()
    return graph


def run_graph(
    project: str,
    ctx: _context.RunContext,
) -> _state.RunState:
    """Uruchamia graf przebiegu dla katalogu robota i zwraca stan końcowy.

    Po co: `main.py` nie zna LangGrapha - woła jedną funkcję.

    Uwaga: liczba równoległych wywołań (analitycy) jest ograniczona przez `llm.max_concurrency`.
    """
    final_state = build_graph().invoke({"project": project}, context=ctx, config={"max_concurrency": ctx.config.llm.max_concurrency})
    return final_state
