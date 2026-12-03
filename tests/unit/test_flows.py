"""Testy szkieletów przebiegów (`flows.py`) na mini robocie z frameworkiem i na robocie bez frameworka."""

import os

import decodagents.flows as _flows
import decodagents.formats as _formats
import decodagents.graph as _graph
import decodagents.model as _model
import tests.unit.test_analyst as _test_analyst
import tests.unit.test_graph as _test_graph


_REPO_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_SYSTEM = "## Systemy i dostępy\n- `OMNI` - przeglądarka - dostęp: konto techniczne - źródło: kod\n"
_ERRORS = (
    "## Błędy i wyjątki\n"
    "- `policz`:6 - brak kwoty - pominięcie zamówienia - rodzaj: biznesowy\n"
)


# --- Dane testowe ---

def _template(
    name: str,
) -> _model.Template:
    """Wczytuje szablon z `formaty/` repozytorium."""
    template = _formats.load_template(os.path.join(_REPO_DIR, "formaty"), name)
    return template


def _setup(
    tmp_path,
) -> tuple:
    """Zwraca (mapa mini robota, kontekst, notatki): `src/pomocnik.py` z systemem OMNI i błędem, `main.py` i `src/raport.py` zwykłe."""
    ctx = _test_graph._context_for(str(tmp_path))
    project_map = _graph.scan(_test_graph._EXAMPLE, ctx)
    note = _test_analyst.GOOD_NOTE
    helper = note.replace("## Systemy i dostępy\nBrak.\n", _SYSTEM)
    helper = helper.split("## Błędy i wyjątki\n")[0] + _ERRORS + "\n## Systemy" + helper.split("## Systemy", 1)[1]
    notes = [
        ("main.py", "notatki/main.py.md", note),
        ("src/pomocnik.py", "notatki/src/pomocnik.py.md", helper),
        ("src/raport.py", "notatki/src/raport.py.md", note),
    ]
    result = (project_map, ctx, notes)
    return result


def _stages(
    ctx,
) -> list[dict[str, str]]:
    """Etapy cyklu życia roboforge z bazy wiedzy."""
    stages = _flows.life_cycle(ctx.knowledge, "roboforge.md", _template("wiedza_frameworku"))
    return stages


# --- Przebieg frameworka ---

def test_life_cycle_from_framework_knowledge(
    tmp_path,
) -> None:
    """Etapy cyklu życia pochodzą z pliku wiedzy frameworka, w kolejności; bez frameworka - pusta lista."""
    _project_map, ctx, _notes = _setup(tmp_path)

    stages = _stages(ctx)

    assert [stage["punkt"] for stage in stages] == ["initialization", "get_data", "automation_process", "on_error", "end_process"]
    assert _flows.life_cycle(ctx.knowledge, "", _template("wiedza_frameworku")) == []


def test_framework_flow_stages_code_and_systems(
    tmp_path,
) -> None:
    """Etap ma kod robota (plik:linia z notatką) i systemy z notatek plików, których używa metoda punktu."""
    project_map, ctx, notes = _setup(tmp_path)

    text = _flows.framework_flow_markdown(
        project_map,
        _stages(ctx),
        {"automation_process": "transakcja", "on_error": "błąd"},
        notes,
        _template("notatka"),
        _template("przebieg_frameworku"),
        "2026-12-03 21:30",
    )

    assert text.startswith("# Przebieg frameworka: python\n\nFramework: roboforge.md\nWygenerowano: 2026-12-03 21:30\n")
    assert "3. **Przetwarzanie transakcji** - punkt: `automation_process`\n   - Kod: [main.py:19](notatki/main.py.md)\n   - Systemy: OMNI\n" in text
    assert "1. **Inicjalizacja** - punkt: `initialization`\n   - Kod: [main.py:13](notatki/main.py.md)\n   - Systemy: brak\n" in text
    entries = _formats.extract_entries(text, _template("przebieg_frameworku"))
    assert [entry.fields["nr"] for entry in entries if entry.kind == "etapy"] == ["1", "2", "3", "4", "5"]
    assert "## Przejścia\n- start -> 1 - zwykłe - uruchomienie robota\n- 1 -> 2 - zwykłe - kolejny etap\n" in text
    assert "- 3 -> 4 - wyjątek - wyjątek w transakcji\n" in text
    assert "- 5 -> koniec - zwykłe - koniec uruchomienia\n" in text
    assert _formats.check_form(text, _template("przebieg_frameworku"), "") == [
        "[Opis etapów] Wymagana sekcja nie może zawierać tylko: Brak.",
        "[Ponowienia i błędy] Wymagana sekcja nie może zawierać tylko: Brak.",
    ]
    assert "mermaid" not in text


def test_framework_transitions_loop_and_error_branch() -> None:
    """Przejścia: start i koniec, główna ścieżka bez etapu błędu, pętla transakcji, wejście do etapu błędu i powrót, rodzaj każdej krawędzi."""
    stages = [
        {"nr": "1", "etap": "Start", "punkt": "init"},
        {"nr": "2", "etap": "Transakcja", "punkt": "process"},
        {"nr": "3", "etap": "Błąd", "punkt": "error"},
        {"nr": "4", "etap": "Koniec", "punkt": "end"},
    ]

    transitions = _flows.framework_transitions(stages, {"process": "transakcja", "error": "błąd"})

    assert [(item["z"], item["do"], item["rodzaj"], item["warunek"]) for item in transitions] == [
        ("start", "1", "zwykłe", "uruchomienie robota"),
        ("1", "2", "zwykłe", "kolejny etap"),
        ("2", "4", "zwykłe", "po ostatniej transakcji"),
        ("2", "2", "pętla", "następna transakcja"),
        ("2", "3", "wyjątek", "wyjątek w transakcji"),
        ("3", "2", "ponowienie", "ponowienie albo następna transakcja"),
        ("4", "koniec", "zwykłe", "koniec uruchomienia"),
    ]
    assert _flows.framework_transitions([], {}) == []


