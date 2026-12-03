"""Testy autora przebiegów (`agents/flow_writer.py`) na udawanym modelu."""

import os

import pytest

import decodagents.agents.flow_writer as _flow_writer
import decodagents.flows as _flows
import decodagents.formats as _formats
import decodagents.model as _model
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


def _respond_both(
    messages: list,
) -> str:
    """Udawany autor obu przebiegów: transakcji albo frameworka, zależnie od promptu."""
    if "przebiegu transakcji" in messages[1].content:
        return _test_graph.transaction_for_prompt(messages)
    return _test_graph.flow_for_prompt(messages)


_STEPS = "## Kroki\n1. **A** ([main.py:1](notatki/main.py.md))\n   Opis.\n2. **B** ([main.py:2](notatki/main.py.md))\n   Opis.\n\n"


def _graph_text(
    edges: str,
    steps: str = _STEPS,
) -> str:
    """Zwraca tekst sekcji modelu przebiegu transakcji z podanymi krokami i krawędziami."""
    text = steps + "## Przejścia\n" + edges
    return text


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


def test_write_flows_saves_framework_and_transaction_flows(
    tmp_path,
) -> None:
    """Robot z frameworkiem: gotowe przebiegi frameworka i transakcji w katalogu wyników."""
    project_map, ctx, _notes, outcomes = _plain_setup(tmp_path)
    project_map.framework = "roboforge.md"
    _flows.write_flow_skeletons(outcomes, project_map, ctx)
    ctx.make_model = lambda config, agent: _fakes.FakeChatModel(respond=_respond_both)

    paths = _flow_writer.write_flows(outcomes, project_map, ctx)

    assert paths == [os.path.join(str(tmp_path), "przebieg_frameworku.md"), os.path.join(str(tmp_path), "przebieg_transakcji.md")]
    with open(ctx.run_log.path, encoding="utf-8") as file:
        log = file.read()
    assert "flow_writer: przebieg_frameworku.md: zapisany, problemy formy: 0" in log
    assert "flow_writer: przebieg_transakcji.md: zapisany, problemy formy: 0" in log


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
    assert not os.path.exists(os.path.join(str(tmp_path), "przebieg_transakcji.md"))
    with open(ctx.run_log.path, encoding="utf-8") as file:
        log = file.read()
    assert "flow_writer: przebieg_frameworku.md: BRAK PRZEBIEGU" in log
    assert "flow_writer: przebieg_transakcji.md: BRAK PRZEBIEGU" in log


def test_transaction_error_keeps_framework_flow(
    tmp_path,
) -> None:
    """Błąd modelu tylko przy przebiegu transakcji: przebieg frameworka zapisany mimo to."""
    project_map, ctx, _notes, _skeleton_text = _skeleton(tmp_path)
    _flows.write_flow_skeletons([], project_map, ctx)

    def respond(
        messages: list,
    ) -> str:
        """Przebieg frameworka odpowiada, przebieg transakcji nie."""
        if "przebiegu transakcji" in messages[1].content:
            raise ConnectionError("serwer modelu nie odpowiada")
        return _test_graph.flow_for_prompt(messages)

    ctx.make_model = lambda config, agent: _fakes.FakeChatModel(respond=respond)

    paths = _flow_writer.write_flows([], project_map, ctx)

    assert paths == [os.path.join(str(tmp_path), "przebieg_frameworku.md")]


# --- Przebieg transakcji ---

