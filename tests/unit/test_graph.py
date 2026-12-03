"""Testy grafu przebiegu (`decodagents/graph.py`): węzeł skanu i uruchomienie grafu z kontekstem."""

import os

import decodagents.config as _config
import decodagents.context as _context
import decodagents.graph as _graph
import decodagents.knowledge as _knowledge
import decodagents.progress as _progress
import tests.fakes as _fakes
import tests.unit.test_planner as _test_planner


_REPO_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_EXAMPLE = os.path.join(_REPO_DIR, "tests", "przyklady", "python")


# --- Dane testowe ---

def _context_for(
    output_dir: str,
    only_scan: bool = False,
) -> _context.RunContext:
    """Zwraca kontekst przebiegu z configiem i wiedzą repo, logiem bez ekranu, udawanym modelem z dobrym planem."""
    config = _config.load_config(os.path.join(_REPO_DIR, "config.yaml"))
    knowledge = _knowledge.load_knowledge(
        os.path.join(_REPO_DIR, "wiedza"), os.path.join(_REPO_DIR, "zespol", "wiedza"), os.path.join(_REPO_DIR, "formaty"),
    )
    run_log = _progress.RunLog(os.path.join(output_dir, "_robocze", "run_log.txt"), show_on_screen=False)
    model = _fakes.FakeChatModel(responses=[_test_planner.GOOD_PLAN])
    ctx = _context.RunContext(
        config=config, knowledge=knowledge, output_dir=output_dir, run_log=run_log, only_scan=only_scan,
        make_model=lambda config, agent: model,
    )
    return ctx


# --- Graf ---

def test_graph_nodes_and_edges() -> None:
    """Graf: start → scan, po scan warunkowo planner albo koniec, planner → koniec."""
    graph = _graph.build_graph().get_graph()

    assert {"scan", "planner"} <= set(graph.nodes)
    assert {(edge.source, edge.target, edge.conditional) for edge in graph.edges} == {
        ("__start__", "scan", False),
        ("scan", "planner", True),
        ("scan", "__end__", True),
        ("planner", "__end__", False),
    }


def test_run_graph_puts_map_into_state_and_writes_it(
    tmp_path,
) -> None:
    """Przebieg grafu: mapa projektu w stanie końcowym, `_robocze/mapa.md` na dysku, linia skanu w logu."""
    ctx = _context_for(str(tmp_path))

    final_state = _graph.run_graph(_EXAMPLE, ctx)

    assert final_state["project"] == _EXAMPLE
    assert final_state["project_map"].framework == "roboforge.md"
    assert final_state["plan"].summary.startswith("Mini robot")
    assert os.path.isfile(os.path.join(str(tmp_path), "_robocze", "mapa.md"))
    assert os.path.isfile(os.path.join(str(tmp_path), "_robocze", "plan.md"))
    with open(ctx.run_log.path, encoding="utf-8") as file:
        assert "scan: 7 plików, technologia: python, framework: roboforge.md" in file.read()


def test_only_scan_ends_after_scan(
    tmp_path,
) -> None:
    """`--tylko-skan`: krawędź warunkowa kończy przebieg po skanie - bez planu i bez wywołań modelu."""
    ctx = _context_for(str(tmp_path), only_scan=True)

    final_state = _graph.run_graph(_EXAMPLE, ctx)

    assert "plan" not in final_state
    assert ctx.usage == {}


def test_scan_works_without_graph(
    tmp_path,
) -> None:
    """Czysta funkcja `scan` działa bez grafu (reguła 2: logika osobno, węzeł tylko ją opakowuje)."""
    project_map = _graph.scan(_EXAMPLE, _context_for(str(tmp_path)))

    assert [hook.point for hook in project_map.hooks][:2] == ["initialization", "get_data"]
