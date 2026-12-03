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
_FRAMEWORK_FLOW = "przebieg_frameworku.md"
_RUN_SCOPES = ("przebieg", "oba")
_EXCERPT_KEYS = ("cel", "czynnosci", "bledy", "systemy")


# --- Dane do promptu ---

def note_excerpts(
    notes: list[tuple[str, str, str]],
    scopes: dict[str, str],
    wanted_scopes: tuple[str, ...],
    note_template: _model.Template,
) -> list[dict[str, str]]:
    """Zwraca fragmenty notatek plików o podanych zasięgach: sekcje celu, czynności, błędów i systemów (po kluczach szablonu).

    Po co: autor przebiegu dostaje to, co opisuje działanie pliku, bez terminów, ustawień
    i uwag utrzymaniowych - mniej tokenów przy tej samej treści przebiegu.
    """
    excerpts = []
    for path, note_path, text in notes:
        scope = scopes.get(path, "brak")
        if scope not in wanted_scopes:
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


def write_flows(
    outcomes: list[_model.NoteOutcome],
    project_map: _model.ProjectMap,
    ctx: _context.RunContext,
) -> list[str]:
    """Zapisuje gotowe przebiegi w katalogu wyników (na razie przebieg frameworka); zwraca ścieżki zapisanych plików.

    Uwaga: robot bez frameworka - bez wywołania modelu (przebieg bez frameworka: krok 48).
    Błąd modelu zostawia przebieg bez pliku (szkielet w `_robocze/szkielety/`), traceback w logu.
    """
    paths = []
    if not project_map.framework:
        return paths
    with ctx.run_log.stage(_AGENT):
        skeleton_path = os.path.join(ctx.output_dir, *f"{_flows.SKELETON_DIR}/{_FRAMEWORK_FLOW}".split("/"))
        try:
            notes = _aggregates.read_notes(outcomes, ctx.output_dir)
            text, problems = framework_flow(project_map, _files.read_text_safe(skeleton_path), notes, ctx)
            paths.append(_output.write_text(ctx.output_dir, _FRAMEWORK_FLOW, text))
            ctx.run_log.write(_AGENT, f"{_FRAMEWORK_FLOW}: zapisany, problemy formy: {len(problems)}")
        except Exception as error:
            ctx.run_log.error(_AGENT, error)
            ctx.run_log.write(_AGENT, f"{_FRAMEWORK_FLOW}: BRAK PRZEBIEGU - {type(error).__name__}: {error}")
    return paths


def flow_writer_node(
    state: _state.RunState,
    runtime: Runtime[_context.RunContext],
) -> dict:
    """Węzeł `flow_writer`: opisy przebiegów do szkieletów, gotowe pliki w katalogu wyników."""
    write_flows(list(state.get("notes", {}).values()), state["project_map"], runtime.context)
    update = {}
    return update
