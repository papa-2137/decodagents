"""Testy egzaminatora (`agents/examiner.py`) na udawanym modelu i rozsyłania do egzaminatorów w grafie."""

import types

import pytest

import decodagents.agents.examiner as _examiner
import decodagents.formats as _formats
import decodagents.graph as _graph
import decodagents.model as _model
import tests.fakes as _fakes
import tests.unit.test_flows as _test_flows
import tests.unit.test_graph as _test_graph


_GOOD = "## Dane\n1. Skąd kwota?\n   - Gdzie w kodzie: `main.py`:3, `main.py`:7\n   - Źródło: egzaminator\n"


# --- Kontrola ---

@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (_GOOD, []),
        (_GOOD + "2. Drugie?\n   - Gdzie w kodzie: `main.py`:1\n   - Źródło: egzaminator\n3. Trzecie?\n   - Gdzie w kodzie: `main.py`:2\n   - Źródło: egzaminator\n",
         ["[Pytania] potrzeba od 1 do 2 pytań w sumie we wszystkich grupach, jest: 3."]),
        ("## Dane\nBrak.\n", ["[Pytania] potrzeba od 1 do 2 pytań w sumie we wszystkich grupach, jest: 0."]),
        (_GOOD.replace("`main.py`:7", "`src/inny.py`:7"), ["[Dane] pytanie 1: miejsce `src/inny.py`:7 - wskazuj tylko plik `main.py`."]),
        (_GOOD.replace("`main.py`:7", "`main.py`:40"), ["[Dane] pytanie 1: linia 40 poza plikiem (plik ma 31 linii)."]),
    ],
    ids=["poprawne", "za_duzo", "brak_pytan", "obcy_plik", "linia_poza_plikiem"],
)
def test_check_questions(
    text: str,
    expected: list[str],
) -> None:
    """Pytania egzaminatora: od 1 do limitu, miejsca tylko w badanym pliku i w jego zakresie linii."""
    template = _formats.model_part(_test_flows._template("pytania_kontrolne"))

    assert _examiner.check_questions(text, template, "main.py", 31, 2) == expected


# --- Egzaminator ---

def test_examine_file_retries_on_line_outside_file(
    tmp_path,
) -> None:
    """Linia spoza pliku wraca do modelu; prompt: kod z numerami linii, rola, limit pytań, bez notatki."""
    ctx = _test_graph._context_for(str(tmp_path))
    project_map = _graph.scan(_test_graph._EXAMPLE, ctx)
    entry = next(item for item in project_map.files if item.path == "main.py")
    prompts = []
    fix_requests = []

    def respond(
        messages: list,
    ) -> str:
        """Pierwsza odpowiedź z linią 999, druga poprawna."""
        prompts.append(messages[1].content)
        fix_requests.append(messages[-1].content)
        reply = _test_graph.examiner_for_prompt(messages)
        if len(prompts) == 1:
            reply = reply.replace("`main.py`:1", "`main.py`:999")
        return reply

    ctx.make_model = lambda config, agent: _fakes.FakeChatModel(respond=respond)

    text = _examiner.examine_file(project_map, entry, ctx)

    assert len(prompts) == 2
    assert "linia 999 poza plikiem" in fix_requests[1]
    assert prompts[0].startswith("Ułóż pytania kontrolne do pliku `main.py` robota `python` - najwyżej 3 pytań")
    assert "Rola pliku: source." in prompts[0]
    assert '<kod plik="main.py">\n' in prompts[0] and "## Cel" not in prompts[0]
    assert "`main.py`:1" in text
    assert ctx.usage["examiner"].calls == 2


def test_examiner_node_model_error_gives_empty_questions(
    tmp_path,
) -> None:
    """Błąd modelu: pusty tekst pytań dla pliku i wpis BRAK PYTAŃ w logu, bez wyjątku."""
    ctx = _test_graph._context_for(str(tmp_path))
    project_map = _graph.scan(_test_graph._EXAMPLE, ctx)
    entry = next(item for item in project_map.files if item.path == "main.py")

    def fail(
        messages: list,
    ) -> str:
        """Udawany model, który nie odpowiada."""
        raise ConnectionError("serwer modelu nie odpowiada")

    ctx.make_model = lambda config, agent: _fakes.FakeChatModel(respond=fail)

    update = _examiner.examiner_node({"project_map": project_map, "entry": entry}, types.SimpleNamespace(context=ctx))

    assert update == {"questions": {"main.py": ""}}
    with open(ctx.run_log.path, encoding="utf-8") as file:
        assert "examiner: main.py: BRAK PYTAŃ" in file.read()


def test_examiners_only_for_noted_files_and_off_by_config(
    tmp_path,
) -> None:
    """Rozsyłanie: jedno zadanie na plik z notatką; `questions.examiner: false` - od razu węzeł `questions`."""
    ctx = _test_graph._context_for(str(tmp_path))
    project_map = _graph.scan(_test_graph._EXAMPLE, ctx)
    notes = {
        "main.py": _model.NoteOutcome(path="main.py", note="notatki/main.py.md"),
        "src/raport.py": _model.NoteOutcome(path="src/raport.py", error="brak notatki"),
    }
    state = {"project_map": project_map, "notes": notes}
    runtime = types.SimpleNamespace(context=ctx)

    tasks = _graph._to_examiners(state, runtime)

    assert [(task.node, task.arg["entry"].path) for task in tasks] == [("examiner", "main.py")]
    ctx.config.questions.examiner = False
    assert _graph._to_examiners(state, runtime) == "questions"
