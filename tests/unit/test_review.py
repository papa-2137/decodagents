"""Testy recenzji i poprawek (`agents/reviewer.py`, `analyst.rewrite_note`, pętla w grafie) na udawanym modelu."""

import os

import pytest

import decodagents.graph as _graph
import tests.unit.test_analyst as _test_analyst
import tests.unit.test_graph as _test_graph
import tests.unit.test_planner as _test_planner


_REMARK = "## Uwagi\n- [Błędy i wyjątki] brak obsługi błędu z linii 22: komunikat i koniec\n"


# --- Udawany model ---

class _Model:
    """Udawany model zespołu: planner, analityk (także poprawka), recenzent z uwagami dla wybranego pliku."""

    def __init__(
        self,
        remarks_for: str = "",
        remark_reviews: int = 1,
    ) -> None:
        """`remarks_for` - plik, dla którego recenzent zgłasza uwagę w pierwszych `remark_reviews` recenzjach."""
        self.remarks_for = remarks_for
        self.remark_reviews = remark_reviews
        self.reviews = {}
        self.prompts = []

    def __call__(
        self,
        messages: list,
    ) -> str:
        """Oddaje odpowiedź zależną od agenta rozpoznanego po prompcie."""
        user = messages[1].content
        self.prompts.append(user)
        if "Zrecenzuj notatkę pliku" in user:
            path = user.split("Zrecenzuj notatkę pliku `")[1].split("`")[0]
            self.reviews[path] = self.reviews.get(path, 0) + 1
            reply = _REMARK if path == self.remarks_for and self.reviews[path] <= self.remark_reviews else _test_graph.NO_REMARKS
        elif "<mapa_projektu>" in user:
            reply = _test_planner.GOOD_PLAN
        else:
            reply = _test_analyst.note_for_prompt(messages)
        return reply


def _run(
    tmp_path,
    model: _Model,
    review_rounds: int = 1,
) -> tuple:
    """Uruchamia graf na mini robocie z udawanym modelem; zwraca (stan końcowy, kontekst)."""
    ctx = _test_graph._context_for(str(tmp_path), respond=model)
    ctx.config.analysis.review_rounds = review_rounds
    final_state = _graph.run_graph(_test_graph._EXAMPLE, ctx)
    result = (final_state, ctx)
    return result


# --- Scenariusze ---

def test_no_remarks_means_no_fix(
    tmp_path,
) -> None:
    """Recenzent bez uwag: każda notatka zrecenzowana raz, bez poprawek; recenzja zapisana w `_robocze/recenzje/`."""
    model = _Model()

    final_state, ctx = _run(tmp_path, model)

    notes = final_state["notes"]
    assert len(notes) == 6
    assert all((outcome.reviews, outcome.fixes, outcome.remarks) == (1, 0, []) for outcome in notes.values())
    assert ctx.usage["reviewer"].calls == 6 and ctx.usage["analyst"].calls == 6
    with open(os.path.join(str(tmp_path), "_robocze", "recenzje", "src", "pomocnik.py.runda1.md"), encoding="utf-8") as file:
        assert file.read().startswith("# Recenzja: src/pomocnik.py\n\nRunda: 1\n\n## Uwagi\nBrak.")


def test_remarks_fix_and_check_review(
    tmp_path,
) -> None:
    """Uwagi do jednego pliku: poprawka analityka z uwagami w prompcie, potem recenzja sprawdzająca bez uwag."""
    model = _Model(remarks_for="main.py")

    final_state, ctx = _run(tmp_path, model)

    main = final_state["notes"]["main.py"]
    assert (main.reviews, main.fixes, main.remarks, main.reviewed) == (2, 1, [], True)
    assert final_state["notes"]["src/pomocnik.py"].reviews == 1
    fix_prompt = next(prompt for prompt in model.prompts if "To jest poprawka Twojej notatki po recenzji" in prompt)
    assert "Opisz plik `main.py`" in fix_prompt
    assert "- [Błędy i wyjątki] brak obsługi błędu z linii 22: komunikat i koniec" in fix_prompt
    assert "<poprzednia_notatka>\n# Notatka: main.py" in fix_prompt
    assert ctx.usage["analyst"].calls == 7 and ctx.usage["reviewer"].calls == 7
    with open(ctx.run_log.path, encoding="utf-8") as file:
        log = file.read()
    assert "reviewer: main.py: recenzja 1 - uwag: 1" in log
    assert "analyst: main.py: poprawka po recenzji 1 zapisana" in log
    assert "reviewer: main.py: recenzja 2 - uwag: 0" in log


