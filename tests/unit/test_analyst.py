"""Testy analityka (`decodagents/agents/analyst.py`) na udawanym modelu i projekcie przykładowym."""

import os
import re

import pytest

import decodagents.agents.analyst as _analyst
import decodagents.config as _config
import decodagents.context as _context
import decodagents.formats as _formats
import decodagents.knowledge as _knowledge
import decodagents.model as _model
import decodagents.progress as _progress
import decodagents.scanner as _scanner
import tests.fakes as _fakes


_REPO_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_EXAMPLE = os.path.join(_REPO_DIR, "tests", "przyklady", "python")

GOOD_NOTE = """## Cel
Liczy kwotę jednego zamówienia w transakcji.

## Rola w przepływie
Wołany z `MiniWorker.automation_process` dla każdej transakcji.

## Funkcje
- `policz` (5-6) - zwraca numer i kwotę zamówienia

## Czynności
1. **Policz kwotę** (`policz`:6)
   Zamienia tekst kwoty na liczbę.
   - Czyta: brak
   - Zapisuje: brak
   - System: brak
   - Pewność: z kodu

## Ustawienia
Brak.

## Błędy i wyjątki
Brak.

## Systemy i dostępy
Brak.

## Wymagania środowiska
Brak.

## Terminy
Brak.

## Uwagi utrzymaniowe
Brak.

## Niepewne
Brak.
"""


def note_for_prompt(
    messages: list,
) -> str:
    """Udawany analityk: dobra notatka dla pliku z promptu - funkcja i linia kroku z pierwszej jednostki pliku albo linia 1.

    Po co: kontrola zgodności z kodem odrzuca notatkę z funkcją spoza pliku, więc testy
    przebiegu potrzebują notatki pasującej do opisywanego pliku.
    """
    user = messages[1].content
    found = re.search(r"Jednostki tego pliku \(z numerami linii\):\n- `([^`]+)` \((\d+)-(\d+)\)", user)
    if found:
        name, first, last = found.group(1), int(found.group(2)), int(found.group(3))
        functions, step = f"- `{name}` ({first}-{last}) - robi to, co opisano", f"(`{name}`:{first})"
    else:
        plik = re.search(r"Opisz plik `([^`]+)`", user).group(1)
        functions, step = "Brak.", f"(`{plik}`:1)"
    note = GOOD_NOTE.replace("- `policz` (5-6) - zwraca numer i kwotę zamówienia", functions).replace("(`policz`:6)", step)
    return note


# --- Dane testowe ---

def _setup(
    tmp_path,
    responses: list,
    root: str = _EXAMPLE,
) -> tuple:
    """Zwraca mapę projektu, kontekst z udawanym modelem i sam model."""
    config = _config.load_config(os.path.join(_REPO_DIR, "config.yaml"))
    knowledge = _knowledge.load_knowledge(
        os.path.join(_REPO_DIR, "wiedza"), os.path.join(_REPO_DIR, "zespol", "wiedza"), os.path.join(_REPO_DIR, "formaty"),
    )
    project_map = _scanner.build_project_map(config, root, knowledge, str(tmp_path / "wyniki"))
    model = _fakes.FakeChatModel(responses=responses)
    run_log = _progress.RunLog(os.path.join(str(tmp_path), "run_log.txt"), show_on_screen=False)
    ctx = _context.RunContext(
        config=config, knowledge=knowledge, output_dir=str(tmp_path), run_log=run_log,
        make_model=lambda config, agent: model,
    )
    result = (project_map, ctx, model)
    return result


def _entry(
    project_map: _model.ProjectMap,
    path: str,
) -> _model.FileEntry:
    """Zwraca wpis pliku z mapy po ścieżce."""
    entry = next(item for item in project_map.files if item.path == path)
    return entry


def _note_template() -> _model.Template:
    """Wczytuje szablon notatki."""
    template = _formats.load_template(os.path.join(_REPO_DIR, "formaty"), "notatka")
    return template


