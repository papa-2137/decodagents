"""Testy grafu przebiegu (`decodagents/graph.py`): węzeł skanu i uruchomienie grafu z kontekstem."""

import os
import re

import decodagents.config as _config
import decodagents.context as _context
import decodagents.graph as _graph
import decodagents.knowledge as _knowledge
import decodagents.progress as _progress
import threading
import time

import tests.fakes as _fakes
import tests.unit.test_analyst as _test_analyst
import tests.unit.test_planner as _test_planner


_REPO_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_EXAMPLE = os.path.join(_REPO_DIR, "tests", "przyklady", "python")


# --- Dane testowe ---

NO_REMARKS = "## Uwagi\nBrak.\n"


def flow_for_prompt(
    messages: list,
) -> str:
    """Udawany autor przebiegu: opisy etapów z listy „Etapy do opisania” promptu (te same numery i nazwy) i akapit o ponowieniach."""
    user = messages[1].content
    stages = re.findall(r"^(\d+)\. \*\*(.+?)\*\*$", user.split("Etapy do opisania")[1], flags=re.M)
    lines = [f"{number}. **{name}**\n   Robot wykonuje etap {name} według [main.py](notatki/main.py.md)." for number, name in stages]
    reply = "## Opis etapów\n" + "\n".join(lines) + "\n\n## Ponowienia i błędy\nBłąd techniczny jest ponawiany (według wiedzy frameworka).\n"
    return reply


def transaction_for_prompt(
    messages: list,
) -> str:
    """Udawany autor przebiegu transakcji: dwa kroki na pierwszym pliku ze szkieletu, decyzja i graf przejść spełniający kontrolę."""
    user = messages[1].content
    found = re.search(r"^- \[(.+?)\]\((.+?)\) - zasięg:", user, flags=re.M)
    path, note = found.groups() if found else ("main.py", "notatki/main.py.md")
    reply = (
        "## Czym jest transakcja\nJeden element listy z etapu pobrania danych (według wiedzy frameworka).\n\n"
        f"## Kroki\n1. **Odczyt elementu** ([{path}:1]({note}))\n   Robot czyta element.\n"
        f"2. **Zapis wyniku** ([{path}:2]({note}))\n   Robot zapisuje wynik.\n\n"
        f"## Decyzje\n- Pusty element - transakcja kończy się bez zapisu ([{path}]({note})).\n\n"
        "## Błąd biznesowy a techniczny\nBłąd techniczny jest ponawiany (według wiedzy frameworka).\n\n"
        "## Stany końcowe\n- Zapisana.\n- Pominięta.\n\n"
        "## Przejścia\n- start -> 1 - zwykłe - początek transakcji\n- 1 -> 2 - warunek - element niepusty\n"
        "- 1 -> koniec - warunek - element pusty\n- 2 -> koniec - zwykłe - po zapisie\n"
    )
    return reply


def plain_for_prompt(
    messages: list,
) -> str:
    """Udawany autor przebiegu bez frameworka: krok na każdy fragment notatki, z odsyłaczem do jej pliku."""
    user = messages[1].content
    fragments = re.findall(r'<notatka_fragment plik="(.+?)" notatka="(.+?)"', user)
    lines = [f"{number}. **Krok {path}** ([{path}:1]({note}))\n   Robot wykonuje kod pliku." for number, (path, note) in enumerate(fragments, start=1)]
    reply = "## Przebieg\n" + "\n".join(lines) + "\n"
    return reply


def overview_for_prompt(
    messages: list,
) -> str:
    """Udawany autor przeglądu: trzy sekcje z odsyłaczem do pierwszej notatki z listy `<notatki>`."""
    user = messages[1].content
    note = user.split("<notatki>\n")[1].split("\n")[0]
    link = f"[{note[len('notatki/'):-len('.md')]}]({note})"
    reply = (
        f"## Co robi robot\nRobot liczy kwoty zamówień {link}.\n\n"
        f"## Przepływ od początku do końca\n1. Start robota {link}.\n2. Zapis wyniku {link}.\n\n"
        f"## Najważniejsze ryzyka\n- Brak pliku wejściowego kończy uruchomienie {link}.\n"
    )
    return reply


def examiner_for_prompt(
    messages: list,
) -> str:
    """Udawany egzaminator: wszystkie grupy, jedno pytanie w grupie Pliki o pierwszą linię badanego pliku."""
    path = re.search(r'<kod plik="(.+?)">', messages[1].content).group(1)
    empty = "".join(f"## {name}\nBrak.\n\n" for name in ("Przebieg", "Transakcja", "Dane", "Błędy", "Ustawienia", "Systemy"))
    reply = empty + f"## Pliki\n1. Do czego służy plik `{path}`?\n   - Gdzie w kodzie: `{path}`:1\n   - Źródło: egzaminator\n"
    return reply


def flows_and_overview(
    messages: list,
) -> str:
    """Udawany model kroków po notatkach: autor przeglądu, egzaminator albo autor przebiegu bez frameworka."""
    if "Napisz przegląd robota" in messages[1].content:
        return overview_for_prompt(messages)
    if "Ułóż pytania kontrolne" in messages[1].content:
        return examiner_for_prompt(messages)
    return plain_for_prompt(messages)


