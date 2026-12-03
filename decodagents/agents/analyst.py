"""Analityk: notatka jednego pliku robota według szablonu `formaty/notatka.md`.

Istnieje jako serce produktu - z notatek przyszły model odpowiada na pytania o robota bez
kodu. Analityk dostaje kod pliku z numerami linii (po zamaskowaniu sekretów), kontekst
z mapy i planu (bez kodu sąsiadów) oraz tylko tę wiedzę, która dotyczy pliku (decyzje
z kroku 33). Nagłówek notatki składa kod, model pisze sekcje od „Cel”.
Warstwa: agenci.
"""

import dataclasses
import datetime
import os

from langgraph.runtime import Runtime

import decodagents.agents.editor as _editor
import decodagents.chunks as _chunks
import decodagents.context as _context
import decodagents.files as _files
import decodagents.formats as _formats
import decodagents.generate as _generate
import decodagents.model as _model
import decodagents.note_check as _note_check
import decodagents.output as _output
import decodagents.prompts as _prompts
import decodagents.state as _state
import decodagents.technologies as _technologies


_AGENT = "analyst"
_FRAMEWORK_KIND = "framework"
_TECHNOLOGY_KIND = "technologia"
_NO_VALUE = "brak"


# --- Błędy ---

class AnalysisError(Exception):
    """Plik, którego analityk nie opisuje (np. większy niż bezpiecznik `analysis.max_file_size_kb`).

    Po co: plik trafia na listę braków z czytelnym powodem, zamiast zjeść limit modelu.
    """


# --- Kod pliku ---

def code_for_model(
    project_map: _model.ProjectMap,
    entry: _model.FileEntry,
    secret_patterns: list[str],
) -> str:
    """Zwraca kod pliku dla modelu: odczyt obcego pliku, maskowanie sekretów, postać z technologii (numery linii).

    Uwaga: używa go też recenzent - widzi ten sam kod co analityk.
    """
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


