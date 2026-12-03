"""Autor przebiegów: opisy słowne do szkieletów przebiegów (kroki 46-48).

Istnieje, bo szkielet z `flows.py` mówi, co jest podpięte w którym etapie, ale nie mówi,
co robot w tym etapie robi - to model składa z notatek podpiętych plików i wiedzy frameworka.
Model pisze tylko sekcje bez `pisze: kod`; kod składa plik ze szkieletu i odpowiedzi
(`formats.merge_model_sections`), więc etapy i przejścia zostają nietknięte.
Warstwa: agenci, wołany przez węzeł `flow_writer` grafu (po szkieletach).
"""

import os

from langgraph.runtime import Runtime

import decodagents.aggregates as _aggregates
import decodagents.context as _context
import decodagents.files as _files
import decodagents.flows as _flows
import decodagents.formats as _formats
import decodagents.generate as _generate
import decodagents.model as _model
import decodagents.output as _output
import decodagents.prompts as _prompts
import decodagents.state as _state


_AGENT = "flow_writer"
_TRANSACTION_PROMPT = "flow_writer_transakcja"
_PLAIN_PROMPT = "flow_writer_bez_frameworku"
_FRAMEWORK_FLOW = "przebieg_frameworku.md"
_TRANSACTION_FLOW = "przebieg_transakcji.md"
_PLAIN_FLOW = "przebieg.md"
_RUN_SCOPES = ("przebieg", "oba")
_TRANSACTION_SCOPES = ("transakcja", "oba")
_START = "start"
_END = "koniec"
_EXCERPT_KEYS = ("cel", "czynnosci", "bledy", "systemy")


# --- Dane do promptu ---

def note_excerpts(
    notes: list[tuple[str, str, str]],
    scopes: dict[str, str],
    wanted_scopes: tuple[str, ...] | None,
    note_template: _model.Template,
) -> list[dict[str, str]]:
    """Zwraca fragmenty notatek plików o podanych zasięgach (`None` - wszystkich): sekcje celu, czynności, błędów i systemów (po kluczach szablonu).

    Po co: autor przebiegu dostaje to, co opisuje działanie pliku, bez terminów, ustawień
    i uwag utrzymaniowych - mniej tokenów przy tej samej treści przebiegu.
    """
    excerpts = []
    for path, note_path, text in notes:
        scope = scopes.get(path, "brak")
        if wanted_scopes is not None and scope not in wanted_scopes:
            continue
        parts = []
        for key in _EXCERPT_KEYS:
            body = _formats.section_text(text, note_template, key)
            parts.append(f"## {_formats.section_by_lines(note_template, key).name}\n{body or 'Brak.'}")
        excerpts.append({"plik": path, "notatka": note_path, "zasieg": scope, "tekst": "\n\n".join(parts)})
    return excerpts


def check_stage_descriptions(
    text: str,
    template: _model.Template,
    stages: list[dict[str, str]],
) -> list[str]:
    """Sprawdza, czy opisy etapów mają te same numery i nazwy co etapy szkieletu, w tej samej kolejności i bez pominięć.

    Po co: opis etapu ma być przypięty do etapu z kodem i systemami - inna nazwa albo numer
    rozjechałyby opis ze szkieletem.
    """
    found = [(entry.fields["nr"], entry.fields["etap"]) for entry in _formats.extract_entries(text, template) if entry.kind == "opis_etapow"]
    expected = [(stage["nr"], stage["etap"]) for stage in stages]
    problems = []
    if found != expected:
        listed = ", ".join(f"{number}. {name}" for number, name in expected)
        problems.append(f"[Opis etapów] etapy muszą mieć te same numery i nazwy co w szkielecie, w tej kolejności: {listed}.")
    return problems


def check_step_numbers(
    text: str,
    template: _model.Template,
) -> list[str]:
    """Sprawdza, czy kroki (wpisy `linie: kroki`) są numerowane od 1 bez luk i powtórzeń.

    Po co: na numery kroków wskazują przejścia i odsyłacze w opisach - luka albo powtórzenie
    robi z nich niejednoznaczne dane.
    """
    entries = [entry for entry in _formats.extract_entries(text, template) if entry.kind == "kroki"]
    steps = [entry.fields["nr"] for entry in entries]
    problems = []
    if steps != [str(number) for number in range(1, len(steps) + 1)]:
        section = entries[0].section if entries else "Kroki"
        problems.append(f"[{section}] kroki muszą być numerowane od 1 bez luk i powtórzeń, jest: {', '.join(steps) or 'brak'}.")
    return problems