# --- Prompt ---

def test_prompt_has_numbered_code_context_and_only_matching_knowledge(
    tmp_path,
) -> None:
    """Prompt: kod z numerami linii, wskazówka i sąsiedzi z mapy, wiedza technologii - bez frameworka i systemów spoza pliku."""
    project_map, ctx, model = _setup(tmp_path, [GOOD_NOTE])
    project_plan = _model.Plan(summary="Mini robot liczy zamówienia.", hints={"src/pomocnik.py": "Licz uważnie."})

    _analyst.analyze_file(project_map, _entry(project_map, "src/pomocnik.py"), project_plan, ctx)

    system, user = model.last_messages[0].content, model.last_messages[1].content
    assert "Czego nie ma w kodzie ani w dołączonej wiedzy, tego nie pisz" in system
    assert "nigdy zakres `44-50`" in system
    assert "ścieżką względem katalogu robota" in system
    assert "Opisz plik `src/pomocnik.py` (rola: source, zasięg: transakcja)." in user
    assert "Wskazówka plannera dla tego pliku: Licz uważnie." in user
    assert "- `main.py` - w punktach frameworka: automation_process" in user
    assert "- `src/wspolne.py` - jednostki: wczytaj_zamowienia, kwota" in user
    assert "5 | def policz(zamowienie):" in user
    assert "- `main.py`:1 - uruchamiany z run.bat:3" in user
    assert '<wiedza plik="python.md" rodzaj="technologia">' in user
    assert '<wiedza plik="roboforge.md"' not in user
    assert "omni.md" not in user
    assert "## Czynności" in user


def test_prompt_has_team_notes_and_form_rules(
    tmp_path,
) -> None:
    """Prompt systemowy analityka: zasady formy i uwagi zespołu z `zespol/uwagi/wszyscy.md` w znaczniku `<uwagi_zespolu>`."""
    project_map, ctx, model = _setup(tmp_path, [GOOD_NOTE])

    _analyst.analyze_file(project_map, _entry(project_map, "src/pomocnik.py"), _model.Plan(summary="Mini robot."), ctx)

    system = model.last_messages[0].content
    team_notes = open(os.path.join(_REPO_DIR, "zespol", "uwagi", "wszyscy.md"), encoding="utf-8").read().strip()
    assert "<uwagi_zespolu>" in system
    assert team_notes in system
    assert system.index("Forma odpowiedzi") < system.index("<uwagi_zespolu>")


def test_framework_knowledge_for_file_with_hooks_and_extra_knowledge_from_plan(
    tmp_path,
) -> None:
    """Plik z punktami frameworka dostaje wiedzę frameworka; plik ze wskazaniem plannera - dodatkowy plik wiedzy."""
    project_map, ctx, model = _setup(tmp_path, [GOOD_NOTE])
    project_plan = _model.Plan(summary="", extra_knowledge={"crm.md": ["src/pomocnik.py"]})

    main_names = [item.name for item in _analyst.knowledge_for_file(project_map, _entry(project_map, "main.py"), project_plan, ctx.knowledge)]
    helper_names = [item.name for item in _analyst.knowledge_for_file(project_map, _entry(project_map, "src/pomocnik.py"), project_plan, ctx.knowledge)]
    config_names = [item.name for item in _analyst.knowledge_for_file(project_map, _entry(project_map, "config.yml"), None, ctx.knowledge)]

    assert main_names == ["python.md", "roboforge.md"]
    assert helper_names == ["python.md", "crm.md"]
    assert config_names == []


def test_secrets_are_masked_in_prompt(
    tmp_path,
) -> None:
    """Wartość hasła w kodzie nie trafia do modelu - jest `***`, nazwa zostaje."""
    root = str(tmp_path / "robot")
    os.makedirs(root)
    with open(os.path.join(root, "main.py"), "w", encoding="utf-8") as file:
        file.write('DB_PASSWORD = "tajne123"\n\n\ndef main():\n    pass\n')
    project_map, ctx, model = _setup(tmp_path, [GOOD_NOTE], root)

    _analyst.analyze_file(project_map, _entry(project_map, "main.py"), None, ctx)

    user = model.last_messages[1].content
    assert "tajne123" not in user
    assert 'DB_PASSWORD = "***"' in user


