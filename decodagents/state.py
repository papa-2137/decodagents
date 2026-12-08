"""Stan grafu przebiegu: dane, które węzły przekazują sobie od skanu po indeks.

Istnieje, bo węzły grafu nie wołają się nawzajem, tylko czytają ze wspólnego stanu to, co zapisały poprzednie,
i dopisują własny wynik. Jedno miejsce z listą pól pokazuje, jakie dane krążą w przebiegu i które węzły
mogą dopisywać do nich równolegle.
Warstwa: rdzeń; sam opis pól (klasa bez zachowania), używany przez `RunGraph` i węzły grafu.
"""

import operator

from typing import Annotated, TypedDict

import decodagents.model as _model


# --- RunState ---

class RunState(TypedDict, total=False):
    """Stan grafu przebiegu: katalog robota, mapa projektu, plan oraz listy wyników zbierane przez węzły.

    Po co: każdy węzeł dostaje stan, czyta z niego to, czego potrzebuje, i zwraca tylko pola, które zmienia.

    Uwaga: wszystkie pola są opcjonalne, bo stan rośnie w trakcie przebiegu: na starcie jest w nim tylko
    `project_root`, po węźle `scan` także `project_map`, po plannerze `plan`. Pola z listami (`notes_lst`,
    `questions_lst`, `problems_lst`) mają regułę łączenia (dopisanie na końcu listy), więc wiele węzłów
    pracujących równolegle, np. po jednym na plik, może dopisywać do nich naraz, a wyniki się nie nadpiszą.
    `questions_lst` zawiera pary: ścieżka pliku i tekst jego części pytań kontrolnych (krok 28 potwierdzi ten kształt).
    """

    project_root: str
    project_map: _model.ProjectMap
    plan: _model.Plan
    notes_lst: Annotated[list[_model.NoteResult], operator.add]
    questions_lst: Annotated[list[tuple[str, str]], operator.add]
    problems_lst: Annotated[list[str], operator.add]
