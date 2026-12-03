"""Testy autora przebiegów (`agents/flow_writer.py`) na udawanym modelu."""

import os

import decodagents.agents.flow_writer as _flow_writer
import decodagents.flows as _flows
import decodagents.formats as _formats
import tests.fakes as _fakes
import tests.unit.test_flows as _test_flows
import tests.unit.test_graph as _test_graph


# --- Dane testowe ---

def _skeleton(
    tmp_path,
) -> tuple:
    """Zwraca (mapa, kontekst, notatki, szkielet przebiegu frameworka) mini robota."""
    project_map, ctx, notes = _test_flows._setup(tmp_path)
    stages = _test_flows._stages(ctx)
    skeleton = _flows.framework_flow_markdown(
        project_map,
        stages,
        {"automation_process": "transakcja", "on_error": "błąd"},
        notes,
        _test_flows._template("notatka"),
        _test_flows._template("przebieg_frameworku"),
        "2026-12-03 21:40",
    )
    result = (project_map, ctx, notes, skeleton)
    return result


# --- Dane do promptu ---

def test_note_excerpts_only_wanted_scopes_and_sections(
    tmp_path,
) -> None:
    """Fragmenty: tylko pliki o zasięgach przebieg/oba, tylko sekcje celu, czynności, błędów i systemów."""
    _project_map, _ctx, notes, _skeleton_text = _skeleton(tmp_path)
    scopes = {"main.py": "oba", "src/pomocnik.py": "transakcja", "src/raport.py": "przebieg"}

    excerpts = _flow_writer.note_excerpts(notes, scopes, ("przebieg", "oba"), _test_flows._template("notatka"))

    assert [item["plik"] for item in excerpts] == ["main.py", "src/raport.py"]
    assert excerpts[0]["tekst"].startswith("## Cel\nLiczy kwotę")
    assert "## Czynności\n1. **" in excerpts[0]["tekst"]
    assert "## Terminy" not in excerpts[0]["tekst"]
    assert "## Ustawienia" not in excerpts[0]["tekst"]


def test_stage_descriptions_must_match_skeleton() -> None:
    """Opisy etapów: te same numery i nazwy w tej kolejności - inaczej problem z listą oczekiwanych etapów."""
    template = _formats.model_part(_test_flows._template("przebieg_frameworku"))
    stages = [{"nr": "1", "etap": "Start"}, {"nr": "2", "etap": "Koniec"}]
    good = "## Opis etapów\n1. **Start**\n   Opis.\n2. **Koniec**\n   Opis.\n\n## Ponowienia i błędy\nTekst.\n"

    assert _flow_writer.check_stage_descriptions(good, template, stages) == []
    problems = _flow_writer.check_stage_descriptions(good.replace("2. **Koniec**", "2. **Zakończenie**"), template, stages)
    assert problems == ["[Opis etapów] etapy muszą mieć te same numery i nazwy co w szkielecie, w tej kolejności: 1. Start, 2. Koniec."]


# --- Przebieg frameworka ---

def test_framework_flow_keeps_skeleton_and_retries_on_wrong_stages(
    tmp_path,
) -> None:
    """Zła nazwa etapu wraca do modelu; wynik ma etapy i przejścia ze szkieletu i opisy modelu; prompt ma szkielet, fragmenty, wiedzę i listę etapów."""
    project_map, ctx, notes, skeleton = _skeleton(tmp_path)
    prompts = []

    def respond(
        messages: list,
    ) -> str:
        """Pierwsza odpowiedź ze złą nazwą etapu, druga poprawna."""
        prompts.append(messages[1].content)
        reply = _test_graph.flow_for_prompt(messages)
        if len(prompts) == 1:
            reply = reply.replace("**Inicjalizacja**", "**Start robota**")
        return reply

    ctx.make_model = lambda config, agent: _fakes.FakeChatModel(respond=respond)

    text, problems = _flow_writer.framework_flow(project_map, skeleton, notes, ctx)

    assert problems == []
    assert len(prompts) == 2
    assert "<szkielet>\n# Przebieg frameworka: python" in prompts[0]
    assert '<notatka_fragment plik="main.py" notatka="notatki/main.py.md" zasieg="oba">' in prompts[0]
    assert "src/pomocnik.py" not in prompts[0].split("<wiedza")[0].split("</szkielet>")[1]
    assert '<wiedza plik="roboforge.md" rodzaj="framework">' in prompts[0]
    assert "Etapy do opisania (każdy z tym samym numerem i nazwą, w tej kolejności):\n1. **Inicjalizacja**" in prompts[0]
    assert text.split("## Opis etapów")[0] == skeleton.split("## Opis etapów")[0]
    assert "1. **Inicjalizacja**\n   Robot wykonuje etap Inicjalizacja" in text
    assert _formats.check_form(text, _test_flows._template("przebieg_frameworku"), "") == []


def test_write_flows_saves_file_and_skips_robot_without_framework(
    tmp_path,
) -> None:
    """Robot z frameworkiem: gotowy przebieg w katalogu wyników; robot bez frameworka: bez wywołania modelu i bez pliku."""
    project_map, ctx, _notes, _skeleton_text = _skeleton(tmp_path)
    _flows.write_flow_skeletons([], project_map, ctx)
    ctx.make_model = lambda config, agent: _fakes.FakeChatModel(respond=_test_graph.flow_for_prompt)

    paths = _flow_writer.write_flows([], project_map, ctx)

    assert paths == [os.path.join(str(tmp_path), "przebieg_frameworku.md")]
    with open(ctx.run_log.path, encoding="utf-8") as file:
        assert "flow_writer: przebieg_frameworku.md: zapisany, problemy formy: 0" in file.read()
    project_map.framework = ""
    assert _flow_writer.write_flows([], project_map, ctx) == []


def test_model_error_leaves_no_flow_file(
    tmp_path,
) -> None:
    """Błąd modelu: bez pliku przebiegu, wpis BRAK PRZEBIEGU w logu, bez wyjątku."""
    project_map, ctx, _notes, _skeleton_text = _skeleton(tmp_path)
    _flows.write_flow_skeletons([], project_map, ctx)

    def fail(
        messages: list,
    ) -> str:
        """Udawany model, który nie odpowiada."""
        raise ConnectionError("serwer modelu nie odpowiada")

    ctx.make_model = lambda config, agent: _fakes.FakeChatModel(respond=fail)

    paths = _flow_writer.write_flows([], project_map, ctx)

    assert paths == []
    assert not os.path.exists(os.path.join(str(tmp_path), "przebieg_frameworku.md"))
    with open(ctx.run_log.path, encoding="utf-8") as file:
        assert "flow_writer: przebieg_frameworku.md: BRAK PRZEBIEGU" in file.read()
