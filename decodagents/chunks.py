"""Podział długiego pliku na kawałki dla analityka - po granicach jednostek kodu.

Istnieje, bo plik na tysiące linii nie mieści się w jednym wywołaniu modelu albo daje
płytką notatkę. Kawałki tnie kod, deterministycznie: na granicy funkcji/metody, a gdy
jednostka jest dłuższa niż kawałek - w środku, z zakładką kilku linii, żeby zdanie
przecięte w pół było widoczne w obu kawałkach.
Warstwa: rdzeń, używany przez analityka.
"""

import decodagents.model as _model


OVERLAP_LINES = 5


def _boundaries(
    units: list[_model.Unit],
    total_lines: int,
) -> set[int]:
    """Zwraca linie, przed którymi wolno ciąć: początki jednostek i linie tuż za ich końcem."""
    boundaries = set()
    for unit in units:
        boundaries.add(unit.start)
        boundaries.add(unit.end + 1)
    found = {line for line in boundaries if 1 < line <= total_lines}
    return found


def split_ranges(
    total_lines: int,
    units: list[_model.Unit],
    chunk_lines: int,
) -> list[tuple[int, int]]:
    """Zwraca zakresy linii kawałków `(od, do)` (numeracja od 1, włącznie) pokrywające cały plik.

    Po co: analityk dostaje kawałek z bezwzględnymi numerami linii, a kawałki nie tną
    funkcji, jeśli tylko się da.

    Uwaga: plik nie dłuższy niż `chunk_lines` to jeden kawałek. Kawałek kończy się przed
    najdalszą granicą jednostki w swoim zasięgu, ale nie wcześniej niż w połowie długości
    kawałka (bez drobnych kawałków). Bez takiej granicy cięcie jest na końcu zasięgu,
    a następny kawałek zaczyna się `OVERLAP_LINES` linii wcześniej (zakładka).
    """
    if total_lines <= chunk_lines:
        whole = [(1, max(total_lines, 1))]
        return whole
    boundaries = _boundaries(units, total_lines)
    ranges = []
    start = 1
    while start <= total_lines:
        limit = start + chunk_lines - 1
        if limit >= total_lines:
            ranges.append((start, total_lines))
            break
        candidates = [line for line in boundaries if start + chunk_lines // 2 <= line <= limit + 1]
        if candidates:
            end = max(candidates) - 1
            ranges.append((start, end))
            start = end + 1
        else:
            ranges.append((start, limit))
            start = limit + 1 - OVERLAP_LINES
    return ranges
