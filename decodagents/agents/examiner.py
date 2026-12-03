"""Egzaminator: pytania kontrolne z kodu jednego pliku (krok 50, W6).

Istnieje, bo pytania z mapy (`questions.py`) sprawdzają tylko miejsca znane skanerowi;
egzaminator czyta kod pliku i pyta o to, co z kodu wynika (reguły, dane, błędy, wartości),
bez zaglądania do notatki - luki w notatkach wychodzą wtedy na jaw. Kod sprawdza formę
i to, że każde miejsce odpowiedzi wskazuje linię badanego pliku.
Warstwa: agenci, wołany przez węzeł `examiner` grafu (`Send`, jeden na plik z notatką).
"""

import os

from langgraph.runtime import Runtime

import decodagents.agents.analyst as _analyst
import decodagents.context as _context
import decodagents.files as _files
import decodagents.formats as _formats
import decodagents.generate as _generate
import decodagents.model as _model
import decodagents.prompts as _prompts
import decodagents.state as _state


_AGENT = "examiner"


# --- Kontrola ---

def check_questions(
    text: str,
    template: _model.Template,
    path: str,
    line_count: int,
    per_file: int,
) -> list[str]:
    """Sprawdza pytania egzaminatora: od 1 do `per_file` pytań, każde miejsce odpowiedzi to linia badanego pliku.

    Po co: człowiek porównuje odpowiedź modelu z kodem we wskazanym miejscu - zły plik
    albo linia spoza pliku robią z pytania pytanie bez sprawdzalnej odpowiedzi.
    """
    entries = [entry for entry in _formats.extract_entries(text, template) if entry.kind.startswith("pytania_")]
    problems = []
    if not 1 <= len(entries) <= per_file:
        problems.append(f"[Pytania] potrzeba od 1 do {per_file} pytań w sumie we wszystkich grupach, jest: {len(entries)}.")
    for entry in entries:
        for place in entry.lists.get("gdzie", []):
            if place["plik"] != path:
                problems.append(f"[{entry.section}] pytanie {entry.fields['nr']}: miejsce `{place['plik']}`:{place['linia']} - wskazuj tylko plik `{path}`.")
            elif not 1 <= int(place["linia"]) <= line_count:
                problems.append(f"[{entry.section}] pytanie {entry.fields['nr']}: linia {place['linia']} poza plikiem (plik ma {line_count} linii).")
        if not entry.lists.get("gdzie"):
            problems.append(f"[{entry.section}] pytanie {entry.fields['nr']}: brak miejsca odpowiedzi w kodzie.")
    return problems


# --- Pytania ---

def examine_file(
    project_map: _model.ProjectMap,
    entry: _model.FileEntry,
    ctx: _context.RunContext,
) -> str:
    """Zwraca pytania egzaminatora do jednego pliku jako sekcje szablonu `pytania_kontrolne` (tekst odpowiedzi modelu).

    Uwaga: wejście - kod pliku z numerami linii (sekrety zamaskowane), rola, zasięg i dopasowane
    pliki wiedzy; bez notatki (pytania z kodu, nie z notatek). Cały plik w jednym wywołaniu.
    """
    template = _formats.model_part(_formats.load_template(ctx.config.paths.formats, "pytania_kontrolne"))
    raw = _files.read_text_safe(os.path.join(project_map.root, *entry.path.split("/")))
    line_count = len(raw.splitlines())
    per_file = ctx.config.questions.per_file
    data = {
        "robot": project_map.name,
        "plik": entry.path,
        "rola": entry.role,
        "zasieg": entry.scope,
        "wiedza": ", ".join(match.name for match in entry.knowledge) or "brak",
        "kod": _analyst.code_for_model(project_map, entry, ctx.config.scan.secret_values),
        "liczba_pytan": per_file,
        "szablon": _formats.template_for_prompt(template),
    }
    messages = _prompts.build_messages(ctx.config.paths.prompts, ctx.config.team.dir, _AGENT, data)

    def check(
        text: str,
    ) -> list[str]:
        """Sprawdza liczbę pytań i miejsca odpowiedzi."""
        problems = check_questions(text, template, entry.path, line_count, per_file)
        return problems

    result = _generate.generate(ctx, _AGENT, messages, template, "", entry.path, check)
    return result.text


def examiner_node(
    task: _state.ExaminerTask,
    runtime: Runtime[_context.RunContext],
) -> dict:
    """Węzeł `examiner`: pytania do jednego pliku; błąd modelu daje pusty tekst i wpis w logu (plik bez pytań egzaminatora)."""
    ctx = runtime.context
    entry = task["entry"]
    try:
        text = examine_file(task["project_map"], entry, ctx)
    except Exception as error:
        ctx.run_log.error(_AGENT, error)
        ctx.run_log.write(_AGENT, f"{entry.path}: BRAK PYTAŃ - {type(error).__name__}: {error}")
        text = ""
    update = {"questions": {entry.path: text}}
    return update
