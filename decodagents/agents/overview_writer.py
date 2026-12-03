"""Autor przeglądu: `przeglad.md` - szeroki obraz robota za cenę jednego wywołania (krok 49, poziom 2).

Istnieje, bo model w kilocode zaczyna od pytania „co ten robot robi i gdzie jest ryzyko”,
a odpowiedź rozsiana jest po indeksie, przebiegach i agregatach. Autor przeglądu czyta
tylko pliki wyniku (bez kodu i bez notatek) i pisze krótką syntezę z odsyłaczami do notatek;
kod sprawdza, że każdy odsyłacz prowadzi do istniejącego pliku, a każda pozycja przepływu
i ryzyk wskazuje notatkę.
Warstwa: agenci, wołany przez węzeł `overview_writer` grafu (przed `index`).
"""

import datetime
import os
import re

from langgraph.runtime import Runtime

import decodagents.context as _context
import decodagents.files as _files
import decodagents.formats as _formats
import decodagents.generate as _generate
import decodagents.index as _index
import decodagents.model as _model
import decodagents.output as _output
import decodagents.prompts as _prompts
import decodagents.state as _state


_AGENT = "overview_writer"
_OVERVIEW = "przeglad.md"
_INDEX_FILE = "index.md"
_FLOW_FILES = ("przebieg_frameworku.md", "przebieg_transakcji.md", "przebieg.md")
_AGGREGATE_FILES = ("bledy.md", "dane.md")
_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
_LIST_ITEM = re.compile(r"^(?:-|\d+\.) ")
_ITEM_SECTIONS = ("przeplyw", "ryzyka")
_DESCRIPTION_SECTION = "opis"


# --- Kontrola odsyłaczy ---

def check_links(
    text: str,
    template: _model.Template,
    note_paths: set[str],
    output_files: set[str],
) -> list[str]:
    """Sprawdza odsyłacze przeglądu: każdy prowadzi do notatki albo pliku wyniku; opis ma odsyłacz do notatki, każda pozycja przepływu i ryzyk też.

    Po co: przegląd jest punktem startu - martwy odsyłacz albo pozycja bez notatki zostawia
    model w kilocode z twierdzeniem, którego nie da się sprawdzić w notatce.
    """
    problems = []
    for target in _LINK.findall(text):
        path = target.split("#")[0]
        if path.startswith(("http://", "https://")):
            continue
        if path not in note_paths and path not in output_files:
            problems.append(f"[Odsyłacze] `{target}` nie prowadzi do istniejącej notatki ani pliku wyniku.")
    description = _formats.section_text(text, template, _DESCRIPTION_SECTION)
    if not any(link.split("#")[0] in note_paths for link in _LINK.findall(description)):
        name = _formats.section_by_lines(template, _DESCRIPTION_SECTION).name
        problems.append(f"[{name}] potrzebny co najmniej jeden odsyłacz do notatki `[plik](notatka)`.")
    for key in _ITEM_SECTIONS:
        name = _formats.section_by_lines(template, key).name
        items = [line for line in _formats.section_text(text, template, key).splitlines() if _LIST_ITEM.match(line)]
        if not items:
            problems.append(f"[{name}] potrzebna lista pozycji, każda z odsyłaczem do notatki.")
        for item in items:
            if not any(link.split("#")[0] in note_paths for link in _LINK.findall(item)):
                problems.append(f"[{name}] pozycja bez odsyłacza do notatki: {item.strip()}")
    return problems


# --- Przegląd ---

def overview(
    project_map: _model.ProjectMap,
    index_text: str,
    note_paths: set[str],
    ctx: _context.RunContext,
) -> tuple[str, list[str]]:
    """Pisze przegląd z indeksu, przebiegów i agregatów z katalogu wyników; zwraca (tekst pliku, problemy formy).

    Uwaga: nagłówek pisze kod (szablon), sekcje model; przebiegi i agregaty, których nie ma
    w katalogu wyników, są pomijane.
    """
    formats_dir = ctx.config.paths.formats
    template = _formats.load_template(formats_dir, "przeglad")
    model_template = _formats.model_part(template)
    output_files = {name for name in os.listdir(ctx.output_dir) if name.endswith(".md")} | {_INDEX_FILE}

    def documents(
        names: tuple[str, ...],
    ) -> list[dict[str, str]]:
        """Zwraca pliki wyniku o podanych nazwach, które istnieją, z treścią."""
        found = []
        for name in names:
            path = os.path.join(ctx.output_dir, name)
            if os.path.isfile(path):
                found.append({"nazwa": name, "tekst": _files.read_text_safe(path).strip()})
        return found

    data = {
        "robot": project_map.name,
        "indeks": index_text.strip(),
        "przebiegi": documents(_FLOW_FILES),
        "agregaty": documents(_AGGREGATE_FILES),
        "notatki": sorted(note_paths),
        "szablon": _formats.template_for_prompt(template),
    }
    messages = _prompts.build_messages(ctx.config.paths.prompts, ctx.config.team.dir, _AGENT, data)

    def check(
        text: str,
    ) -> list[str]:
        """Sprawdza odsyłacze przeglądu."""
        problems = check_links(text, model_template, note_paths, output_files)
        return problems

    result = _generate.generate(ctx, _AGENT, messages, model_template, "", _OVERVIEW, check)
    generated = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    head = _formats.render_document(template, {"robot": project_map.name, "data": generated}, {})
    text = _formats.merge_model_sections(head, result.text, template)
    flow = (text, result.problems)
    return flow


def write_overview(
    project_map: _model.ProjectMap,
    project_plan: _model.Plan | None,
    outcomes: dict[str, _model.NoteOutcome],
    ctx: _context.RunContext,
) -> str:
    """Zapisuje `przeglad.md` w katalogu wyników; zwraca ścieżkę albo pusty tekst, gdy przeglądu nie ma.

    Uwaga: bez notatek - bez wywołania modelu (nie ma do czego odsyłać). Błąd modelu zostawia
    wyniki bez przeglądu, traceback w logu.
    """
    path = ""
    note_paths = {outcome.note for outcome in outcomes.values() if outcome.note}
    with ctx.run_log.stage(_AGENT):
        if not note_paths:
            ctx.run_log.write(_AGENT, f"{_OVERVIEW}: pominięty - brak notatek")
            return path
        try:
            index_text, _notes_count, _files_count = _index.build_index(project_map, project_plan, outcomes, ctx)
            text, problems = overview(project_map, index_text, note_paths, ctx)
            path = _output.write_text(ctx.output_dir, _OVERVIEW, text)
            ctx.run_log.write(_AGENT, f"{_OVERVIEW}: zapisany, problemy formy: {len(problems)}")
        except Exception as error:
            ctx.run_log.error(_AGENT, error)
            ctx.run_log.write(_AGENT, f"{_OVERVIEW}: BRAK PRZEGLĄDU - {type(error).__name__}: {error}")
    return path


def overview_writer_node(
    state: _state.RunState,
    runtime: Runtime[_context.RunContext],
) -> dict:
    """Węzeł `overview_writer`: `przeglad.md` z plików wyniku, przed zapisem `index.md`."""
    write_overview(state["project_map"], state.get("plan"), state.get("notes", {}), runtime.context)
    update = {}
    return update
