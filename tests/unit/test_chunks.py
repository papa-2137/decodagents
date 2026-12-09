"""Testy podziału długich plików (`decodagents/chunks.py`): cięcie po granicach jednostek, zakładka, pokrycie całego pliku."""

import pytest

import decodagents.chunks as _chunks
import decodagents.technologies.base as _base


# --- Pomocniki ---

def make_units(
    *ranges_lst: tuple[int, int],
) -> list[_base.Unit]:
    """Zwraca jednostki kodu o podanych zakresach linii."""
    units_lst = [_base.Unit(unit_name=f"f{index}", start_line=start_line, end_line=end_line) for index, (start_line, end_line) in enumerate(ranges_lst)]

    return units_lst


# --- Zakresy kawałków ---

@pytest.mark.parametrize(
    "total_lines, units_lst, chunk_lines, expected_ranges_lst",
    [
        (100, [], 300, [(1, 100)]),
        (300, [], 300, [(1, 300)]),
        (0, [], 300, [(1, 1)]),
        (250, make_units((1, 90), (91, 180), (181, 250)), 100, [(1, 90), (91, 180), (181, 250)]),
        (250, make_units((1, 40), (41, 80), (81, 120), (121, 250)), 100, [(1, 80), (81, 180), (176, 250)]),
        (230, [], 100, [(1, 100), (96, 195), (191, 230)]),
        (210, make_units((1, 10), (11, 210)), 100, [(1, 100), (96, 195), (191, 210)]),
        (180, make_units((3, 60), (61, 180)), 100, [(1, 60), (61, 160), (156, 180)]),
    ],
    ids=["krótki", "równo kawałek", "pusty", "granice funkcji", "funkcja dłuższa niż kawałek",
         "bez jednostek", "granica za blisko początku", "nagłówek modułu w pierwszym kawałku"],
)
def test_run_cuts_at_unit_boundaries_not_shorter_than_half_chunk_and_with_overlap_without_boundary(
    total_lines: int,
    units_lst: list,
    chunk_lines: int,
    expected_ranges_lst: list,
) -> None:
    """Kawałki idą po granicach jednostek, nie są krótsze niż pół kawałka, a bez granicy cięcie jest z zakładką pięciu linii."""
    # Podział pliku o `total_lines` liniach.
    ranges_lst = _chunks.CodeChunks(units_lst, total_lines, chunk_lines).run()

    # Zakresy zgodne z oczekiwanymi.
    assert ranges_lst == expected_ranges_lst


@pytest.mark.parametrize("total_lines, chunk_lines", [(1000, 100), (999, 37), (501, 250)])
def test_run_covers_whole_file_in_order_with_chunks_not_longer_than_limit(
    total_lines: int,
    chunk_lines: int,
) -> None:
    """Kawałki pokrywają cały plik po kolei, a żaden nie jest dłuższy niż `chunk_lines`."""
    # Jednostki po 60 linii i podział pliku.
    units_lst = make_units(*[(start_line, min(start_line + 59, total_lines)) for start_line in range(1, total_lines + 1, 60)])
    ranges_lst = _chunks.CodeChunks(units_lst, total_lines, chunk_lines).run()

    # Pierwszy kawałek zaczyna się od linii 1, ostatni kończy na końcu pliku, a sąsiednie nie zostawiają luki.
    assert ranges_lst[0][0] == 1
    assert ranges_lst[-1][1] == total_lines
    assert all(end_line - start_line + 1 <= chunk_lines for start_line, end_line in ranges_lst)
    assert all(next_start <= end_line + 1 for (_, end_line), (next_start, _) in zip(ranges_lst, ranges_lst[1:]))
