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


# --- Błędy ---

def collect_errors(
    notes: list[tuple[str, str, str]],
    scopes: dict[str, str],
    note_template: _model.Template,
    order: list[str],
) -> list[dict[str, str]]:
    """Zwraca błędy wszystkich notatek jako pola linii agregatu, posortowane po rodzaju (kolejność `order`), pliku i linii.

    Po co: wspólne źródło dla `bledy.md` i dla sekcji błędów w szkieletach przebiegów.

    Uwaga: zasięg to zasięg pliku z mapy projektu (`scopes`: plik → zasięg, brak - `brak`).
    """
    errors = []
    for path, note_path, text in notes:
        for entry in _formats.extract_entries(text, note_template):
            if entry.kind == "bledy":
                errors.append({
                    "rodzaj": entry.fields["rodzaj"],
                    "plik": path,
                    "linia": entry.fields["linia"],
                    "notatka": note_path,
                    "sytuacja": entry.fields["sytuacja"],
                    "reakcja": entry.fields["reakcja"],
                    "zasieg": scopes.get(path, "brak"),
                })
    errors.sort(key=lambda item: (order.index(item["rodzaj"]) if item["rodzaj"] in order else len(order), item["plik"], int(item["linia"])))
    return errors


def errors_markdown(
    notes: list[tuple[str, str, str]],
    scopes: dict[str, str],
    note_template: _model.Template,
    errors_template: _model.Template,
    generated: str,
) -> tuple[str, int]:
    """Składa `bledy.md` z sekcji błędów wszystkich notatek; zwraca (tekst, liczba błędów).

    Po co: gdzie robot się wywraca i jak reaguje - w jednym miejscu, z podziałem na rodzaje.

    Uwaga: kolejność rodzajów to kolejność wartości `rodzaj` w szablonie `bledy`; potem plik i linia.
    """
    section = _formats.section_by_lines(errors_template, "bledy")
    errors = collect_errors(notes, scopes, note_template, section.allowed_values.get("rodzaj", []))
    lines = [_formats.fill_line(section, error) for error in errors]
    text = _formats.render_document(errors_template, {"data": generated}, {"bledy": lines})
    result = (text, len(errors))
    return result


# --- Ustawienia ---

def settings_markdown(
    notes: list[tuple[str, str, str]],
    note_template: _model.Template,
    settings_template: _model.Template,
    generated: str,
) -> tuple[str, int]:
    """Składa `ustawienia.md` z sekcji ustawień wszystkich notatek; zwraca (tekst, liczba ustawień).

    Po co: co steruje zachowaniem robota i które pliki z tego korzystają.

    Uwaga: ustawienie łączone po dokładnej nazwie; rodzaj i opis - z pierwszej notatki
    (notatki po ścieżce pliku), odsyłacze - ze wszystkich.
    """
    settings = {}
    for path, note_path, text in notes:
        for entry in _formats.extract_entries(text, note_template):
            if entry.kind != "ustawienia":
                continue
            setting = settings.setdefault(entry.fields["nazwa"], {
                "nazwa": entry.fields["nazwa"],
                "rodzaj": entry.fields["rodzaj"],
                "opis": entry.fields["opis"],
                "uzywa": [],
            })
            reference = {"plik": path, "linia": entry.fields["linia"], "notatka": note_path}
            if reference not in setting["uzywa"]:
                setting["uzywa"].append(reference)
    section = _formats.section_by_lines(settings_template, "ustawienia")
    lines = []
    for name in sorted(settings, key=str.lower):
        lines.append(_formats.fill_line(section, settings[name]))
        lines.append(_formats.fill_line(section, settings[name], 0, sub=True))
    text = _formats.render_document(settings_template, {"data": generated}, {"ustawienia": lines})
    result = (text, len(settings))
    return result


# --- Słowniczek ---

def glossary_markdown(
    notes: list[tuple[str, str, str]],
    note_template: _model.Template,
    glossary_template: _model.Template,
    generated: str,
) -> tuple[str, int, int]:
    """Składa `slowniczek.md` z sekcji terminów wszystkich notatek; zwraca (tekst, liczba terminów, liczba terminów z kilkoma definicjami).

    Po co: język domeny i kodu robota w jednym miejscu.

    Uwaga: termin porównywany bez odwrotnych apostrofów i bez wielkości liter (w notatce
    nazwa z kodu bywa w apostrofach, pojęcie z domeny - nie); różne definicje tego samego
    terminu zostają obok siebie, każda z odsyłaczem do swojej notatki.
    """
    terms = {}
    for path, note_path, text in notes:
        for entry in _formats.extract_entries(text, note_template):
            if entry.kind == "terminy":
                name = entry.fields["termin"].replace("`", "").strip()
                definitions = terms.setdefault(name.lower(), [])
                definitions.append({"termin": name, "opis": entry.fields["opis"], "plik": path, "notatka": note_path})
    section = _formats.section_by_lines(glossary_template, "terminy")
    lines = [_formats.fill_line(section, definition) for key in sorted(terms) for definition in terms[key]]
    text = _formats.render_document(glossary_template, {"data": generated}, {"terminy": lines})
    result = (text, len(terms), len([key for key in terms if len(terms[key]) > 1]))
    return result


# --- Węzeł ---

def write_aggregates(
    outcomes: list[_model.NoteOutcome],
    project_map: _model.ProjectMap,
    ctx: _context.RunContext,
) -> None:
    """Zapisuje agregaty (`dane.md`, `bledy.md`, `ustawienia.md`, `slowniczek.md`) i po linii podsumowania każdego w logu.

    Po co: jedno miejsce, które z notatek składa pliki przekrojowe.
    """
    with ctx.run_log.stage(_STAGE):
        notes = read_notes(outcomes, ctx.output_dir)
        formats_dir = ctx.config.paths.formats
        note_template = _formats.load_template(formats_dir, "notatka")
        generated = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        scopes = {entry.path: entry.scope for entry in project_map.files}
        text, resources, chains = data_markdown(notes, note_template, _formats.load_template(formats_dir, "dane"), generated)
        path = _output.write_text(ctx.output_dir, "dane.md", text)
        ctx.run_log.write(_STAGE, f"dane.md: zasobów {resources}, łańcuchów między plikami {chains}, z notatek: {len(notes)} - {path}")
        text, count = errors_markdown(notes, scopes, note_template, _formats.load_template(formats_dir, "bledy"), generated)
        path = _output.write_text(ctx.output_dir, "bledy.md", text)
        ctx.run_log.write(_STAGE, f"bledy.md: błędów {count} - {path}")
        text, count = settings_markdown(notes, note_template, _formats.load_template(formats_dir, "ustawienia"), generated)
        path = _output.write_text(ctx.output_dir, "ustawienia.md", text)
        ctx.run_log.write(_STAGE, f"ustawienia.md: ustawień {count} - {path}")
        text, count, repeated = glossary_markdown(notes, note_template, _formats.load_template(formats_dir, "slowniczek"), generated)
        path = _output.write_text(ctx.output_dir, "slowniczek.md", text)
        ctx.run_log.write(_STAGE, f"slowniczek.md: terminów {count}, z kilkoma definicjami {repeated} - {path}")


def aggregates_node(
    state: _state.RunState,
    runtime: Runtime[_context.RunContext],
) -> dict:
    """Węzeł `aggregates`: pliki przekrojowe z notatek w stanie (po analizie i recenzji albo po wczytaniu notatek)."""
    write_aggregates(list(state.get("notes", {}).values()), state["project_map"], runtime.context)
    update = {}
    return update