def check_step_links(
    text: str,
    template: _model.Template,
    note_paths: dict[str, str],
) -> list[str]:
    """Sprawdza, czy odsyłacz każdego kroku wskazuje plik robota z notatką i właściwą ścieżkę tej notatki.

    Po co: odsyłacz kroku to droga z przebiegu do notatki - zły plik albo ścieżka dają martwy link.
    """
    problems = []
    for entry in _formats.extract_entries(text, template):
        if entry.kind != "kroki":
            continue
        path, note = entry.fields["plik"].strip("`"), entry.fields["notatka"]
        if path not in note_paths:
            problems.append(f"[{entry.section}] krok {entry.fields['nr']}: `{path}` to nie plik robota z notatką; dozwolone: {', '.join(note_paths)}.")
        elif note != note_paths[path]:
            problems.append(f"[{entry.section}] krok {entry.fields['nr']}: notatka pliku `{path}` to `{note_paths[path]}`, nie `{note}`.")
    return problems


def check_transitions(
    text: str,
    template: _model.Template,
) -> list[str]:
    """Sprawdza graf przejść transakcji: kroki numerowane od 1 bez luk, węzły krawędzi istnieją, `start` i `koniec` użyte poprawnie, każdy krok ma wyjście.

    Po co: `Przejścia` to dane do diagramu rysowanego później innym narzędziem - krawędź
    do nieistniejącego kroku albo krok bez wyjścia dałyby diagram, który się nie domyka.
    """
    entries = _formats.extract_entries(text, template)
    steps = [entry.fields["nr"] for entry in entries if entry.kind == "kroki"]
    edges = [(entry.fields["z"].strip("`"), entry.fields["do"].strip("`")) for entry in entries if entry.kind == "przejscia"]
    problems = check_step_numbers(text, template)
    known = set(steps)
    for source, target in edges:
        if source == _END:
            problems.append(f"[Przejścia] z `{_END}` nic nie wychodzi: {source} -> {target}.")
        elif source != _START and source not in known:
            problems.append(f"[Przejścia] krawędź {source} -> {target}: `{source}` to nie numer kroku z sekcji Kroki ani `{_START}`.")
        if target == _START:
            problems.append(f"[Przejścia] do `{_START}` nic nie wchodzi: {source} -> {target}.")
        elif target != _END and target not in known:
            problems.append(f"[Przejścia] krawędź {source} -> {target}: `{target}` to nie numer kroku z sekcji Kroki ani `{_END}`.")
    from_start = [edge for edge in edges if edge[0] == _START]
    if len(from_start) != 1:
        problems.append(f"[Przejścia] ze `{_START}` musi wychodzić dokładnie jedna krawędź, jest: {len(from_start)}.")
    sources = {source for source, _target in edges}
    without_exit = [step for step in steps if step not in sources]
    if without_exit:
        problems.append(f"[Przejścia] każdy krok musi mieć co najmniej jedno wyjście, bez wyjścia: {', '.join(without_exit)}.")
    if not any(target == _END for _source, target in edges):
        problems.append(f"[Przejścia] do `{_END}` musi prowadzić co najmniej jedna krawędź.")
    return problems


# --- Przebieg frameworka ---

