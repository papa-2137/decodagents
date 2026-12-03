"""Testy wspólnego wywołania z kontrolą formy (`decodagents/generate.py`) na udawanym modelu."""

import os

import pytest
from langchain_core.messages import HumanMessage

import decodagents.config as _config
import decodagents.context as _context
import decodagents.formats as _formats
import decodagents.generate as _generate
import decodagents.llm as _llm
import decodagents.model as _model
import decodagents.progress as _progress
import tests.fakes as _fakes


_REPO_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

_GOOD = "## Cel\nRobot liczy zamówienia.\n\n## Pliki\n- `a.py` - wejście\n"
_ONE_PROBLEM = "## Cel\nRobot liczy zamówienia.\n\n## Pliki\n- a.py wejście\n"
_TWO_PROBLEMS = "## Cel\n\n## Pliki\n- a.py wejście\n"


# --- Dane testowe ---

def _template(
    tmp_path,
) -> _model.Template:
    """Zapisuje i wczytuje mały szablon: wymagany cel i lista plików według wzoru."""
    text = (
        "## Cel\n<!-- wymagane | linie: cel | scalanie: cel\nJedno zdanie. -->\n\n"
        "## Pliki\n<!-- opcjonalne | linie: pliki\nwzór: - `<plik>` - <opis>\n-->\n"
    )
    with open(os.path.join(str(tmp_path), "maly.md"), "w", encoding="utf-8") as file:
        file.write(text)
    template = _formats.load_template(str(tmp_path), "maly")
    return template


def _context_with(
    tmp_path,
    model: _fakes.FakeChatModel,
    attempts: int = 2,
) -> _context.RunContext:
    """Zwraca kontekst z configiem repo, udawanym modelem i limitem poprawek `attempts`."""
    config = _config.load_config(os.path.join(_REPO_DIR, "config.yaml"))
    config.llm.form_fix_attempts = attempts
    run_log = _progress.RunLog(os.path.join(str(tmp_path), "run_log.txt"), show_on_screen=False)
    ctx = _context.RunContext(
        config=config, knowledge=[], output_dir=str(tmp_path), run_log=run_log,
        make_model=lambda config, agent: model,
    )
    return ctx


def _run(
    tmp_path,
    responses: list,
    attempts: int = 2,
    extra_check: object = None,
) -> tuple:
    """Woła `generate` z udawanym modelem; zwraca wynik, model i kontekst."""
    model = _fakes.FakeChatModel(responses=responses)
    ctx = _context_with(tmp_path, model, attempts)
    result = _generate.generate(ctx, "planner", [HumanMessage(content="Napisz.")], _template(tmp_path), "", "test.py", extra_check)
    return result, model, ctx


# --- Scenariusze ---

def test_good_answer_first_time(
    tmp_path,
) -> None:
    """Dobra forma od razu: jedno wywołanie, brak problemów, zużycie agenta policzone."""
    result, model, ctx = _run(tmp_path, [_GOOD])

    assert (result.text, result.problems, result.answers, model.calls) == (_GOOD, [], 1, 1)
    assert ctx.usage["planner"].calls == 1


def test_good_after_fix(
    tmp_path,
) -> None:
    """Zła forma, potem dobra: druga prośba ma poprzednią odpowiedź i listę problemów z `poprawa_formy.md`."""
    result, model, ctx = _run(tmp_path, [_ONE_PROBLEM, _GOOD])

    assert (result.text, result.problems, result.answers, model.calls) == (_GOOD, [], 2, 2)
    assert model.last_messages[1].content == _ONE_PROBLEM
    assert "nie pasuje do wzoru" in model.last_messages[2].content
    assert "oddaj cały dokument od nowa" in model.last_messages[2].content
    with open(ctx.run_log.path, encoding="utf-8") as file:
        log = file.read()
    assert "planner: test.py: forma - 1 problemów, poprawka 1/2" in log
    assert "planner:   - [Pliki] linia" in log
    assert "planner: test.py (poprawka 1/2): model - próba 1" in log


def test_bad_after_limit(
    tmp_path,
) -> None:
    """Zła forma po limicie poprawek: 1 + limit wywołań, tekst z problemami, linia w logu."""
    result, model, ctx = _run(tmp_path, [_ONE_PROBLEM], attempts=2)

    assert (result.text, len(result.problems), result.answers, model.calls) == (_ONE_PROBLEM, 1, 3, 3)
    with open(ctx.run_log.path, encoding="utf-8") as file:
        assert "po 3 odpowiedziach zostało 1 problemów" in file.read()


def test_worse_fix_keeps_better_version(
    tmp_path,
) -> None:
    """Poprawka z większą liczbą problemów nie zastępuje lepszej wersji."""
    result, model, ctx = _run(tmp_path, [_ONE_PROBLEM, _TWO_PROBLEMS], attempts=1)

    assert (result.text, len(result.problems), result.answers) == (_ONE_PROBLEM, 1, 2)


def test_zero_attempts_means_single_call(
    tmp_path,
) -> None:
    """Limit 0: jedno wywołanie bez poprawek."""
    result, model, ctx = _run(tmp_path, [_ONE_PROBLEM], attempts=0)

    assert (model.calls, len(result.problems)) == (1, 1)


def test_extra_check_problems_are_added(
    tmp_path,
) -> None:
    """Dodatkowa kontrola (np. zgodność z kodem) dokłada swoje problemy i wymusza poprawkę."""
    def no_b(
        text: str,
    ) -> list[str]:
        """Zgłasza problem, gdy tekst wspomina nieistniejący plik `b.py`."""
        return ["Plik `b.py` nie istnieje w projekcie."] if "b.py" in text else []

    result, model, ctx = _run(tmp_path, [_GOOD.replace("a.py", "b.py"), _GOOD], extra_check=no_b)

    assert (result.text, result.problems, model.calls) == (_GOOD, [], 2)
    assert "`b.py` nie istnieje" in model.last_messages[2].content


def test_model_error_is_passed_on(
    tmp_path,
) -> None:
    """Ucięta odpowiedź (`LlmError`) przechodzi do wołającego - generate jej nie ukrywa."""
    with pytest.raises(_llm.LlmError, match="ucięta"):
        _run(tmp_path, [_fakes.FakeResponse("## Cel\nRo", finish_reason="length")])


def test_empty_optional_section_is_filled_without_fix_call(
    tmp_path,
) -> None:
    """Pusta sekcja opcjonalna: kod wpisuje `Brak.` sam, bez wywołania poprawki."""
    result, model, ctx = _run(tmp_path, ["## Cel\nRobot liczy zamówienia.\n\n## Pliki\n"])

    assert (result.problems, model.calls) == ([], 1)
    assert result.text.rstrip().endswith("## Pliki\nBrak.")