def _respond(
    messages: list,
) -> str:
    """Udawany model: plannerowi oddaje dobry plan, analitykowi dobrą notatkę; dla `src/raport.py` rzuca błąd."""
    user = messages[1].content
    if "Opisz plik `src/raport.py`" in user:
        raise ConnectionError("serwer modelu nie odpowiada")
    if "Zrecenzuj notatkę" in user:
        reply = NO_REMARKS
    elif "<mapa_projektu>" in user:
        reply = _test_planner.GOOD_PLAN
    elif "Ułóż pytania kontrolne" in user:
        reply = examiner_for_prompt(messages)
    elif "Napisz przegląd robota" in user:
        reply = overview_for_prompt(messages)
    elif "Napisz przebieg jednego uruchomienia" in user:
        reply = plain_for_prompt(messages)
    elif "Napisz sekcje opisowe przebiegu transakcji" in user:
        reply = transaction_for_prompt(messages)
    elif "Napisz sekcje opisowe przebiegu" in user:
        reply = flow_for_prompt(messages)
    else:
        reply = _test_analyst.note_for_prompt(messages)
    return reply


def _context_for(
    output_dir: str,
    only_scan: bool = False,
    respond: object = _respond,
    from_notes: bool = False,
) -> _context.RunContext:
    """Zwraca kontekst przebiegu z configiem i wiedzą repo, logiem bez ekranu i udawanym modelem."""
    config = _config.load_config(os.path.join(_REPO_DIR, "config.yaml"))
    knowledge = _knowledge.load_knowledge(
        os.path.join(_REPO_DIR, "wiedza"), os.path.join(_REPO_DIR, "zespol", "wiedza"), os.path.join(_REPO_DIR, "formaty"),
    )
    run_log = _progress.RunLog(os.path.join(output_dir, "_robocze", "run_log.txt"), show_on_screen=False)
    model = _fakes.FakeChatModel(respond=respond)
    ctx = _context.RunContext(
        config=config, knowledge=knowledge, output_dir=output_dir, run_log=run_log, only_scan=only_scan, from_notes=from_notes,
        make_model=lambda config, agent: model,
    )
    return ctx


# --- Graf ---