def prompt_data(
    project_map: _model.ProjectMap,
    entry: _model.FileEntry,
    project_plan: _model.Plan | None,
    ctx: _context.RunContext,
    template: _model.Template,
    code: str,
    chunk: dict | None,
    fix: dict | None = None,
) -> dict:
    """Zwraca dane dla `prompts/analyst/user.md`: kod (cały albo kawałek), kontekst z mapy i planu, wiedza pliku, szablon.

    Po co: ten sam kontekst dostaje recenzent - ocenia notatkę na tych samych danych co analityk.

    Uwaga: dla kawałka jednostki są ograniczone do tych, które zachodzą na jego linie.
    `fix` (poprawka po recenzji) ma poprzednią notatkę i uwagi recenzenta.
    """
    references, users = _neighbours(project_map, entry)
    units = entry.units if chunk is None else [unit for unit in entry.units if unit.start <= chunk["do"] and unit.end >= chunk["od"]]
    data = {
        "plik": entry.path,
        "rola": entry.role,
        "zasieg": entry.scope,
        "robot": project_map.name,
        "technologia": project_map.technology or _NO_VALUE,
        "framework": project_map.framework or _NO_VALUE,
        "podsumowanie": project_plan.summary if project_plan is not None else "",
        "wskazowka": project_plan.hints.get(entry.path, "") if project_plan is not None else "",
        "jednostki": [{"nazwa": unit.name, "od": unit.start, "do": unit.end} for unit in units],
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
        "kod": code,
        "kawalek": chunk,
        "poprawka": fix,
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

def _check_size(
    project_map: _model.ProjectMap,
    entry: _model.FileEntry,
    ctx: _context.RunContext,
) -> None:
    """Rzuca `AnalysisError`, gdy plik jest większy niż bezpiecznik `analysis.max_file_size_kb`."""
    limit_kb = ctx.config.analysis.max_file_size_kb
    size_kb = os.path.getsize(os.path.join(project_map.root, *entry.path.split("/"))) / 1024
    if size_kb > limit_kb:
        raise AnalysisError(f"plik ma {size_kb:.0f} KB, więcej niż analysis.max_file_size_kb = {limit_kb} KB - pominięty bez wywołania modelu")


def _ask(
    project_map: _model.ProjectMap,
    entry: _model.FileEntry,
    project_plan: _model.Plan | None,
    ctx: _context.RunContext,
    template: _model.Template,
    code: str,
    chunk: dict | None,
    target: str,
    total_lines: int,
    fix: dict | None = None,
) -> _model.GenerateResult:
    """Jedno wywołanie analityka (cały plik, kawałek albo poprawka) przez `generate` z kontrolą formy dla roli i zgodności z kodem."""
    data = prompt_data(project_map, entry, project_plan, ctx, template, code, chunk, fix)
    messages = _prompts.build_messages(ctx.config.paths.prompts, ctx.config.team.dir, _AGENT, data)

    def check_code(
        text: str,
    ) -> list[str]:
        """Sprawdza funkcje i numery linii notatki względem jednostek pliku ze skanera."""
        problems = _note_check.check_note_against_code(text, template, entry.units, total_lines)
        return problems

    result = _generate.generate(ctx, _AGENT, messages, template, entry.role, target, check_code)
    return result


def _analyze_chunks(
    project_map: _model.ProjectMap,
    entry: _model.FileEntry,
    project_plan: _model.Plan | None,
    ctx: _context.RunContext,
    template: _model.Template,
    code_lines: list[str],
    ranges: list[tuple[int, int]],
) -> _model.GenerateResult:
    """Opisuje plik po kawałkach, a redaktor składa z nich jedną notatkę.

    Kawałek dostaje cel, czynności i błędy z notatek poprzednich kawałków (decyzja z kroku 35b):
    zależność z dalszej części pliku (np. `break` w kawałku 1, skutek w kawałku 2) jest wtedy
    widoczna bez powtarzania kodu.
    """
    results = []
    earlier = []
    for number, (first, last) in enumerate(ranges, start=1):
        chunk = {"nr": number, "z": len(ranges), "od": first, "do": last, "wszystkich": len(code_lines), "wczesniej": list(earlier)}
        target = f"{entry.path} [kawałek {number}/{len(ranges)}, linie {first}-{last}]"
        result = _ask(project_map, entry, project_plan, ctx, template, "\n".join(code_lines[first - 1:last]), chunk, target, len(code_lines))
        results.append(result)
        earlier.append({
            "od": first,
            "do": last,
            "cel": _formats.section_text(result.text, template, "cel") or _NO_VALUE,
            "czynnosci": _formats.section_text(result.text, template, "czynnosci") or _NO_VALUE,
            "bledy": _formats.section_text(result.text, template, "bledy") or _NO_VALUE,
        })
    chunk_notes = [
        {"nr": number, "od": first, "do": last, "tekst": result.text.strip()}
        for number, ((first, last), result) in enumerate(zip(ranges, results), start=1)
    ]
    edited = _editor.edit_chunks(entry, len(code_lines), chunk_notes, ctx, template)
    edited.answers += sum(result.answers for result in results)
    return edited


def analyze_file(
    project_map: _model.ProjectMap,
    entry: _model.FileEntry,
    project_plan: _model.Plan | None,
    ctx: _context.RunContext,
) -> _model.GenerateResult:
    """Pisze notatkę jednego pliku: prompt z kodem i kontekstem → `generate` z kontrolą formy dla roli → nagłówek z kodu.

    Każda odpowiedź (cały plik, kawałek, redakcja) przechodzi kontrolę formy i zgodności
    z kodem (`note_check`: funkcje i numery linii względem skanera). Plik dłuższy niż `analysis.chunk_lines` linii jest opisywany po kawałkach (`chunks.split_ranges`,
    numery linii bezwzględne, cel, czynności i błędy poprzednich kawałków w prompcie), a jedną notatkę
    z notatek kawałków składa redaktor (`agents/editor.py`, decyzja z kroku 35a).

    Po co: jedna notatka, którą da się wywołać bez grafu (próbnik, testy) i z grafu (krok 34).

    Uwaga: wynik ma pełny tekst notatki (nagłówek + sekcje) i problemy formy, które zostały
    (przy kawałkach - problemy notatki redaktora); zapis do `notatki/` należy do wołającego. Plan
    może być `None`. Plik większy niż bezpiecznik daje `AnalysisError`. Podział zakłada,
    że kod dla modelu ma jedną linię na linię pliku (numerowanie linii).
    """
    template = _formats.load_template(ctx.config.paths.formats, "notatka")
    _check_size(project_map, entry, ctx)
    code = code_for_model(project_map, entry, ctx.config.scan.secret_values)
    code_lines = code.split("\n")
    ranges = _chunks.split_ranges(len(code_lines), entry.units, ctx.config.analysis.chunk_lines)
    if len(ranges) == 1:
        result = _ask(project_map, entry, project_plan, ctx, template, code, None, entry.path, len(code_lines))
    else:
        ctx.run_log.write(_AGENT, f"{entry.path}: {len(code_lines)} linii - {len(ranges)} kawałki: {', '.join(f'{a}-{b}' for a, b in ranges)}")
        result = _analyze_chunks(project_map, entry, project_plan, ctx, template, code_lines, ranges)
    generated = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    result.text = note_head(project_map, entry, template, generated) + "\n\n" + result.text.strip() + "\n"
    return result


def is_chunked(
    project_map: _model.ProjectMap,
    entry: _model.FileEntry,
    ctx: _context.RunContext,
) -> bool:
    """Mówi, czy plik jest opisywany po kawałkach (dłuższy niż `analysis.chunk_lines` linii)."""
    lines = len(code_for_model(project_map, entry, ctx.config.scan.secret_values).split("\n"))
    chunked = len(_chunks.split_ranges(lines, entry.units, ctx.config.analysis.chunk_lines)) > 1
    return chunked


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
        outcome = _model.NoteOutcome(path=entry.path, note=note, problems=result.problems, chunked=is_chunked(project_map, entry, ctx))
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
    """Węzeł `analyst`: notatka jednego pliku (zadanie z `Send`) zapisana pod ścieżką pliku w `notes`."""
    outcome = write_note(task["project_map"], task["entry"], task["plan"], runtime.context)
    update = {"notes": {outcome.path: outcome}}
    return update


# --- Poprawka po recenzji ---

def fix_note(
    project_map: _model.ProjectMap,
    entry: _model.FileEntry,
    project_plan: _model.Plan | None,
    previous_note: str,
    remarks: list[str],
    ctx: _context.RunContext,
) -> _model.GenerateResult:
    """Poprawia notatkę według uwag recenzenta: zwykły prompt analityka + poprzednia notatka i uwagi → cała notatka od nowa.

    Po co: analityk widzi kod i sam ocenia uwagi recenzenta (uwagę niezgodną z kodem pomija);
    poprawiona notatka przechodzi tę samą kontrolę formy i zgodności z kodem.

    Uwaga: notatkę pliku opisanego po kawałkach poprawia redaktor - nanosi uwagi bez kodu
    (decyzja z kroku 40a), zamiast pisać notatkę od nowa z całego długiego pliku.
    """
    template = _formats.load_template(ctx.config.paths.formats, "notatka")
    code = code_for_model(project_map, entry, ctx.config.scan.secret_values)
    total_lines = len(code.split("\n"))
    if is_chunked(project_map, entry, ctx):
        result = _editor.apply_remarks(entry, total_lines, previous_note, remarks, ctx, template)
    else:
        fix = {"notatka": previous_note.strip(), "uwagi": remarks}
        target = f"{entry.path} (poprawka po recenzji)"
        result = _ask(project_map, entry, project_plan, ctx, template, code, None, target, total_lines, fix)
    generated = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    result.text = note_head(project_map, entry, template, generated) + "\n\n" + result.text.strip() + "\n"
    return result


def rewrite_note(
    project_map: _model.ProjectMap,
    entry: _model.FileEntry,
    project_plan: _model.Plan | None,
    outcome: _model.NoteOutcome,
    ctx: _context.RunContext,
) -> _model.NoteOutcome:
    """Poprawia zapisaną notatkę według uwag z `outcome`, nadpisuje ją i zwraca nowy wynik pliku (do ponownej recenzji).

    Uwaga: błąd poprawki zostawia poprzednią notatkę i uwagi (bez ponownej recenzji), traceback w logu.
    """
    try:
        previous = _files.read_text_safe(os.path.join(ctx.output_dir, *outcome.note.split("/")))
        result = fix_note(project_map, entry, project_plan, previous, outcome.remarks, ctx)
        _output.write_text(ctx.output_dir, outcome.note, result.text)
        updated = dataclasses.replace(outcome, problems=result.problems, fixes=outcome.fixes + 1, remarks=[], reviewed=False)
        ctx.run_log.write(_AGENT, f"{entry.path}: poprawka po recenzji {updated.fixes} zapisana, problemy formy: {len(result.problems)}")
    except Exception as error:
        ctx.run_log.error(_AGENT, error)
        updated = dataclasses.replace(outcome, fixes=outcome.fixes + 1)
        ctx.run_log.write(_AGENT, f"{entry.path}: poprawka po recenzji nieudana - zostaje poprzednia notatka")
    return updated


def fixer_node(
    task: _state.ReviewTask,
    runtime: Runtime[_context.RunContext],
) -> dict:
    """Węzeł `fixer`: poprawka notatki jednego pliku po recenzji (zadanie z `Send`)."""
    outcome = rewrite_note(task["project_map"], task["entry"], task["plan"], task["outcome"], runtime.context)
    update = {"notes": {outcome.path: outcome}}
    return update
