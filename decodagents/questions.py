"""`pytania_kontrolne.md` - pytania do sprawdzenia, czy wiedza w notatkach wystarcza (W6, krok 50).

Istnieje, bo człowiek ocenia notatki, zadając przyszłemu modelowi pytania, na które
odpowiedź jest w kodzie. Pytania powstają z kodu, nie z notatek: część składa kod z mapy
(punkty wejścia, punkty frameworka, dopasowania systemów, pliki konfiguracyjne), część
dopisuje egzaminator (`agents/examiner.py`). Ten moduł scala obie części: grupy z szablonu,
w każdej grupie najpierw pytania z mapy, numeracja od 1, źródło przy każdym pytaniu.
Warstwa: rdzeń, wołany przez węzeł `questions` grafu (po egzaminatorach, przed `index`).
"""

import datetime

from langgraph.runtime import Runtime

import decodagents.context as _context
import decodagents.formats as _formats
import decodagents.model as _model
import decodagents.output as _output
import decodagents.state as _state


_STAGE = "questions"
_QUESTIONS_FILE = "pytania_kontrolne.md"
_FROM_CODE = "kod"
_FROM_EXAMINER = "egzaminator"
_SYSTEM_KIND = "system"
_MAX_SYSTEM_LINES = 3
_RUN = "pytania_przebieg"
_TRANSACTION = "pytania_transakcja"
_SETTINGS = "pytania_ustawienia"
_SYSTEMS = "pytania_systemy"
_TRANSACTION_SCOPE = "transakcja"


# --- Pytania z mapy ---

def code_questions(
    project_map: _model.ProjectMap,
    knowledge: list[_model.KnowledgeFile],
) -> dict[str, list[dict]]:
    """Zwraca pytania z mapy pogrupowane po kluczach sekcji szablonu: pytanie, miejsca w kodzie (plik, linia), źródło `kod`.

    Po co: każdy punkt wejścia, punkt frameworka, dopasowanie systemu i plik konfiguracyjny
    to miejsce, o które przyszły model musi umieć zapytać notatki - pytanie bez wywołania modelu.

    Uwaga: pomija pliki frameworka; dopasowanie systemu daje najwyżej trzy linie w „Gdzie”.
    """
    kinds = {item.name: item for item in knowledge}
    groups = {}

    def add(
        key: str,
        question: str,
        places: list[tuple[str, int]],
    ) -> None:
        """Dopisuje pytanie do grupy."""
        groups.setdefault(key, []).append({
            "pytanie": question,
            "gdzie": [{"plik": path, "linia": line} for path, line in places],
            "zrodlo": _FROM_CODE,
        })

    for point in project_map.entrypoints:
        add(_RUN, f"Jak robot uruchamia się z `{point.path}` ({point.reason}) i co dzieje się od tego miejsca?", [(point.path, point.line)])
    for hook in project_map.hooks:
        key = _TRANSACTION if hook.scope == _TRANSACTION_SCOPE else _RUN
        add(key, f"Co robi robot w punkcie frameworka `{hook.point}` (`{hook.unit}` w `{hook.path}`)?", [(hook.path, hook.line)])
    for entry in project_map.files:
        if entry.is_framework:
            continue
        for match in entry.knowledge:
            item = kinds.get(match.name)
            if item is None or item.kind != _SYSTEM_KIND or not match.lines:
                continue
            places = [(entry.path, line) for line in match.lines[:_MAX_SYSTEM_LINES]]
            add(_SYSTEMS, f"Jak `{entry.path}` korzysta z systemu {item.title}?", places)
        if entry.role == "config":
            add(_SETTINGS, f"Jakie ustawienia są w `{entry.path}` i do czego robot ich używa?", [(entry.path, 1)])
    return groups


# --- Pytania egzaminatora ---

def examiner_questions(
    texts: dict[str, str],
    template: _model.Template,
) -> dict[str, list[dict]]:
    """Zwraca pytania z odpowiedzi egzaminatorów pogrupowane po kluczach sekcji, w kolejności plików; źródło zawsze `egzaminator`.

    Uwaga: pusta odpowiedź (błąd egzaminatora) nie daje pytań.
    """
    groups = {}
    for path in sorted(texts):
        for entry in _formats.extract_entries(texts[path], template):
            if entry.kind not in {section.lines for section in template.sections}:
                continue
            groups.setdefault(entry.kind, []).append({
                "pytanie": entry.fields["pytanie"],
                "gdzie": entry.lists.get("gdzie", []),
                "zrodlo": _FROM_EXAMINER,
            })
    return groups


# --- Plik ---

def questions_markdown(
    robot: str,
    from_code: dict[str, list[dict]],
    from_examiner: dict[str, list[dict]],
    template: _model.Template,
    generated: str,
) -> tuple[str, int, int]:
    """Składa `pytania_kontrolne.md`: w każdej grupie pytania z mapy, potem egzaminatora, numeracja od 1; zwraca (tekst, z mapy, od egzaminatora)."""
    bodies = {}
    for section in template.sections:
        lines = []
        items = from_code.get(section.lines, []) + from_examiner.get(section.lines, [])
        for number, item in enumerate(items, start=1):
            lines.append(_formats.fill_line(section, {"nr": number, "pytanie": item["pytanie"]}))
            lines.append(_formats.fill_line(section, {"gdzie": item["gdzie"]}, 0, True))
            lines.append(_formats.fill_line(section, {"zrodlo": item["zrodlo"]}, 1, True))
        bodies[section.lines] = lines
    text = _formats.render_document(template, {"robot": robot, "data": generated}, bodies)
    counts = (text, sum(len(items) for items in from_code.values()), sum(len(items) for items in from_examiner.values()))
    return counts


def write_questions(
    project_map: _model.ProjectMap,
    examiner_texts: dict[str, str],
    ctx: _context.RunContext,
) -> str:
    """Zapisuje `pytania_kontrolne.md` w katalogu wyników i linię w logu; zwraca ścieżkę pliku."""
    with ctx.run_log.stage(_STAGE):
        template = _formats.load_template(ctx.config.paths.formats, "pytania_kontrolne")
        generated = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        text, from_code, from_examiner = questions_markdown(
            project_map.name,
            code_questions(project_map, ctx.knowledge),
            examiner_questions(examiner_texts, _formats.model_part(template)),
            template,
            generated,
        )
        path = _output.write_text(ctx.output_dir, _QUESTIONS_FILE, text)
        answered = len([text for text in examiner_texts.values() if text])
        ctx.run_log.write(
            _STAGE,
            f"{_QUESTIONS_FILE}: pytań z mapy {from_code}, od egzaminatora {from_examiner} (plików {answered}/{len(examiner_texts)}) - {path}",
        )
    return path


def questions_node(
    state: _state.RunState,
    runtime: Runtime[_context.RunContext],
) -> dict:
    """Węzeł `questions`: `pytania_kontrolne.md` z mapy i odpowiedzi egzaminatorów w stanie."""
    write_questions(state["project_map"], state.get("questions", {}), runtime.context)
    update = {}
    return update
