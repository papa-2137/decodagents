"""Szkielety przebiegów: część opisu przebiegu, którą zna kod (U12, W4).

Istnieje, bo etapy frameworka, podpięty kod, zasięgi plików, błędy i przejścia między
etapami frameworka wynikają z mapy, notatek i pliku wiedzy frameworka - kod składa je zawsze poprawnie
i powtarzalnie, a model (kroki 46-47) dopisuje tylko opisy w sekcjach bez `pisze: kod`.
Robot z frameworkiem dostaje szkielety `przebieg_frameworku.md` i `przebieg_transakcji.md`,
robot bez frameworka - `przebieg.md`. Szkielety leżą w `_robocze/szkielety/`, bo sekcje
modelu są w nich jeszcze puste.
Warstwa: rdzeń, wołany przez węzeł `flows` grafu (po agregatach).
"""

import datetime

from langgraph.runtime import Runtime

import decodagents.aggregates as _aggregates
import decodagents.context as _context
import decodagents.formats as _formats
import decodagents.index as _index
import decodagents.model as _model
import decodagents.output as _output
import decodagents.state as _state


_STAGE = "flows"
SKELETON_DIR = "_robocze/szkielety"
_NO_VALUE = "brak"
_TRANSACTION_SCOPES = ("transakcja", "oba")


# --- Wspólne ---

def _note_paths(
    notes: list[tuple[str, str, str]],
) -> dict[str, str]:
    """Zwraca plik robota → ścieżka jego notatki."""
    paths = {path: note_path for path, note_path, _text in notes}
    return paths


def _systems(
    files: list[str],
    notes: list[tuple[str, str, str]],
    note_template: _model.Template,
) -> list[str]:
    """Zwraca nazwy systemów z notatek podanych plików, bez powtórzeń, w kolejności plików."""
    systems = []
    for path, _note_path, text in notes:
        if path not in files:
            continue
        for entry in _formats.extract_entries(text, note_template):
            if entry.kind == "systemy" and entry.fields["system"] not in systems:
                systems.append(entry.fields["system"])
    return systems


def life_cycle(
    knowledge: list[_model.KnowledgeFile],
    framework: str,
    framework_template: _model.Template,
) -> list[dict[str, str]]:
    """Zwraca etapy cyklu życia frameworka z jego pliku wiedzy (pola `nr`, `etap`, `punkt`); bez frameworka - pusta lista."""
    stages = []
    for item in knowledge:
        if item.name == framework:
            stages = [dict(entry.fields) for entry in _formats.extract_entries(item.text, framework_template) if entry.kind == "cykl_zycia"]
    return stages


# --- Przebieg frameworka ---

def framework_transitions(
    stages: list[dict[str, str]],
    point_scopes: dict[str, str],
) -> list[dict[str, str]]:
    """Zwraca graf przebiegu frameworka jako listę krawędzi (pola `z`, `do`, `rodzaj`, `warunek`) - dane do późniejszego diagramu.

    Po co: przebieg jednego uruchomienia jako graf zawsze zgodny z plikiem wiedzy frameworka;
    rysuje go inne narzędzie (decyzja użytkownika w kroku 45 - bez diagramów w wynikach).

    Uwaga: `start` prowadzi do pierwszego etapu, ostatni etap do `koniec`. Etapy o zakresie
    `błąd` są poza główną ścieżką - wchodzi się do nich z etapów transakcji przy wyjątku i wraca
    z nich (ponowienie albo następna transakcja); etap transakcji ma pętlę „następna transakcja”,
    a do kolejnego etapu przechodzi po ostatniej transakcji.
    """
    main = [stage for stage in stages if point_scopes.get(stage["punkt"]) != "błąd"]
    errors = [stage for stage in stages if point_scopes.get(stage["punkt"]) == "błąd"]
    if not main:
        return []
    transitions = [{"z": "start", "do": main[0]["nr"], "rodzaj": "zwykłe", "warunek": "uruchomienie robota"}]
    for current, following in zip(main, main[1:]):
        in_transaction = point_scopes.get(current["punkt"]) == "transakcja"
        condition = "po ostatniej transakcji" if in_transaction else "kolejny etap"
        transitions.append({"z": current["nr"], "do": following["nr"], "rodzaj": "zwykłe", "warunek": condition})
    for stage in main:
        if point_scopes.get(stage["punkt"]) == "transakcja":
            transitions.append({"z": stage["nr"], "do": stage["nr"], "rodzaj": "pętla", "warunek": "następna transakcja"})
            for error in errors:
                transitions.append({"z": stage["nr"], "do": error["nr"], "rodzaj": "wyjątek", "warunek": "wyjątek w transakcji"})
                transitions.append({"z": error["nr"], "do": stage["nr"], "rodzaj": "ponowienie", "warunek": "ponowienie albo następna transakcja"})
    transitions.append({"z": main[-1]["nr"], "do": "koniec", "rodzaj": "zwykłe", "warunek": "koniec uruchomienia"})
    return transitions


