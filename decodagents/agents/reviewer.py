"""Recenzent kompletności: braki i błędy merytoryczne notatki względem kodu (W8, U5).

Istnieje, bo analityk pisze notatkę za jednym razem i potrafi pominąć gałąź, wyjątek albo
ustawienie, a przyszły model nie ma kodu, żeby to nadrobić. Recenzent widzi ten sam kod
i tę samą wiedzę co analityk oraz gotową notatkę - także całego pliku opisanego po kawałkach;
jego uwagi trafiają do poprawki (węzeł `fixer`: analityk, a dla pliku po kawałkach redaktor).
Etap recenzji jest osobnym etapem grafu (decyzja z kroku 37).
Warstwa: agenci.
"""

import dataclasses
import os

from langgraph.runtime import Runtime

import decodagents.agents.analyst as _analyst
import decodagents.context as _context
import decodagents.files as _files
import decodagents.formats as _formats
import decodagents.generate as _generate
import decodagents.model as _model
import decodagents.output as _output
import decodagents.prompts as _prompts
import decodagents.state as _state


_AGENT = "reviewer"


# --- Recenzja ---

def read_remarks(
    text: str,
    template: _model.Template,
) -> list[str]:
    """Zwraca uwagi recenzji jako teksty `[sekcja] opis` (wpisy według wzoru szablonu `recenzja`); `Brak.` - pusta lista."""
    remarks = [f"[{entry.fields['sekcja']}] {entry.fields['opis']}" for entry in _formats.extract_entries(text, template)]
    return remarks


def review_note(
    project_map: _model.ProjectMap,
    entry: _model.FileEntry,
    project_plan: _model.Plan | None,
    note_text: str,
    review_number: int,
    ctx: _context.RunContext,
) -> tuple[str, list[str]]:
    """Recenzuje notatkę pliku: kod i wiedza jak u analityka + notatka → recenzja przez `generate`; zwraca (tekst recenzji, uwagi).

    Po co: lista konkretnych braków i błędów, którą analityk może poprawić.

    Uwaga: tekst recenzji ma nagłówek z kodu (`Runda: N`). Recenzent dostaje ten sam kontekst
    projektu co analityk (punkty wejścia z powodem, sąsiedzi, plan) - inaczej fakty z mapy
    uznaje za zmyślone (wniosek z przebiegu robota 03 w kroku 37).
    """
    template = _formats.load_template(ctx.config.paths.formats, "recenzja")
    note_template = _formats.load_template(ctx.config.paths.formats, "notatka")
    code = _analyst.code_for_model(project_map, entry, ctx.config.scan.secret_values)
    data = _analyst.prompt_data(project_map, entry, project_plan, ctx, note_template, code, None)
    data["notatka"] = note_text.strip()
    data["szablon"] = _formats.template_for_prompt(template)
    messages = _prompts.build_messages(ctx.config.paths.prompts, ctx.config.team.dir, _AGENT, data)
    result = _generate.generate(ctx, _AGENT, messages, template, "", f"{entry.path} (recenzja {review_number})")
    text = _formats.render_head(template, {"plik": entry.path, "runda": review_number}) + "\n\n" + result.text.strip() + "\n"
    review = (text, read_remarks(text, template))
    return review


def review_and_save(
    project_map: _model.ProjectMap,
    entry: _model.FileEntry,
    project_plan: _model.Plan | None,
    outcome: _model.NoteOutcome,
    ctx: _context.RunContext,
) -> _model.NoteOutcome:
    """Recenzuje obecną notatkę pliku, zapisuje recenzję w `_robocze/recenzje/<plik>.runda<N>.md` i zwraca nowy wynik pliku.

    Uwaga: błąd recenzji (np. modelu) jest w logu, a notatka zostaje bez uwag - przebieg idzie dalej.
    """
    number = outcome.reviews + 1
    try:
        note_text = _files.read_text_safe(os.path.join(ctx.output_dir, *outcome.note.split("/")))
        text, remarks = review_note(project_map, entry, project_plan, note_text, number, ctx)
        _output.write_text(ctx.output_dir, f"_robocze/recenzje/{entry.path}.runda{number}.md", text)
        ctx.run_log.write(_AGENT, f"{entry.path}: recenzja {number} - uwag: {len(remarks)}")
    except Exception as error:
        ctx.run_log.error(_AGENT, error)
        remarks = []
        ctx.run_log.write(_AGENT, f"{entry.path}: recenzja {number} nieudana - notatka bez uwag")
    updated = dataclasses.replace(outcome, reviews=number, remarks=remarks, reviewed=True)
    return updated


def reviewer_node(
    task: _state.ReviewTask,
    runtime: Runtime[_context.RunContext],
) -> dict:
    """Węzeł `reviewer`: recenzja notatki jednego pliku (zadanie z `Send`)."""
    outcome = review_and_save(task["project_map"], task["entry"], task["plan"], task["outcome"], runtime.context)
    update = {"notes": {outcome.path: outcome}}
    return update