def test_graph_nodes_and_edges() -> None:
    """Graf: scan → planner albo load_notes → analitycy (Send) → zbieracz → recenzenci (Send) → zbieracz → poprawki (Send) → zbieracz notatek."""
    graph = _graph.build_graph().get_graph()

    assert {"scan", "planner", "load_notes", "analyst", "notes_done", "reviewer", "reviews_done", "fixer", "aggregates", "flows", "flow_writer", "team_prompt", "overview_writer", "examiner", "questions", "index"} <= set(graph.nodes)
    assert {(edge.source, edge.target, edge.conditional) for edge in graph.edges} == {
        ("__start__", "scan", False),
        ("scan", "planner", True),
        ("scan", "load_notes", True),
        ("scan", "__end__", True),
        ("load_notes", "aggregates", False),
        ("planner", "analyst", True),
        ("planner", "aggregates", True),
        ("analyst", "notes_done", False),
        ("notes_done", "reviewer", True),
        ("notes_done", "aggregates", True),
        ("reviewer", "reviews_done", False),
        ("reviews_done", "fixer", True),
        ("reviews_done", "aggregates", True),
        ("fixer", "notes_done", False),
        ("aggregates", "flows", False),
        ("flows", "flow_writer", False),
        ("flow_writer", "team_prompt", False),
        ("team_prompt", "overview_writer", False),
        ("overview_writer", "examiner", True),
        ("overview_writer", "questions", True),
        ("examiner", "questions", False),
        ("questions", "index", False),
        ("index", "__end__", False),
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
    assert os.path.isfile(os.path.join(str(tmp_path), "notatki", "src", "pomocnik.py.md"))
    for name in ("dane.md", "bledy.md", "ustawienia.md", "slowniczek.md", "index.md", "AGENTS.md", "przebieg_frameworku.md",
                 "przebieg_transakcji.md", "przeglad.md", "pytania_kontrolne.md", "_robocze/szkielety/przebieg_frameworku.md", "_robocze/szkielety/przebieg_transakcji.md"):
        assert os.path.isfile(os.path.join(str(tmp_path), name))
    with open(os.path.join(str(tmp_path), "index.md"), encoding="utf-8") as file:
        assert "- [przeglad.md](przeglad.md) - Szeroki obraz robota" in file.read()
    with open(ctx.run_log.path, encoding="utf-8") as file:
        assert "scan: 7 plików, technologia: python, framework: roboforge.md" in file.read()


def test_one_failing_file_does_not_stop_the_run(
    tmp_path,
) -> None:
    """Analitycy: notatka dla każdego niepustego pliku do notatek; błąd jednego pliku trafia do stanu i logu, reszta powstaje."""
    ctx = _context_for(str(tmp_path))

    final_state = _graph.run_graph(_EXAMPLE, ctx)

    outcomes = final_state["notes"]
    assert sorted(outcomes) == ["config.yml", "main.py", "run.bat", "src/pomocnik.py", "src/raport.py", "src/wspolne.py"]
    assert outcomes["src/raport.py"].error == "LlmError: src/raport.py: błąd wywołania modelu - ConnectionError: serwer modelu nie odpowiada"
    assert outcomes["src/raport.py"].note == ""
    assert outcomes["main.py"].note == "notatki/main.py.md"
    assert not os.path.exists(os.path.join(str(tmp_path), "notatki", "src", "raport.py.md"))
    with open(ctx.run_log.path, encoding="utf-8") as file:
        log = file.read()
    assert "analyst: src/raport.py: BRAK NOTATKI - LlmError" in log
    assert ctx.usage["analyst"].calls == 5


def test_analysts_respect_max_concurrency(
    tmp_path,
) -> None:
    """Równolegle działa najwyżej `llm.max_concurrency` analityków."""
    lock = threading.Lock()
    counters = {"active": 0, "peak": 0}

    def slow_respond(
        messages: list,
    ) -> str:
        """Udawany model z opóźnieniem, liczący jednoczesne wywołania."""
        with lock:
            counters["active"] += 1
            counters["peak"] = max(counters["peak"], counters["active"])
        time.sleep(0.05)
        with lock:
            counters["active"] -= 1
        reply = _respond(messages)
        return reply

    ctx = _context_for(str(tmp_path), respond=slow_respond)
    ctx.config.llm.max_concurrency = 2
    ctx.config.analysis.review_rounds = 0

    final_state = _graph.run_graph(_EXAMPLE, ctx)

    assert len(final_state["notes"]) == 6
    assert counters["peak"] == 2


def test_only_scan_ends_after_scan(
    tmp_path,
) -> None:
    """`--tylko-skan`: krawędź warunkowa kończy przebieg po skanie - bez planu i bez wywołań modelu."""
    ctx = _context_for(str(tmp_path), only_scan=True)

    final_state = _graph.run_graph(_EXAMPLE, ctx)

    assert "plan" not in final_state
    assert ctx.usage == {}


def test_from_notes_loads_notes_and_plan_without_model(
    tmp_path,
) -> None:
    """`--od-notatek`: plan i notatki z poprzedniego przebiegu do stanu, bez wywołań modelu na etapie notatek (tylko autor przebiegu); braki i forma w logu."""
    _graph.run_graph(_EXAMPLE, _context_for(str(tmp_path)))
    notes_dir = os.path.join(str(tmp_path), "notatki")
    with open(os.path.join(notes_dir, "run.bat.md"), "w", encoding="utf-8") as file:
        file.write("# Notatka: run.bat\n\n## Cel\nUruchamia robota.\n")
    with open(os.path.join(notes_dir, "stary.py.md"), "w", encoding="utf-8") as file:
        file.write("# Notatka: stary.py\n")
    ctx = _context_for(str(tmp_path), from_notes=True)
    first_run_log = os.path.getsize(ctx.run_log.path)

    final_state = _graph.run_graph(_EXAMPLE, ctx)

    assert set(ctx.usage) == {"flow_writer", "overview_writer", "examiner"}
    assert final_state["plan"].summary.startswith("Mini robot")
    outcomes = final_state["notes"]
    assert sorted(outcomes) == ["config.yml", "main.py", "run.bat", "src/pomocnik.py", "src/raport.py", "src/wspolne.py"]
    assert outcomes["src/raport.py"].error == "brak notatki z poprzedniego przebiegu"
    assert outcomes["main.py"].note == "notatki/main.py.md"
    assert outcomes["main.py"].problems == []
    assert outcomes["main.py"].reviewed
    assert outcomes["run.bat"].problems
    with open(ctx.run_log.path, "rb") as file:
        log = file.read()[first_run_log:].decode("utf-8")
    assert "load_notes: src/raport.py: BRAK NOTATKI" in log
    assert "load_notes: run.bat: forma - " in log
    assert "load_notes: notatki: wczytane 5/6, notatki plików spoza mapy: stary.py" in log
    assert "planner:" not in log


def test_from_notes_without_plan_gives_empty_summary(
    tmp_path,
) -> None:
    """`--od-notatek` bez `_robocze/plan.md`: pusty plan i linia w logu, notatki wczytane dalej."""
    ctx = _context_for(str(tmp_path), from_notes=True)

    final_state = _graph.run_graph(_EXAMPLE, ctx)

    assert final_state["plan"].summary == ""
    assert all(outcome.error for outcome in final_state["notes"].values())
    with open(ctx.run_log.path, encoding="utf-8") as file:
        assert "brak _robocze/plan.md - podsumowanie projektu puste" in file.read()


def test_scan_works_without_graph(
    tmp_path,
) -> None:
    """Czysta funkcja `scan` działa bez grafu (reguła 2: logika osobno, węzeł tylko ją opakowuje)."""
    project_map = _graph.scan(_EXAMPLE, _context_for(str(tmp_path)))

    assert [hook.point for hook in project_map.hooks][:2] == ["initialization", "get_data"]
