"""Analityk: notatka jednego pliku robota według szablonu `formaty/notatka.md`.

Istnieje jako serce produktu - z notatek przyszły model odpowiada na pytania o robota bez
kodu. Analityk dostaje kod pliku z numerami linii (po zamaskowaniu sekretów), kontekst
z mapy i planu (bez kodu sąsiadów) oraz tylko tę wiedzę, która dotyczy pliku (decyzje
z kroku 33). Nagłówek notatki składa kod, model pisze sekcje od „Cel”.
Warstwa: agenci.
"""

import datetime
import os

from langgraph.runtime import Runtime

import decodagents.context as _context
import decodagents.files as _files
import decodagents.formats as _formats
import decodagents.generate as _generate
import decodagents.model as _model
import decodagents.output as _output
import decodagents.prompts as _prompts
import decodagents.state as _state
import decodagents.technologies as _technologies


_AGENT = "analyst"
_FRAMEWORK_KIND = "framework"
_TECHNOLOGY_KIND = "technologia"
_NO_VALUE = "brak"


# --- Kod pliku ---

def _code_for_model(
    project_map: _model.ProjectMap,
    entry: _model.FileEntry,
    secret_patterns: list[str],
) -> str:
    """Zwraca kod pliku dla modelu: odczyt obcego pliku, maskowanie sekretów, postać z technologii (numery linii)."""
    text = _files.mask_secrets(_files.read_text_safe(os.path.join(project_map.root, *entry.path.split("/"))), secret_patterns)
    technology_class = _technologies.TECHNOLOGIES.get(entry.technology)
    if technology_class is not None:
        code = technology_class().prepare_code(project_map.root, entry.path, text)
    else:
        code = _files.number_lines(text)
    return code


# --- Wiedza ---

def knowledge_for_file(
    project_map: _model.ProjectMap,
    entry: _model.FileEntry,
    project_plan: _model.Plan | None,
    knowledge: list[_model.KnowledgeFile],
) -> list[_model.KnowledgeFile]:
    """Zwraca pliki wiedzy dla analizy jednego pliku, w kolejności: technologia, framework, pozostałe.

    Systemy i inne: dopasowane przez kod w tym pliku i dodane przez plannera dla tego pliku.
    Framework: tylko gdy plik implementuje punkty frameworka albo ma dopasowany wzorzec
    frameworka. Technologia: zawsze dla pliku kodu (plik wiedzy o nazwie technologii).

    Po co: analityk dostaje tylko wiedzę, która dotyczy jego pliku - krótszy prompt i mniej
    pokusy, żeby opisywać systemy, których plik nie dotyka.
    """
    names = [match.name for match in entry.knowledge]
    if project_plan is not None:
        names += [name for name, paths in project_plan.extra_knowledge.items() if entry.path in paths]
    has_hooks = any(hook.path == entry.path for hook in project_map.hooks)
    selected = []
    for item in knowledge:
        if item.kind == _TECHNOLOGY_KIND:
            wanted = entry.role == "source" and (item.name == f"{entry.technology}.md" or item.name in names)
        elif item.kind == _FRAMEWORK_KIND:
            wanted = item.name == project_map.framework and (has_hooks or item.name in names)
        else:
            wanted = item.name in names
        if wanted:
            selected.append(item)
    order = {_TECHNOLOGY_KIND: 0, _FRAMEWORK_KIND: 1}
    selected.sort(key=lambda item: order.get(item.kind, 2))
    return selected


# --- Dane dla promptu ---

def _neighbours(
    project_map: _model.ProjectMap,
    entry: _model.FileEntry,
) -> tuple[list[dict], list[dict]]:
    """Zwraca sąsiadów pliku z mapy: pliki, do których się odwołuje (z jednostkami), i pliki, które go używają."""
    by_path = {item.path: item for item in project_map.files}
    references = [
        {"sciezka": path, "jednostki": [unit.name for unit in by_path[path].units]}
        for path in entry.references.files if path in by_path
    ]
    users = []
    for item in project_map.files:
        points = [hook.point for hook in project_map.hooks if hook.path == item.path and entry.path in hook.uses]
        if entry.path in item.references.files or points:
            users.append({"sciezka": item.path, "punkty": points})
    result = (references, users)
    return result