@pytest.mark.parametrize(
    ("edges", "steps", "expected"),
    [
        ("- start -> 1 - zwykłe - początek\n- 1 -> 2 - warunek - ok\n- 1 -> koniec - warunek - pusty\n- 2 -> koniec - zwykłe - po zapisie\n", _STEPS, []),
        ("- `start` -> `1` - zwykłe - początek\n- 1 -> 2 - zwykłe - dalej\n- 2 -> 1 - pętla - kolejny element\n- 2 -> koniec - zwykłe - koniec listy\n", _STEPS, []),
        ("- start -> 1 - zwykłe - a\n- 1 -> 3 - zwykłe - b\n- 2 -> koniec - zwykłe - c\n", _STEPS,
         ["[Przejścia] krawędź 1 -> 3: `3` to nie numer kroku z sekcji Kroki ani `koniec`."]),
        ("- start -> 1 - zwykłe - a\n- x -> 2 - zwykłe - b\n- 1 -> 2 - zwykłe - c\n- 2 -> koniec - zwykłe - d\n", _STEPS,
         ["[Przejścia] krawędź x -> 2: `x` to nie numer kroku z sekcji Kroki ani `start`."]),
        ("- start -> 1 - zwykłe - a\n- start -> 2 - zwykłe - b\n- 1 -> 2 - zwykłe - c\n- 2 -> koniec - zwykłe - d\n", _STEPS,
         ["[Przejścia] ze `start` musi wychodzić dokładnie jedna krawędź, jest: 2."]),
        ("- 1 -> 2 - zwykłe - c\n- 2 -> koniec - zwykłe - d\n", _STEPS,
         ["[Przejścia] ze `start` musi wychodzić dokładnie jedna krawędź, jest: 0."]),
        ("- start -> 1 - zwykłe - a\n- 1 -> start - pętla - b\n- 1 -> 2 - zwykłe - c\n- 2 -> koniec - zwykłe - d\n", _STEPS,
         ["[Przejścia] do `start` nic nie wchodzi: 1 -> start."]),
        ("- start -> 1 - zwykłe - a\n- 1 -> 2 - zwykłe - c\n- 2 -> koniec - zwykłe - d\n- koniec -> 1 - pętla - e\n", _STEPS,
         ["[Przejścia] z `koniec` nic nie wychodzi: koniec -> 1."]),
        ("- start -> 1 - zwykłe - a\n- 1 -> koniec - zwykłe - b\n", _STEPS,
         ["[Przejścia] każdy krok musi mieć co najmniej jedno wyjście, bez wyjścia: 2."]),
        ("- start -> 1 - zwykłe - a\n- 1 -> 2 - zwykłe - b\n- 2 -> 1 - pętla - c\n", _STEPS,
         ["[Przejścia] do `koniec` musi prowadzić co najmniej jedna krawędź."]),
        ("- start -> 1 - zwykłe - a\n- 1 -> 3 - zwykłe - b\n- 3 -> koniec - zwykłe - c\n",
         _STEPS.replace("2. **B** ([main.py:2]", "3. **B** ([main.py:2]"),
         ["[Kroki] kroki muszą być numerowane od 1 bez luk i powtórzeń, jest: 1, 3."]),
    ],
    ids=["poprawny", "petla_i_backtick", "zly_cel", "zle_zrodlo", "dwa_ze_start", "bez_start", "do_start", "z_koniec", "krok_bez_wyjscia", "bez_koniec", "luka_w_krokach"],
)
def test_check_transitions(
    edges: str,
    steps: str,
    expected: list[str],
) -> None:
    """Kontrola grafu przejść transakcji: każdy błąd grafu daje jeden problem z opisem dla modelu."""
    template = _formats.model_part(_test_flows._template("przebieg_transakcji"))

    assert _flow_writer.check_transitions(_graph_text(edges, steps), template) == expected


def test_transaction_flow_keeps_skeleton_and_retries_on_bad_graph(
    tmp_path,
) -> None:
    """Krok bez wyjścia wraca do modelu; wynik ma pliki ze szkieletu i sekcje modelu; prompt ma fragmenty notatek o zasięgu transakcja/oba."""
    project_map, ctx, notes, _skeleton_text = _skeleton(tmp_path)
    skeleton = _flows.transaction_flow_markdown(project_map, notes, [], _test_flows._template("przebieg_transakcji"), "2026-12-03 21:50")
    prompts = []
    fix_requests = []

    def respond(
        messages: list,
    ) -> str:
        """Pierwsza odpowiedź bez wyjścia z kroku 2, druga poprawna."""
        prompts.append(messages[1].content)
        fix_requests.append(messages[-1].content)
        reply = _test_graph.transaction_for_prompt(messages)
        if len(prompts) == 1:
            reply = reply.replace("- 2 -> koniec - zwykłe - po zapisie\n", "")
        return reply

    ctx.make_model = lambda config, agent: _fakes.FakeChatModel(respond=respond)

    text, problems = _flow_writer.transaction_flow(project_map, skeleton, notes, ctx)

    assert problems == []
    assert len(prompts) == 2
    assert "każdy krok musi mieć co najmniej jedno wyjście, bez wyjścia: 2" in fix_requests[1]
    assert prompts[0].startswith("Napisz sekcje opisowe przebiegu transakcji")
    assert '<notatka_fragment plik="src/pomocnik.py"' in prompts[0]
    assert '<notatka_fragment plik="src/raport.py"' not in prompts[0]
    assert '<wiedza plik="roboforge.md" rodzaj="framework">' in prompts[0]
    assert text.split("## Czym jest transakcja")[0] == skeleton.split("## Czym jest transakcja")[0]
    assert "## Pliki w zasięgu transakcji\n- [main.py](notatki/main.py.md) - zasięg: oba\n- [src/pomocnik.py]" in text
    assert "- 2 -> koniec - zwykłe - po zapisie" in text
    assert _formats.check_form(text, _test_flows._template("przebieg_transakcji"), "") == []


# --- Kroki i przebieg bez frameworka ---

_NOTE_PATHS = {"main.py": "notatki/main.py.md", "src/raport.py": "notatki/src/raport.py.md"}


