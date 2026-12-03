"""`index.md` - mapa wyników, od której przyszły model zaczyna pracę (W2, poziom 0).

Istnieje, bo model w kilocode musi w jednym pliku dostać: o czym jest robot, skąd się
uruchamia, jak wpina się we framework, w jakiej kolejności czytać notatki, co jest w każdym
pliku wyniku i czego brakuje. Plik składa kod z mapy, planu, notatek i szablonów; linie
pochodzą ze wzorów `formaty/index.md` (reguła 8 w `AGENTS.md`).
Warstwa: rdzeń, wołany przez węzeł `index` grafu (na końcu) i przez autora przeglądu (`build_index`).
"""

import datetime
import os
import re

from langgraph.runtime import Runtime

import decodagents.context as _context
import decodagents.files as _files
import decodagents.formats as _formats
import decodagents.map_report as _map_report
import decodagents.model as _model
import decodagents.output as _output
import decodagents.state as _state


_STAGE = "index"
_INDEX_FILE = "index.md"
_NO_VALUE = "brak"
_NO_SUMMARY = "Podsumowanie projektu niedostępne (brak planu z poprzedniego przebiegu)."
_TEAM_PROMPT_WHEN = "Zasady pracy na tych notatkach (prompt zespołu) - kilocode wczytuje go sam."


# --- Części ---

def first_sentence(
    text: str,
) -> str:
    """Zwraca pierwsze zdanie tekstu (do kropki, wykrzyknika albo pytajnika ze spacją lub końcem); bez zdania - pierwszą linię."""
    flat = " ".join(text.split())
    match = re.match(r"(.+?[.!?])(\s|$)", flat)
    sentence = match.group(1) if match else flat
    return sentence


def _output_files(
    output_dir: str,
    formats_dir: str,
    team_prompt_name: str = "",
) -> list[dict[str, str]]:
    """Zwraca pliki wyniku z katalogu głównego wyników (bez `index.md`) z jednym zdaniem „kiedy czytać” z ich szablonów.

    Uwaga: nazwę szablonu daje nazwa pliku bez `.md`; prompt zespołu (`team_prompt_name`) ma
    stały opis, a inny plik bez szablonu - opis ogólny.
    """
    files = []
    for name in sorted(os.listdir(output_dir)):
        path = os.path.join(output_dir, name)
        if not name.endswith(".md") or name == _INDEX_FILE or not os.path.isfile(path):
            continue
        template_name = name[: -len(".md")]
        when = _TEAM_PROMPT_WHEN if name == team_prompt_name else ""
        if not when and os.path.isfile(os.path.join(formats_dir, name)):
            when = _formats.load_template(formats_dir, template_name).when_to_read
        files.append({"plik": name, "sciezka": name, "kiedy": when or "plik wyniku"})
    return files


def _coverage(
    project_map: _model.ProjectMap,
    outcomes: dict[str, _model.NoteOutcome],
) -> list[dict[str, str]]:
    """Zwraca pozycje pokrycia: pliki bez notatki, notatki z problemami formy lub zgodności, uwagi po ostatniej recenzji, pliki pominięte."""
    items = []
    for path in sorted(outcomes):
        outcome = outcomes[path]
        if outcome.error:
            items.append({"plik": path, "powod": f"brak notatki: {outcome.error}"})
        if outcome.problems:
            items.append({"plik": path, "powod": f"notatka z problemami formy lub zgodności z kodem: {len(outcome.problems)}"})
        if outcome.remarks:
            items.append({"plik": path, "powod": f"uwagi recenzenta po ostatniej recenzji: {len(outcome.remarks)}"})
    for entry in project_map.files:
        if entry.is_framework:
            items.append({"plik": entry.path, "powod": "plik frameworka - pominięty, opis we wiedzy frameworka"})
        elif entry.role == "secret":
            items.append({"plik": entry.path, "powod": "sekret - tylko metadane, treść nie była czytana"})
        elif entry.role in ("source", "config", "launch") and entry.size == 0:
            items.append({"plik": entry.path, "powod": "pusty plik - bez notatki"})
    return items


# --- Dokument ---

