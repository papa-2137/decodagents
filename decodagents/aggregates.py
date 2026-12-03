"""Agregaty: pliki przekrojowe składane kodem z wpisów wszystkich notatek (bez modelu).

Istnieje, bo najczęstsze pytania przekrojowe (skąd są dane, gdzie robot się wywraca, co
nim steruje) wymagają przeczytania wszystkich notatek - kod robi to raz, tanio i zawsze
tak samo. Wpisy czyta `formats.extract_entries` po kluczach `linie` szablonu notatki,
a linie wyniku składa `formats.fill_line` ze wzorów szablonu agregatu (reguła 8 w `AGENTS.md`).
Warstwa: rdzeń, wołany przez węzeł `aggregates` grafu.
"""

import datetime
import os

from langgraph.runtime import Runtime

import decodagents.context as _context
import decodagents.files as _files
import decodagents.formats as _formats
import decodagents.model as _model
import decodagents.output as _output
import decodagents.state as _state


_STAGE = "aggregates"


# --- Wspólne ---

def _resource_key(
    name: str,
) -> str:
    """Zwraca klucz zasobu do łączenia nazw: małe litery, ukośniki `/`, bez odwrotnych apostrofów, nawiasów ostrych i spacji na brzegach.

    Uwaga: tylko proste ujednolicenie (krok 41) - różne opisy tego samego zasobu zostają osobno;
    jednolite nazwy ścieżek zapewnia zasada w prompcie analityka.
    """
    key = name.replace("`", "").replace("<", "").replace(">", "").replace("\\", "/").strip().lower()
    return key


def read_notes(
    outcomes: list[_model.NoteOutcome],
    output_dir: str,
) -> list[tuple[str, str, str]]:
    """Zwraca notatki z dysku jako (plik robota, ścieżka notatki względem wyników, tekst), posortowane po pliku; pomija pliki bez notatki."""
    notes = []
    for outcome in sorted(outcomes, key=lambda item: item.path):
        if outcome.note:
            text = _files.read_text_safe(os.path.join(output_dir, *outcome.note.split("/")))
            notes.append((outcome.path, outcome.note, text))
    return notes


# --- Dane ---

def data_markdown(
    notes: list[tuple[str, str, str]],
    note_template: _model.Template,
    data_template: _model.Template,
    generated: str,
) -> tuple[str, int, int]:
    """Składa `dane.md` z linii Czyta/Zapisuje czynności wszystkich notatek; zwraca (tekst, liczba zasobów, liczba łańcuchów).

    Po co: pochodzenie danych i przekazywanie ich między plikami robota w jednym miejscu.

    Uwaga: zasób to jeden wiersz niezależnie od pliku, który go dotyka (klucz z `_resource_key`);
    rodzaj i nazwa - z pierwszego wystąpienia. Łańcuch to zasób, który jeden plik zapisuje,
    a inny czyta (także gdy oba robią z nim jedno i drugie). Odsyłacz: plik robota z linią czynności i ścieżka notatki.
    """
    resources = {}
    for path, note_path, text in notes:
        for entry in _formats.extract_entries(text, note_template):
            if entry.kind != "czynnosci":
                continue
            for direction in ("zapisuje", "czyta"):
                for item in entry.lists.get(direction, []):
                    key = _resource_key(item["nazwa"])
                    resource = resources.setdefault(key, {"zasob": item["nazwa"], "rodzaj": item["rodzaj"], "zapisuje": [], "czyta": []})
                    reference = {"plik": path, "linia": entry.fields.get("linia", "1"), "notatka": note_path}
                    if reference not in resource[direction]:
                        resource[direction].append(reference)
    section = _formats.section_by_lines(data_template, "zasoby")
    lines = []
    chains = 0
    for key in sorted(resources):
        resource = resources[key]
        lines.append(_formats.fill_line(section, resource))
        lines.append(_formats.fill_line(section, resource, 0, sub=True))
        lines.append(_formats.fill_line(section, resource, 1, sub=True))
        writers = {reference["plik"] for reference in resource["zapisuje"]}
        readers = {reference["plik"] for reference in resource["czyta"]}
        chains += 1 if any(writer != reader for writer in writers for reader in readers) else 0
    text = _formats.render_document(data_template, {"data": generated}, {"zasoby": lines})
    result = (text, len(resources), chains)
    return result


# --- Węzeł ---

def write_aggregates(
    outcomes: list[_model.NoteOutcome],
    ctx: _context.RunContext,
) -> None:
    """Zapisuje agregaty w katalogu wyników i linię podsumowania w logu.

    Po co: jedno miejsce, które z notatek składa pliki przekrojowe; kolejne agregaty (krok 42) dochodzą tutaj.
    """
    with ctx.run_log.stage(_STAGE):
        notes = read_notes(outcomes, ctx.output_dir)
        note_template = _formats.load_template(ctx.config.paths.formats, "notatka")
        generated = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        text, resources, chains = data_markdown(notes, note_template, _formats.load_template(ctx.config.paths.formats, "dane"), generated)
        path = _output.write_text(ctx.output_dir, "dane.md", text)
        ctx.run_log.write(_STAGE, f"dane.md: zasobów {resources}, łańcuchów między plikami {chains}, z notatek: {len(notes)} - {path}")


def aggregates_node(
    state: _state.RunState,
    runtime: Runtime[_context.RunContext],
) -> dict:
    """Węzeł `aggregates`: pliki przekrojowe z notatek w stanie (po analizie i recenzji albo po wczytaniu notatek)."""
    write_aggregates(list(state.get("notes", {}).values()), runtime.context)
    update = {}
    return update