def _prompt_data(
    project_map: _model.ProjectMap,
    entry: _model.FileEntry,
    project_plan: _model.Plan | None,
    ctx: _context.RunContext,
    template: _model.Template,
) -> dict:
    """Zwraca dane dla `prompts/analyst/user.md`: kod, kontekst z mapy i planu, wiedza pliku, szablon dla roli."""
    references, users = _neighbours(project_map, entry)
    data = {
        "plik": entry.path,
        "rola": entry.role,
        "zasieg": entry.scope,
        "robot": project_map.name,
        "technologia": project_map.technology or _NO_VALUE,
        "framework": project_map.framework or _NO_VALUE,
        "podsumowanie": project_plan.summary if project_plan is not None else "",
        "wskazowka": project_plan.hints.get(entry.path, "") if project_plan is not None else "",
        "jednostki": [{"nazwa": unit.name, "od": unit.start, "do": unit.end} for unit in entry.units],
        "punkty": [
            {"punkt": hook.point, "zakres": hook.scope, "jednostka": hook.unit, "linia": hook.line, "uzywa": [f"`{path}`" for path in hook.uses]}
            for hook in project_map.hooks if hook.path == entry.path
        ],
        "odwolania": references,
        "uzywany_przez": users,
        "pakiety": entry.references.packages,
        "punkty_wejscia": [{"plik": point.path, "linia": point.line, "powod": point.reason} for point in project_map.entrypoints],
        "wiedza": [
            {"nazwa": item.name, "rodzaj": item.kind, "tekst": item.text.strip()}
            for item in knowledge_for_file(project_map, entry, project_plan, ctx.knowledge)
        ],
        "kod": _code_for_model(project_map, entry, ctx.config.scan.secret_values),
        "szablon": _formats.template_for_prompt(template),
    }
    return data


# --- Nagłówek ---

def note_head(
    project_map: _model.ProjectMap,
    entry: _model.FileEntry,
    template: _model.Template,
    generated: str,
) -> str:
    """Zwraca nagłówek notatki według szablonu: plik, rola, zasięg, punkty frameworka, data.

    Po co: nagłówek to fakty ze skanera - pisze go kod, nie model (reguła 7).
    """
    points = [f"`{hook.point}` ({hook.scope})" for hook in project_map.hooks if hook.path == entry.path]
    fields = {
        "plik": entry.path,
        "rola": entry.role,
        "zasieg": entry.scope,
        "punkty_frameworka": ", ".join(points) or _NO_VALUE,
        "data": generated,
    }
    head = _formats.render_head(template, fields)
    return head


# --- Agent ---

def analyze_file(
    project_map: _model.ProjectMap,
    entry: _model.FileEntry,
    project_plan: _model.Plan | None,
    ctx: _context.RunContext,
) -> _model.GenerateResult:
    """Pisze notatkę jednego pliku: prompt z kodem i kontekstem → `generate` z kontrolą formy dla roli → nagłówek z kodu.

    Po co: jedna notatka, którą da się wywołać bez grafu (próbnik, testy) i z grafu (krok 34).

    Uwaga: wynik ma pełny tekst notatki (nagłówek + sekcje) i problemy formy, które zostały;
    zapis do `notatki/` należy do wołającego. Plan może być `None` (bez podsumowania i wskazówki).
    """
    template = _formats.load_template(ctx.config.paths.formats, "notatka")
    data = _prompt_data(project_map, entry, project_plan, ctx, template)
    messages = _prompts.build_messages(ctx.config.paths.prompts, ctx.config.team.dir, _AGENT, data)
    result = _generate.generate(ctx, _AGENT, messages, template, entry.role, entry.path)
    generated = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    result.text = note_head(project_map, entry, template, generated) + "\n\n" + result.text.strip() + "\n"
    return result


def write_note(
    project_map: _model.ProjectMap,
    entry: _model.FileEntry,
    project_plan: _model.Plan | None,
    ctx: _context.RunContext,
) -> _model.NoteOutcome:
    """Pisze notatkę pliku i zapisuje ją w `notatki/<plik>.md`; błąd zamienia na wynik z opisem błędu.

    Po co: awaria jednego pliku (błąd modelu, nieczytelny plik) nie przerywa przebiegu (W13) -
    plik trafia na listę braków w stanie, a reszta notatek powstaje.

    Uwaga: łapie każdy wyjątek poza przerwaniem przez użytkownika (Ctrl+C); traceback idzie do logu.
    """
    try:
        result = analyze_file(project_map, entry, project_plan, ctx)
        note = f"notatki/{entry.path}.md"
        _output.write_text(ctx.output_dir, note, result.text)
        outcome = _model.NoteOutcome(path=entry.path, note=note, problems=result.problems)
        ctx.run_log.write(_AGENT, f"{entry.path}: notatka zapisana, problemy formy: {len(result.problems)}, odpowiedzi: {result.answers}")
    except Exception as error:
        ctx.run_log.error(_AGENT, error)
        outcome = _model.NoteOutcome(path=entry.path, error=f"{type(error).__name__}: {error}")
        ctx.run_log.write(_AGENT, f"{entry.path}: BRAK NOTATKI - {outcome.error}")
    return outcome


def analyst_node(
    task: _state.AnalystTask,
    runtime: Runtime[_context.RunContext],
) -> dict:
    """Węzeł `analyst`: notatka jednego pliku (zadanie z `Send`) dopisana do listy `notes` w stanie."""
    update = {"notes": [write_note(task["project_map"], task["entry"], task["plan"], runtime.context)]}
    return update