def index_markdown(
    project_map: _model.ProjectMap,
    project_plan: _model.Plan | None,
    outcomes: dict[str, _model.NoteOutcome],
    note_texts: dict[str, str],
    output_files: list[dict[str, str]],
    note_template: _model.Template,
    index_template: _model.Template,
    generated: str,
) -> str:
    """Składa `index.md` według szablonu z mapy projektu, planu, wyników notatek i listy plików wyniku.

    Po co: poziom 0 - przyszły model wie, od czego zacząć i gdzie czego szukać.

    Uwaga: `note_texts` to plik robota → treść jego notatki (tylko pliki z notatką);
    kolejność czytania obejmuje tylko pliki z notatką.
    """
    sections = {key: _formats.section_by_lines(index_template, key) for key in (
        "punkty_wejscia", "punkty_frameworka", "kolejnosc", "notatki", "pliki_wyniku", "pokrycie",
    )}
    summary = project_plan.summary if project_plan is not None and project_plan.summary else _NO_SUMMARY
    notes = {path: outcomes[path].note for path in note_texts}
    order = [path for path in project_map.reading_order if path in notes]
    order += sorted(path for path in notes if path not in order)
    bodies = {
        "o_projekcie": [summary],
        "punkty_wejscia": [
            _formats.fill_line(sections["punkty_wejscia"], {"plik": point.path, "linia": point.line, "opis": point.reason})
            for point in project_map.entrypoints
        ],
        "punkty_frameworka": [
            _formats.fill_line(sections["punkty_frameworka"], {"punkt": hook.point, "zakres": hook.scope, "plik": hook.path, "linia": hook.line})
            for hook in project_map.hooks
        ],
        "kolejnosc": [
            _formats.fill_line(sections["kolejnosc"], {"nr": number, "plik": path, "notatka": notes[path]})
            for number, path in enumerate(order, start=1)
        ],
        "notatki": [
            _formats.fill_line(sections["notatki"], {
                "plik": path,
                "notatka": notes[path],
                "cel": first_sentence(_formats.section_text(note_texts[path], note_template, "cel")) or _NO_VALUE,
            })
            for path in sorted(notes)
        ],
        "pliki_wyniku": [_formats.fill_line(sections["pliki_wyniku"], item) for item in output_files],
        "drzewo": _map_report.tree_lines(project_map.files),
        "pokrycie": [_formats.fill_line(sections["pokrycie"], item) for item in _coverage(project_map, outcomes)],
    }
    head = {
        "robot": project_map.name,
        "data": generated,
        "technologia": project_map.technology or _NO_VALUE,
        "framework": project_map.framework or _NO_VALUE,
    }
    text = _formats.render_document(index_template, head, bodies)
    return text


# --- Węzeł ---

def build_index(
    project_map: _model.ProjectMap,
    project_plan: _model.Plan | None,
    outcomes: dict[str, _model.NoteOutcome],
    ctx: _context.RunContext,
) -> tuple[str, int, int]:
    """Składa tekst `index.md` z mapy, planu, notatek z dysku i plików wyniku; zwraca (tekst, liczba notatek, liczba plików wyniku).

    Po co: ten sam tekst trafia do pliku (`write_index`) i do promptu autora przeglądu,
    który działa przed zapisem indeksu (żeby `przeglad.md` był w spisie plików wyniku).
    """
    formats_dir = ctx.config.paths.formats
    note_texts = {}
    for path, outcome in outcomes.items():
        if outcome.note:
            note_texts[path] = _files.read_text_safe(os.path.join(ctx.output_dir, *outcome.note.split("/")))
    output_files = _output_files(ctx.output_dir, formats_dir, ctx.config.team.prompt_output_name)
    generated = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    text = index_markdown(
        project_map,
        project_plan,
        outcomes,
        note_texts,
        output_files,
        _formats.load_template(formats_dir, "notatka"),
        _formats.load_template(formats_dir, "index"),
        generated,
    )
    result = (text, len(note_texts), len(output_files))
    return result


def write_index(
    project_map: _model.ProjectMap,
    project_plan: _model.Plan | None,
    outcomes: dict[str, _model.NoteOutcome],
    ctx: _context.RunContext,
) -> str:
    """Zapisuje `index.md` w katalogu wyników i linię w logu; zwraca ścieżkę pliku.

    Uwaga: wołany na końcu - spis plików wyniku obejmuje to, co już leży w katalogu wyników.
    """
    with ctx.run_log.stage(_STAGE):
        text, notes_count, files_count = build_index(project_map, project_plan, outcomes, ctx)
        path = _output.write_text(ctx.output_dir, _INDEX_FILE, text)
        ctx.run_log.write(_STAGE, f"index.md: notatek {notes_count}, plików wyniku {files_count} - {path}")
    return path


def index_node(
    state: _state.RunState,
    runtime: Runtime[_context.RunContext],
) -> dict:
    """Węzeł `index`: `index.md` z mapy, planu i notatek w stanie."""
    write_index(state["project_map"], state.get("plan"), state.get("notes", {}), runtime.context)
    update = {}
    return update
