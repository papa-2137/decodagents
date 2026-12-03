"""Skaner projektu robota: lista plików bez śmieci i rola każdego pliku.

Istnieje, żeby reszta programu dostawała pewną, sprawdzoną listę plików projektu bez
wywołania modelu: bez środowisk wirtualnych, wyników poprzednich przebiegów i treści
sekretów (reguły 14 i 15 w `AGENTS.md`). Wzorce nazw są w sekcji `scan` configu, więc
zespół zmienia je bez zmian w kodzie.
Buduje mapę projektu: technologia, framework, dopasowania bazy wiedzy, jednostki,
odwołania, punkty wejścia i punkty frameworka - wszystko bez modelu.
Warstwa: rdzeń, wołany przez `main.py` (przebieg i `--tylko-skan`).
"""

import fnmatch
import os

import decodagents.dependencies as _dependencies
import decodagents.files as _files
import decodagents.knowledge as _knowledge
import decodagents.model as _model
import decodagents.output as _output
import decodagents.technologies as _technologies
import decodagents.technologies.base as _base


_VENV_MARKER = "pyvenv.cfg"
_ROLE_ORDER = ("dependency", "launch", "config", "doc")
_MATCHED_ROLES = ("source", "config", "launch")
_FRAMEWORK_KIND = "framework"


# --- Dopasowanie wzorców ---

def _matches(
    path: str,
    patterns: list[str],
) -> bool:
    """Mówi, czy ścieżka (względna, z `/`) pasuje do któregoś wzorca, bez rozróżniania wielkości liter.

    Wzorzec bez `/` porównujemy z samą nazwą pliku, wzorzec z `/` z całą ścieżką.
    """
    name = path.rsplit("/", 1)[-1].lower()
    found = any(
        fnmatch.fnmatchcase(path.lower() if "/" in pattern else name, pattern.lower())
        for pattern in patterns
    )
    return found


# --- Lista plików ---

def _skip_directory(
    directory: str,
    name: str,
    ignore: list[str],
    output_dir: str,
) -> bool:
    """Mówi, czy pominąć podkatalog: nazwa z `ignore`, środowisko wirtualne, katalog wyników."""
    full_path = os.path.join(directory, name)
    skip = (
        _matches(name, ignore)
        or os.path.isfile(os.path.join(full_path, _VENV_MARKER))
        or os.path.isfile(os.path.join(full_path, _output.MARKER_FILE))
        or os.path.normcase(os.path.abspath(full_path)) == output_dir
    )
    return skip


def list_files(
    root: str,
    scan: _model.ScanConfig,
    output_dir: str,
) -> list[str]:
    """Zwraca posortowaną listę plików projektu: ścieżki względne od `root`, zawsze z `/`.

    Po co: jedno miejsce, które decyduje, co w ogóle jest częścią projektu robota.

    Uwaga: pomija katalogi i pliki o nazwach z `scan.ignore`, każdy katalog z `pyvenv.cfg`
    (środowisko wirtualne o dowolnej nazwie, np. `test-venv`), każdy katalog ze znacznikiem
    wyników i katalog `output_dir` (także gdy jeszcze nie ma znacznika). Nie wchodzi
    w dowiązania symboliczne do katalogów.
    """
    output_dir = os.path.normcase(os.path.abspath(output_dir))
    files = []
    for directory, dir_names, file_names in os.walk(root):
        dir_names[:] = [name for name in dir_names if not _skip_directory(directory, name, scan.ignore, output_dir)]
        relative_dir = os.path.relpath(directory, root).replace(os.sep, "/")
        prefix = "" if relative_dir == "." else relative_dir + "/"
        files.extend(prefix + name for name in file_names if not _matches(name, scan.ignore))
    files.sort()
    return files


# --- Role plików ---

def _role(
    path: str,
    scan: _model.ScanConfig,
    technology: _base.Technology | None,
) -> str:
    """Zwraca rolę pliku: secret, source, potem pierwsza pasująca z `scan.roles`, na końcu other."""
    if _matches(path, scan.secret_files):
        role = "secret"
    elif technology is not None and technology.is_source(path):
        role = "source"
    else:
        role = next((key for key in _ROLE_ORDER if _matches(path, scan.roles.get(key, []))), "other")
    return role


def file_entries(
    root: str,
    files: list[str],
    scan: _model.ScanConfig,
    technology: _base.Technology | None,
) -> list[_model.FileEntry]:
    """Zwraca `FileEntry` dla każdego pliku z listy: ścieżka, rola, rozmiar, technologia.

    Po co: początek mapy projektu - kolejne kroki skanera dopisują do tych obiektów
    jednostki, odwołania, wiedzę i zasięg.

    Uwaga: kolejność ról: secret (`scan.secret_files`) przed wszystkim, żeby plik-sekret
    nigdy nie był traktowany jak kod; potem source (`technology.is_source`), dependency,
    launch, config, doc, other. Skaner nie otwiera żadnego pliku - rozmiar bierze
    z systemu plików. `technology` może być `None` (technologia nierozpoznana): wtedy
    żaden plik nie ma roli source.
    """
    entries = []
    for path in files:
        role = _role(path, scan, technology)
        entry = _model.FileEntry(
            path=path,
            role=role,
            size=os.path.getsize(os.path.join(root, *path.split("/"))),
            technology=technology.name if role == "source" else "",
        )
        entries.append(entry)
    return entries


