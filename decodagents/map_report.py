"""Mapa projektu w Markdown: `_robocze/mapa.md` według szablonu `formaty/mapa.md`.

Istnieje, żeby człowiek zobaczył, co skaner wie o robocie (role, punkty, zasięgi, wiedza),
zanim zapłaci za model - błąd skanera widać tu taniej niż w notatkach. Plik składa kod
z wzorów linii szablonu; nazw sekcji ani składni linii tu nie ma (reguła 8 w `AGENTS.md`).
Warstwa: rdzeń, wołany przez `main.py` po skanie.
"""

import decodagents.formats as _formats
import decodagents.model as _model


_NO_VALUE = "brak"


# --- Drzewo ---

def _tree_lines(
    files: list[_model.FileEntry],
) -> list[str]:
    """Zwraca drzewo plików w bloku kodu: katalogi z `/`, pliki z rolą, rozmiarem, zasięgiem i znakiem frameworka."""
    lines = ["```"]
    shown_dirs = set()
    for entry in files:
        parts = entry.path.split("/")
        for depth in range(len(parts) - 1):
            directory = "/".join(parts[: depth + 1])
            if directory not in shown_dirs:
                shown_dirs.add(directory)
                lines.append("  " * depth + parts[depth] + "/")
        details = [entry.role, f"{entry.size} B"]
        if entry.role == "source" and not entry.is_framework:
            details.append(f"zasięg: {entry.scope}")
        if entry.is_framework:
            details.append("framework")
        lines.append("  " * (len(parts) - 1) + f"{parts[-1]}  [{', '.join(details)}]")
    lines.append("```")
    return lines


# --- Sekcje ---

def _section_lines(
    project_map: _model.ProjectMap,
    kinds: dict[str, str],
    template: _model.Template,
) -> dict[str, list[str]]:
    """Zwraca treść sekcji mapy: klucz `linie` z szablonu → linie złożone ze wzorów."""
    keys = ["punkty_wejscia", "punkty_frameworka", "zasiegi", "kolejnosc", "odwolania", "wiedza", "pominiete"]
    sections = {key: _formats.section_by_lines(template, key) for key in keys}
    robot_code = [entry for entry in project_map.files if entry.role == "source" and not entry.is_framework]
    bodies = {
        "drzewo": _tree_lines(project_map.files),
        "punkty_wejscia": [
            _formats.fill_line(sections["punkty_wejscia"], {"plik": point.path, "linia": point.line, "powod": point.reason})
            for point in project_map.entrypoints
        ],
        "punkty_frameworka": [
            _formats.fill_line(sections["punkty_frameworka"], {
                "punkt": hook.point, "zakres": hook.scope, "plik": hook.path, "linia": hook.line,
                "jednostka": hook.unit, "uzywa": hook.uses,
            })
            for hook in project_map.hooks
        ],
        "zasiegi": [
            _formats.fill_line(sections["zasiegi"], {"plik": entry.path, "zasieg": entry.scope})
            for entry in robot_code if project_map.hooks
        ],
        "kolejnosc": [
            _formats.fill_line(sections["kolejnosc"], {"nr": number, "plik": path})
            for number, path in enumerate(project_map.reading_order, start=1)
        ],
        "odwolania": [
            _formats.fill_line(sections["odwolania"], {"plik": entry.path, "pliki": entry.references.files, "pakiety": entry.references.packages})
            for entry in robot_code
        ],
        "wiedza": [
            _formats.fill_line(sections["wiedza"], {
                "plik": entry.path, "plik_wiedzy": match.name, "rodzaj": kinds.get(match.name, _NO_VALUE), "linie": match.lines,
            })
            for entry in project_map.files for match in entry.knowledge
        ],
        "pominiete": [
            _formats.fill_line(sections["pominiete"], {"plik": entry.path, "powod": _skip_reason(entry, project_map.framework)})
            for entry in project_map.files if entry.is_framework or entry.role == "secret"
        ],
    }
    return bodies


def _skip_reason(
    entry: _model.FileEntry,
    framework: str,
) -> str:
    """Zwraca powód pominięcia treści pliku: plik frameworka albo sekret (tylko metadane)."""
    if entry.is_framework:
        reason = f"plik frameworka ({framework})"
    else:
        reason = f"sekret: tylko nazwa i rozmiar ({entry.size} B)"
    return reason


# --- Dokument ---

def map_markdown(
    project_map: _model.ProjectMap,
    knowledge: list[_model.KnowledgeFile],
    template: _model.Template,
    generated: str,
) -> str:
    """Zwraca treść `_robocze/mapa.md`: nagłówek i sekcje według szablonu `mapa`.

    Po co: przegląd skanera przez człowieka (tryb `--tylko-skan`) i ślad w każdym
    przebiegu, co program wiedział o projekcie przed wywołaniem modelu.

    Uwaga: zasięgi są wypisane tylko dla robota z punktami frameworka - bez frameworka
    wszystkie byłyby `brak`. Sekrety mają tylko nazwę i rozmiar.
    """
    kinds = {item.name: item.kind for item in knowledge}
    head_fields = {
        "robot": project_map.name,
        "data": generated,
        "katalog": project_map.root,
        "technologia": project_map.technology or _NO_VALUE,
        "framework": project_map.framework or _NO_VALUE,
    }
    text = _formats.render_document(template, head_fields, _section_lines(project_map, kinds, template))
    return text
