"""Stan grafu przebiegu: to, co przechodzi z węzła do węzła.

Istnieje, bo LangGraph przekazuje między węzłami jeden słownik stanu - jego klucze
opisujemy tu jako `TypedDict`, żeby każdy węzeł wiedział, co dostaje i co oddaje.
Stan jest chudy (reguła 13 w `AGENTS.md`): ścieżki, metadane i krótkie teksty, bez treści
plików i bez zależności (te są w `RunContext`).
Warstwa: graf.
"""

import operator
from typing import Annotated, TypedDict

import decodagents.model as _model


class RunState(TypedDict, total=False):
    """Stan jednego przebiegu: katalog robota i wyniki kolejnych węzłów.

    Po co: węzeł czyta z niego swoje wejście i zwraca słownik z kluczami, które dopisuje;
    LangGraph scala ten słownik ze stanem.

    Uwaga: `total=False` - klucze dochodzą w miarę przebiegu (np. `project_map` po skanie),
    więc węzeł sięga tylko po klucze wyprodukowane przez węzły przed nim. `notes` ma reducer
    `operator.add`: wyniki równoległych analityków są doklejane do listy, a nie nadpisywane.
    """

    project: str
    project_map: _model.ProjectMap
    plan: _model.Plan
    notes: Annotated[list[_model.NoteOutcome], operator.add]


class AnalystTask(TypedDict):
    """Zadanie jednego analityka wysłane przez `Send`: mapa, plan i plik do opisania.

    Po co: każdy analityk dostaje własne wejście (inny plik), a wynik dopisuje do wspólnej
    listy `notes` w stanie.
    """

    project_map: _model.ProjectMap
    plan: _model.Plan
    entry: _model.FileEntry