# --- Notatka ---

def test_note_head_comes_from_code(
    tmp_path,
) -> None:
    """Nagłówek notatki: plik, rola, zasięg i punkty frameworka ze skanera; czyta się według szablonu bez problemów."""
    project_map, ctx, model = _setup(tmp_path, [])
    model.respond = note_for_prompt

    result = _analyst.analyze_file(project_map, _entry(project_map, "main.py"), None, ctx)

    head, problems = _formats.read_head(result.text, _note_template())
    assert problems == []
    assert result.text.startswith("# Notatka: main.py\n\nPlik: `main.py`\nRola: source\nZasięg: oba\n")
    assert head.fields["punkty_frameworka"] == (
        "`initialization` (przebieg), `get_data` (przebieg), `automation_process` (transakcja), `on_error` (błąd), `end_process` (przebieg)"
    )
    assert "## Cel\nLiczy kwotę" in result.text
    assert result.problems == []
    assert model.calls == 1


def test_form_depends_on_role(
    tmp_path,
) -> None:
    """Puste „Funkcje” są dobre dla configu, a dla pliku kodu wymagają poprawki."""
    replies = iter(["config", "source-pusty", "source"])

    def respond(
        messages: list,
    ) -> str:
        """Configowi i pierwszej odpowiedzi dla kodu oddaje notatkę z pustymi „Funkcjami”, potem dobrą."""
        kind = next(replies)
        note = note_for_prompt(messages)
        if kind != "source":
            note = re.sub(r"## Funkcje\n.*?\n\n", "## Funkcje\nBrak.\n\n", note, flags=re.S)
        return note

    project_map, ctx, model = _setup(tmp_path, [])
    model.respond = respond

    config_result = _analyst.analyze_file(project_map, _entry(project_map, "config.yml"), None, ctx)
    calls_after_config = model.calls
    source_result = _analyst.analyze_file(project_map, _entry(project_map, "src/pomocnik.py"), None, ctx)

    assert (config_result.problems, calls_after_config) == ([], 1)
    assert source_result.problems == []
    assert model.calls == 3


# --- Długie pliki ---

def _long_robot(
    tmp_path,
) -> str:
    """Tworzy robota z jednym plikiem 120 linii: sześć funkcji po 20 linii."""
    root = str(tmp_path / "dlugi")
    os.makedirs(root)
    lines = []
    for number in range(1, 7):
        lines.append(f"def f{number}():")
        lines += [f"    x = {number}" for _ in range(19)]
    with open(os.path.join(root, "main.py"), "w", encoding="utf-8", newline="") as file:
        file.write("\n".join(lines) + "\n")
    return root


EDITED_NOTE = (
    GOOD_NOTE.replace("Liczy kwotę jednego zamówienia w transakcji.", "Plik ustawia x w sześciu funkcjach.")
    .replace("- `policz` (5-6) - zwraca numer i kwotę zamówienia", "- `f1` (1-20) - ustawia x")
    .replace("(`policz`:6)", "(`f1`:2)")
)


def _chunk_note(
    messages: list,
) -> str:
    """Udawany model: analitykowi kawałka - notatka zależna od numeru kawałka; redaktorowi - notatka całego pliku."""
    system, user = messages[0].content, messages[1].content
    if "redaktorem" in system:
        reply = EDITED_NOTE
        return reply
    number = int(user.split("To jest kawałek ")[1].split(" ")[0])
    reply = note_for_prompt(messages).replace("Liczy kwotę jednego zamówienia w transakcji.", f"Kawałek {number} liczy x.")
    return reply


