"""Stan grafu przebiegu: to, co przechodzi z węzła do węzła.

Istnieje, bo LangGraph przekazuje między węzłami jeden słownik stanu - jego klucze
opisujemy tu jako `TypedDict`, żeby każdy węzeł wiedział, co dostaje i co oddaje.
Stan jest chudy (reguła 13 w `AGENTS.md`): ścieżki, metadane i krótkie teksty, bez treści
plików i bez zależności (te są w `RunContext`).
Warstwa: graf.
"""

from typing import Annotated, TypedDict

import decodagents.model as _model


def merge_notes(
    current: dict[str, _model.NoteOutcome],
    update: dict[str, _model.NoteOutcome],
) -> dict[str, _model.NoteOutcome]:
    """Reducer `notes`: wynik pliku z aktualizacji zastępuje poprzedni wynik tego pliku, pozostałe zostają.

    Po co: analityk, recenzent i poprawka zwracają nowy stan jednego pliku, a węzły
    działają równolegle dla wielu plików.
    """
    merged = {**current, **update}
    return merged


def merge_questions(
    current: dict[str, str],
    update: dict[str, str],
) -> dict[str, str]:
    """Reducer `questions`: pytania egzaminatora jednego pliku dopisywane obok pytań pozostałych plików.

    Po co: egzaminatorzy działają równolegle, każdy dla swojego pliku.
    """
    merged = {**current, **update}
    return merged


class RunState(TypedDict, total=False):
    """Stan jednego przebiegu: katalog robota i wyniki kolejnych węzłów.

    Po co: węzeł czyta z niego swoje wejście i zwraca słownik z kluczami, które dopisuje;
    LangGraph scala ten słownik ze stanem.

    Uwaga: `total=False` - klucze dochodzą w miarę przebiegu (np. `project_map` po skanie),
    więc węzeł sięga tylko po klucze wyprodukowane przez węzły przed nim. `notes` (ścieżka →
    wynik pliku) ma reducer `merge_notes`: równoległe węzły aktualizują każdy swój plik;
    `questions` (ścieżka → tekst pytań egzaminatora) - reducer `merge_questions`.
    """

    project: str
    project_map: _model.ProjectMap
    plan: _model.Plan
    notes: Annotated[dict[str, _model.NoteOutcome], merge_notes]
    questions: Annotated[dict[str, str], merge_questions]


class AnalystTask(TypedDict):
    """Zadanie jednego analityka wysłane przez `Send`: mapa, plan i plik do opisania.

    Po co: każdy analityk dostaje własne wejście (inny plik), a wynik zapisuje pod ścieżką
    pliku w `notes` w stanie.
    """

    project_map: _model.ProjectMap
    plan: _model.Plan
    entry: _model.FileEntry


class ExaminerTask(TypedDict):
    """Zadanie jednego egzaminatora wysłane przez `Send`: mapa i plik do przepytania.

    Po co: każdy egzaminator czyta kod swojego pliku, a odpowiedź (krótki tekst pytań)
    zapisuje pod ścieżką pliku w `questions` w stanie.
    """

    project_map: _model.ProjectMap
    entry: _model.FileEntry


class ReviewTask(TypedDict):
    """Zadanie recenzenta albo poprawki wysłane przez `Send`: mapa, plan, plik i jego obecny wynik.

    Po co: recenzja i poprawka dotyczą jednego pliku i jego ostatniej notatki (z dysku).
    """

    project_map: _model.ProjectMap
    plan: _model.Plan
    entry: _model.FileEntry
    outcome: _model.NoteOutcome
