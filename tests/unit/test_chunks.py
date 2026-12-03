"""Testy podziału długich plików (`decodagents/chunks.py`)."""

import pytest

import decodagents.chunks as _chunks
import decodagents.model as _model


def _units(
    *ranges: tuple[int, int],
) -> list[_model.Unit]:
    """Zwraca jednostki o podanych zakresach linii."""
    units = [_model.Unit(name=f"f{index}", start=start, end=end) for index, (start, end) in enumerate(ranges)]
    return units


@pytest.mark.parametrize(
    "total, units, chunk, expected",
    [
        (100, [], 300, [(1, 100)]),
        (300, [], 300, [(1, 300)]),
        (0, [], 300, [(1, 1)]),
        (250, _units((1, 90), (91, 180), (181, 250)), 100, [(1, 90), (91, 180), (181, 250)]),
        (250, _units((1, 40), (41, 80), (81, 120), (121, 250)), 100, [(1, 80), (81, 180), (176, 250)]),
        (230, [], 100, [(1, 100), (96, 195), (191, 230)]),
        (210, _units((1, 10), (11, 210)), 100, [(1, 100), (96, 195), (191, 210)]),
        (180, _units((3, 60), (61, 180)), 100, [(1, 60), (61, 160), (156, 180)]),
    ],
    ids=["krótki", "równo kawałek", "pusty", "granice funkcji", "funkcja dłuższa niż kawałek",
         "bez jednostek", "granica za blisko początku", "nagłówek modułu w pierwszym kawałku"],
)
def test_split_ranges(
    total: int,
    units: list[_model.Unit],
    chunk: int,
    expected: list[tuple[int, int]],
) -> None:
    """Kawałki po granicach jednostek, nie krótsze niż pół kawałka; bez granicy - cięcie z zakładką."""
    ranges = _chunks.split_ranges(total, units, chunk)

    assert ranges == expected


@pytest.mark.parametrize("total, chunk", [(1000, 100), (999, 37), (501, 250)])
def test_ranges_cover_whole_file_in_order(
    total: int,
    chunk: int,
) -> None:
    """Kawałki pokrywają cały plik, po kolei, każdy nie dłuższy niż `chunk`."""
    units = _units(*[(start, min(start + 59, total)) for start in range(1, total + 1, 60)])

    ranges = _chunks.split_ranges(total, units, chunk)

    assert ranges[0][0] == 1 and ranges[-1][1] == total
    assert all(end - start + 1 <= chunk for start, end in ranges)
    assert all(next_start <= end + 1 for (_, end), (next_start, _) in zip(ranges, ranges[1:]))