# --- Wiedza i framework ---

def _knowledge_matches(
    root: str,
    entry: _model.FileEntry,
    knowledge: list[_model.KnowledgeFile],
) -> list[_model.KnowledgeMatch]:
    """Zwraca dopasowania bazy wiedzy dla pliku z notatką (source, config, launch); inne pliki i błąd odczytu - brak."""
    if entry.role not in _MATCHED_ROLES:
        no_matches = []
        return no_matches
    try:
        text = _files.read_text_safe(os.path.join(root, *entry.path.split("/")))
    except OSError:
        text = ""
    matches = _knowledge.match_patterns(text, knowledge)
    return matches


def _find_framework(
    entries: list[_model.FileEntry],
    knowledge: list[_model.KnowledgeFile],
) -> _model.KnowledgeFile | None:
    """Zwraca plik wiedzy frameworka dopasowany w pliku robota (nie w plikach samego frameworka) albo `None`.

    Przy kilku frameworkach wygrywa ten dopasowany w największej liczbie plików, potem nazwa.
    """
    counts = {}
    for item in [item for item in knowledge if item.kind == _FRAMEWORK_KIND]:
        robot_files = [entry for entry in entries if not _matches(entry.path, item.framework_files)]
        counts[item.name] = (item, sum(1 for entry in robot_files if any(match.name == item.name for match in entry.knowledge)))
    found = sorted([value for value in counts.values() if value[1]], key=lambda value: (-value[1], value[0].name))
    framework = found[0][0] if found else None
    return framework


def _mark_framework_files(
    entries: list[_model.FileEntry],
    framework: _model.KnowledgeFile | None,
) -> None:
    """Oznacza pliki pasujące do `Pliki frameworka:` i czyści ich dopasowania wiedzy - nie są analizowane."""
    for entry in entries:
        if framework is not None and _matches(entry.path, framework.framework_files):
            entry.is_framework = True
            entry.knowledge = []


# --- Fakty z technologii ---

def _add_code_facts(
    root: str,
    entries: list[_model.FileEntry],
    technology: _base.Technology,
) -> None:
    """Dopisuje do plików kodu robota jednostki i odwołania; odwołania tylko do plików robota (bez frameworka)."""
    robot_paths = {entry.path for entry in entries if not entry.is_framework}
    for entry in [entry for entry in entries if entry.role == "source" and not entry.is_framework]:
        entry.units = technology.units(root, entry.path)
        references = technology.references(root, entry.path)
        entry.references = _model.References(
            files=[path for path in references.files if path in robot_paths],
            packages=references.packages,
        )


def _robot_hooks(
    root: str,
    robot_files: list[str],
    technology: _base.Technology,
    framework: _model.KnowledgeFile | None,
) -> list[_model.Hook]:
    """Zwraca punkty frameworka w kodzie robota; `uses` tylko z plikami robota; bez frameworka - brak."""
    if framework is None:
        no_hooks = []
        return no_hooks
    hooks = technology.find_hooks(root, robot_files, framework.extension_points)
    for hook in hooks:
        hook.uses = [path for path in hook.uses if path in robot_files]
    return hooks


# --- Mapa projektu ---

def build_project_map(
    config: _model.Config,
    root: str,
    knowledge: list[_model.KnowledgeFile],
    output_dir: str,
) -> _model.ProjectMap:
    """Buduje mapę projektu robota bez modelu: pliki z rolami, technologia, framework, wiedza, punkty.

    Po co: wspólna podstawa dla plannera, analityków, agregatów, przebiegów i `index.md`;
    człowiek ogląda ją w `_robocze/mapa.md`, zanim zapłaci za model.

    Uwaga: framework to plik wiedzy `Rodzaj: framework` dopasowany w pliku robota; pliki
    pasujące do jego `Pliki frameworka:` mają `is_framework` i nie dostają wiedzy, jednostek,
    odwołań ani punktów. Dopasowania wiedzy tylko dla plików z notatką (source, config,
    launch). Bez rozpoznanej technologii mapa ma same pliki z rolami i wiedzę z plików
    config/launch. Kolejność czytania i zasięgi plików liczy `dependencies.py`.
    """
    root = os.path.abspath(root)
    files = list_files(root, config.scan, output_dir)
    technology = _technologies.detect_technology(root, files)
    entries = file_entries(root, files, config.scan, technology)
    for entry in entries:
        entry.knowledge = _knowledge_matches(root, entry, knowledge)
    framework = _find_framework(entries, knowledge)
    _mark_framework_files(entries, framework)
    robot_files = [entry.path for entry in entries if not entry.is_framework]
    project_map = _model.ProjectMap(
        name=os.path.basename(root),
        root=root,
        technology=technology.name if technology is not None else "",
        framework=framework.name if framework is not None else "",
        files=entries,
    )
    if technology is not None:
        _add_code_facts(root, entries, technology)
        project_map.entrypoints = [point for point in technology.find_entrypoints(root, robot_files) if point.path in robot_files]
        project_map.hooks = _robot_hooks(root, robot_files, technology, framework)
    _dependencies.apply_to_map(project_map)
    return project_map
