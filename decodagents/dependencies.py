"""Graf zależności plików robota: kolejność czytania i zasięgi przebieg/transakcja.

Istnieje, bo rozdział przebiegu frameworka i transakcji (U12) da się policzyć kodem -
model dostaje gotowy zasięg każdego pliku zamiast zgadywać go z kodu. Zasięgi liczymy
od plików używanych przez same metody punktów frameworka (`Hook.uses`), nie od pliku
z punktami: plik workera importuje zwykle wszystko, więc graf plików dałby `oba` dla
każdego modułu (decyzja z kroku 25).
Warstwa: rdzeń, wołany przez skaner na końcu budowy mapy projektu.
"""

import decodagents.model as _model


# Zakres punktu frameworka → zasięg, do którego się liczy; `błąd` obsługuje transakcję (decyzja z kroku 25).
_SCOPE_OF_POINT = {
    "przebieg": "przebieg",
    "transakcja": "transakcja",
    "błąd": "transakcja",
}
_BOTH = "oba"
_NONE = "brak"


# --- Graf ---

def edges(
    files: list[_model.FileEntry],
) -> dict[str, list[str]]:
    """Zwraca krawędzie plik kodu robota → pliki robota, do których się odwołuje (w kolejności odwołań).

    Po co: wspólna podstawa kolejności czytania i zasięgów.

    Uwaga: tylko pliki o roli source poza plikami frameworka; krawędź do pliku spoza
    tej listy jest pomijana.
    """
    nodes = [entry for entry in files if entry.role == "source" and not entry.is_framework]
    names = {entry.path for entry in nodes}
    graph = {entry.path: [path for path in entry.references.files if path in names and path != entry.path] for entry in nodes}
    return graph


def _reachable(
    graph: dict[str, list[str]],
    starts: list[str],
) -> list[str]:
    """Zwraca pliki osiągalne z plików startowych (razem z nimi), w głąb, bez powtórzeń, w kolejności odwiedzin."""
    visited = []
    stack = list(reversed(starts))
    while stack:
        path = stack.pop()
        if path in visited or path not in graph:
            continue
        visited.append(path)
        stack.extend(reversed(graph[path]))
    return visited


# --- Kolejność czytania ---

def reading_order(
    graph: dict[str, list[str]],
    entrypoints: list[_model.EntryPoint],
) -> list[str]:
    """Zwraca pliki kodu robota w kolejności czytania: od punktów wejścia w głąb odwołań, bez powtórzeń.

    Po co: człowiek i model czytają robota od miejsca, gdzie się zaczyna, a nie alfabetycznie.

    Uwaga: punkty wejścia w kolejności z mapy; pliki nieosiągalne z żadnego punktu wejścia
    dochodzą na końcu, alfabetycznie.
    """
    order = _reachable(graph, [point.path for point in entrypoints])
    order += sorted(path for path in graph if path not in order)
    return order


# --- Zasięgi ---

def scopes(
    graph: dict[str, list[str]],
    hooks: list[_model.Hook],
) -> dict[str, str]:
    """Zwraca zasięg każdego pliku kodu robota: przebieg, transakcja, oba albo brak.

    Po co: notatka, przebiegi i agregaty wiedzą, czy plik działa raz na przebieg,
    w każdej transakcji, czy w obu (U12).

    Uwaga: plik ma zasięg zakresów punktów, które go używają (`Hook.uses`) bezpośrednio
    albo przez jego odwołania; plik z metodami punktów ma zasięg tych punktów. Zakres
    `błąd` liczy się jak `transakcja`, nieznany zakres jest pomijany. Bez punktów
    frameworka (robot bez frameworka) wszystkie pliki mają `brak`.
    """
    found = {path: set() for path in graph}
    for hook in hooks:
        scope = _SCOPE_OF_POINT.get(hook.scope)
        if scope is None:
            continue
        for path in [hook.path] + _reachable(graph, hook.uses):
            if path in found:
                found[path].add(scope)
    result = {}
    for path, values in found.items():
        if len(values) > 1:
            result[path] = _BOTH
        else:
            result[path] = next(iter(values), _NONE)
    return result


def apply_to_map(
    project_map: _model.ProjectMap,
) -> None:
    """Wpisuje do mapy projektu kolejność czytania i zasięg każdego pliku kodu robota.

    Po co: jedno wywołanie na końcu budowy mapy - skaner nie zna szczegółów grafu.

    Uwaga: pliki spoza grafu (konfiguracja, skrypty, pliki frameworka) zostają z zasięgiem `brak`.
    """
    graph = edges(project_map.files)
    project_map.reading_order = reading_order(graph, project_map.entrypoints)
    file_scopes = scopes(graph, project_map.hooks)
    for entry in project_map.files:
        entry.scope = file_scopes.get(entry.path, _NONE)