def framework_flow_markdown(
    project_map: _model.ProjectMap,
    stages: list[dict[str, str]],
    point_scopes: dict[str, str],
    notes: list[tuple[str, str, str]],
    note_template: _model.Template,
    flow_template: _model.Template,
    generated: str,
) -> str:
    """Składa szkielet `przebieg_frameworku.md`: etapy z kodem robota i systemami oraz przejścia między etapami; sekcje modelu puste.

    Uwaga: kod etapu to punkty frameworka mapy o nazwie punktu etapu (plik:linia z odsyłaczem
    do notatki); systemy etapu - z notatek plików, których używa metoda punktu (`Hook.uses`).
    """
    note_paths = _note_paths(notes)
    section = _formats.section_by_lines(flow_template, "etapy")
    lines = []
    for stage in stages:
        hooks = [hook for hook in project_map.hooks if hook.point == stage["punkt"]]
        code = [{"plik": hook.path, "linia": hook.line, "notatka": note_paths.get(hook.path, f"notatki/{hook.path}.md")} for hook in hooks]
        used = [path for hook in hooks for path in hook.uses]
        systems = _systems(used, notes, note_template)
        lines.append(_formats.fill_line(section, stage))
        lines.append(_formats.fill_line(section, {"kod": code}, 0, sub=True))
        lines.append(_formats.fill_line(section, {"systemy": ", ".join(systems) or _NO_VALUE}, 1, sub=True))
    transitions_section = _formats.section_by_lines(flow_template, "przejscia")
    transitions = [_formats.fill_line(transitions_section, item) for item in framework_transitions(stages, point_scopes)]
    bodies = {"etapy": lines, "przejscia": transitions}
    head = {"robot": project_map.name, "framework": project_map.framework, "data": generated}
    text = _formats.render_document(flow_template, head, bodies)
    return text


# --- Przebieg transakcji ---

def transaction_flow_markdown(
    project_map: _model.ProjectMap,
    notes: list[tuple[str, str, str]],
    errors: list[dict[str, str]],
    transaction_template: _model.Template,
    generated: str,
) -> str:
    """Składa szkielet `przebieg_transakcji.md`: pliki w zasięgu transakcji i ich błędy; sekcje modelu puste.

    Uwaga: `errors` to błędy z `aggregates.collect_errors`; do szkieletu trafiają te z plików
    o zasięgu transakcja albo oba.
    """
    note_paths = _note_paths(notes)
    files_section = _formats.section_by_lines(transaction_template, "pliki_transakcji")
    errors_section = _formats.section_by_lines(transaction_template, "bledy_transakcji")
    files = [entry for entry in project_map.files if entry.scope in _TRANSACTION_SCOPES and entry.path in note_paths]
    bodies = {
        "pliki_transakcji": [
            _formats.fill_line(files_section, {"plik": entry.path, "notatka": note_paths[entry.path], "zasieg": entry.scope}) for entry in files
        ],
        "bledy_transakcji": [_formats.fill_line(errors_section, error) for error in errors if error["zasieg"] in _TRANSACTION_SCOPES],
    }
    head = {"robot": project_map.name, "framework": project_map.framework, "data": generated}
    text = _formats.render_document(transaction_template, head, bodies)
    return text


# --- Przebieg bez frameworka ---

def run_order(
    project_map: _model.ProjectMap,
    with_notes: set[str],
) -> list[str]:
    """Zwraca pliki z notatką w kolejności uruchamiania: skrypty uruchamiające (rola launch), punkty wejścia, kolejność czytania z mapy - bez powtórzeń.

    Po co: ta sama kolejność w szkielecie `przebieg.md` i w materiałach dla autora przebiegu.
    """
    launch = sorted(entry.path for entry in project_map.files if entry.role == "launch")
    order = []
    for path in launch + [point.path for point in project_map.entrypoints] + project_map.reading_order:
        if path in with_notes and path not in order:
            order.append(path)
    return order


