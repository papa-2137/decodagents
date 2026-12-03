"""Planner: jedno tanie wywołanie modelu po skanie - podsumowanie projektu i wskazówki dla analityków.

Istnieje, bo analityk widzi jeden plik, a planner całą mapę: podsumowanie projektu trafi
do `index.md` (poziom 0), wskazówki i dodatkowa wiedza - do promptów analityków. Planner
nie czyta kodu (decyzja z kroku 32): dostaje mapę projektu i spis bazy wiedzy. Nie może
pominąć pliku - analizowany jest każdy plik z notatką.
Warstwa: agenci.
"""

import datetime

from langgraph.runtime import Runtime

import decodagents.context as _context
import decodagents.formats as _formats
import decodagents.generate as _generate
import decodagents.knowledge as _knowledge
import decodagents.model as _model
import decodagents.output as _output
import decodagents.prompts as _prompts
import decodagents.state as _state


_AGENT = "planner"
_NOTE_ROLES = ("source", "config", "launch")


# --- Dane dla promptu ---

def note_files(
    project_map: _model.ProjectMap,
) -> list[_model.FileEntry]:
    """Zwraca pliki, które dostaną notatkę: role source, config, launch, bez plików frameworka i bez pustych plików.

    Po co: planner pisze wskazówki dokładnie dla tych plików, a analitycy je opisują.

    Uwaga: pusty plik (np. `__init__.py` o rozmiarze 0) nie ma czego opisać - jest tylko
    w drzewie `index.md` (decyzja z kroku 36).
    """
    files = [entry for entry in project_map.files if entry.role in _NOTE_ROLES and not entry.is_framework and entry.size > 0]
    return files


def _prompt_data(
    project_map: _model.ProjectMap,
    knowledge: list[_model.KnowledgeFile],
    template: _model.Template,
) -> dict:
    """Zwraca dane dla `prompts/planner/user.md`: mapa bez kodu i bez numerów linii wiedzy, spis wiedzy, szablon."""
    notes = note_files(project_map)
    data = {
        "robot": project_map.name,
        "technologia": project_map.technology or "brak",
        "framework": project_map.framework or "brak",
        "punkty_wejscia": [{"plik": point.path, "linia": point.line, "powod": point.reason} for point in project_map.entrypoints],
        "punkty_frameworka": [
            {"punkt": hook.point, "zakres": hook.scope, "plik": hook.path, "jednostka": hook.unit, "uzywa": [f"`{path}`" for path in hook.uses]}
            for hook in project_map.hooks
        ],
        "pliki": [
            {
                "sciezka": entry.path, "rola": entry.role, "zasieg": entry.scope,
                "jednostki": [unit.name for unit in entry.units],
                "odwolania": [f"`{path}`" for path in entry.references.files],
                "pakiety": entry.references.packages,
                "wiedza": [match.name for match in entry.knowledge],
            }
            for entry in notes
        ],
        "pozostale": [{"sciezka": entry.path, "rola": entry.role} for entry in project_map.files if entry not in notes],
        "wiedza": _knowledge.knowledge_summary(knowledge),
        "szablon": _formats.template_for_prompt(template),
    }
    return data


# --- Kontrola i odczyt planu ---

def _content_problems(
    text: str,
    template: _model.Template,
    paths: list[str],
    knowledge_names: list[str],
) -> list[str]:
    """Zwraca problemy treści planu: ścieżki spoza plików do notatek i pliki wiedzy spoza bazy."""
    problems = []
    for entry in _formats.extract_entries(text, template):
        where = f"[{entry.section}] linia {entry.note_line}"
        path = entry.fields.get("plik")
        if path is not None and path not in paths:
            problems.append(f"{where}: plik `{path}` nie jest na liście plików do notatek - przepisz ścieżkę dokładnie z mapy.")
        name = entry.fields.get("plik_wiedzy")
        if name is not None and name not in knowledge_names:
            problems.append(f"{where}: plik wiedzy `{name}` nie istnieje w spisie bazy wiedzy.")
        for item in entry.lists.get("pliki", []):
            if item.get("plik") not in paths:
                problems.append(f"{where}: plik `{item.get('plik')}` w liście „dla:” nie jest na liście plików do notatek.")
    return problems


def read_plan(
    text: str,
    template: _model.Template,
) -> _model.Plan:
    """Czyta plan z Markdown: podsumowanie, wskazówki (plik → tekst) i dodatkową wiedzę (plik wiedzy → pliki).

    Po co: analitycy i `index.md` dostają plan jako dane, bez znajomości nazw sekcji
    (sekcje po kluczach `linie` z szablonu `plan`).

    Uwaga: dwie wskazówki dla jednego pliku są łączone w jeden tekst.
    """
    result = _model.Plan(summary=_formats.section_text(text, template, "podsumowanie"), text=text)
    for entry in _formats.extract_entries(text, template):
        if entry.kind == "wskazowki":
            path = entry.fields["plik"]
            result.hints[path] = (result.hints[path] + " " if path in result.hints else "") + entry.fields["wskazowka"]
        elif entry.kind == "wiedza":
            paths = result.extra_knowledge.setdefault(entry.fields["plik_wiedzy"], [])
            paths += [item["plik"] for item in entry.lists.get("pliki", []) if item["plik"] not in paths]
    return result


# --- Agent ---

def plan(
    project_map: _model.ProjectMap,
    ctx: _context.RunContext,
) -> _model.Plan:
    """Woła model plannera, sprawdza formę i treść planu, zapisuje `_robocze/plan.md` i zwraca plan.

    Po co: podsumowanie projektu i wskazówki dla analityków z jednego wywołania modelu.

    Uwaga: problemy formy, które zostały po poprawkach, są w logu; przebieg idzie dalej
    z tym, co da się odczytać.
    """
    with ctx.run_log.stage(_AGENT):
        template = _formats.load_template(ctx.config.paths.formats, "plan")
        data = _prompt_data(project_map, ctx.knowledge, template)
        messages = _prompts.build_messages(ctx.config.paths.prompts, ctx.config.team.dir, _AGENT, data)
        paths = [entry.path for entry in note_files(project_map)]
        names = [item.name for item in ctx.knowledge]

        def check_content(
            text: str,
        ) -> list[str]:
            """Sprawdza treść planu względem mapy i bazy wiedzy."""
            problems = _content_problems(text, template, paths, names)
            return problems

        result = _generate.generate(ctx, _AGENT, messages, template, "", project_map.name, check_content)
        generated = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        text = _formats.render_head(template, {"robot": project_map.name, "data": generated}) + "\n\n" + result.text.strip() + "\n"
        path = _output.write_text(ctx.output_dir, "_robocze/plan.md", text)
        project_plan = read_plan(text, template)
        missing = [item for item in paths if item not in project_plan.hints]
        ctx.run_log.write(
            _AGENT,
            f"wskazówki: {len(project_plan.hints)}/{len(paths)}, dodatkowa wiedza: {len(project_plan.extra_knowledge)}, "
            f"problemy formy: {len(result.problems)}, bez wskazówki: {', '.join(missing) or 'brak'} - plan: {path}",
        )
    return project_plan


def planner_node(
    state: _state.RunState,
    runtime: Runtime[_context.RunContext],
) -> dict:
    """Węzeł `planner`: plan do stanu."""
    update = {"plan": plan(state["project_map"], runtime.context)}
    return update
