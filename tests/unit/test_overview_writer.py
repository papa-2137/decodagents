"""Testy autora przeglądu (`agents/overview_writer.py`) na udawanym modelu."""

import os

import pytest

import decodagents.agents.overview_writer as _overview_writer
import decodagents.formats as _formats
import decodagents.model as _model
import tests.fakes as _fakes
import tests.unit.test_flows as _test_flows
import tests.unit.test_graph as _test_graph


_NOTES = {"notatki/main.py.md", "notatki/src/raport.py.md"}
_FILES = {"przebieg.md", "bledy.md", "index.md"}
_GOOD = (
    "## Co robi robot\nRobot liczy kwoty [main.py](notatki/main.py.md).\n\n"
    "## Przepływ od początku do końca\n1. Start [main.py](notatki/main.py.md).\n"
    "2. Raport [src/raport.py](notatki/src/raport.py.md), szczegóły w [przebieg.md](przebieg.md).\n\n"
    "## Najważniejsze ryzyka\n- Brak pliku kończy uruchomienie [main.py](notatki/main.py.md#bledy).\n"
)


# --- Dane testowe ---

def _setup(
    tmp_path,
) -> tuple:
    """Zwraca (mapa, kontekst, wyniki plików) mini robota z notatkami, przebiegiem i agregatem na dysku."""
    project_map, ctx, notes = _test_flows._setup(tmp_path)
    outcomes = {}
    for path, note_path, text in notes:
        full = os.path.join(str(tmp_path), *note_path.split("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as file:
            file.write(text)
        outcomes[path] = _model.NoteOutcome(path=path, note=note_path)
    for name, text in (("przebieg_transakcji.md", "# Przebieg transakcji: python\n"), ("bledy.md", "# Błędy: python\n")):
        with open(os.path.join(str(tmp_path), name), "w", encoding="utf-8") as file:
            file.write(text)
    result = (project_map, ctx, outcomes)
    return result


# --- Kontrola odsyłaczy ---

@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (("", ""), []),
        (("(notatki/src/raport.py.md)", "(notatki/src/inny.py.md)"),
         ["[Odsyłacze] `notatki/src/inny.py.md` nie prowadzi do istniejącej notatki ani pliku wyniku.",
          "[Przepływ od początku do końca] pozycja bez odsyłacza do notatki: 2. Raport [src/raport.py](notatki/src/inny.py.md), szczegóły w [przebieg.md](przebieg.md)."]),
        (("Robot liczy kwoty [main.py](notatki/main.py.md).", "Robot liczy kwoty."),
         ["[Co robi robot] potrzebny co najmniej jeden odsyłacz do notatki `[plik](notatka)`."]),
        (("- Brak pliku kończy uruchomienie [main.py](notatki/main.py.md#bledy).", "- Brak pliku, zob. [bledy.md](bledy.md)."),
         ["[Najważniejsze ryzyka] pozycja bez odsyłacza do notatki: - Brak pliku, zob. [bledy.md](bledy.md)."]),
        (("- Brak pliku kończy uruchomienie [main.py](notatki/main.py.md#bledy).", "Ryzyk nie ma."),
         ["[Najważniejsze ryzyka] potrzebna lista pozycji, każda z odsyłaczem do notatki."]),
    ],
    ids=["poprawny", "martwy_odsylacz", "opis_bez_notatki", "ryzyko_bez_notatki", "ryzyka_bez_listy"],
)
def test_check_links(
    change: tuple[str, str],
    expected: list[str],
) -> None:
    """Odsyłacze: do notatki albo pliku wyniku (kotwica pomijana); opis i każda pozycja przepływu i ryzyk z odsyłaczem do notatki."""
    template = _formats.model_part(_test_flows._template("przeglad"))
    text = _GOOD.replace(*change) if change[0] else _GOOD

    assert _overview_writer.check_links(text, template, _NOTES, _FILES) == expected


# --- Przegląd ---

def test_overview_retries_on_dead_link_and_writes_head(
    tmp_path,
) -> None:
    """Martwy odsyłacz wraca do modelu; prompt: indeks, istniejące przebiegi i agregaty, lista notatek; plik z nagłówkiem z szablonu."""
    project_map, ctx, outcomes = _setup(tmp_path)
    prompts = []

    def respond(
        messages: list,
    ) -> str:
        """Pierwsza odpowiedź z martwym odsyłaczem w ryzykach, druga poprawna."""
        prompts.append(messages[1].content)
        reply = _test_graph.overview_for_prompt(messages)
        if len(prompts) == 1:
            reply = reply.replace("uruchomienie [main.py](notatki/main.py.md)", "uruchomienie [main.py](notatki/main.md)")
        return reply

    ctx.make_model = lambda config, agent: _fakes.FakeChatModel(respond=respond)

    path = _overview_writer.write_overview(project_map, None, outcomes, ctx)

    assert path == os.path.join(str(tmp_path), "przeglad.md")
    assert len(prompts) == 2
    assert "<indeks>\n# python - mapa notatek" in prompts[0]
    assert '<przebieg plik="przebieg_transakcji.md">' in prompts[0]
    assert '<przebieg plik="przebieg_frameworku.md">' not in prompts[0]
    assert '<agregat plik="bledy.md">' in prompts[0]
    assert '<agregat plik="dane.md">' not in prompts[0]
    assert "<notatki>\nnotatki/main.py.md\nnotatki/src/pomocnik.py.md\nnotatki/src/raport.py.md\n</notatki>" in prompts[0]
    with open(path, encoding="utf-8") as file:
        text = file.read()
    assert text.startswith("# Przegląd: python\n")
    assert "Przy sprzeczności z notatką rację ma notatka." in text
    assert _formats.check_form(text, _test_flows._template("przeglad"), "") == []
    with open(ctx.run_log.path, encoding="utf-8") as file:
        assert "overview_writer: przeglad.md: zapisany, problemy formy: 0" in file.read()


def test_overview_skipped_without_notes_and_missing_on_model_error(
    tmp_path,
) -> None:
    """Bez notatek - bez wywołania modelu; błąd modelu - bez pliku, wpis BRAK PRZEGLĄDU w logu."""
    project_map, ctx, outcomes = _setup(tmp_path)
    calls = []

    def fail(
        messages: list,
    ) -> str:
        """Udawany model, który nie odpowiada."""
        calls.append(1)
        raise ConnectionError("serwer modelu nie odpowiada")

    ctx.make_model = lambda config, agent: _fakes.FakeChatModel(respond=fail)

    assert _overview_writer.write_overview(project_map, None, {}, ctx) == ""
    assert calls == []
    assert _overview_writer.write_overview(project_map, None, outcomes, ctx) == ""
    assert not os.path.exists(os.path.join(str(tmp_path), "przeglad.md"))
    with open(ctx.run_log.path, encoding="utf-8") as file:
        log = file.read()
    assert "overview_writer: przeglad.md: pominięty - brak notatek" in log
    assert "overview_writer: przeglad.md: BRAK PRZEGLĄDU" in log