def framework_flow(
    project_map: _model.ProjectMap,
    skeleton: str,
    notes: list[tuple[str, str, str]],
    ctx: _context.RunContext,
) -> tuple[str, list[str]]:
    """Pisze sekcje opisowe przebiegu frameworka i składa cały plik ze szkieletem; zwraca (tekst, problemy formy).

    Uwaga: wejście modelu - szkielet, fragmenty notatek plików o zasięgu przebieg/oba, plik
    wiedzy frameworka i błędy z tych plików; sprawdzana jest forma sekcji modelu i zgodność
    opisów etapów z etapami szkieletu.
    """
    formats_dir = ctx.config.paths.formats
    template = _formats.load_template(formats_dir, "przebieg_frameworku")
    note_template = _formats.load_template(formats_dir, "notatka")
    errors_template = _formats.load_template(formats_dir, "bledy")
    stages = _flows.life_cycle(ctx.knowledge, project_map.framework, _formats.load_template(formats_dir, "wiedza_frameworku"))
    framework = next(item for item in ctx.knowledge if item.name == project_map.framework)
    scopes = {entry.path: entry.scope for entry in project_map.files}
    errors_section = _formats.section_by_lines(errors_template, "bledy")
    errors = _aggregates.collect_errors(notes, scopes, note_template, errors_section.allowed_values.get("rodzaj", []))
    model_template = _formats.model_part(template)
    data = {
        "robot": project_map.name,
        "framework": project_map.framework,
        "szkielet": skeleton.strip(),
        "notatki": note_excerpts(notes, scopes, _RUN_SCOPES, note_template),
        "wiedza": {"nazwa": framework.name, "tekst": framework.text},
        "bledy": [_formats.fill_line(errors_section, error) for error in errors if error["zasieg"] in _RUN_SCOPES],
        "etapy": stages,
        "szablon": _formats.template_for_prompt(template),
    }
    messages = _prompts.build_messages(ctx.config.paths.prompts, ctx.config.team.dir, _AGENT, data)

    def check_stages(
        text: str,
    ) -> list[str]:
        """Sprawdza opisy etapów względem etapów szkieletu."""
        problems = check_stage_descriptions(text, model_template, stages)
        return problems

    result = _generate.generate(ctx, _AGENT, messages, model_template, "", _FRAMEWORK_FLOW, check_stages)
    text = _formats.merge_model_sections(skeleton, result.text, template)
    flow = (text, result.problems)
    return flow


# --- Przebieg transakcji ---

def transaction_flow(
    project_map: _model.ProjectMap,
    skeleton: str,
    notes: list[tuple[str, str, str]],
    ctx: _context.RunContext,
) -> tuple[str, list[str]]:
    """Pisze sekcje opisowe przebiegu transakcji (z przejściami) i składa cały plik ze szkieletem; zwraca (tekst, problemy formy).

    Uwaga: wejście modelu - szkielet, fragmenty notatek plików o zasięgu transakcja/oba, plik
    wiedzy frameworka i błędy z tych plików; prompt `prompts/flow_writer_transakcja/`, model
    i zużycie jak `flow_writer`. Graf przejść sprawdza `check_transitions`.
    """
    formats_dir = ctx.config.paths.formats
    template = _formats.load_template(formats_dir, "przebieg_transakcji")
    note_template = _formats.load_template(formats_dir, "notatka")
    errors_template = _formats.load_template(formats_dir, "bledy")
    framework = next(item for item in ctx.knowledge if item.name == project_map.framework)
    scopes = {entry.path: entry.scope for entry in project_map.files}
    errors_section = _formats.section_by_lines(errors_template, "bledy")
    errors = _aggregates.collect_errors(notes, scopes, note_template, errors_section.allowed_values.get("rodzaj", []))
    model_template = _formats.model_part(template)
    note_paths = {path: note_path for path, note_path, _text in notes}
    data = {
        "robot": project_map.name,
        "framework": project_map.framework,
        "szkielet": skeleton.strip(),
        "notatki": note_excerpts(notes, scopes, _TRANSACTION_SCOPES, note_template),
        "wiedza": {"nazwa": framework.name, "tekst": framework.text},
        "bledy": [_formats.fill_line(errors_section, error) for error in errors if error["zasieg"] in _TRANSACTION_SCOPES],
        "szablon": _formats.template_for_prompt(template),
    }
    messages = _prompts.build_messages(ctx.config.paths.prompts, ctx.config.team.dir, _TRANSACTION_PROMPT, data)

    def check_graph(
        text: str,
    ) -> list[str]:
        """Sprawdza graf przejść transakcji i odsyłacze kroków."""
        problems = check_transitions(text, model_template) + check_step_links(text, model_template, note_paths)
        return problems

    result = _generate.generate(ctx, _AGENT, messages, model_template, "", _TRANSACTION_FLOW, check_graph)
    text = _formats.merge_model_sections(skeleton, result.text, template)
    flow = (text, result.problems)
    return flow


# --- Przebieg bez frameworka ---

