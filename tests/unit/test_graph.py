"""Testy grafu przebiegu (`decodagents/graph.py`): węzeł skanu i uruchomienie grafu z kontekstem."""

import os

import decodagents.config as _config
import decodagents.context as _context
import decodagents.graph as _graph
import decodagents.knowledge as _knowledge
import decodagents.progress as _progress


_REPO_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_EXAMPLE = os.path.join(_REPO_DIR, "tests", "przyklady", "python")


# --- Dane testowe ---

def _context_for(
    output_dir: str,
) -> _context.RunContext:
    """Zwraca kontekst przebiegu z configiem i wiedzą repo, logiem bez ekranu i katalogiem wyników w `output_dir`."""
    config = _config.load_config(os.path.join(_REPO_DIR, "config.yaml"))
    knowledge = _knowledge.load_knowledge(
        os.path.join(_REPO_DIR, "wiedza"), os.path.join(_REPO_DIR, "zespol", "wiedza"), os.path.join(_REPO_DIR, "formaty"),
    )
    run_log = _progress.RunLog(os.path.join(output_dir, "_robocze", "run_log.txt"), show_on_screen=False)
    ctx = _context.RunContext(config=config, knowledge=knowledge, output_dir=output_dir, run_log=run_log)
    return ctx


# --- Graf ---

def test_graph_has_scan_node() -> None:
    """Graf ma węzeł `scan` między początkiem a końcem."""
    graph = _graph.build_graph().get_graph()

    assert "scan" in graph.nodes
    assert {(edge.source, edge.target) for edge in graph.edges} == {("__start__", "scan"), ("scan", "__end__")}


def test_run_graph_puts_map_into_state_and_writes_it(
    tmp_path,
) -> None:
    """Przebieg grafu: mapa projektu w stanie końcowym, `_robocze/mapa.md` na dysku, linia skanu w logu."""
    ctx = _context_for(str(tmp_path))

    final_state = _graph.run_graph(_EXAMPLE, ctx)

    assert final_state["project"] == _EXAMPLE
    assert final_state["project_map"].framework == "roboforge.md"
    assert os.path.isfile(os.path.join(str(tmp_path), "_robocze", "mapa.md"))
    with open(ctx.run_log.path, encoding="utf-8") as file:
        assert "scan: 7 plików, technologia: python, framework: roboforge.md" in file.read()


def test_scan_works_without_graph(
    tmp_path,
) -> None:
    """Czysta funkcja `scan` działa bez grafu (reguła 2: logika osobno, węzeł tylko ją opakowuje)."""
    project_map = _graph.scan(_EXAMPLE, _context_for(str(tmp_path)))

    assert [hook.point for hook in project_map.hooks][:2] == ["initialization", "get_data"]
