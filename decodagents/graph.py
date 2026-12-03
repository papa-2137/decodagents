"""Graf przebiegu LangGraph: węzły i krawędzie od skanu do wyników.

Istnieje jako jedno miejsce, w którym widać kolejność etapów przebiegu. Każdy węzeł
jest cienką nakładką na czystą funkcję (reguła 2 w `AGENTS.md`): funkcję da się wywołać
i przetestować bez grafu. Na razie: `scan` → `planner` → `analyst` (jeden na plik, przez
`Send`, równolegle) → koniec; przy `--tylko-skan` przebieg kończy się po `scan`.
Warstwa: graf, uruchamiany przez `main.py`.
"""

import datetime

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.types import Send

import decodagents.agents.analyst as _analyst
import decodagents.agents.planner as _planner
import decodagents.context as _context
import decodagents.formats as _formats
import decodagents.map_report as _map_report
import decodagents.model as _model
import decodagents.output as _output
import decodagents.scanner as _scanner
import decodagents.state as _state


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
    """Wybiera krawędź po skanie: koniec przy `--tylko-skan`, inaczej planner."""
    target = "koniec" if runtime.context.only_scan else "planner"
    return target


def _to_analysts(
    state: _state.RunState,
) -> list[Send] | str:
    """Rozsyła pliki do notatek: jedno zadanie `analyst` na plik; bez plików do notatek - koniec."""
    tasks = [
        Send("analyst", {"project_map": state["project_map"], "plan": state["plan"], "entry": entry})
        for entry in _planner.note_files(state["project_map"])
    ]
    targets = tasks or END
    return targets


# --- Graf ---

def build_graph() -> CompiledStateGraph:
    """Zwraca skompilowany graf przebiegu (`StateGraph` ze stanem `RunState` i kontekstem `RunContext`).

    Po co: kolejność etapów w jednym miejscu; kolejne kroki dopisują węzły i krawędzie.

    Uwaga: kontekst nie jest częścią stanu - podaje się go przy `invoke(..., context=ctx)`.
    Analitycy dostają zadania przez `Send` (każdy swój plik), a ich wyniki zbiera reducer
    listy `notes` w stanie.
    """
    builder = StateGraph(_state.RunState, context_schema=_context.RunContext)
    builder.add_node("scan", scan_node)
    builder.add_node("planner", _planner.planner_node)
    builder.add_node("analyst", _analyst.analyst_node, input_schema=_state.AnalystTask)
    builder.add_edge(START, "scan")
    builder.add_conditional_edges("scan", _after_scan, {"koniec": END, "planner": "planner"})
    builder.add_conditional_edges("planner", _to_analysts, ["analyst", END])
    builder.add_edge("analyst", END)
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