# --- Przebieg transakcji ---

def test_transaction_skeleton_has_files_and_errors_in_scope(
    tmp_path,
) -> None:
    """Pliki w zasięgu transakcja albo oba (z notatką) i tylko ich błędy; sekcje modelu puste."""
    project_map, _ctx, notes = _setup(tmp_path)
    errors = [
        {"rodzaj": "biznesowy", "plik": "src/pomocnik.py", "linia": "6", "notatka": "notatki/src/pomocnik.py.md", "sytuacja": "brak kwoty", "reakcja": "pominięcie", "zasieg": "transakcja"},
        {"rodzaj": "techniczny", "plik": "src/raport.py", "linia": "3", "notatka": "notatki/src/raport.py.md", "sytuacja": "brak pliku", "reakcja": "koniec", "zasieg": "przebieg"},
    ]

    text = _flows.transaction_flow_markdown(project_map, notes, errors, _template("przebieg_transakcji"), "2026-12-03 21:30")

    assert "## Pliki w zasięgu transakcji\n- [main.py](notatki/main.py.md) - zasięg: oba\n- [src/pomocnik.py](notatki/src/pomocnik.py.md) - zasięg: transakcja\n" in text
    assert "- biznesowy - [src/pomocnik.py:6](notatki/src/pomocnik.py.md) - brak kwoty - pominięcie" in text
    assert "src/raport.py:3" not in text
    assert "## Kroki\nBrak." in text


# --- Przebieg bez frameworka ---

def test_plain_flow_order_launch_entrypoints_reading_order(
    tmp_path,
) -> None:
    """Robot bez frameworka: najpierw skrypty uruchamiające, potem punkty wejścia, potem kolejność czytania; opis z powodem i celem."""
    project_map, _ctx, notes = _setup(tmp_path)
    project_map.framework = ""
    notes = notes + [("run.bat", "notatki/run.bat.md", _test_analyst.GOOD_NOTE)]

    text = _flows.plain_flow_markdown(project_map, notes, [], _template("notatka"), _template("przebieg"), "2026-12-03 21:30")

    assert _formats.check_form(text, _template("przebieg"), "") == ["[Przebieg] Wymagana sekcja nie może zawierać tylko: Brak."]
    assert "1. [run.bat](notatki/run.bat.md) - Liczy kwotę jednego zamówienia w transakcji.\n" in text
    assert '2. [main.py](notatki/main.py.md) - punkt wejścia (if __name__ == "__main__"): Liczy kwotę' in text
    assert "3. [src/pomocnik.py](notatki/src/pomocnik.py.md)" in text
    assert "## Błędy\nBrak." in text


def test_skeletons_written_by_node_for_framework_robot(
    tmp_path,
) -> None:
    """Węzeł zapisuje w `_robocze/szkielety/` dwa szkielety robota z frameworkiem i linię w logu."""
    project_map, ctx, _notes = _setup(tmp_path)
    outcomes = []

    paths = _flows.write_flow_skeletons(outcomes, project_map, ctx)

    assert [os.path.basename(path) for path in paths] == ["przebieg_frameworku.md", "przebieg_transakcji.md"]
    with open(ctx.run_log.path, encoding="utf-8") as file:
        assert "flows: szkielety przebiegów: przebieg_frameworku.md, przebieg_transakcji.md" in file.read()


def test_transaction_transitions_format_allows_branches_and_checks_kind(
    tmp_path,
) -> None:
    """Wzór przejść transakcji: rozgałęzienia i złączenia jako kilka krawędzi, `start` i `koniec`; rodzaj spoza listy to problem formy."""
    project_map, _ctx, notes = _setup(tmp_path)
    skeleton = _flows.transaction_flow_markdown(project_map, notes, [], _template("przebieg_transakcji"), "2026-12-03 21:30")
    edges = (
        "- start -> 1 - zwykłe - nowa transakcja\n"
        "- 1 -> 2 - warunek - klient istnieje\n"
        "- 1 -> 3 - warunek - brak klienta\n"
        "- 2 -> 3 - wyjątek - awaria CRM\n"
        "- 3 -> 1 - ponowienie - do limitu prób\n"
        "- 2 -> koniec - zwykłe - zapisano wynik\n"
    )
    text = skeleton.replace("## Przejścia\nBrak.", "## Przejścia\n" + edges)

    entries = [entry for entry in _formats.extract_entries(text, _template("przebieg_transakcji")) if entry.kind == "przejscia"]
    problems = _formats.check_form(text.replace("- warunek - brak", "- decyzja - brak"), _template("przebieg_transakcji"), "")

    assert [(entry.fields["z"], entry.fields["do"], entry.fields["rodzaj"]) for entry in entries][:3] == [("start", "1", "zwykłe"), ("1", "2", "warunek"), ("1", "3", "warunek")]
    assert len(entries) == 6
    assert any("[Przejścia]" in problem and "decyzja" in problem for problem in problems)