def plain_flow_markdown(
    project_map: _model.ProjectMap,
    notes: list[tuple[str, str, str]],
    errors: list[dict[str, str]],
    note_template: _model.Template,
    flow_template: _model.Template,
    generated: str,
) -> str:
    """Składa szkielet `przebieg.md` robota bez frameworka: kolejność uruchamiania i wszystkie błędy; kroki pisze model.

    Uwaga: kolejność to skrypty uruchamiające (rola launch), potem pliki punktów wejścia,
    potem kolejność czytania z mapy - tylko pliki z notatką, bez powtórzeń. Opis pliku:
    powód punktu wejścia (jeśli jest) i pierwsze zdanie „Celu” notatki.
    """
    note_paths = _note_paths(notes)
    texts = {path: text for path, _note_path, text in notes}
    reasons = {}
    for point in project_map.entrypoints:
        reasons.setdefault(point.path, point.reason)
    order = run_order(project_map, set(note_paths))
    run_section = _formats.section_by_lines(flow_template, "uruchamianie")
    errors_section = _formats.section_by_lines(flow_template, "bledy")
    run_lines = []
    for number, path in enumerate(order, start=1):
        goal = _index.first_sentence(_formats.section_text(texts[path], note_template, "cel")) or _NO_VALUE
        description = f"punkt wejścia ({reasons[path]}): {goal}" if path in reasons else goal
        run_lines.append(_formats.fill_line(run_section, {"nr": number, "plik": path, "notatka": note_paths[path], "opis": description}))
    bodies = {"uruchamianie": run_lines, "bledy": [_formats.fill_line(errors_section, error) for error in errors]}
    text = _formats.render_document(flow_template, {"robot": project_map.name, "data": generated}, bodies)
    return text


# --- Węzeł ---

def write_flow_skeletons(
    outcomes: list[_model.NoteOutcome],
    project_map: _model.ProjectMap,
    ctx: _context.RunContext,
) -> list[str]:
    """Zapisuje szkielety przebiegów w `_robocze/szkielety/` i linię w logu; zwraca ścieżki zapisanych plików.

    Po co: kroki 46-47 dostają gotową część przebiegu i dopisują tylko opisy.
    """
    with ctx.run_log.stage(_STAGE):
        formats_dir = ctx.config.paths.formats
        notes = _aggregates.read_notes(outcomes, ctx.output_dir)
        note_template = _formats.load_template(formats_dir, "notatka")
        generated = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        scopes = {entry.path: entry.scope for entry in project_map.files}
        order = _formats.section_by_lines(_formats.load_template(formats_dir, "bledy"), "bledy").allowed_values.get("rodzaj", [])
        errors = _aggregates.collect_errors(notes, scopes, note_template, order)
        documents = {}
        if project_map.framework:
            stages = life_cycle(ctx.knowledge, project_map.framework, _formats.load_template(formats_dir, "wiedza_frameworku"))
            framework = next(item for item in ctx.knowledge if item.name == project_map.framework)
            point_scopes = {point.name: point.scope for point in framework.extension_points}
            documents["przebieg_frameworku.md"] = framework_flow_markdown(
                project_map,
                stages,
                point_scopes,
                notes,
                note_template,
                _formats.load_template(formats_dir, "przebieg_frameworku"),
                generated,
            )
            documents["przebieg_transakcji.md"] = transaction_flow_markdown(
                project_map,
                notes,
                errors,
                _formats.load_template(formats_dir, "przebieg_transakcji"),
                generated,
            )
        else:
            documents["przebieg.md"] = plain_flow_markdown(
                project_map,
                notes,
                errors,
                note_template,
                _formats.load_template(formats_dir, "przebieg"),
                generated,
            )
        paths = [_output.write_text(ctx.output_dir, f"{SKELETON_DIR}/{name}", text) for name, text in documents.items()]
        ctx.run_log.write(_STAGE, f"szkielety przebiegów: {', '.join(documents)} - {SKELETON_DIR}")
    return paths


def flows_node(
    state: _state.RunState,
    runtime: Runtime[_context.RunContext],
) -> dict:
    """Węzeł `flows`: szkielety przebiegów z mapy, notatek i pliku wiedzy frameworka."""
    write_flow_skeletons(list(state.get("notes", {}).values()), state["project_map"], runtime.context)
    update = {}
    return update
