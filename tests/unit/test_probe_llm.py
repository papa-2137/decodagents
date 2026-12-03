"""Testy sprawdzeń diagnostyki modelu (`tests/probe_llm.py`) - na udawanym modelu."""

import decodagents.model as _model
import tests.fakes as _fakes
import tests.probe_llm as _probe


# --- Dane testowe ---

def _markdown(
    entries: int,
) -> str:
    """Zwraca odpowiedź Markdown zgodną z szablonem diagnostyki, z podaną liczbą pozycji."""
    lines = ["# Raport testowy", "", "## Cel", "Robot przetwarza faktury.", "", "## Funkcje"]
    lines += [f"- `funkcja_{number}` - robi krok {number}." for number in range(1, entries + 1)]
    lines += ["", "## Uwagi", "Brak uwag. Koniec."]
    text = "\n".join(lines)
    return text


def _model_answering(
    entries: int,
) -> _fakes.FakeChatModel:
    """Zwraca udawany model, który odpowiada poprawnie, a w Markdown daje podaną liczbę pozycji."""

    def _respond(
        messages: list,
    ) -> str:
        """Dobiera odpowiedź do pytania z ostatniej wiadomości."""
        question = str(messages[-1].content)
        if "jednym słowem" in question:
            answer = "OK"
        elif "stolicą" in question:
            answer = "Stolicą Polski jest Warszawa."
        else:
            answer = _markdown(entries)
        return answer

    model = _fakes.FakeChatModel(respond=_respond)
    return model


# --- Sprawdzenia ---

def test_all_checks_pass_on_correct_answers() -> None:
    """Poprawne odpowiedzi dają trzy sprawdzenia OK i po jednej linii logu na wywołanie."""
    log_lines = []

    usage = _model.UsageStats(model="model-testowy")

    results = _probe.run_checks(_model_answering(40), log_lines.append, usage)

    assert [ok for _, ok, _ in results] == [True, True, True]
    assert len(log_lines) == 3
    assert usage.calls == 3


def test_too_few_entries_fail_markdown_check() -> None:
    """Za mało pozycji w liście daje błąd sprawdzenia formy z liczbą pozycji."""
    results = _probe.run_checks(_model_answering(12), [].append)

    name, ok, detail = results[2]
    assert not ok
    assert "pozycji listy: 12" in detail


def test_model_error_does_not_stop_other_checks() -> None:
    """Ucięta odpowiedź w jednym sprawdzeniu daje BŁĄD, a pozostałe sprawdzenia i tak się wykonują."""
    model = _fakes.FakeChatModel(responses=[_fakes.FakeResponse("ucięte", "length")])

    results = _probe.run_checks(model, [].append)

    assert len(results) == 3
    assert all(not ok for _, ok, _ in results)
    assert "max_tokens" in results[0][2]
