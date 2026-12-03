"""Baza wiedzy: wczytanie plików wiedzy rdzenia i zespołu, kontrola nagłówków, dopasowanie do kodu.

Istnieje, bo zespół rozszerza wiedzę samymi plikami Markdown (W10), a kod musi z nagłówków
wiedzieć, czego dotyczy każdy plik: rodzaj (technologia, framework, system), kiedy go użyć
i jakie wzorce w kodzie robota go wskazują. Format nagłówka i sekcje pliku frameworka zna
tylko szablon z `formaty/` (`wiedza.md`, `wiedza_frameworku.md`).
Warstwa: rdzeń, używany przez skaner (framework, dopasowania), plannera (spis) i analityków.
"""

import os

import decodagents.formats as _formats
import decodagents.model as _model


# --- Błędy ---

class KnowledgeError(Exception):
    """Błąd pliku bazy wiedzy z nazwą pliku i listą problemów.

    Po co: zły plik wiedzy to błąd zespołu - przebieg zatrzymuje się na starcie czytelnym
    komunikatem, zanim padnie pierwsze wywołanie modelu.
    """


# --- Odczyt ---

def _markdown_files(
    directory: str,
) -> list[str]:
    """Zwraca ścieżki plików `.md` w katalogu i podkatalogach, posortowane; brak katalogu daje pustą listę."""
    paths = []
    if not os.path.isdir(directory):
        return paths
    for root, dirs, files in os.walk(directory):
        dirs.sort()
        for name in sorted(files):
            if name.lower().endswith(".md"):
                paths.append(os.path.join(root, name))
    return paths


def _layer_files(
    directory: str,
) -> dict[str, str]:
    """Zwraca pliki wiedzy jednej warstwy jako nazwa pliku → ścieżka; ta sama nazwa dwa razy to błąd."""
    files = {}
    for path in _markdown_files(directory):
        name = os.path.basename(path)
        if name in files:
            raise KnowledgeError(f"Dwa pliki wiedzy o tej samej nazwie {name}: {files[name]} i {path}")
        files[name] = path
    return files


def _read_file(
    name: str,
    path: str,
    source: str,
    head_template: _model.Template,
    framework_template: _model.Template,
) -> _model.KnowledgeFile:
    """Wczytuje jeden plik wiedzy, sprawdza nagłówek (i sekcje frameworka) i zwraca `KnowledgeFile`."""
    with open(path, "r", encoding="utf-8") as file:
        text = file.read()
    head, problems = _formats.read_head(text, head_template)
    framework_kind = "framework"
    is_framework = head.fields.get("rodzaj") == framework_kind
    if is_framework:
        problems += _formats.check_form(text, framework_template, "")
    if problems:
        raise KnowledgeError(f"Plik wiedzy {path}:\n- " + "\n- ".join(problems))
    knowledge_file = _model.KnowledgeFile(
        name=name,
        path=path,
        source=source,
        title=head.fields.get("tytul", name),
        kind=head.fields["rodzaj"],
        when_to_use=head.fields["kiedy"],
        patterns=[item["wzorzec"] for item in head.lists.get("rozpoznanie", [])],
        text=text,
        framework_files=[item["wzorzec"] for item in head.lists.get("pliki_frameworka", [])],
    )
    if is_framework:
        for entry in _formats.extract_entries(text, framework_template):
            if entry.kind == "punkty_rozszerzenia":
                point = _model.ExtensionPoint(name=entry.fields["punkt"], scope=entry.fields["zakres"], role=entry.fields["rola"])
                knowledge_file.extension_points.append(point)
    return knowledge_file


def load_knowledge(
    core_dir: str,
    team_dir: str,
    formats_dir: str,
) -> list[_model.KnowledgeFile]:
    """Wczytuje pliki wiedzy rdzenia i zespołu, sprawdza je i zwraca posortowane po nazwie.

    Plik zespołu o tej samej nazwie co plik rdzenia zastępuje go. Każdy plik musi mieć
    nagłówek według `formaty/wiedza.md`; plik o rodzaju framework - także sekcje według
    `formaty/wiedza_frameworku.md`. Pierwszy zły plik daje `KnowledgeError`.

    Po co: jedno miejsce, w którym baza wiedzy powstaje z dwóch warstw, a błędy zespołu
    w plikach wiedzy wychodzą na starcie programu.

    Uwaga: brak katalogu (np. warstwa zespołu bez `wiedza/`) daje pustą warstwę, nie błąd.
    Pliki są w repozytorium decodagents, więc czytamy je jako UTF-8 (nie przez odczyt obcych plików).
    """
    head_template = _formats.load_template(formats_dir, "wiedza")
    framework_template = _formats.load_template(formats_dir, "wiedza_frameworku")
    sources = {name: (path, "rdzeń") for name, path in _layer_files(core_dir).items()}
    sources.update({name: (path, "zespół") for name, path in _layer_files(team_dir).items()})
    files = []
    for name in sorted(sources):
        path, source = sources[name]
        files.append(_read_file(name, path, source, head_template, framework_template))
    return files


# --- Spis i dopasowanie ---

def knowledge_summary(
    files: list[_model.KnowledgeFile],
) -> str:
    """Zwraca spis bazy wiedzy w Markdown: po jednej linii na plik (nazwa, rodzaj, kiedy użyć).

    Po co: planner wybiera uzupełniającą wiedzę ze spisu, bez czytania treści wszystkich plików.
    """
    lines = [f"- `{item.name}` ({item.kind}) - {item.when_to_use}" for item in files]
    summary = "\n".join(lines)
    return summary


def match_patterns(
    text: str,
    files: list[_model.KnowledgeFile],
) -> list[_model.KnowledgeMatch]:
    """Zwraca pliki wiedzy, których wzorce z `Rozpoznanie` występują w tekście, z numerami linii.

    Po co: kod (bez modelu) wybiera wiedzę dla konkretnego pliku robota - plik wiedzy trafia
    do analizy tylko tego pliku, w którym znaleziono jego wzorzec.

    Uwaga: wzorzec to zwykły tekst, porównywany z rozróżnieniem wielkości liter.
    """
    lines = text.replace("\r\n", "\n").split("\n")
    matches = []
    for item in files:
        found_patterns = []
        found_lines = []
        for pattern in item.patterns:
            numbers = [number for number, line in enumerate(lines, start=1) if pattern in line]
            if numbers:
                found_patterns.append(pattern)
                found_lines += numbers
        if found_patterns:
            matches.append(_model.KnowledgeMatch(name=item.name, patterns=found_patterns, lines=sorted(set(found_lines))))
    return matches