def plain_flow(
    project_map: _model.ProjectMap,
    skeleton: str,
    notes: list[tuple[str, str, str]],
    ctx: _context.RunContext,
) -> tuple[str, list[str]]:
    """Pisze sekcję „Przebieg” robota bez frameworka i składa cały plik ze szkieletem; zwraca (tekst, problemy formy).

    Uwaga: wejście modelu - szkielet (kolejność uruchamiania i wszystkie błędy) i fragmenty
    wszystkich notatek w kolejności uruchamiania, bez pliku wiedzy; prompt
    `prompts/flow_writer_bez_frameworku/` zabrania pojęcia transakcji. Kontrola: numery
    kroków i odsyłacze do notatek.
    """
    formats_dir = ctx.config.paths.formats
    template = _formats.load_template(formats_dir, "przebieg")
    note_template = _formats.load_template(formats_dir, "notatka")
    scopes = {entry.path: entry.scope for entry in project_map.files}
    note_paths = {path: note_path for path, note_path, _text in notes}
    order = _flows.run_order(project_map, set(note_paths))
    ordered = sorted(notes, key=lambda note: order.index(note[0]) if note[0] in order else len(order))
    model_template = _formats.model_part(template)
    data = {
        "robot": project_map.name,
        "szkielet": skeleton.strip(),
        "notatki": note_excerpts(ordered, scopes, None, note_template),
        "szablon": _formats.template_for_prompt(template),
    }
    messages = _prompts.build_messages(ctx.config.paths.prompts, ctx.config.team.dir, _PLAIN_PROMPT, data)

    def check_steps(
        text: str,
    ) -> list[str]:
        """Sprawdza numery kroków i odsyłacze do notatek."""
        problems = check_step_numbers(text, model_template) + check_step_links(text, model_template, note_paths)
        return problems

    result = _generate.generate(ctx, _AGENT, messages, model_template, "", _PLAIN_FLOW, check_steps)
    text = _formats.merge_model_sections(skeleton, result.text, template)
    flow = (text, result.problems)
    return flow


def write_flows(
    outcomes: list[_model.NoteOutcome],
    project_map: _model.ProjectMap,
    ctx: _context.RunContext,
) -> list[str]:
    """Zapisuje gotowe przebiegi w katalogu wyników; zwraca ścieżki zapisanych plików.

    Uwaga: robot z frameworkiem - `przebieg_frameworku.md` i `przebieg_transakcji.md`;
    robot bez frameworka - `przebieg.md`. Każdy przebieg osobno: błąd modelu zostawia ten
    przebieg bez pliku (szkielet w `_robocze/szkielety/`), traceback w logu, pozostałe
    powstają normalnie.
    """
    paths = []
    if project_map.framework:
        writers = ((_FRAMEWORK_FLOW, framework_flow), (_TRANSACTION_FLOW, transaction_flow))
    else:
        writers = ((_PLAIN_FLOW, plain_flow),)
    with ctx.run_log.stage(_AGENT):
        try:
            notes = _aggregates.read_notes(outcomes, ctx.output_dir)
        except Exception as error:
            ctx.run_log.error(_AGENT, error)
            ctx.run_log.write(_AGENT, f"BRAK PRZEBIEGÓW - {type(error).__name__}: {error}")
            return paths
        for name, writer in writers:
            skeleton_path = os.path.join(ctx.output_dir, *f"{_flows.SKELETON_DIR}/{name}".split("/"))
            try:
                text, problems = writer(project_map, _files.read_text_safe(skeleton_path), notes, ctx)
                paths.append(_output.write_text(ctx.output_dir, name, text))
                ctx.run_log.write(_AGENT, f"{name}: zapisany, problemy formy: {len(problems)}")
            except Exception as error:
                ctx.run_log.error(_AGENT, error)
                ctx.run_log.write(_AGENT, f"{name}: BRAK PRZEBIEGU - {type(error).__name__}: {error}")
    return paths


def flow_writer_node(
    state: _state.RunState,
    runtime: Runtime[_context.RunContext],
) -> dict:
    """Węzeł `flow_writer`: opisy przebiegów do szkieletów, gotowe pliki w katalogu wyników."""
    write_flows(list(state.get("notes", {}).values()), state["project_map"], runtime.context)
    update = {}
    return update