@pytest.mark.parametrize(
    ("steps", "expected"),
    [
        ("1. **A** ([main.py:1](notatki/main.py.md))\n   Opis.\n2. **B** ([`src/raport.py`:4](notatki/src/raport.py.md))\n   Opis.\n", []),
        ("1. **A** ([main.py:1](notatki/main.py.md))\n   Opis.\n2. **B** ([src/inny.py:4](notatki/src/inny.py.md))\n   Opis.\n",
         ["[Przebieg] krok 2: `src/inny.py` to nie plik robota z notatką; dozwolone: main.py, src/raport.py."]),
        ("1. **A** ([main.py:1](notatki/main.md))\n   Opis.\n",
         ["[Przebieg] krok 1: notatka pliku `main.py` to `notatki/main.py.md`, nie `notatki/main.md`."]),
        ("1. **A** ([main.py:1](notatki/main.py.md))\n   Opis.\n1. **B** ([main.py:2](notatki/main.py.md))\n   Opis.\n",
         ["[Przebieg] kroki muszą być numerowane od 1 bez luk i powtórzeń, jest: 1, 1."]),
    ],
    ids=["poprawne", "obcy_plik", "zla_notatka", "powtorzony_numer"],
)
def test_step_numbers_and_links(
    steps: str,
    expected: list[str],
) -> None:
    """Kroki przebiegu: numery od 1 bez luk, odsyłacz do pliku robota z notatką i właściwej notatki."""
    template = _formats.model_part(_test_flows._template("przebieg"))
    text = "## Przebieg\n" + steps

    problems = _flow_writer.check_step_numbers(text, template) + _flow_writer.check_step_links(text, template, _NOTE_PATHS)

    assert problems == expected


def _plain_setup(
    tmp_path,
) -> tuple:
    """Zwraca (mapa bez frameworka, kontekst, notatki zapisane na dysku, wyniki plików) mini robota."""
    project_map, ctx, notes, _skeleton_text = _skeleton(tmp_path)
    project_map.framework = ""
    outcomes = []
    for path, note_path, text in notes:
        full = os.path.join(str(tmp_path), *note_path.split("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as file:
            file.write(text)
        outcomes.append(_model.NoteOutcome(path=path, note=note_path))
    result = (project_map, ctx, notes, outcomes)
    return result


def test_plain_flow_keeps_skeleton_and_retries_on_bad_link(
    tmp_path,
) -> None:
    """Zły odsyłacz kroku wraca do modelu; prompt: wszystkie notatki w kolejności uruchamiania, bez pliku wiedzy; wynik ze szkieletem."""
    project_map, ctx, notes, _outcomes = _plain_setup(tmp_path)
    skeleton = _flows.plain_flow_markdown(
        project_map, notes, [], _test_flows._template("notatka"), _test_flows._template("przebieg"), "2026-12-03 22:10",
    )
    prompts = []
    fix_requests = []

    def respond(
        messages: list,
    ) -> str:
        """Pierwsza odpowiedź z odsyłaczem do nieistniejącej notatki, druga poprawna."""
        prompts.append(messages[1].content)
        fix_requests.append(messages[-1].content)
        reply = _test_graph.plain_for_prompt(messages)
        if len(prompts) == 1:
            reply = reply.replace("(notatki/main.py.md)", "(notatki/main.md)", 1)
        return reply

    ctx.make_model = lambda config, agent: _fakes.FakeChatModel(respond=respond)

    text, problems = _flow_writer.plain_flow(project_map, skeleton, notes, ctx)

    assert problems == []
    assert len(prompts) == 2
    assert "notatka pliku `main.py` to `notatki/main.py.md`" in fix_requests[1]
    assert prompts[0].startswith("Napisz przebieg jednego uruchomienia robota")
    order = [prompts[0].index(f'<notatka_fragment plik="{path}"') for path in _flows.run_order(project_map, {path for path, _note, _text in notes})]
    assert order == sorted(order) and len(order) == 3
    assert "<wiedza" not in prompts[0]
    assert text.split("## Przebieg\n")[0] == skeleton.split("## Przebieg\n")[0]
    assert _formats.check_form(text, _test_flows._template("przebieg"), "") == []


def test_write_flows_plain_robot_saves_przebieg(
    tmp_path,
) -> None:
    """Robot bez frameworka: jeden gotowy `przebieg.md`, bez przebiegów frameworka i transakcji."""
    project_map, ctx, _notes, outcomes = _plain_setup(tmp_path)
    _flows.write_flow_skeletons(outcomes, project_map, ctx)
    ctx.make_model = lambda config, agent: _fakes.FakeChatModel(respond=_test_graph.plain_for_prompt)

    paths = _flow_writer.write_flows(outcomes, project_map, ctx)

    assert paths == [os.path.join(str(tmp_path), "przebieg.md")]
    with open(ctx.run_log.path, encoding="utf-8") as file:
        assert "flow_writer: przebieg.md: zapisany, problemy formy: 0" in file.read()