@pytest.mark.parametrize("rounds, reviews, fixes", [(1, 2, 1), (2, 3, 2)])
def test_review_rounds_limit(
    tmp_path,
    rounds: int,
    reviews: int,
    fixes: int,
) -> None:
    """Uwagi przy każdej recenzji: najwyżej `review_rounds` poprawek, po ostatniej recenzja sprawdzająca; uwagi zostają w stanie."""
    model = _Model(remarks_for="main.py", remark_reviews=99)

    final_state, ctx = _run(tmp_path, model, review_rounds=rounds)

    main = final_state["notes"]["main.py"]
    assert (main.reviews, main.fixes) == (reviews, fixes)
    assert main.remarks == ["[Błędy i wyjątki] brak obsługi błędu z linii 22: komunikat i koniec"]


def test_review_rounds_zero_disables_review(
    tmp_path,
) -> None:
    """`review_rounds: 0` - bez recenzji i poprawek."""
    model = _Model(remarks_for="main.py")

    final_state, ctx = _run(tmp_path, model, review_rounds=0)

    assert "reviewer" not in ctx.usage
    assert all(outcome.reviews == 0 for outcome in final_state["notes"].values())


def test_reviewer_prompt_has_code_note_and_project_context(
    tmp_path,
) -> None:
    """Recenzent dostaje kod z numerami linii, notatkę, wiedzę pliku i ten sam kontekst projektu co analityk."""
    model = _Model()

    _run(tmp_path, model)

    prompt = next(prompt for prompt in model.prompts if "Zrecenzuj notatkę pliku `src/pomocnik.py`" in prompt)
    assert "5 | def policz(zamowienie):" in prompt
    assert "<notatka plik=\"src/pomocnik.py\">\n# Notatka: src/pomocnik.py" in prompt
    assert '<wiedza plik="python.md"' in prompt
    assert "<kontekst_projektu>" in prompt
    assert "Mini robot na frameworku roboforge" in prompt
    assert "- `main.py` - w punktach frameworka: automation_process" in prompt
    assert "- `main.py`:1 - uruchamiany z run.bat:3" in prompt


def test_chunked_file_is_reviewed_and_fixed_by_editor(
    tmp_path,
) -> None:
    """Plik opisany po kawałkach: recenzja z całym kodem, poprawkę nanosi redaktor (notatka + uwagi, bez kodu), potem recenzja sprawdzająca."""
    model = _Model(remarks_for="main.py")
    ctx = _test_graph._context_for(str(tmp_path / "wyniki"), respond=model)
    ctx.config.analysis.chunk_lines = 50
    ctx.config.llm.agents["editor"] = ctx.config.llm.agents["analyst"]
    editor_prompts = []

    def respond(
        messages: list,
    ) -> str:
        """Kawałki i redaktor jak w testach analityka, reszta jak udawany zespół; zapamiętuje prompty redaktora."""
        system, user = messages[0].content, messages[1].content
        if "redaktorem" in system:
            editor_prompts.append(user)
        if "Zrecenzuj notatkę pliku" in user:
            reply = model(messages)
        elif "kawałek" in user.lower() or "redaktorem" in system:
            reply = _test_analyst._chunk_note(messages)
        else:
            reply = model(messages)
        return reply

    ctx.make_model = lambda config, agent: _test_analyst._fakes.FakeChatModel(respond=respond)

    final_state = _graph.run_graph(_test_analyst._long_robot(tmp_path), ctx)

    outcome = final_state["notes"]["main.py"]
    assert (outcome.chunked, outcome.reviews, outcome.fixes, outcome.remarks) == (True, 2, 1, [])
    review_prompt = next(prompt for prompt in model.prompts if "Zrecenzuj notatkę pliku `main.py`" in prompt)
    assert "120 |     x = 6" in review_prompt
    fix_prompt = editor_prompts[-1]
    assert "Popraw notatkę pliku `main.py`" in fix_prompt
    assert "- [Błędy i wyjątki] brak obsługi błędu z linii 22: komunikat i koniec" in fix_prompt
    assert '<notatka plik="main.py">\n# Notatka: main.py' in fix_prompt
    assert "x = 1" not in fix_prompt
    assert ctx.usage["editor"].calls == 2
    with open(ctx.run_log.path, encoding="utf-8") as file:
        log = file.read()
    assert "main.py (poprawka po recenzji, redaktor)" in log
    assert "reviewer: main.py: recenzja 2 - uwag: 0" in log