def test_long_file_is_analyzed_in_chunks_and_edited(
    tmp_path,
) -> None:
    """Plik dłuższy niż `chunk_lines`: kawałki po granicach funkcji z numerami bezwzględnymi i celami poprzednich, potem redaktor składa jedną notatkę."""
    model = _fakes.FakeChatModel(respond=_chunk_note)
    project_map, ctx, _unused = _setup(tmp_path, [], _long_robot(tmp_path))
    ctx.make_model = lambda config, agent: model
    ctx.config.analysis.chunk_lines = 50
    ctx.config.llm.agents["editor"] = ctx.config.llm.agents["analyst"]
    prompts = []
    model_respond = model.respond

    def recording(
        messages: list,
    ) -> str:
        """Zapamiętuje prompt systemowy i prompt użytkownika każdego wywołania."""
        prompts.append((messages[0].content, messages[1].content))
        reply = model_respond(messages)
        return reply

    model.respond = recording

    result = _analyst.analyze_file(project_map, _entry(project_map, "main.py"), None, ctx)

    assert model.calls == 4
    chunk_user = prompts[1][1]
    assert "To jest kawałek 2 z 3: linie 41-80 z 120." in chunk_user
    assert " 41 | def f3():" in chunk_user and "40 | " not in chunk_user
    assert '<notatka_kawalka linie="1-40">\nCel: Kawałek 1 liczy x.\n\nCzynności:\n1. **Policz kwotę** (`f1`:1)' in chunk_user
    assert "Błędy i wyjątki:\nbrak" in chunk_user
    assert '<notatka_kawalka linie="41-80">' in prompts[2][1]
    assert "- `f3` (41-60)" in chunk_user and "`f1` (1-20)" not in chunk_user
    editor_system, editor_user = prompts[3]
    assert "redaktorem" in editor_system
    assert "cięte na zakładkę" in editor_system
    assert "z notatek 3 kawałków" in editor_user
    assert '<notatka_kawalka nr="3" linie="81-120">\n## Cel\nKawałek 3 liczy x.' in editor_user
    assert "- `f1` (1-20)" in editor_user and "- `f6` (101-120)" in editor_user
    assert result.text.startswith("# Notatka: main.py\n")
    assert "## Cel\nPlik ustawia x w sześciu funkcjach.\n" in result.text
    assert "Kawałek" not in result.text
    assert (result.problems, result.answers) == ([], 4)
    assert ctx.usage["editor"].calls == 1 and ctx.usage["analyst"].calls == 3


def test_file_over_size_limit_is_not_sent_to_model(
    tmp_path,
) -> None:
    """Plik większy niż `analysis.max_file_size_kb`: `AnalysisError` bez wywołania modelu."""
    project_map, ctx, model = _setup(tmp_path, [GOOD_NOTE], _long_robot(tmp_path))
    ctx.config.analysis.max_file_size_kb = 1

    with pytest.raises(_analyst.AnalysisError, match="analysis.max_file_size_kb = 1 KB"):
        _analyst.analyze_file(project_map, _entry(project_map, "main.py"), None, ctx)

    assert model.calls == 0


# --- Zgodność z kodem ---

def test_note_with_function_outside_file_goes_back_to_analyst(
    tmp_path,
) -> None:
    """Notatka z funkcją, której nie ma w pliku, wraca do analityka z problemem zgodności z kodem."""
    replies = iter([GOOD_NOTE, None])

    def respond(
        messages: list,
    ) -> str:
        """Najpierw notatka o `policz` (nie ma jej w `main.py`), potem notatka pasująca do pliku."""
        reply = next(replies) or note_for_prompt(messages)
        return reply

    project_map, ctx, model = _setup(tmp_path, [])
    model.respond = respond

    result = _analyst.analyze_file(project_map, _entry(project_map, "main.py"), None, ctx)

    assert model.calls == 2
    assert "funkcji `policz` nie ma w pliku. Funkcje, metody i klasy pliku: `MiniWorker`, `MiniWorker.initialization`" in model.last_messages[-1].content
    assert result.problems == []
